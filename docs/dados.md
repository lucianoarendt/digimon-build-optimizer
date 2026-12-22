# Dados: `game_data.json`

Arquivo: `src/digimon_optimizer/games/cyber_sleuth_ce/data/game_data.json` (~220 KB, ~15 mil linhas).
**Não leia inteiro.** Para consultar: `python scripts/inspect_data.py <Digimon ou skill>`.
Gerado por `scripts/build_cyber_sleuth_ce_data.py` (fontes e uso no docstring do script); não editar à mão.
Carregado por `games/cyber_sleuth_ce/__init__.py:load()` em `core.models.GameData`.

## Chaves de topo

| Chave | Formato | Conteúdo |
|---|---|---|
| `game`, `title` | str | `"cyber_sleuth_ce"` e o nome do jogo |
| `stages` | str[] | `baby, in_training, rookie, champion, ultimate, mega, ultra, armor` (ordem importa) |
| `exp_curves` | `{curva: int[99]}` | EXP acumulada para atingir os níveis 1..99; curvas `"1"`..`"8"` (sem `"6"`) |
| `growth` | `{tipo: int[6]}` | ganho de stat por nível, em centésimos, ordem HP SP ATK DEF INT SPD |
| `skills` | `{id: nome}` | só as skills herdáveis usadas por alguma espécie (138) |
| `skill_kinds` | `{id: tipo}` | ícone: `neutral, fire, water, plant, electric, earth, wind, light, dark, heal, buff, debuff` |
| `support_skills` | `{id: {name, desc, desc_pt}}` | Support Skill (passiva) de alguma espécie (116) |
| `signature_moves` | `{id: {name, kind, sp, desc, desc_pt}}` | skills próprias (Special Moves), não herdáveis (371); `kind` como em `skill_kinds` |
| `species` | `{id: espécie}` | 346 espécies jogáveis (ids são strings numéricas) |
| `_skipped` | str[] | entradas da fonte sem estágio (NPC/inimigos), descartadas |

## Espécie

```json
"34": {"name": "Lilithmon", "stage": "mega", "max_level": 60, "exp_curve": "4",
       "base_stats": [5500, 14000, 6000, 6000, 16000, 11500], "growth_type": "6",
       "signature_skills": 1, "memory": 22, "attribute": "dark", "type": "virus",
       "requirements": {"level": 60, "sp": 200, "int": 250, "spd": 130, "abi": 80},
       "special_requirement": false, "evolves_to": [], "evolves_from": ["73", "107"],
       "skills": {"3070": 20, "3132": 35, "3068": 50, "3104": 65, "3071": 80},
       "signature_moves": {"1203": 1}, "support_skill": "67"}
```

- `requirements`: para digievoluir **para** esta espécie. Chaves possíveis: `level, hp, sp, atk, def, int, spd, abi, cam`.
  Devolver não exige nada.
- `special_requirement`: item, quest, DNA ou Mode Change (não numérico). O detalhe mostrado no site vem de
  `GameData.special`, montado em `games/cyber_sleuth_ce/special.py` (`ITEMS`, `DNA`, `MODE_CHANGE`, `CLEARED_HM`), com
  onde conseguir cada item e os links das fontes (`SOURCES`).
- `base_stats`: centésimos, ordem HP SP ATK DEF INT SPD; stat no nível L = `(base + growth·(L−1)) // 100`
  (HP × 10). Ver `CyberSleuthRules.stats_at`.
- `skills`: skill herdável → nível em que esta espécie a aprende.
- `signature_moves` / `support_skill`: só para mostrar na árvore (a busca não usa). Nome e descrição em inglês vêm
  do DigiPathFinder; `desc_pt` é tradução nossa, em `scripts/traducoes_cyber_sleuth.py` (o build para se faltar uma).
- `evolves_to` / `evolves_from`: arestas, sempre consistentes nos dois sentidos.

## O que não está no JSON

- Travas do Hacker's Memory (`HACKERS_MEMORY`): `games/cyber_sleuth_ce/__init__.py`. Itens/DNA/Mode Change: `special.py`.
- Fórmulas de ABI, bônus de nível máximo, treino: `games/cyber_sleuth_ce/rules.py` e `docs/regras-cyber-sleuth.md`.
- Ícones dos Digimon: `web/static/img/digimon/<id>.webp`; das skills: `web/static/img/skill/<tipo>.webp`.
- Locais de grind: `grinding/data.py` (tabela em Python, com as fontes no docstring).
