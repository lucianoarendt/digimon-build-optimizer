"""Gera o JSON de dados do Digimon Story Cyber Sleuth: Complete Edition.

Fontes (tabelas extraídas do jogo pela comunidade):
  --pathfinder  game_data.json de github.com/tshadowknight/DigiPathFinder_standalone
                (evoluções, requisitos, skills herdáveis por nível, nomes)
  --stats       cyber_sleuth_stats.json de github.com/caiocerqueira023-svg/vbhelper
                (curva de EXP de cada espécie e tabelas de EXP, licença MIT)
  --commands    game_data/clean/data/battle_command.mbe/Command.csv do DigiPathFinder
                (ícone de cada skill no jogo: elemento, cura ou suporte; SP das skills próprias)

As descrições em português vêm de scripts/traducoes_cyber_sleuth.py (o jogo não tem PT).

Uso:
  python scripts/build_cyber_sleuth_ce_data.py --pathfinder PATH --stats PATH --commands PATH
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from traducoes_cyber_sleuth import SUPPORT_PT, frases, traduz_skill

OUT = Path(__file__).resolve().parents[1] / "src/digimon_optimizer/games/cyber_sleuth_ce/data/game_data.json"

# Nomes internos do jogo -> nomes usados pela comunidade (ordem = ordem de estágio).
STAGES = {
    "training_1": "baby",
    "training_2": "in_training",
    "child": "rookie",
    "adult": "champion",
    "perfect": "ultimate",
    "ultimate": "mega",
    "ultra": "ultra",
}
ARMOR = 8  # estágio Armor na tabela do jogo; o DigiPathFinder não o nomeia, então vem do --stats
COND_KEYS = {"LVL": "level", "HP": "hp", "SP": "sp", "ATK": "atk", "DEF": "def",
             "INT": "int", "SPD": "spd", "ABI": "abi", "CAM": "cam"}

# A fonte usa os nomes japoneses onde a versão ocidental (PC/Switch) trocou a Digimon:
# Sistermon Noir virou Sistermon Ciel (mesmo id, recolorida de azul), com outros nomes de ataque.
NOMES_OCIDENTAIS = {"783": "Sistermon Ciel", "784": "Sistermon C (Awake.)"}
ATAQUES_OCIDENTAIS = {"1333": "Silent Bullet", "1334": "Fury Fire",
                      "1339": "Silent Bullet (Awake)", "1340": "Fury Fire (Awake)"}

# coluna Icon da battle_command -> tipo mostrado no site (static/img/skill/<tipo>.*)
SKILL_ICONS = {"1": "neutral", "2": "fire", "3": "water", "4": "plant", "5": "electric", "6": "earth",
               "7": "wind", "8": "light", "9": "dark", "10": "heal", "11": "support"}


def skill_kinds(commands: Path, descriptions: dict[str, str], used: set[str]) -> dict[str, str]:
    """Tipo de cada skill: elemento, heal, buff ou debuff (suporte que baixa stats do inimigo)."""
    icons = {r["skillID"]: r["Icon"] for r in csv.DictReader(commands.open(encoding="utf-8"))}
    out = {}
    for m in sorted(used, key=int):
        kind = SKILL_ICONS[icons[m]]
        if kind == "support":
            kind = "debuff" if descriptions.get(m, "").startswith("Decreases") else "buff"
        out[m] = kind
    return out


def support_skills(pf: dict, used: set[str]) -> dict[str, dict]:
    """Support Skill (passiva de cada espécie): nome e descrição em inglês e português."""
    names, descs = pf["supportSkillNames"]["English"], pf["supportSkillDescriptions"]["English"]
    faltam = sorted(used - SUPPORT_PT.keys(), key=int)
    if faltam:
        raise SystemExit(f"Support Skills sem tradução em traducoes_cyber_sleuth.py: {faltam}")
    return {i: {"name": names[i], "desc": " ".join(frases(descs[i])), "desc_pt": SUPPORT_PT[i]}
            for i in sorted(used, key=int)}


def signature_moves(pf: dict, commands: Path, used: set[str]) -> dict[str, dict]:
    """Skills próprias (Special Moves): nome, tipo do ícone, SP e descrição em inglês e português.

    Nome e descrição ficam no texto de id skillTextId (difere do skillID em poucas skills)."""
    rows = {r["skillID"]: r for r in csv.DictReader(commands.open(encoding="utf-8"))}
    names, descs = pf["sigMoves"]["English"], pf["moveDescriptions"]["English"]
    out, faltam = {}, set()
    for m in sorted(used, key=int):
        r = rows[m]
        desc = descs[r["skillTextId"]]
        pt, sem = traduz_skill(desc)
        faltam.update(sem)
        kind = SKILL_ICONS[r["Icon"]]
        if kind == "support":
            kind = "debuff" if desc.startswith(("Decreases", "Reduces")) else "buff"
        out[m] = {"name": ATAQUES_OCIDENTAIS.get(m, names[r["skillTextId"]]), "kind": kind, "sp": int(r["SP Cost"]),
                  "desc": " ".join(frases(desc)), "desc_pt": pt}
    if faltam:
        raise SystemExit("frases sem tradução em traducoes_cyber_sleuth.py:\n" + "\n".join(sorted(faltam)))
    return out


def build(pathfinder: Path, stats: Path, commands: Path) -> dict:
    pf = json.loads(pathfinder.read_text(encoding="utf-8"))
    st = json.loads(stats.read_text(encoding="utf-8"))
    names = {**pf["digimonNames"]["English"], **NOMES_OCIDENTAIS}
    move_names = pf["moveNames"]["English"]
    vb = {s["id"]: s for s in st["species"]}

    species: dict[str, dict] = {}
    skipped = []
    for sid, raw in pf["digiData"].items():
        base = raw.get("baseStats", {})
        stage = STAGES.get(base.get("level", ""))
        if stage is None and vb.get(int(sid), {}).get("stage") == ARMOR:
            stage = "armor"
        if stage is None:  # entradas sem estágio (NPC/inimigos) não são jogáveis
            skipped.append(names.get(sid, sid))
            continue
        conds = raw.get("conditions", {})
        req = {COND_KEYS[k]: int(v) for k, v in conds.items() if k in COND_KEYS}
        species[sid] = {
            "name": names[sid],
            "stage": stage,
            "max_level": int(base["maxLevel"]),
            "exp_curve": str(vb[int(sid)]["curve"]),
            # stats do jogo em centésimos (HP: exibido = armazenado * 10), ordem HP SP ATK DEF INT SPD
            "base_stats": vb[int(sid)]["base"],
            "growth_type": str(vb[int(sid)]["growthType"]),
            "signature_skills": len(raw["moveDetails"].get("signature", {})),
            # skills próprias (não herdáveis) -> nível em que a espécie aprende
            "signature_moves": {m: int(i["level"]) for m, i in raw["moveDetails"].get("signature", {}).items()},
            "support_skill": base["supportSkill"],
            "memory": int(base["memoryUse"]),
            "attribute": base["attribute"],
            "type": base["type"],
            # requisitos para digievoluir PARA esta espécie
            "requirements": req,
            # requisito especial (item, quest, DNA, Mode Change...) não modelado em números
            "special_requirement": "Other" in conds,
            "evolves_to": [n for n in raw["neighBours"]["next"] if n in pf["digiData"]],
            "evolves_from": [p for p in raw["neighBours"]["prev"] if p in pf["digiData"]],
            # skills herdáveis aprendidas ao atingir o nível X como esta espécie
            "skills": {mid: int(info["level"]) for mid, info in raw["moveDetails"].get("inherited", {}).items()},
        }
    # remove arestas para espécies descartadas
    for s in species.values():
        s["evolves_to"] = [n for n in s["evolves_to"] if n in species]
        s["evolves_from"] = [p for p in s["evolves_from"] if p in species]

    used = {m for s in species.values() for m in s["skills"]}
    return {
        "game": "cyber_sleuth_ce",
        "title": "Digimon Story Cyber Sleuth: Complete Edition",
        "stages": [*STAGES.values(), "armor"],
        "exp_curves": st["expCurves"],  # EXP total para atingir os níveis 1..99
        # ganho de stats por nível (centésimos), ordem HP SP ATK DEF INT SPD
        "growth": st["growth"],
        "skills": {m: move_names[m] for m in sorted(used, key=int)},
        # tipo do ícone da skill: neutral, fire, water, plant, electric, earth, wind, light, dark, heal, buff, debuff
        "skill_kinds": skill_kinds(commands, pf["moveDescriptions"]["English"], used),
        # Support Skill de cada espécie (species[...]["support_skill"])
        "support_skills": support_skills(pf, {s["support_skill"] for s in species.values()}),
        # skills próprias de cada espécie (species[...]["signature_moves"]); kind como em skill_kinds
        "signature_moves": signature_moves(pf, commands, {m for s in species.values() for m in s["signature_moves"]}),
        "species": species,
        "_skipped": skipped,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pathfinder", type=Path, required=True)
    ap.add_argument("--stats", type=Path, required=True)
    ap.add_argument("--commands", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    data = build(a.pathfinder, a.stats, a.commands)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(data['species'])} espécies, {len(data['skills'])} skills -> {a.out}")
    print("ignoradas:", ", ".join(data["_skipped"]))


if __name__ == "__main__":
    main()
