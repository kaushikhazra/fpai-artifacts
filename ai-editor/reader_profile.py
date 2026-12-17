"""The reader's profile: what they say they care about (explicit), and later
what their reading shows (implicit).

profile.json, next to this script:

    {
      "model": "BAAI/bge-small-en-v1.5",
      "explicit": [
        {"name": ..., "description": ..., "kind": "like" | "dislike",
         "group": "ai" | "wow" | ..., "rating": 0-5, "vector": [...]}
      ],
      "implicit": {
        "step": 0.1,                    # how far one reaction moves the taste
        "vectors": {"ai": [...], ...},  # per group: running sum of +step*story (like), -step*story (dislike)
        "reactions": [{"date", "card", "group", "headline", "reaction"}]
      }
    }

Groups: the reader's interests can be far apart (AI research, World of Warcraft).
One taste averaged over both would point between them and fit neither, so each
group has its own taste and its own dislikes, and a story is scored only within
its own group. A topic or story with no group is "ai".

A like's rating is how much the reader cares; it weights the taste vector.
A dislike's rating is how hard to push matching stories down. Dislikes stay out
of the taste vector. They only cost a story points when the story looks more
like the dislike than like the reader's taste (see score()).

The taste used for scoring a group is its explicit taste plus its implicit vector.
Reactions come from cards in deck.json, by card number.

Usage:
    python reader_profile.py set "<name>" --description "<one sentence>" --rating 4
    python reader_profile.py set "<name>" --rating 2          # change the rating only
    python reader_profile.py set "<name>" -d "..." -r 5 --dislike
    python reader_profile.py set "<name>" -d "..." -r 5 --group wow
    python reader_profile.py remove "<name>"
    python reader_profile.py list
    python reader_profile.py taste [--group ai] [--json]       # a group's explicit taste vector
    python reader_profile.py score "<story text>" [--group ai] # how close a story is to the group's taste
    python reader_profile.py react <card number> like|dislike  # the reader reacts to a card
"""
import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROFILE_PATH = HERE / "profile.json"
MODEL_NAME = "BAAI/bge-small-en-v1.5"
# Model weights are durable tool data, kept outside the repo; override with the env var.
MODEL_CACHE = Path(os.environ.get("AI_EDITOR_MODEL_CACHE", Path.home() / ".ai-editor" / "models"))
MAX_RATING = 5
KINDS = ("like", "dislike")
REACTIONS = ("like", "dislike")
DEFAULT_STEP = 0.1  # one reaction nudges; the explicit taste is ~10x this size
DEFAULT_GROUP = "ai"

_model = None


def embed(text: str) -> list[float]:
    """Embed one piece of text with the local CPU model (downloaded on first use)."""
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(MODEL_NAME, cache_dir=str(MODEL_CACHE))
    return [float(x) for x in next(iter(_model.embed([text])))]


def load_profile(path: Path = PROFILE_PATH) -> dict:
    if not path.exists():
        return {"model": MODEL_NAME, "explicit": [], "implicit": {}}
    profile = json.loads(path.read_text(encoding="utf-8"))
    if profile.get("model", MODEL_NAME) != MODEL_NAME:
        sys.exit(f"profile.json was embedded with {profile['model']}, this script uses {MODEL_NAME}")
    profile.setdefault("explicit", [])
    profile.setdefault("implicit", {})
    return profile


def implicit_of(profile: dict) -> dict:
    """The implicit section, with its fields filled in. A profile from before
    groups kept one "vector"; every reaction then was on an AI card, so it
    becomes the "ai" group's vector."""
    imp = profile.setdefault("implicit", {})
    imp.setdefault("step", DEFAULT_STEP)
    vectors = imp.setdefault("vectors", {})
    old = imp.pop("vector", None)
    if old is not None:
        vectors.setdefault(DEFAULT_GROUP, old)
    imp.setdefault("reactions", [])
    return imp


def group_of(item: dict) -> str:
    return item.get("group") or DEFAULT_GROUP


def save_profile(profile: dict, path: Path = PROFILE_PATH) -> None:
    path.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def find_topic(profile: dict, name: str) -> dict | None:
    key = name.strip().casefold()
    return next((t for t in profile["explicit"] if t["name"].casefold() == key), None)


