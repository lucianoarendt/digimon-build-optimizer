"""Rotas por idioma, montagem das páginas a partir dos modelos e tradução das mensagens da API.

Os textos ficam em strings.py (chave -> (português, inglês)); aqui ficam head, header, footer e render.
Os modelos em templates/ usam:
  {{chave}}        texto da tabela (pode ter HTML)
  {{@url:pagina}}  endereço de uma página no idioma atual (home, optimizer, skills, grind, tree)
  {{@lang}}        pt-BR ou en
  {{@head}} {{@header}} {{@footer}}  partes comuns a todas as páginas
Chaves com "js." vão para o navegador em window.I18N e são lidas com t("js.chave", {param}).
Nomes do jogo (Digimon, skills, lugares, ABI, CAM, Digivolve...) seguem a versão oficial em inglês.
"""
from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path

from digimon_optimizer.web.strings import S

TEMPLATES = Path(__file__).parent / "templates"
SITE = "https://digimon-build-optimizer.onrender.com"
# imagens com texto: a versão em inglês tem "-en" no nome (hero-dark-en.webp, og-preview-en.jpg)
IMG_SUFFIX = {"pt": "", "en": "-en"}
OG_IMAGE = ("https://raw.githubusercontent.com/lucianoarendt/digimon-build-optimizer/main/"
            "src/digimon_optimizer/web/static/img/og-preview{}.jpg")
GITHUB = "https://github.com/lucianoarendt/digimon-build-optimizer"
LANGS = ("pt", "en")
HTML_LANG = {"pt": "pt-BR", "en": "en"}
LOCALE = {"pt": "pt-BR", "en": "en-US"}
OG_LOCALE = {"pt": "pt_BR", "en": "en_US"}
CSS_VERSION = 50

DEFAULT_LANG = "en"  # inglês na raiz; português em /pt/...
# página -> endereço em cada idioma
ROUTES = {
    "home": {"pt": "/pt", "en": "/"},
    "optimizer": {"pt": "/pt/otimizador", "en": "/optimizer"},
    "skills": {"pt": "/pt/skills", "en": "/skills"},
    "grind": {"pt": "/pt/onde-upar", "en": "/grinding"},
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
    "tree": ("tree.html", "title.tree"),
}


def t(key: str, lang: str) -> str:
    return S[key][LANGS.index(lang)]


