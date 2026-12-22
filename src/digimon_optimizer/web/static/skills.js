const GAME = "cyber_sleuth_ce";
const $ = (id) => document.getElementById(id);
const R = I18N.routes;
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const STAGE = { baby: "Baby", in_training: "In-Training", rookie: "Rookie", champion: "Champion", ultimate: "Ultimate", mega: "Mega", ultra: "Ultra", armor: "Armor" };
const STORE = `dbo:skill-presets-v2:${GAME}`;
const OLD_STORE = `dbo:skill-presets:${GAME}`;  // formato antigo: {todos, fisico, magico, suporte}
let defaults = null, state = null, editing = null, skillNames = new Set(), last = null;
// state = {presets: [{id, name, skills}], default_atk, default_int}

const clone = (x) => JSON.parse(JSON.stringify(x));
const byId = (id) => state.presets.find((p) => p.id === id);
const newId = () => `p${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;

function loadState() {
  try {
    const s = JSON.parse(localStorage.getItem(STORE));
    if (s && Array.isArray(s.presets) && s.presets.length) return s;
  } catch { /* ignora */ }
  try {  // migra os presets editados na versão antiga
    const o = JSON.parse(localStorage.getItem(OLD_STORE));
    if (o && typeof o === "object") {
      const s = clone(defaults);
      for (const p of s.presets) {
        if (o[p.id]) p.skills = [...new Set([...(o.todos || []), ...o[p.id]])];
      }
      return s;
    }
  } catch { /* ignora */ }
  return clone(defaults);
}

// Os presets padrão que o usuário não renomeou aparecem com o nome no idioma da página.
function localizeNames(s) {
  const names = defaults.default_names || {};
  for (const p of s.presets) {
    const n = names[p.id];
    if (n && Object.values(n).includes(p.name)) p.name = n[I18N.lang] || p.name;
  }
  return s;
}

function fixDefaults() {
  // um padrão apagado volta para o padrão de fábrica, se ele ainda existir, ou para o primeiro preset
  const fallback = (k) => byId(defaults[k]) ? defaults[k] : state.presets[0].id;
  if (!byId(state.default_atk)) state.default_atk = fallback("default_atk");
  if (!byId(state.default_int)) state.default_int = fallback("default_int");
}

function saveState(msg) {
  fixDefaults();
  localStorage.setItem(STORE, JSON.stringify(state));
  $("preset-msg").textContent = msg || t("saved_browser");
  renderSelects();
  if (last) recommend();
}

function options(sel) {
  return state.presets.map((p) => `<option value="${esc(p.id)}"${p.id === sel ? " selected" : ""}>${esc(p.name)}</option>`).join("");
}

function renderSelects() {
  const cur = $("preset").value || "auto";
  $("preset").innerHTML = `<option value="auto">${esc(t("side_auto"))}</option>` + options(cur);
  if (cur !== "auto" && !byId(cur)) $("preset").value = "auto";
  $("default-atk").innerHTML = options(state.default_atk);
  $("default-int").innerHTML = options(state.default_int);
  if (!byId(editing)) editing = state.presets[0].id;
  $("edit-preset").innerHTML = options(editing);
  $("preset-name").value = byId(editing).name;
  $("del-preset").disabled = state.presets.length < 2;
  updateSide();
}

function updateSide() {
  const id = $("preset").value;
  const p = id === "auto" ? null : byId(id);
  const both = (p ? [p] : [byId(state.default_atk), byId(state.default_int)])
    .some((x) => x.skills.includes("Physical Drain") && x.skills.includes("Spirit Drain"));
  $("side-wrap").hidden = !both;
  $("preset-hint").textContent = id === "auto"
    ? t("hint_auto", { a: byId(state.default_atk).name, i: byId(state.default_int).name })
    : t(p.skills.length === 1 ? "n_skills_1" : "n_skills_n", { n: p.skills.length });
}

function renderPresets() {
  const p = byId(editing);
  $("preset-lists").innerHTML = `
    <div class="preset">
      <ol class="plist">${p.skills.map((s, i, a) => `<li>
        <span class="sname">${skillIcon(s)}${esc(s)}</span>
        <span class="pbtns">
          <button type="button" data-act="up" data-i="${i}" ${i ? "" : "disabled"} aria-label="${esc(t("move_up", { x: s }))}">↑</button>
          <button type="button" data-act="down" data-i="${i}" ${i < a.length - 1 ? "" : "disabled"} aria-label="${esc(t("move_down", { x: s }))}">↓</button>
          <button type="button" data-act="del" data-i="${i}" aria-label="${esc(t("remove", { x: s }))}">×</button>
        </span></li>`).join("")}</ol>
      ${p.skills.length ? "" : `<p class="muted">${t("no_skills_yet")}</p>`}
      <div class="row"><input list="skill-list" placeholder="${esc(t("add_skill"))}" aria-label="${esc(t("add_skill_to", { x: p.name }))}"><button type="button" data-act="add">+</button></div>
    </div>`;
}

$("preset-lists").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  const l = byId(editing).skills, i = +b.dataset.i;
  if (b.dataset.act === "add") {
    const v = $("preset-lists").querySelector("input").value.trim();
    if (!skillNames.has(v)) { $("preset-msg").textContent = t("skill_not_found", { x: v }); return; }
    if (!l.includes(v)) l.push(v);
  } else if (b.dataset.act === "del") l.splice(i, 1);
  else if (b.dataset.act === "up") [l[i - 1], l[i]] = [l[i], l[i - 1]];
  else if (b.dataset.act === "down") [l[i + 1], l[i]] = [l[i], l[i + 1]];
  renderPresets(); saveState();
  if (b.dataset.act === "add") $("preset-lists").querySelector("input").focus();
});
$("preset-lists").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); e.target.closest(".row").querySelector("[data-act=add]").click(); }
});
$("edit-preset").addEventListener("change", () => { editing = $("edit-preset").value; renderSelects(); renderPresets(); });
$("preset-name").addEventListener("change", () => {
  const v = $("preset-name").value.trim();
  if (!v) { $("preset-name").value = byId(editing).name; return; }
  byId(editing).name = v; saveState(t("name_saved"));
});
$("new-preset").addEventListener("click", () => {
  const p = { id: newId(), name: t("new_preset", { n: state.presets.length + 1 }), skills: [] };
  state.presets.push(p); editing = p.id;
  saveState(t("preset_created")); renderPresets();
  $("preset-name").select();
});
$("dup-preset").addEventListener("click", () => {
  const src = byId(editing);
  const p = { id: newId(), name: t("copy_of", { x: src.name }), skills: [...src.skills] };
  state.presets.push(p); editing = p.id;
  saveState(t("preset_dup")); renderPresets();
  $("preset-name").select();
});
$("del-preset").addEventListener("click", () => {
  if (state.presets.length < 2) return;
  const p = byId(editing);
  if (!confirm(t("confirm_del", { x: p.name }))) return;
  state.presets = state.presets.filter((x) => x.id !== p.id);
  editing = state.presets[0].id;
  const was = p.id === state.default_atk ? "default_atk" : p.id === state.default_int ? "default_int" : null;
  fixDefaults();
  saveState(was ? t("deleted_default", { x: p.name, s: was === "default_atk" ? "ATK" : "INT", y: byId(state[was]).name }) : t("deleted", { x: p.name }));
  renderPresets();
});
$("default-atk").addEventListener("change", () => { state.default_atk = $("default-atk").value; saveState(t("def_atk_saved")); });
$("default-int").addEventListener("change", () => { state.default_int = $("default-int").value; saveState(t("def_int_saved")); });
$("reset-presets").addEventListener("click", () => {
  if (!confirm(t("confirm_reset"))) return;
  state = clone(defaults); editing = state.presets[0].id;
  saveState(t("reset_done")); renderPresets();
});
$("preset").addEventListener("change", () => { updateSide(); if (last) recommend(); });
$("side").addEventListener("change", () => { if (last) recommend(); });
$("reco-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  await recommend();
  // no celular o resultado fica abaixo do formulário: rola até ele
  if (matchMedia("(max-width: 900px)").matches) $("reco-out").scrollIntoView({ block: "start" });
});

// "detail" da API já vem em texto; uma lista (formato padrão do FastAPI) vira as mensagens dela
const errText = (d, r) => (typeof d?.detail === "string" ? d.detail
  : Array.isArray(d?.detail) ? d.detail.map((e) => e?.msg ?? String(e)).join(" ") : r.statusText || String(r.status));

async function recommend() {
  const digimon = $("digimon").value.trim();
  if (!digimon) return;
  $("reco-status").hidden = false;
  $("reco-status").innerHTML = `<span class="spinner"></span>${t("calculating")}`;
  const r = await fetch(`/api/${GAME}/recommend-skills?lang=${I18N.lang}`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ digimon, preset: $("preset").value, side: $("side").value, ...state }),
  });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) { $("reco-status").innerHTML = esc(t("error", { x: errText(d, r) })); $("reco-result").hidden = true; return; }
  last = d;
  history.replaceState(null, "", `${R.skills}?digimon=${encodeURIComponent(d.digimon)}`);
  render(d);
}

function render(d) {
  $("reco-status").hidden = true;
  const el = $("reco-result"); el.hidden = false;
  const how = d.auto ? ` <span class="muted">${t("reco_auto", { s: d.guessed_side === "fisico" ? "ATK" : "INT" })}</span>` : "";
  const side = d.drain_by_side ? t(d.side === "fisico" ? "reco_drain_phys" : "reco_drain_mag") : "";
  const row = (x) => {
    const how = x.own_level
      ? `<span class="learn">${t("learns_own", { lv: x.own_level })}</span>`
      : x.sources.length
        ? `${t("inherit_from", { x: x.sources.map((s) => `<a href="${R.tree}#${encodeURIComponent(s.name)}">${esc(s.name)}</a> <span class="muted">(${STAGE[s.stage] || s.stage}, ${t("lv")} ${s.level})</span>`).join(", ") })}${x.source_count > x.sources.length ? ` <span class="muted">+${x.source_count - x.sources.length}</span>` : ""}`
        : `<span class="warn">${t("nobody_teaches")}</span>`;
    return `<li><b class="sname">${skillIcon(x.skill)}${esc(x.skill)}</b><br><small>${how}</small></li>`;
  };
  const eq = d.skills.filter((x) => x.equip), extra = d.skills.filter((x) => !x.equip);
  el.innerHTML = `
    <h2>${esc(d.digimon)} · ${esc(d.preset_name)}${how}${side}</h2>
    <p class="muted">${t(d.signature_skills > 1 ? "reco_stats_n" : "reco_stats_1", { stage: STAGE[d.stage] || d.stage, lv: d.max_level, atk: d.atk, int: d.int, sig: d.signature_skills, slots: d.slots })}</p>
    <p class="jump"><a href="${R.tree}#${encodeURIComponent(d.digimon)}">${esc(t("see_in_tree", { x: d.digimon }))}</a></p>
    <h3>${t("equip_h", { n: eq.length })}</h3>
    <ol class="reco">${eq.map(row).join("")}</ol>
    ${extra.length ? `<h3>${t("reserve_h", { n: extra.length })}</h3><p class="muted">${t("reserve_p")}</p><ol class="reco" start="${eq.length + 1}">${extra.map(row).join("")}</ol>` : ""}
    <div class="row reco-actions">
      <button type="button" class="primary" id="to-opt">${t("to_opt", { n: eq.length })}</button>
      ${extra.length ? `<button type="button" id="to-opt-all">${t("to_opt_all", { n: d.skills.length })}</button>` : ""}
    </div>`;
  const go = (list) => location.href = `${R.optimizer}?alvo=${encodeURIComponent(d.digimon)}&skills=${encodeURIComponent(list.map((x) => x.skill).join("|"))}`;
  $("to-opt").onclick = () => go(eq);
  if (extra.length) $("to-opt-all").onclick = () => go(d.skills);
}

(async function init() {
  const [sp, sk, def] = await Promise.all([
    fetch(`/api/${GAME}/species`).then((r) => r.json()),
    fetch(`/api/${GAME}/skills`).then((r) => r.json()),
    fetch(`/api/skill-presets?lang=${I18N.lang}`).then((r) => r.json()),
  ]);
  skillNames = new Set(sk);
  $("species-list").innerHTML = sp.map((s) => `<option value="${esc(s.name)}" data-id="${esc(s.id)}" data-meta="${esc(STAGE[s.stage] || s.stage)}"></option>`).join("");
  $("skill-list").innerHTML = sk.map((s) => `<option value="${esc(s)}" data-icon="${skillIconUrl(s)}">`).join("");
  defaults = def;
  state = localizeNames(loadState());
  editing = state.presets[0].id;
  renderSelects();
  renderPresets();
  const q = new URLSearchParams(location.search).get("digimon");
  if (q) { $("digimon").value = q; recommend(); }
})();
