// a folha cobre a tela inteira, e a ave pousa abaixo da barra de cima e da câmera
(() => {
  const r = window.rasante, velha = r.redimensionar, desce = () => (window.Android ? Android.topo() : 0); removeEventListener('resize', velha);
  r.redimensionar = () => { velha(); r.y += desce(); r.corpo.style.top = r.y - r.tam / 2 + 'px'; r.topo.style.setProperty('--topo', r.y + r.tam * .76 + 'px'); r.sujo = true; r.posicionar(); };      // o balão se põe de novo: o de cima usou a altura sem a barra do celular, e cobria o botão de parar quando o teclado fechava
  r.redimensionar(); addEventListener('resize', r.redimensionar); window.Android && Android.pronta();
})();
