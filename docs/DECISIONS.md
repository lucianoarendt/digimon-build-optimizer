# Decisões de projeto

Por que as coisas são como são. Antes de "simplificar" algo listado aqui, leia o motivo.

| Decisão | Motivo | Consequência para mudanças |
|---|---|---|
| **Custo = EXP total** (não nº de passos), mais `step_cost` por troca (padrão do site 1000) | "mais rápido" no jogo é upar menos; sem custo por troca o A* achava caminhos com centenas de trocas que economizam pouca EXP | todo custo novo precisa entrar nos dois motores |
| **Modo batalhas** (`exp_per_battle`) com custo lexicográfico | uso típico de late game: upar o máximo que uma batalha dá e trocar | só existe no Rust |
| **Menos Digimons diferentes** desempata caminhos com as mesmas batalhas e trocas, antes da EXP | pedido do dono: com ABI 200 o grafo passava por 26 Digimons quando 20 bastavam, sem gastar mais batalhas nem trocas | `few_species_path` e `simplify.rs`; batalhas e trocas não mudam; a EXP pode subir um pouco |
| **CAM sobe sozinho** até o mínimo obrigatório, com aviso | pedido do dono: não passar de X, salvo se obrigatório | CAM 0 no site = "o menor possível", sem aviso |
| **A* em Rust por subprocess + JSON**, Python continua com o A* de referência | Render free tem 0,1 CPU; o Python levava dezenas de segundos. Subprocess evita binding (PyO3) e build complicado no Windows | regra do jogo fica no Python (`build_problem` pré-calcula tudo); paridade testada em `test_rust_matches_python` |
| **Heurística exata por camadas de ABI** | ABI nunca diminui; mesmos valores do Dijkstra reverso e ~150x mais rápida (Lilithmon 4 skills: 239 s → 2,2 s com `--cpus=0.1`) | `DBO_CHECK_H=1` compara com a antiga ao mexer |
| **Núcleo sem jogo** (`core/` + `games/<jogo>/`) | o repo é genérico (Time Stranger pode vir depois) | nada de Cyber Sleuth dentro de `core/` |
| **Travas do Hacker's Memory** removem as espécies dos dados (`GameData.without`) em vez de só barrar a digievolução | antes dava para chegar a Arcadiamon devolvendo (Leomon → Arcadiamon Rookie) | árvore e skills ainda mostram esses Digimon; a busca não |
| **Stats só upando**; déficit vira treino no DigiFarm | regra confirmada pelo dono (sem personalidade/equipamento) | `training_deficit` + `training_cost` |
| **"Evitar treino" filtra arestas só no Python** (`Query.avoid_training`, `training_ok` = stats que a build já vai treinar) | stat só cresce com o nível: `evolution_level` sobe o nível mínimo até os stats proibidos baterem, e daí em diante o `train` do Rust só tem os liberados. Rust não muda | sem caminho, a API devolve `training_unlocks` (stats que ligam o grafo, teste barato que ignora ABI) |
| **Templates próprios** (`{{chave}}`) em vez de Jinja | poucas páginas, zero dependência, textos PT/EN lado a lado | página nova segue `.claude/rules/web.md` |
| **Inglês na raiz, português em `/pt/`**; endereços antigos só PT redirecionam | público maior em inglês; links já compartilhados continuam valendo | toda rota existe nos dois idiomas (`ROUTES`) |
| **Sem build de frontend** (JS puro, um CSS, GSAP vendorizado) | deploy simples, nada para compilar além do Rust | cache via `?v=` / `CSS_VERSION` manual |
| **`og:image` no raw.githubusercontent** da `main` | o Render free dorme e o WhatsApp desiste antes de acordar | imagem nova de prévia só vale depois do merge |
| **Builds e opções no `localStorage`** (`dbo:builds:<jogo>`, `dbo:hackers_memory`) | sem banco nem login | mudar o formato exige migrar o que já está salvo |
| **Cache por jogo** (`game_cache`, `lru_cache` em `app.py`, `_warm_up` no arranque) | o servidor acorda frio e montar arestas custava mais que a busca | dados do jogo são imutáveis depois de carregados |
| **Render free + Docker** (`render.yaml`, deploy automático da `main`) | grátis; Docker garante o binário Rust | merge na `main` = deploy; arquivo estático novo precisa de `package-data` |

## Proteção da busca (20/12)
O Render free tem 0,1 CPU: poucas buscas pesadas derrubam o site. Por isso cada busca tem prazo
(`SEARCH_TIMEOUT`, 20 s, mata o processo do Rust), no máximo `SEARCH_CONCURRENCY` (2) rodam juntas e cada IP
pode fazer 10 buscas novas por minuto e 60 por hora (as do cache não contam). Tudo em memória, sem serviço externo.
Bloqueios vão para o log como `rate_limited ip=<hash>`: HMAC do IP com `LOG_IP_KEY` (LGPD: nunca o IP em claro,
só quem foi bloqueado). A API aceita só o que o site manda (1 Digimon inicial, nomes ≤ 64). Turnstile fica para
quando houver abuso de verdade.
