"""Rotas por idioma, montagem das páginas a partir dos modelos e tradução das mensagens da API.

Os textos ficam em strings.py (chave -> (português, inglês)); aqui ficam head, header, footer e render.
Os modelos em templates/ usam:
  {{chave}}        texto da tabela (pode ter HTML)
  {{@url:pagina}}  endereço de uma página no idioma atual (home, optimizer, skills, grind, fieldguide, tree)
  {{@lang}}        pt-BR ou en
  {{@cdn}}         prefixo da CDN para imagens/vídeos pesados (vazio no PC): {{@cdn}}/static/img/...
  {{@head}} {{@header}} {{@footer}}  partes comuns a todas as páginas
Chaves com "js." vão para o navegador em window.I18N e são lidas com t("js.chave", {param}).
Nomes do jogo (Digimon, skills, lugares, ABI, CAM, Digivolve...) seguem a versão oficial em inglês.
"""
from __future__ import annotations

import json
import os
import re
from html import escape
from pathlib import Path

from digimon_optimizer.web.pix import br_code, qr_svg
from digimon_optimizer.web.strings import S

TEMPLATES = Path(__file__).parent / "templates"
BRAND = "DigiRoute"
# endereço público (canonical, hreflang, sitemap); a variável SITE_URL troca sem mexer no código
SITE = os.environ.get("SITE_URL", "https://digimon-build-optimizer.onrender.com").rstrip("/")
# imagens com texto: a versão em inglês tem "-en" no nome (hero-dark-en.webp, og-preview-en.jpg)
IMG_SUFFIX = {"pt": "", "en": "-en"}
OG_IMAGE = ("https://raw.githubusercontent.com/lucianoarendt/digimon-build-optimizer/main/"
            "src/digimon_optimizer/web/static/img/og-preview{}.jpg")
GITHUB = "https://github.com/lucianoarendt/digimon-build-optimizer"
# apoio ao site: só aparece no rodapé o que estiver configurado (variáveis de ambiente no Render)
KOFI_URL = os.environ.get("KOFI_URL", "")  # ex.: https://ko-fi.com/<usuario>
SPONSORS_URL = os.environ.get("SPONSORS_URL", "")  # ex.: https://github.com/sponsors/<usuario>
PIX_KEY = os.environ.get("PIX_KEY", "")  # chave aleatória (nunca CPF, telefone ou e-mail); só na versão em português
# o código do QR exige uma cidade; o nome que vai nele é BRAND (o app do banco mostra o nome registrado na chave)
PIX_CITY = os.environ.get("PIX_CITY", "") or "BRASILIA"
# CDN para as imagens e vídeos pesados da home: o jsDelivr serve o arquivo do GitHub no commit que está no ar.
# O Render informa o commit em RENDER_GIT_COMMIT; sem ele (no PC), o próprio servidor serve. STATIC_CDN=0 desliga.
_COMMIT = os.environ.get("RENDER_GIT_COMMIT", "")
CDN = (f"https://cdn.jsdelivr.net/gh/lucianoarendt/digimon-build-optimizer@{_COMMIT}/src/digimon_optimizer/web"
       if _COMMIT and os.environ.get("STATIC_CDN", "1") != "0" else "")
LANGS = ("pt", "en")
HTML_LANG = {"pt": "pt-BR", "en": "en"}
LOCALE = {"pt": "pt-BR", "en": "en-US"}
OG_LOCALE = {"pt": "pt_BR", "en": "en_US"}
CSS_VERSION = 82

DEFAULT_LANG = "en"  # inglês na raiz; português em /pt/...
# página -> endereço em cada idioma
ROUTES = {
    "home": {"pt": "/pt", "en": "/"},
    "optimizer": {"pt": "/pt/otimizador", "en": "/optimizer"},
    "skills": {"pt": "/pt/skills", "en": "/skills"},
    "grind": {"pt": "/pt/onde-upar", "en": "/grinding"},
    "fieldguide": {"pt": "/pt/field-guide", "en": "/field-guide"},
    "tree": {"pt": "/pt/arvore", "en": "/evolution-tree"},
}
# endereços antigos (do site só em português) -> página em português
LEGACY_PT = {"/otimizador": "optimizer", "/onde-upar": "grind", "/arvore": "tree"}
# páginas que mostram skills: recebem o tipo de cada skill (ícone de elemento, cura, buff, debuff)
SKILL_PAGES = ("optimizer", "skills", "tree")
SKILL_GAME = "cyber_sleuth_ce"
# página -> (modelo, chave do título)
PAGES = {
    "home": ("home.html", "title.home"),
    "optimizer": ("optimizer.html", "title.optimizer"),
    "skills": ("skills.html", "title.skills"),
    "grind": ("grind.html", "title.grind"),
    "fieldguide": ("fieldguide.html", "title.fieldguide"),
    "tree": ("tree.html", "title.tree"),
    "notfound": ("404.html", "title.notfound"),  # sem rota: servida pelo handler de 404 do app.py
}


