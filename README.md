<p align="center">
  <img src="docs/img/preview.png" alt="Digimon Build Optimizer: Nokia, Yuuko, Kyoko e Mirei" width="100%">
</p>

<img src="https://static.wikia.nocookie.net/digimon/images/1/1c/King_Drasil_%28Time_Stranger%29_b.jpg/revision/latest" alt="King Drasil" width="130" align="right">


Otimizador de builds de Digimon usando A*. Começa pelo **Digimon Story Cyber Sleuth: Complete Edition**,
com a arquitetura pronta para outros jogos (ex.: Time Stranger).

**🌐 Use online: [digimon-build-optimizer.onrender.com](https://digimon-build-optimizer.onrender.com)** (plano free do Render: o primeiro acesso depois de um tempo parado leva uns 30-60 s para acordar)

Exemplo de pergunta que o otimizador responde:

> Quero uma Lilithmon com 200 de ABI e as skills Acceleration Boost, Mental Charge, Safety Guard e
> Spirit Drain. Qual o caminho de digievoluções/devoluções que gasta menos EXP, sem passar por nenhum
> Digimon que exija mais de X de CAM (a não ser que seja obrigatório)?

<p align="center">
  <img src="https://media.tenor.com/5W8Z9j4ep5kAAAAC/lilithmon-ojo.gif" alt="Lilithmon" width="380">
</p>


## Plano

<p align="center">
  <img src="https://media.tenor.com/OCJZuz2ew9UAAAAd/digimon-evolution.gif" alt="Digievolução do Gabumon" width="360">
</p>

1. **Base de dados** (feito): espécies, estágios, evoluções, requisitos (nível, stats, ABI, CAM),
   skills herdáveis por nível e curvas de EXP, em `src/digimon_optimizer/games/cyber_sleuth_ce/data/`.
2. **A\* em Python (CLI)** (feito): estado = (Digimon, ABI, bônus de nível máximo, skills aprendidas);
   custo = EXP total; limite de CAM que sobe só quando obrigatório. Heurística = custo exato do problema
   relaxado (sem ABI e sem nível máximo), calculado com Dijkstra reverso.
3. **Serviço web** (feito): API (FastAPI) + página para escolher alvo, ABI, skills, CAM e Digimon inicial,
   com o grafo do caminho (seta dupla nas idas e voltas) e o passo a passo.
   Builds podem ser salvas no navegador (localStorage) e reabertas sem recalcular.

## Estrutura

<img src="https://media.tenor.com/BZshIGM2H10AAAAd/digimon-digimon-cyber-sleuth.gif" alt="Yuuko Kamishiro" width="260" align="right">

```
src/digimon_optimizer/
  core/models.py               # modelo comum (Species, GameData), sem nada específico de jogo
  core/rules.py                # interface GameRules que cada jogo implementa
  core/search.py               # A*
  core/fast.py                 # ponte para o núcleo em Rust
  core/present.py              # passos agrupados e grafo do caminho
  cli.py
  grinding/                    # "Onde upar": locais de grind por capítulo (CS e HM), separado do otimizador
  web/                         # FastAPI + página (static/)
search-rs/                     # núcleo do A* em Rust
  games/__init__.py            # registro de jogos: load_game("cyber_sleuth_ce")
  games/cyber_sleuth_ce/       # dados e regras do Cyber Sleuth CE
scripts/build_cyber_sleuth_ce_data.py   # regenera o JSON a partir das fontes
docs/regras-cyber-sleuth.md             # mecânicas usadas e o que ainda falta confirmar
tests/
```

Para adicionar um jogo: crie `games/<jogo>/` com `load()` (devolve `GameData`) e `make_rules()`
(implementa `GameRules`) e registre em `games/__init__.py`.

## Rodando

<p align="center">
  <img src="https://media.tenor.com/mfaSIVVHQSIAAAAd/digimon-digimon-cyber-sleuth.gif" alt="Nokia Shiramine" width="340">
</p>

O A* roda num núcleo em Rust (`search-rs/`), chamado pelo Python. Sem o binário, o Python usa a
implementação própria (bem mais lenta).

```
cargo build --release --manifest-path search-rs/Cargo.toml
pip install -e .[dev]
pytest

python -m digimon_optimizer.cli --target Lilithmon --abi 200 --cam 100 \
    --skill "Acceleration Boost" --skill "Mental Charge" --skill "Safety Guard" --skill "Spirit Drain"
```

Opções: `--start Agumon --start-abi 10` (Digimon inicial; padrão é o Baby mais próximo),
`--step-cost 1000` (custo extra em EXP por troca de espécie, evita centenas de ciclos de farm de ABI;
0 = só EXP), `--exp-per-battle 45000` (late game: minimiza o número de batalhas, cada uma dando essa EXP,
e só depois a EXP), `--weight 1.0` (A* ponderado; 1.0 garante o ótimo), `--allow-special` (aceita
evoluções com item/quest/DNA), `--json`.

### Serviço web

<img src="https://media.tenor.com/IDAo1CPkMCMAAAAd/victory-pose-alphamon.gif" alt="Alphamon" width="260" align="right">

```
pip install -e .[web]
uvicorn digimon_optimizer.web.app:app --reload     # http://localhost:8000
```

Ou com Docker (compila o núcleo Rust junto):

```
docker build -t digimon-build-optimizer .
docker run -p 8000:8000 digimon-build-optimizer
```

A imagem escuta na porta de `$PORT` (padrão 8000), como o Render e outras plataformas esperam.

### Hospedagem no Render (grátis)

<img src="https://static.wikia.nocookie.net/digimon/images/9/9f/Kyoko_Kuremi_b.jpg/revision/latest" alt="Kyoko Kuremi" width="110" align="right">

O `render.yaml` descreve o serviço (Docker, plano free). No Render: **New > Blueprint**, escolha este
repositório e confirme. Cada push na `main` faz um deploy novo. O plano free hiberna após ~15 min sem
acesso (o primeiro acesso depois disso leva uns 30-60 s) e tem CPU fraca, então as buscas mais pesadas
demoram mais que no PC.

API: `GET /api/games`, `GET /api/{jogo}/species`, `GET /api/{jogo}/skills`,
`POST /api/{jogo}/optimize` (documentação interativa em `/docs`).

<p align="center">
  <img src="https://media.tenor.com/AjuNYIXWZMQAAAAd/special-attack-digimon-special-attack.gif" alt="MetalGarurumon" width="360">
</p>

A página também tem a seção **Onde upar**: escolha Cyber Sleuth ou Hacker's Memory e o capítulo, e ela
lista os lugares já liberados com mais EXP por inimigo (e o total com PlatinumNumemon e Tactician USBs),
o que abre em breve e dicas do ponto do jogo. API: `GET /api/grinding` e
`GET /api/grinding/{cyber_sleuth|hackers_memory}?chapter=8&platinum_numemon=3&tactician_usbs=9`.

<p align="center">
  <img src="https://media.tenor.com/rwanYxzlU7kAAAAd/lilithmon.gif" alt="Lilithmon" width="320">
</p>

Exemplos (Lilithmon com Acceleration Boost, Mental Charge, Safety Guard e Spirit Drain, todos ótimos exatos):

| Exemplo | Modo | Resultado | Tempo |
|---|---|---|---|
| [lilithmon-200-abi.txt](examples/lilithmon-200-abi.txt) | ABI 200, só EXP | 521.511 EXP, 289 trocas | ~16s |
| [lilithmon-200-abi-custo-por-troca.txt](examples/lilithmon-200-abi-custo-por-troca.txt) | ABI 200, 1000 por troca | 533.861 EXP, 81 trocas | ~20s |
| [lilithmon-abi-0.txt](examples/lilithmon-abi-0.txt) | ABI 0, 1000 por troca | 525.575 EXP, 37 trocas | ~8s |
| [lilithmon-abi-0-late-game.txt](examples/lilithmon-abi-0-late-game.txt) | ABI 0, 45.000 EXP por batalha | 23 batalhas, 19 trocas | ~6s |


## Como a busca funciona

<p align="center">
  <img src="https://media.tenor.com/rozlXoSDE8UAAAAd/digimon-story-time-stranger-imperialdramon.gif" alt="Imperialdramon" width="360">
</p>

- Estado: (espécie, skills-alvo aprendidas, ABI, bônus de nível máximo). Custo: EXP + custo por troca
  (ou batalhas). Estados dominados (mesmo lugar, menos ABI, menos nível máximo e custo maior) são descartados.
- Heurística: custo exato do problema relaxado sem nível máximo, sobre (espécie, skills, ABI), por
  Dijkstra reverso. É admissível e quase exata: o A* expande poucas dezenas de estados além do caminho.
  O tempo vai quase todo nesse cálculo (6 a 20s na Lilithmon).

## Fontes dos dados

<img src="https://static.wikia.nocookie.net/digimon/images/9/9a/Nokia_Shiramine_b.jpg/revision/latest" alt="Nokia Shiramine" width="110" align="right">

Locais de grind (EXP por inimigo e capítulo de cada área), citados em `grinding/data.py`: walkthroughs do
GameFAQs de Draken70 (Cyber Sleuth), Jadebell e vreaper (Hacker's Memory).

Tabelas extraídas dos arquivos do jogo pela comunidade:

- [tshadowknight/DigiPathFinder_standalone](https://github.com/tshadowknight/DigiPathFinder_standalone):
  evoluções, requisitos, skills herdáveis por nível e nomes. Também os ícones dos Digimon
  (`static/img/digimon/<id>.webp`, de `game_data/unpacked/images/converted/ui_chara_icon_1<id>.png`,
  desvirados e convertidos para WebP). As imagens são da Bandai Namco, usadas como em qualquer fan-site.
- [caiocerqueira023-svg/vbhelper](https://github.com/caiocerqueira023-svg/vbhelper) (MIT):
  curva de EXP de cada espécie e tabelas de EXP (`experience_table.mbe`).
- Conferência cruzada com a planilha de [Apoppiti93/DSCSCE_Companion](https://github.com/Apoppiti93/DSCSCE_Companion):
  317 de 325 Digimon com requisitos idênticos; as diferenças parecem erros de digitação da planilha.

Digimon é marca da Bandai Namco. Projeto de fã, sem fins comerciais.

<p align="center">
  <img src="https://media.tenor.com/ScrHcV7TWssAAAAd/digimon-digimon-cyber-sleuth.gif" alt="Nokia" width="300">
  <img src="https://media.tenor.com/x7XN-eAAh-wAAAAd/beelzemon-digimon.gif" alt="Beelzemon" width="300">
</p>

<sub>GIFs hospedados no Tenor e artes oficiais na DigimonWiki (Fandom); nenhum arquivo de terceiros está no repositório.</sub>


<p align="center">
  <img src="docs/img/perseguicao.gif" alt="Sistermon Ciel e Sistermon Blanc correndo atrás do Huckmon" width="640">
</p>
