// O fluxo: cada pedido é uma rota, da fala até o fim, num quadro em que se anda e se aproxima. Escolher um pedido mostra os detalhes; «Rever o voo» faz o passarinho passar por tudo de novo, no tempo em que aconteceu.
const FX = { dia: '', rotas: [], z: 1, x: 40, y: 30, escolhida: -1, sobre: -1, voo: null, ajustado: false }, quadro = $('quadro'), pincel = quadro.getContext('2d'), ALTO = 92, VAO = 44;
const passaro = new Image(); passaro.src = '../../marca/oficial/rasante-simbolo-pequeno.svg'; passaro.onload = () => aba === 'fluxo' && riscar();
// a logo de quem decidiu, desenhada dentro da parada
const LOGOS = {}, logoDe = (id) => { if (!id || !(typeof LISTA === 'undefined' ? [] : LISTA).some((p) => p.id === id)) return null; if (!LOGOS[id]) { LOGOS[id] = new Image(); LOGOS[id].onload = () => aba === 'fluxo' && riscar(); LOGOS[id].src = `logos/${id}.svg`; } return LOGOS[id]; };
const deQuem = (l) => l.prov || (/^claude/.test(l.ia || '') ? 'claude' : /^gpt/.test(l.ia || '') ? 'codex' : '');      // linha antiga do diário não guardava o provedor
// que tipo de coisa foi feita, pela palavra com que o motor conta
const TIPO = [[/^abri/, 'abrir'], [/^cliquei|^entrei|^toquei/, 'clicar'], [/^digitei|^escrevi/, 'escrever'], [/^rolei|^trouxe|^achei/, 'procurar'], [/^baixei/, 'baixar'], [/^perguntei|^fiz uma pergunta/, 'perguntar'], [/^apertei|^tecl/, 'tecla'], [/^você pegou/, 'pausa'], [/^aprendi/, 'aprender']];
const ICONE = {
  abrir: 'M8 5H5v14h14v-3M12 4h8v8M20 4l-9 9', clicar: 'M6 4l12 7-5 1.5-2.5 5z', escrever: 'M4 20l1-4L16 5l3 3L8 19zM14 7l3 3', procurar: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13M15.5 15.500L20 20', baixar: 'M12 4v11M7 11l5 5 5-5M5 20h14', perguntar: 'M9 9a3 3 0 1 1 4.5 2.600c-1 .6-1.5 1.2-1.5 2.400M12 18v.1', tecla: 'M3 7h18v10H3zM7 14h10M7 10.500h.1M11 10.500h.1M15 10.500h.1', pausa: 'M9 5v14M15 5v14', aprender: 'M6 4h12v16l-6-4-6 4z', outro: 'M5 12h14',
};
const IAS = [[/haiku/i, 'Haiku'], [/sonnet/i, 'Sonnet'], [/opus/i, 'Opus'], [/luna/i, 'Codex Luna'], [/astra/i, 'Codex Astra']], nomeIA = (m) => IAS.find(([r]) => r.test(m))?.[1] || String(m || 'IA').split(/[/:]/).pop().slice(0, 22);
const FIM = { feito: ['feito', '#86dcae'], 'não era comigo': ['não era comigo', '#c9b9e3'], 'você mandou parar': ['você mandou parar', '#ffc36b'], 'a IA não respondeu': ['a IA não respondeu', '#ff9c85'], 'me atrapalhei': ['se atrapalhou', '#ff9c85'], 'janela protegida': ['janela protegida', '#ffc36b'], parei: ['parou', '#ffc36b'] };
const medir = (t, f) => { pincel.font = f; return pincel.measureText(t).width; }, LETRA = '14.5px "Segoe UI Variable Text","Segoe UI",sans-serif', LETRA2 = '13px "Segoe UI Variable Text","Segoe UI",sans-serif', TITULO = '600 17px Outfit,"Segoe UI",sans-serif';
const caber = (t, f, w) => { if (medir(t, f) <= w) return t; let a = t; while (a.length > 1 && medir(a + '…', f) > w) a = a.slice(0, -1); return a.trimEnd() + '…'; };

