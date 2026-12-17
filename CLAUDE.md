# fpai-artifacts

The working code from the Forward Pass AI episodes. Each episode builds one thing with AI; that thing lives here so viewers can run it, change it, and build on it.

## How the repo is laid out

One folder per project. Each project is complete on its own: its scripts, its `requirements.txt`, its `README.md`, and its own `CLAUDE.md` that says what the project is and how to work in it.

```
fpai-artifacts/
├── CLAUDE.md        this file: the map
└── <project>/
    ├── CLAUDE.md    the project itself: read it before working there
    ├── README.md
    └── ...
```

| Project | What it is |
|---|---|
| `ai-painter/` | An agent that draws in Microsoft Paint with the real mouse and keyboard |
| `exchanging-style/` | A record of how an AI learned one person's hand-drawn style: pages, legend, how it read them, what it made. Knowledge, not code |
| `ai-editor/` | A personal news editor: finds stories for one reader, scores them against their taste, shows the best as quest cards |

## Working here

- **Before doing anything in a project, read that project's `CLAUDE.md`.** It holds the rules the project learned the hard way.
- **Projects stand alone.** No project imports another. If the user wants two projects to work together, that is their request to make, and the join is built for them, not assumed.
- **A project's folder never moves.** When a later episode continues a project, the work is added inside its folder. Each episode's state is a git tag: `<project>-ep<NNN>`.
- **A new project** gets a new folder with its own `CLAUDE.md`, `README.md` and `requirements.txt`, and a row in the table above and in `README.md`.
- **Never commit** virtual environments, caches, scratch folders, or `.claude/settings.local.json` (`.gitignore` covers these).
- **Paths are relative.** Every script finds its files relative to itself, so the repo works wherever it is cloned.