def t(key: str, lang: str) -> str:
    return S[key][LANGS.index(lang)]


# ---------- mensagens da API (o núcleo fala português; o inglês sai daqui) ----------
_MESSAGES = [
    (r"^Muitas buscas seguidas: espere um minuto e tente de novo$", "Too many searches in a row: wait a minute and try again"),
    (r"^Servidor ocupado: tente de novo em alguns segundos$", "Server busy: try again in a few seconds"),
    (r"^A busca demorou demais: tente com menos skills ou menos restrições$",
     "The search took too long: try fewer skills or fewer constraints"),
    (r"^Digimon não encontrado: ", "Digimon not found: "),
    (r"^Skill não encontrada: ", "Skill not found: "),
    (r"^Jogo desconhecido: ", "Unknown game: "),
    (r"\. Disponíveis: ", ". Available: "),
    (r"^Nenhum Digimon ensina a skill ", "No Digimon teaches the skill "),
    (r"^Mais de (\d+) skills, contando as signatures$", r"More than \1 skills, counting signature skills"),
    (r"^(.+) não consegue equipar todas: limite de (\d+) skills contando (\d+) signature\(s\)$",
     r"\1 can't equip them all: the limit is \2 skills, counting \3 signature skill(s)"),
    (r"^Impossível com CAM até (\d+); o limite subiu para (\d+), o mínimo obrigatório$",
     r"Impossible with CAM up to \1; the limit went up to \2, the required minimum"),
    (r"^exp_per_battle só funciona no motor Rust$", "exp_per_battle only works with the Rust engine"),
    (r"^Binário dbo-search não encontrado: rode (.+) em search-rs/$", r"dbo-search binary not found: run \1 in search-rs/"),
    (r"^Capítulo fora do intervalo ", "Chapter out of range "),
    (r"^Use 0-3 PlatinumNumemon e 0-9 Tactician USBs$", "Use 0-3 PlatinumNumemon and 0-9 Tactician USBs"),
    (r"^Nenhum preset$", "No presets"),
]


def message(msg: str, lang: str) -> str:
    """Traduz uma mensagem de erro ou aviso do núcleo. Em português, ou se não conhecer, devolve igual."""
    if lang != "en":
        return msg
    for pat, rep in _MESSAGES:
        msg = re.sub(pat, rep, msg)
    return msg


def lang_of(value: str | None, default: str = "pt") -> str:
    return value if value in LANGS else default


# ---------- erros de validação (422 do FastAPI) em texto legível ----------
# campo da API -> chave do rótulo que o site mostra para ele
_FIELD_LABELS = {
    "target": "opt.target", "target_abi": "opt.abi", "skills": "opt.skills", "cam_max": "opt.cam",
    "start": "opt.start", "start_abi": "opt.start_abi", "step_cost": "opt.step_cost", "exp_per_battle": "opt.epb",
    "allow_special": "err.f.special", "special_kinds": "err.f.special", "hackers_memory": "js.hackers_memory",
    "count_target_leveling": "opt.count_target", "avoid_training": "opt.avoid_training", "training_ok": "opt.train_ok",
    "chapter": "grind.chapter", "platinum_numemon": "grind.pn", "tactician_usbs": "grind.usb", "top": "err.f.top",
    "digimon": "err.f.digimon", "preset": "skills.preset", "side": "skills.side", "presets": "err.f.presets",
    "name": "err.f.preset_name", "obtained": "err.f.save", "seen": "err.f.save", "scan": "err.f.save", "owned": "err.f.save",
}
_INT_ERRORS = {"int_parsing", "int_type", "int_from_float", "float_parsing", "float_type", "finite_number"}


def _num(x: object, lang: str) -> str:
    if not isinstance(x, int) or isinstance(x, bool):
        return str(x)
    s = f"{x:,}"
    return s.replace(",", ".") if lang == "pt" else s


def error_field(err: dict) -> str | None:
    """Nome do campo de um erro do pydantic: o último nome no loc (ignora "body", "query" e índices)."""
    names = [x for x in err.get("loc", ()) if isinstance(x, str) and x not in ("body", "query", "path")]
    return names[-1] if names else None


