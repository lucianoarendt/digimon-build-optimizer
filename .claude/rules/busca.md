---
paths:
  - "src/digimon_optimizer/core/search.py"
  - "src/digimon_optimizer/core/fast.py"
  - "search-rs/**"
---
# Busca (A* em Python e em Rust)

- Leia `docs/busca.md` antes: tem o estado, a heurística e o contrato JSON campo a campo.
- O algoritmo existe duas vezes: `core/search.py` (referência, `engine="python"`) e `search-rs/src/main.rs`
  (o que o site usa). Mudança de regra ou de custo vale para os dois; `tests/test_search.py::test_rust_matches_python`
  compara o custo nos dois motores.
- O Python pré-calcula tudo que depende do jogo (`fast.build_problem`); o Rust não conhece regras do jogo.
  Campo novo no contrato: `build_problem` + `struct Problem` (use `#[serde(default)]` para compatibilidade).
- Depois de mudar o Rust: `cargo build --release --manifest-path search-rs/Cargo.toml` e `pytest`.
- Desempenho: o Render free tem 0,1 CPU (~10x mais lento que um núcleo). Medir com
  `docker run --cpus=0.1 -m 512m`; referência: Lilithmon com 4 skills ~2,2 s nesse limite.
