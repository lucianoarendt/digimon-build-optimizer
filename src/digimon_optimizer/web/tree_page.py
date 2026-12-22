"""Página da árvore com um endereço por Digimon (/evolution-tree/lilithmon, /pt/arvore/lilithmon).

O navegador anda na árvore sozinho (tree.js troca o endereço com pushState, sem recarregar). O que sai daqui é o
primeiro HTML de cada endereço, para quem não roda o JS (Google, prévias de link): título, descrição e os detalhes
do Digimon com links para as digievoluções. O tree.js redesenha os detalhes por cima (renderDetail), então as duas
marcações devem continuar parecidas.
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from html import escape

from digimon_optimizer.core.models import GameData, Species
from digimon_optimizer.games import load_game, load_rules
from digimon_optimizer.web import i18n

GAME = "cyber_sleuth_ce"
STAGE_NAMES = {"baby": "Baby", "in_training": "In-Training", "rookie": "Rookie", "champion": "Champion",
               "ultimate": "Ultimate", "mega": "Mega", "ultra": "Ultra", "armor": "Armor"}
REQ_ORDER = ("level", "abi", "cam", "hp", "sp", "atk", "def", "int", "spd")


def slugify(name: str) -> str:
    """Nome -> trecho do endereço: "MetalGreymon (Blue)" vira "metalgreymon-blue"."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


@lru_cache(maxsize=8)
def slugs(game: str = GAME) -> dict[str, str]:
    """id -> slug de cada espécie da árvore. Nomes repetidos (os Agumon de DLC) ganham -2, -3... na ordem do id."""
    out: dict[str, str] = {}
    used: set[str] = set()
    for s in sorted(load_game(game).species.values(), key=lambda s: int(s.id)):
        if not (s.evolves_to or s.evolves_from):
            continue
        base = slug = slugify(s.name)
        n = 1
        while slug in used:
            n += 1
            slug = f"{base}-{n}"
        used.add(slug)
        out[s.id] = slug
    return out


@lru_cache(maxsize=8)
def _by_slug(game: str = GAME) -> dict[str, str]:
    return {v: k for k, v in slugs(game).items()}


def find(slug: str) -> str | None:
    """id da espécie com esse slug, ou None."""
    return _by_slug().get(slug)


def _canonical_slug(sid: str) -> str:
    """Espécies de mesmo nome dividem o endereço oficial (o da primeira), para o Google não ver cópias."""
    return slugify(load_game(GAME).species[sid].name)


def sitemap_slugs() -> list[str]:
    return sorted({_canonical_slug(sid) for sid in slugs()})


def _js(key: str, lang: str, **params: object) -> str:
    """Texto "js.*" com os {parâmetros} trocados, como o t() do navegador."""
    text = i18n.t("js." + key, lang)
    for k, v in params.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def _icon(sid: str, cls: str = "dicon") -> str:
    return f'<img class="{cls}" src="/static/img/digimon/{sid}.webp" alt="" loading="lazy" decoding="async">'


def _link(d: GameData, sid: str, lang: str) -> str:
    href = i18n.page_url("tree", lang, slugs()[sid])
    return f'<a class="link" href="{href}" data-id="{sid}">{_icon(sid)}{escape(d.species[sid].name)}</a>'


def _requirements(sp: Species, lang: str) -> list[str]:
    names = {"level": _js("lv", lang)}
    return [f"{names.get(k, k.upper())} {sp.requirements[k]}" for k in REQ_ORDER if sp.requirements.get(k)]


def _req_html(sp: Species, lang: str, special: bool = True) -> str:
    parts = [f'<span class="cam-badge">{r}</span>' if r.startswith("CAM ") else r for r in _requirements(sp, lang)]
    if special and sp.special_requirement:
        parts.append(f'<span class="badge">{_js("req_special", lang)}</span>')
    return " · ".join(parts)


def special_detail(d: GameData, sid: str, lang: str) -> list[dict]:
    """GameData.special da espécie com os textos de "where" no idioma da página."""
    return [{**c, "where": [{"game": w["game"], "text": w[lang]} for w in c["where"]]} if "where" in c else c
            for c in d.special.get(sid, [])]