def validation_error(err: dict, lang: str) -> str:
    """Um erro do pydantic (tipo, loc, ctx) virando frase no idioma do site."""
    kind, ctx = err.get("type", ""), err.get("ctx") or {}
    if kind == "json_invalid":
        return t("err.json", lang)
    field = error_field(err)
    if field is None:
        return t("err.body", lang)
    label = re.sub(r"<[^>]+>", "", t(_FIELD_LABELS[field], lang)) if field in _FIELD_LABELS else field
    p = {"f": label}
    if kind == "missing":
        key = "err.missing"
    elif kind in _INT_ERRORS:
        key = "err.int"
    elif kind in ("greater_than_equal", "greater_than"):
        lim = ctx.get("ge", ctx.get("gt"))
        key, p["x"] = "err.min", _num(lim + 1 if kind == "greater_than" and isinstance(lim, int) else lim, lang)
    elif kind in ("less_than_equal", "less_than"):
        lim = ctx.get("le", ctx.get("lt"))
        key, p["x"] = "err.max", _num(lim - 1 if kind == "less_than" and isinstance(lim, int) else lim, lang)
    elif kind == "too_long":
        key, p["x"] = "err.max_items", _num(ctx.get("max_length"), lang)
    elif kind == "string_too_long":
        key, p["x"] = "err.max_chars", _num(ctx.get("max_length"), lang)
    elif kind in ("too_short", "string_too_short"):
        key = "err.empty"
    elif kind in ("literal_error", "enum"):
        key, p["v"] = "err.choice", json.dumps(err.get("input"), ensure_ascii=False)[:40]
    elif kind in ("bool_parsing", "bool_type"):
        key = "err.bool"
    else:
        key = "err.invalid"
    return t(key, lang).format(**p)


def validation_message(errors: list[dict], lang: str) -> str:
    """Todos os erros de um pedido numa frase só, sem repetir."""
    out: list[str] = []
    for e in errors:
        m = validation_error(e, lang)
        if m not in out:
            out.append(m)
    return " ".join(out)


# ---------- páginas ----------
def page_url(page: str, lang: str, sub: str = "") -> str:
    """Endereço da página; `sub` é o que vem depois (o Digimon, na árvore: /evolution-tree/lilithmon)."""
    # páginas sem endereço próprio (a 404) apontam para a inicial
    url = ROUTES.get(page, ROUTES["home"])[lang]
    return f"{url}/{sub}" if sub else url


