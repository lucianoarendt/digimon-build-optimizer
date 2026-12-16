"""Consulta os dados de um jogo sem abrir o game_data.json inteiro (220 KB).

Uso:
  python scripts/inspect_data.py Lilithmon                 # espécie: requisitos, evoluções, skills
  python scripts/inspect_data.py "Spirit Drain"            # skill: tipo e quem ensina em que nível
  python scripts/inspect_data.py lilith                    # sem nome exato: lista os parecidos
  python scripts/inspect_data.py Agumon --game cyber_sleuth_ce
Formato completo do JSON: docs/dados.md.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from digimon_optimizer.core.models import GameData, Species  # noqa: E402
from digimon_optimizer.games import GAMES, load_game  # noqa: E402


def _names(d: GameData, ids) -> str:
    return ", ".join(f"{d.species[i].name} ({i})" for i in ids) or "-"


def show_species(d: GameData, sp: Species) -> None:
    print(f"{sp.name}  id={sp.id}  {sp.stage}  {sp.attribute}/{sp.type}  memória={sp.memory}")
    print(f"  nível máx. base {sp.max_level}  curva EXP {sp.exp_curve}  crescimento {sp.growth_type}  "
          f"signatures {sp.signature_skills}")
    print(f"  stats base x100 (hp sp atk def int spd): {' '.join(map(str, sp.base_stats))}")
    print(f"  requisitos para virar {sp.name}: {sp.requirements or '-'}")
    if sp.special_requirement:
        print(f"  requisito especial: {d.special.get(sp.id, 'sim (sem detalhe)')}")
    locks = [name for name, ids in d.locks.items() if sp.id in ids]
    if locks:
        print(f"  travado por: {', '.join(locks)}")
    print(f"  vem de: {_names(d, sp.evolves_from)}")
    print(f"  vira:   {_names(d, sp.evolves_to)}")
    print("  skills herdáveis:")
    for sid, lv in sorted(sp.skills.items(), key=lambda x: x[1]):
        print(f"    nv {lv:>2}  {d.skills.get(sid, sid)} ({sid}, {d.skill_kinds.get(sid, '?')})")


def show_skill(d: GameData, sid: str) -> None:
    print(f"{d.skills[sid]}  id={sid}  tipo={d.skill_kinds.get(sid, '?')}")
    teachers = sorted((sp.skills[sid], sp.name, sp.id, sp.stage) for sp in d.species.values() if sid in sp.skills)
    print(f"  ensinada por {len(teachers)}:")
    for lv, name, i, stage in teachers:
        print(f"    nv {lv:>2}  {name} ({i}, {stage})")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nomes", nargs="+", help="nome (ou id) de Digimon ou de skill")
    ap.add_argument("--game", default="cyber_sleuth_ce", choices=sorted(GAMES))
    a = ap.parse_args(argv)
    d = load_game(a.game)
    found = True
    for raw in a.nomes:
        key = raw.strip().lower()
        sps = [s for s in d.species.values() if s.name.lower() == key or s.id == raw]
        sks = [k for k, n in d.skills.items() if n.lower() == key]
        for s in sps:
            show_species(d, s)
        for k in sks:
            show_skill(d, k)
        if not sps and not sks:
            near = sorted({s.name for s in d.species.values() if key in s.name.lower()}
                          | {n for n in d.skills.values() if key in n.lower()})
            print(f"Nada com o nome exato '{raw}'." + (f" Parecidos: {', '.join(near[:30])}" if near else ""))
            found = False
        print()
    return 0 if found else 1


if __name__ == "__main__":
    raise SystemExit(main())
