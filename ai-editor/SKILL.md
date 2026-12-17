---
name: ai-editor
description: A personal news editor. Use when the user asks for their news deck or today's news, reacts to a card ("I like card 2", "not card 3"), or adds, changes or removes an interest. Finds stories for the user's interests, scores each against their taste, and shows the best as numbered quest cards on a local page.
---

# AI Editor

Run every command from this skill's folder. In the commands below, `python` means the Python inside this folder's `.venv` (`.venv/Scripts/python.exe` on Windows, `.venv/bin/python` on macOS and Linux).

## 1. Set up

**Goal:** a working Python environment, once.

- Create the environment: `python -m venv .venv` (use the system Python for this one command).
- Install: `python -m pip install -r requirements.txt`.
- The first command that embeds text downloads a small embedding model (CPU only) into `~/.ai-editor/models`. Set `AI_EDITOR_MODEL_CACHE` to put it elsewhere.
- Check: `python -c "import fastembed, numpy"` runs without an error.

## 2. Build the profile by chat

**Goal:** the user's interests in `profile.json`, in their own words.

- If `python reader_profile.py list` shows topics, read them back and ask what to change. Otherwise start fresh.
- Ask what the user follows and what they do not want. One topic at a time. Do not guess a topic.
- For each topic, get a one-sentence description and a rating from 0 to 5. For a like, the rating is how much the user cares. For a dislike, it is how hard to push matching stories down.
- Save a like: `python reader_profile.py set "<name>" --description "<one sentence>" --rating 4`
- Save a dislike: `python reader_profile.py set "<name>" -d "<one sentence>" -r 5 --dislike`
- Change only a rating: `python reader_profile.py set "<name>" --rating 2`
- Remove a topic: `python reader_profile.py remove "<name>"`
- Interests that are far apart (for example AI research and a game) each get their own group: add `--group <group>` to every topic in it. A topic with no group is in `ai`. Each group has its own taste and is scored on its own.
- Read it back to the user: `python reader_profile.py list`.

## 3. Research

**Goal:** a file of real stories, each one checked against the page it came from.

- For each liked topic with a high rating, run a web search for the last few days. Add one or two discovery searches on the wider subject, outside the user's topics.
- Open and read every page you use. A headline alone is not a source.
- Write `research/<date>.json` (date as `YYYY-MM-DD`):
  `{"date": "...", "stories": [story, ...], "discovery": [story, ...], "apps": [app, ...]}`
- A story has: `headline`, `description` (two or three sentences, only what the page says), `source_name`, `url`, `date`, `category`, `breakthrough` (true or false), `also_covered_by` (list of URLs, may be empty), `evidence` (a verbatim quote from the page), and optionally `figure` and `area`.
- `category` picks the card's badge: `model-development`, `agentic-engineering`, `harness`, `memory`, `security`, `government-or-provider`, `hardware`, `robotics`, `science`, `research`, or a name of your own for the badge `compass`.
- `figure` is the picture at the top of the card. Its `type` is one of `bars`, `stat`, `compare`, `flow`, `ledger`, `cast`, `layers`, `exchange`, `timeline`. Copy the shape from a story in `research/2026-12-17.json`. Use only numbers and names the page gives.
- Never invent a fact, a number, a quote or a URL. If a page does not say it, the card does not say it.
- For a second group, write `research/<date>-<group>.json` as `{"date": "...", "group": "<group>", "stories": [story, ...]}`.

## 4. Build the deck, serve it, open it

**Goal:** the user sees today's cards.

- Build: `python build_deck.py research/<date>.json`. It scores each story, keeps the top 8 plus 2 discovery stories, sets each card's rarity, and writes `deck.json`.
- Mix in another group: `python build_deck.py mix research/<date>-<group>.json --count 5`. Its best stories are spread evenly through the deck and the cards are renumbered.
- Serve: `python -m http.server 8765 --bind 127.0.0.1` (leave it running; the page reads `deck.json`, so it will not work from a file path).
- Open `http://127.0.0.1:8765/deck.html`, or tell the user to.
- Card colour is rarity: red is a breakthrough in the top quarter of scores, green is at or above the median or covered by more than one outlet, grey is the rest of the top eight, purple is a discovery pick.

## 5. Reactions

**Goal:** the next deck follows what the user just said about the cards.

- "I like card 2": `python reader_profile.py react 2 like`
- "Not card 3" or "I don't like card 3": `python reader_profile.py react 3 dislike`
- Each reaction moves the user's taste one small step, in the card's group. Card numbers are the ones on the page.
- After the reactions, rebuild from the same research file so the cards are re-scored and re-ranked: `python build_deck.py research/<date>.json` (and the `mix` command again for each other group). Tell the user which cards moved.
- To see what the taste now is: `python reader_profile.py taste` (add `--group <group>` for another group).

## 6. The apps info card

**Goal:** the user still hears about applications, without a card for each.

- Applications is a topic the user marked as a dislike, so those stories never get their own card.
- While researching, collect the five best applications people are building into `apps` in `research/<date>.json`. Each has `name`, `maker`, `line` (one sentence from the page), `source_name`, `url`, `date`, `evidence` (verbatim quote).
- `build_deck.py` puts them on one small info card at the end of the deck, headed "What the Guilds Are Building". Nothing else is needed.
- If the user does not dislike applications, leave `apps` out, and the info card is left out.
