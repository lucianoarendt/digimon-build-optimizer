import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from digimon_optimizer.web import i18n, tree_page
from digimon_optimizer.web.app import app

client = TestClient(app)


def test_lists():
    sp = client.get("/api/cyber_sleuth_ce/species").json()
    assert any(s["name"] == "Lilithmon" for s in sp)
    assert "Spirit Drain" in client.get("/api/cyber_sleuth_ce/skills").json()
    assert client.get("/").status_code == 200
    assert client.get("/otimizador").status_code == 200
    assert client.get("/onde-upar").status_code == 200
    r = client.get("/?alvo=Lilithmon", follow_redirects=False)
    assert r.status_code == 307 and r.headers["location"] == "/pt/otimizador?alvo=Lilithmon"


def test_optimize_and_graph():
    r = client.post("/api/cyber_sleuth_ce/optimize", json={
        "target": "Greymon", "skills": ["Acceleration Boost"], "target_abi": 20, "step_cost": 0,
    })
    assert r.status_code == 200
    d = r.json()
    assert d["found"]
    names = {n["name"] for n in d["graph"]["nodes"]}
    assert "Greymon" in names
    assert any(n.get("target") for n in d["graph"]["nodes"])
    # o farm de ABI aparece como ida e volta no grafo
    assert any(e["a_to_b"] and e["b_to_a"] for e in d["graph"]["edges"])
    assert d["steps"][-1]["action"] == "finish"


def test_bad_input():
    r = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Naomon"})
    assert r.status_code == 400
    assert client.post("/api/outro_jogo/optimize", json={"target": "Agumon"}).status_code == 404


def test_evolution_tree():
    assert client.get("/arvore").status_code == 200
    d = client.get("/api/cyber_sleuth_ce/evolutions").json()
    sp = d["species"]
    lil = next(s for s in sp.values() if s["name"] == "Lilithmon")
    assert lil["requirements"]["abi"] == 80
    assert {sp[i]["name"] for i in lil["from"]} >= {"Lilamon"}
    assert any(n == "Spirit Drain" for n, _ in lil["skills"])
    # as ligações são consistentes nos dois sentidos
    for sid, s in sp.items():
        for t in s["to"]:
            assert sid in sp[t]["from"], (s["name"], sp[t]["name"])
    assert client.get("/api/outro_jogo/evolutions").status_code == 404
    # Support Skill e skills próprias, com a descrição no idioma pedido
    assert lil["support"]["name"] == "Lust" and lil["support"]["desc"].startswith("Reduces")
    assert [m["name"] for m in lil["signature"]] == ["Phantom Pain"] and lil["signature"][0]["kind"] == "dark"
    pt = client.get("/api/cyber_sleuth_ce/evolutions?lang=pt").json()["species"]
    lil_pt = next(s for s in pt.values() if s["name"] == "Lilithmon")
    assert lil_pt["support"]["desc"].startswith("Reduz") and lil_pt["signature"][0]["desc"].startswith("Ataque")


def test_recommend_skills():
    assert client.get("/skills").status_code == 200
    pre = client.get("/api/skill-presets").json()
    assert pre["default_atk"] == "fisico" and pre["default_int"] == "magico"
    assert all("Character Reversal" in p["skills"] for p in pre["presets"])
    url = "/api/cyber_sleuth_ce/recommend-skills"
    d = client.post(url, json={"digimon": "Lilithmon"}).json()
    assert d["preset"] == "magico" and d["auto"]
    names = [x["skill"] for x in d["skills"]]
    assert names[0] == "Character Reversal" and "Spirit Drain" in names and "Physical Drain" not in names
    assert sum(x["equip"] for x in d["skills"]) <= d["slots"]
    # preset com os dois drenos: fica só o do lado do Digimon
    d = client.post(url, json={"digimon": "WarGreymon", "preset": "suporte"}).json()
    names = [x["skill"] for x in d["skills"]]
    assert "Physical Drain" in names and "Spirit Drain" not in names and "Acceleration Boost" not in names
    # presets do usuário e padrões de ATK/INT escolhidos por ele
    mine = [{"id": "a", "name": "A", "skills": ["Dispel"]}, {"id": "b", "name": "B", "skills": ["Heal"]}]
    d = client.post(url, json={"digimon": "WarGreymon", "presets": mine, "default_atk": "b", "default_int": "a"}).json()
    assert d["preset"] == "b" and [x["skill"] for x in d["skills"]] == ["Heal"]
    d = client.post(url, json={"digimon": "WarGreymon", "preset": "a", "presets": mine}).json()
    assert [x["skill"] for x in d["skills"]] == ["Dispel"]
    bad = [{"id": "a", "name": "A", "skills": ["Xyz"]}]
    assert client.post(url, json={"digimon": "WarGreymon", "presets": bad}).status_code == 400