def _hm_line(d: GameData, sp: Species, lang: str) -> tuple[str, list[dict]]:
    """Quem só existe depois do Hacker's Memory por causa da linha: de quem vem, o item que esse pede e as fontes."""
    for x in sp.evolves_from:
        for c in d.special.get(x, []):
            if c["kind"] == "item" and x in d.species:
                return _js("sp_hm_from", lang, x=_link(d, x, lang), i=escape(c["item"])), [c]
    return _js("sp_hm_line", lang), []


def _special_html(d: GameData, sp: Species, lang: str) -> str:
    """O que a evolução especial pede e como conseguir, com as fontes (specialHtml do tree.js)."""
    lines = []
    details = special_detail(d, sp.id, lang)
    kinds = {c["kind"] for c in details}
    for c in details:
        if c["kind"] == "hm":
            lines.append(_js("sp_hm", lang))
        elif c["kind"] == "item":
            where = "".join(f'<li><b>{escape(w["game"])}:</b> {escape(w["text"])}</li>' for w in c["where"])
            lines.append(f'{_js("sp_item", lang, x=escape(c["item"]))}<ul>{where}</ul>')
        elif c["kind"] == "dna":
            a, b = c["with"]
            lines.append(_js("sp_dna", lang, a=_link(d, a, lang), b=_link(d, b, lang)))
        elif c["kind"] == "mode":
            key = "sp_mode_partial" if _requirements(sp, lang) else "sp_mode"
            lines.append(_js(key, lang, x=_link(d, c["from"], lang)))
    if sp.id in d.locks.get("hackers_memory", ()) and not kinds & {"hm", "item"}:
        line, origin = _hm_line(d, sp, lang)
        lines.insert(0, line)
        details = details + origin
    if not lines and sp.special_requirement:
        lines.append(_js("needs_special", lang))
    if not lines:
        return ""
    return (f'<div class="tspecial"><div class="tspecial-h">{_js("sp_title", lang)}</div>'
            f'<ul>{"".join(f"<li>{x}</li>" for x in lines)}</ul>{_sources_html(details, lang)}</div>')


def _how_html(d: GameData, sp: Species, lang: str) -> str:
    """"Como conseguir X": de quem vem, requisitos e, nas especiais, item, onde achar e fontes (howHtml do tree.js)."""
    details = d.special.get(sp.id, [])
    partner = {c["from"] for c in details if c["kind"] == "mode"}  # a troca de forma vai explicada no quadro
    dna = any(c["kind"] == "dna" for c in details)

    def names(ids: list[str]) -> str:
        ids.sort(key=lambda i: (d.stage_index(d.species[i].stage), d.species[i].name.lower()))
        return _js("how_or", lang).join(_link(d, x, lang) for x in ids)

    out = ""
    origin = [x for x in sp.evolves_from if x in d.species and x not in partner]
    if origin and not dna:
        out += f'<p>{_js("how_from", lang, x=names(origin))}</p>'
    elif not sp.evolves_from:
        down = [x for x in sp.evolves_to if x in d.species]
        out += f'<p>{_js("how_down", lang, x=names(down))}</p>' if down else ""
    req = _req_html(sp, lang, special=False)
    if req:
        out += f'<p>{_js("how_req", lang, x=req)}</p>'
    return (f'<section class="how" id="how"><h3>{_js("how_h", lang, x=escape(sp.name))}</h3>'
            f'{out}{_special_html(d, sp, lang)}</section>')


def _sources_html(details: list[dict], lang: str) -> str:
    urls = {s["url"]: s["name"] for c in details for s in c.get("sources", [])}
    links = " · ".join(f'<a href="{escape(u)}" target="_blank" rel="noopener nofollow">{escape(n)}</a>'
                       for u, n in urls.items())
    return f'<p class="tsources">{_js("sp_sources", lang)} {links}</p>' if links else ""


