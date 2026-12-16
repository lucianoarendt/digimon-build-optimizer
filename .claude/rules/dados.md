---
paths:
  - "src/digimon_optimizer/games/**"
  - "scripts/build_*.py"
---
# Dados dos jogos

- `games/<jogo>/data/game_data.json` é gerado por `scripts/build_<jogo>_data.py`: não editar à mão.
- Não leia o JSON inteiro (220 KB, ~15 mil linhas). Formato em `docs/dados.md`; para consultar:
  `python scripts/inspect_data.py <Digimon ou skill>`.
- Ajustes que não vêm das tabelas do jogo (travas do Hacker's Memory, DNA, Mode Change, itens) ficam no
  `__init__.py` do jogo, não no JSON.
- Mecânicas confirmadas e dúvidas abertas: `docs/regras-cyber-sleuth.md`.
- Jogo novo: `games/<jogo>/` com `load() -> GameData` e `make_rules()` (implementa `core.rules.GameRules`),
  registrado em `games/__init__.py`.