def test_cam_default_zero_has_no_warning():
    # Seraphimon exige CAM 50: partindo do padrão 0 o limite sobe sem aviso; com outro limite o aviso continua
    d = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Seraphimon"}).json()
    assert d["found"] and d["cam_used"] == 50 and d["warnings"] == []
    d = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Seraphimon", "cam_max": 10}).json()
    assert any("subiu" in w for w in d["warnings"])


def test_pages_answer_head_for_link_previews():
    for path in ["/", "/otimizador", "/onde-upar", "/arvore", "/skills"]:
        assert client.head(path).status_code == 200


# ---------- versão em inglês ----------

WEB = Path(i18n.__file__).parent


def test_english_pages_and_language_switch():
    for _page, routes in i18n.ROUTES.items():
        for lang, path in routes.items():
            r = client.get(path)
            assert r.status_code == 200, path
            assert f'<html lang="{i18n.HTML_LANG[lang]}">' in r.text
            assert "{{" not in r.text, path  # nenhuma chave ficou sem texto
            assert client.head(path).status_code == 200
    # inglês é o padrão na raiz
    en = client.get("/optimizer").text
    assert "Cyber Sleuth Build Path Optimizer" in en and 'og:locale" content="en_US"' in en and 'href="/skills"' in en
    assert '<html lang="en">' in client.get("/").text and '<html lang="en">' in client.get("/skills").text
    assert "Otimizador de caminho de build" in client.get("/pt/otimizador").text
    # imagens com texto em inglês nas páginas em inglês
    home_en, home_pt = client.get("/").text, client.get("/pt").text
    assert "hero-light-en-1280.webp" in home_en and "og-preview-en.jpg" in home_en
    assert "hero-light-1280.webp" in home_pt and "og-preview.jpg" in home_pt
    for f in ["hero-dark-en.webp", "hero-mobile-light-en-720.webp", "og-preview-en.jpg"]:
        assert client.get(f"/static/img/{f}").status_code == 200
    # links antigos em português continuam em português
    r = client.get("/arvore", follow_redirects=False)
    assert r.status_code == 301 and r.headers["location"] == "/pt/arvore"
    assert client.get("/otimizador?alvo=Agumon", follow_redirects=False).headers["location"] == "/pt/otimizador?alvo=Agumon"
    r = client.get("/lang/pt?next=/pt/arvore", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/pt/arvore" and "lang=pt" in r.headers["set-cookie"]
    assert client.get("/lang/en?next=//evil.com", follow_redirects=False).headers["location"] == "/"
    client.cookies.clear()
    # quem escolheu português volta para o português no endereço puro e em /skills
    client.cookies.set("lang", "pt")
    r = client.get("/", follow_redirects=False)
    r2 = client.get("/skills?digimon=Agumon", follow_redirects=False)
    client.cookies.clear()
    assert r.status_code == 307 and r.headers["location"] == "/pt"
    assert r2.headers["location"] == "/pt/skills?digimon=Agumon"


def test_every_text_key_exists():
    used = set()
    for f in (WEB / "templates").glob("*.html"):
        used |= {k for k in re.findall(r"\{\{([\w.]+)\}\}", f.read_text(encoding="utf-8"))}
    for f in (WEB / "static").glob("*.js"):
        used |= {"js." + k for k in re.findall(r'\bt\("(\w+)"', f.read_text(encoding="utf-8"))}
    assert used - set(i18n.S) == set()


def test_api_messages_in_english():
    r = client.post("/api/cyber_sleuth_ce/optimize?lang=en", json={"target": "Naomon"})
    assert r.json()["detail"] == "Digimon not found: Naomon"
    d = client.post("/api/cyber_sleuth_ce/optimize?lang=en", json={"target": "Seraphimon", "cam_max": 10}).json()
    assert any(w.startswith("Impossible with CAM up to 10") for w in d["warnings"])
    # o cache é compartilhado: o português continua igual
    d = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Seraphimon", "cam_max": 10}).json()
    assert any("subiu" in w for w in d["warnings"])
    pre = client.get("/api/skill-presets?lang=en").json()
    assert pre["presets"][0]["name"] == "Physical attacker"
    g = client.get("/api/grinding/cyber_sleuth?chapter=16&lang=en").json()
    assert any("PlatinumNumemon in the party" in tip["text"] for tip in g["tips"])


def test_grinding_texts_all_translated():
    from digimon_optimizer.grinding import en
    from digimon_optimizer.grinding.data import GAMES
    for g in GAMES.values():
        assert all(a["note"] in en.NOTES for a in g["areas"] if a["note"])
        assert all(tip[2] in en.TIPS for tip in g["tips"])


def test_skill_pages_get_skill_kinds():
    for path in ("/optimizer", "/pt/skills", "/evolution-tree"):
        html = client.get(path).text
        assert '"Spirit Drain": "neutral"' in html and "skillIcon" in html, path
    assert "SKILL_KINDS" not in client.get("/").text
    assert client.get("/static/img/skill/fire.webp").status_code == 200


HM_LINE = {"Arcadiamon In-Tr.", "Arcadiamon Rookie", "Arcadiamon Champion", "Arcadiamon Ultimate",
           "Arcadiamon Mega", "Arcadiamon Ultra", "Agunimon", "BurningGreymon", "KaiserGreymon", "Lobomon",
           "KendoGarurumon", "MagnaGarurumon", "MagnaGarurumon (SV)", "Susanomon", "Hudiemon"}


def test_hackers_memory_option():
    import pytest

    from digimon_optimizer.core.fast import find_binary

    # com exp_per_battle a busca é só no Rust: sem o binário a API devolve erro em vez do caminho
    if not find_binary():
        pytest.skip("binário Rust não compilado")
    # Rosemon BM com Acceleration Boost: com tudo liberado o caminho passa pela Arcadiamon Rookie
    # (devolvendo de Leomon); sem o Hacker's Memory ela não pode aparecer.
    body = {"target": "Rosemon BM", "skills": ["Acceleration Boost"], "step_cost": 0, "exp_per_battle": 45000}
    with_hm = client.post("/api/cyber_sleuth_ce/optimize", json={**body, "hackers_memory": True}).json()
    assert {n["name"] for n in with_hm["graph"]["nodes"]} & HM_LINE
    without = client.post("/api/cyber_sleuth_ce/optimize", json=body).json()  # padrão: não completou
    assert without["found"]
    assert not {n["name"] for n in without["graph"]["nodes"]} & HM_LINE
    # alvo ou início travado: o site oferece liberar
    r = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Arcadiamon Mega"}).json()
    assert r == {"found": False, "locked": "hackers_memory", "digimon": "Arcadiamon Mega"}
    r = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Leomon", "start": ["Lobomon"]}).json()
    assert r["locked"] == "hackers_memory"
    r = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Arcadiamon Mega", "hackers_memory": True,
                                                            "allow_special": True}).json()
    assert r["found"]
    # completar o HM já libera evoluir para a linha Arcadiamon, sem precisar das outras especiais
    r = client.post("/api/cyber_sleuth_ce/optimize", json={"target": "Arcadiamon Mega", "hackers_memory": True}).json()
    assert r["found"]


