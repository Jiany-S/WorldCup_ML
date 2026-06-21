# Optional API Setup

The default project workflow does not require API keys. Tests, sample smoke runs, and match-only final runs must work without tokens.

## Rules

- Codex cannot create accounts, accept terms, or configure user accounts.
- Create any external accounts manually.
- Store tokens only in a local `.env` file or shell environment.
- Never commit `.env` or API keys.
- API sources are optional and must cache raw responses under `data/raw/`.
- Model runs read local processed files only; they do not fetch online data.
- Do not use betting, odds, or prediction-market sources.

## Environment Variables

Use `.env.example` as the local template:

```bash
SPORTMONKS_API_TOKEN=
FOOTBALL_DATA_API_TOKEN=
FOOTYSTATS_API_TOKEN=
```

Copy those names into a local `.env` if needed. `.env` is ignored by git.

## Optional Sources

- Sportmonks: optional players, squads, clubs, statistics, and xG only if the paid add-on is available.
- football-data.org: optional competitions, teams, matches, and accessible person-match participation.
- FootyStats: secondary broad-coverage source only after exact fields are verified.
- FBref and Understat via `soccerdata`: optional scraper/cache sources for player season stats and xG/xA where available.

Install optional player-source dependencies only when needed:

```bash
pip install -r requirements-player.txt
```