def _head(page: str, lang: str, sub: str = "", title: str = "", desc: str = "", crumb: str = "") -> str:
    title = title or t(PAGES[page][1], lang)
    desc = desc or t("desc." + page, lang)
    alt = escape(t("meta.og_alt", lang))
    url = SITE + page_url(page, lang, sub)
    other = "en" if lang == "pt" else "pt"
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{HTML_LANG[x]}" href="{SITE}{page_url(page, x, sub)}">' for x in LANGS)
    if page in ROUTES:
        links = (f'<link rel="canonical" href="{url}">\n{alternates}\n'
                 f'<link rel="alternate" hreflang="x-default" href="{SITE}{page_url(page, DEFAULT_LANG, sub)}">')
    else:  # 404: fora do índice do Google
        links = '<meta name="robots" content="noindex">'
    i18n = {
        "lang": lang, "locale": LOCALE[lang],
        "routes": {p: r[lang] for p, r in ROUTES.items()},
        "tree_urls": ROUTES["tree"],  # a árvore atualiza a troca de idioma com o Digimon aberto
        "s": {k[3:]: v[LANGS.index(lang)] for k, v in S.items() if k.startswith("js.")},
    }
    # "</" quebraria o <script>: escapa a barra
    og_image = OG_IMAGE.format(IMG_SUFFIX[lang])
    i18n_json = json.dumps(i18n, ensure_ascii=False).replace("</", "<\\/")
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{links}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:secure_url" content="{og_image}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{alt}">
<meta property="og:locale" content="{OG_LOCALE[lang]}">
<meta property="og:locale:alternate" content="{OG_LOCALE[other]}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{og_image}">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/static/icons/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/static/icons/apple-touch-icon.png">
<link rel="manifest" href="/static/manifest.webmanifest">
<script>try {{ if (localStorage.getItem("tema-sistermon") === "1") document.documentElement.classList.add("tema-sistermon"); }} catch (e) {{}}</script>
<link rel="stylesheet" href="/static/style.css?v={CSS_VERSION}">
<script src="/static/espiar.js?v={CSS_VERSION}" defer></script>
<script src="/static/tema-sistermon.js?v={CSS_VERSION}" defer></script>
<script src="/static/combo.js?v={CSS_VERSION}" defer></script>
<script>
window.I18N = {i18n_json};
window.t = (k, p = {{}}) => (I18N.s[k] ?? k).replace(/\\{{(\\w+)\\}}/g, (m, x) => (x in p ? p[x] : m));
</script>{_json_ld(lang) if page == "home" else ""}{_breadcrumb(page, lang, sub, crumb) if crumb else ""}{_skill_kinds() if page in SKILL_PAGES else ""}"""


def _json_ld(lang: str) -> str:
    """Dados estruturados (schema.org WebApplication) da página inicial, para o Google entender o site."""
    data = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": BRAND,
        "url": SITE + page_url("home", lang),
        "description": t("desc.home", lang).replace("&#x27;", "'"),
        "applicationCategory": "GameApplication",
        "operatingSystem": "Any",
        "inLanguage": [HTML_LANG[x] for x in LANGS],
        "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "about": {"@type": "VideoGame", "name": "Digimon Story: Cyber Sleuth Complete Edition"},
    }
    return _ld_script(data)


def _breadcrumb(page: str, lang: str, sub: str, name: str) -> str:
    """Trilha (schema.org BreadcrumbList) de um endereço abaixo da página: "Evolution Tree > Lilithmon" no Google.

    Não aparece no site. `name` é o texto puro do último item (o json.dumps escapa)."""
    trail = [(t(f"{page}.crumb", lang), page_url(page, lang)), (name, page_url(page, lang, sub))]
    return _ld_script({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": SITE + url}
                            for i, (n, url) in enumerate(trail, 1)],
    })


def _ld_script(data: dict) -> str:
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f'\n<script type="application/ld+json">{js}</script>'


def sitemap_xml(subs: dict[str, list[str]] | None = None) -> str:
    """sitemap.xml com todas as páginas nos dois idiomas e os pares hreflang.

    `subs`: página -> endereços abaixo dela (os Digimon da árvore)."""
    urls = []
    for page, sub in [(p, "") for p in ROUTES] + [(p, s) for p, ss in (subs or {}).items() for s in ss]:
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{HTML_LANG[x]}" href="{SITE}{page_url(page, x, sub)}"/>'
                       for x in LANGS)
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{page_url(page, DEFAULT_LANG, sub)}"/>'
        for lang in LANGS:
            urls.append(f"<url><loc>{SITE}{page_url(page, lang, sub)}</loc>{alts}</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(urls) + "\n</urlset>\n")


ROBOTS_ALLOW = ("/api/*/evolutions", "/api/*/species", "/api/*/skills", "/api/grinding", "/api/skill-presets")


def robots_txt() -> str:
    # as leituras que as páginas fazem ao abrir ficam liberadas (sem elas o Google desenha a página vazia ou com
    # erro); o resto da API, como os cálculos do otimizador, segue bloqueado
    allow = "".join(f"Allow: {p}\n" for p in ROBOTS_ALLOW)
    return f"User-agent: *\n{allow}Disallow: /api/\nDisallow: /lang/\nSitemap: {SITE}/sitemap.xml\n"


def _skill_kinds() -> str:
    """Tipo de cada skill (nome -> neutral, fire, ..., heal, buff, debuff) e skillIcon(nome), que devolve o
    <img> do ícone. Ícones em static/img/skill/<tipo>.webp."""
    from digimon_optimizer.games import load_game

    d = load_game(SKILL_GAME)
    kinds = json.dumps({d.skills[k]: v for k, v in d.skill_kinds.items() if k in d.skills}, ensure_ascii=False)
    kinds = kinds.replace("</", "<\\/")
    return f"""
