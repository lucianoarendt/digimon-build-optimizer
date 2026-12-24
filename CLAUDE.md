# DigiRoute (repo digimon-build-optimizer)

Acha o caminho de digievoluções/devoluções que leva a um Digimon alvo com ABI e skills herdáveis
desejadas gastando menos EXP (ou menos batalhas). Hoje só Cyber Sleuth Complete Edition; a estrutura
aceita outros jogos. Site: FastAPI (PT e EN) hospedado no Render (Docker, plano free = 0,1 CPU).

## Stack

- Python 3.11+ (sem dependências no núcleo; `fastapi`/`uvicorn` só na web).
- Rust (`search-rs/`): binário `dbo-search` que faz o A*; o Python manda o problema em JSON pelo stdin.
- Frontend sem build: HTML com templates próprios, JS puro, CSS único.

## Mapa

| Onde | O quê |
|---|---|
| `src/digimon_optimizer/core/` | modelo (`models.py`), interface `GameRules` (`rules.py`), A* em Python (`search.py`), ponte Rust (`fast.py`), formatação do resultado (`present.py`) |
| `src/digimon_optimizer/games/<jogo>/` | dados (`data/game_data.json`, gerado) e regras de cada jogo |
| `src/digimon_optimizer/grinding/` | "Onde upar" (independente do otimizador) |
| `src/digimon_optimizer/skill_reco.py` | recomendador de skills |
| `src/digimon_optimizer/field_guide.py` | página Field Guide (o save é lido no navegador; formato em `games/cyber_sleuth_ce/save.py`) |
| `src/digimon_optimizer/web/` | `app.py` (rotas e API), `i18n.py` (render), `strings.py` (textos PT/EN), `templates/`, `static/` |
| `search-rs/src/main.rs` | A* em Rust (mesmo algoritmo do `search.py`) |
| `search-rs/src/simplify.rs` | modo batalhas: caminho com menos Digimons diferentes, mesmas batalhas e trocas |
| `scripts/` | gerar dados, inspecionar dados, mapa do repo |
| `docs/` | documentação sob demanda (abaixo) |

Documentação: `docs/ARCHITECTURE.md` (módulos, fluxos, API), `docs/busca.md` (A* e contrato JSON
Python↔Rust), `docs/dados.md` (formato do `game_data.json`), `docs/DECISIONS.md` (porquês),
`docs/regras-cyber-sleuth.md` (mecânicas do jogo).

## Comandos

```bash
pip install -e ".[dev]"                          # dev (testes + web)
cargo build --release --manifest-path search-rs/Cargo.toml   # binário do A*
pytest                                           # 5 s; inclui paridade Rust == Python
ruff check src tests scripts && mypy             # lint e tipos (config no pyproject)
uvicorn digimon_optimizer.web.app:app --reload   # site em localhost:8000
python scripts/inspect_data.py Lilithmon         # uma espécie/skill sem ler o JSON inteiro
python scripts/repo_map.py                       # classes/funções por módulo
```

## Regras

- Código, comentários, commits e docs em português. Nomes do jogo (Digimon, skills, ABI, CAM) em inglês.
- Todo texto do site existe em PT e EN (`web/strings.py`). Inglês na raiz, português em `/pt/...`.
- `game_data.json` é gerado: não editar à mão, regenerar com `scripts/build_cyber_sleuth_ce_data.py`.
  Não leia o arquivo inteiro (220 KB): use `scripts/inspect_data.py` ou `docs/dados.md`.
- Mudança no A* vale para `search.py` **e** `main.rs`; o teste `test_rust_matches_python` garante.
- Arquivo estático numa pasta nova precisa entrar no `package-data` do `pyproject.toml`, senão dá 404
  no Render (no PC funciona porque o install é editável). `tests/test_repo.py` confere.
- Mudou CSS ou `combo.js`: suba `CSS_VERSION` em `web/i18n.py`. Mudou outro JS: suba o `?v=` no template.
- Fluxo do dono: testar no PC dele antes de subir; branch com nome da feature (`feature/<nome>`);
  sempre PR, nunca push direto na `main` (a `main` faz deploy automático).
- Ignorar nas buscas: `build/`, `search-rs/target/`, `static/vendor/`, `static/img/` (só imagens).
