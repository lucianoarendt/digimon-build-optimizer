<p align="right"><b>English</b> · <a href="README.pt-BR.md">Português</a></p>

<p align="center">
  <img src="docs/img/preview.png" alt="DigiRoute: Nokia, Yuuko, Kyoko and Mirei" width="100%">
</p>

<img src="https://static.wikia.nocookie.net/digimon/images/1/1c/King_Drasil_%28Time_Stranger%29_b.jpg/revision/latest" alt="King Drasil" width="130" align="right">


**DigiRoute** (formerly Digimon Build Optimizer): a Digimon build optimizer using A*. It starts with
**Digimon Story Cyber Sleuth: Complete Edition**, and the architecture is ready for other games (e.g. Time Stranger).

**🌐 Use it online: [digimon-build-optimizer.onrender.com](https://digimon-build-optimizer.onrender.com)** (in English; in Portuguese: [/pt](https://digimon-build-optimizer.onrender.com/pt)). Render free plan: the first visit after it has been idle takes about 30-60 s to wake up; after that, a build like the example below comes out in under 1 s.

An example of the question the optimizer answers:

> I want a Lilithmon with 200 ABI and the skills Acceleration Boost, Mental Charge, Safety Guard and
> Spirit Drain. Which path of digivolutions/de-digivolutions costs the least EXP, without going through any
> Digimon that needs more than X CAM (unless it is mandatory)?

<p align="center">
  <img src="https://media.tenor.com/5W8Z9j4ep5kAAAAC/lilithmon-ojo.gif" alt="Lilithmon" width="380">
</p>


## Roadmap

<p align="center">
  <img src="https://media.tenor.com/OCJZuz2ew9UAAAAd/digimon-evolution.gif" alt="Gabumon digivolving" width="360">
</p>

1. **Database** (done): species, stages, evolutions, requirements (level, stats, ABI, CAM),
   inheritable skills by level and EXP curves, in `src/digimon_optimizer/games/cyber_sleuth_ce/data/`.
2. **A\* in Python (CLI)** (done): state = (Digimon, ABI, max level bonus, learned skills);
   cost = total EXP; the CAM limit only goes up when mandatory. Heuristic = exact cost of the relaxed
   problem (no ABI and no max level), computed with a reverse Dijkstra.
3. **Web service** (done): API (FastAPI) + site in English (default) and Portuguese (`/pt`), with a
   language switch in the footer. Details in [The site](#the-site).
4. **Fast search** (done): heuristic computed by ABI layers and a cache between requests; the example
   Lilithmon went from ~19 s to ~0.13 s on a PC and from ~4 min to under 1 s on Render.
5. **Simpler paths** (done): in battles mode, among paths with the same battles and the same switches, the
   one going through fewer different Digimon wins. Details in [How the search works](#how-the-search-works).

## The site

<p align="center">
  <img src="docs/img/otimizador.gif" alt="The site's optimizer computing a build" width="720">
</p>

| Page | English | Portuguese | What it does |
|---|---|---|---|
| Home | `/` | `/pt` | Overview with a clip of each tool (recorded in English, light theme) and the Sistermon chasing Huckmon at the end |
| Optimizer | `/optimizer` | `/pt/otimizador` | Target, ABI, skills, CAM and starting Digimon; shows the path graph (double arrow for back-and-forth, level and CAM on the arrows) and the step-by-step |
| Skills | `/skills` | `/pt/skills` | Recommends inheritable skills for a Digimon from presets and sends them to the optimizer |
| Evolution tree | `/evolution-tree` | `/pt/arvore` | Browse digivolutions and de-digivolutions, with requirements and base and level 99 stats |
| Where to grind | `/grinding` | `/pt/onde-upar` | Best places to level up per chapter (Cyber Sleuth and Hacker's Memory) |

Highlights:

- **Battles mode by default**: the optimizer starts minimizing the number of battles at 45,000 EXP
  each (late game, e.g. Kowloon Lv. 5 with PlatinumNumemon and Tactician USBs). Ties go to fewer switches,
  then fewer different Digimon (a simpler graph), and only then less EXP. You can switch to "EXP only" or
  EXP + a cost per switch.
- **Digimon picker** with search (accent-insensitive), keyboard, touch and each Digimon's icon; works
  on phones, where the native `<datalist>` barely shows options. Other fields use numbers with − and +,
  segmented options and toggles. Icons also show up in the step-by-step, saved builds, the path graph
  and the tree.
- **No path?** When the target is only reachable with an item, quest or DNA, a button unlocks those
  evolutions and searches again.
- **Editable skill presets**: create, duplicate, rename, delete and pick the default ATK and INT preset.
  Saved in the browser.
- **Saved builds** in the browser (localStorage), reopened without recomputing.
- **"Calculating" animation**: Ciel and Blanc chasing Huckmon (GSAP).
- **Abuse protection**: each search has a time limit, at most 2 run at once and each IP gets 10 new
  searches per minute (blocked IPs are logged only as a hash).
- Old Portuguese links (`/otimizador`, `/onde-upar`, `/arvore`, `/?alvo=`) go to `/pt/...`;
  whoever picked Portuguese in the footer gets Portuguese again when opening `/`.

## Structure

<img src="https://media.tenor.com/BZshIGM2H10AAAAd/digimon-digimon-cyber-sleuth.gif" alt="Yuuko Kamishiro" width="260" align="right">

```
src/digimon_optimizer/
  core/models.py               # common model (Species, GameData), nothing game-specific
  core/rules.py                # GameRules interface each game implements
  core/search.py               # A* (and edge/training cache between requests)
  core/fast.py                 # bridge to the Rust core
  core/present.py              # grouped steps and the path graph
  games/__init__.py            # game registry: load_game("cyber_sleuth_ce")
  games/cyber_sleuth_ce/       # Cyber Sleuth CE data and rules
  grinding/                    # "Where to grind": grind spots per chapter (CS and HM), separate from the optimizer
  skill_reco.py                # skill recommender and default presets
  cli.py
  web/app.py                   # FastAPI: pages and API
  web/i18n.py                  # English and Portuguese texts and routes
  web/templates/               # pages (home, optimizer, skills, tree, where to grind)
  web/static/                  # JS, CSS, Digimon icons (img/digimon/), clips and images
search-rs/                     # A* core in Rust (src/simplify.rs: paths with fewer Digimon)
scripts/build_cyber_sleuth_ce_data.py   # regenerates the JSON from the sources
docs/regras-cyber-sleuth.md             # mechanics used and what is still unconfirmed
tests/
```

Code comments and internal docs are in Portuguese. To add a game: create `games/<game>/` with `load()`
(returns `GameData`) and `make_rules()` (implements `GameRules`) and register it in `games/__init__.py`.
See [CONTRIBUTING.md](CONTRIBUTING.md).

## Running

<p align="center">
  <img src="https://media.tenor.com/mfaSIVVHQSIAAAAd/digimon-digimon-cyber-sleuth.gif" alt="Nokia Shiramine" width="340">
</p>

The A* runs in a Rust core (`search-rs/`), called from Python. Without the binary, Python uses its own
implementation (much slower and without battles mode). Rebuild it after updating the repository: Python and
the binary must be from the same version.

```
cargo build --release --manifest-path search-rs/Cargo.toml
pip install -e .[dev]
pytest

python -m digimon_optimizer.cli --target Lilithmon --abi 200 --cam 100 \
    --skill "Acceleration Boost" --skill "Mental Charge" --skill "Safety Guard" --skill "Spirit Drain"
```

Options: `--start Agumon --start-abi 10` (starting Digimon; default is the closest Baby),
`--step-cost 1000` (extra EXP cost per species switch, avoids hundreds of ABI farming cycles;
0 = EXP only), `--exp-per-battle 45000` (late game: minimizes the number of battles, each giving that EXP,
then the switches, the different Digimon and, last, the EXP), `--weight 1.0` (weighted A*; 1.0 guarantees the optimum), `--allow-special` (accepts
item/quest/DNA evolutions), `--json`.

### Web service

<img src="https://media.tenor.com/IDAo1CPkMCMAAAAd/victory-pose-alphamon.gif" alt="Alphamon" width="260" align="right">

```
pip install -e .[web]
uvicorn digimon_optimizer.web.app:app --reload     # http://localhost:8000
```

Or with Docker (builds the Rust core too):

```
docker build -t digimon-build-optimizer .
docker run -p 8000:8000 digimon-build-optimizer
```

The image listens on `$PORT` (default 8000), as Render and other platforms expect.

### Hosting on Render (free)

<img src="https://static.wikia.nocookie.net/digimon/images/9/9f/Kyoko_Kuremi_b.jpg/revision/latest" alt="Kyoko Kuremi" width="110" align="right">

`render.yaml` describes the service (Docker, free plan). On Render: **New > Blueprint**, pick this
repository and confirm. Every push to `main` deploys again. The free plan sleeps after ~15 min without
visits (the first visit after that takes about 30-60 s) and has only 0.1 CPU, about 10x slower than a
PC core. To measure something similar locally: `docker run --cpus=0.1 -m 512m ...`.

Optional environment variables: `SEARCH_TIMEOUT` (seconds per search, default 20), `SEARCH_CONCURRENCY`
(searches at once, default 2), `LOG_IP_KEY` (secret for the IP hash in the block log).

API: `GET /api/games`, `GET /api/{game}/species`, `GET /api/{game}/evolutions`, `GET /api/{game}/skills`,
`POST /api/{game}/optimize`, `GET /api/skill-presets`, `POST /api/{game}/recommend-skills`
(interactive docs at `/docs`). The optimizer, skills and grinding accept `?lang=en` or `?lang=pt` (default `pt`) for names and messages.

On startup, the server precomputes the search cache in the background, so the first request is already fast.

<p align="center">
  <img src="https://media.tenor.com/AjuNYIXWZMQAAAAd/special-attack-digimon-special-attack.gif" alt="MetalGarurumon" width="360">
</p>

The **Where to grind** page: pick Cyber Sleuth or Hacker's Memory and the chapter, and it lists the
unlocked places with the most EXP per enemy (and the total with PlatinumNumemon and Tactician USBs),
what opens soon and tips for that point of the game. API: `GET /api/grinding` and
`GET /api/grinding/{cyber_sleuth|hackers_memory}?chapter=8&platinum_numemon=3&tactician_usbs=9`.

<p align="center">
  <img src="https://media.tenor.com/rwanYxzlU7kAAAAd/lilithmon.gif" alt="Lilithmon" width="320">
</p>

Examples (Lilithmon with Acceleration Boost, Mental Charge, Safety Guard and Spirit Drain, CAM 100; the
first three are exact optimums and, in the last one, battles and switches are the minimum; time of the whole command on a PC, including starting Python):

| Example | Mode | Result | Time |
|---|---|---|---|
| [lilithmon-200-abi.txt](examples/lilithmon-200-abi.txt) | ABI 200, EXP only | 521,511 EXP, 289 switches | ~0.4 s |
| [lilithmon-200-abi-custo-por-troca.txt](examples/lilithmon-200-abi-custo-por-troca.txt) | ABI 200, 1000 per switch | 533,861 EXP, 81 switches | ~0.4 s |
| [lilithmon-abi-0.txt](examples/lilithmon-abi-0.txt) | ABI 0, 1000 per switch | 525,575 EXP, 37 switches | ~0.4 s |
| [lilithmon-abi-0-late-game.txt](examples/lilithmon-abi-0-late-game.txt) | ABI 0, 45,000 EXP per battle | 23 battles, 15 switches, 14 Digimon | ~0.4 s |


## How the search works

<p align="center">
  <img src="https://media.tenor.com/rozlXoSDE8UAAAAd/digimon-story-time-stranger-imperialdramon.gif" alt="Imperialdramon" width="360">
</p>

- State: (species, learned target skills, ABI, max level bonus). Cost: EXP + cost per switch
  (or battles). Dominated states (same place, less ABI, lower max level and higher cost) are discarded.
- Heuristic: exact cost of the relaxed problem without max level, over (species, skills, ABI). It is
  admissible and nearly exact: the A* expands only a few dozen states beyond the path.
- Since ABI never decreases, the heuristic is computed by ABI layers, top down, instead of a reverse
  Dijkstra over every state. Same values (checked state by state) and ~150x faster: it was 6 to 20 s for
  Lilithmon, now ~0.13 s.
- Dominated levels of each switch are discarded before the search, and CAM limits where the target is
  not even reachable are skipped without building the search.
- **Battles mode**: the criteria apply in this order: battles, switches, different Digimon, EXP. The number of
  different Digimon depends on the whole path, so it does not fit in the A* cost. The search has three stages:
  1. an A* with only battles and switches finds the minimum of both;
  2. a beam search, limited to that minimum, looks for a small set of Digimon that still gets there;
  3. the full A* runs with only those Digimon and picks the path with the least EXP.

  Battles and switches are always the minimum. The number of Digimon is the best found within a fixed work
  limit, not guaranteed to be the smallest possible, and total EXP may go up a little in exchange. Example:
  Lilithmon with ABI 200 and 5 skills went from 26 to 20 Digimon, with the same 31 battles and 35 switches
  and 0.8% more EXP. The EXP modes do not have this tiebreaker.
- On the server, edges, training and digivolution levels are cached between requests.

## Data sources

<img src="https://static.wikia.nocookie.net/digimon/images/9/9a/Nokia_Shiramine_b.jpg/revision/latest" alt="Nokia Shiramine" width="110" align="right">

Grind spots (EXP per enemy and each area's chapter), cited in `grinding/data.py`: GameFAQs walkthroughs
by Draken70 (Cyber Sleuth), Jadebell and vreaper (Hacker's Memory).

Tables extracted from the game files by the community:

- [tshadowknight/DigiPathFinder_standalone](https://github.com/tshadowknight/DigiPathFinder_standalone):
  evolutions, requirements, inheritable skills by level and names. Also the Digimon icons
  (`static/img/digimon/<id>.webp`, from `game_data/unpacked/images/converted/ui_chara_icon_1<id>.png`,
  flipped upright and converted to WebP). The images belong to Bandai Namco, used as on any fan site.
- [caiocerqueira023-svg/vbhelper](https://github.com/caiocerqueira023-svg/vbhelper) (MIT):
  each species' EXP curve and EXP tables (`experience_table.mbe`).
- Cross-checked against the spreadsheet from [Apoppiti93/DSCSCE_Companion](https://github.com/Apoppiti93/DSCSCE_Companion):
  317 of 325 Digimon with identical requirements; the differences look like typos in the spreadsheet.

Site animations with [GSAP](https://gsap.com/) (`static/vendor/gsap.min.js`).

Digimon is a trademark of Bandai Namco. Fan project, non-commercial.

The code is under the [MIT license](LICENSE). Game data, icons and art belong to Bandai Namco and are not
covered by that license.

<p align="center">
  <img src="https://media.tenor.com/ScrHcV7TWssAAAAd/digimon-digimon-cyber-sleuth.gif" alt="Nokia" width="300">
  <img src="https://media.tenor.com/x7XN-eAAh-wAAAAd/beelzemon-digimon.gif" alt="Beelzemon" width="300">
</p>

<sub>GIFs hosted on Tenor and official art on the DigimonWiki (Fandom); no third-party file is in the repository.</sub>


<p align="center">
  <img src="docs/img/perseguicao.gif" alt="Sistermon Ciel and Sistermon Blanc chasing Huckmon" width="640">
</p>