// os pedidos do dia viram rotas: {y, nos: [{tipo, texto, x, w, t}], linha}. `t`: quando aconteceu, em milésimos desde a fala
function montarFluxo() {
  const d = dias.find((x) => x.dia === FX.dia) || dias[0]; FX.dia = d?.dia || ''; FX.rotas = []; FX.titulos = []; let y = 26;
  for (const a of atividades(d?.linhas || [])) {
    FX.titulos.push({ y, texto: a.nome, hora: `${hora(a.ini)}, ${plural(a.n, 'pedido', 'pedidos')}` }); y += 34;
    for (const l of a.linhas) {
      const no = (tipo, texto, t, larg = 190) => ({ tipo, t, texto: caber(texto, LETRA, larg), w: Math.ceil(medir(caber(texto, LETRA, larg), LETRA)) + (tipo === 'fala' ? 32 : 52) }), f = FIM[l.fim] || [l.fim || 'sem resposta', '#c9b9e3'], nos = [no('fala', `«${l.disse}»`, 0, 330)];
      nos.push(l.quem === 'IA' || l.ia ? { ...no('ia', nomeIA(l.ia), (l.ms || 900) * .6), prov: deQuem(l) } : no('direto', 'na hora, sem IA', (l.ms || 300) * .6));
      (l.fez || []).forEach((x, i) => nos.push(no(TIPO.find(([r]) => r.test(x))?.[1] || 'outro', maiuscula(x), l.t?.[i] ?? (l.ms || 600) + i * 700)));
      nos.push({ ...no('fim', f[0] + (l.dura || l.ms ? `, ${((l.dura || l.ms) / 1000).toFixed(1).replace('.', ',')} s` : ''), l.dura || (nos.at(-1).t + 300)), cor: f[1] }); let x = 0; for (const n of nos) { n.x = x; x += n.w + VAO; } FX.rotas.push({ y, nos, linha: l, w: x - VAO, atividade: FX.titulos.length - 1 }); y += ALTO;
    }
    y += 26;
  }
  FX.h = y; FX.w = Math.max(600, ...FX.rotas.map((r) => r.w)); FX.escolhida = Math.min(FX.escolhida, FX.rotas.length - 1);
}
const meio = (r) => r.y + 24;
function riscar() {
  const k = devicePixelRatio || 1, W = quadro.clientWidth, H = quadro.clientHeight, c = pincel; if (!W) return; if (quadro.width !== Math.round(W * k) || quadro.height !== Math.round(H * k)) { quadro.width = Math.round(W * k); quadro.height = Math.round(H * k); }
  c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, W, H); const p = 28 * FX.z; c.fillStyle = '#34224f'; if (p > 12) for (let x = ((FX.x % p) + p) % p; x < W; x += p) for (let y = ((FX.y % p) + p) % p; y < H; y += p) c.fillRect(x, y, 1.4, 1.4);      // a malha dá a noção de quanto se andou
  c.translate(FX.x, FX.y); c.scale(FX.z, FX.z); c.textBaseline = 'middle'; const ve = (y, h) => y * FX.z + FX.y < H && (y + h) * FX.z + FX.y > 0;
  for (const t of FX.titulos || []) if (ve(t.y, 30)) { c.font = TITULO; c.fillStyle = '#f7f1ff'; c.fillText(t.texto, 0, t.y + 10); const w = c.measureText(t.texto).width; c.font = LETRA2; c.fillStyle = '#c9b9e3'; c.fillText(t.hora, w + 14, t.y + 11); }
  FX.rotas.forEach((r, i) => {
    if (!ve(r.y - 10, ALTO)) return; const viva = i === FX.escolhida, perto = viva || i === FX.sobre, y = meio(r);
    for (let j = 0; j < r.nos.length - 1; j++) { const a = r.nos[j], b = r.nos[j + 1], x1 = a.x + a.w, x2 = b.x; c.beginPath(); c.moveTo(x1 + 4, y); c.bezierCurveTo(x1 + 16, y + 13, x2 - 16, y + 13, x2 - 4, y); c.setLineDash(viva ? [] : [2, 6]); c.lineCap = 'round'; c.lineWidth = viva ? 2.6 : 2; c.strokeStyle = viva ? '#ff8d72' : '#8a72b8'; c.stroke(); } c.setLineDash([]);
    r.nos.forEach((n) => {
      c.beginPath(); c.roundRect(n.x, r.y, n.w, 48, n.tipo === 'fala' ? [16, 16, 16, 4] : 12); c.fillStyle = n.tipo === 'fala' ? (perto ? '#3a2462' : '#2f1c52') : n.tipo === 'ia' ? '#3a2a78' : '#1d1034'; c.fill(); c.lineWidth = viva ? 1.8 : 1.2; c.strokeStyle = viva ? '#ff8d72' : n.tipo === 'ia' ? '#9b86ff' : perto ? '#b7a0e0' : '#57417b'; c.stroke();
      let x = n.x + 16; const lg = n.tipo === 'ia' && logoDe(n.prov); if (lg?.complete && lg.naturalWidth) { c.drawImage(lg, n.x + 13, r.y + 14, 20, 20); x = n.x + 41; } else if (n.tipo !== 'fala') { c.save(); c.translate(n.x + 12, r.y + 13); c.scale(.92, .92); c.strokeStyle = n.cor || (n.tipo === 'ia' ? '#c9bcff' : '#ffc36b'); c.fillStyle = c.strokeStyle; c.lineWidth = 1.9; c.lineJoin = c.lineCap = 'round'; if (n.tipo === 'fim') { c.beginPath(); c.arc(12, 12, 5, 0, 7); c.fill(); } else if (n.tipo === 'ia') c.stroke(new Path2D('M12 3l2 6.5 6.5 2-6.5 2L12 20l-2-6.5-6.5-2 6.5-2z')); else if (n.tipo === 'direto') c.stroke(new Path2D('M13 3L5 13h6l-1 8 8-11h-6z')); else c.stroke(new Path2D(ICONE[n.tipo])); c.restore(); x = n.x + 40; }
      c.font = LETRA; c.fillStyle = n.tipo === 'fim' ? '#e7dcf8' : '#f7f1ff'; c.fillText(n.texto, x, r.y + 25);
    });
  });
  if (FX.voo) { const r = FX.rotas[FX.voo.i], { x, y, giro } = FX.voo.p; c.save(); c.translate(x, y); c.rotate(giro); c.shadowColor = '#ff7a5c'; c.shadowBlur = 18; if (r && passaro.complete) c.drawImage(passaro, -22, -26, 46, 46); c.restore(); }
}
// o passarinho refaz a rota: para em cada parada o tempo que aquilo levou, encurtado para caber em poucos segundos
function rever() {
  const r = FX.rotas[FX.escolhida]; if (!r) return; cancelAnimationFrame(FX.voo?.q); const total = Math.max(1, r.nos.at(-1).t), dura = Math.min(7000, Math.max(2600, total)), y = meio(r) - 6, parado = matchMedia('(prefers-reduced-motion: reduce)').matches, t0 = performance.now(), v = FX.voo = { i: FX.escolhida, p: { x: 0, y, giro: 0 } };
  const horas = r.nos.map((n, i) => .12 * i / r.nos.length + .88 * n.t / total), onde = (n) => n.x + n.w / 2;
  const passo = (agora) => {
    const k = parado ? 1 : Math.min(1, (agora - t0) / dura); let j = 0; while (j < horas.length - 2 && k > horas[j + 1]) j++; const a = r.nos[j], b = r.nos[j + 1], q = Math.min(1, Math.max(0, (k - horas[j]) / Math.max(.001, horas[j + 1] - horas[j]))), e = q < .5 ? 4 * q ** 3 : 1 - (-2 * q + 2) ** 3 / 2, x = onde(a) + (onde(b) - onde(a)) * e, arco = Math.sin(Math.PI * e) * 30;
    v.p = { x, y: y - 24 - arco, giro: e > 0 && e < 1 ? -.35 * Math.cos(Math.PI * e) : 0 }; const W = quadro.clientWidth, px = x * FX.z + FX.x; if (px > W - 120) FX.x -= px - W + 120; if (px < 90) FX.x += 90 - px; riscar(); if (k < 1 && FX.voo === v && aba === 'fluxo') v.q = requestAnimationFrame(passo); else setTimeout(() => { if (FX.voo === v) { FX.voo = null; riscar(); } }, 700);
  }; v.q = requestAnimationFrame(passo);
}
function escolher(i, levar) {
  FX.escolhida = i; FX.voo = null; const r = FX.rotas[i], d = $('fluxoDetalhe'); d.hidden = !r; if (!r) return riscar(); const l = r.linha, t = novo('div');
  t.append(novo('b', '', l.disse), novo('p', '', [l.h.slice(0, 5), l.onde, l.quem === 'IA' || l.ia ? nomeIA(l.ia) : 'na hora, sem IA', l.ms != null ? `começou em ${(l.ms / 1000).toFixed(1).replace('.', ',')} s` : ''].filter(Boolean).join(', ')), novo('p', '', (l.fez || []).join(', ') || l.fim || '')); const b = novo('div', 'sim'); b.append(botao('b', 'Rever o voo', rever)); if (!l.disse.includes('•')) b.append(botao('b2', 'Pedir de novo', () => pedir(l.disse))); d.replaceChildren(t, b);
  if (levar) { const H = quadro.clientHeight, y = r.y * FX.z + FX.y; if (y < 40 || y > H - 90) FX.y += H / 2 - y; } riscar();
}
function ajustar() { const W = quadro.clientWidth, H = quadro.clientHeight; FX.z = Math.max(.35, Math.min(1, (W - 60) / FX.w, FX.h < H * 1.6 ? (H - 40) / FX.h : 1)); FX.x = 30; FX.y = 20; riscar(); }
function aproximar(k, x = quadro.clientWidth / 2, y = quadro.clientHeight / 2) { const z = Math.max(.25, Math.min(2.2, FX.z * k)); FX.x = x - (x - FX.x) * z / FX.z; FX.y = y - (y - FX.y) * z / FX.z; FX.z = z; riscar(); }
function pintarFluxo() {
  const s = $('fluxoDia'); s.replaceChildren(...dias.map((d) => new Option(maiuscula(new Date(d.dia + 'T12:00').toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' })), d.dia))); montarFluxo(); s.value = FX.dia; const vazio = !FX.rotas.length; $('fluxoVazio').hidden = !vazio; $('fluxoVazio').textContent = cfg.diario === false ? 'O diário está desligado em Ajustes: sem ele, não há fluxo para mostrar.' : 'Nenhum pedido ainda. Cada coisa que você pedir vira uma rota aqui.'; for (const i of ['quadro', 'fluxoBotoes', 'fluxoDia']) $(i).hidden = vazio;
  quadro.setAttribute('aria-label', `${plural(FX.rotas.length, 'pedido', 'pedidos')} em ${maiuscula(s.selectedOptions[0]?.textContent || '')}. Setas para cima e para baixo escolhem um pedido; Enter revê o voo.`); if (!FX.ajustado && !vazio) { FX.ajustado = true; FX.z = .88; FX.x = 26; FX.y = 14; if (FX.escolhida < 0) FX.escolhida = FX.rotas.length - 1; const u = FX.rotas[FX.escolhida].y, H = quadro.clientHeight; if (u * FX.z > H - 110) FX.y = H - 110 - u * FX.z; } escolher(FX.escolhida);      // abre no último pedido, num tamanho que se lê; «Ver tudo» afasta
}
function verFluxo(dia, h) { FX.dia = dia; FX.ajustado = false; mostrar('fluxo'); montarFluxo(); escolher(FX.rotas.findIndex((r) => r.linha.h === h), true); }
$('fluxoDia').onchange = () => { FX.dia = $('fluxoDia').value; FX.escolhida = -1; FX.ajustado = false; pintarFluxo(); };
$('fluxoMais').onclick = () => aproximar(1.25); $('fluxoMenos').onclick = () => aproximar(.8); $('fluxoTudo').onclick = ajustar;
const alvo = (e) => { const b = quadro.getBoundingClientRect(), y = (e.clientY - b.top - FX.y) / FX.z, x = (e.clientX - b.left - FX.x) / FX.z; return FX.rotas.findIndex((r) => y >= r.y - 6 && y <= r.y + 56 && x >= -8 && x <= r.w + 8); };
let arrasta = null;
quadro.onpointerdown = (e) => { arrasta = { x: e.clientX, y: e.clientY, fx: FX.x, fy: FX.y, andou: false }; quadro.setPointerCapture(e.pointerId); };
quadro.onpointermove = (e) => { if (arrasta) { const dx = e.clientX - arrasta.x, dy = e.clientY - arrasta.y; if (Math.abs(dx) + Math.abs(dy) > 4) arrasta.andou = true; if (arrasta.andou) { FX.x = arrasta.fx + dx; FX.y = arrasta.fy + dy; quadro.style.cursor = 'grabbing'; riscar(); } } else { const i = alvo(e); if (i !== FX.sobre) { FX.sobre = i; quadro.style.cursor = i < 0 ? 'grab' : 'pointer'; riscar(); } } };
quadro.onpointerup = (e) => { if (arrasta && !arrasta.andou) escolher(alvo(e)); arrasta = null; quadro.style.cursor = 'grab'; };
quadro.addEventListener('wheel', (e) => { e.preventDefault(); if (e.ctrlKey) { const b = quadro.getBoundingClientRect(); aproximar(Math.exp(-e.deltaY / 300), e.clientX - b.left, e.clientY - b.top); } else { FX.x -= e.shiftKey ? e.deltaY : e.deltaX; FX.y -= e.shiftKey ? 0 : e.deltaY; riscar(); } }, { passive: false });
quadro.onkeydown = (e) => { const n = FX.rotas.length; if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); escolher(Math.max(0, Math.min(n - 1, FX.escolhida + (e.key === 'ArrowDown' ? 1 : -1))), true); } else if (e.key === 'Enter') rever(); else if (e.key === '+' || e.key === '=') aproximar(1.25); else if (e.key === '-') aproximar(.8); else if (e.key === '0') ajustar(); };
new ResizeObserver(() => aba === 'fluxo' && riscar()).observe(quadro); document.fonts?.ready.then(() => aba === 'fluxo' && pintarFluxo());
DESENHOS.fluxo = pintarFluxo;
