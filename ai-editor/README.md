# AI Editor

A personal news editor, built live in the episode [*AI Editor*](https://youtu.be/Oxt9UBGyYVo).

The AI reads the news for one reader. It keeps a profile of what the reader likes and dislikes, scores every story it finds against that taste, and shows the best ones as numbered fantasy quest cards. The reader reacts to a card with a like or a dislike, and the next deck is a little closer to what they meant.

## How it works

```
research/<date>.json   what the AI read: each story, its source URL, a verbatim quote as evidence
        │
        ▼
build_deck.py          embed each story, score it against the taste, take the top 8 plus 2 discovery picks
        │
        ▼
deck.json              the cards: number, headline, description, source, rarity
        │
        ▼
deck.html              the deck page: the numbered cards, then one info card
        │
        ▼
reader_profile.py      react <n> like|dislike  →  the taste moves; the next deck follows it
```

The card colour is its rarity: red is a breakthrough in the top quarter of scores, green is at or above the median or covered by more than one outlet, grey is the rest of the top eight, purple is a discovery pick.

Every fact on a card comes from a page the AI actually opened. Each story keeps its URL and the sentence it was taken from, so a card can be checked against its source.

## What is here

| | |
|---|---|
| [`card.html`](card.html), [`card.css`](card.css) | The quest card: SVG and CSS only. Rarity is `data-rarity` on the card |
| [`deck.html`](deck.html), [`deck.js`](deck.js) | The deck page. It reads `deck.json`, so it needs to be served over http |
| [`profile.json`](profile.json) | The reader's profile: topics they like and dislike, and what their reactions have added |
| [`reader_profile.py`](reader_profile.py) | Adds topics, computes the taste, scores a story, records a reaction |
| [`build_deck.py`](build_deck.py), [`deck.py`](deck.py) | Turn a research file into a deck, and list or score the cards in it |
| [`research/`](research/) | The day's research, with the evidence for every story |
| [`SKILL.md`](SKILL.md) | The folder as a skill: steps an AI agent follows to set up, build the user's profile, research, build the deck and take reactions |
| [`CLAUDE.md`](CLAUDE.md) | How an AI should work in this folder |

## Run it

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build_deck.py research/2026-12-17.json
.venv/bin/python -m http.server 8765
```

On Windows, use `python -m venv .venv` and run the scripts with `.venv\Scripts\python.exe` instead of `.venv/bin/python`.

Then open `http://127.0.0.1:8765/deck.html`. The first run downloads a small embedding model (`BAAI/bge-small-en-v1.5`, CPU only) into `~/.ai-editor/models`; set `AI_EDITOR_MODEL_CACHE` to put it elsewhere.

## Use it as a skill

Copy this folder into a `.claude/skills/` folder (so you have `.claude/skills/ai-editor/SKILL.md`) and ask your agent for your news deck. `SKILL.md` tells it what to do when you ask for the deck, react to a card, or add an interest.

## Make it yours

The profile in this folder is the one built in the episode. You do not need it. You need the habit that produced it.

1. **Say what you like and what you do not.** In your own words, one topic at a time, with a rating. A dislike matters as much as a like.
2. **Keep far-apart interests in separate groups.** One averaged taste points between them and fits neither. Each group gets its own taste and scores only its own stories.
3. **React to cards.** Each like or dislike nudges your taste a small step. Your profile is an output of the cards you reacted to, not a form you filled in.
4. **Ask for the source.** If a card has no URL and no quoted evidence, it does not belong in the deck.
