const GAME = "cyber_sleuth_ce";
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const STAGE = { baby: "Baby", in_training: "In-Training", rookie: "Rookie", champion: "Champion", ultimate: "Ultimate", mega: "Mega", ultra: "Ultra" };
const ROLE = { fisico: "Atacante físico", magico: "Atacante mágico", suporte: "Suporte" };
const LISTS = [
  ["todos", "Todos"],
  ["fisico", "Atacante físico"],
  ["magico", "Atacante mágico"],
  ["suporte", "Suporte (Physical Drain só no físico, Spirit Drain só no mágico)"],
];
const STORE = `dbo:skill-presets:${GAME}`;
let defaults = {}, presets = {}, skillNames = new Set(), last = null;

const loadPresets = () => { try { return JSON.parse(localStorage.getItem(STORE)); } catch { return null; } };
function savePresets(msg) {
  localStorage.setItem(STORE, JSON.stringify(presets));
  $("preset-msg").textContent = msg || "Salvo.";
  if (last) recommend();
}

function renderPresets() {
  $("preset-lists").innerHTML = LISTS.map(([k, title]) => `
    <div class="preset" data-k="${k}">
      <h3>${esc(title)}</h3>
      <ol class="plist">${(presets[k] || []).map((s, i, a) => `<li>
        <span>${esc(s)}</span>
        <span class="pbtns">
          <button type="button" data-act="up" data-i="${i}" ${i ? "" : "disabled"} aria-label="Subir ${esc(s)}">↑</button>
          <button type="button" data-act="down" data-i="${i}" ${i < a.length - 1 ? "" : "disabled"} aria-label="Descer ${esc(s)}">↓</button>
          <button type="button" data-act="del" data-i="${i}" aria-label="Remover ${esc(s)}">×</button>
        </span></li>`).join("")}</ol>
      <div class="row"><input list="skill-list" placeholder="Adicionar skill" aria-label="Adicionar skill em ${esc(title)}"><button type="button" data-act="add">+</button></div>
    </div>`).join("");
}

$("preset-lists").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  const box = b.closest(".preset"), k = box.dataset.k, l = presets[k] ||= [];
  const i = +b.dataset.i;
  if (b.dataset.act === "add") {
    const inp = box.querySelector("input"), v = inp.value.trim();
    if (!skillNames.has(v)) { $("preset-msg").textContent = `Skill não encontrada: ${v}`; return; }
    if (!l.includes(v)) l.push(v);
  } else if (b.dataset.act === "del") l.splice(i, 1);
  else if (b.dataset.act === "up") [l[i - 1], l[i]] = [l[i], l[i - 1]];
  else if (b.dataset.act === "down") [l[i + 1], l[i]] = [l[i], l[i + 1]];
  renderPresets(); savePresets();
});
$("preset-lists").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); e.target.nextElementSibling.click(); }
});
$("reset-presets").addEventListener("click", () => {
  presets = structuredClone(defaults); renderPresets(); savePresets("Presets padrão restaurados.");
});
$("role").addEventListener("change", () => { $("side-wrap").hidden = $("role").value !== "suporte"; if (last) recommend(); });
$("side").addEventListener("change", () => { if (last) recommend(); });
$("reco-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  await recommend();
  // no celular o resultado fica abaixo do formulário: rola até ele
  if (matchMedia("(max-width: 900px)").matches) $("reco-out").scrollIntoView({ block: "start" });
});

async function recommend() {
  const digimon = $("digimon").value.trim();
  if (!digimon) return;
  $("reco-status").hidden = false;
  $("reco-status").innerHTML = `<span class="spinner"></span>Calculando…`;
  const r = await fetch(`/api/${GAME}/recommend-skills`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ digimon, role: $("role").value, side: $("side").value, presets }),
  });
  const d = await r.json();
  if (!r.ok) { $("reco-status").innerHTML = `Erro: ${esc(d.detail ?? r.statusText)}`; $("reco-result").hidden = true; return; }
  last = d;
  history.replaceState(null, "", `/skills?digimon=${encodeURIComponent(d.digimon)}`);
  render(d);
}

