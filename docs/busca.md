# Busca: A* e contrato Python ↔ Rust

Resumo para humanos em `README.md` ("Como a busca funciona"); aqui fica o que é preciso para mudar a busca.

## Modelo

- **Estado**: (espécie, skills-alvo aprendidas como bitmask, ABI, bônus de nível máximo acumulado).
- **Movimento**: "upar a espécie atual até o nível L e trocar" (digievoluir ou devolver). Toda troca volta ao nível 1.
- **Custo**: EXP da curva da espécie até L + `step_cost` por troca. Com `exp_per_battle > 0` o custo vira
  lexicográfico: batalhas × 10¹² + trocas × 10⁷ + EXP (`fast.BATTLE_WEIGHT`, `TRADE_WEIGHT`). Só no Rust.
- **Fim**: alvo com todas as skills e ABI ≥ `target_abi`. Com `free_target_leveling` (padrão) upar o alvo no fim é grátis.
- **Poda**: estados dominados (mesma espécie e skills, menos ABI, menos bônus, custo maior) são descartados;
  níveis dominados de cada aresta também (`options` no Rust).
- **CAM**: `search.optimize` tenta o limite pedido e, se impossível, sobe para o próximo CAM existente no jogo
  (avisando). Limites em que o alvo nem é alcançável são pulados sem montar a busca.
- **Heurística**: custo exato do problema relaxado sem nível máximo sobre (espécie, skills, ABI). Admissível e
  quase exata. No Rust é calculada por camadas de ABI (`relaxed_layers`), porque o ABI nunca diminui;
  `DBO_OLD_H=1` usa o Dijkstra reverso antigo e `DBO_CHECK_H=1` compara os dois.

## Menos espécies diferentes (só no modo batalhas)

Muitos caminhos empatam no mínimo de batalhas e de trocas, e o A* escolhia um sem olhar quantos Digimons diferentes
apareciam. A ordem do modo batalhas agora é: batalhas → trocas → espécies diferentes → EXP. O terceiro critério depende
do caminho inteiro, então não cabe no custo do A*; a escolha das espécies fica em `search-rs/src/simplify.rs`:

1. O problema é reduzido a batalhas e trocas (`without_exp`: custo = batalhas × 4096 + trocas) e o A* acha o mínimo `C`.
   Com custo tão pequeno a tabela da heurística cabe em `i32` e tem bem menos opções por aresta: sai umas 5x mais
   rápida que a completa.
2. `simplify::fewer_species` procura um conjunto pequeno de espécies que ainda permita `C`. É uma busca em feixe, uma
   camada por troca feita, com largura 128, 512, 2048...; só ficam rótulos em que custo gasto + heurística ≤ `C`. A fila
   é ordenada por espécies já usadas + `visits_left` (mínimo de visitas para pegar as skills que faltam e chegar ao
   alvo); no empate, ganha quem tem mais trocas que ficam no conjunto (`ways_back`). Isso só ordena; quem corta é o limite inferior `least`.
3. O A* completo (batalhas, trocas, EXP) roda só com essas espécies (`restrict`) e dá o caminho.

Se o passo 2 não achar nada no orçamento, vale o A* completo sobre todas as espécies, como antes.

**Garantido**: os números de batalhas e de trocas nunca mudam. **Aproximado**: o mínimo de espécies só é exato quando
nenhuma camada foi cortada; senão é o melhor achado no orçamento (`BUDGET`, em expansões, para a mesma consulta dar
sempre o mesmo caminho). `DBO_NO_SIMPLIFY=1` desliga, para comparar. No modo EXP a ordem do custo não muda.

Busca inteira (Python + Rust) com 0,1 CPU (cgroup), servidor já aquecido, ABI 200, original → atual: Lilithmon com 5
skills e 76.320 EXP por batalha 4,5 → 1,0 s (26 → 20 espécies); Lilithmon com 4 skills e 45.000 2,0 → 0,8 s (23 → 16);
Greymon sem skills 0,9 → 0,5 s (13 → 7). Pôr espécies antes de trocas daria 18 na primeira, mas com 39 trocas em vez
de 35. Tentado sem ganho: orçamento 20x maior (só ~1% menos espécies) e outros pesos na ordem da fila.

## Onde está cada parte

