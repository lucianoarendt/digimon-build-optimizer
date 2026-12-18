// Easter egg (carregado em todas as páginas; o gatilho de cliques só existe na árvore): clicar várias vezes seguidas na miniatura dos detalhes de uma Sistermon
// (Blanc, Ciel ou as Awake) ou do Hackmon (o Huckmon da animação da home) faz o Digimon espiar de um canto da tela.
// Duas animações que se alternam: de lado (static/icons/*-espiando.svg, traço de *-lado.svg) e
// de frente, inclinada no canto de baixo (static/icons/*-frente.svg, traço de blanc.svg/icon.svg).
(() => {
  const QUEM = { 781: "blanc", 782: "blanc", 783: "ciel", 784: "ciel", 687: "huckmon" };
  const CLIQUES = 5, JANELA = 700; // 5 cliques, no máximo 0,7 s entre um e outro
  const svgs = {};
  let alvo = "", n = 0, ultimo = 0, ativo = false;
  let modo = Math.random() < 0.5 ? "lado" : "frente"; // alterna a cada vez
  const carregar = async (arq) => (svgs[arq] ??= await (await fetch(`/static/icons/${arq}.svg?v=8`)).text());
  const espera = (ms) => new Promise((r) => setTimeout(r, ms));

  const atual = () => document.querySelector(".tnode.center")?.dataset.id || "";

  document.addEventListener("click", (e) => {
    if (!e.target.closest("#tree-detail h2 .dicon")) return;
    const id = atual(), nome = QUEM[id];
    if (!nome) { n = 0; return; }
    const agora = performance.now();
    n = alvo === nome && agora - ultimo < JANELA ? n + 1 : 1;
    alvo = nome; ultimo = agora;
    if (n >= CLIQUES && !ativo) {
      n = 0;
      modo = modo === "lado" ? "frente" : "lado";
      (modo === "lado" ? espiar : espiarFrente)(nome);
    }
  });

  async function espiar(nome, pequeno = false) {
    ativo = true;
    let svg;
    try { svg = await carregar(`${nome}-espiando`); } catch { ativo = false; return; }
    const lado = Math.random() < 0.5 ? "esq" : "dir";
    const el = document.createElement("div");
    el.className = `espiao ${lado} ${nome}${pequeno ? " pequeno" : ""}`;
    el.setAttribute("aria-hidden", "true");
    el.style.bottom = `${10 + Math.random() * 30}vh`;
    el.innerHTML = `<div class="espiao-fig">${svg}<span class="espiao-balao"></span></div>`;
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

  // De frente: sobe do canto de baixo girando (como quem se inclina para olhar), balança a cabeça,
  // pisca, fecha os olhinhos de felicidade e solta corações.
  async function espiarFrente(nome, pequeno = false) {
    ativo = true;
    let svg;
    try { svg = await carregar(`${nome}-frente`); } catch { ativo = false; return; }
    const lado = Math.random() < 0.5 ? "esq" : "dir";
    const s = lado === "esq" ? 1 : -1;
    const el = document.createElement("div");
    el.className = `espiao-frente ${lado} ${nome}${pequeno ? " pequeno" : ""}`;
    el.setAttribute("aria-hidden", "true");
    el.innerHTML = `<div class="espiao-fig">${svg}</div>`;
    document.body.appendChild(el);
    const fig = el.querySelector(".espiao-fig");
    const olhos = el.querySelector(".olhos"), feliz = el.querySelector(".feliz");
    const maoBochecha = el.querySelector(lado === "esq" ? ".mao-b" : ".mao-a");
    const reduzido = matchMedia("(prefers-reduced-motion: reduce)").matches;
    // inclinação em graus (0 = em pé); a figura gira em torno do canto da tela
    const pose = (graus, dx = 0) => `translate(${s * (-20 + dx)}%, 27%) rotate(${s * graus}deg)`;
    let fugindo = false, atual = pose(92);
    fig.style.transform = atual;

    const ir = (graus, ms, easing = "ease-out", dx = 0) => {
      const para = pose(graus, dx), de = atual;
      atual = para;
      fig.style.transform = para;
      return fig.animate([{ transform: de }, { transform: para }], { duration: ms, easing }).finished;
    };
    const piscar = () => olhos.animate([{ transform: "scaleY(1)" }, { transform: "scaleY(.1)" }, { transform: "scaleY(1)" }], { duration: 170 });
    const contente = (sim) => { olhos.style.opacity = sim ? 0 : 1; feliz.style.opacity = sim ? 1 : 0; };
    const coracoes = (qtos) => {
      const r = el.querySelector(".rosto").getBoundingClientRect();
      for (let i = 0; i < qtos; i++) {
        const c = document.createElement("span");
        c.className = "espiao-coracao";
        c.textContent = "♥";
        c.style.left = `${r.left + r.width * (0.25 + Math.random() * 0.5)}px`;
        c.style.top = `${r.top + r.height * 0.2}px`;
        document.body.appendChild(c);
        const dx = (Math.random() - 0.5) * 50;
        c.animate([
          { transform: "translate(0, 0) scale(.3)", opacity: 0 },
          { transform: `translate(${dx * 0.4}px, -24px) scale(1.1)`, opacity: 1, offset: 0.25 },
          { transform: `translate(${dx}px, -80px) scale(.8)`, opacity: 0 },
        ], { duration: 1300 + Math.random() * 400, delay: i * 180, easing: "ease-out", fill: "forwards" })
          .finished.then(() => c.remove());
      }
    };
    const sair = (rapido) => {
      if (fugindo) return;
      fugindo = true;
      const fim = reduzido
        ? el.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 300, fill: "forwards" }).finished
        : ir(96, rapido ? 220 : 520, "cubic-bezier(.5,0,.9,.4)");
      fim.then(() => { el.remove(); ativo = false; });
    };

    // clicar nele: fica todo contente, solta corações e vai embora
    el.addEventListener("click", () => {
      if (fugindo) return;
      contente(true);
      coracoes(4);
      setTimeout(() => sair(true), 450);
    });

    if (reduzido) {
      atual = pose(22); fig.style.transform = atual;
      el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 300, fill: "forwards" });
      setTimeout(() => sair(false), 3500);
      return;
    }

    // 1) só o topo da cabeça aparece no canto, tímido
    await ir(58, 600, "cubic-bezier(.3,1.3,.5,1)");
    if (fugindo) return;
    await ir(64, 260, "ease-in-out");
    await ir(56, 260, "ease-in-out");
    if (fugindo) return;
    await espera(250);
    // 2) se inclina para olhar, com um quiquinho
    await ir(20, 520, "cubic-bezier(.25,1.5,.5,1)", 4);
    if (fugindo) return;
    piscar();
    // 3) balança a cabeça curiosa de um lado para o outro, a mãozinha da bochecha acompanha
    maoBochecha.animate([{ transform: "translateY(0)" }, { transform: "translateY(-3px)" }, { transform: "translateY(0)" }], { duration: 360, iterations: 4, easing: "ease-in-out" });
    for (const g of [30, 12, 26, 18]) { await ir(g, 380, "ease-in-out", 4); if (fugindo) return; }
    await espera(200);
    piscar();
    await espera(300);
    if (fugindo) return;
    // 4) fecha os olhinhos de felicidade e solta corações
    contente(true);
    el.querySelectorAll(".bochecha").forEach((b) => b.animate([{ opacity: .75 }, { opacity: 1 }, { opacity: .75 }], { duration: 700, iterations: 2 }));
    coracoes(3);
    await ir(14, 300, "ease-out", 6);
    await ir(22, 340, "ease-in-out", 4);
    await espera(900);
    if (fugindo) return;
    contente(false);
    await espera(350);
    // 5) volta para o canto
    sair(false);
  }

  // usado pelo tema das Sistermon (tema-sistermon.js): uma espiadinha menor de vez em quando
  window.Espiar = {
    ocupado: () => ativo,
    aleatorio(nome, pequeno = true) {
      if (ativo) return;
      (Math.random() < 0.5 ? espiar : espiarFrente)(nome, pequeno);
    },
  };
})();