def test_special_kinds_por_tipo():
    url = "/api/cyber_sleuth_ce/optimize"
    assert not client.post(url, json={"target": "Omnimon", "special_kinds": ["item"]}).json()["found"]
    assert client.post(url, json={"target": "Omnimon", "special_kinds": ["dna"]}).json()["found"]
    assert client.post(url, json={"target": "Omnimon", "special_kinds": ["quest"]}).status_code == 422


def test_tree_explains_special_requirements():
    sp = client.get("/api/cyber_sleuth_ce/evolutions").json()["species"]
    by = {v["name"]: v for v in sp.values()}
    # todo requisito especial diz o que pede
    assert all(v["special_detail"] for v in sp.values() if v["special"])
    assert [c["kind"] for c in by["Arcadiamon Rookie"]["special_detail"]] == ["hm"]
    assert by["Arcadiamon Rookie"]["hackers_memory"]
    itens = {v["name"]: c for v in sp.values() for c in v["special_detail"] if c["kind"] == "item"}
    assert {n: c["item"] for n, c in itens.items()} == {
        "Flamedramon": "Digi-Egg of Courage", "Magnamon": "Digi-Egg of Miracles",
        "Rapidmon (Armor)": "Digi-Egg of Destiny", "Agunimon": "Human Spirit of Flame",
        "Lobomon": "Human Spirit of Light", "BurningGreymon": "Beast Spirit of Flame",
        "KendoGarurumon": "Beast Spirit of Light"}
    # e todos dizem de onde veio a informação; os itens, também onde achar em cada jogo
    assert all(c["sources"] and all(s["url"].startswith("https://") for s in c["sources"])
               for v in sp.values() for c in v["special_detail"])
    assert all([w["game"] for w in c["where"]] == ["Cyber Sleuth", "Hacker's Memory"] and
               all(w["text"] for w in c["where"]) for c in itens.values())
    assert {sp[x]["name"] for x in by["Omnimon"]["special_detail"][0]["with"]} == {"WarGreymon", "MetalGarurumon"}
    assert sp[by["Imperialdramon FM"]["special_detail"][0]["from"]]["name"] == "Imperialdramon DM"
    assert by["KaiserGreymon"]["hackers_memory"] and not by["Leomon"]["hackers_memory"]