def _stats_html(sp: Species, lang: str) -> str:
    rules = load_rules(GAME)
    try:
        base, top = rules.stats_at(sp, 1), rules.stats_at(sp, 99)
    except (KeyError, IndexError, NotImplementedError):
        return ""

    def num(n: int) -> str:
        return f"{n:,}".replace(",", "." if lang == "pt" else ",")

    rows = "".join(f'<tr><th scope="row">{k.upper()}</th><td class="num-c">{num(base[k])}</td>'
                   f'<td class="num-c"><b>{num(v)}</b></td><td class="bar-c"></td></tr>' for k, v in top.items())
    return (f'<h3>{_js("stats_h", lang)}</h3><table class="stats-table"><thead><tr><th></th>'
            f'<th class="num-c">{_js("stats_base", lang)}</th><th class="num-c">{_js("stats_99", lang)}</th>'
            f'<th class="bar-c" aria-hidden="true"></th></tr></thead><tbody>{rows}</tbody></table>'
            f'<p class="muted stats-note">{_js("stats_note", lang)}</p>')


def _own_html(d: GameData, sp: Species, lang: str) -> str:
    """Support Skill e Special Moves."""
    own = d.own_skills.get(sp.id, {})
    support = d.support_skills.get(own.get("support") or "")
    moves = [m for x in own.get("signature", []) if (m := d.signature_moves.get(x))]

    def card(kind: str, img: str, info: dict, tag: str) -> str:
        desc = (info.get("desc_pt") if lang == "pt" else None) or info["desc"]
        return (f'<li class="own-card" data-kind="{kind}"><span class="own-ic">{img}</span><div class="own-body">'
                f'<div class="own-name"><b>{escape(info["name"])}</b><span class="own-tag">{tag}</span></div>'
                f"<p>{escape(desc)}</p></div></li>")

    out = ""
    if support:
        out += (f'<h3>{_js("support_h", lang)}</h3><ul class="own-list">'
                f'{card("support", "✦", support, _js("passive", lang))}</ul>')
    if moves:
        cards = "".join(card(m["kind"], f'<img src="/static/img/skill/{m["kind"]}.webp" alt="" width="20" height="20">',
                             m, f'{m["sp"]} SP') for m in moves)
        out += (f'<h3>{_js("signature_h", lang)}</h3><ul class="own-list">{cards}</ul>'
                f'<p class="muted stats-note">{_js("signature_note", lang)}</p>')
    return f'<div class="own-skills">{out}</div>' if out else ""


def _links_html(d: GameData, ids: tuple[str, ...], lang: str, with_req: bool) -> str:
    if not ids:
        return f'<p class="muted">{_js("none_m", lang)}</p>'
    items = []
    for sid in sorted(ids, key=lambda i: (d.stage_index(d.species[i].stage), d.species[i].name.lower())):
        s = d.species[sid]
        req = _req_html(s, lang) if with_req else ""
        items.append(f'<li>{_link(d, sid, lang)} <span class="muted">{STAGE_NAMES.get(s.stage, s.stage)}</span>'
                     + (f' <span class="treq">{req}</span>' if req else "") + "</li>")
    return f'<ul class="tlist">{"".join(items)}</ul>'


def _detail_html(d: GameData, sp: Species, lang: str) -> str:
    name = escape(sp.name)
    evolves_to = tuple(x for x in sp.evolves_to if x in d.species)
    evolves_from = tuple(x for x in sp.evolves_from if x in d.species)
    facts = "".join(f"<div><dt>{_js(k, lang)}</dt><dd>{escape(str(v))}</dd></div>" for k, v in (
        ("f_stage", STAGE_NAMES.get(sp.stage, sp.stage)), ("f_attr", sp.attribute.capitalize() or "—"),
        ("f_type", sp.type.capitalize() or "—"), ("f_maxlv", sp.max_level), ("f_memory", sp.memory)))
    skills = "".join(
        f'<li><span class="sname">{escape(d.skills.get(k, k))}</span> <span class="muted">{_js("lv", lang)} {lv}'
        f'{_js("needs_abi", lang) if lv > sp.max_level else ""}</span></li>'
        for k, lv in sorted(sp.skills.items(), key=lambda t: t[1]))
    skills = f'<ul class="tlist">{skills}</ul>' if skills else f'<p class="muted">{_js("none_f", lang)}</p>'
    return f"""
    <div class="detail-head"><h2>{_icon(sp.id, "dicon dicon-xl")}{name}</h2></div>
    {_how_html(d, sp, lang)}
    <dl class="facts">{facts}</dl>
    <div class="detail-top"><div>{_stats_html(sp, lang)}</div>{_own_html(d, sp, lang)}</div>
    <div class="detail-grid">
      <div><h3>{_js("from_h", lang, n=len(evolves_from))}</h3>{_links_html(d, evolves_from, lang, False)}</div>
      <div><h3>{_js("to_h", lang, n=len(evolves_to))}</h3>{_links_html(d, evolves_to, lang, True)}</div>
      <div><h3>{_js("skills_h", lang, n=len(sp.skills))}</h3>{skills}</div>
    </div>"""


