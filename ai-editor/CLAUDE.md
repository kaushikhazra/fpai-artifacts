# ai-editor

A skill that finds news for one reader and shows it as fantasy quest cards.

| File | What it is |
|---|---|
| `SKILL.md` | The folder as a skill: the steps to set up, build the profile, research, build the deck, take reactions. Written for any agent; keep it in step with the scripts |
| `card.html` | The quest card design, SVG and CSS only. Rarity is `data-rarity` on `.card`: common, uncommon, rare, legendary |
| `profile.json` | The reader's profile: `explicit` topics (likes and dislikes, each with a vector) and `implicit` (step, vector, reaction log) |
| `reader_profile.py` | Adds/updates topics, computes the taste, scores a story, records a reaction to a card (`react <n> like\|dislike`) |
| `deck.json` | The cards the deck page renders: number, headline, description, source, vector (of headline + description) |
| `deck.py` | Adds cards to the deck, lists them, scores them against the taste |
| `card.css` | The card's look, shared by `card.html` and the deck page |
| `deck.html`, `deck.js` | The deck page: renders `deck.json` as numbered cards, then the applications info card. Needs http (it fetches `deck.json`) |
| `build_deck.py` | `research/<date>.json` → `deck.json`: embed, score, top 8 + 2 discovery, rarity, tag |
| `research/<date>.json` | What the researchers read: each story with its source URL, date and a verbatim evidence quote |

Rarity: red = breakthrough and in the top quarter of scores; green = at or above the median, or covered by more than one outlet; grey = the rest of the top 8; purple = the 2 discovery picks.

## Working here

- Python lives in `.venv` here: `.venv/Scripts/python.exe -m pip install -r requirements.txt`.
- Embeddings: fastembed, `BAAI/bge-small-en-v1.5`, CPU. The model downloads to `~/.ai-editor/models` (override with `AI_EDITOR_MODEL_CACHE`). Changing the model means re-embedding every topic; `profile.json` records which model it was built with.
- Implicit: a reaction adds (like) or subtracts (dislike) `step` (0.1) times the card's vector into `implicit.vector`, and logs date, card, headline, reaction. No fading yet. Scoring taste = explicit taste + implicit vector.
- **Groups**: interests far apart (AI, WoW) each get their own taste, implicit vector and dislikes; a story is scored only within its `group` (default `ai`). One averaged taste would point between them and fit neither. `build_deck.py mix research/<date>-<group>.json` spreads a group's top 5 evenly through the deck and renumbers it.
- Explicit taste = rating-weighted average of **liked** topics. A **dislike** never enters it; it only lowers a story's score when the story is closer to the dislike than to the taste, by that gap times rating/5.

## Rules for the news

- Every fact on a card comes from a page someone actually opened and read. Each story keeps its URL and a verbatim evidence quote in `research/`. Nothing is invented.
- At the end of the deck: **one small info card listing the top 5 applications people are building**. Applications is a dislike, so these stories never get their own cards; this one card is how they still show up.
