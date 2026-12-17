"""The deck: the cards the deck page renders, one per story.

deck.json, next to this script:

    {
      "model": "BAAI/bge-small-en-v1.5",
      "cards": [
        {"number": 1, "headline": ..., "description": ...,
         "source": {"name": ..., "url": ..., "date": "YYYY-MM-DD"},
         "vector": [...]}          # embedding of headline + description
      ]
    }

Usage:
    python deck.py add --headline "..." --description "..." --source "..." [--url ...] [--date ...]
    python deck.py list
    python deck.py scores          # every card's score against the reader's taste
    python deck.py rescore         # store the new scores in deck.json (numbers and rarity kept)
    python deck.py clear
"""
import argparse
import json
import sys
from pathlib import Path

from reader_profile import MODEL_NAME, embed, group_of, load_profile, score

HERE = Path(__file__).resolve().parent
DECK_PATH = HERE / "deck.json"


def story_text(headline: str, description: str) -> str:
    """What gets embedded for a story: headline plus description."""
    return f"{headline.strip()}. {description.strip()}"


def load_deck(path: Path = DECK_PATH) -> dict:
    if not path.exists():
        return {"model": MODEL_NAME, "cards": []}
    deck = json.loads(path.read_text(encoding="utf-8"))
    if deck.get("model", MODEL_NAME) != MODEL_NAME:
        sys.exit(f"deck.json was embedded with {deck['model']}, this script uses {MODEL_NAME}")
    deck.setdefault("cards", [])
    return deck


def save_deck(deck: dict, path: Path = DECK_PATH) -> None:
    path.write_text(json.dumps(deck, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def find_card(deck: dict, number: int) -> dict | None:
    return next((c for c in deck["cards"] if c["number"] == number), None)


def add_card(deck: dict, headline: str, description: str, source: dict) -> dict:
    """Append a story as the next numbered card, with its embedding."""
    number = max((c["number"] for c in deck["cards"]), default=0) + 1
    card = {"number": number, "headline": headline.strip(), "description": description.strip(),
            "source": source, "vector": embed(story_text(headline, description))}
    deck["cards"].append(card)
    return card


def main() -> None:
    parser = argparse.ArgumentParser(description="The AI Editor's deck of cards.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_add = sub.add_parser("add", help="add a story as the next card")
    p_add.add_argument("--headline", "-H", required=True)
    p_add.add_argument("--description", "-d", required=True)
    p_add.add_argument("--source", "-s", required=True, help="the source's name")
    p_add.add_argument("--url", default="")
    p_add.add_argument("--date", default="")
    sub.add_parser("list", help="list the cards")
    sub.add_parser("scores", help="score every card against the reader's taste")
    sub.add_parser("rescore", help="recompute each card's stored score with the current taste")
    sub.add_parser("clear", help="remove every card")
    args = parser.parse_args()

    deck = load_deck()
    if args.cmd == "add":
        card = add_card(deck, args.headline, args.description,
                        {"name": args.source, "url": args.url, "date": args.date})
        save_deck(deck)
        print(f"card {card['number']}: {card['headline']}")
    elif args.cmd == "list":
        if not deck["cards"]:
            print("the deck is empty")
        for c in deck["cards"]:
            print(f"{c['number']:>3}  {c['headline']}  ({c['source']['name']})")
    elif args.cmd == "scores":
        profile = load_profile()
        for c in sorted(deck["cards"], key=lambda c: -score(profile, c["vector"], group_of(c))):
            print(f"{c['number']:>3}  {score(profile, c['vector'], group_of(c)):.3f}  {c['headline']}")
    elif args.cmd == "rescore":
        profile = load_profile()
        for c in deck["cards"]:
            old, c["score"] = c.get("score"), round(score(profile, c["vector"], group_of(c)), 4)
            delta = "" if old is None else f"  ({(c['score'] - old) * 100:+.1f})"
            print(f"{c['number']:>3}  {c['score'] * 100:5.1f}%{delta}  {c['headline']}")
        save_deck(deck)
    elif args.cmd == "clear":
        deck["cards"] = []
        save_deck(deck)
        print("the deck is empty")


if __name__ == "__main__":
    main()
