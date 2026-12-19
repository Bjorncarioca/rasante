// Liga a camada (só desenho) à casca: mensagens que chegam, respostas que saem, e onde o mouse é nosso.
(() => {
  const r = window.rasante = new Rasante(document.getElementById('arte'), document.getElementById('raiz'));
  const OCUPADO = new Set(['pensando', 'agindo', 'perguntando', 'pausado']); let estado = '', solido = false;
  // a prévia dos ajustes: voz de mentira para a luz, e um passeio do cursor na velocidade escolhida
  let finge = [];
  function previa(m) {
    finge.forEach(clearTimeout); finge = []; const w = innerWidth, h = innerHeight, em = (ms, f) => finge.push(setTimeout(f, ms));
    if (m.que === 'cursor') {
      r.receber({ tipo: 'estado', estado: 'agindo', texto: 'Assim ele anda' }); const v = m.velocidade || 1, P = [[.3, .62], [.68, .5], [.42, .78]]; let t = 80;
      P.forEach(([x, y], i) => { const ms = (i ? 560 : 260) / v; em(t, () => r.receber({ tipo: 'voar', x: w * x, y: h * y, ms, calma: i > 0 })); em(t + ms, () => r.receber({ tipo: 'clicar', x: w * x, y: h * y })); t += ms + 420; });
    } else {
      r.receber({ tipo: 'estado', estado: 'ouvindo' }); if (m.legenda) r.receber({ tipo: 'legenda', texto: 'Assim aparece o que você fala', fim: true });
      for (let i = 0; i < 80; i++) em(i * 40, () => r.receber({ tipo: 'voz', volume: .35 + .35 * Math.sin(i * .5) ** 2, graves: .4, agudos: .3 }));
    }
  }
  // ele falando: as fitas e as asas seguem o som que está saindo
  const boca = new Tocador((id) => ponte.motor({ tipo: 'tocou', id }), (sim) => { r.receber({ tipo: 'fala', ligada: sim }); if (sim) requestAnimationFrame(mexer); }), mexer = () => { if (boca.falando) { r.receber({ tipo: 'voz', ...boca.nivel() }); requestAnimationFrame(mexer); } };
  ponte.receber((m) => {
    if (m.tipo === 'falar') { boca.tocar(m); return; } if (m.tipo === 'calar') { boca.calar(); return; }
    if (m.tipo === 'previa') { previa(m); return; }
    if (m.tipo === 'mouse') { solido = false; conferir(); return; }      // a casca pediu para conferir de novo onde está o mouse
    if (m.tipo === 'estado') { if (m.estado === 'agindo' && !m.texto && estado === 'agindo') return; estado = m.estado; if (m.texto === '') delete m.texto; }
    r.receber(m); conferir();
  });
  r.aoResponder = (a) => {
    if (a === 'parar') { if (OCUPADO.has(estado) || boca.falando) { boca.calar(); ponte.acao('parar'); estado = 'ouvindo'; r.receber({ tipo: 'estado', estado }); } else ponte.acao('sair'); return; }      // trabalhando: larga o que faz; só ouvindo: fecha
    ponte.acao(a); conferir();
  };
  // o mouse só é nosso em cima dos botões; no resto da tela ele passa direto para o programa de baixo
  const dentro = (x, y) => r.areasClicaveis().some((q) => { const l = q.x ?? q.left, t = q.y ?? q.top, w = q.width ?? q.l ?? q.w, h = q.height ?? q.a ?? q.h; return x >= l - 6 && x <= l + w + 6 && y >= t - 6 && y <= t + h + 6; });
  let ultimo = [-9, -9], desde = 0, limpo = false, deFora = false;      // `deFora`: o mouse já chegou ao nosso botão apertado (arrastava algo no programa dela); `limpo`: ele andou solto em cima do botão
  const marcar = (s) => { if (s !== solido) { solido = s; desde = performance.now(); limpo = deFora = false; ponte.solido(s); } };
  function conferir() { marcar(dentro(...ultimo)); }      // o botão pode sumir debaixo do mouse parado: a camada tem de devolver a tela sem esperar ela mexer a mão
  addEventListener('mousemove', (e) => {
    ultimo = [e.clientX, e.clientY]; conferir(); if (!solido) return;
    if (e.buttons & 1) deFora ||= !apertou && !limpo; else if (performance.now() - desde > 60) { limpo = true; deFora = false; }      // nos primeiros instantes quem conta o movimento é o Electron, e ele sempre diz «solto»
  }); addEventListener('mouseleave', () => marcar(false));
  setInterval(() => { if (solido) conferir(); }, 120);
  // no Windows, depois que a janela some e volta, o Electron engole o «apertar» do botão e só entrega o «soltar» (19/12/2026): da segunda vez que ele abria, nenhum botão da ave respondia ao mouse. O clique que faltou nasce aqui
  let apertou = false, ultimaVez = 0; addEventListener('pointerdown', () => { apertou = true; }, true);
  addEventListener('pointerup', (e) => {
    const veio = apertou || deFora; apertou = deFora = false; if (veio || e.button !== 0 || !e.target?.dispatchEvent) return;
    const dois = e.timeStamp - ultimaVez < 400, k = { bubbles: true, cancelable: true, view: window, detail: dois ? 2 : 1, clientX: e.clientX, clientY: e.clientY }; ultimaVez = dois ? 0 : e.timeStamp;
    if (e.target.matches('input,textarea')) e.target.focus(); e.target.dispatchEvent(new MouseEvent('click', k)); if (dois) e.target.dispatchEvent(new MouseEvent('dblclick', k));
  }, true);
  addEventListener('keydown', (e) => { if (e.key !== 'Escape') return; if (r.estado === 'digitando') r.largarCaixa(); else ponte.acao('fim-digitar'); });
})();
