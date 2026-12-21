"""Página "Onde upar" com a tabela de todos os lugares por capítulo já no HTML.

A ferramenta (grind.js) mostra só o capítulo escolhido, pela API; esta tabela é só leitura e serve para a visão geral
e para quem não roda o JS (Google). EXP sempre base, sem PlatinumNumemon nem Tactician USB.
"""
from __future__ import annotations

from functools import lru_cache
from html import escape

from digimon_optimizer import grinding
from digimon_optimizer.web import i18n


def _num(n: int, lang: str) -> str:
    return f"{n:,}".replace(",", "." if lang == "pt" else ",")


def _row(a: dict, lang: str) -> str:
    rare = {e["name"] for e in a["rare"]}
    enemies = ", ".join(
        f'<span class="{"rare" if e["name"] in rare else "gt-e"}">{escape(e["name"])} {_num(e["exp"], lang)}</span>'
        for e in a["enemies"])
    note = f"<small>{escape(a['note'])}</small>" if a["note"] else ""
    return (f'<tr><th scope="row">{escape(a["name"])}{note}</th>'
            f'<td class="gt-num" data-l="{i18n.t("grind.all_avg", lang)}">{_num(a["avg_exp"], lang)}</td>'
            f'<td class="gt-num" data-l="{i18n.t("grind.all_max", lang)}">{_num(a["max_exp"], lang)}</td>'
            f'<td class="gt-en">{enemies}</td></tr>')


def _game(game: str, lang: str) -> str:
    chapters = grinding.by_chapter(game, lang)
    head = "".join(f'<th scope="col"{cls}>{i18n.t(k, lang)}</th>' for k, cls in (
        ("grind.all_place", ""), ("grind.all_avg", ' class="gt-num"'), ("grind.all_max", ' class="gt-num"'),
        ("grind.all_enemies", "")))
    bodies = "".join(
        f'<tbody><tr class="gt-ch"><th colspan="4" scope="rowgroup">{i18n.t("js.chapter_n", lang).replace("{n}", str(c))}'
        f'</th></tr>{"".join(_row(a, lang) for a in areas)}</tbody>' for c, areas in chapters)
    title = escape(grinding.GAMES[game]["title"])
    count = i18n.t("grind.all_count", lang).format(n=sum(len(areas) for _, areas in chapters))
    return (f'<details class="adv gt-game"><summary><h3>{title}</h3> <span class="muted adv-sum">{count}</span></summary>'
            f'<table class="gt"><thead><tr>{head}</tr></thead>{bodies}</table></details>')


@lru_cache(maxsize=2)
def tables(lang: str) -> str:
    """Uma tabela recolhida por jogo."""
    return "\n".join(_game(g, lang) for g in grinding.GAMES)


def page(lang: str) -> str:
    return i18n.render("grind", lang, parts={"@grind_tables": tables(lang)})
