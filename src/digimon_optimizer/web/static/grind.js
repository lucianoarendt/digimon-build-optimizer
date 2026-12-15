// Página "Onde upar": recomenda lugares de grind pelo capítulo e manda a média para o otimizador.
(() => {
  const $ = (id) => document.getElementById(id);
  const fmt = (n) => n.toLocaleString(I18N.locale);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const KEY = "grind-settings";
  let games = [];
  let last = null;

  function save() {
    localStorage.setItem(KEY, JSON.stringify({
      game: $("grind-game").value, chapter: $("grind-chapter").value, pn: $("grind-pn").value, usb: $("grind-usb").value,
    }));
  }

  function fillChapters(keep) {
    const g = games.find((x) => x.id === $("grind-game").value);
    const opts = [];
    for (let c = 1; c <= g.chapters; c++) opts.push(`<option value="${c}">${t("chapter_n", { n: c })}</option>`);
    opts.push(`<option value="${g.chapters + 1}">${t("postgame")}</option>`);
    $("grind-chapter").innerHTML = opts.join("");
    if (keep && +keep <= g.chapters + 1) $("grind-chapter").value = keep;
  }

  const clamp = (v, hi) => Math.max(0, Math.min(hi, Math.floor(+v || 0)));

  async function run() {
    const pn = clamp($("grind-pn").value, 3), usb = clamp($("grind-usb").value, 9);
    const q = new URLSearchParams({ chapter: $("grind-chapter").value, platinum_numemon: pn, tactician_usbs: usb, lang: I18N.lang });
    const r = await fetch(`/api/grinding/${$("grind-game").value}?${q}`);
    if (!r.ok) { $("grind-out").textContent = t("grind_load_err"); return; }
    render(await r.json());
    save();
  }

  // Leva a média do lugar (já com o setup) para o otimizador, no modo batalhas.
  function useSpot(name) {
    const a = last && last.areas.find((x) => x.name === name);
    if (!a) return;
    location.href = `${I18N.routes.optimizer}?${new URLSearchParams({ epb: a.avg_exp_setup, lugar: a.name })}`;
  }

  function render(d) {
    last = d;
    const boosted = d.multiplier > 1;
    const unit = boosted ? t("grind_unit_setup", { m: d.multiplier }) : t("grind_unit_base");
    let h = `<p class="mult muted">${unit}. ${t("grind_sum")}</p>`;
    if (!d.areas.length) {
      h += `<p>${t("grind_no_areas")} ${d.upcoming.length ? t("grind_first", { c: d.upcoming[0].chapter, x: esc(d.upcoming[0].name) }) : ""}</p>`;
    } else {
      h += `<ol class="spots">` + d.areas.map((a, i) => spot(a, i === 0, boosted)).join("") + `</ol>`;
      if (d.others) h += `<p class="muted src">${t("grind_others", { n: d.others })}</p>`;
    }
    if (d.upcoming.length) {
      h += `<p><b>${t("grind_upcoming")}</b> ` + d.upcoming.map((u) => t("grind_upcoming_item", { x: esc(u.name), c: u.chapter, exp: fmt(u.avg_exp) })).join(" · ") + `</p>`;
    }
    if (d.tips.length) {
      h += `<h3>${t("grind_tips")}</h3><ul class="tips">` + d.tips.map((tip) =>
        `<li>${esc(tip.text)} <a class="src" href="${esc(tip.url)}" target="_blank" rel="noopener">${esc(tip.source)}</a></li>`).join("") + `</ul>`;
    }
    h += `<p class="src muted">${t("grind_src", { src: `<a href="${esc(d.source.url)}" target="_blank" rel="noopener">${esc(d.source.name)}</a>` })}</p>`;
    $("grind-out").innerHTML = h;
  }

  function spot(a, top, boosted) {
    const avg = boosted ? a.avg_exp_setup : a.avg_exp, max = boosted ? a.max_exp_setup : a.max_exp;
    const badges = [
      a.pick ? `<a class="badge pick" href="${esc(a.pick.url)}" target="_blank" rel="noopener" title="${esc(t("badge_source", { x: a.pick.source }))}">${t("badge_pick")}</a>` : "",
      a.new ? `<span class="badge new">${t("badge_new")}</span>` : "",
      `<span class="badge">${t("badge_since", { c: a.chapter })}</span>`,
    ].join(" ");
    const rare = a.rare.map((e) => `${esc(e.name)} (${fmt(boosted ? e.exp_setup : e.exp)})`).join(", ");
    return `<li class="spot${top ? " top" : ""}" data-name="${esc(a.name)}">
      <div class="spot-head"><b>${esc(a.name)}</b> ${badges}
        <span class="spot-exp">${t("spot_exp", { avg: fmt(avg), max: fmt(max) })}</span>
        <button type="button" class="use" data-use="${esc(a.name)}">${t("use_in_opt")}</button></div>
      ${rare ? `<p class="rare">${t("rare", { x: rare })}</p>` : ""}
      ${a.note ? `<p>${esc(a.note)}</p>` : ""}
      <details><summary>${t("enemies", { n: a.enemies.length })}</summary><ul class="enemies">${a.enemies.map((e) =>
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