def set_topic(profile: dict, name: str, description: str | None = None, rating: int | None = None,
              kind: str | None = None, group: str | None = None) -> dict:
    """Add a topic, or update one. The vector is recomputed only when the description changes.
    A new topic is a like unless kind says otherwise."""
    if rating is not None and not 0 <= rating <= MAX_RATING:
        raise ValueError(f"rating must be 0..{MAX_RATING}, got {rating}")
    if kind is not None and kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}, got {kind}")
    topic = find_topic(profile, name)
    if topic is None:
        if description is None or rating is None:
            raise ValueError(f"new topic '{name}' needs both a description and a rating")
        topic = {"name": name.strip(), "description": description.strip(), "kind": kind or "like",
                 "group": group or DEFAULT_GROUP, "rating": rating, "vector": embed(description.strip())}
        profile["explicit"].append(topic)
        return topic
    if kind is not None:
        topic["kind"] = kind
    if group is not None:
        topic["group"] = group
    if description is not None and description.strip() != topic["description"]:
        topic["description"] = description.strip()
        topic["vector"] = embed(topic["description"])
    if rating is not None:
        topic["rating"] = rating
    return topic


def remove_topic(profile: dict, name: str) -> bool:
    topic = find_topic(profile, name)
    if topic is not None:
        profile["explicit"].remove(topic)
    return topic is not None


def kind_of(topic: dict) -> str:
    return topic.get("kind", "like")


def explicit_taste_vector(profile: dict, group: str = DEFAULT_GROUP) -> np.ndarray | None:
    """Rating-weighted average of the group's liked topics' vectors. None when it has no like above 0."""
    topics = [t for t in profile["explicit"]
              if kind_of(t) == "like" and t["rating"] > 0 and group_of(t) == group]
    if not topics:
        return None
    vectors = np.array([t["vector"] for t in topics], dtype=np.float32)
    weights = np.array([t["rating"] for t in topics], dtype=np.float32)
    return (weights[:, None] * vectors).sum(axis=0) / weights.sum()


def taste_vector(profile: dict, group: str = DEFAULT_GROUP) -> np.ndarray | None:
    """The taste used for scoring a group: its explicit taste plus its implicit vector."""
    explicit = explicit_taste_vector(profile, group)
    implicit = implicit_of(profile)["vectors"].get(group)
    if implicit is None:
        return explicit
    implicit = np.asarray(implicit, dtype=np.float32)
    return implicit if explicit is None else explicit + implicit


def react(profile: dict, card: dict, reaction: str, on: str | None = None) -> dict:
    """The reader likes or dislikes a card: add (like) or subtract (dislike) the
    story's vector, times the step, into the implicit vector, and log it."""
    if reaction not in REACTIONS:
        raise ValueError(f"reaction must be one of {REACTIONS}, got {reaction}")
    imp = implicit_of(profile)
    group = group_of(card)
    sign = 1.0 if reaction == "like" else -1.0
    nudge = sign * imp["step"] * np.asarray(card["vector"], dtype=np.float32)
    current = imp["vectors"].get(group)
    current = np.zeros_like(nudge) if current is None else np.asarray(current, dtype=np.float32)
    imp["vectors"][group] = [float(x) for x in current + nudge]
    entry = {"date": on or date.today().isoformat(), "card": card["number"], "group": group,
             "headline": card["headline"], "reaction": reaction}
    imp["reactions"].append(entry)
    return entry


def cosine(a, b) -> float:
    a, b = np.asarray(a, dtype=np.float32), np.asarray(b, dtype=np.float32)
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


def score(profile: dict, story_vector, group: str = DEFAULT_GROUP) -> float:
    """How close a story is to the reader's taste, after dislikes.

    Only the story's own group counts. Start from the cosine to the group's
    taste vector (explicit plus implicit). For each dislike the story looks
    more like than it looks like the taste, subtract that gap, scaled by the
    dislike's rating out of 5. Stories that look like no dislike are untouched.
    """
    taste = taste_vector(profile, group)
    if taste is None:
        raise ValueError(f"no taste yet for group '{group}': nothing to score against")
    like = cosine(story_vector, taste)
    penalty = 0.0
    for t in profile["explicit"]:
        if kind_of(t) == "dislike" and t["rating"] > 0 and group_of(t) == group:
            gap = cosine(story_vector, t["vector"]) - like
            penalty = max(penalty, t["rating"] / MAX_RATING * max(0.0, gap))
    return like - penalty


