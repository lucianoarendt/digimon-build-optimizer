"""Página Field Guide: o save é lido no navegador; o servidor só manda a lista recolhida dos 341 Digimon
(com link para a Árvore), para a página ter conteúdo mesmo sem save e o Google achar cada Digimon."""
from __future__ import annotations

from functools import lru_cache
from html import escape

from digimon_optimizer.games import load_game
from digimon_optimizer.web import i18n, tree_page

GAME = "cyber_sleuth_ce"


def _name(d, e: dict, lang: str) -> str:
    """Link para a Árvore; os NX (sem evoluções) não têm página lá e ficam só com o nome."""
    if e["id"] in tree_page.slugs():
        return tree_page.link(d, e["id"], lang)
    return f'<span class="fg-all-plain">{escape(e["name"])}</span>'


@lru_cache(maxsize=2)
def all_html(lang: str) -> str:
    """Os Digimon do Field Guide do jogo, por estágio e na ordem do jogo (No.), dentro de um <details>."""
    d = load_game(GAME)
    entries = d.field_guide
    groups = ""
    for i, stage in enumerate(d.stages):
        group = [e for e in entries if e["stage"] == stage]
        if not group:
            continue
        items = "".join(f'<li><span class="fg-all-no">No.{e["no"]:03d}</span>{_name(d, e, lang)}</li>' for e in group)
        groups += (f'<details class="adv ta-stage"><summary><i class="ta-dot" style="background:var(--stage{i})"></i>'
                   f'<span>{tree_page.STAGE_NAMES.get(stage, stage)}</span><span class="adv-sum muted">{len(group)}</span>'
                   f'</summary><ul class="ta-list fg-all-list">{items}</ul></details>')
    return (f'<details class="card adv" id="fg-all"><summary><span>{i18n.t("fg.all_t", lang)}</span>'
            f'<span class="adv-sum muted">{i18n.t("tree.all_n", lang).format(n=len(entries))}</span></summary>'
            f'<p class="hint">{i18n.t("fg.all_note", lang)}</p>{groups}</details>')


def page(lang: str) -> str:
    return i18n.render("fieldguide", lang, parts={"@fg_all": all_html(lang)})
