# Arquitetura

Mapa para achar o lugar certo sem ler o projeto inteiro. Símbolos com linha: `python scripts/repo_map.py <filtro>`.

## Camadas

```
web/ (FastAPI, páginas PT/EN, JS)  ─┬─> skill_reco.py ─┐
cli.py                              ├─> grinding/      │ (independente do otimizador)
                                    └─> core/search.optimize ──> core/fast ──stdin JSON──> search-rs (dbo-search)
games/<jogo>/ ── GameData + GameRules ──> core/ (o núcleo não conhece nenhum jogo)
```

Regra de dependência: `core/` só importa `core/`; `games/` importa `core/models.py` e `core/rules.py`;
`web/` e `cli.py` são as pontas. `grinding/` não depende de nada do otimizador.

## Módulos

| Módulo | Responsabilidade | Interface usada pelos outros |
|---|---|---|
| `core/models.py` | dados comuns a todos os jogos | `Species`, `GameData` (`by_name`, `skill_id`, `exp_to_level`, `without`) |
| `core/rules.py` | contrato que cada jogo implementa | `GameRules` (Protocol): `abi_gain`, `extra_max_level_gain`, `max_level`, `stats_at`, `training_points`, `training_cost`, limites |
| `core/search.py` | A* de referência em Python e pré-cálculos | `Query`, `Step`, `Result`, `Search`, `optimize(rules, query, engine)`, `game_cache` |
| `core/fast.py` | ponte para o Rust | `find_binary()`, `build_problem(search)`, `run_rust(search, binary)` |
| `core/present.py` | resultado → JSON do site | `group_steps(res, d)`, `path_graph(res, d)` |
| `games/__init__.py` | registro de jogos e travas | `GAMES`, `load_game`, `load_rules(game, locks)`, `locked_reason` |
| `games/cyber_sleuth_ce/` | dados (`data/game_data.json`), regras (`rules.py`), travas do Hacker's Memory, DNA, Mode Change (`__init__.py`) | `load()`, `make_rules()` |
| `skill_reco.py` | skills recomendadas por papel (físico/mágico/suporte) | `recommend`, `default_presets`, `skill_sources` |
| `field_guide.py` | Field Guide: para cada Digimon que falta, digiconverter, caminho a partir dos que o jogador tem (Dijkstra estimado), DNA/item, HM ou scan | `plan` |
| `games/cyber_sleuth_ce/save.py` | lê o save do PC (cripto do DSCSTools e layout); o site faz o mesmo no navegador (`static/fieldguide.js`) | `read`, `decrypt`, `parse` |
| `grinding/` | onde upar por capítulo (CS e HM); `data.py` = tabela com fontes, `en.py` = traduções | `recommend`, `by_chapter`, `multiplier`, `GAMES` |
| `cli.py` | linha de comando | `python -m digimon_optimizer.cli --target X ...` |
| `web/app.py` | rotas de página e API, cache de resultados | ver tabela da API |
| `web/i18n.py` | rotas por idioma, head/header/footer, `render`, tradução de mensagens | `render(page, lang)`, `t`, `message`, `ROUTES`, `PAGES` |
| `web/strings.py` | textos PT/EN | `S` |
| `web/static/*.js` | uma página cada: `app.js` otimizador, `tree.js` árvore, `skills.js`, `grind.js`; `combo.js` seletor de Digimon em todas; `chase.js` animação | lê a API com `fetch` |
| `search-rs/src/main.rs` | A* rápido (mesmo algoritmo) | stdin `Problem` → stdout `Output` (ver `docs/busca.md`) |
| `search-rs/src/simplify.rs` | modo batalhas: menos espécies diferentes com as mesmas batalhas e trocas | chamado pelo `main.rs` (`few_species_path`) |

## Fluxo 1: otimizar uma build

1. `static/app.js` faz `POST /api/{game}/optimize?lang=..` com `OptimizeRequest` (nomes, não ids).
2. `app.optimize_endpoint` normaliza a chave e chama `_cached` (lru_cache de 256 resultados).
3. `_cached` checa travas (`locked_reason`), carrega `load_rules(game, locks)`, traduz nomes → ids e monta `Query`.
4. `search.optimize` valida skills, e para cada limite de CAM a partir do pedido cria `Search`; se o alvo
   é alcançável, roda `fast.run_rust` (ou `Search.run` sem binário).
5. `fast.build_problem` pré-calcula arestas, ganho de ABI, treino e skills por nível (com cache por jogo),
   manda JSON ao `dbo-search` e reconstrói `Result` com `Search.build_result`.
