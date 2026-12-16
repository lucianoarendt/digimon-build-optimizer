"""Textos do site em português e inglês, e a montagem das páginas a partir dos modelos.

Cada texto fica como chave -> (português, inglês), lado a lado, para traduzir e revisar junto.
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
CSS_VERSION = 26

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

S: dict[str, tuple[str, str]] = {
    # ---------- comum ----------
    "title.home": ("Digimon Build Optimizer", "Digimon Build Optimizer"),
    "title.optimizer": ("Digimon Build Optimizer", "Build optimizer · Digimon Build Optimizer"),
    "title.skills": ("Recomendação de skills · Digimon Build Optimizer", "Skill recommendations · Digimon Build Optimizer"),
    "title.grind": ("Onde upar · Digimon Build Optimizer", "Where to grind · Digimon Build Optimizer"),
    "title.tree": ("Árvore de evoluções · Digimon Build Optimizer", "Evolution tree · Digimon Build Optimizer"),
    "meta.description": (
        "Ache o caminho de digievoluções que gasta menos EXP para chegar no Digimon, ABI e skills herdáveis que você "
        "quer. Digimon Story Cyber Sleuth e Hacker&#x27;s Memory.",
        "Find the Digivolution path that costs the least EXP to reach the Digimon, ABI and inheritable skills you "
        "want. Digimon Story Cyber Sleuth and Hacker&#x27;s Memory."),
    "meta.og_alt": ("Digimon Build Optimizer, com personagens de Cyber Sleuth e Hacker's Memory",
                    "Digimon Build Optimizer, with characters from Cyber Sleuth and Hacker's Memory"),
    "nav.label": ("Páginas", "Pages"),
    "nav.optimizer": ("Otimizador", "Optimizer"),
    "nav.skills": ("Skills", "Skills"),
    "nav.grind": ("Onde upar", '<span class="long">Where to grind</span><span class="short">Grinding</span>'),
    "nav.tree": ('Árvore<span class="long"> de evoluções</span>',
                 '<span class="long">Evolution tree</span><span class="short">Tree</span>'),
    "ph.lilithmon": ("ex.: Lilithmon", "e.g. Lilithmon"),
    # ---------- rodapé ----------
    "foot.tagline": ("Planeje builds de Digimon Story Cyber Sleuth gastando o mínimo de EXP.",
                     "Plan Digimon Story Cyber Sleuth builds for the least EXP."),
    "foot.fan": ("Projeto de fã, sem vínculo com a Bandai Namco.", "Fan project, not affiliated with Bandai Namco."),
    "foot.pages": ("Páginas", "Pages"),
    "foot.home": ("Início", "Home"),
    "foot.tree": ("Árvore de evoluções", "Evolution tree"),
    "foot.grind": ("Onde upar", "Where to grind"),
    "foot.data": ("Dados", "Data"),
    "foot.data_game": ("Digimon, skills e requisitos extraídos do Cyber Sleuth Complete Edition.",
                       "Digimon, skills and requirements extracted from Cyber Sleuth Complete Edition."),
    "foot.data_icons": ("Ícones dos Digimon e das skills: do jogo, via DigiPathFinder (tshadowknight).",
                        "Digimon and skill icons: from the game, via DigiPathFinder (tshadowknight)."),
    "foot.data_grind": ("Lugares para upar: guias do GameFAQs e da Twinfinite.",
                        "Grinding spots: guides from GameFAQs and Twinfinite."),
    "foot.code": ("Código no GitHub", "Source code on GitHub"),
    "foot.lang": ("Idioma", "Language"),
    # ---------- início ----------
    "home.hero_alt": ("Arte do Digimon Build Optimizer com personagens de Cyber Sleuth e Hacker&#39;s Memory",
                      "Digimon Build Optimizer artwork with characters from Cyber Sleuth and Hacker&#39;s Memory"),
    "home.h1": ("Monte o Digimon que você quer gastando o mínimo de EXP.",
                "Build the Digimon you want for the least EXP."),
    "home.lead": (
        "Diga o Digimon, o ABI e as skills que ele deve herdar. O otimizador acha a sequência de digievoluções e "
        "devoluções mais barata, sem passar do limite de CAM que você escolher.",
        "Tell it the Digimon, the ABI and the skills it should inherit. The optimizer finds the cheapest sequence "
        "of Digivolutions and De-Digivolutions, without going over the CAM limit you choose."),
    "home.cta_opt": ("Otimizar uma build", "Optimize a build"),
    "home.cta_tree": ("Explorar a árvore de evoluções", "Explore the evolution tree"),
    "home.how": ("Como funciona", "How it works"),
    "home.s1_t": ("Diga o que você quer", "Say what you want"),
    "home.s1_p": (
        "O Digimon alvo, o ABI mínimo e as skills herdáveis. Se não souber quais skills, a página de skills sugere "
        "as melhores pelo papel dele: atacante físico, mágico ou suporte.",
        "The target Digimon, the minimum ABI and the inheritable skills. Not sure which skills? The skills page "
        "suggests the best ones for its role: physical attacker, magic attacker or support."),
    "home.s1_alt": ("Escolhendo Lilithmon com quatro skills herdáveis e clicando em Otimizar",
                    "Choosing Lilithmon with four inheritable skills and clicking Optimize"),
    "home.s2_t": ("Siga o caminho", "Follow the path"),
    "home.s2_p": (
        "O resultado mostra o grafo das trocas, o nível em que cada Digimon deve chegar, o CAM exigido e o passo a "
        "passo, incluindo quando repetir um ciclo para subir o ABI. Dá para salvar a build e voltar nela depois.",
        "The result shows a graph of the switches, the level each Digimon must reach, the CAM required and a "
        "step-by-step guide, including when to repeat a loop to raise ABI. You can save the build and come back "
        "to it later."),
    "home.s2_alt": ("Resultado do otimizador com grafo de digievoluções e passo a passo",
                    "Optimizer result with the Digivolution graph and step-by-step guide"),
    "home.s3_t": ("Upe onde rende mais", "Grind where it pays the most"),
    "home.s3_p": (
        "No fim do jogo, o que pesa é o número de batalhas. Escolha o capítulo e o seu setup de PlatinumNumemon e "
        "Tactician USBs, e o otimizador passa a contar batalhas em vez de EXP.",
        "Late in the game, what matters is the number of battles. Pick your chapter and your PlatinumNumemon and "
        "Tactician USB setup, and the optimizer counts battles instead of EXP."),
    "home.s3_alt": ("Lista de lugares para upar com a média de EXP por inimigo",
                    "List of grinding spots with the average EXP per enemy"),
    "home.more": ("Para planejar antes", "Plan ahead"),
    "home.tree_alt": ("Navegando pela árvore de evoluções a partir de Lilithmon",
                      "Browsing the evolution tree from Lilithmon"),
    "home.tree_t": ("Árvore de evoluções", "Evolution tree"),
    "home.tree_p": ("De onde cada Digimon vem, para onde vai e o que exige: nível, ABI, CAM e stats.",
                    "Where each Digimon comes from, where it goes and what it needs: level, ABI, CAM and stats."),
    "home.skills_alt": ("Recomendação de skills para Lilithmon e envio para o otimizador",
                        "Skill recommendation for Lilithmon, sent to the optimizer"),
    "home.skills_t": ("Skills recomendadas", "Recommended skills"),
    "home.skills_p": ("As skills herdáveis que valem a pena para cada Digimon, com quem ensina cada uma.",
                      "The inheritable skills worth having on each Digimon, and who teaches each one."),
    # ---------- otimizador ----------
    "opt.h1": ("Otimizador de build", "Build optimizer"),
    "opt.sub": ("Cyber Sleuth Complete Edition · caminho de digievoluções com menos EXP (ou menos batalhas)",
                "Cyber Sleuth Complete Edition · the Digivolution path with the least EXP (or the fewest battles)"),
    "opt.want": ("O que você quer montar", "What you want to build"),
    "opt.target": ("Digimon alvo", "Target Digimon"),
    "opt.abi": ("ABI mínimo no final", "Minimum ABI at the end"),
    "opt.abi_hint": ("0 se não importa. 200 é o máximo.", "0 if it doesn't matter. 200 is the maximum."),
    "opt.skills": ("Skills herdáveis", "Inheritable skills"),
    "opt.skill_ph": ("ex.: Spirit Drain", "e.g. Spirit Drain"),
    "opt.add": ("Adicionar", "Add"),
    "opt.suggest_hint": ("As herdáveis que valem a pena para o alvo, pelo papel dele",
                         "The inheritable skills worth having on the target, based on its role"),
    "opt.go": ("Otimizar", "Optimize"),
    "opt.adv": ("Configurações avançadas", "Advanced settings"),
    "opt.rules": ("Regras", "Rules"),
    "opt.cam": ("CAM máximo nas digievoluções", "Maximum CAM for Digivolutions"),
    "opt.cam_hint": (
        "0 = o menor possível: ele usa só o CAM que o caminho obriga. Com outro valor, se não der, sobe até o "
        "mínimo obrigatório.",
        "0 = as low as possible: it only uses the CAM the path requires. With another value, if that can't be "
        "done, it goes up to the required minimum."),
    "opt.minimize": ("O que minimizar", "What to minimize"),
    "opt.mode_exp": ("EXP total", "Total EXP"),
    "opt.mode_battles": ("Batalhas", "Battles"),
    "opt.epb": ("EXP por batalha", "EXP per battle"),
    "opt.epb_hint": ("Quanto de EXP uma batalha rende para o seu time.", "How much EXP one battle gives your party."),
    "opt.grind_t": ("Não sabe onde upar?", "Not sure where to grind?"),
    "opt.grind_hint": ("Veja os lugares com mais EXP no seu capítulo e use a média aqui",
                       "See the spots with the most EXP in your chapter and use their average here"),
    "opt.step_cost": ("Custo extra por troca de espécie (em EXP)", "Extra cost per species switch (in EXP)"),
    "opt.step_cost_hint": ("Evita centenas de ciclos que economizam pouca EXP. 0 = só EXP.",
                           "Avoids hundreds of loops that save very little EXP. 0 = EXP only."),
    "opt.count_target": ("Contar a EXP de upar o alvo no final", "Count the EXP to level up the target at the end"),
    "opt.count_target_hint": (
        "Desligado: o alvo vai ao nível máximo de qualquer jeito, então as skills que ele aprende saem de graça.",
        "Off: the target goes to max level anyway, so the skills it learns come for free."),
    "opt.start_h": ("Começo", "Start"),
    "opt.hackers_memory_hint": (
        "Desmarcado, o caminho nunca passa pela linha Arcadiamon, pelos Espíritos Lendários (Agunimon, Lobomon "
        "e evoluções, Susanomon) nem por Hudiemon: no Cyber Sleuth eles só aparecem depois do Hacker's Memory.",
        "Unchecked, the path never goes through the Arcadiamon line, the Legendary Spirits (Agunimon, Lobomon and "
        "their Digivolutions, Susanomon) or Hudiemon: in Cyber Sleuth they only show up after Hacker's Memory."),
    "opt.start": ("Digimon inicial", "Starting Digimon"),
    "opt.start_ph": ("vazio = Baby mais próximo", "empty = closest Baby"),
    "opt.start_abi": ("ABI atual", "Current ABI"),
    "opt.saved": ("Suas builds", "Your builds"),
    "opt.saved_hint": ("Ficam só neste navegador.", "Stored only in this browser."),
    "opt.intro_t": ("O caminho aparece aqui", "The path shows up here"),
    "opt.intro_p": (
        "Escolha o Digimon que você quer, o ABI e as skills que ele deve herdar. O otimizador monta a sequência de "
        "digievoluções e devoluções que gasta menos EXP.",
        "Pick the Digimon you want, the ABI and the skills it should inherit. The optimizer builds the sequence of "
        "Digivolutions and De-Digivolutions that costs the least EXP."),
    "opt.example": ("Carregar um exemplo: Lilithmon com ABI 200", "Load an example: Lilithmon with ABI 200"),
    "opt.save_ph": ("Nome da build", "Build name"),
    "opt.save": ("Salvar build", "Save build"),
    "opt.path": ("Caminho", "Path"),
    "opt.leg_start": ("início", "start"),
    "opt.leg_target": ("alvo", "target"),
    "opt.leg_both": ("ida e volta", "round trip"),
    "opt.leg_note": (
        'Colunas = estágio. Número na seta = quantas vezes a troca acontece (em ida e volta, quantas voltas). '
        '"Nv" perto de um Digimon = nível a atingir nele antes de trocar; CAM aparece quando a troca exige.',
        'Columns = stage. Number on an arrow = how many times the switch happens (for round trips, how many '
        'loops). "Lv" next to a Digimon = level to reach on it before switching; CAM shows up when the switch '
        'requires it.'),
    "opt.drag_hint": ("Arraste o grafo para o lado para ver o caminho todo.",
                      "Drag the graph sideways to see the whole path."),
    "opt.graph_label": ("Grafo do caminho", "Path graph"),
    "opt.steps": ("Passo a passo", "Step by step"),
    # ---------- onde upar ----------
    "grind.h1": ("Onde upar", "Where to grind"),
    "grind.sub": (
        'Os lugares com mais EXP no ponto da história em que você está. "Usar no otimizador" leva a média do '
        'lugar para o modo batalhas.',
        'The spots with the most EXP at your point in the story. "Use in optimizer" takes the spot\'s average to '
        'battles mode.'),
    "grind.game": ("Jogo", "Game"),
    "grind.chapter": ("Capítulo", "Chapter"),
    "grind.pn": ("PlatinumNumemon na equipe", "PlatinumNumemon in the party"),
    "grind.usb": ("Tactician USBs equipados", "Tactician USBs equipped"),
    # ---------- skills ----------
    "skills.h1": ("Recomendação de skills", "Skill recommendations"),
    "skills.sub": ("Cyber Sleuth Complete Edition · escolhe as skills herdáveis pelo papel do Digimon, usando os seus presets",
                   "Cyber Sleuth Complete Edition · picks inheritable skills by the Digimon's role, using your presets"),
    "skills.preset": ("Preset", "Preset"),
    "skills.side": ("Dreno (o preset tem os dois)", "Drain (the preset has both)"),
    "skills.side_phys": ("Físico: Physical Drain", "Physical: Physical Drain"),
    "skills.side_mag": ("Mágico: Spirit Drain", "Magic: Spirit Drain"),
    "skills.go": ("Recomendar", "Recommend"),
    "skills.my": ("Meus presets", "My presets"),
    "skills.my_sum": ("criar, editar, apagar e escolher os padrões", "create, edit, delete and pick the defaults"),
    "skills.def_atk": ("Padrão para ATK", "Default for ATK"),
    "skills.def_atk_hint": ("usado no automático quando o ATK é maior", "used in automatic mode when ATK is higher"),
    "skills.def_int": ("Padrão para INT", "Default for INT"),
    "skills.def_int_hint": ("usado no automático quando o INT é maior", "used in automatic mode when INT is higher"),
    "skills.edit": ("Editar o preset", "Edit preset"),
    "skills.new": ("Novo", "New"),
    "skills.dup": ("Duplicar", "Duplicate"),
    "skills.del": ("Apagar", "Delete"),
    "skills.name": ("Nome", "Name"),
    "skills.order_note": (
        "Skills em ordem de prioridade: as primeiras que cabem nos espaços de equipar entram. Use ↑ ↓ para "
        "reordenar. Se o preset tiver Physical Drain e Spirit Drain, fica só o do lado do Digimon.",
        "Skills in priority order: the first ones that fit in the equip slots get in. Use ↑ ↓ to reorder. If the "
        "preset has both Physical Drain and Spirit Drain, only the one matching the Digimon's side stays."),
    "skills.reset": ("Restaurar padrão", "Restore defaults"),
    "skills.saved_here": ("Fica salvo neste navegador.", "Saved in this browser."),
    "skills.empty_t": ("As skills aparecem aqui", "The skills show up here"),
    "skills.empty_p": (
        'Escolha um Digimon e o preset (ou deixe no automático). A recomendação usa os seus presets (dá para criar '
        'e editar em "Meus presets") e mostra quem ensina cada skill.',
        'Pick a Digimon and a preset (or leave it on automatic). The recommendation uses your presets (you can '
        'create and edit them under "My presets") and shows who teaches each skill.'),
    # ---------- árvore ----------
    "tree.h1": ("Árvore de evoluções", "Evolution tree"),
    "tree.sub": ("Cyber Sleuth Complete Edition · clique num Digimon para andar pela árvore",
                 "Cyber Sleuth Complete Edition · click a Digimon to move through the tree"),
    "tree.view": ("Ver", "View"),
    "tree.depth": ("Níveis de cada lado", "Levels on each side"),
    "tree.visited": ("Visitados:", "Visited:"),
    "tree.leg_from": ("← <b>de-digievolui para</b> (não exige nada)", "← <b>De-Digivolves to</b> (no requirements)"),
    "tree.leg_to": ("<b>digievolui para</b> → (requisitos no cartão)", "<b>Digivolves to</b> → (requirements on the card)"),
    "tree.hint": ("Arraste para os lados para ver as evoluções. Toque num Digimon para centralizar nele.",
                  "Drag sideways to see the Digivolutions. Tap a Digimon to center on it."),

    # ---------- JavaScript ----------
    "js.lv": ("Nv", "Lv"),
    "js.chase": ("Ciel e Blanc correndo atrás do Huckmon", "Ciel and Blanc chasing Huckmon"),
    "js.digimon_not_found": ("Digimon não encontrado: {x}", "Digimon not found: {x}"),
    "js.skill_not_found": ("Skill não encontrada: {x}", "Skill not found: {x}"),
    "js.remove": ("Remover {x}", "Remove {x}"),
    "js.error": ("Erro: {x}", "Error: {x}"),
    "js.conn_error": ("Erro de conexão: {x}", "Connection error: {x}"),
    "js.calculating": ("Calculando…", "Calculating…"),
    "js.calculating_long": ("Calculando… buscas grandes levam até uns 20 segundos.",
                            "Calculating… big searches can take up to about 20 seconds."),
    "js.suggest": ("Sugerir skills", "Suggest skills"),
    "js.suggest_for": ("Sugerir skills para {x}", "Suggest skills for {x}"),
    "js.adv_sum": ("CAM, batalhas, Digimon inicial", "CAM, battles, starting Digimon"),
    "js.allow_special": ("Aceitar evoluções com item, quest ou DNA",
                         "Allow Digivolutions that need an item, quest or DNA"),
    "js.hackers_memory": ("Já completei o Hacker's Memory", "I've finished Hacker's Memory"),
    "js.hm_locked": ("{x} só fica disponível depois de completar o Hacker's Memory.",
                     "{x} is only available after finishing Hacker's Memory."),
    "js.hm_locked_btn": ("Já completei o Hacker's Memory: recalcular", "I've finished Hacker's Memory: recalculate"),
    "js.adv_hm": ("Hacker's Memory completo", "Hacker's Memory finished"),
    "js.no_path": ("Nenhum caminho encontrado com essas regras.", "No path found with these rules."),
    "js.no_path_why": (
        "Isso costuma acontecer quando o alvo, ou alguém no caminho até ele, só digievolui com um item, uma quest "
        "ou DNA (juntar dois Digimon). Liberar essas evoluções provavelmente resolve.",
        "This usually happens when the target, or something on the way to it, only Digivolves with an item, a "
        "quest or DNA (merging two Digimon). Allowing those Digivolutions will probably fix it."),
    "js.no_path_btn": ("Aceitar evoluções com item, quest ou DNA e recalcular",
                       "Allow item, quest or DNA Digivolutions and recalculate"),
    "js.st_battles": ("batalhas", "battles"),
    "js.st_exp": ("EXP total", "total EXP"),
    "js.st_switches": ("trocas de espécie", "species switches"),
    "js.st_abi": ("ABI final", "final ABI"),
    "js.st_cam": ("maior CAM exigido", "highest CAM required"),
    "js.st_time": ("tempo da busca", "search time"),
    "js.see_in_tree": ("Ver {x} na árvore", "See {x} in the tree"),
    "js.recommend_skills": ("Recomendar skills", "Recommend skills"),
    "js.step_lv1": ("<b>{x}</b> no nível 1", "<b>{x}</b> at level 1"),
    "js.step_level": ("<b>{x}</b> até nível <b>{lv}</b> ({exp} EXP)", "<b>{x}</b> to level <b>{lv}</b> ({exp} EXP)"),
    "js.step_free": ('<b>{x}</b> upando normalmente até o nível {lv} <span class="muted">(EXP não contada)</span>',
                     '<b>{x}</b> leveling up normally to level {lv} <span class="muted">(EXP not counted)</span>'),
    "js.step_learns": ("aprende {x}", "learns {x}"),
    "js.step_done": (". Pronto!", ". Done!"),
    "js.step_evolve": (", digievolui para <b>{x}</b>", ", then Digivolve to <b>{x}</b>"),
    "js.step_devolve": (", devolve para <b>{x}</b>", ", then De-Digivolve to <b>{x}</b>"),
    "js.step_repeat": ("Repita <b>{n}x</b>: ", "Repeat <b>{n}×</b>: "),
    "js.step_loop_total": ("{exp} EXP no total, ABI fica {abi}.", "{exp} EXP in total, ABI ends at {abi}."),
    "js.step_after": ("ABI {abi}, nível máx. {max}", "ABI {abi}, max level {max}"),
    "js.step_train": ("Treino no DigiFarm antes de digievoluir: {x}", "DigiFarm training before Digivolving: {x}"),
    "js.node_final_abi": ("ABI final {x}", "Final ABI {x}"),
    "js.node_learns": ("Aprende: {x}", "Learns: {x}"),
    "js.edge": ("{a} → {b}: {n}x, no nível {lv}", "{a} → {b}: {n}×, at level {lv}"),
    "js.name_skills_1": ("1 skill", "1 skill"),
    "js.name_skills_n": ("{n} skills", "{n} skills"),
    "js.name_no_skills": ("sem skills", "no skills"),
    "js.name_battles": ("{n} batalhas", "{n} battles"),
    "js.open_saved": ("Abrir sem recalcular", "Open without recalculating"),
    "js.delete": ("Apagar {x}", "Delete {x}"),
    "js.storage_full": ("Não coube no armazenamento do navegador.", "It didn't fit in the browser's storage."),
    "js.build_updated": ("Build atualizada.", "Build updated."),
    "js.build_saved": ("Build salva.", "Build saved."),
    "js.build_opened": ("Aberta: salva em {d}.", "Opened: saved on {d}."),
    "js.adv_min_exp": ("minimiza EXP total", "minimizes total EXP"),
    "js.adv_epb": ("batalhas de {x} EXP", "{x} EXP battles"),
    "js.adv_cam": ("CAM até {x}", "CAM up to {x}"),
    "js.adv_cost": ("troca custa {x}", "switch costs {x}"),
    "js.adv_count": ("conta o alvo", "counts the target"),
    "js.adv_start": ("começa em {x}", "starts at {x}"),
    "js.adv_abi": ("ABI atual {x}", "current ABI {x}"),
    "js.adv_special": ("item/quest/DNA", "item/quest/DNA"),
    "js.epb_from": ('Média de {x}. <a href="{url}">Trocar o lugar</a>', 'Average for {x}. <a href="{url}">Change spot</a>'),
    # onde upar
    "js.chapter_n": ("Capítulo {n}", "Chapter {n}"),
    "js.postgame": ("Pós-jogo", "Post-game"),
    "js.grind_load_err": ("Não deu para carregar a recomendação.", "Couldn't load the recommendation."),
    "js.grind_unit_setup": ("EXP por inimigo com o seu setup (×{m})", "EXP per enemy with your setup (×{m})"),
    "js.grind_unit_base": ("EXP base por inimigo", "Base EXP per enemy"),
    "js.grind_sum": ("Some os inimigos da batalha para ter o total.", "Add up the enemies in a battle to get the total."),
    "js.grind_no_areas": ("Nenhuma área com inimigos ainda.", "No areas with enemies yet."),
    "js.grind_first": ("A primeira abre no capítulo {c} ({x}).", "The first one opens in chapter {c} ({x})."),
    "js.grind_others": ("Mais {n} área(s) liberadas com menos EXP.", "{n} more unlocked area(s) with less EXP."),
    "js.grind_upcoming": ("Vem aí:", "Coming up:"),
    "js.grind_upcoming_item": ("{x} (cap. {c}, ~{exp} EXP base)", "{x} (ch. {c}, ~{exp} base EXP)"),
    "js.grind_tips": ("Dicas para este ponto", "Tips for this point"),
    "js.grind_src": ("EXP por inimigo e capítulos: {src}. Valores aproximados; o capítulo é quando o guia entra na área.",
                     "EXP per enemy and chapters: {src}. Approximate values; the chapter is when the guide first "
                     "enters the area."),
    "js.badge_pick": ("indicado pelo guia", "guide's pick"),
    "js.badge_source": ("Fonte: {x}", "Source: {x}"),
    "js.badge_new": ("abriu neste capítulo", "opened this chapter"),
    "js.badge_since": ("desde o cap. {c}", "since ch. {c}"),
    "js.spot_exp": ("média <strong>{avg}</strong> · máx. {max}", "avg <strong>{avg}</strong> · max {max}"),
    "js.use_in_opt": ("Usar no otimizador", "Use in optimizer"),
    "js.rare": ("Raro: {x}", "Rare: {x}"),
    "js.enemies": ("Inimigos ({n})", "Enemies ({n})"),
    # skills
    "js.saved_browser": ("Salvo neste navegador.", "Saved in this browser."),
    "js.side_auto": ("Automático (ATK x INT)", "Automatic (ATK vs INT)"),
    "js.hint_auto": ('Pelo stat maior no nível máximo: ATK usa "{a}", INT usa "{i}".',
                     'By the higher stat at max level: ATK uses "{a}", INT uses "{i}".'),
    "js.n_skills_1": ("1 skill na lista.", "1 skill in the list."),
    "js.n_skills_n": ("{n} skills na lista.", "{n} skills in the list."),
    "js.move_up": ("Subir {x}", "Move {x} up"),
    "js.move_down": ("Descer {x}", "Move {x} down"),
    "js.no_skills_yet": ("Nenhuma skill ainda.", "No skills yet."),
    "js.add_skill": ("Adicionar skill", "Add skill"),
    "js.combo_open": ("Mostrar opções", "Show options"),
    "js.combo_none": ("Nada encontrado", "No matches"),
    "js.num_dec": ("Diminuir", "Decrease"),
    "js.num_inc": ("Aumentar", "Increase"),
    "js.add_skill_to": ("Adicionar skill em {x}", "Add skill to {x}"),
    "js.name_saved": ("Nome salvo.", "Name saved."),
    "js.new_preset": ("Novo preset {n}", "New preset {n}"),
    "js.preset_created": ("Preset criado. Dê um nome e adicione as skills.", "Preset created. Give it a name and add skills."),
    "js.copy_of": ("{x} (cópia)", "{x} (copy)"),
    "js.preset_dup": ("Preset duplicado.", "Preset duplicated."),
    "js.confirm_del": ('Apagar o preset "{x}"?', 'Delete the preset "{x}"?'),
    "js.deleted_default": ('"{x}" apagado. Ele era o padrão para {s}, que voltou para "{y}".',
                           '"{x}" deleted. It was the default for {s}, which went back to "{y}".'),
    "js.deleted": ('"{x}" apagado.', '"{x}" deleted.'),
    "js.def_atk_saved": ("Padrão para ATK salvo.", "Default for ATK saved."),
    "js.def_int_saved": ("Padrão para INT salvo.", "Default for INT saved."),
    "js.confirm_reset": ("Voltar aos presets padrão? Os presets que você criou ou editou serão apagados.",
                         "Go back to the default presets? The presets you created or edited will be deleted."),
    "js.reset_done": ("Presets padrão restaurados.", "Default presets restored."),
    "js.reco_auto": ("(automático: {s} maior)", "(automatic: higher {s})"),
    "js.reco_drain_phys": (" · dreno físico", " · physical drain"),
    "js.reco_drain_mag": (" · dreno mágico", " · magic drain"),
    "js.learns_own": ("aprende sozinho no Nv {lv}", "learns it on its own at Lv {lv}"),
    "js.inherit_from": ("herdar de: {x}", "inherit from: {x}"),
    "js.nobody_teaches": ("nenhum Digimon ensina", "no Digimon teaches it"),
    "js.reco_stats_1": ("{stage} · no Nv {lv}: ATK {atk}, INT {int} · 1 signature, então sobram <b>{slots}</b> espaços de equipar.",
                        "{stage} · at Lv {lv}: ATK {atk}, INT {int} · 1 signature skill, so <b>{slots}</b> equip slots are left."),
    "js.reco_stats_n": ("{stage} · no Nv {lv}: ATK {atk}, INT {int} · {sig} signatures, então sobram <b>{slots}</b> espaços de equipar.",
                        "{stage} · at Lv {lv}: ATK {atk}, INT {int} · {sig} signature skills, so <b>{slots}</b> equip slots are left."),
    "js.equip_h": ("Equipar ({n})", "Equip ({n})"),
    "js.reserve_h": ("Reserva ({n})", "Reserve ({n})"),
    "js.reserve_p": ("Não cabem equipadas junto com as de cima. Dá para aprender e trocar quando precisar.",
                     "They don't fit equipped alongside the ones above. You can learn them and swap when needed."),
    "js.to_opt": ("Usar as {n} skills de equipar no otimizador", "Use the {n} equip skills in the optimizer"),
    "js.to_opt_all": ("Com as {n} (inclui reserva)", "With all {n} (includes reserve)"),
    # árvore
    "js.req_special": ("★ especial", "★ special"),
    "js.req_title": (" · requisitos: ", " · requirements: "),
    "js.not_shown": ("+{n} não mostrados", "+{n} not shown"),
    "js.col_from": ("De-digievolui para", "De-Digivolves to"),
    "js.col_back": ("{n} passos para trás", "{n} steps back"),
    "js.col_from_none": ("Nada: é o começo da linha.", "Nothing: this is the start of the line."),
    "js.col_center": ("Selecionado", "Selected"),
    "js.col_to": ("Digievolui para", "Digivolves to"),
    "js.col_fwd": ("{n} passos à frente", "{n} steps ahead"),
    "js.col_to_none": ("Nada: fim da linha.", "Nothing: end of the line."),
    "js.tree_doc_title": ("{x} · Árvore de evoluções", "{x} · Evolution tree"),
    "js.none_m": ("Nenhum.", "None."),
    "js.none_f": ("Nenhuma.", "None."),
    "js.f_stage": ("Estágio", "Stage"),
    "js.f_attr": ("Atributo", "Attribute"),
    "js.f_type": ("Tipo", "Type"),
    "js.f_maxlv": ("Nível máximo", "Max level"),
    "js.f_memory": ("Memória", "Memory"),
    "js.stats_h": ("Status", "Stats"),
    "js.stats_base": ("Base (Nv 1)", "Base (Lv 1)"),
    "js.stats_99": ("Nv 99", "Lv 99"),
    "js.stats_note": ("Só upando: sem personalidade, treino ou equipamento. A barra compara com o maior valor no Nv 99 entre todos os Digimon.",
                     "From leveling only: no personality, training or equipment. The bar compares with the highest Lv 99 value of any Digimon."),
    "js.use_target": ("Usar como alvo no otimizador", "Use as the optimizer target"),
    "js.to_evolve": ("Para digievoluir para {x}", "To Digivolve into {x}"),
    "js.no_reqs": ("Sem requisitos.", "No requirements."),
    "js.needs_special": ("Precisa de item, quest ou DNA, além dos números.",
                         "Also needs an item, a quest or DNA, besides the numbers."),
    "js.sp_title": ("★ Evolução especial", "★ Special Digivolution"),
    "js.sp_hm": ("Só depois de completar o Hacker's Memory.", "Only after finishing Hacker's Memory."),
    "js.sp_hm_line": ("Só existe depois do Hacker's Memory: a linha dele começa num Digimon de lá.",
                      "Only exists after Hacker's Memory: its line starts with a Digimon from there."),
    "js.sp_item": ("Precisa do item <b>{x}</b>, que vem do Hacker's Memory (cap. {n}).",
                   "Needs the <b>{x}</b> item, which comes from Hacker's Memory (ch. {n})."),
    "js.sp_dna": ("DNA: junte {a} e {b}, os dois com CAM 100%.", "DNA: merge {a} and {b}, both at 100% CAM."),
    "js.sp_mode": ("Mode Change a partir de {x}, sem requisitos.", "Mode Change from {x}, no requirements."),
    "js.sp_mode_partial": ("Vindo de {x} é Mode Change, sem requisitos. Dos outros, valem os números acima.",
                           "From {x} it's a Mode Change, no requirements. From the others, the numbers above apply."),
    "js.from_h": ("Vem de ({n})", "Comes from ({n})"),
    "js.to_h": ("Vai para ({n})", "Goes to ({n})"),
    "js.skills_h": ("Skills herdáveis ({n})", "Inheritable skills ({n})"),
    "js.needs_abi": (" (precisa de ABI)", " (needs ABI)"),
    "js.tree_loading": ("Carregando a árvore…", "Loading the tree…"),
    "js.tree_load_err": ("Erro ao carregar: {x}", "Error loading: {x}"),
    # tipo da skill (ícone ao lado do nome; aparece ao passar o mouse)
    "js.kind_neutral": ("Neutro", "Neutral"),
    "js.kind_fire": ("Fogo", "Fire"),
    "js.kind_water": ("Água", "Water"),
    "js.kind_plant": ("Planta", "Plant"),
    "js.kind_electric": ("Elétrico", "Electric"),
    "js.kind_earth": ("Terra", "Earth"),
    "js.kind_wind": ("Vento", "Wind"),
    "js.kind_light": ("Luz", "Light"),
    "js.kind_dark": ("Trevas", "Dark"),
    "js.kind_heal": ("Cura", "Heal"),
    "js.kind_buff": ("Buff (fortalece aliados)", "Buff (helps allies)"),
    "js.kind_debuff": ("Debuff (enfraquece inimigos)", "Debuff (weakens foes)"),
    "js.tree_pick": ("Escolha um Digimon acima, ou comece por um destes:", "Pick a Digimon above, or start with one of these:"),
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
    <a class="brand" href="{_url("home", lang)}"{brand_cur}><span class="logo" aria-hidden="true"></span>Digimon Build Optimizer</a>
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