# ---------- mensagens da API (o núcleo fala português; o inglês sai daqui) ----------
_MESSAGES = [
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


# ---------- páginas ----------
def _url(page: str, lang: str) -> str:
    return ROUTES[page][lang]


def _head(page: str, lang: str) -> str:
    title = t(PAGES[page][1], lang)
    desc = t("meta.description", lang)
    alt = escape(t("meta.og_alt", lang))
    url = SITE + _url(page, lang)
    other = "en" if lang == "pt" else "pt"
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{HTML_LANG[x]}" href="{SITE}{_url(page, x)}">' for x in LANGS)
    i18n = {
        "lang": lang, "locale": LOCALE[lang],
        "routes": {p: r[lang] for p, r in ROUTES.items()},
        "s": {k[3:]: v[LANGS.index(lang)] for k, v in S.items() if k.startswith("js.")},
    }
    # "</" quebraria o <script>: escapa a barra
    og_image = OG_IMAGE.format(IMG_SUFFIX[lang])
    i18n_json = json.dumps(i18n, ensure_ascii=False).replace("</", "<\\/")
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
{alternates}
<link rel="alternate" hreflang="x-default" href="{SITE}{_url(page, DEFAULT_LANG)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Digimon Build Optimizer">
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
<link rel="stylesheet" href="/static/style.css?v={CSS_VERSION}">
<script src="/static/combo.js?v={CSS_VERSION}" defer></script>
<script>
window.I18N = {i18n_json};
window.t = (k, p = {{}}) => (I18N.s[k] ?? k).replace(/\\{{(\\w+)\\}}/g, (m, x) => (x in p ? p[x] : m));
</script>{_skill_kinds() if page in SKILL_PAGES else ""}"""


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


def _switch_href(page: str, lang: str) -> str:
    return f"/lang/{lang}?next={_url(page, lang)}"


def _lang_links(page: str, lang: str, cls: str) -> str:
    names = {"pt": "Português", "en": "English"}
    out = []
    for x in LANGS:
        cur = ' aria-current="true"' if x == lang else ""
        out.append(f'<a href="{_switch_href(page, x)}" hreflang="{HTML_LANG[x]}" lang="{HTML_LANG[x]}" '
                   f'data-lang-switch{cur}>{names[x]}</a>')
    return f'<div class="{cls}">' + "".join(out) + "</div>"


def _header(page: str, lang: str) -> str:
    def link(p: str, extra: str = "") -> str:
        cur = ' aria-current="page"' if p == page else ""
        return f'<a href="{_url(p, lang)}"{extra}{cur}>{t("nav." + p, lang)}</a>'

    brand_cur = ' aria-current="page"' if page == "home" else ""
    other = "en" if lang == "pt" else "pt"
    label = {"pt": "Ver em português", "en": "View in English"}[other]
    return f"""<header class="topbar">
  <div class="topbar-in">
    <a class="brand" href="{_url("home", lang)}"{brand_cur}><span class="logo" aria-hidden="true"></span><span class="brand-name">Digimon Build Optimizer</span></a>
    <nav class="nav" aria-label="{t("nav.label", lang)}">{link("optimizer")}{link("skills")}{link("grind")}{link("tree", ' class="nav-side"')}</nav>
    <a class="lang-top" href="{_switch_href(page, other)}" hreflang="{HTML_LANG[other]}" lang="{HTML_LANG[other]}" aria-label="{label}" data-lang-switch><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z"/></svg>{other.upper()}</a>
  </div>
</header>"""


def _footer(page: str, lang: str) -> str:
    pages = [("home", "foot.home"), ("optimizer", "nav.optimizer"), ("skills", "nav.skills"),
             ("grind", "foot.grind"), ("tree", "foot.tree")]
    links = "".join(f'<li><a href="{_url(p, lang)}">{t(k, lang)}</a></li>' for p, k in pages)
    return f"""<footer class="foot">
  <div class="foot-in">
    <div class="foot-brand">
      <a class="brand" href="{_url("home", lang)}"><span class="logo" aria-hidden="true"></span>Digimon Build Optimizer</a>
      <p>{t("foot.tagline", lang)}</p>
      <p class="foot-fan">{t("foot.fan", lang)}</p>
    </div>
    <nav class="foot-col foot-pages" aria-label="{t("foot.pages", lang)}">
      <h2>{t("foot.pages", lang)}</h2>
      <ul>{links}</ul>
    </nav>
    <div class="foot-col">
      <h2>{t("foot.data", lang)}</h2>
      <p>{t("foot.data_game", lang)}</p>
      <p>{t("foot.data_icons", lang)}</p>
      <p>{t("foot.data_grind", lang)}</p>
      <a class="foot-gh" href="{GITHUB}" target="_blank" rel="noopener"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38v-1.33c-2.23.48-2.7-1.07-2.7-1.07-.36-.92-.89-1.17-.89-1.17-.73-.5.05-.49.05-.49.8.06 1.23.83 1.23.83.72 1.22 1.87.87 2.33.66.07-.52.28-.87.5-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.6 7.6 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48v2.2c0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></svg>{t("foot.code", lang)}</a>
    </div>
    <div class="foot-col">
      <h2 id="foot-lang">{t("foot.lang", lang)}</h2>
      {_lang_links(page, lang, "lang-switch")}
    </div>
  </div>
</footer>
<script>
// troca de idioma: leva junto a busca e o # da página (ex.: o Digimon aberto na árvore)
document.querySelectorAll("[data-lang-switch]").forEach((a) => a.addEventListener("click", () => {{
  const u = new URL(a.href);
  u.searchParams.set("next", u.searchParams.get("next") + location.search);
  u.hash = location.hash;
  a.href = u;
}}));
</script>"""


_TOKEN = re.compile(r"\{\{(@?[\w.:]+)\}\}")


def render(page: str, lang: str) -> str:
    """Página pronta no idioma pedido. Lê o modelo a cada chamada: editar o HTML não exige reiniciar."""
    src = (TEMPLATES / PAGES[page][0]).read_text(encoding="utf-8")
    parts = {"@head": lambda: _head(page, lang), "@header": lambda: _header(page, lang),
             "@footer": lambda: _footer(page, lang), "@lang": lambda: HTML_LANG[lang],
             "@img": lambda: IMG_SUFFIX[lang]}

    def sub(m: re.Match) -> str:
        k = m.group(1)
        if k.startswith("@url:"):
            return _url(k[5:], lang)
        if k in parts:
            return parts[k]()
        return t(k, lang)

    return _TOKEN.sub(sub, src)
