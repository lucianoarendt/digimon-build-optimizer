# digimon-build-optimizer

Otimizador de builds de Digimon usando A*. Começa pelo **Digimon Story Cyber Sleuth: Complete Edition**,
com a arquitetura pronta para outros jogos (ex.: Time Stranger).

Exemplo de pergunta que o otimizador responde:

> Quero uma Lilithmon com 200 de ABI e as skills Acceleration Boost, Mental Charge, Safety Guard e
> Spirit Drain. Qual o caminho de digievoluções/devoluções que gasta menos EXP, sem passar por nenhum
> Digimon que exija mais de X de CAM (a não ser que seja obrigatório)?

## Plano

1. **Base de dados** (feito): espécies, estágios, evoluções, requisitos (nível, stats, ABI, CAM),
   skills herdáveis por nível e curvas de EXP, em `src/digimon_optimizer/games/cyber_sleuth_ce/data/`.
2. **A\* em Python (CLI)** (feito): estado = (Digimon, ABI, bônus de nível máximo, skills aprendidas);
   custo = EXP total; limite de CAM que sobe só quando obrigatório. Heurística = custo exato do problema
   relaxado (sem ABI e sem nível máximo), calculado com Dijkstra reverso.
3. **Serviço web**: API (FastAPI) + página para escolher alvo, ABI, skills, CAM e Digimon inicial.

## Estrutura

```
src/digimon_optimizer/
  core/models.py               # modelo comum (Species, GameData), sem nada específico de jogo
  core/rules.py                # interface GameRules que cada jogo implementa
  core/search.py               # A*
  cli.py
  games/__init__.py            # registro de jogos: load_game("cyber_sleuth_ce")
  games/cyber_sleuth_ce/       # dados e regras do Cyber Sleuth CE
scripts/build_cyber_sleuth_ce_data.py   # regenera o JSON a partir das fontes
docs/regras-cyber-sleuth.md             # mecânicas usadas e o que ainda falta confirmar
tests/
```

Para adicionar um jogo: crie `games/<jogo>/` com `load()` (devolve `GameData`) e `make_rules()`
(implementa `GameRules`) e registre em `games/__init__.py`.

## Rodando

```
pip install -e .[dev]
pytest

python -m digimon_optimizer.cli --target Lilithmon --abi 200 --cam 100 \
    --skill "Acceleration Boost" --skill "Mental Charge" --skill "Safety Guard" --skill "Spirit Drain"
```

Opções: `--start Agumon --start-abi 10` (Digimon inicial; padrão é o Baby mais próximo),
`--step-cost 1000` (custo extra em EXP por troca de espécie, evita centenas de ciclos de farm de ABI;
0 = só EXP), `--weight 1.5` (A* ponderado: 1.0 garante o ótimo, valores maiores são mais rápidos e
ficam no máximo esse fator acima do ótimo), `--allow-special` (aceita evoluções com item/quest/DNA), `--json`.

Exemplos:
- [examples/lilithmon-200-abi.txt](examples/lilithmon-200-abi.txt): só EXP, ótimo exato (521.511 EXP, 134 ciclos Baby/In-Training, ~4 min).
- [examples/lilithmon-200-abi-custo-por-troca.txt](examples/lilithmon-200-abi-custo-por-troca.txt): padrão atual
  (custo por troca 1000, peso 1.5): 610.753 EXP em 75 trocas, ~1 min.

## Fontes dos dados

Tabelas extraídas dos arquivos do jogo pela comunidade:

- [tshadowknight/DigiPathFinder_standalone](https://github.com/tshadowknight/DigiPathFinder_standalone):
  evoluções, requisitos, skills herdáveis por nível e nomes.
- [caiocerqueira023-svg/vbhelper](https://github.com/caiocerqueira023-svg/vbhelper) (MIT):
  curva de EXP de cada espécie e tabelas de EXP (`experience_table.mbe`).
- Conferência cruzada com a planilha de [Apoppiti93/DSCSCE_Companion](https://github.com/Apoppiti93/DSCSCE_Companion):
  317 de 325 Digimon com requisitos idênticos; as diferenças parecem erros de digitação da planilha.

Digimon é marca da Bandai Namco. Projeto de fã, sem fins comerciais.
