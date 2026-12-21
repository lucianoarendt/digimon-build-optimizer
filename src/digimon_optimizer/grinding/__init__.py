"""Recomenda onde upar dado o jogo e o capítulo em que o jogador está.

Separado do otimizador: só usa a tabela de encontros de data.py.
"""
from __future__ import annotations

from statistics import mean, median

from . import en
from .data import GAMES, SOURCES

__all__ = ["GAMES", "SOURCES", "by_chapter", "multiplier", "recommend"]


def multiplier(platinum_numemon: int = 0, tactician_usbs: int = 0) -> int:
    """Fator sobre a EXP base: (PlatinumNumemon + 1) x (Tactician USBs + 1)."""
    return (platinum_numemon + 1) * (tactician_usbs + 1)


def _summary(area: dict) -> dict:
    exps = [e["exp"] for e in area["enemies"]]
    med = median(exps)
    # inimigos raros (GoldNumemon, PlatinumSukamon...) dão muito mais e distorceriam a média
    rare = [e for e in area["enemies"] if e["exp"] > 3 * med]
    common = [e for e in area["enemies"] if e not in rare]
    return {"avg": round(mean(e["exp"] for e in common)), "max": max(e["exp"] for e in common), "rare": rare}


def by_chapter(game: str, lang: str = "pt") -> list[tuple[int, list[dict]]]:
    """Todas as áreas do jogo, agrupadas pelo capítulo em que abrem; em cada um, da maior para a menor EXP média.

    EXP base. Capítulos sem área nova ficam de fora."""
    out: dict[int, list[dict]] = {}
    for a in GAMES[game]["areas"]:
        s = _summary(a)
        out.setdefault(a["chapter"], []).append({
            "name": a["name"], "avg_exp": s["avg"], "max_exp": s["max"], "rare": s["rare"],
            "enemies": sorted(a["enemies"], key=lambda e: -e["exp"]), "note": en.text(a["note"], lang, en.NOTES),
        })
    return [(c, sorted(areas, key=lambda a: (-a["avg_exp"], -a["max_exp"], a["name"]))) for c, areas in sorted(out.items())]


def recommend(game: str, chapter: int, platinum_numemon: int = 0, tactician_usbs: int = 0, top: int = 5,
              lang: str = "pt") -> dict:
    """Áreas acessíveis até `chapter`, da maior para a menor EXP média por inimigo.

    chapter = último capítulo + 1 significa pós-jogo.
    """
    g = GAMES[game]
    if not 1 <= chapter <= g["chapters"] + 1:
        raise ValueError(f"Capítulo fora do intervalo 1-{g['chapters'] + 1}")
    if not (0 <= platinum_numemon <= 3 and 0 <= tactician_usbs <= 9):
        raise ValueError("Use 0-3 PlatinumNumemon e 0-9 Tactician USBs")
    mult = multiplier(platinum_numemon, tactician_usbs)

    def is_open(a: dict) -> bool:
        closed = g["closed"].get(a["name"])
        return a["chapter"] <= chapter and not (closed and closed[0] <= chapter <= closed[1])

    pick = next(((name, src) for start, end, name, src in g["picks"] if start <= chapter <= end), None)

    areas = []
    for a in g["areas"]:
        if not is_open(a):
            continue
        s = _summary(a)
        areas.append({
            "name": a["name"],
            "chapter": a["chapter"],
            "new": a["chapter"] == chapter,
            "avg_exp": s["avg"],
            "max_exp": s["max"],
            "avg_exp_setup": s["avg"] * mult,
            "max_exp_setup": s["max"] * mult,
            "enemies": sorted(a["enemies"], key=lambda e: -e["exp"]),
            "rare": [{**e, "exp_setup": e["exp"] * mult} for e in s["rare"]],
            "note": en.text(a["note"], lang, en.NOTES),
            "pick": None,
        })
    areas.sort(key=lambda a: (-a["avg_exp"], -a["max_exp"], a["name"]))
    if pick:
        i = next(i for i, a in enumerate(areas) if a["name"] == pick[0])
        areas[i]["pick"] = {"source": SOURCES[pick[1]][0], "url": SOURCES[pick[1]][1]}
        areas.insert(0, areas.pop(i))

    tips = [{"text": en.text(text, lang, en.TIPS), "source": SOURCES[src][0], "url": SOURCES[src][1]}
            for start, end, text, src in g["tips"]
            if start <= chapter and (end is None or chapter <= end)]
    upcoming = [{"name": a["name"], "chapter": a["chapter"], "avg_exp": _summary(a)["avg"]}
                for a in g["areas"] if not is_open(a) and a["chapter"] > chapter]
    best_now = max((a["avg_exp"] for a in areas), default=0)
    upcoming = sorted((u for u in upcoming if u["avg_exp"] > best_now), key=lambda u: (u["chapter"], -u["avg_exp"]))[:3]

    return {
        "game": game,
        "title": g["title"],
        "chapter": chapter,
        "postgame": chapter > g["chapters"],
        "multiplier": mult,
        "areas": areas[:top],
        "others": len(areas) - min(top, len(areas)),
        "upcoming": upcoming,
        "tips": tips,
        "source": {"name": SOURCES[g["source"]][0], "url": SOURCES[g["source"]][1]},
    }
