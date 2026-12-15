// Animação "Calculando": Ciel e Blanc correndo atrás do Huckmon (GSAP).
// Uso: const p = Perseguicao.iniciar(elemento, { esteira }); ...; p.parar();
// esteira: o trio corre parado no meio (o chão anda), com ciclos que fecham em 4 s; usado para gerar o GIF do README.
window.Perseguicao = (() => {
  const ARQ = { ciel: "ciel-lado.svg", blanc: "blanc-lado.svg", huckmon: "huckmon-lado.svg" };
  const svgs = {};
  const carregar = () => Promise.all(Object.entries(ARQ).map(async ([nome, arq]) => {
    if (!svgs[nome]) svgs[nome] = await (await fetch(`/static/icons/${arq}?v=1`)).text();
  }));

  // quadril e ombro (em coordenadas do SVG) de cada personagem
  const JUNTAS = {
    ciel: { quadril: "31 57", ombro: "33 46" },
    blanc: { quadril: "31 57", ombro: "33 46" },
    huckmon: { quadril: "28.6 49", ombro: "34 45" },
  };

  function iniciar(container, { esteira = false } = {}) {
    const cena = document.createElement("div");
    cena.className = "perseguicao";
    cena.setAttribute("role", "img");
    cena.setAttribute("aria-label", window.t ? t("chase") : "Ciel e Blanc correndo atrás do Huckmon");
    cena.innerHTML = `<div class="chao"></div><div class="bando">
      <div class="corredor blanc"></div><div class="corredor ciel"></div><div class="corredor huckmon"></div></div>`;
    container.appendChild(cena);
    let mm = null, parado = false;

    const pronto = carregar().then(() => {
      if (parado) return;
      for (const nome of Object.keys(ARQ)) cena.querySelector(`.${nome}`).innerHTML = svgs[nome];
      mm = gsap.matchMedia();
      mm.add({ normal: "(prefers-reduced-motion: no-preference)", reduzido: "(prefers-reduced-motion: reduce)" }, (ctx) => {
        const bando = cena.querySelector(".bando");
        if (ctx.conditions.reduzido || esteira) gsap.set(bando, { left: "50%", xPercent: -50 });
        if (ctx.conditions.reduzido) {
          return; // sem movimento: o trio parado no meio
        }
        const passo = 0.19;
        for (const nome of Object.keys(ARQ)) {
          const el = cena.querySelector(`.${nome}`);
          const { quadril, ombro } = JUNTAS[nome];
          const atraso = nome === "huckmon" ? 0.05 : nome === "ciel" ? 0.1 : 0;
          // pernas alternadas, braço no ritmo oposto, corpo quicando a cada passo
          gsap.fromTo(el.querySelector(".perna-a"), { rotation: -32 }, { rotation: 32, svgOrigin: quadril, duration: passo, ease: "sine.inOut", repeat: -1, yoyo: true, delay: atraso });
          gsap.fromTo(el.querySelector(".perna-b"), { rotation: 32 }, { rotation: -32, svgOrigin: quadril, duration: passo, ease: "sine.inOut", repeat: -1, yoyo: true, delay: atraso });
          const braco = el.querySelector(".braco");
          if (braco) gsap.fromTo(braco, { rotation: 25 }, { rotation: -25, svgOrigin: ombro, duration: passo, ease: "sine.inOut", repeat: -1, yoyo: true, delay: atraso });
          gsap.to(el, { y: -3, duration: passo / 2, ease: "power1.out", repeat: -1, yoyo: true, delay: atraso });
          el.querySelectorAll(".veu, .orelha, .cachecol").forEach((p, i) =>
            gsap.to(p, { skewY: i % 2 ? -6 : 6, transformOrigin: "100% 50%", duration: 0.25, ease: "sine.inOut", repeat: -1, yoyo: true }));
        }
        // as irmãs se revezam na frente; o Huckmon dá uns pulinhos para escapar
        gsap.to(cena.querySelector(".ciel"), { x: 14, duration: esteira ? 1 : 1.3, ease: "sine.inOut", repeat: -1, yoyo: true });
        gsap.to(cena.querySelector(".blanc"), { x: 10, duration: esteira ? 2 : 1.7, ease: "sine.inOut", repeat: -1, yoyo: true, delay: 0.6 });
        gsap.timeline({ repeat: -1, repeatDelay: esteira ? 0.6 : 1.1 })
          .to(cena.querySelector(".huckmon"), { x: 18, duration: 0.5, ease: "power2.out" })
          .to(cena.querySelector(".huckmon"), { x: 0, duration: 0.9, ease: "sine.inOut" });
        // o bando atravessa a faixa e volta pelo outro lado
        if (!esteira) gsap.fromTo(bando, { x: () => -bando.offsetWidth - 20 }, {
          x: () => cena.offsetWidth + 20, duration: () => (cena.offsetWidth + bando.offsetWidth) / 130,
          ease: "none", repeat: -1, repeatRefresh: true,
        });
        gsap.to(cena.querySelector(".chao"), { backgroundPositionX: "-=24", duration: 0.4, ease: "none", repeat: -1 });
      }, cena);
    });

    return {
      pronto,
      parar() {
        parado = true;
        if (mm) mm.revert();
        cena.remove();
      },
    };
  }
  return { iniciar };
})();