def test_armor_na_arvore_e_no_otimizador():
    html = client.get("/pt/arvore/magnamon").text
    assert "Digi-Egg of Miracles" in html and "Great Challenge 1" in html and "Fontes:" in html
    assert 'href="/pt/arvore/veemon"' in html and 'href="/pt/arvore/guardromon-gold"' in html
    # "Como conseguir" abre os detalhes, antes dos stats
    bloco = html[html.index("Como conseguir Magnamon</h3>"):html.index('class="facts"')]
    assert "Digi-Egg of Miracles" in bloco and "Fontes:" in bloco
    assert "Sources:" in client.get("/evolution-tree/flamedramon").text
    # KaiserGreymon não pede item, mas diz de quem vem e o item que esse pede
    html = client.get("/pt/arvore/kaisergreymon").text
    assert "Beast Spirit of Flame" in html and "Fontes:" in html
    url = "/api/cyber_sleuth_ce/optimize"
    assert not client.post(url, json={"target": "Flamedramon"}).json()["found"]
    r = client.post(url, json={"target": "Flamedramon", "special_kinds": ["item"]}).json()
    passos = [p for s in r["steps"] for p in (s["steps"] if s["kind"] == "loop" else [s])]
    assert [p["item"] for p in passos if p["to"] == "Flamedramon"][-1] == "Digi-Egg of Courage"
    assert all(p["item"] is None for p in passos if p["to"] != "Flamedramon")


def test_evitar_treino_api():
    url = "/api/cyber_sleuth_ce/optimize"
    r = client.post(url, json={"target": "Lilithmon", "avoid_training": True}).json()
    assert r == {"found": False, "training_unlocks": ["int"]}
    r = client.post(url, json={"target": "Lilithmon", "avoid_training": True, "training_ok": ["int"]}).json()
    assert r["found"]
    passos = [p for s in r["steps"] for p in (s["steps"] if s["kind"] == "loop" else [s])]
    treinos = {k for p in passos for k in p["training"]}
    assert treinos <= {"int"}
    assert client.post(url, json={"target": "Lilithmon", "training_ok": ["luck"]}).status_code == 422


