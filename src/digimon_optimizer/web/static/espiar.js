// Easter egg da árvore: clicar várias vezes seguidas na miniatura dos detalhes de uma Sistermon
// (Blanc, Ciel ou as Awake) ou do Hackmon (o Huckmon da animação da home) faz o Digimon espiar de um canto da tela.
// Usa os desenhos de static/icons/*-espiando.svg, no mesmo traço de *-lado.svg.
(() => {
  const QUEM = { 781: "blanc", 782: "blanc", 783: "ciel", 784: "ciel", 687: "huckmon" };
  const CLIQUES = 5, JANELA = 700; // 5 cliques, no máximo 0,7 s entre um e outro
  const svgs = {};
  let alvo = "", n = 0, ultimo = 0, ativo = false;

  const atual = () => document.querySelector(".tnode.center")?.dataset.id || "";

  document.addEventListener("click", (e) => {
    if (!e.target.closest("#tree-detail h2 .dicon")) return;
    const id = atual(), nome = QUEM[id];
    if (!nome) { n = 0; return; }
    const agora = performance.now();
    n = alvo === nome && agora - ultimo < JANELA ? n + 1 : 1;
    alvo = nome; ultimo = agora;
    if (n >= CLIQUES && !ativo) { n = 0; espiar(nome); }
  });

  async function espiar(nome) {
    ativo = true;
    try {
      if (!svgs[nome]) svgs[nome] = await (await fetch(`/static/icons/${nome}-espiando.svg?v=2`)).text();
    } catch { ativo = false; return; }
    const lado = Math.random() < 0.5 ? "esq" : "dir";
    const el = document.createElement("div");
    el.className = `espiao ${lado} ${nome}`;
    el.setAttribute("aria-hidden", "true");
    el.style.bottom = `${10 + Math.random() * 30}vh`;
    el.innerHTML = `<div class="espiao-fig">${svgs[nome]}<span class="espiao-balao"></span></div>`;
    document.body.appendChild(el);

    const s = lado === "esq" ? 1 : -1; // a figura olha para dentro da tela
    const fora = `translateX(${-100 * s}%)`, meio = `translateX(${-78 * s}%)`, dentro = `translateX(${-48 * s}%)`;
    const fig = el.querySelector(".espiao-fig");
    const cabeca = el.querySelector(".cabeca"), olho = el.querySelector(".olho"), pupila = el.querySelector(".pupila");
    const balao = el.querySelector(".espiao-balao");
    const reduzido = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let fugindo = false;

    const sair = (rapido) => {
      if (fugindo) return;
      fugindo = true;
      const a = reduzido
        ? el.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 300, fill: "forwards" })
        : el.animate([{ transform: el.style.transform || dentro }, { transform: fora }],
          { duration: rapido ? 180 : 420, easing: "cubic-bezier(.5,0,.9,.4)", fill: "forwards" });
      a.finished.then(() => { el.remove(); ativo = false; });
    };

    // clicar nele: leva um susto e some
    el.addEventListener("click", () => {
      if (fugindo) return;
      balao.textContent = "!";
      balao.classList.add("on");
      if (!reduzido) cabeca.animate([{ transform: "translateY(0)" }, { transform: "translateY(-6%)" }, { transform: "translateY(0)" }], { duration: 160 });
      setTimeout(() => sair(true), 260);
    });

    if (reduzido) {
      el.style.transform = dentro;
      el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 300, fill: "forwards" });
      setTimeout(() => sair(false), 3500);
      return;
    }

    const espera = (ms) => new Promise((r) => setTimeout(r, ms));
    const anim = (alvoEl, quadros, op) => alvoEl.animate(quadros, { fill: "forwards", ...op }).finished;
    const piscar = () => olho.animate([{ transform: "scaleY(1)" }, { transform: "scaleY(.1)" }, { transform: "scaleY(1)" }], { duration: 160 });
    const olhar = (de, para, ms = 260) => anim(pupila, [{ transform: `translate(${de}px, 0)` }, { transform: `translate(${para}px, 0)` }], { duration: ms, easing: "ease-in-out" });
    const ir = (de, para, ms, easing = "ease-out") => { el.style.transform = para; return anim(el, [{ transform: de }, { transform: para }], { duration: ms, easing }); };

    // 1) põe só a pontinha da cabeça, desconfiada
    await ir(fora, meio, 500);
    if (fugindo) return;
    await espera(450);
    piscar();
    await espera(350);
    if (fugindo) return;
    // 2) cria coragem: sai mais um pouco e inclina a cabeça
    await ir(meio, dentro, 420, "cubic-bezier(.2,1.4,.4,1)");
    if (fugindo) return;
    anim(cabeca, [{ transform: "rotate(0deg)" }, { transform: "rotate(10deg)" }], { duration: 400, easing: "ease-in-out" });
    // 3) bisbilhota: olha para um lado, para o outro, pisca
    await olhar(0, -1.6);
    await espera(500);
    if (fugindo) return;
    await olhar(-1.6, 1.2);
    await espera(350);
    piscar();
    balao.textContent = "?";
    balao.classList.add("on");
    await espera(1100);
    if (fugindo) return;
    balao.classList.remove("on");
    await olhar(1.2, 0, 200);
    anim(cabeca, [{ transform: "rotate(10deg)" }, { transform: "rotate(0deg)" }], { duration: 250 });
    await espera(250);
    // 4) volta a se esconder
    sair(false);
  }
})();