<script>
window.SKILL_KINDS = {kinds};
window.skillIconUrl = (n) => (SKILL_KINDS[n] ? `/static/img/skill/${{SKILL_KINDS[n]}}.webp` : "");
window.skillIcon = (n, cls = "sicon") => {{
  const k = SKILL_KINDS[n];
  return k ? `<img class="${{cls}}" src="/static/img/skill/${{k}}.webp" alt="" title="${{t("kind_" + k)}}" width="18" height="18" decoding="async">` : "";
}};
</script>"""


def _switch_href(page: str, lang: str, sub: str = "") -> str:
    return f"/lang/{lang}?next={page_url(page, lang, sub)}"


def _lang_links(page: str, lang: str, cls: str, sub: str = "") -> str:
    names = {"pt": "Português", "en": "English"}
    out = []
    for x in LANGS:
        cur = ' aria-current="true"' if x == lang else ""
        out.append(f'<a href="{_switch_href(page, x, sub)}" hreflang="{HTML_LANG[x]}" lang="{HTML_LANG[x]}" '
                   f'data-lang-switch{cur}>{names[x]}</a>')
    return f'<div class="{cls}">' + "".join(out) + "</div>"


def _header(page: str, lang: str, sub: str = "") -> str:
    def link(p: str, extra: str = "") -> str:
        cur = ' aria-current="page"' if p == page else ""
        return f'<a href="{page_url(p, lang)}"{extra}{cur}>{t("nav." + p, lang)}</a>'

    brand_cur = ' aria-current="page"' if page == "home" else ""
    other = "en" if lang == "pt" else "pt"
    label = {"pt": "Ver em português", "en": "View in English"}[other]
    return f"""<header class="topbar">
  <div class="topbar-in">
    <a class="brand" href="{page_url("home", lang)}"{brand_cur}><span class="logo" aria-hidden="true"></span><span class="brand-name">{BRAND}</span></a>
    <nav class="nav" aria-label="{t("nav.label", lang)}">{link("optimizer")}{link("skills")}{link("grind")}{link("tree", ' class="nav-side"')}</nav>
    <a class="lang-top" href="{_switch_href(page, other, sub)}" hreflang="{HTML_LANG[other]}" lang="{HTML_LANG[other]}" aria-label="{label}" data-lang-switch><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z"/></svg>{other.upper()}</a>
  </div>
</header>"""


def _pix_dialog(key: str, lang: str) -> str:
    """Janela do Pix: QR code para ler de outro aparelho e botões que copiam o código ou a chave."""
    code = br_code(key, BRAND, PIX_CITY)

    def copy(value: str, text: str, done: str, cls: str) -> str:
        return (f'<button type="button" class="pix-copy {cls}" data-pix="{escape(value)}" '
                f'data-done="{t(done, lang)}">{t(text, lang)}</button>')

    return f"""<dialog class="pix-dialog" aria-labelledby="pix-t">
        <form method="dialog"><button class="pix-close" aria-label="{t("js.pop_close", lang)}">&times;</button></form>
        <h2 id="pix-t">{t("foot.pix_t", lang)}</h2>
        <p>{t("foot.pix_p", lang)}</p>
        {qr_svg(code, t("foot.pix_alt", lang))}
        <p>{t("foot.pix_phone", lang)}</p>
        {copy(code, "foot.pix_code", "foot.pix_code_done", "main")}
        {copy(key, "foot.pix_key", "foot.pix_done", "plain")}
      </dialog>"""


def _support(lang: str) -> str:
    """Coluna "Apoie" do rodapé: Ko-fi, GitHub Sponsors e (em português) Pix. Vazia se nada estiver configurado."""
    pix = PIX_KEY if lang == "pt" else ""
    if not (KOFI_URL or SPONSORS_URL or pix):
        return ""
    links = []
    if KOFI_URL:
        links.append(f'<a class="support-btn kofi" href="{escape(KOFI_URL)}" target="_blank" rel="noopener">'
                     f'<span class="sup-ico cup" aria-hidden="true"></span>{t("foot.kofi", lang)}</a>')
    if SPONSORS_URL:
        links.append(f'<a class="support-btn" href="{escape(SPONSORS_URL)}" target="_blank" rel="noopener">'
                     f'<span class="sup-ico heart" aria-hidden="true"></span>{t("foot.sponsors", lang)}</a>')
    if pix:
        links.append(f'<button type="button" class="support-btn pix-open" aria-haspopup="dialog">'
                     f'<span class="sup-ico pix" aria-hidden="true"></span>{t("foot.pix", lang)}</button>')
        links.append(_pix_dialog(pix, lang))
    return f"""    <div class="foot-col foot-support">
      <h2>{t("foot.support", lang)}</h2>
      <p>{t("foot.support_p", lang)}</p>
      {"".join(links)}
    </div>
