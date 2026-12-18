// Tema das Sistermon (easter egg): abrir na árvore, uma seguida da outra e sem nenhum outro Digimon
// no meio, os detalhes da Sistermon Blanc, Sistermon B (Awake), Sistermon Ciel e Sistermon C (Awake)
// deixa o site em azul e rosa. Fica salvo no navegador (localStorage).
// Para desligar: o botão ♥ no canto (clicar duas vezes: a primeira pergunta "Desligar?") ou abrir o
// Hackmon na árvore, porque as duas saem correndo atrás dele (como na animação da home).
(() => {
  const IRMAS = ["781", "782", "783", "784"], HACKMON = "687";
  const CHAVE = "tema-sistermon", SEQ = "tema-sistermon-seq";
  const html = document.documentElement;
  const ler = (k, s = localStorage) => { try { return s.getItem(k); } catch { return null; } };
  const gravar = (k, v, s = localStorage) => { try { v == null ? s.removeItem(k) : s.setItem(k, v); } catch { /* navegador sem storage */ } };
  const ligado = () => html.classList.contains("tema-sistermon");

  function aviso(titulo, texto) {
    const el = document.createElement("div");
    el.className = "tema-aviso";
    el.setAttribute("role", "status");
    el.innerHTML = `<span class="tema-aviso-ic" aria-hidden="true"></span><span class="tema-aviso-txt"><b></b><span></span></span>`;
    el.querySelector("b").textContent = titulo;
    el.querySelector(".tema-aviso-txt span").textContent = texto || "";
    document.body.appendChild(el);
    requestAnimationFrame(() => el.classList.add("on"));
    setTimeout(() => { el.classList.remove("on"); setTimeout(() => el.remove(), 400); }, texto ? 6000 : 2200);
  }

  let botao = null;
  function mostrarBotao() {
    if (botao || !document.body) return;
    botao = document.createElement("button");
    botao.type = "button";
    botao.className = "tema-botao";
    botao.title = t("tema_off_btn");
    botao.setAttribute("aria-label", t("tema_off_btn"));
    botao.innerHTML = `<span class="tema-botao-ic" aria-hidden="true"></span><span class="tema-botao-txt">♥</span>`;
    let armado = 0;
    botao.addEventListener("click", () => {
      if (Date.now() - armado < 3000) { desligar(); return; }
      armado = Date.now();
      botao.classList.add("armado");
      botao.querySelector(".tema-botao-txt").textContent = t("tema_off_confirm");
      setTimeout(() => {
        if (!botao) return;
        botao.classList.remove("armado");
        botao.querySelector(".tema-botao-txt").textContent = "♥";
      }, 3000);
    });
    document.body.appendChild(botao);
  }

  function ligar() {
    gravar(CHAVE, "1");
    html.classList.add("tema-sistermon");
    mostrarBotao();
    aviso(t("tema_on"), t("tema_on_hint"));
    agendar(true);
  }
  function desligar(motivo) {
    gravar(CHAVE, null);
    html.classList.remove("tema-sistermon");
    botao?.remove();
    botao = null;
    clearTimeout(timer);
    if (motivo) aviso(motivo);
  }

  // sequência das visitas (guardada na aba, para sobreviver a recarregar a página da árvore)
  const seq = () => (ler(SEQ, sessionStorage) || "").split(",").filter(Boolean);
  const naArvore = !!document.getElementById("tree-cols");
  if (!naArvore) gravar(SEQ, null, sessionStorage); // outra página no meio quebra a sequência

  function visitou(id) {
    if (id === HACKMON && ligado()) { gravar(SEQ, null, sessionStorage); desligar(t("tema_off")); return; }
    if (!IRMAS.includes(id)) { gravar(SEQ, null, sessionStorage); return; }
    const s = seq();
    if (s[s.length - 1] === id) return; // a mesma de novo não conta nem quebra
    if (s.includes(id)) s.length = 0; // repetiu uma irmã antes de completar: recomeça dela
    s.push(id);
    gravar(SEQ, s.join(","), sessionStorage);
    if (s.length === IRMAS.length) {
      gravar(SEQ, id, sessionStorage); // fica só a última, para a mesma página repetida não recomeçar a contagem
      if (!ligado()) ligar();
    } else if (s.length >= 2 && !ligado()) {
      aviso(t("tema_progress", { n: s.length }));
    }
  }
  document.addEventListener("arvore:detalhes", (e) => visitou(String(e.detail)));
  // a árvore pode ter mostrado o primeiro Digimon antes deste script carregar
  if (naArvore) {
    const primeiro = () => { const c = document.querySelector(".tnode.center"); if (c) visitou(c.dataset.id); };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", primeiro); else primeiro();
  }

  // com o tema ligado, de vez em quando uma das irmãs espia de um canto, menorzinha (espiar.js)
  let timer = 0;
  function agendar(primeira) {
    clearTimeout(timer);
    const ms = primeira ? 12000 + Math.random() * 18000 : 45000 + Math.random() * 60000;
    timer = setTimeout(() => {
      if (!ligado()) return;
      if (!document.hidden && window.Espiar && !Espiar.ocupado() && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
        Espiar.aleatorio(Math.random() < 0.5 ? "blanc" : "ciel");
      }
      agendar(false);
    }, ms);
  }

  if (ligado()) {
    if (document.body) mostrarBotao();
    else document.addEventListener("DOMContentLoaded", mostrarBotao);
    agendar(true);
  }
})();
