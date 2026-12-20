# Contributing to DigiRoute

Thanks for helping! Bug reports, ideas and pull requests are all welcome.

## Bugs and ideas

- Use the **Report a problem** link on the site, or open an [issue](https://github.com/lucianoarendt/digimon-build-optimizer/issues).
- Security problems: follow [SECURITY.md](SECURITY.md) (private report, never a public issue).
- New here? Look for issues labeled [`good first issue`](https://github.com/lucianoarendt/digimon-build-optimizer/labels/good%20first%20issue).

## Running it locally

Needs Python 3.11+ and Rust (for the fast search engine).

```bash
pip install -e ".[dev]"                                        # tests + web
cargo build --release --manifest-path search-rs/Cargo.toml     # A* search binary
uvicorn digimon_optimizer.web.app:app --reload                 # site at http://localhost:8000
pytest                                                         # ~5 s
ruff check src tests scripts && mypy                           # lint and types
```

Code, comments and internal docs are in Portuguese; game names (Digimon, skills, ABI, CAM) stay in
English. Writing in English in an issue or PR is perfectly fine. See [CLAUDE.md](CLAUDE.md) and
[docs/](docs/) for the architecture.

## Project rules

- **Every site text exists in Portuguese and English** (`src/digimon_optimizer/web/strings.py`).
- **`pytest` must pass**, including the test that checks the Rust and Python searches agree.
  A change to the A* goes into both `core/search.py` and `search-rs/src/main.rs`.
- **A change to the optimizer's result** (EXP cost, ABI, CAM, evolution requirements, game data)
  needs an example that proves it is right: a test, or an in-game check described in the PR.
- `game_data.json` is generated: do not edit it by hand, regenerate it with
  `scripts/build_cyber_sleuth_ce_data.py`.
- A static file in a **new folder** must be added to `package-data` in `pyproject.toml`
  (otherwise it is missing on the deployed site).
- Changed CSS or `combo.js`: bump `CSS_VERSION` in `web/i18n.py`. Changed other JS: bump its `?v=`.

## Sending a change

1. Create a branch named after the feature (`feature/<name>`).
2. Open a pull request to `main` describing what changed and how you tested it.
3. `main` deploys automatically, so every change goes through a PR.

## Data sources

Game data comes from [DigiPathFinder](https://github.com/tshadowknight/DigiPathFinder_standalone) and
the GameFAQs guides by Draken70 (Cyber Sleuth), Jadebell and vreaper (Hacker's Memory). See the README
for full credits.
