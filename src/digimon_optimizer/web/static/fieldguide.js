// Página "Field Guide": lê o save do Cyber Sleuth CE (PC) no navegador e mostra o jeito mais fácil de conseguir
// cada Digimon que falta. O arquivo não sai do navegador: só as listas de ids vão para /api/<jogo>/field-guide.
// Formato do save e criptografia: games/cyber_sleuth_ce/save.py (mesma leitura em Python, usada nos testes).
(() => {
  const GAME = "cyber_sleuth_ce";
  const $ = (id) => document.getElementById(id);
  const R = I18N.routes;
  const fmt = (n) => n.toLocaleString(I18N.locale);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const icon = (id, cls = "dicon") => `<img class="${cls}" src="/static/img/digimon/${encodeURIComponent(id)}.webp" alt="" loading="lazy" decoding="async">`;
  const STAGE_NAMES = { baby: "Baby", in_training: "In-Training", rookie: "Rookie", champion: "Champion",
    ultimate: "Ultimate", mega: "Mega", ultra: "Ultra", armor: "Armor" };
  const ATTR = { vaccine: "Vaccine", data: "Data", virus: "Virus", free: "Free", variable: "Variable", none: "—" };
  const cap = (x) => (x ? x[0].toUpperCase() + x.slice(1) : "");
  const KEY = `dbo:fieldguide:${GAME}`;
  const FORMAT = 3;  // sobe quando o que se guarda do save muda (2: lista dos só vistos; 3: os dois jogos, time e fazenda)
  const SIDE = "dbo:fg-side";  // jogo escolhido: "cs" (Cyber Sleuth) ou "hm" (Hacker's Memory)
  const narrow = matchMedia("(max-width: 760px)");
  const HM = "dbo:hackers_memory";  // mesma opção do otimizador

  // ---------- save: decifrar e ler ----------
  const SIZE = 843568, FIELD_GUIDE = 0x9cc, SCAN = 0xb010, DIGIMON = 0xb650, HM_SHIFT = 0x61790;
  // onde o jogador guarda Digimon: [início, vagas, tamanho da vaga, posição da espécie] (time, banco, DigiFarm)
  const HOLDERS = [[0x3ca9c, 11, 0x240, 0x10], [DIGIMON, 300, 0x240, 0x10], [0x35954, 50, 0x244, 0x14]];
  const P = 0x7fff7fff, M32 = 4294967296;

  function saveKey() {
    // chave dos saves de jogo: "@Lilimon" (u64 little-endian) xor a constante do jogo
    let dyn = 0n;
    for (const [i, ch] of [..."@Lilimon"].entries()) dyn |= BigInt(ch.charCodeAt(0)) << BigInt(8 * i);
    const val = dyn ^ 0x1415926535897932n;
    const key = [0x08, 0x30, 0x18, 0x00, 0x10, 0x03, 0x28, 0x15, 0x20, 0x2f, 0x38].map((s) => Number((val >> BigInt(s)) & 0xffn));
    return { key, rp: Number(val % 0x7fedn), init: Number(val % 0xcff7n) };
  }

  function decrypt(bytes) {
    const buf = new Uint8Array(bytes);
    const { key, rp: rp0, init: init0 } = saveKey();
    let rp = rp0;
    for (let off = 0; off < buf.length; off += 16) {  // 1) rotação de bits em blocos de 16 bytes
      const n = (rp % 7) + 1;
      let s = 0;
      for (let i = off, end = Math.min(off + 16, buf.length); i < end; i++) {
        const v = ((buf[i] >> n) | (buf[i] << (8 - n))) & 0xff;
        buf[i] = v;
        s += v;
      }
      rp = ((rp * 0x10dcd + 1 + (s % 571) * 2) % M32) % P;
    }
    let init = init0, cs = 0;
    for (let i = 0; i < buf.length; i++) {  // 2) XOR com a chave, um gerador e a soma do que já saiu
      let v = (buf[i] - Math.floor(cs / 191) * 65 - cs) & 0xff;
      v ^= key[i % 11] ^ (init & 0xff);
      buf[i] = v;
      cs = (cs + v) % M32;
      init = ((init * 0x10dcd + 0x0d) % M32) % P;
    }
    return buf;
  }

  function parse(buf) {
    const dv = new DataView(buf.buffer);
    if (dv.getUint32(FIELD_GUIDE, true) !== 2) throw new Error("data");
    const obtained = [], seen = [];
    for (let o = FIELD_GUIDE; o < SCAN; o += 8) {  // Field Guide: um só para os dois jogos
      const id = dv.getUint32(o, true);
      if (!id) break;
      const st = dv.getUint32(o + 4, true);
      if (st & 2) obtained.push(id);
      else if (st & 1) seen.push(id);
    }
    const side = (shift) => {  // scan e Digimon de um jogo (Hacker's Memory = Cyber Sleuth + HM_SHIFT)
      const scan = {}, owned = [];
      for (let o = SCAN + shift; o < DIGIMON + shift; o += 4) {
        const id = dv.getUint16(o, true);
        if (!id) break;
        scan[id] = dv.getUint16(o + 2, true);
      }
      for (const [start, slots, size, sp] of HOLDERS) {
        for (let k = 0; k < slots; k++) {
          const o = start + shift + k * size;
          if (buf[o] & 1) owned.push(dv.getUint16(o + sp, true));  // bit 0 desligado = vaga liberada
        }
      }
      return { scan, owned };
    };
    const cs = side(0), hm = side(HM_SHIFT);
    if (!obtained.length || !cs.owned.length) throw new Error("data");
    return { obtained, seen, cs, hm };
  }

  // ---------- carregar ----------
  const msg = (text, bad = false) => { $("fg-msg").textContent = text; $("fg-msg").classList.toggle("bad", bad); };

  async function readFile(file) {
    if (!file) return;
    if (file.size !== SIZE) { msg(t("fg_bad_size"), true); return; }
    msg(t("fg_reading"));
    let data;
    try {
      data = parse(decrypt(await file.arrayBuffer()));
    } catch {
      msg(t("fg_bad_data"), true);
      return;
    }
    const saved = { ...data, name: file.name, when: Date.now(), format: FORMAT };
    try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch { /* sem armazenamento: só não lembra */ }
    await run(saved);
  }

  let current = null, result = null, side = "cs";
  try { side = localStorage.getItem(SIDE) === "hm" ? "hm" : "cs"; } catch { /* sem armazenamento */ }
  // o jogo já começou neste save? (tem Digimon ou scan)
  const started = (s) => !!s && (s.owned.length > 0 || Object.values(s.scan).some((v) => v > 0));
  const mine = () => current[side];  // scan e Digimon do jogo escolhido

  async function run(saved) {
    current = saved;
    if (side === "hm" && !started(saved.hm)) side = "cs";
    const me = mine();
    const hm = side === "hm" || $("fg-hm").checked;  // jogando o Hacker's Memory, os Digimon dele já existem
    let r;
    try {
      r = await fetch(`/api/${GAME}/field-guide?lang=${I18N.lang}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ obtained: saved.obtained, seen: saved.seen || [], scan: me.scan, owned: me.owned, hackers_memory: hm }),
      });
    } catch { r = null; }
    if (!r || !r.ok) { msg(t("fg_load_err"), true); return; }
    result = await r.json();
    const when = new Date(saved.when).toLocaleString(I18N.locale, { dateStyle: "short", timeStyle: "short" });
    msg(t("fg_from", { name: saved.name, when }));
    render();
  }

  // ---------- mostrar ----------
  const GROUPS = ["convert", "path", "armor", "special", "hm", "scan"];
  let filter = "";

  function stage(st) { return `<span class="fg-stage">${STAGE_NAMES[st] || st}</span>`; }

  function chain(m, names) {
    const parts = [`<span class="fg-node" title="${esc(names[m.origin])}">${icon(m.origin)}</span>`];
    for (const s of m.steps) {
      const tip = s.evolve ? t("fg_evolve_at", { x: s.level }) : t("fg_devolve");
      parts.push(`<span class="fg-arrow ${s.evolve ? "up" : "down"}" title="${esc(tip)}">${s.evolve ? "↑" : "↓"}${s.evolve ? `<small>${s.level}</small>` : ""}</span>`);
      parts.push(`<span class="fg-node${s.to === m.id ? " fg-target" : ""}" title="${esc(names[s.to])}">${icon(s.to)}</span>`);
    }
    return `<div class="fg-chain">${parts.join("")}</div>`;
  }

  function special(m, names) {
    return (m.special || []).map((x) => {
      if (x.kind === "dna" && x.with.length >= 2) return t("fg_dna", { a: esc(names[x.with[0]] || "?"), b: esc(names[x.with[1]] || "?") });
      if (x.kind === "item") return t("fg_item", { x: esc(x.item) });
      return "";
    }).filter(Boolean).join(" · ");
  }

  // Armor: Digi-Egg (onde achar depende do jogo escolhido), Digimon de origem e requisitos
  const EGG_KEY = { "Digi-Egg of Courage": "courage", "Digi-Egg of Miracles": "miracles", "Digi-Egg of Destiny": "destiny" };
  const REQ_NAMES = { level: "Lv.", atk: "ATK", def: "DEF", int: "INT", spd: "SPD", abi: "ABI", cam: "CAM" };
  function armor(m, names) {
    const src = m.sources.map((s) => `<span class="fg-node${s.owned ? " fg-target" : ""}" title="${esc(names[s.id])}${s.owned ? ` (${esc(t("fg_you_have"))})` : ""}">${icon(s.id)}</span>`).join(`<span class="fg-arrow">/</span>`);
    const egg = `<span class="fg-req" title="${esc(t(`fg_egg_${EGG_KEY[m.egg]}_${side}`))}">${esc(m.egg)}</span>`;
    const reqs = Object.entries(m.req).map(([k, v]) => `<span class="fg-req">${REQ_NAMES[k]} ${v}</span>`).join("");
    return { src, egg, reqs, where: t(`fg_egg_${EGG_KEY[m.egg]}_${side}`),
      from: m.sources.map((s) => esc(names[s.id]) + (s.owned ? ` (${t("fg_you_have")})` : "")).join(t("fg_or")) };
  }

  function row(m, names) {
    const tree = `${R.tree}#${encodeURIComponent(m.name)}`;
    let meta = [], extra = "", links = `<a href="${tree}">${t("fg_tree")}</a>`;
    if (m.how === "path") {
      meta.push(m.exp ? t("fg_exp", { x: fmt(m.exp) }) : t("fg_no_exp"));
      meta.push(t("fg_from_owned", { x: esc(names[m.origin]) }));
      const req = [];
      if (m.abi) req.push(`<span class="fg-req">ABI ${m.abi}</span>`);
      if (m.cam) req.push(`<span class="fg-req">CAM ${m.cam}</span>`);
      if (m.training) req.push(`<span class="fg-req fg-warn">${t("fg_training")}</span>`);
      if (m.also.length) req.push(`<span class="fg-req fg-good" title="${esc(m.also.map((x) => names[x]).join(", "))}">${m.also.length === 1 ? t("fg_also1") : t("fg_also", { n: m.also.length })}</span>`);
      extra = chain(m, names) + (req.length ? `<div class="fg-reqs">${req.join("")}</div>` : "");
      if (m.exp) links = `<a href="${R.optimizer}?${new URLSearchParams({ alvo: m.name, de: names[m.origin] })}">${t("fg_exact")}</a> · ${links}`;
    } else if (m.how === "armor") {
      const a = armor(m, names);
      meta.push(t("fg_armor_from", { x: a.from }));
      extra = `<div class="fg-chain">${a.src}<span class="fg-arrow up">↑</span>${a.egg}</div><div class="fg-reqs">${a.reqs}</div>
        <div class="fg-reqs fg-where">${t("fg_egg_where")} ${esc(a.where)}</div>`;
      links = `<a href="${R.tree}#${encodeURIComponent(names[m.sources[0].id])}">${t("fg_tree_of", { x: esc(names[m.sources[0].id]) })}</a>`;
    } else if (m.how === "special") {
      const sp = special(m, names);
      if (sp) meta.push(sp);
    }
    if (m.scan && m.how !== "path") meta.push(t("fg_scan", { x: m.scan }));
    else if (m.scan) meta.push(`<span class="muted">${t("fg_scan", { x: m.scan })}</span>`);
    return `<li class="fg-row" id="fg-row-${m.id}" data-name="${esc(m.name.toLowerCase())}">
      <div class="fg-who">${icon(m.id, "dicon dicon-lg")}<div><b>${esc(m.name)}</b> ${stage(m.stage)}<div class="fg-meta">${meta.join(" · ")}</div></div></div>
      ${extra}<div class="fg-links">${links}</div></li>`;
  }

  const VIEWS = ["have", "now", "got", "conv", "devo", "seen", "miss"];  // filtros: todos, com ele agora, registrados, digiconverter já,
  // só devolver, só vistos, nunca vistos
  let tab = "collection", show = "have", picked = null;
  try { tab = sessionStorage.getItem("dbo:fg-tab") || tab; } catch { /* sem armazenamento */ }
  const no3 = (n) => String(n).padStart(3, "0");

  // estado de cada entrada: "now" (está com ele agora), "got" (registrada), "conv" (falta, mas dá para digiconverter já),
  // "devo" (vista e sai só devolvendo um Digimon que ele tem, 0 batalhas), "seen" (só vista) ou "miss"
  function states() {
    const missing = new Map(result.missing.map((m) => [m.id, m]));
    const count = {};
    for (const id of mine().owned) count[id] = (count[id] || 0) + 1;
    const kind = (e) => (count[e.id] ? "now" : !missing.has(e.id) ? "got" : missing.get(e.id).how === "convert" ? "conv" : e.seen && devolveOnly(missing.get(e.id)) ? "devo" : e.seen ? "seen" : "miss");
    return { missing, count, kind };
  }

  const EYE = `<svg viewBox="0 0 24 24" width="12" height="12" aria-hidden="true"><path fill="currentColor" d="M12 5C6.5 5 2.7 9.3 1.5 12c1.2 2.7 5 7 10.5 7s9.3-4.3 10.5-7C21.3 9.3 17.5 5 12 5zm0 11.5a4.5 4.5 0 1 1 0-9 4.5 4.5 0 0 1 0 9zm0-2.3a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4z"/></svg>`;

  // caminho só de devoluções: não pede EXP nem batalha
  const devolveOnly = (m) => m.how === "path" && m.steps.every((s) => !s.evolve);

  function tile(e, st) {
    const k = st.kind(e), n = st.count[e.id] || 0;
    return `<li class="dex-tile ${k}" data-name="${esc(e.name.toLowerCase())}" data-kind="${k}">
      <button type="button" data-id="${esc(e.id)}" aria-label="No. ${no3(e.no)} ${esc(e.name)}">
        <span class="dex-no">No.${no3(e.no)}</span>${k === "miss" ? `<span class="dex-ico dex-q" aria-hidden="true">?</span>` : icon(e.id, "dex-ico")}${k === "devo" ? `<span class="dex-devo" title="${esc(t("fg_tile_devo_l"))}">▼</span>` : ""}${k === "seen" ? `<span class="dex-eye" title="${esc(t("fg_tile_seen"))}">${EYE}</span>` : ""}${n > 1 ? `<span class="dex-x">×${n}</span>` : n ? `<span class="dex-x">●</span>` : ""}
        <span class="dex-name">${esc(e.name)}</span></button></li>`;
  }

  function collection(st) {
    const tally = { now: 0, got: 0, conv: 0, devo: 0, seen: 0, miss: 0 };
    for (const e of result.species) tally[st.kind(e)]++;
    const chips = VIEWS.map((v) => {
      const n = v === "have" ? result.species.length : v === "got" ? tally.got + tally.now : tally[v];
      return `<button type="button" class="dex-view${v === show ? " on" : ""}" data-view="${v}" aria-pressed="${v === show}">${t(`fg_v_${v}`)} <b>${fmt(n)}</b></button>`;
    }).join("");
    let grid = "", last = "";
    for (const e of result.species) {
      if (e.stage !== last) { grid += `<li class="dex-sep" data-stage="${e.stage}">${STAGE_NAMES[e.stage] || e.stage}</li>`; last = e.stage; }
      grid += tile(e, st);
    }
    return `<section class="dex">
      <header class="dex-head"><span class="dex-title">FIELD GUIDE</span><span class="dex-total"><b>${fmt(result.obtained)}</b>/${fmt(result.total)}</span></header>
      <div class="dex-views" role="group" aria-label="${esc(t("fg_v_label"))}">${chips}</div>
      <p class="dex-legend"><span class="dex-dot now"></span>${t("fg_tile_now_l")} <span class="dex-dot got"></span>${t("fg_tile_got")} <span class="dex-dot conv"></span>${t("fg_tile_conv")} <span class="dex-dot devo"></span>${t("fg_tile_devo_l")} <span class="dex-dot seen"></span>${t("fg_tile_seen")} <span class="dex-dot miss"></span>${t("fg_tile_miss")}</p>
      <div class="dex-body">
        <ul class="dex-grid">${grid}</ul>
        <aside class="dex-card" id="dex-card" aria-live="polite"></aside>
      </div>
      <p class="dex-empty" hidden>${t("fg_none")}</p>
    </section>`;
  }

  // ficha da entrada escolhida, como a tela de descrição do Field Guide do jogo
  function card(id) {
    const st = states();
    const e = result.species.find((x) => x.id === id) || result.species[0];
    picked = e.id;
    document.querySelectorAll(".dex-tile button").forEach((b) => b.classList.toggle("on", b.dataset.id === e.id));
    const k = st.kind(e), m = st.missing.get(e.id), n = st.count[e.id] || 0;
    const status = { now: t("fg_tile_now", { n }), got: t("fg_tile_got"), conv: t("fg_tile_conv"), devo: m && m.origin ? t("fg_tile_devo", { x: esc(result.names[m.origin]) }) : "", seen: t("fg_tile_seen"), miss: t("fg_tile_miss") }[k];
    const facts = [[t("fg_f_stage"), STAGE_NAMES[e.stage] || e.stage]];
    if (e.attribute) facts.push([t("fg_f_attr"), cap(e.attribute)]);
    if (e.type) facts.push([t("fg_f_type"), ATTR[e.type] || cap(e.type)]);
    let how = "";
    if (m) {
      const label = t(`fg_g_${m.how}`);
      let line = "";
      if (m.how === "convert") line = t("fg_scan", { x: m.scan });
      else if (m.how === "path") line = `${m.exp ? t("fg_exp", { x: fmt(m.exp) }) : t("fg_no_exp")} · ${t("fg_from_owned", { x: esc(result.names[m.origin]) })}${chain(m, result.names)}`;
      else if (m.how === "special") line = special(m, result.names);
      else if (m.how === "armor") { const a = armor(m, result.names); line = `${esc(m.egg)} · ${t("fg_armor_from", { x: a.from })}<div class="fg-chain">${a.src}<span class="fg-arrow up">↑</span></div>`; }
      else if (m.how === "scan" && m.scan) line = t("fg_scan", { x: m.scan });
      how = `<div class="dex-how"><b>${label}</b>${line ? `<div>${line}</div>` : ""}<button type="button" class="link" data-goto="${esc(e.id)}">${t("fg_see_how")}</button></div>`;
    }
    const tree = e.stage === "armor" ? "" : `<a href="${R.tree}#${encodeURIComponent(e.name)}">${t("fg_tree")}</a>`;
    $("dex-card").innerHTML = `
      <div class="dex-card-top"><div class="dex-frame ${k}">${k === "miss" ? `<span class="dex-big dex-q" aria-hidden="true">?</span>` : icon(e.id, "dex-big")}</div>
        <div><div class="dex-no">No.${no3(e.no)}</div><h3>${esc(e.name)}</h3><div class="dex-status ${k}">${status}</div></div></div>
      <dl class="dex-facts">${facts.map(([a, b]) => `<dt>${a}</dt><dd>${esc(b)}</dd>`).join("")}</dl>
      ${how}<div class="dex-links">${tree}</div>`;
    const g = $("dex-card").querySelector("[data-goto]");
    if (g) g.addEventListener("click", () => goHow(g.dataset.goto));
  }

  function goHow(id) {
    setTab("howto");
    const li = $(`fg-row-${id}`);
    if (!li) return;
    li.hidden = false;
    li.scrollIntoView({ block: "center" });
    li.classList.add("flash");
    setTimeout(() => li.classList.remove("flash"), 2000);
  }

  function howto(by) {
    if (!result.missing.length) return `<section class="card"><p>${t("fg_done")}</p></section>`;
    let h = `<nav class="fg-jump">${GROUPS.filter((g) => by[g].length).map((g) => `<a href="#fg-${g}">${t(`fg_g_${g}`)} <b>${by[g].length}</b></a>`).join("")}</nav>`;
    for (const g of GROUPS) {
      if (!by[g].length) continue;
      h += `<section class="card fg-group" id="fg-${g}">
        <h2>${t(`fg_g_${g}`)} <span class="fg-n">${by[g].length}</span></h2>
        <p class="muted">${t(`fg_g_${g}_sub`)}</p>
        <ul class="fg-list">${by[g].map((m) => row(m, result.names)).join("")}</ul>
        <p class="muted fg-empty" hidden>${t("fg_none")}</p>
      </section>`;
    }
    return h;
  }

  function render() {
    const r = result;
    const pct = r.total ? Math.round((100 * r.obtained) / r.total) : 0;
    const by = Object.fromEntries(GROUPS.map((g) => [g, r.missing.filter((m) => m.how === g)]));
    const st = states();
    const hmOk = started(current.hm);
    const gameBtn = (id, label) => `<button type="button" class="fg-game-btn" data-side="${id}" aria-pressed="${side === id}"${id === "hm" && !hmOk ? ` disabled title="${esc(t("fg_hm_empty"))}"` : ""}>${label}</button>`;
    const tabBtn = (id, label) => `<button type="button" role="tab" class="fg-tab" id="fg-tab-${id}" data-tab="${id}" aria-selected="${tab === id}" aria-controls="fg-pane-${id}">${label}</button>`;
    $("fg-out").innerHTML = `<section class="card fg-sum">
      <div class="fg-count"><b>${fmt(r.obtained)}</b><span>/ ${fmt(r.total)}</span></div>
      <div class="fg-bar" role="progressbar" aria-valuemin="0" aria-valuemax="${r.total}" aria-valuenow="${r.obtained}" aria-label="${esc(t("fg_progress", { n: r.obtained, total: r.total }))}"><i style="width:${pct}%"></i></div>
      <p class="muted">${t("fg_progress", { n: fmt(r.obtained), total: fmt(r.total) })} · ${t("fg_missing", { n: r.missing.length })} · ${t("fg_owned", { n: mine().owned.length })}</p>
      <button type="button" class="link fg-change" id="fg-change">${t("fg_change")}</button>
      <div class="fg-game" role="group" aria-label="${esc(t("fg_game"))}">${gameBtn("cs", "Cyber Sleuth")}${gameBtn("hm", "Hacker's Memory")}</div>
      ${side === "hm" ? `<p class="muted fg-game-note">${t("fg_hm_note")}</p>` : ""}
    </section>
    <div class="fg-tabbar">
      <div class="fg-tabs" role="tablist">${tabBtn("collection", t("fg_tab_collection"))}${tabBtn("howto", `${t("fg_tab_howto")} <span class="fg-n">${r.missing.length}</span>`)}</div>
      <label class="fg-filter"><span class="sr-only">${t("fg_filter")}</span><input id="fg-filter" autocomplete="off" placeholder="${esc(t("fg_filter"))}" value="${esc(filter)}"></label>
    </div>
    <div id="fg-pane-collection" role="tabpanel" aria-labelledby="fg-tab-collection"${tab === "collection" ? "" : " hidden"}>${collection(st)}</div>
    <div id="fg-pane-howto" role="tabpanel" aria-labelledby="fg-tab-howto"${tab === "howto" ? "" : " hidden"}>${howto(by)}</div>`;
    $("fg-load").hidden = true;
    document.querySelectorAll(".fg-game-btn").forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.side === side) return;
      side = b.dataset.side;
      try { localStorage.setItem(SIDE, side); } catch { /* sem armazenamento */ }
      run(current);
    }));
    $("fg-change").addEventListener("click", () => { $("fg-load").hidden = false; $("fg-load").scrollIntoView({ block: "start" }); });
    document.querySelectorAll(".fg-tab").forEach((b) => b.addEventListener("click", () => setTab(b.dataset.tab)));
    document.querySelectorAll(".dex-view").forEach((b) => b.addEventListener("click", () => {
      show = b.dataset.view;
      document.querySelectorAll(".dex-view").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); });
      applyFilter();
    }));
    document.querySelectorAll(".dex-tile button").forEach((b) => b.addEventListener("click", () => {
      card(b.dataset.id);
      if (narrow.matches) $("dex-card").scrollIntoView({ block: "nearest" });
    }));
    card(picked && result.species.some((e) => e.id === picked) ? picked : (result.missing[0] || result.species[0]).id);
    $("fg-filter").addEventListener("input", (e) => { filter = e.target.value; applyFilter(); });
    applyFilter();
  }

  function setTab(id) {
    tab = id;
    try { sessionStorage.setItem("dbo:fg-tab", id); } catch { /* sem armazenamento */ }
    document.querySelectorAll(".fg-tab").forEach((b) => b.setAttribute("aria-selected", b.dataset.tab === id));
    $("fg-pane-collection").hidden = id !== "collection";
    $("fg-pane-howto").hidden = id !== "howto";
  }

  function applyFilter() {
    const q = filter.trim().toLowerCase();
    document.querySelectorAll(".fg-group").forEach((sec) => {
      let shown = 0;
      sec.querySelectorAll(".fg-row").forEach((li) => { li.hidden = !!q && !li.dataset.name.includes(q); if (!li.hidden) shown++; });
      sec.querySelector(".fg-empty").hidden = shown > 0;
    });
    let total = 0, sep = null, inStage = 0;
    const closeStage = () => { if (sep) sep.hidden = !inStage; };
    document.querySelectorAll(".dex-grid > li").forEach((li) => {
      if (li.classList.contains("dex-sep")) { closeStage(); sep = li; inStage = 0; return; }
      const k = li.dataset.kind;
      const okView = show === "have" || k === show || (show === "got" && k === "now");
      li.hidden = !okView || (!!q && !li.dataset.name.includes(q));
      if (!li.hidden) { inStage++; total++; }
    });
    closeStage();
    const empty = document.querySelector(".dex-empty");
    if (empty) empty.hidden = total > 0;
  }

  // ---------- eventos ----------
  $("fg-file").addEventListener("change", (e) => readFile(e.target.files[0]));
  const drop = $("fg-drop");
  drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("over"); readFile(e.dataTransfer.files[0]); });
  $("fg-copy").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText($("fg-dir").textContent); $("fg-copy").textContent = "✓"; } catch { /* sem permissão */ }
    setTimeout(() => { $("fg-copy").textContent = t("fg_copy"); }, 1500);
  });
  try { $("fg-hm").checked = localStorage.getItem(HM) === "1"; } catch { /* sem armazenamento */ }
  $("fg-hm").addEventListener("change", () => {
    try { localStorage.setItem(HM, $("fg-hm").checked ? "1" : "0"); } catch { /* sem armazenamento */ }
    if (current) run(current);
  });
  // volta à página: mostra o último save lido (os dados ficam só neste navegador)
  try {
    const saved = JSON.parse(localStorage.getItem(KEY));
    if (saved && saved.obtained) {
      if (saved.format === FORMAT) run(saved);
      else msg(t("fg_reread", { name: saved.name }));  // guardado por versão antiga: falta informação, pede o save de novo
    }
  } catch { /* nada salvo */ }
})();