"""


def _footer(page: str, lang: str, sub: str = "") -> str:
    pages = [("home", "foot.home"), ("optimizer", "nav.optimizer"), ("skills", "nav.skills"),
             ("grind", "foot.grind"), ("tree", "foot.tree")]
    links = "".join(f'<li><a href="{page_url(p, lang)}">{t(k, lang)}</a></li>' for p, k in pages)
    return f"""<footer class="foot">
  <div class="foot-in">
    <div class="foot-brand">
      <a class="brand" href="{page_url("home", lang)}"><span class="logo" aria-hidden="true"></span>{BRAND}</a>
      <p>{t("foot.tagline", lang)}</p>
      <p class="foot-fan">{t("foot.fan", lang)}</p>
      <p class="foot-fan">{t("foot.privacy", lang)}</p>
    </div>
    <nav class="foot-col foot-pages" aria-label="{t("foot.pages", lang)}">
      <h2>{t("foot.pages", lang)}</h2>
      <ul>{links}</ul>
      <h2 class="foot-extra">{t("foot.extras", lang)}</h2>
      <ul class="foot-extra"><li><a href="{page_url("fieldguide", lang)}">{t("foot.fieldguide", lang)}</a></li></ul>
    </nav>
    <div class="foot-col">
      <h2>{t("foot.data", lang)}</h2>
      <p>{t("foot.data_game", lang)}</p>
      <p>{t("foot.data_icons", lang)}</p>
      <p>{t("foot.data_grind", lang)}</p>
      <a class="foot-gh" href="{GITHUB}" target="_blank" rel="noopener"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38v-1.33c-2.23.48-2.7-1.07-2.7-1.07-.36-.92-.89-1.17-.89-1.17-.73-.5.05-.49.05-.49.8.06 1.23.83 1.23.83.72 1.22 1.87.87 2.33.66.07-.52.28-.87.5-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.6 7.6 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48v2.2c0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></svg>{t("foot.code", lang)}</a>
    </div>
{_support(lang)}    <div class="foot-col">
      <h2 id="foot-lang">{t("foot.lang", lang)}</h2>
      {_lang_links(page, lang, "lang-switch", sub)}
    </div>
  </div>
</footer>
<script>
// Pix: o botão abre a janela do QR code; clicar fora dela fecha
document.querySelectorAll(".pix-open").forEach((b) => {{
  const d = b.parentElement.querySelector(".pix-dialog");
  b.addEventListener("click", () => d.showModal());
  d.addEventListener("click", (e) => {{ if (e.target === d) d.close(); }});
}});
document.querySelectorAll(".pix-copy").forEach((b) => b.addEventListener("click", async () => {{
  try {{ await navigator.clipboard.writeText(b.dataset.pix); }} catch (e) {{ prompt("Pix", b.dataset.pix); return; }}
  b.dataset.txt ??= b.textContent;
  b.textContent = b.dataset.done; b.classList.add("ok");
  clearTimeout(b._volta);
  b._volta = setTimeout(() => {{ b.textContent = b.dataset.txt; b.classList.remove("ok"); }}, 2000);
}}));
// troca de idioma: leva junto a busca e o # da página (a árvore atualiza o next com o Digimon aberto)
document.querySelectorAll("[data-lang-switch]").forEach((a) => a.addEventListener("click", () => {{
  const u = new URL(a.href);
  u.searchParams.set("next", u.searchParams.get("next") + location.search);
  u.hash = location.hash;
  a.href = u;
}}));
</script>"""


_TOKEN = re.compile(r"\{\{(@?[\w.:]+)\}\}")


def render(page: str, lang: str, sub: str = "", title: str = "", desc: str = "", crumb: str = "",
           parts: dict[str, str] | None = None) -> str:
    """Página pronta no idioma pedido. Lê o modelo a cada chamada: editar o HTML não exige reiniciar.

    `sub`, `title` e `desc` (já escapados) são de um endereço abaixo da página; `crumb` é o nome dele na
    trilha do Google (texto puro); `parts` preenche marcadores {{@...}} que só essa página tem."""
    src = (TEMPLATES / PAGES[page][0]).read_text(encoding="utf-8")
    extra = parts or {}
    common = {"@head": lambda: _head(page, lang, sub, title, desc, crumb), "@header": lambda: _header(page, lang, sub),
              "@footer": lambda: _footer(page, lang, sub), "@lang": lambda: HTML_LANG[lang],
              "@img": lambda: IMG_SUFFIX[lang], "@cdn": lambda: CDN}

    def fill(m: re.Match) -> str:
        k = m.group(1)
        if k.startswith("@url:"):
            return page_url(k[5:], lang)
        if k in extra:
            return extra[k]
        if k in common:
            return common[k]()
        return t(k, lang)

    return _TOKEN.sub(fill, src)
