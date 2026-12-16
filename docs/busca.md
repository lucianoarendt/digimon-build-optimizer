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

## Onde está cada parte

| Parte | Python (`core/search.py`) | Rust (`search-rs/src/main.rs`) |
|---|---|---|
| pré-cálculo por espécie/aresta | `Search.prepare`, `training_deficit`, `fast._cached_edge` | recebe pronto |
| níveis candidatos de uma aresta | dentro de `Search.run` | `levels_for`, `options` |
| heurística | `_relaxed_costs`, `_abi_costs`, `h` | `relaxed_layers` (`relaxed` = versão antiga), `abi_costs` |
| laço do A* | `Search.run` | `main` |
| resultado | `Search.build_result` (também usado após o Rust) | `Output` |

## Contrato JSON

`fast.build_problem(search)` → stdin do `dbo-search` (`struct Problem`). Espécies e alvos são **índices** na
lista `ids` que o Python guarda para traduzir a resposta. Vetores "por nível" têm índice = nível (posição 0 sem uso).

| Campo | Tipo | Significado |
|---|---|---|
| `species[]` | lista | uma entrada por espécie, na ordem de `GameData.species` |
| `species[].exp` | u64[] | EXP acumulada até o nível L (no modo batalhas já vem com o peso das batalhas) |
| `species[].base_max` | usize | nível máximo base |
| `species[].mask_at` | u32[] | bitmask das skills-alvo aprendidas até o nível L |
| `species[].skill_levels` | usize[] | níveis em que alguma skill-alvo é aprendida |
| `species[].edges[]` | lista | trocas possíveis a partir desta espécie |
| `edges[].to`, `.evo` | usize, bool | destino; `true` = digievoluir, `false` = devolver |
| `edges[].min_level`, `.abi_req` | usize | nível e ABI exigidos (devolver: 1 e 0) |
| `edges[].train` | u32[] | pontos de treino exigidos se trocar no nível L |
| `edges[].abi_gain`, `.extra_gain` | u16[] | ABI e bônus de nível máximo ganhos trocando no nível L |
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

Saída (`struct Output`, stdout): `found`, `cost`, `moves[]` (`species`, `level`, `to` ou `null`, `action` =
`evolve`/`devolve`/`finish`), `expansions`, `heuristic_ms`, `search_ms`, `h_start` (não usado pelo Python).
`fast.run_rust` traduz índices em ids e chama `Search.build_result`, que recalcula EXP, skills, ABI e treino de cada passo.

## Mudando a busca

1. Mude a regra nos dois lados (ou só no Python, se for pré-cálculo que vai pronto no JSON).
2. Campo novo no contrato: `build_problem` + `struct Problem`, com `#[serde(default)]` se puder faltar.
3. `cargo build --release --manifest-path search-rs/Cargo.toml` e `pytest` (`test_rust_matches_python` compara custos).
4. Desempenho no ambiente do Render: `docker build -t dbo . && docker run --rm --cpus=0.1 -m 512m -p 8000:8000 dbo`
   e pedir a Lilithmon com 4 skills (referência ~2,2 s). Exemplos de saída do CLI em `examples/`.