function render(d) {
  $("reco-status").hidden = true;
  const el = $("reco-result"); el.hidden = false;
  const guess = d.role === d.guessed_role ? "" : ` <span class="muted">(pelos stats seria ${esc(ROLE[d.guessed_role])})</span>`;
  const side = d.role === "suporte" ? ` · lado ${d.side === "fisico" ? "físico" : "mágico"}` : "";
  const row = (x) => {
    const how = x.own_level
      ? `<span class="learn">aprende sozinho no Nv ${x.own_level}</span>`
      : x.sources.length
        ? `herdar de: ${x.sources.map((s) => `<a href="/arvore#${encodeURIComponent(s.name)}">${esc(s.name)}</a> <span class="muted">(${STAGE[s.stage] || s.stage}, Nv ${s.level})</span>`).join(", ")}${x.source_count > x.sources.length ? ` <span class="muted">+${x.source_count - x.sources.length}</span>` : ""}`
        : `<span class="warn">nenhum Digimon ensina</span>`;
    return `<li><b>${esc(x.skill)}</b><br><small>${how}</small></li>`;
  };
  const eq = d.skills.filter((x) => x.equip), extra = d.skills.filter((x) => !x.equip);
  el.innerHTML = `
    <h2>${esc(d.digimon)} · ${esc(ROLE[d.role])}${guess}${side}</h2>
    <p class="muted">${STAGE[d.stage] || d.stage} · no Nv ${d.max_level}: ATK ${d.atk}, INT ${d.int} · ${d.signature_skills} signature${d.signature_skills > 1 ? "s" : ""}, então sobram <b>${d.slots}</b> espaços de equipar.</p>
    <p class="jump"><a href="/arvore#${encodeURIComponent(d.digimon)}">Ver ${esc(d.digimon)} na árvore</a></p>
    <h3>Equipar (${eq.length})</h3>
    <ol class="reco">${eq.map(row).join("")}</ol>
    ${extra.length ? `<h3>Reserva (${extra.length})</h3><p class="muted">Não cabem equipadas junto com as de cima. Dá para aprender e trocar quando precisar.</p><ol class="reco" start="${eq.length + 1}">${extra.map(row).join("")}</ol>` : ""}
    <div class="row reco-actions">
      <button type="button" class="primary" id="to-opt">Usar as ${eq.length} skills de equipar no otimizador</button>
      ${extra.length ? `<button type="button" id="to-opt-all">Com as ${d.skills.length} (inclui reserva)</button>` : ""}
    </div>`;
  const go = (list) => location.href = `/otimizador?alvo=${encodeURIComponent(d.digimon)}&skills=${encodeURIComponent(list.map((x) => x.skill).join("|"))}`;
  $("to-opt").onclick = () => go(eq);
  if (extra.length) $("to-opt-all").onclick = () => go(d.skills);
}

(async function init() {
  const [sp, sk, def] = await Promise.all([
    fetch(`/api/${GAME}/species`).then((r) => r.json()),
    fetch(`/api/${GAME}/skills`).then((r) => r.json()),
    fetch(`/api/skill-presets`).then((r) => r.json()),
  ]);
  skillNames = new Set(sk);
  $("species-list").innerHTML = sp.map((s) => `<option value="${esc(s.name)}" label="${esc(s.name)} · ${STAGE[s.stage] || s.stage}"></option>`).join("");
  $("skill-list").innerHTML = sk.map((s) => `<option value="${esc(s)}">`).join("");
  defaults = def;
  presets = loadPresets() || structuredClone(def);
  renderPresets();
  const q = new URLSearchParams(location.search).get("digimon");
  if (q) { $("digimon").value = q; recommend(); }
})();
