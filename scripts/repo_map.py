"""Mapa do código para navegar sem abrir arquivos inteiros, e checagem da documentação.

Uso:
  python scripts/repo_map.py              # por arquivo: linhas, classes e funções (com a 1ª linha da docstring)
  python scripts/repo_map.py core/fast    # só os arquivos cujo caminho contém o texto
  python scripts/repo_map.py --big        # arquivos de texto grandes (candidatos a ler por partes)
  python scripts/repo_map.py --check      # caminhos citados em CLAUDE.md, docs/ e .claude/ existem?
Só biblioteca padrão. O --check também roda em tests/test_repo.py.
"""
from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = (".py", ".rs", ".js")
TEXT = CODE + (".html", ".css", ".md", ".toml", ".json", ".yaml", ".txt")
DOCS = ["CLAUDE.md", "docs", ".claude"]
# pastas que só existem depois de instalar o pacote ou compilar o Rust: os docs citam, mas podem faltar
GENERATED = ("build", "search-rs/target")
BIG_LINES, BIG_BYTES = 400, 30_000


def tracked() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        files = [ROOT / p for p in out.splitlines()]
    except (OSError, subprocess.CalledProcessError):
        files = [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    skip = ("build", "target", "vendor", "__pycache__")
    return [p for p in files if p.exists() and not any(s in p.relative_to(ROOT).parts for s in skip)]


def _doc(node) -> str:
    d = ast.get_docstring(node)
    return f"  # {d.splitlines()[0]}" if d else ""


def py_symbols(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append(f"  {n.lineno:>4} def {n.name}(){_doc(n)}")
        elif isinstance(n, ast.ClassDef):
            out.append(f"  {n.lineno:>4} class {n.name}{_doc(n)}")
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and not m.name.startswith("__"):
                    out.append(f"  {m.lineno:>4}   .{m.name}(){_doc(m)}")
    return out


RS = re.compile(r"^(?:pub )?(fn|struct|enum) (\w+)")
JS = re.compile(r"^(?:async )?function (\w+)|^(?:const|let) (\w+) = (?:async )?\(")


def text_symbols(path: Path) -> list[str]:
    pat = RS if path.suffix == ".rs" else JS
    out = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = pat.match(line)
        if m:
            kind, name = (m.group(1), m.group(2)) if pat is RS else ("function", m.group(1) or m.group(2))
            out.append(f"  {i:>4} {kind} {name}")
    return out


def show_map(filters: list[str]) -> None:
    for p in sorted(tracked()):
        rel = p.relative_to(ROOT).as_posix()
        if p.suffix not in CODE or (filters and not any(f in rel for f in filters)):
            continue
        n = len(p.read_text(encoding="utf-8").splitlines())
        print(f"{rel}  ({n} linhas)")
        print("\n".join(py_symbols(p) if p.suffix == ".py" else text_symbols(p)))


def show_big() -> None:
    rows = []
    for p in tracked():
        if p.suffix in TEXT:
            b = p.stat().st_size
            n = len(p.read_text(encoding="utf-8", errors="replace").splitlines())
            if n > BIG_LINES or b > BIG_BYTES:
                rows.append((b, n, p.relative_to(ROOT).as_posix()))
    for b, n, rel in sorted(rows, reverse=True):
        print(f"{b / 1024:7.1f} KB {n:6} linhas  {rel}")


PATH_RE = re.compile(r"`([\w./*<>-]+/[\w./*<>-]*|[\w-]+\.(?:py|rs|md|toml|json|js|css|html|yaml))`")


def check_refs() -> list[str]:
    """Caminhos entre crases nos docs que não existem. Ignora padrões (<x>, *) e caminhos de URL."""
    docs = []
    for d in DOCS:
        p = ROOT / d
        docs += [p] if p.is_file() else sorted(p.rglob("*.md"))
    bases = [ROOT, ROOT / "src/digimon_optimizer", ROOT / "src/digimon_optimizer/web"]
    problems = []
    for doc in docs:
        for ref in PATH_RE.findall(doc.read_text(encoding="utf-8")):
            ref = ref.split("::")[0].rstrip("/.")
            if any(c in ref for c in "<>*") or ref.startswith(("/", "http", "dbo:")):
                continue
            if any(ref == g or ref.startswith(g + "/") for g in GENERATED):
                continue
            if not any((b / ref).exists() for b in bases) and not any(ROOT.glob(f"**/{ref}")):
                problems.append(f"{doc.relative_to(ROOT).as_posix()}: `{ref}` não existe")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("filtros", nargs="*")
    ap.add_argument("--big", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if a.check:
        probs = check_refs()
        print("\n".join(probs) or "Referências OK")
        return 1 if probs else 0
    show_big() if a.big else show_map(a.filtros)
    return 0


if __name__ == "__main__":
    sys.exit(main())