6. `present.group_steps` / `path_graph` viram `steps` e `graph`; `i18n.message` traduz avisos.
7. `app.js` desenha o resumo, os passos e o grafo SVG; builds salvas vão para o `localStorage`.

No arranque, `app._warm_up` roda uma busca em segundo plano para encher os caches (o Render dorme).

## Fluxo 2: página

`GET /optimizer` (ou `/pt/otimizador`) → rota criada a partir de `i18n.ROUTES` → `i18n.render(page, lang)` lê
`templates/<pagina>.html` e troca `{{chave}}` por `strings.S` e `{{@...}}` por head/header/footer. Textos `js.*`
vão para `window.I18N`. Páginas com skills recebem `window.SKILL_KINDS` e `skillIcon()`.

SEO: cada página tem título (`title.*`) e descrição (`desc.*`) próprios em `strings.py`; a home leva dados
estruturados (`WebApplication`). `/robots.txt` e `/sitemap.xml` saem de `i18n.robots_txt()` e `i18n.sitemap_xml()`.
O endereço público é `i18n.SITE` (variável de ambiente `SITE_URL`, padrão o do Render). Nome do site: `i18n.BRAND`.
Apoio no rodapé: só aparece com `KOFI_URL`, `SPONSORS_URL` ou `PIX_KEY` (Pix só em PT; abre o QR code
feito em `web/pix.py`, com a cidade de `PIX_CITY`, opcional). Mídias pesadas da home
usam `{{@cdn}}`: jsDelivr no commit de `RENDER_GIT_COMMIT` (`STATIC_CDN=0` desliga). Cada página termina com
um texto "sobre" (`<chave>.about_*`), que é o que o Google indexa.

### Onde upar: tabela por capítulo

`web/grind_page.py` põe no HTML uma tabela recolhida (`<details>`) por jogo, com todos os lugares e a EXP base, vindos
de `grinding.by_chapter`. É só leitura; a recomendação do capítulo continua no `grind.js`, pela API.

### Árvore: um endereço por Digimon

A lista recolhida "Todos os Digimons por estágio" (`tree_page._all_html`) vai no HTML de toda página da árvore, com um
link por endereço oficial; o clique passa pelo `tree.js` como qualquer outro link.

`/evolution-tree/{slug}` e `/pt/arvore/{slug}` saem de `web/tree_page.py`: título, descrição, canonical e os detalhes
do Digimon já no HTML (o Google não depende do JS). `tree.js` redesenha os detalhes, monta o grafo e, a cada clique,
troca o endereço com `pushState`, sem pedir página nova. Os slugs vêm de `tree_page.slugs()` e chegam ao navegador no
campo `slug` de `/evolutions`. Os Agumon de DLC são `agumon-2`...`agumon-6`, com canonical em `agumon` e fora do
sitemap. Links antigos (`/evolution-tree#Lilithmon`) são trocados pelo endereço novo no navegador. Mudou o
`renderDetail` do `tree.js`? Mude também o `_detail_html`.

Cada página de Digimon leva também a trilha para o Google (JSON-LD `BreadcrumbList`, `i18n._breadcrumb`): "Evolution
Tree > Lilithmon" ou "Árvore de evoluções > Lilithmon". Não aparece no site.

## API

| Rota | Uso |
|---|---|
| `GET /api/health` | `{"status":"ok"}`, para o ping do cron que mantém o Render acordado (não carrega dados do jogo) |
| `GET /api/games` | jogos disponíveis |
| `GET /api/{game}/species` | lista para o seletor (id, nome, estágio) |
| `GET /api/{game}/skills` | nomes das skills |
| `GET /api/{game}/evolutions` | árvore inteira (requisitos, skills, stats, travas) para `tree.js` |
| `POST /api/{game}/optimize` | otimização (fluxo 1) |
| `GET /api/skill-presets`, `POST /api/{game}/recommend-skills` | recomendador de skills |
| `GET /api/grinding`, `GET /api/grinding/{game}?chapter=..` | onde upar |
| `POST /api/{game}/field-guide` | `{obtained, scan, owned, hackers_memory}` (ids lidos do save no navegador) → como conseguir cada Digimon que falta |

Páginas: `/`, `/optimizer`, `/skills`, `/grinding`, `/field-guide`, `/evolution-tree`, `/evolution-tree/{digimon}` (EN) e `/pt/...` (PT); `/lang/{lang}` troca
o idioma; endereços antigos só PT redirecionam (`LEGACY_PT`).

## Deploy

`Dockerfile` em dois estágios: compila `search-rs` e instala o pacote com `pip install .` (não editável, por isso o
`package-data`). `render.yaml`: plano free, deploy automático da `main`, health check em `/api/games`.