def test_seo_sitemap_robots_e_dados_estruturados():
    r = client.get("/robots.txt")
    assert r.status_code == 200 and f"Sitemap: {i18n.SITE}/sitemap.xml" in r.text
    assert "Disallow: /api/" in r.text
    # o Google pode ler os dados que as páginas carregam ao abrir, mas não os cálculos
    for path in ("/api/*/evolutions", "/api/*/species", "/api/*/skills", "/api/grinding", "/api/skill-presets"):
        assert f"Allow: {path}\n" in r.text
    assert "/optimize\n" not in r.text and "recommend-skills" not in r.text
    sm = client.get("/sitemap.xml")
    assert sm.status_code == 200 and sm.headers["content-type"].startswith("application/xml")
    locs = re.findall(r"<loc>([^<]+)</loc>", sm.text)
    digimon = tree_page.sitemap_slugs()
    assert len(locs) == len(set(locs)) == (len(i18n.ROUTES) + len(digimon)) * len(i18n.LANGS)
    assert f"{i18n.SITE}/evolution-tree" in locs and f"{i18n.SITE}/pt/arvore" in locs
    home = client.get("/").text
    assert '<script type="application/ld+json">' in home and '"name": "DigiRoute"' in home
    # título e descrição próprios por página, com o nome do jogo
    for page in i18n.ROUTES:
        for lang in i18n.LANGS:
            html = client.get(i18n.ROUTES[page][lang]).text
            assert "Cyber Sleuth" in re.search(r"<title>(.*?)</title>", html).group(1)
            assert f'<meta name="description" content="{i18n.t("desc." + page, lang)}">' in html


def test_texto_sobre_apoio_e_cdn(monkeypatch):
    for page in ("optimizer", "skills", "grind", "tree"):
        for lang in i18n.LANGS:
            html = client.get(i18n.ROUTES[page][lang]).text
            assert 'class="card page-about"' in html and "{{" not in html
    # sem configuração não aparece a coluna de apoio; com ela, Pix só em português
    assert "foot-support" not in client.get("/").text
    monkeypatch.setattr(i18n, "KOFI_URL", "https://ko-fi.com/exemplo")
    monkeypatch.setattr(i18n, "PIX_KEY", "chave-aleatoria")
    en, pt = client.get("/").text, client.get("/pt").text
    assert "ko-fi.com/exemplo" in en and "chave-aleatoria" not in en
    assert "ko-fi.com/exemplo" in pt and "chave-aleatoria" in pt
    assert "<dialog" not in en and '<svg class="pix-qr"' in pt
    # CDN: vazio no PC (imagens do próprio servidor); com commit, as mídias da home vêm do jsDelivr
    assert 'src="/static/img/otimizador-en.mp4"' in en
    monkeypatch.setattr(i18n, "CDN", "https://cdn.jsdelivr.net/gh/x/y@abc/src/digimon_optimizer/web")
    assert 'src="https://cdn.jsdelivr.net/gh/x/y@abc/src/digimon_optimizer/web/static/img/otimizador-en.mp4"' \
        in client.get("/").text


def test_pagina_404():
    r = client.get("/nao-existe")
    assert r.status_code == 404 and "text/html" in r.headers["content-type"]
    assert "Page not found" in r.text and '<meta name="robots" content="noindex">' in r.text
    assert 'rel="canonical"' not in r.text and 'href="/optimizer"' in r.text
    pt = client.get("/pt/nao-existe")
    assert pt.status_code == 404 and "Página não encontrada" in pt.text and 'href="/pt/otimizador"' in pt.text
    # a API e os estáticos continuam respondendo JSON
    assert client.get("/api/nao-existe").headers["content-type"].startswith("application/json")
    assert client.get("/static/nao-existe.js").status_code == 404
    assert "Cyber Sleuth Evolution Tree" in client.get("/evolution-tree").text


