"""Linha de comando do otimizador.

Exemplo:
  python -m digimon_optimizer.cli --target Lilithmon --abi 200 --cam 100 \\
      --skill "Acceleration Boost" --skill "Mental Charge" --skill "Safety Guard" --skill "Spirit Drain"
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict

from digimon_optimizer.core.search import Query, Result, Step, optimize
from digimon_optimizer.games import GAMES, load_rules, locked_reason

ACTIONS = {"evolve": "digievolui para", "devolve": "devolve para", "finish": "pronto"}
STAT_NAMES = {"hp": "HP", "sp": "SP", "atk": "ATK", "def": "DEF", "int": "INT", "spd": "SPD"}


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _key(s: Step):
    return (s.species, s.level, s.action, s.to)


def format_result(res: Result, data) -> str:
    name = lambda sid: data.species[sid].name  # noqa: E731
    lines = [f"EXP total: {fmt(res.total_exp)} em {res.transformations} trocas de espécie"]
    if res.battles is not None:
        lines.append(f"Batalhas estimadas: {res.battles}")
    if res.cam_used:
        lines.append(f"Maior CAM exigido no caminho: {res.cam_used}")
    for w in res.warnings:
        lines.append(f"Aviso: {w}")
    lines.append("")
    steps, i, n = res.steps, 0, 1
    while i < len(steps):
        # ciclos de 2 passos repetidos (ex.: farm de ABI entre Baby e In-Training)
        j = i
        while j + 3 < len(steps) and _key(steps[j]) == _key(steps[j + 2]) and _key(steps[j + 1]) == _key(steps[j + 3]):
            j += 2
        if j > i:
            a, b = steps[i], steps[i + 1]
            reps = (j - i) // 2 + 1
            exp = (a.exp + b.exp) * reps
            lines.append(f"{n:>2}. Repita {reps}x: {name(a.species)} até nível {a.level}, {ACTIONS[a.action]} "
                         f"{name(a.to)}; {name(b.species)} até nível {b.level}, {ACTIONS[b.action]} {name(b.to)} "
                         f"({fmt(exp)} EXP no total). ABI fica {steps[j + 1].abi_after}.")
            i = j + 2
        else:
            s = steps[i]
            txt = f"{n:>2}. {name(s.species)} até nível {s.level} ({fmt(s.exp)} EXP)"
            if s.level == 1:
                txt = f"{n:>2}. {name(s.species)} no nível 1"
            elif s.action == "finish" and s.exp == 0:
                txt = f"{n:>2}. {name(s.species)} upando normalmente até o nível {s.level} (EXP não contada)"
            if s.learned:
                txt += f", aprende {', '.join(data.skills[k] for k in s.learned)}"
            if s.action == "finish":
                txt += ". Pronto!"
            else:
                txt += f", {ACTIONS[s.action]} {name(s.to)}. ABI {s.abi_after}, nível máx. {s.max_level_after}"
                if s.cam_required:
                    txt += f", CAM {s.cam_required}"
            if s.training:
                pts = ", ".join(f"{STAT_NAMES[k]} +{v}" for k, v in s.training.items())
                txt += f". Precisa de treino no DigiFarm: {pts}"
            lines.append(txt)
            i += 1
        n += 1
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Otimizador de builds de Digimon (A*, custo em EXP)")
    ap.add_argument("--game", default="cyber_sleuth_ce", choices=list(GAMES))
    ap.add_argument("--target", required=True, help="Digimon alvo, ex.: Lilithmon")
    ap.add_argument("--abi", type=int, default=0, help="ABI desejado no final")
    ap.add_argument("--skill", action="append", default=[], help="skill herdável desejada (repita)")
    ap.add_argument("--cam", type=int, default=0, help="CAM máximo aceito nas digievoluções (0 = o menor possível)")
    ap.add_argument("--start", action="append", default=[], help="Digimon inicial (padrão: Baby mais próximo)")
    ap.add_argument("--start-abi", type=int, default=0)
    ap.add_argument("--step-cost", type=int, default=1000,
                    help="custo extra em EXP por troca de espécie, para evitar centenas de trocas (0 = só EXP)")
    ap.add_argument("--weight", type=float, default=1.0,
                    help="1.0 = ótimo garantido; 1.1 = até 10%% acima do ótimo, bem mais rápido")
    ap.add_argument("--exp-per-battle", type=int, default=0,
                    help="late game: minimiza batalhas, cada uma dando essa EXP (ex.: 45000 em Kowloon Lv. 5)")
    ap.add_argument("--count-target-leveling", action="store_true",
                    help="conta a EXP de upar o alvo no final (padrão: não conta, ele vai ao máximo de qualquer jeito)")
    ap.add_argument("--allow-special", action="store_true",
                    help="aceita toda evolução especial (item, DNA, Mode Change)")
    ap.add_argument("--special", action="append", default=[], choices=("item", "dna", "mode"),
                    help="aceita só este tipo de evolução especial (pode repetir)")
    ap.add_argument("--hackers-memory", action="store_true",
                    help="já completei o Hacker's Memory: libera a linha Arcadiamon, os Espíritos e Hudiemon")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    locks = () if a.hackers_memory else ("hackers_memory",)
    rules = load_rules(a.game, locks)
    d = rules.data
    for name in [a.target, *a.start]:
        if locked_reason(a.game, name, locks):
            print(f"Erro: {name} só fica disponível depois de completar o Hacker's Memory "
                  "(use --hackers-memory)", file=sys.stderr)
            return 2
    try:
        q = Query(
            target=d.by_name(a.target).id,
            target_abi=a.abi,
            skills=tuple(d.skill_id(s) for s in a.skill),
            cam_max=a.cam,
            start=tuple(d.by_name(s).id for s in a.start),
            start_abi=a.start_abi,
            allow_special=a.allow_special,
            # já ter completado o HM libera as evoluções que só pedem isso (linha Arcadiamon, Hudiemon)
            special_kinds=frozenset(a.special) | ({"hm"} if a.hackers_memory else frozenset()),
            step_cost=a.step_cost,
            weight=a.weight,
            exp_per_battle=a.exp_per_battle,
            free_target_leveling=not a.count_target_leveling,
        )
        t = time.time()
        res = optimize(rules, q)
    except (KeyError, ValueError) as e:
        print(f"Erro: {e.args[0]}", file=sys.stderr)
        return 2
    if res is None:
        print("Nenhum caminho encontrado.", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(asdict(res), ensure_ascii=False, indent=1))
    else:
        print(format_result(res, d))
        print(f"\n({time.time() - t:.1f}s, {fmt(res.expansions)} estados expandidos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
