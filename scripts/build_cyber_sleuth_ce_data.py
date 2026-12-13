"""Gera o JSON de dados do Digimon Story Cyber Sleuth: Complete Edition.

Fontes (tabelas extraídas do jogo pela comunidade):
  --pathfinder  game_data.json de github.com/tshadowknight/DigiPathFinder_standalone
                (evoluções, requisitos, skills herdáveis por nível, nomes)
  --stats       cyber_sleuth_stats.json de github.com/caiocerqueira023-svg/vbhelper
                (curva de EXP de cada espécie e tabelas de EXP, licença MIT)

Uso:
  python scripts/build_cyber_sleuth_ce_data.py --pathfinder PATH --stats PATH
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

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
COND_KEYS = {"LVL": "level", "HP": "hp", "SP": "sp", "ATK": "atk", "DEF": "def",
             "INT": "int", "SPD": "spd", "ABI": "abi", "CAM": "cam"}


def build(pathfinder: Path, stats: Path) -> dict:
    pf = json.loads(pathfinder.read_text(encoding="utf-8"))
    st = json.loads(stats.read_text(encoding="utf-8"))
    names = pf["digimonNames"]["English"]
    move_names = pf["moveNames"]["English"]
    vb = {s["id"]: s for s in st["species"]}

    species: dict[str, dict] = {}
    skipped = []
    for sid, raw in pf["digiData"].items():
        base = raw.get("baseStats", {})
        if "level" not in base:  # entradas sem estágio (NPC/inimigos) não são jogáveis
            skipped.append(names.get(sid, sid))
            continue
        conds = raw.get("conditions", {})
        req = {COND_KEYS[k]: int(v) for k, v in conds.items() if k in COND_KEYS}
        species[sid] = {
            "name": names[sid],
            "stage": STAGES[base["level"]],
            "max_level": int(base["maxLevel"]),
            "exp_curve": str(vb[int(sid)]["curve"]),
            # stats do jogo em centésimos (HP: exibido = armazenado * 10), ordem HP SP ATK DEF INT SPD
            "base_stats": vb[int(sid)]["base"],
            "growth_type": str(vb[int(sid)]["growthType"]),
            "signature_skills": len(raw["moveDetails"].get("signature", {})),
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
        "stages": list(STAGES.values()),
        "exp_curves": st["expCurves"],
        # ganho de stats por nível (centésimos), ordem HP SP ATK DEF INT SPD
        "growth": st["growth"],  # EXP total para atingir os níveis 1..99
        "skills": {m: move_names[m] for m in sorted(used, key=int)},
        "species": species,
        "_skipped": skipped,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pathfinder", type=Path, required=True)
    ap.add_argument("--stats", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    data = build(a.pathfinder, a.stats)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(data['species'])} espécies, {len(data['skills'])} skills -> {a.out}")
    print("ignoradas:", ", ".join(data["_skipped"]))


if __name__ == "__main__":
    main()
