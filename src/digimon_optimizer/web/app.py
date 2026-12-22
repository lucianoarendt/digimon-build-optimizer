"""API e página do otimizador.

Rodar:  uvicorn digimon_optimizer.web.app:app --reload
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi import Query as Q
from fastapi.encoders import jsonable_encoder
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints
from starlette.exceptions import HTTPException as StarletteHTTPException

from digimon_optimizer import field_guide, grinding, skill_reco
from digimon_optimizer.core.fast import DEADLINE, SearchTimeout, find_binary
from digimon_optimizer.core.present import group_steps, path_graph
from digimon_optimizer.core.search import Query, optimize, training_unlocks
from digimon_optimizer.games import GAMES, load_rules, locked_reason
from digimon_optimizer.web import fieldguide_page, grind_page, i18n, tree_page

STATIC = Path(__file__).parent / "static"

def _warm_up():
    """Pré-calcula o que só depende do jogo (arestas, treino, ganho de ABI), para o primeiro
    pedido depois que o servidor acorda não pagar isso. Roda em segundo plano."""
    for game in GAMES:
        # primeiro sem o Hacker's Memory (o padrão do site), depois com tudo liberado
        for locks in (("hackers_memory",), ()):
            try:
                rules = load_rules(game, locks)
                d = rules.data
                q = Query(target=next(iter(d.species)), cam_max=100, allow_special=True)
                optimize(rules, q, engine="rust" if find_binary() else "python")
            except Exception:  # aquecer é só otimização: se falhar, o pedido calcula na hora
                pass


@asynccontextmanager
async def _lifespan(_app):
    threading.Thread(target=_warm_up, daemon=True).start()
    yield


app = FastAPI(title="DigiRoute", version="0.1.0", lifespan=_lifespan)
# Cabeçalhos de segurança em toda resposta. A CSP não restringe scripts (o site tem JSON-LD e scripts
# próprios); só bloqueia o site dentro de iframes de terceiros, plugins e <base>/forms para fora.
_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": "frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


@app.middleware("http")
async def _security_headers(request: Request, call_next):
    response = await call_next(request)
    for k, v in _SECURITY_HEADERS.items():
        response.headers.setdefault(k, v)
    return response


app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.exception_handler(StarletteHTTPException)
async def _not_found(request: Request, exc: StarletteHTTPException):
    """404 de página vira uma página do site (com links para as outras); a API e os estáticos seguem em JSON."""
    path = request.url.path
    if exc.status_code != 404 or path.startswith(("/api/", "/static/")):
        return await http_exception_handler(request, exc)
    lang = "pt" if path == "/pt" or path.startswith("/pt/") else i18n.lang_of(request.cookies.get("lang"), "en")
    return HTMLResponse(i18n.render("notfound", lang), status_code=404)


@app.exception_handler(RequestValidationError)
async def _validation_error(request: Request, exc: RequestValidationError):
    """Campo inválido (fora do limite, número quebrado...): 422 com "detail" em texto no idioma do site, em vez
    da lista do pydantic, que o navegador mostrava como [object Object]. A lista segue em "errors"."""
    lang = i18n.lang_of(request.query_params.get("lang") or request.cookies.get("lang"))
    errors = list(exc.errors())
    field = next((f for e in errors if (f := i18n.error_field(e))), None)
    return JSONResponse(status_code=422, content=jsonable_encoder(
        {"detail": i18n.validation_message(errors, lang), "field": field, "errors": errors}))


# Nome de Digimon ou skill: o maior do jogo tem ~30 caracteres
Name = Annotated[str, StringConstraints(min_length=1, max_length=64)]


class OptimizeRequest(BaseModel):
    target: Name = Field(description="Digimon alvo, ex.: Lilithmon")
    target_abi: int = Field(0, ge=0, le=200)
    skills: list[Name] = Field(default_factory=list, max_length=19)
    cam_max: int = Field(0, ge=0, le=100)
    # o site manda no máximo 1 Digimon inicial
    start: list[Name] = Field(default_factory=list, max_length=1, description="vazio = Baby mais próximo")
    start_abi: int = Field(0, ge=0, le=200)
    step_cost: int = Field(1000, ge=0, le=1_000_000)
    exp_per_battle: int = Field(0, ge=0, le=1_000_000_000, description="0 = conta EXP; >0 = conta batalhas")
    allow_special: bool = Field(False, description="aceita toda evolução especial (item, DNA, Mode Change)")
    special_kinds: list[Literal["item", "dna", "mode"]] = Field(
        default_factory=list, description="aceita só estes tipos de evolução especial")
    hackers_memory: bool = Field(False, description="já completou o Hacker's Memory: libera Arcadiamon, "
                                 "os Espíritos Lendários e Hudiemon (e as evoluções que só pedem isso)")
    count_target_leveling: bool = Field(False, description="conta a EXP de upar o alvo no final")
    avoid_training: bool = Field(False, description="evita digievoluções que pedem treino no DigiFarm")
    training_ok: list[Literal["hp", "sp", "atk", "def", "int", "spd"]] = Field(
        default_factory=list, description="com avoid_training: stats cujo treino já está nos planos (aceitos)")


def _rules(game: str, lang: str = "pt"):
    if game not in GAMES:
        raise HTTPException(404, i18n.message(f"Jogo desconhecido: {game}", lang))
    return load_rules(game)


def _page(page: str, lang: str):
    if page == "tree":
        return HTMLResponse(tree_page.index_page(lang))
    if page == "fieldguide":
        return HTMLResponse(fieldguide_page.page(lang))
    return HTMLResponse(grind_page.page(lang) if page == "grind" else i18n.render(page, lang))


def _with_query(path: str, request: Request) -> str:
    return f"{path}?{request.url.query}" if request.url.query else path


def _prefers_pt(request: Request) -> bool:
    return request.cookies.get("lang") == "pt"


@app.api_route("/", methods=["GET", "HEAD"])
def home(request: Request):
    # Links antigos (/?alvo=...) eram do otimizador em português.
    if request.url.query:
        return RedirectResponse(_with_query(i18n.ROUTES["optimizer"]["pt"], request))
    # o inglês é o padrão; quem escolheu português no rodapé volta para o português
    if _prefers_pt(request):
        return RedirectResponse(i18n.ROUTES["home"]["pt"])
    return _page("home", "en")


@app.api_route("/skills", methods=["GET", "HEAD"])
def skills_page(request: Request):
    # /skills era a página em português antes do inglês virar o padrão
    if _prefers_pt(request):
        return RedirectResponse(_with_query(i18n.ROUTES["skills"]["pt"], request))
    return _page("skills", "en")


def _legacy(page: str):
    # links antigos em português (/otimizador, /arvore...) continuam em português; o # vai junto no navegador
    def redirect(request: Request):
        return RedirectResponse(_with_query(i18n.ROUTES[page]["pt"], request), status_code=301)
    return redirect


for _old, _p in i18n.LEGACY_PT.items():
    app.add_api_route(_old, _legacy(_p), methods=["GET", "HEAD"], include_in_schema=False)


@app.api_route("/robots.txt", methods=["GET", "HEAD"], include_in_schema=False)
def robots():
    return PlainTextResponse(i18n.robots_txt())


@app.api_route("/sitemap.xml", methods=["GET", "HEAD"], include_in_schema=False)
def sitemap():
    return Response(i18n.sitemap_xml({"tree": tree_page.sitemap_slugs()}), media_type="application/xml")


# prova de posse do site no Google Search Console; se sair do ar, o Google cancela a verificação
GOOGLE_VERIFICATION = "googlec61da9d1e6d451ae.html"


@app.api_route(f"/{GOOGLE_VERIFICATION}", methods=["GET", "HEAD"], include_in_schema=False)
def google_verification():
    return HTMLResponse(f"google-site-verification: {GOOGLE_VERIFICATION}")


@app.api_route("/favicon.ico", methods=["GET", "HEAD"], include_in_schema=False)
def favicon():
    return FileResponse(STATIC / "icons" / "favicon.ico", media_type="image/x-icon")


def _add_page(page: str, lang: str, path: str):
    app.add_api_route(path, lambda: _page(page, lang), methods=["GET", "HEAD"], name=f"{page}_{lang}")


for _p, _routes in i18n.ROUTES.items():
    for _lang, _path in _routes.items():
        if _path not in ("/", "/skills"):
            _add_page(_p, _lang, _path)
_add_page("home", "pt", "/pt/")


def _add_tree_digimon(lang: str, base: str):
    """Um endereço por Digimon na árvore: /evolution-tree/lilithmon e /pt/arvore/lilithmon."""
    def page(slug: str, request: Request):
        sid = tree_page.find(slug)
        if sid:
            return HTMLResponse(tree_page.digimon_page(sid, lang))
        # /evolution-tree/Sistermon%20Blanc ou com maiúsculas: vai para o endereço certo
        fixed = tree_page.slugify(slug)
        if tree_page.find(fixed):
            return RedirectResponse(_with_query(f"{base}/{fixed}", request), status_code=301)
        raise HTTPException(404)
    app.add_api_route(base + "/{slug}", page, methods=["GET", "HEAD"], name=f"tree_digimon_{lang}")


for _lang, _path in i18n.ROUTES["tree"].items():
    _add_tree_digimon(_lang, _path)


@app.get("/lang/{lang}", include_in_schema=False)
def choose_lang(lang: str, next: str = "/"):
    """Troca de idioma pelo rodapé: guarda a escolha num cookie e volta para a página no idioma pedido."""
    lang = i18n.lang_of(lang, i18n.DEFAULT_LANG)
    # só caminhos deste site (evita redirecionar para fora)
    if not next.startswith("/") or next.startswith("//") or "\\" in next:
        next = i18n.ROUTES["home"][lang]
    r = RedirectResponse(next, status_code=303)
    r.set_cookie("lang", lang, max_age=365 * 24 * 3600, samesite="lax")
    return r


class SkillPreset(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=80)
    skills: list[Name] = Field(default_factory=list, max_length=40)


class RecommendRequest(BaseModel):
    digimon: str
    preset: str = Field("auto", description="id do preset, ou auto: padrão de ATK ou de INT pelos stats")
    side: str = Field("auto", description="qual dreno fica num preset com os dois: auto, fisico ou magico")
    presets: list[SkillPreset] | None = Field(None, max_length=50, description="vazio = presets padrão")
    default_atk: str = skill_reco.DEFAULT_ATK
    default_int: str = skill_reco.DEFAULT_INT


@app.get("/api/skill-presets")
def skill_presets(lang: str = "pt"):
    lang = i18n.lang_of(lang)
    return {"presets": skill_reco.default_presets(lang), "default_atk": skill_reco.DEFAULT_ATK,
            "default_int": skill_reco.DEFAULT_INT,
            # nomes dos presets padrão em todos os idiomas: o navegador traduz os que o usuário não renomeou
            "default_names": skill_reco.PRESET_NAMES}


@app.post("/api/{game}/recommend-skills")
def recommend_skills(game: str, req: RecommendRequest, lang: str = "pt"):
    lang = i18n.lang_of(lang)
    _rules(game, lang)
    presets = [p.model_dump() for p in req.presets] if req.presets else None
    try:
        return skill_reco.recommend(game, req.digimon, req.preset, req.side, presets, req.default_atk,
                                    req.default_int)
    except KeyError as e:
        raise HTTPException(400, i18n.message(e.args[0], lang)) from None
    except ValueError as e:
        raise HTTPException(400, i18n.message(str(e), lang)) from None


# ping do cron (a cada 10 min) para o Render free não dormir: resposta mínima, sem dados do jogo nem threadpool.
# O health check do Render segue em /api/games, que só responde se os dados do jogo carregarem.
@app.api_route("/api/health", methods=["GET", "HEAD"])
async def health():
    return JSONResponse({"status": "ok"}, headers={"Cache-Control": "no-store"})


@app.get("/api/games")
def games():
    return [{"id": g, "title": load_rules(g).data.title} for g in GAMES]


@app.get("/api/grinding")
def grinding_games():
    return [{"id": k, "title": g["title"], "chapters": g["chapters"]} for k, g in grinding.GAMES.items()]


@app.get("/api/grinding/{game}")
def grinding_recommend(game: str, chapter: int = Q(ge=1, le=30), platinum_numemon: int = Q(0, ge=0, le=3),
                       tactician_usbs: int = Q(0, ge=0, le=9), top: int = Q(5, ge=1, le=50), lang: str = "pt"):
    lang = i18n.lang_of(lang)
    if game not in grinding.GAMES:
        raise HTTPException(404, i18n.message(f"Jogo desconhecido: {game}", lang))
    try:
        return grinding.recommend(game, chapter, platinum_numemon, tactician_usbs, top, lang=lang)
    except ValueError as e:
        raise HTTPException(400, i18n.message(str(e), lang)) from None


@app.get("/api/{game}/species")
def species(game: str):
    d = _rules(game).data
    return [{"id": s.id, "name": s.name, "stage": s.stage} for s in sorted(d.species.values(), key=lambda s: s.name)
            if s.evolves_to or s.evolves_from]


def _own_skill(info: dict | None, lang: str) -> dict | None:
    """Support Skill ou skill própria com a descrição no idioma da página."""
    if not info:
        return None
    out = {k: v for k, v in info.items() if k != "desc_pt"}
    if lang == "pt":
        out["desc"] = info.get("desc_pt") or info["desc"]
    return out


@lru_cache(maxsize=8)
def _evolutions(game: str, lang: str = "en") -> dict:
    rules = load_rules(game)
    d = rules.data
    slugs = tree_page.slugs(game)
    out = {}
    for s in d.species.values():
        if not (s.evolves_to or s.evolves_from):
            continue
        # stats só upando (sem personalidade nem equipamento), no nível 1 e no 99
        try:
            stats = {"base": rules.stats_at(s, 1), "lv99": rules.stats_at(s, 99)}
        except (KeyError, IndexError, NotImplementedError):
            stats = None
        own = d.own_skills.get(s.id, {})
        out[s.id] = {
            "name": s.name, "slug": slugs[s.id], "stage": s.stage, "max_level": s.max_level, "memory": s.memory,
            "attribute": s.attribute, "type": s.type,
            "requirements": s.requirements, "special": s.special_requirement,
            # o que o requisito especial pede (item, DNA, Mode Change...), onde conseguir e com que fontes;
            # e se a espécie exige o Hacker's Memory
            "special_detail": tree_page.special_detail(d, s.id, lang),
            "hackers_memory": s.id in d.locks.get("hackers_memory", ()),
            "to": [x for x in s.evolves_to if x in d.species],
            "from": [x for x in s.evolves_from if x in d.species],
            "skills": sorted(([d.skills.get(k, k), lv] for k, lv in s.skills.items()), key=lambda t: t[1]),
            "stats": stats,
            "support": _own_skill(d.support_skills.get(own.get("support") or ""), lang),
            "signature": [x for m in own.get("signature", []) if (x := _own_skill(d.signature_moves.get(m), lang))],
        }
    return {"stages": d.stages, "species": out}


@app.get("/api/{game}/evolutions")
def evolutions(game: str, lang: str | None = None):
    """Árvore inteira de digievoluções: o navegador anda nela sem novas chamadas.

    `requirements` de uma espécie vale para digievoluir PARA ela; devolver não exige nada.
    `lang` escolhe o idioma das descrições de Support Skill e skills próprias (padrão inglês).
    """
    _rules(game)
    return _evolutions(game, i18n.lang_of(lang, "en"))


@app.get("/api/{game}/skills")
def skills(game: str):
    d = _rules(game).data
    return sorted(d.skills.values())


@lru_cache(maxsize=256)
def _cached(game: str, key: tuple):
    (target, target_abi, skills, cam_max, start, start_abi, step_cost, exp_per_battle, special_kinds,
     count_target, hackers_memory, avoid_training, training_ok) = key
    locks = () if hackers_memory else ("hackers_memory",)
    for name in (target, *start):
        lock = locked_reason(game, name, locks)
        if lock:  # o navegador oferece liberar e recalcular
            return {"found": False, "locked": lock, "digimon": name}
    rules = load_rules(game, locks)
    d = rules.data
    q = Query(
        target=d.by_name(target).id,
        target_abi=target_abi,
        skills=tuple(d.skill_id(s) for s in skills),
        cam_max=cam_max,
        start=tuple(d.by_name(s).id for s in start),
        start_abi=start_abi,
        step_cost=step_cost,
        exp_per_battle=exp_per_battle,
        special_kinds=special_kinds,
        free_target_leveling=not count_target,
        avoid_training=avoid_training,
        training_ok=training_ok,
    )
    t = time.time()
    engine = "rust" if (find_binary() or exp_per_battle) else "python"
    res = optimize(rules, q, engine=engine)
    if res is None:
        # evitando treino: diz quais stats liberar para ter chance de achar caminho
        return {"found": False, "training_unlocks": training_unlocks(rules, q)}
    return {
        "found": True,
        "total_exp": res.total_exp,
        "battles": res.battles,
        "transformations": res.transformations,
        "cam_used": res.cam_used,
        "cam_limit": res.cam_limit,
        "final_abi": res.steps[-1].abi_after if res.steps else 0,
        # CAM 0 no site = "o menor possível": subir até o obrigatório é o esperado, então sem aviso.
        "warnings": [w for w in res.warnings if not (cam_max == 0 and w.startswith("Impossível com CAM"))],
        "expansions": res.expansions,
        "seconds": round(time.time() - t, 2),
        "steps": group_steps(res, d),
        "graph": path_graph(res, d),
    }


class FieldGuideRequest(BaseModel):
    # lido do save no navegador (o arquivo não vem para o servidor): ids de espécie do jogo
    obtained: list[int] = Field(default_factory=list, max_length=2000, description="espécies obtidas no Field Guide")
    seen: list[int] = Field(default_factory=list, max_length=2000, description="espécies já vistas (sem obter)")
    scan: dict[int, int] = Field(default_factory=dict, max_length=2000, description="espécie -> % de scan")
    owned: list[int] = Field(default_factory=list, max_length=300, description="espécie de cada Digimon do jogador")
    hackers_memory: bool = Field(False, description="já completou o Hacker's Memory")


@app.post("/api/{game}/field-guide")
def field_guide_endpoint(game: str, req: FieldGuideRequest, lang: str = "pt"):
    """Para cada Digimon que falta no Field Guide, o jeito mais fácil de conseguir (ver field_guide.py)."""
    _rules(game, i18n.lang_of(lang))
    return field_guide.plan(game, {str(x) for x in req.obtained}, {str(k): v for k, v in req.scan.items()},
                            {str(x) for x in req.owned}, req.hackers_memory, {str(x) for x in req.seen})


@lru_cache(maxsize=8)
def _max_level_exp(game: str) -> int:
    """Maior EXP para upar uma espécie do nível 1 até o máximo do jogo."""
    rules = load_rules(game)
    return max(max(c[:rules.level_cap]) for c in rules.data.exp_curves.values())


# ---------- proteção da busca (Render free = 0,1 CPU) ----------
SEARCH_TIMEOUT = float(os.environ.get("SEARCH_TIMEOUT", "20"))      # segundos por pedido
SEARCH_CONCURRENCY = int(os.environ.get("SEARCH_CONCURRENCY", "2"))  # buscas ao mesmo tempo
# buscas novas (fora do cache) por IP: (quantas, em quantos segundos)
RATE_LIMITS = ((10, 60), (60, 3600))
_search_slots = threading.BoundedSemaphore(SEARCH_CONCURRENCY)
_ip_hits: dict[str, deque[float]] = defaultdict(deque)
_ip_lock = threading.Lock()


# Log de bloqueios (LGPD: mínimo necessário). Só quem passou do limite, e nunca o IP em claro: HMAC com chave
# secreta (env LOG_IP_KEY; sem ela, uma chave aleatória por processo). Dá para ver se é sempre o mesmo endereço.
_log = logging.getLogger("uvicorn.error")
_IP_KEY = (os.environ.get("LOG_IP_KEY") or secrets.token_hex(16)).encode()


def _ip_hash(ip: str) -> str:
    return hmac.new(_IP_KEY, ip.encode(), hashlib.sha256).hexdigest()[:12]


def _client_ip(request: Request) -> str:
    # o uvicorn roda com --proxy-headers: request.client já é o IP real que o Render repassa
    return request.client.host if request.client else "?"


def _over_limit(ip: str) -> bool:
    now = time.monotonic()
    with _ip_lock:
        hits = _ip_hits[ip]
        while hits and now - hits[0] > RATE_LIMITS[-1][1]:
            hits.popleft()
        if not hits:
            del _ip_hits[ip]  # não acumula IPs antigos na memória
            return False
        return any(sum(now - h <= window for h in hits) >= n for n, window in RATE_LIMITS)


def _count_hit(ip: str) -> None:
    with _ip_lock:
        _ip_hits[ip].append(time.monotonic())


@app.post("/api/{game}/optimize")
def optimize_endpoint(game: str, req: OptimizeRequest, request: Request, lang: str = "pt"):
    lang = i18n.lang_of(lang)
    _rules(game, lang)
    # ordem das skills não importa: normaliza para aproveitar o cache
    # tipos de evolução especial liberados; "hm" (linha Arcadiamon, Hudiemon) vem de já ter completado o HM
    kinds: set[str] = {"item", "dna", "mode"} if req.allow_special else set(req.special_kinds)
    if req.hackers_memory:
        kinds.add("hm")
    # acima da maior EXP de uma subida, toda subida já é 1 batalha: limitar não muda o resultado e aproveita o cache
    epb = min(req.exp_per_battle, _max_level_exp(game))
    key = (req.target, req.target_abi, tuple(sorted(set(req.skills))), req.cam_max, tuple(req.start),
           req.start_abi, req.step_cost, epb, frozenset(kinds), req.count_target_leveling,
           req.hackers_memory, req.avoid_training,
           frozenset(req.training_ok) if req.avoid_training else frozenset())
    ip = _client_ip(request)
    if _over_limit(ip):
        _log.warning("rate_limited ip=%s game=%s", _ip_hash(ip), game)
        raise HTTPException(429, i18n.message("Muitas buscas seguidas: espere um minuto e tente de novo", lang),
                            headers={"Retry-After": "60"})
    # fila curta: se as vagas estão ocupadas por alguns segundos, o servidor está sobrecarregado
    if not _search_slots.acquire(timeout=5):
        raise HTTPException(503, i18n.message("Servidor ocupado: tente de novo em alguns segundos", lang),
                            headers={"Retry-After": "10"})
    hits = _cached.cache_info().hits
    token = DEADLINE.set(time.monotonic() + SEARCH_TIMEOUT)
    try:
        res = _cached(game, key)
    except SearchTimeout:
        _count_hit(ip)
        raise HTTPException(503, i18n.message("A busca demorou demais: tente com menos skills ou menos "
                                              "restrições", lang)) from None
    except KeyError as e:
        raise HTTPException(400, i18n.message(e.args[0], lang)) from None
    except (ValueError, RuntimeError) as e:
        raise HTTPException(400, i18n.message(str(e), lang)) from None
    finally:
        DEADLINE.reset(token)
        _search_slots.release()
    if _cached.cache_info().hits == hits:  # só busca nova conta no limite por IP
        _count_hit(ip)
    if res.get("warnings"):  # cópia: o resultado em cache é compartilhado entre os idiomas
        res = {**res, "warnings": [i18n.message(w, lang) for w in res["warnings"]]}
    return res
