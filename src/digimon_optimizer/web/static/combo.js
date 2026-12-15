// Campos do site: combobox com busca para os <input list="..."> e botões − e + nos números.
// O <datalist> nativo quase não funciona no celular (Android/iOS mostram pouco ou nada),
// então cada input com list= vira um combobox próprio (padrão ARIA 1.2), lendo as opções do
// próprio <datalist>. Opções com data-id ganham o ícone do Digimon (static/img/digimon/<id>.webp);
// opções com data-icon usam essa imagem (ícone do tipo da skill).
(function () {
  const ICON = (id) => `/static/img/digimon/${encodeURIComponent(id)}.webp`;
  const tr = (k, p, fb) => { const s = window.t ? t(k, p) : k; return s === k ? fb : s; };
  const norm = (s) => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "");
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  let seq = 0;
  const lists = new Map(); // id do datalist -> { items, observers }

  function readList(id) {
    let l = lists.get(id);
    if (!l) {
      l = { items: [], combos: new Set() };
      lists.set(id, l);
      const dl = document.getElementById(id);
      if (dl) {
        const load = () => {
          // nomes repetidos (as 5 Agumon de DLC) viram uma opção só: o servidor usa a primeira mesmo
          l.byKey = new Map();
          for (const o of dl.options) {
            const it = { value: o.value, id: o.dataset.id || "", icon: o.dataset.icon || "", meta: o.dataset.meta || "", key: norm(o.value) };
            if (!l.byKey.has(it.key)) l.byKey.set(it.key, it);
          }
          l.items = [...l.byKey.values()];
          l.combos.forEach((c) => c.refresh());
        };
        new MutationObserver(load).observe(dl, { childList: true, subtree: true });
        load();
      }
    }
    return l;
  }

  function enhance(input) {
    const listId = input.getAttribute("list");
    if (!listId || input.dataset.combo) return;
    input.dataset.combo = "1";
    input.removeAttribute("list");
    const src = readList(listId);
    const n = ++seq, lbId = `combo-lb-${n}`;
    const icons = src.items.some((it) => it.id || it.icon) || listId === "species-list" || listId === "skill-list";
    const pict = (it) => it.icon || (it.id ? ICON(it.id) : "");

    const wrap = document.createElement("span");
    wrap.className = "combo" + (icons ? " combo-icons" : "") + (listId === "skill-list" ? " combo-skill" : "");
    input.parentNode.insertBefore(wrap, input);
    wrap.appendChild(input);
    const pic = document.createElement("img");
    pic.className = "combo-pic"; pic.alt = ""; pic.hidden = true; pic.decoding = "async";
    if (icons) wrap.insertBefore(pic, input);
    const toggle = document.createElement("button");
    toggle.type = "button"; toggle.className = "combo-toggle"; toggle.tabIndex = -1;
    toggle.setAttribute("aria-label", tr("combo_open", {}, I18N?.lang === "pt" ? "Mostrar opções" : "Show options"));
    toggle.innerHTML = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 8l5 5 5-5"/></svg>';
    wrap.appendChild(toggle);
    const lb = document.createElement("ul");
    lb.id = lbId; lb.className = "combo-list"; lb.setAttribute("role", "listbox"); lb.hidden = true;
    if (input.labels?.[0]) { input.labels[0].id ||= `combo-lbl-${n}`; lb.setAttribute("aria-labelledby", input.labels[0].id); }
    else if (input.getAttribute("aria-label")) lb.setAttribute("aria-label", input.getAttribute("aria-label"));
    wrap.appendChild(lb);

    input.setAttribute("role", "combobox");
    input.setAttribute("aria-autocomplete", "list");
    input.setAttribute("aria-expanded", "false");
    input.setAttribute("aria-controls", lbId);
    input.autocomplete = "off"; input.spellcheck = false;
    input.setAttribute("autocapitalize", "off"); input.setAttribute("autocorrect", "off");

    let shown = [], active = -1, open = false, showAll = false;

    function filter() {
      const q = norm(input.value);
      if (!q || showAll) return src.items;
      const starts = [], has = [];
      for (const it of src.items) {
        const i = it.key.indexOf(q);
        if (i === 0) starts.push(it); else if (i > 0) has.push(it);
      }
      return starts.concat(has);
    }
    function render() {
      const all = filter();
      shown = all;
      const q = showAll ? "" : norm(input.value);
      lb.innerHTML = shown.map((it, i) => `<li role="option" id="${lbId}-${i}" data-i="${i}" aria-selected="false"${it.key === q ? ' class="is-cur"' : ""}>`
        + (icons ? `<img src="${pict(it)}" alt="" loading="lazy" decoding="async" width="36" height="36"${pict(it) ? "" : " hidden"}>` : "")
        + `<span class="combo-name">${esc(it.value)}</span>${it.meta ? `<span class="combo-meta">${esc(it.meta)}</span>` : ""}</li>`).join("")
        + (!all.length ? `<li class="combo-empty" aria-hidden="true">${esc(tr("combo_none", {}, I18N?.lang === "pt" ? "Nada encontrado" : "No matches"))}</li>` : "");
      setActive(shown.length && !showAll && q ? 0 : -1, false);
    }
    function setActive(i, scroll = true) {
      lb.querySelector('[aria-selected="true"]')?.setAttribute("aria-selected", "false");
      active = i;
      if (i < 0) { input.removeAttribute("aria-activedescendant"); return; }
      const el = lb.children[i];
      el.setAttribute("aria-selected", "true");
      input.setAttribute("aria-activedescendant", el.id);
      if (scroll) el.scrollIntoView({ block: "nearest" });
    }
    function show(all = false) {
      showAll = all;
      render();
      if (!open) {
        open = true; lb.hidden = false; wrap.classList.add("open");
        input.setAttribute("aria-expanded", "true");
        // abre para cima se não couber embaixo (teclado do celular ocupa a parte de baixo)
        const r = input.getBoundingClientRect(), vh = window.visualViewport?.height || innerHeight;
        wrap.classList.toggle("up", vh - r.bottom < 220 && r.top > vh - r.bottom);
      }
      if (all) { const cur = shown.findIndex((it) => it.key === norm(input.value)); if (cur >= 0) setActive(cur); }
    }
    function hide() {
      if (!open) return;
      open = false; lb.hidden = true; wrap.classList.remove("open", "up");
      input.setAttribute("aria-expanded", "false"); setActive(-1);
    }
    function pick(i) {
      const it = shown[i]; if (!it) return;
      input.value = it.value;
      hide(); syncPic();
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.dispatchEvent(new Event("change", { bubbles: true }));
    }
    function syncPic() {
      if (!icons) return;
      const it = src.byKey?.get(norm(input.value));
      const u = it ? pict(it) : "";
      pic.hidden = !u;
      wrap.classList.toggle("has-pic", !pic.hidden);
      if (u && pic.dataset.src !== u) { pic.dataset.src = u; pic.src = u; }
    }

    input.addEventListener("input", (e) => { syncPic(); if (e.isTrusted) show(false); });
    input.addEventListener("focus", () => syncPic());
    input.addEventListener("click", () => { if (!open) show(!!input.value); });
    input.addEventListener("blur", () => setTimeout(() => { if (!wrap.contains(document.activeElement)) hide(); }, 120));
    toggle.addEventListener("pointerdown", (e) => e.preventDefault());
    toggle.addEventListener("click", () => { if (open) hide(); else { input.focus(); show(true); } });
    lb.addEventListener("pointerdown", (e) => e.preventDefault()); // mantém o foco no input
    lb.addEventListener("click", (e) => { e.preventDefault(); const li = e.target.closest("li[role=option]"); if (li) pick(+li.dataset.i); });
    lb.addEventListener("pointermove", (e) => {
      if (e.pointerType !== "mouse") return;
      const li = e.target.closest("li[role=option]"); if (li && +li.dataset.i !== active) setActive(+li.dataset.i, false);
    });
    // fase de captura no document: roda antes dos handlers de Enter das páginas (ex. adicionar skill),
    // que assim já recebem o valor escolhido
    document.addEventListener("keydown", (e) => {
      if (e.target !== input) return;
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (!open) { show(e.altKey || !input.value ? true : false); if (!e.altKey) setActive(e.key === "ArrowDown" ? 0 : shown.length - 1); return; }
        if (e.altKey && e.key === "ArrowUp") { hide(); return; }
        const d = e.key === "ArrowDown" ? 1 : -1;
        setActive(shown.length ? (active + d + shown.length + (active < 0 && d < 0 ? 1 : 0)) % shown.length : -1);
      } else if (e.key === "Enter" && open) {
        if (active >= 0) pick(active); else hide();
      } else if (e.key === "Escape" && open) {
        e.preventDefault(); e.stopPropagation(); hide();
      } else if (e.key === "Tab" && open) hide();
    }, true);
    document.addEventListener("pointerdown", (e) => { if (open && !wrap.contains(e.target)) hide(); });

    const c = { refresh() { syncPic(); if (open) render(); } };
    src.combos.add(c);
    // valor preenchido por código (builds salvas, ?alvo=...): o setter não dispara evento
    const desc = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
    Object.defineProperty(input, "value", {
      configurable: true, get() { return desc.get.call(this); },
      set(v) { desc.set.call(this, v); syncPic(); },
    });
    syncPic();
  }

  // campos de número com max= (ABI, CAM, PlatinumNumemon...) ganham botões − e +
  const SVG_DEC = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 10h10"/></svg>';
  const SVG_INC = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 10h10M10 5v10"/></svg>';
  function stepper(input) {
    if (input.dataset.num || !input.hasAttribute("max")) return;
    input.dataset.num = "1";
    const wrap = document.createElement("span");
    wrap.className = "num";
    input.parentNode.insertBefore(wrap, input);
    const name = input.labels?.[0]?.childNodes[0]?.textContent.trim() || input.getAttribute("aria-label") || "";
    const mk = (cls, svg, k, fb) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = `num-btn ${cls}`; b.tabIndex = -1; b.innerHTML = svg;
      b.setAttribute("aria-label", `${tr(k, {}, fb)}${name ? ` (${name})` : ""}`);
      return b;
    };
    const pt = I18N?.lang === "pt";
    const dec = mk("dec", SVG_DEC, "num_dec", pt ? "Diminuir" : "Decrease");
    const inc = mk("inc", SVG_INC, "num_inc", pt ? "Aumentar" : "Increase");
    wrap.append(dec, input, inc);
    const lim = () => [input.min === "" ? -Infinity : +input.min, +input.max, +input.step || 1];
    const sync = () => {
      const [lo, hi] = lim(), v = +input.value || 0;
      dec.disabled = v <= lo; inc.disabled = v >= hi;
    };
    const bump = (d) => {
      const [lo, hi, st] = lim();
      const v = Math.min(hi, Math.max(lo, (+input.value || 0) + d * st));
      if (String(v) === input.value) return false;
      input.value = v;
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.dispatchEvent(new Event("change", { bubbles: true }));
      return true;
    };
    for (const [b, d] of [[dec, -1], [inc, 1]]) {
      let timer;
      const stop = () => { clearTimeout(timer); timer = null; };
      b.addEventListener("pointerdown", (e) => {
        e.preventDefault(); bump(d);
        const rep = (ms) => { timer = setTimeout(() => { if (bump(d)) rep(Math.max(40, ms * 0.8)); }, ms); };
        rep(400);
      });
      ["pointerup", "pointerleave", "pointercancel"].forEach((ev) => b.addEventListener(ev, stop));
      b.addEventListener("click", (e) => { if (e.detail === 0) bump(d); }); // teclado/leitor de tela
    }
    input.addEventListener("input", sync);
    const desc = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
    Object.defineProperty(input, "value", {
      configurable: true, get() { return desc.get.call(this); },
      set(v) { desc.set.call(this, v); sync(); },
    });
    sync();
  }

  function scan(root) {
    if (root.matches?.("input[list]")) enhance(root);
    root.querySelectorAll?.("input[list]").forEach(enhance);
    if (root.matches?.("input[type=number]")) stepper(root);
    root.querySelectorAll?.("input[type=number]").forEach(stepper);
  }
  function start() {
    scan(document);
    new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach((nd) => nd.nodeType === 1 && scan(nd))))
      .observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
