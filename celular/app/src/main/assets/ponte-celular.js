// A mesma conversa que a camada tem com a casca do computador, agora com o Android.
window.ponte = { receber(f) { window.receba = f; }, acao(a) { window.Android && Android.acao(String(a)); }, solido() {}, motor() {} };      // motor: o aviso de fala tocada; no celular quem fala é o Android (Boca.java)
// onde o dedo é nosso: só em cima dos botões que estão à vista
setInterval(() => {
  if (!window.rasante || !window.Android) return;
  const q = document.querySelector('.r-topo'), l = window.rasante.areasClicaveis().filter((r) => r.width > 4 && r.height > 4 && !(q && +getComputedStyle(q).opacity < .5 && r.y < 160));
  Android.areas(JSON.stringify(l.map((r) => [r.x, r.y, r.width, r.height].map(Math.round))));
}, 160);
