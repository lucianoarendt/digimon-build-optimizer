<p align="right"><a href="README.md">English</a> · <b>Português</b></p>

<p align="center">
  <img src="docs/img/preview.png" alt="DigiRoute: Nokia, Yuuko, Kyoko e Mirei" width="100%">
</p>

<img src="https://static.wikia.nocookie.net/digimon/images/1/1c/King_Drasil_%28Time_Stranger%29_b.jpg/revision/latest" alt="King Drasil" width="130" align="right">


**DigiRoute** (antes Digimon Build Optimizer): otimizador de builds de Digimon usando A*. Começa pelo **Digimon Story Cyber Sleuth: Complete Edition**,
com a arquitetura pronta para outros jogos (ex.: Time Stranger).

**🌐 Use online: [digimon-build-optimizer.onrender.com](https://digimon-build-optimizer.onrender.com)** (em inglês; em português: [/pt](https://digimon-build-optimizer.onrender.com/pt)). Plano free do Render: o primeiro acesso depois de um tempo parado leva uns 30-60 s para acordar; depois disso, uma build como a do exemplo abaixo sai em menos de 1 s.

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
3. **Serviço web** (feito): API (FastAPI) + site em inglês (padrão) e português (`/pt`), com seletor de
   idioma no rodapé. Detalhes em [O site](#o-site).
4. **Busca rápida** (feito): heurística calculada por camadas de ABI e cache entre pedidos; a Lilithmon
   do exemplo caiu de ~19 s para ~0,13 s no PC e de ~4 min para menos de 1 s no Render.
5. **Caminhos mais simples** (feito): no modo batalhas, entre caminhos com as mesmas batalhas e as mesmas
   trocas, fica o que passa por menos Digimons diferentes. Detalhes em
   [Como a busca funciona](#como-a-busca-funciona).

## O site

<p align="center">
  <img src="docs/img/otimizador.gif" alt="Otimizador do site calculando uma build" width="720">
</p>

| Página | Inglês | Português | O que faz |
|---|---|---|---|
| Início | `/` | `/pt` | Apresentação com GIFs de cada ferramenta (gravados em inglês, tema claro) e a animação das Sistermons correndo atrás do Huckmon no fim |
| Otimizador | `/optimizer` | `/pt/otimizador` | Alvo, ABI, skills, CAM e Digimon inicial; mostra o grafo do caminho (seta dupla nas idas e voltas, nível e CAM nas setas) e o passo a passo |
| Skills | `/skills` | `/pt/skills` | Recomenda skills herdáveis para um Digimon a partir de presets e manda para o otimizador |
| Árvore de evoluções | `/evolution-tree` | `/pt/arvore` | Navega pelas digievoluções e devoluções, com requisitos e status base e no nível 99 |
| Onde upar | `/grinding` | `/pt/onde-upar` | Melhores lugares para upar por capítulo (Cyber Sleuth e Hacker's Memory) |

Destaques:

- **Modo batalhas por padrão**: o otimizador abre minimizando o número de batalhas com 45.000 de EXP
  cada (late game, ex.: Kowloon Lv. 5 com PlatinumNumemon e Tactician USBs). Empates são decididos por
  menos trocas, depois por menos Digimons diferentes (um grafo mais simples) e só então por menos EXP. Dá
  para trocar para "só EXP" ou EXP + custo por troca.
- **Seletor de Digimons** com busca (ignora acentos), teclado, toque e o ícone de cada Digimon; funciona
  no celular, onde o `<datalist>` nativo quase não mostra opções. Os outros campos usam números com − e +,
  opções segmentadas e interruptores. Os ícones aparecem também no passo a passo, nas builds salvas, no
  grafo do caminho e na árvore.
- **Sem caminho?** Quando o alvo só é alcançável com item, quest ou DNA, aparece um botão para liberar
  essas evoluções e buscar de novo.
- **Presets de skills editáveis**: criar, duplicar, renomear, apagar e escolher o preset padrão de ATK e
  de INT. Ficam salvos no navegador.
- **Builds salvas** no navegador (localStorage) e reabertas sem recalcular.
- **Animação no "Calculando"**: Ciel e Blanc correndo atrás do Huckmon (GSAP).
- Links antigos em português (`/otimizador`, `/onde-upar`, `/arvore`, `/?alvo=`) levam para `/pt/...`;
  quem escolheu português no rodapé volta para o português ao abrir `/`.

## Estrutura

<img src="https://media.tenor.com/BZshIGM2H10AAAAd/digimon-digimon-cyber-sleuth.gif" alt="Yuuko Kamishiro" width="260" align="right">

```
src/digimon_optimizer/
  core/models.py               # modelo comum (Species, GameData), sem nada específico de jogo
  core/rules.py                # interface GameRules que cada jogo implementa
  core/search.py               # A* (e cache de arestas/treino entre pedidos)
  core/fast.py                 # ponte para o núcleo em Rust
  core/present.py              # passos agrupados e grafo do caminho
  games/__init__.py            # registro de jogos: load_game("cyber_sleuth_ce")
  games/cyber_sleuth_ce/       # dados e regras do Cyber Sleuth CE
  grinding/                    # "Onde upar": locais de grind por capítulo (CS e HM), separado do otimizador
  skill_reco.py                # recomendador de skills e presets padrão
  cli.py
  web/app.py                   # FastAPI: páginas e API
  web/i18n.py                  # textos e rotas em inglês e português
  web/templates/               # páginas (início, otimizador, skills, árvore, onde upar)
  web/static/                  # JS, CSS, ícones dos Digimon (img/digimon/), GIFs e imagens
search-rs/                     # núcleo do A* em Rust (src/simplify.rs: caminhos com menos Digimons)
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
implementação própria (bem mais lenta e sem o modo batalhas). Ao atualizar o repositório, compile de novo:
o Python e o binário precisam ser da mesma versão.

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
depois as trocas, os Digimons diferentes e, por último, a EXP), `--weight 1.0` (A* ponderado; 1.0 garante o ótimo), `--allow-special` (aceita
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
acesso (o primeiro acesso depois disso leva uns 30-60 s) e tem só 0,1 de CPU, uns 10x mais lento que um
núcleo de PC. Para medir algo parecido localmente: `docker run --cpus=0.1 -m 512m ...`.

API: `GET /api/games`, `GET /api/{jogo}/species`, `GET /api/{jogo}/evolutions`, `GET /api/{jogo}/skills`,
`POST /api/{jogo}/optimize`, `GET /api/skill-presets`, `POST /api/{jogo}/recommend-skills`
(documentação interativa em `/docs`). O otimizador, as skills e o onde upar aceitam `?lang=en` ou `?lang=pt` (padrão `pt`) para nomes e mensagens.

Ao iniciar, o servidor pré-calcula em segundo plano o cache das buscas, então o primeiro pedido já sai rápido.

<p align="center">
  <img src="https://media.tenor.com/AjuNYIXWZMQAAAAd/special-attack-digimon-special-attack.gif" alt="MetalGarurumon" width="360">
</p>

A página **Onde upar**: escolha Cyber Sleuth ou Hacker's Memory e o capítulo, e ela
lista os lugares já liberados com mais EXP por inimigo (e o total com PlatinumNumemon e Tactician USBs),
o que abre em breve e dicas do ponto do jogo. API: `GET /api/grinding` e
`GET /api/grinding/{cyber_sleuth|hackers_memory}?chapter=8&platinum_numemon=3&tactician_usbs=9`.

<p align="center">
  <img src="https://media.tenor.com/rwanYxzlU7kAAAAd/lilithmon.gif" alt="Lilithmon" width="320">
</p>

Exemplos (Lilithmon com Acceleration Boost, Mental Charge, Safety Guard e Spirit Drain, CAM 100; os três
primeiros são ótimos exatos e, no último, batalhas e trocas são o mínimo; tempo do comando inteiro no PC, incluindo abrir o Python):

| Exemplo | Modo | Resultado | Tempo |
|---|---|---|---|
| [lilithmon-200-abi.txt](examples/lilithmon-200-abi.txt) | ABI 200, só EXP | 521.511 EXP, 289 trocas | ~0,4 s |
| [lilithmon-200-abi-custo-por-troca.txt](examples/lilithmon-200-abi-custo-por-troca.txt) | ABI 200, 1000 por troca | 533.861 EXP, 81 trocas | ~0,4 s |
| [lilithmon-abi-0.txt](examples/lilithmon-abi-0.txt) | ABI 0, 1000 por troca | 525.575 EXP, 37 trocas | ~0,4 s |
| [lilithmon-abi-0-late-game.txt](examples/lilithmon-abi-0-late-game.txt) | ABI 0, 45.000 EXP por batalha | 23 batalhas, 15 trocas, 14 Digimons | ~0,4 s |


## Como a busca funciona

<p align="center">
  <img src="https://media.tenor.com/rozlXoSDE8UAAAAd/digimon-story-time-stranger-imperialdramon.gif" alt="Imperialdramon" width="360">
</p>

- Estado: (espécie, skills-alvo aprendidas, ABI, bônus de nível máximo). Custo: EXP + custo por troca
  (ou batalhas). Estados dominados (mesmo lugar, menos ABI, menos nível máximo e custo maior) são descartados.
- Heurística: custo exato do problema relaxado sem nível máximo, sobre (espécie, skills, ABI). É
  admissível e quase exata: o A* expande poucas dezenas de estados além do caminho.
- Como o ABI nunca diminui, a heurística é calculada por camadas de ABI, de cima para baixo, em vez de um
  Dijkstra reverso sobre todos os estados. Dá os mesmos valores (conferido estado a estado) e é ~150x mais
  rápida: era 6 a 20 s na Lilithmon, agora ~0,13 s.
- Níveis dominados de cada troca são descartados antes da busca, e limites de CAM em que o alvo nem é
  alcançável são pulados sem montar a busca.
- **Modo batalhas**: os critérios valem nesta ordem: batalhas, trocas, Digimons diferentes, EXP. O número de
  Digimons diferentes depende do caminho inteiro, então não cabe no custo do A*. A busca tem três etapas:
  1. um A* só com batalhas e trocas acha o mínimo das duas;
  2. uma busca em feixe (beam search), limitada a esse mínimo, procura um conjunto pequeno de Digimons que
     ainda chega lá;
  3. o A* completo roda só com esses Digimons e escolhe o caminho com menos EXP.

  Batalhas e trocas são sempre o mínimo. O número de Digimons é o melhor achado dentro de um limite fixo de
  trabalho, sem garantia de ser o menor possível, e a EXP total pode subir um pouco em troca. Exemplo:
  Lilithmon com ABI 200 e 5 skills foi de 26 para 20 Digimons, com as mesmas 31 batalhas e 35 trocas e 0,8%
  a mais de EXP. Os modos de EXP não têm esse desempate.
- No servidor, arestas, treino e nível de digievolução ficam em cache entre pedidos.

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

Animações do site com [GSAP](https://gsap.com/) (`static/vendor/gsap.min.js`).

Digimon é marca da Bandai Namco. Projeto de fã, sem fins comerciais.

O código está sob a [licença MIT](LICENSE). Os dados, ícones e artes do jogo são da Bandai Namco e não entram
nessa licença.

<p align="center">
  <img src="https://media.tenor.com/ScrHcV7TWssAAAAd/digimon-digimon-cyber-sleuth.gif" alt="Nokia" width="300">
  <img src="https://media.tenor.com/x7XN-eAAh-wAAAAd/beelzemon-digimon.gif" alt="Beelzemon" width="300">
</p>

<sub>GIFs hospedados no Tenor e artes oficiais na DigimonWiki (Fandom); nenhum arquivo de terceiros está no repositório.</sub>


<p align="center">
  <img src="docs/img/perseguicao.gif" alt="Sistermon Ciel e Sistermon Blanc correndo atrás do Huckmon" width="640">
</p>
