---
name: mudar-busca
description: Mudar o algoritmo de busca (A*), o custo, a heurística ou uma regra que a busca usa, mantendo Python e Rust iguais e medindo o desempenho no limite do Render. Use ao mexer em core/search.py, core/fast.py ou search-rs/.
---
# Mudar a busca

Leia antes `docs/busca.md` (modelo, onde fica cada parte, contrato JSON). Não leia `game_data.json`; use
`python scripts/inspect_data.py <nome>`.

1. **Decida o lado**: regra do jogo (ABI, treino, skills, requisitos) → só Python (`games/<jogo>/rules.py` ou
   pré-cálculo em `fast.build_problem`), vai pronta no JSON. Mudança no algoritmo ou no custo → `core/search.py`
   **e** `search-rs/src/main.rs`.
2. **Contrato**: campo novo em `build_problem` + `struct Problem` (`#[serde(default)]` se puder faltar) + tabela em `docs/busca.md`.
3. **Compilar**: `cargo build --release --manifest-path search-rs/Cargo.toml`.
4. **Testar**: `pytest tests/test_search.py` (inclui `test_rust_matches_python`), depois `pytest`.
   Heurística mexida: rode um caso com `DBO_CHECK_H=1` e confira que o stderr não acusa diferença.
5. **Comparar resultado**: `python -m digimon_optimizer.cli` com os casos de `examples/` (o nome do arquivo diz
   os parâmetros); custo diferente precisa de explicação.
6. **Medir no limite do Render** (0,1 CPU): `docker build -t dbo .` e
   `docker run --rm --cpus=0.1 -m 512m -p 8000:8000 dbo`; pedir Lilithmon, ABI 200, 4 skills
   (Acceleration Boost, Mental Charge, Safety Guard, Spirit Drain). Referência: ~2,2 s. Relate antes/depois.
7. Atualize `docs/busca.md` e, se mudou o porquê, `docs/DECISIONS.md`.
