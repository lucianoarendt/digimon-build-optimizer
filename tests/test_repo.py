"""Checagens do repositório que pegam erros antes do deploy (sem rodar o site)."""
import fnmatch
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import repo_map  # noqa: E402


def test_static_files_are_packaged():
    """Todo arquivo de web/static e web/templates entra no pacote. O Render instala com `pip install .`
    (não editável): arquivo fora do package-data dá 404 lá, mesmo funcionando no PC."""
    cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = cfg["tool"]["setuptools"]["package-data"]["digimon_optimizer.web"]
    web = ROOT / "src/digimon_optimizer/web"
    missing = []
    for p in list((web / "static").rglob("*")) + list((web / "templates").rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            rel = p.relative_to(web).as_posix()
            # o "*" do setuptools não atravessa pastas
            if not any(fnmatch.fnmatch(rel, pat) and rel.count("/") == pat.count("/") for pat in patterns):
                missing.append(rel)
    assert not missing, f"Faltam no package-data do pyproject.toml: {sorted(missing)[:10]}"


def test_doc_references_exist():
    """Caminhos citados em CLAUDE.md, docs/ e .claude/ existem (docs não ficam apontando para o nada)."""
    assert repo_map.check_refs() == []