def main() -> None:
    parser = argparse.ArgumentParser(description="The reader's profile for the AI Editor.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_set = sub.add_parser("set", help="add or update a topic")
    p_set.add_argument("name")
    p_set.add_argument("--description", "-d")
    p_set.add_argument("--rating", "-r", type=int)
    kind = p_set.add_mutually_exclusive_group()
    kind.add_argument("--dislike", dest="kind", action="store_const", const="dislike",
                      help="push stories like this down")
    kind.add_argument("--like", dest="kind", action="store_const", const="like")
    p_set.add_argument("--group", "-g", help=f"interest group (default {DEFAULT_GROUP} for a new topic)")
    p_rm = sub.add_parser("remove", help="remove a topic")
    p_rm.add_argument("name")
    sub.add_parser("list", help="list the topics")
    p_taste = sub.add_parser("taste", help="the explicit taste vector")
    p_taste.add_argument("--json", action="store_true", help="print the vector itself")
    p_taste.add_argument("--group", "-g", default=DEFAULT_GROUP)
    p_score = sub.add_parser("score", help="score a story's text against the taste")
    p_score.add_argument("text")
    p_score.add_argument("--group", "-g", default=DEFAULT_GROUP)
    p_react = sub.add_parser("react", help="the reader likes or dislikes a card in deck.json")
    p_react.add_argument("card", type=int, help="the card number")
    p_react.add_argument("reaction", choices=REACTIONS)
    args = parser.parse_args()

    profile = load_profile()
    if args.cmd == "set":
        try:
            topic = set_topic(profile, args.name, args.description, args.rating, args.kind, args.group)
        except ValueError as e:
            sys.exit(str(e))
        save_profile(profile)
        print(f"set: {topic['name']} ({group_of(topic)}, {kind_of(topic)}, rating {topic['rating']}, "
              f"{len(topic['vector'])}-dim vector)")
    elif args.cmd == "remove":
        if not remove_topic(profile, args.name):
            sys.exit(f"no topic named '{args.name}'")
        save_profile(profile)
        print(f"removed: {args.name}")
    elif args.cmd == "list":
        if not profile["explicit"]:
            print("no topics yet")
        for t in sorted(profile["explicit"], key=lambda t: (group_of(t), kind_of(t) != "like", -t["rating"])):
            print(f"{group_of(t):4} {kind_of(t):7} [{t['rating']}] {t['name']}: {t['description']}")
    elif args.cmd == "taste":
        vec = explicit_taste_vector(profile, args.group)
        if vec is None:
            sys.exit(f"no rated likes in group '{args.group}': its explicit taste vector is empty")
        if args.json:
            print(json.dumps([round(float(x), 6) for x in vec]))
        else:
            rated = [t for t in profile["explicit"]
                     if kind_of(t) == "like" and t["rating"] > 0 and group_of(t) == args.group]
            print(f"explicit taste vector: {len(vec)} dims, from {len(rated)} topics "
                  f"(total weight {sum(t['rating'] for t in rated)})")
            for t in sorted(rated, key=lambda t: -cosine(t["vector"], vec)):
                print(f"  {cosine(t['vector'], vec):.3f}  [{t['rating']}] {t['name']}")
    elif args.cmd == "score":
        try:
            print(f"{score(profile, embed(args.text), args.group):.3f}")
        except ValueError as e:
            sys.exit(str(e))
    elif args.cmd == "react":
        import deck as deck_mod
        card = deck_mod.find_card(deck_mod.load_deck(), args.card)
        if card is None:
            sys.exit(f"no card {args.card} in deck.json")
        entry = react(profile, card, args.reaction)
        save_profile(profile)
        print(f"{entry['reaction']}d card {entry['card']}: {entry['headline']}")


if __name__ == "__main__":
    main()