def _description(d: GameData, sp: Species, lang: str) -> str:
    """Descrição para o Google: de quem vem e o que pede."""
    out = i18n.t("tree.d_intro", lang).format(x=sp.name, stage=STAGE_NAMES.get(sp.stage, sp.stage))
    names = [d.species[x].name for x in sp.evolves_from if x in d.species]
    if names:
        out += " " + i18n.t("tree.d_from", lang).format(x=", ".join(names[:3]) + ("…" if len(names) > 3 else ""))
    reqs = _requirements(sp, lang) + [c["item"] for c in d.special.get(sp.id, []) if c["kind"] == "item"]
    if reqs:
        out += " " + i18n.t("tree.d_req", lang).format(x=", ".join(reqs))
    return escape(out + " " + i18n.t("tree.d_end", lang))


@lru_cache(maxsize=4)
def _all_html(lang: str) -> str:
    """Lista recolhida com todos os Digimons por estágio: todo endereço fica a um clique, também para o Google."""
    d = load_game(GAME)
    main = [d.species[sid] for sid, slug in slugs().items() if slug == _canonical_slug(sid)]  # sem os Agumon de DLC
    groups = ""
    for i, stage in enumerate(d.stages):
        group = sorted((s for s in main if s.stage == stage), key=lambda s: s.name.lower())
        if group:
            links = "".join(f"<li>{_link(d, s.id, lang)}</li>" for s in group)
            groups += (f'<details class="adv ta-stage"><summary><i class="ta-dot" style="background:var(--stage{i})"></i>'
                       f'<span>{STAGE_NAMES.get(stage, stage)}</span><span class="adv-sum muted">{len(group)}</span>'
                       f'</summary><ul class="ta-list">{links}</ul></details>')
    return (f'<details class="card adv" id="tree-all"><summary><span>{i18n.t("tree.all_t", lang)}</span>'
            f'<span class="adv-sum muted">{i18n.t("tree.all_n", lang).format(n=len(main))}</span></summary>'
            f'{groups}</details>')


def digimon_page(sid: str, lang: str) -> str:
    """HTML da árvore aberta num Digimon."""
    d = load_game(GAME)
    sp = d.species[sid]
    return i18n.render("tree", lang, sub=_canonical_slug(sid), title=escape(_js("tree_doc_title", lang, x=sp.name)),
                       desc=_description(d, sp, lang), crumb=sp.name,
                       parts={"@tree_box": "", "@tree_detail": _detail_html(d, sp, lang), "@tree_detail_attr": "",
                              "@tree_status": _js("tree_loading", lang), "@tree_all": _all_html(lang)})


def index_page(lang: str) -> str:
    """HTML da árvore sem Digimon escolhido: os Baby são o ponto de partida (e a porta de entrada do Google)."""
    d = load_game(GAME)
    babies = sorted((s for s in d.species.values() if s.stage == d.stages[0] and s.id in slugs()),
                    key=lambda s: s.name.lower())
    start = _js("tree_pick", lang) + " " + " · ".join(_link(d, s.id, lang) for s in babies)
    return i18n.render("tree", lang, parts={"@tree_box": " hidden", "@tree_detail": "", "@tree_detail_attr": " hidden",
                                            "@tree_status": start, "@tree_all": _all_html(lang)})