| Parte | Python (`core/search.py`) | Rust (`search-rs/src/main.rs`) |
|---|---|---|
| pré-cálculo por espécie/aresta | `Search.prepare`, `training_deficit`, `fast._edge_vectors` | recebe pronto |
| níveis candidatos de uma aresta | dentro de `Search.run` | `levels_for`, `options` |
| heurística | `_relaxed_costs`, `_abi_costs`, `h` | `relaxed_layers` (`relaxed` = versão antiga, que usa `abi_costs`), `pull_rows`, `top_layer` |
| laço do A* | `Search.run` | `astar` |
| menos espécies diferentes | não tem | `simplify.rs`, `few_species_path` |
| resultado | `Search.build_result` (também usado após o Rust) | `Output` |

## Contrato JSON

`fast.build_problem(search)` → stdin do `dbo-search` (`struct Problem`). Espécies e alvos são **índices** na
lista `ids` que o Python guarda para traduzir a resposta. Vetores "por nível" têm índice = nível (posição 0 sem uso).

| Campo | Tipo | Significado |
|---|---|---|
| `tables[]` | u64[][] | vetores por nível, cada um uma vez só; os campos marcados com → guardam a posição aqui |
| `species[]` | lista | uma entrada por espécie, na ordem de `GameData.species` |
| `species[].exp` | → u64[] | EXP acumulada até o nível L (no modo batalhas já vem com o peso das batalhas) |
| `species[].base_max` | usize | nível máximo base |
| `species[].mask_at` | → u32[] | bitmask das skills-alvo aprendidas até o nível L |
| `species[].skill_levels` | usize[] | níveis em que alguma skill-alvo é aprendida |
| `species[].edges[]` | lista | trocas possíveis a partir desta espécie, cada uma uma lista [to, evo, min_level, abi_req, train, abi_gain, extra_gain] |
| `edges[].to`, `.evo` | usize, bool | destino; `true` = digievoluir, `false` = devolver |
| `edges[].min_level`, `.abi_req` | usize | nível e ABI exigidos (devolver: 1 e 0) |
| `edges[].train` | → u32[] | pontos de treino exigidos se trocar no nível L |
| `edges[].abi_gain`, `.extra_gain` | → u16[] | ABI e bônus de nível máximo ganhos trocando no nível L |
| `target`, `full` | usize, u32 | índice do alvo; bitmask com todas as skills pedidas |
| `target_abi`, `abi_max` | usize | ABI pedido; teto útil de ABI (maior ABI exigido no jogo) |
| `max_extra`, `level_cap` | usize | teto do bônus de nível máximo; nível máximo do jogo (99) |
| `step_cost` | u64 | custo por troca (+10⁷ no modo batalhas) |
| `weight` | f64 | A* ponderado (`f = g + weight·h`; 1.0 = ótimo) |
| `starts` | [usize, usize][] | (espécie, ABI inicial) |
| `training_points` | u32[] | pontos de treino disponíveis por ABI |
| `max_expansions` | u64 | orçamento da busca |
| `free_target` | bool | upar o alvo no fim não custa (padrão `false` no Rust) |
| `abi_bucket` | usize | faixa de ABI da heurística; o Python manda sempre 1 (exata) |
| `battle_unit` | u64 | custo de 1 batalha (10¹²); > 0 liga "menos espécies diferentes"; 0 no modo EXP |

Saída (`struct Output`, stdout): `found`, `cost`, `moves[]` (`species`, `level`, `to` ou `null`, `action` =
`evolve`/`devolve`/`finish`), `expansions`, `heuristic_ms`, `search_ms`, `simplify_ms`, `h_start` (não usado pelo Python).
`fast.run_rust` traduz índices em ids e chama `Search.build_result`, que recalcula EXP, skills, ABI e treino de cada passo.

## Mudando a busca

1. Mude a regra nos dois lados (ou só no Python, se for pré-cálculo que vai pronto no JSON).
2. Campo novo no contrato: `build_problem` + `struct Problem`, com `#[serde(default)]` se puder faltar.
3. `cargo build --release --manifest-path search-rs/Cargo.toml` e `pytest` (`test_rust_matches_python` compara custos).
4. Desempenho no ambiente do Render: `docker build -t dbo . && docker run --rm --cpus=0.1 -m 512m -p 8000:8000 dbo`
   e pedir a Lilithmon com 4 skills (referência ~2,2 s). Exemplos de saída do CLI em `examples/`.
