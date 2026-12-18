"""Build today's deck from researched stories.

Input: research/<date>.json, written from what the researchers actually read:

    {"date": "YYYY-MM-DD",
     "stories":   [story, ...],      # on the reader's topics
     "discovery": [story, ...],      # AI, but outside the reader's topics
     "apps":      [app, ...]}        # for the info card at the end

    story = {headline, description, source_name, url, date, category, area?,
             breakthrough, also_covered_by, figure, evidence}

What it does:
  1. embeds each story (headline + description) and scores it with the taste
     (cosine minus the dislike penalty);
  2. keeps the top 8 topic stories by score, and the 2 best discovery stories
     from different areas;
  3. gives each card a rarity and a tag icon;
  4. writes deck.json, cards numbered 1-10 (8 by score, then the 2 discoveries).

A story may carry a "group" ("ai" when it has none); it is scored only against
that group's taste and dislikes.

Mixing in another interest: research/<date>-<group>.json holds {"group", "stories"}.
`mix` scores them in their own group, keeps the top N, gives them rarity within
the group, and spreads them evenly through the current deck, renumbering 1..n.

Usage:
    python build_deck.py research/2026-12-17.json
    python build_deck.py mix research/2026-12-17-wow.json [--count 5]
"""
import json
import sys
from pathlib import Path

import numpy as np

from deck import DECK_PATH, save_deck, story_text
from deck import load_deck
from reader_profile import DEFAULT_GROUP, MODEL_NAME, cosine, embed, group_of, load_profile, score

TOP = 8
DISCOVERY = 2
DUPLICATE = 0.92  # two stories this close are the same event

# rarity: grey common, green good and trending, purple a rare new topic, red a confirmed breakthrough close to taste
TAG_FOR = {
    "model-development": "rune",
    "agentic-engineering": "anvil",
    "harness": "chain",
    "memory": "tome",
    "security": "shield",
    "government-or-provider": "seal",
    "hardware": "gear",
    "robotics": "gear",
    "science": "flask",
    "research": "flask",
    "wow-lore": "scroll",
    "wow-items": "horseshoe",
    "wow-raids": "swords",
}


def to_card(story: dict, vector: list[float], s: float) -> dict:
    return {
        "group": group_of(story),
        "headline": story["headline"],
        "description": story["description"],
        "source": {"name": story["source_name"], "url": story["url"], "date": story["date"]},
        "category": story.get("category", "other"),
        "area": story.get("area", ""),
        "breakthrough": bool(story.get("breakthrough")),
        "trending": bool(story.get("also_covered_by")),
        "figure": story.get("figure"),
        "tag": TAG_FOR.get(story.get("category", ""), "compass"),
        "score": round(s, 4),
        "vector": vector,
    }


def scored(stories: list[dict], profile: dict) -> list[dict]:
    cards = []
    for st in stories:
        vec = embed(story_text(st["headline"], st["description"]))
        cards.append(to_card(st, vec, score(profile, vec, group_of(st))))
    cards.sort(key=lambda c: -c["score"])
    kept = []                               # drop near-duplicates, keeping the higher score
    for c in cards:
        if all(cosine(c["vector"], k["vector"]) < DUPLICATE for k in kept):
            kept.append(c)
    return kept


def give_rarity(cards: list[dict]) -> None:
    """Red: breakthrough in the top quarter. Green: at/above the median, or trending. Grey: the rest."""
    scores = np.array([c["score"] for c in cards])
    median, upper = float(np.median(scores)), float(np.percentile(scores, 75))
    for c in cards:
        if c["breakthrough"] and c["score"] >= upper:
            c["rarity"] = "legendary"
        elif c["score"] >= median or c["trending"]:
            c["rarity"] = "uncommon"
        else:
            c["rarity"] = "common"


def mix(deck: dict, research: dict, profile: dict, count: int = 5) -> dict:
    """Spread the top `count` stories of another group evenly through the deck."""
    group = research["group"]
    stories = [dict(st, group=group) for st in research["stories"]]
    new = scored(stories, profile)[:count]
    give_rarity(new)
    old = sorted((c for c in deck["cards"] if group_of(c) != group), key=lambda c: c["number"])  # re-mix replaces
    total = len(old) + len(new)
    slots = {round((i + 0.5) * total / len(new)) for i in range(len(new))} if new else set()
    merged, o, n = [], iter(old), iter(new)
    for pos in range(total):
        merged.append(next(n) if pos in slots else next(o))
    for i, c in enumerate(merged, 1):
        c.pop("number", None)
        merged[i - 1] = {"number": i, **c}
    return dict(deck, cards=merged)


def build(research: dict, profile: dict) -> dict:
    topic = scored(research["stories"], profile)
    taken = {c["source"]["url"] for c in topic[:TOP]}
    top = topic[:TOP]

    disc, areas = [], set()
    for c in scored(research.get("discovery", []), profile):
        area = c["area"] or c["category"]
        if c["source"]["url"] in taken or area in areas:
            continue
        if any(cosine(c["vector"], t["vector"]) >= DUPLICATE for t in top):
            continue
        disc.append(c)
        areas.add(area)
        if len(disc) == DISCOVERY:
            break

    give_rarity(top)
    for c in disc:
        c["rarity"] = "rare"
        c["discovery"] = True

    cards = top + disc
    for i, c in enumerate(cards, 1):
        c["number"] = i
    ordered = [{"number": c.pop("number"), **c} for c in cards]
    return {"model": MODEL_NAME, "date": research["date"], "cards": ordered,
            "info": {"apps": research.get("apps", [])[:5]}}


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] == "mix":
        count = int(args[args.index("--count") + 1]) if "--count" in args else 5
        research = json.loads(Path(args[1]).read_text(encoding="utf-8"))
        deck = mix(load_deck(), research, load_profile(), count)
    elif len(args) == 1:
        research = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        deck = build(research, load_profile())
    else:
        sys.exit(__doc__)
    save_deck(deck, DECK_PATH)
    for c in deck["cards"]:
        print(f"{c['number']:>3}  {group_of(c):4} {round(c['score'] * 100):>3}%  {c['rarity']:9}  "
              f"{c['tag']:9}  {c['headline']}")
    print(f"     + info card: {len(deck['info']['apps'])} applications")


if __name__ == "__main__":
    main()
