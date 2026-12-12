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
2. **A\* em Python (CLI)**: estado = (Digimon, nível, ABI, skills aprendidas); custo = EXP total;
   limite de CAM que sobe só quando obrigatório.
3. **Serviço web**: API (FastAPI) + página para escolher alvo, ABI, skills, CAM e Digimon inicial.

## Estrutura

```
src/digimon_optimizer/
  core/models.py               # modelo comum (Species, GameData), sem nada específico de jogo
  games/__init__.py            # registro de jogos: load_game("cyber_sleuth_ce")
  games/cyber_sleuth_ce/       # dados e regras do Cyber Sleuth CE
scripts/build_cyber_sleuth_ce_data.py   # regenera o JSON a partir das fontes
docs/regras-cyber-sleuth.md             # mecânicas usadas e o que ainda falta confirmar
tests/
```

Para adicionar um jogo: crie `games/<jogo>/` com uma função `load()` que devolve `GameData`
e registre em `games/__init__.py`.

## Rodando

```
pip install -e .[dev]
pytest
```

## Fontes dos dados

Tabelas extraídas dos arquivos do jogo pela comunidade:

- [tshadowknight/DigiPathFinder_standalone](https://github.com/tshadowknight/DigiPathFinder_standalone):
  evoluções, requisitos, skills herdáveis por nível e nomes.
- [caiocerqueira023-svg/vbhelper](https://github.com/caiocerqueira023-svg/vbhelper) (MIT):
  curva de EXP de cada espécie e tabelas de EXP (`experience_table.mbe`).
- Conferência cruzada com a planilha de [Apoppiti93/DSCSCE_Companion](https://github.com/Apoppiti93/DSCSCE_Companion):
  317 de 325 Digimon com requisitos idênticos; as diferenças parecem erros de digitação da planilha.

Digimon é marca da Bandai Namco. Projeto de fã, sem fins comerciais.
