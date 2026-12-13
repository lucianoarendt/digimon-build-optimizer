// Seção "Onde upar": recomenda lugares de grind pelo capítulo (independente do otimizador).
(() => {
  const $ = (id) => document.getElementById(id);
  const fmt = (n) => n.toLocaleString("pt-BR");
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const KEY = "grind-settings";
  let games = [];
  let selected = null; // lugar escolhido para o campo "EXP por batalha" do otimizador
  let last = null;

  function save() {
    localStorage.setItem(KEY, JSON.stringify({
      game: $("grind-game").value, chapter: $("grind-chapter").value, pn: $("grind-pn").value, usb: $("grind-usb").value,
    }));
  }

  function fillChapters(keep) {
    const g = games.find((x) => x.id === $("grind-game").value);
    const opts = [];
    for (let c = 1; c <= g.chapters; c++) opts.push(`<option value="${c}">Capítulo ${c}</option>`);
    opts.push(`<option value="${g.chapters + 1}">Pós-jogo</option>`);
    $("grind-chapter").innerHTML = opts.join("");
    if (keep && +keep <= g.chapters + 1) $("grind-chapter").value = keep;
  }

  const clamp = (v, hi) => Math.max(0, Math.min(hi, Math.floor(+v || 0)));

  async function run() {
    const pn = clamp($("grind-pn").value, 3), usb = clamp($("grind-usb").value, 9);
    const q = new URLSearchParams({ chapter: $("grind-chapter").value, platinum_numemon: pn, tactician_usbs: usb });
    const r = await fetch(`/api/grinding/${$("grind-game").value}?${q}`);
    if (!r.ok) { $("grind-out").textContent = "Não deu para carregar a recomendação."; return; }
    render(await r.json());
    save();
  }

  // Preenche o "EXP por batalha" do otimizador com a média do lugar (já com o setup) e liga o modo batalhas.
  function useSpot(name) {
    const a = last && last.areas.find((x) => x.name === name);
    if (!a) return;
    selected = name;
    $("exp_per_battle").value = a.avg_exp_setup;
    const radio = document.querySelector("input[name=mode][value=battles]");
    if (!radio.checked) { radio.checked = true; radio.dispatchEvent(new Event("change")); }
    document.querySelectorAll(".spot").forEach((li) => li.classList.toggle("selected", li.dataset.name === name));
    $("grind-used").textContent = `EXP por batalha do otimizador = ${fmt(a.avg_exp_setup)} (média de ${a.name}${last.multiplier > 1 ? `, ×${last.multiplier}` : ""}).`;
  }

  function render(d) {
    last = d;
    const boosted = d.multiplier > 1;
    const unit = boosted ? `EXP por inimigo com o seu setup (×${d.multiplier})` : "EXP base por inimigo";
    let h = `<p class="mult muted">${unit}. Some os inimigos da batalha para ter o total.</p>`;
    if (!d.areas.length) {
      h += `<p>Nenhuma área com inimigos ainda. ${d.upcoming.length ? `A primeira abre no capítulo ${d.upcoming[0].chapter} (${esc(d.upcoming[0].name)}).` : ""}</p>`;
    } else {
      h += `<ol class="spots">` + d.areas.map((a, i) => spot(a, i === 0, boosted)).join("") + `</ol>`;
      if (d.others) h += `<p class="muted src">Mais ${d.others} área(s) liberadas com menos EXP.</p>`;
    }
    if (d.upcoming.length) {
      h += `<p><b>Vem aí:</b> ` + d.upcoming.map((u) => `${esc(u.name)} (cap. ${u.chapter}, ~${fmt(u.avg_exp)} EXP base)`).join(" · ") + `</p>`;
    }
    if (d.tips.length) {
      h += `<h3>Dicas para este ponto</h3><ul class="tips">` + d.tips.map((t) =>
        `<li>${esc(t.text)} <a class="src" href="${esc(t.url)}" target="_blank" rel="noopener">${esc(t.source)}</a></li>`).join("") + `</ul>`;
    }
    h += `<p id="grind-used" class="used" aria-live="polite"></p>`;
    h += `<p class="src muted">EXP por inimigo e capítulos: <a href="${esc(d.source.url)}" target="_blank" rel="noopener">${esc(d.source.name)}</a>. Valores aproximados; o capítulo é quando o guia entra na área.</p>`;
    $("grind-out").innerHTML = h;
    if (selected && d.areas.some((a) => a.name === selected)) useSpot(selected);
    else selected = null;
  }

  function spot(a, top, boosted) {
    const avg = boosted ? a.avg_exp_setup : a.avg_exp, max = boosted ? a.max_exp_setup : a.max_exp;
    const badges = [
      a.pick ? `<a class="badge pick" href="${esc(a.pick.url)}" target="_blank" rel="noopener" title="Fonte: ${esc(a.pick.source)}">indicado pelo guia</a>` : "",
      a.new ? `<span class="badge new">abriu neste capítulo</span>` : "",
      `<span class="badge">desde o cap. ${a.chapter}</span>`,
    ].join(" ");
    const rare = a.rare.map((e) => `${esc(e.name)} (${fmt(boosted ? e.exp_setup : e.exp)})`).join(", ");
    return `<li class="spot${top ? " top" : ""}" data-name="${esc(a.name)}">
      <div class="spot-head"><b>${esc(a.name)}</b> ${badges}
        <span class="spot-exp">média <strong>${fmt(avg)}</strong> · máx. ${fmt(max)}</span>
        <button type="button" class="use" data-use="${esc(a.name)}">Usar no otimizador</button></div>
      ${rare ? `<p class="rare">Raro: ${rare}</p>` : ""}
      ${a.note ? `<p>${esc(a.note)}</p>` : ""}
      <details><summary>Inimigos (${a.enemies.length})</summary><ul class="enemies">${a.enemies.map((e) =>
        `<li>${esc(e.name)} <span class="muted">${esc(e.stage)} · ${fmt(e.exp)}</span></li>`).join("")}</ul></details>
    </li>`;
  }

  async function init() {
    games = await fetch("/api/grinding").then((r) => r.json());
    $("grind-game").innerHTML = games.map((g) => `<option value="${g.id}">${esc(g.title)}</option>`).join("");
    let s = {};
    try { s = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { /* ignora */ }
    if (games.some((g) => g.id === s.game)) $("grind-game").value = s.game;
    fillChapters(s.chapter);
    if (s.pn !== undefined) $("grind-pn").value = s.pn;
    if (s.usb !== undefined) $("grind-usb").value = s.usb;
    $("grind-game").addEventListener("change", () => { fillChapters($("grind-chapter").value); run(); });
    ["grind-chapter", "grind-pn", "grind-usb"].forEach((id) => $(id).addEventListener("change", run));
    $("grind-out").addEventListener("click", (e) => {
      const b = e.target.closest("[data-use]");
      if (b) useSpot(b.dataset.use);
    });
    $("grind-form").addEventListener("submit", (e) => { e.preventDefault(); run(); });
    run();
  }

  init();
})();