def test_arvore_um_endereco_por_digimon():
    en, pt = client.get("/evolution-tree/lilithmon"), client.get("/pt/arvore/lilithmon")
    assert en.status_code == pt.status_code == 200
    # título, descrição, endereço oficial e o par no outro idioma
    assert "<title>How to get Lilithmon in Digimon Cyber Sleuth" in en.text
    assert "<title>Como conseguir Lilithmon em Digimon Cyber Sleuth" in pt.text
    assert "Digivolves from" in re.search(r'<meta name="description" content="([^"]+)"', en.text).group(1)
    assert f'rel="canonical" href="{i18n.SITE}/evolution-tree/lilithmon"' in en.text
    assert f'hreflang="pt-BR" href="{i18n.SITE}/pt/arvore/lilithmon"' in en.text
    assert "/lang/pt?next=/pt/arvore/lilithmon" in en.text
    # os detalhes já vêm no HTML, com links para as evoluções
    assert "How to get Lilithmon</h3>" in en.text and 'href="/evolution-tree/ladydevimon"' in en.text
    assert client.head("/evolution-tree/lilithmon").status_code == 200
    # outras grafias vão para o endereço certo; o que não existe é 404
    r = client.get("/pt/arvore/MetalGreymon%20(Blue)", follow_redirects=False)
    assert r.status_code == 301 and r.headers["location"] == "/pt/arvore/metalgreymon-blue"
    assert client.get("/evolution-tree/pikachu").status_code == 404
    # sem Digimon: os Baby são links de verdade
    assert 'href="/evolution-tree/kuramon"' in client.get("/evolution-tree").text


def test_arvore_todos_os_digimon_abrem():
    slugs = tree_page.slugs()
    assert len(set(slugs.values())) == len(slugs)
    species = client.get("/api/cyber_sleuth_ce/evolutions").json()["species"]
    assert {i: s["slug"] for i, s in species.items()} == slugs
    for sid in slugs:
        for lang in i18n.LANGS:
            html = tree_page.digimon_page(sid, lang)
            assert "{{" not in html and not re.search(r"\{\w+\}", html[html.index('id="tree-detail"'):html.index("page-about")])
    # Agumon de DLC: endereço próprio, mas o oficial é o do Agumon normal
    assert slugs["50"] == "agumon"
    assert f'rel="canonical" href="{i18n.SITE}/evolution-tree/agumon"' in client.get("/evolution-tree/agumon-2").text
    assert "agumon-2" not in tree_page.sitemap_slugs()


def test_verificacao_do_search_console():
    r = client.get("/googlec61da9d1e6d451ae.html", follow_redirects=False)
    assert r.status_code == 200
    assert r.text == "google-site-verification: googlec61da9d1e6d451ae.html"


def test_health_para_o_ping():
    r = client.get("/api/health", follow_redirects=False)
    assert (r.status_code, r.json()) == (200, {"status": "ok"})
    assert r.headers["cache-control"] == "no-store"
    h = client.head("/api/health", follow_redirects=False)
    assert (h.status_code, h.content) == (200, b"")
    assert "/health" not in client.get("/sitemap.xml").text
    assert "/health" not in client.get("/robots.txt").text  # segue no bloqueio geral de /api/


def test_arvore_trilha_do_google():
    for path, base, tree_name in (("/evolution-tree/metalgreymon-blue", "/evolution-tree", "Evolution Tree"),
                                  ("/pt/arvore/metalgreymon-blue", "/pt/arvore", "Árvore de evoluções")):
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', client.get(path).text)
        assert len(blocks) == 1
        data = json.loads(blocks[0])
        assert data["@type"] == "BreadcrumbList"
        assert [(x["position"], x["name"], x["item"]) for x in data["itemListElement"]] == [
            (1, tree_name, i18n.SITE + base), (2, "MetalGreymon (Blue)", i18n.SITE + path)]
    # Agumon de DLC: a trilha aponta para o endereço oficial
    assert f'"item": "{i18n.SITE}/evolution-tree/agumon"' in client.get("/evolution-tree/agumon-2").text
    # a árvore sem Digimon não tem trilha
    assert "BreadcrumbList" not in client.get("/evolution-tree").text


def test_arvore_lista_todos_por_estagio():
    for path, base in (("/evolution-tree", "/evolution-tree"), ("/pt/arvore/lilithmon", "/pt/arvore")):
        html = client.get(path).text
        block = html[html.index('id="tree-all"'):html.index("page-about")]
        assert sorted(re.findall(rf'href="{base}/([^"]+)"', block)) == tree_page.sitemap_slugs()
        assert "<details open" not in block and block.count("ta-stage") == 8
