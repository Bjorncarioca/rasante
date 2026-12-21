// O painel do Rasante. Só fala com a casca pela `ponte`: quem quiser mostrar este painel em outro lugar (o Admin) entrega outra `ponte` com as mesmas funções.
const CAMPO = { diario: 'diario2', abertura: 'aberturaLigada' }, C = ['velocidade', 'abertura', 'veu', 'legenda', 'pronto', 'gravar', 'chamar', 'so_eu', 'diario', 'aprender', 'falar', 'voz_rapidez', 'sem_mouse', 'privado', 'autonomia', 'falar_tudo', 'contas_ia'], el = (k) => $(CAMPO[k] || k);
const ABAS = ['inicio', 'penas', 'agenda', 'fluxo', 'diario', 'rotinas', 'sites', 'memoria', 'senhas', 'ia', 'voz', 'ajustes', 'passeio'], DESENHOS = {}, OUVINTES = [];      // cada tela mora no seu arquivo: lá ela diz como se desenha e o que quer ouvir do motor
let abrir; const pronto = new Promise((r) => { abrir = r; });      // os ajustes já foram lidos
let cfg = {}, tecla = '', sabe = {}, dias = [], aba = '';

// ── avisos ──
let somem;
function avisar(texto, desfazer) {
  const a = $('aviso'); a.replaceChildren(novo('span', '', texto)); if (desfazer) a.append(botao('', 'Desfazer', () => { a.classList.remove('v'); desfazer(); }));
  a.classList.add('v'); clearTimeout(somem); somem = setTimeout(() => a.classList.remove('v'), desfazer ? 12000 : 3200);
  if (desfazer && document.activeElement === document.body) a.lastElementChild.focus({ preventScroll: true });      // quem usa o teclado cai no «Desfazer», e não no nada
}

// ── o que ele sabe: o que ela escreveu aqui, por cima do que ensinou falando, por cima do que ele aprendeu com o uso ──
const linhas = (t) => String(t || '').split('\n').map((l) => l.trim()).filter(Boolean), dupla = (l) => { const i = l.indexOf('='); return [l.slice(0, i).trim(), l.slice(i + 1).trim()]; };
const lista = {
  sites: () => linhas(cfg.sites).map(dupla).filter(([n, u]) => n && u).map(([nome, url]) => ({ nome, url, de: 'mao' })),
  rotinas: () => linhas(cfg.rotinas).map(dupla).map(([nome, p]) => ({ nome, passos: p.split(/[;,]/).map((x) => x.trim()).filter(Boolean), de: 'mao' })).filter((x) => x.nome && x.passos.length),
  recados: () => linhas(cfg.instrucoes).map((t) => ({ texto: t.replace(/^- /, ''), de: 'mao' })), palavras: () => [],      // «quando eu falo ideia, é IDE»: só se ensina falando; aqui se vê e se tira
};
const escrita = {
  sites: (l) => ({ sites: l.map((x) => `${x.nome} = ${x.url}`).join('\n') }), rotinas: (l) => ({ rotinas: l.map((x) => `${x.nome} = ${x.passos.join('; ')}`).join('\n') }), recados: (l) => ({ instrucoes: l.map((x) => x.texto).join('\n') }), palavras: () => ({}),
};
const chave = (tipo, x) => `${tipo.slice(0, -1)}:${pal(x.nome || x.texto)}`, agoraS = () => Math.floor(Date.now() / 1000);
function valendo(tipo) {
  const meus = lista[tipo](), ja = new Set(meus.map((x) => chave(tipo, x)));
  return [...meus, ...(sabe[tipo] || []).filter((x) => { const c = chave(tipo, x), f = Math.max(Number(cfg.fora?.[c] || 0), Number(sabe.fora?.[c] || 0)); return !ja.has(c) && !(f && Number(x.desde || 0) <= f); })];
}
const ORIGEM = { mao: 'você escreveu', voz: 'você ensinou falando', uso: 'aprendido com o uso' };
const passoCurto = (p) => maiuscula(p.replace(/^(?:abre|abra|abrir)\s+(?:(?:o|a|os|as|no|na)\s+)?/i, ''));
const rota = (passos) => { const u = novo('ol', 'rota'); u.append(...passos.map((p) => novo('li', '', passoCurto(p)))); return u; };
async function guardar(parte) { const r = await ponte.gravarConfig(parte); cfg = r.cfg; tecla = cfg.atalho; return r; }
// some da lista dela e, se ele aprendeu sozinho, não volta sozinho
async function tirar(tipo, x, dizer) {
  const c = chave(tipo, x), { sites, rotinas, instrucoes, fora } = cfg, antes = { sites, rotinas, instrucoes, fora, agenda: cfg.agenda }, agenda = { ...cfg.agenda }; if (tipo === 'rotinas') delete agenda[nomeAgenda(x)];
  await guardar({ ...escrita[tipo](lista[tipo]().filter((y) => chave(tipo, y) !== c)), fora: { ...fora, [c]: agoraS() + 1 }, agenda }); pintar();
  avisar(dizer, async () => { await guardar(antes); pintar(); });
}
const pedir = async (t, rotina) => { if (!await ponte.pedir(t, rotina)) avisar('Não deu para pedir agora.'); };

// ── a navegação ──
function mostrar(a) {
  aba = ABAS.includes(a) ? a : 'inicio';
  for (const b of TODOS('nav button')) { const s = b.dataset.a === aba; b.setAttribute('aria-selected', s); b.tabIndex = s ? 0 : -1; $(b.dataset.a).hidden = !s; if (s) b.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
  document.querySelector('main').scrollTo(0, 0); if (aba === 'passeio') passo(0); atualizar();
}
TODOS('nav button').forEach((b, i, l) => {
  b.onclick = () => mostrar(b.dataset.a);
  b.onkeydown = (e) => { const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); const n = l[(i + d + l.length) % l.length]; mostrar(n.dataset.a); n.focus(); } };
});
let era = '';
async function atualizar() {
  const s = await ponte.situacao(), e = $('situacao'); [sabe, dias, cfg, resumo, uso] = await Promise.all([ponte.aprendido(), ponte.diario(), ponte.lerConfig(), ponte.resumo(), ponte.uso()]);
  for (const k of C) if (document.activeElement !== el(k)) { if (el(k).type === 'checkbox') el(k).checked = cfg[k]; else el(k).value = cfg[k]; }      // a bandeja também muda ajustes
  e.className = 'situacao ' + (s.aberto ? 'voa' : cfg.chamar && s.escuta?.ligada ? 'ouve' : '');
  e.lastElementChild.textContent = s.aberto ? 'Trabalhando com você' : !s.motor && cfg.pronto ? 'Ligando…' : cfg.chamar && s.escuta?.ligada ? 'Esperando «Rasante, ativar»' : cfg.chamar && s.escuta?.porque ? `Microfone parado: ${s.escuta.porque}` : comoAbrir();
  pintarMinhaVoz(s.voz);
  const agora = JSON.stringify([aba, sabe, dias, cfg, uso, (aba === 'inicio' || aba === 'agenda') && new Date().getHours() * 60 + new Date().getMinutes()]); if (agora !== era && !(document.activeElement?.closest('main') && /^(?:INPUT|SELECT|TEXTAREA)$/.test(document.activeElement.tagName) && $(aba).contains(document.activeElement))) { era = agora; pintar(); }
}
const pintar = () => { const f = document.activeElement, onde = f?.closest?.('main') && f.getAttribute('aria-label'); desenhar(); if (onde && !document.contains(f)) TODOS('main [aria-label]').find((x) => x.getAttribute('aria-label') === onde)?.focus(); };
const desenhar = () => DESENHOS[aba]?.();

// ── início: o voo de hoje. Cada pedido é uma descida até o chão; o passarinho está na hora de agora; a rotina com hora marcada espera adiante ──
const hojeEm = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const segundos = (h) => { const [a, b, c] = String(h || '').split(':').map(Number); return a * 3600 + b * 60 + (c || 0); };
const CEUS = [[0, '#0b0720', '#1e1145', '#3b1c62'], [5, '#150b33', '#5b2768', '#c2566f'], [7, '#33184f', '#b04a7e', '#ffab74'], [10, '#3b2268', '#7a4aa6', '#e58fa0'], [16, '#34194f', '#a83f83', '#ff9564'], [18, '#1f0f3e', '#86307d', '#ff7a5c'], [20, '#0f0829', '#2b1556', '#6a2c74']];
function voo(pedidos, agora) {
  const c = $('ceu'), W = c.clientWidth, H = c.clientHeight; if (!W) return;
  const chao = H - 58, x = (s) => 36 + (W - 72) * s / 86400, ja = agora.getHours() * 3600 + agora.getMinutes() * 60, aqui = x(ja), cor = CEUS.findLast((k) => agora.getHours() >= k[0]);
  const s = svg('svg', { viewBox: `0 0 ${W} ${H}`, role: 'group', 'aria-label': `O voo de hoje: ${plural(pedidos.length, 'pedido', 'pedidos')}` });
  const d = svg('defs'), g = svg('linearGradient', { id: 'gc', x1: 0, y1: 0, x2: 0, y2: 1 }), r = svg('linearGradient', { id: 'gr', gradientUnits: 'userSpaceOnUse', x1: x(Math.max(0, ja - 21600)), y1: 0, x2: aqui + .1, y2: 0 });
  [[0, cor[1]], [.55, cor[2]], [.82, cor[3]]].forEach(([o, k]) => g.append(svg('stop', { offset: o, 'stop-color': k }))); [[0, '#ffffff', .22], [1, '#fff3dc', 1]].forEach(([o, k, p]) => r.append(svg('stop', { offset: o, 'stop-color': k, 'stop-opacity': p })));
  d.append(g, r); s.append(d, svg('rect', { width: W, height: H, fill: 'url(#gc)' }));
  const serra = (base, alto, anda, fase, tom) => { let p = `M0 ${H}L0 ${base}`; for (let i = 0; i <= W + anda; i += anda) { const k = i / 100 + fase; p += `L${i} ${(base - alto * (.5 + .32 * Math.sin(k * .83) + .18 * Math.sin(k * 2.1 + 1))).toFixed(1)}`; } return svg('path', { d: p + `L${W + anda} ${H}Z`, fill: tom }); };
  s.append(serra(chao + 12, 62, 12, 2, '#2a1150'), serra(chao + 26, 34, 9, 7, '#1d0c39'));
  const feixes = new Map(); for (const p of pedidos) { const k = Math.round(segundos(p.h) / 600); if (!feixes.has(k)) feixes.set(k, []); feixes.get(k).push(p); }      // os pedidos de cada dez minutos viram uma descida só
  const onde = (k) => Math.min(x(k * 600), aqui), centros = [...feixes.keys()].map(onde), y = (px) => chao - 74 + 6 * Math.sin(px / 46) + 66 * (1 - centros.reduce((a, q) => a * (1 - Math.exp(-(((px - q) / 15) ** 2))), 1));
  let p = `M${x(0)} ${y(x(0)).toFixed(1)}`; for (let i = x(0) + 3; i < aqui; i += 3) p += `L${i.toFixed(1)} ${y(i).toFixed(1)}`; p += `L${aqui.toFixed(1)} ${y(aqui).toFixed(1)}`;
  s.append(svg('path', { d: p, fill: 'none', stroke: 'url(#gr)', 'stroke-width': 2.4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }));
  if (aqui + 40 < x(86400)) s.append(svg('path', { d: `M${aqui + 38} ${y(aqui)}H${x(86400)}`, fill: 'none', stroke: '#fff', 'stroke-opacity': .34, 'stroke-width': 2, 'stroke-dasharray': '1 9', 'stroke-linecap': 'round' }));
  const ponto = (px, py, cheio, hora, texto) => {
    const n = svg('g', { class: 'ponto', tabindex: 0, role: 'img', 'aria-label': `${hora}: ${texto}` }), t = $('dica');
    n.append(svg('circle', { cx: px, cy: py, r: 17, fill: 'transparent' }), svg('circle', { class: 'miolo', cx: px, cy: py, r: 5.5, fill: cheio ? '#ffc36b' : '#2a1150', stroke: cheio ? '#1d0c39' : '#fff', 'stroke-width': 2 }));
    const ver = () => { t.replaceChildren(novo('time', '', hora), document.createTextNode(texto)); t.hidden = false; t.style.left = Math.max(12, Math.min(W - t.offsetWidth - 12, px - t.offsetWidth / 2)) + 'px'; t.style.top = Math.max(8, py - t.offsetHeight - 16) + 'px'; }, sumir = () => { t.hidden = true; };
    n.addEventListener('mouseenter', ver); n.addEventListener('focus', ver); n.addEventListener('mouseleave', sumir); n.addEventListener('blur', sumir); return n;
  };
  for (const [k, l] of feixes) { const u = l.at(-1); s.append(ponto(onde(k), y(onde(k)), true, u.h.slice(0, 5), l.length > 1 ? `${u.disse} (e mais ${l.length - 1})` : u.disse)); }
  for (const [n, q] of Object.entries(cfg.agenda || {})) { const m = /(uteis|todos) (\d\d):(\d\d)/.exec(q), t = m && m[2] * 3600 + m[3] * 60; if (m && t > ja && !(m[1] === 'uteis' && [0, 6].includes(agora.getDay()))) s.append(ponto(x(t), y(aqui), false, `${m[2]}:${m[3]}`, `${maiuscula(n)}, sozinha`)); }
  for (const c2 of compromissosDe(agora)) if (c2.ini > ja) s.append(ponto(x(c2.ini), y(aqui), false, hora(c2.ini), `${maiuscula(c2.nome)}, sozinho`));
  for (const h of [0, 6, 12, 18, 24]) { const t = svg('text', { x: x(h * 3600), y: H - 34, fill: '#e9ddff', 'fill-opacity': .82, 'font-size': 12.5, 'text-anchor': h === 0 ? 'start' : h === 24 ? 'end' : 'middle' }); t.textContent = `${h}h`; s.append(t); }
  const b = svg('g', { transform: `translate(${aqui} ${y(aqui)})` }), av = svg('g', { class: 'ave' }); av.append(svg('image', { href: '../../marca/oficial/rasante-simbolo-pequeno.svg', x: -10, y: -30, width: 44, height: 44 })); b.append(av); s.append(b); c.replaceChildren(s); $('dica').hidden = true;
}
function pintarInicio() {
  const h = new Date(), pedidos = (dias.find((d) => d.dia === hojeEm(h))?.linhas || []).slice().reverse(), ms = pedidos.map((l) => l.ms).filter(Number.isFinite).sort((a, b) => a - b), n = pedidos.length;
  $('hoje').textContent = n ? `${plural(n, 'pedido', 'pedidos')} hoje` : 'Pronto para o primeiro pedido';
  $('hoje2').textContent = n ? (ms.length ? `Na maioria das vezes, ele começou a agir em ${(ms[ms.length >> 1] / 1000).toFixed(1).replace('.', ',')} s.` : 'Passe o mouse nos pontos para rever.') : cfg.chamar ? 'Diga «Rasante, ativar» e peça.' : `${comoAbrir()} e peça.`;
  voo(pedidos, h);
  const ro = valendo('rotinas');
  $('rapidas').replaceChildren(...ro.slice(0, 5).map((r) => { const b = botao('rapida', null, () => pedir(r.nome, true), `Fazer agora: ${r.nome}`); b.append(novo('b', '', maiuscula(r.nome)), novo('span', '', r.passos.map(passoCurto).join(', '))); return b; }));
  if (!ro.length) $('rapidas').append(novo('p', 'vazio', 'Nenhuma ainda. Diga «cria a rotina reunião: abre o Meet e abre a agenda».'));
  const junta = (tipo, diz) => valendo(tipo).filter((x) => x.de !== 'mao').map((x) => ({ tipo, x, t: diz(x) })), nov = [...junta('recados', (x) => x.texto), ...junta('sites', (x) => `«Abre ${x.nome}»`)].sort((a, b) => (b.x.de === 'voz') - (a.x.de === 'voz') || b.x.desde - a.x.desde || (b.x.dias || 0) - (a.x.dias || 0));
  $('novidades').replaceChildren(...nov.slice(0, 6).map((v) => { const l = novo('li'); l.append(novo('p', '', v.t), botao('t', 'Tirar', () => tirar(v.tipo, v.x, 'Tirei.'), `Tirar ${v.t}`), novo('small', '', maiuscula(v.x.dias ? `usado em ${plural(v.x.dias, 'dia', 'dias')}` : ORIGEM[v.x.de]))); return l; }));
  if (nov.length > 6) { const l = novo('li'); l.append(botao('t', `Ver tudo (${nov.length})`, () => mostrar(nov.every((v) => v.tipo === 'recados') ? 'memoria' : 'sites'))); $('novidades').append(l); }
  if (!nov.length) $('novidades').append(novo('li', 'vazio', cfg.aprender ? 'Ele está olhando o que você usa. Em poucos dias aparece aqui.' : 'Nada ainda.'));
  $('convite').replaceChildren(); const convidar = (titulo, texto, ...bs) => { const k = novo('div', 'convite'), t = novo('div'), a = novo('div', 'sim'); t.append(novo('h2', '', titulo), novo('p', '', texto)); a.append(...bs); k.append(t, a); $('convite').append(k); };
  const manha = ro.find((r) => pal(r.nome) === 'bom dia');
  if (cfg.aprender === false) {
    convidar('Quer que ele preencha tudo?', 'O Rasante monta suas rotinas e dá nome aos seus sites pelo que você já abre todo dia. Ele olha o endereço, o título e a hora das páginas no histórico do navegador, só neste computador. Banco e página de senha ficam de fora.', botao('b', 'Pode preencher', async () => { await guardar({ aprender: true }); $('aprender').checked = true; avisar('Olhando o que você usa…'); pintar(); }));
  } else if (manha && !nomeAgenda(manha) && !cfg.fora?.['convite:bom dia']) {
    const dispensar = () => ({ fora: { ...cfg.fora, 'convite:bom dia': agoraS() } });
    convidar('Começar o dia sem pedir?', `Quando você mexer no computador de manhã, ele abre ${manha.passos.map(passoCurto).join(', ').replace(/, ([^,]*)$/, ' e $1')}.`,
      botao('b', 'Pode abrir', async () => { await guardar({ ...dispensar(), agenda: { ...cfg.agenda, [manha.nome]: 'ligar' } }); avisar('Feito. Começa amanhã.'); pintar(); }), botao('b2', 'Agora não', async () => { await guardar(dispensar()); pintar(); }));
  }
  const conta = new Map(); for (const d of dias) for (const [k, t] of new Map(d.linhas.toReversed().map((l) => [pal(l.disse), l.disse]))) if (k.split(' ').length > 1 && !t.includes('•') && !/^(?:para|sim|nao|pode)\b/.test(k)) conta.set(k, { t: conta.get(k)?.t || t, n: (conta.get(k)?.n || 0) + 1 });
  const s = [...conta.values()].filter((x) => x.n > 1).sort((a, b) => b.n - a.n).slice(0, 5); $('deSempre').replaceChildren();
  if (s.length) { const b = novo('div', 'sempre'); b.append(...s.map((x) => botao('', x.t, () => pedir(x.t)))); $('deSempre').append(novo('h2', '', 'Pedidos de sempre'), b); }
}
let larg = 0; new ResizeObserver(([e]) => { const w = Math.round(e.contentRect.width); if (w !== larg && aba === 'inicio') { larg = w; pintarInicio(); } }).observe($('ceu'));
setInterval(() => aba === 'inicio' && document.visibilityState === 'visible' && $('dica').hidden && atualizar(), 60000);
$('pedir').onsubmit = (e) => { e.preventDefault(); const t = $('pedido').value.trim(); if (t) { $('pedido').value = ''; pedir(t); } };

// ── rotinas ──
const nomeAgenda = (r) => Object.keys(cfg.agenda || {}).find((n) => pal(n) === pal(r.nome));
function pintarRotinas() {
  const l = valendo('rotinas');
  $('listaRotinas').replaceChildren(...l.map((r) => {
    const a = novo('article', 'rotina'), cima = novo('div', 'cima'), baixo = novo('div', 'baixo'), dir = novo('div', 'dir'), rot = novo('label', '', 'Fazer'), s = novo('select'), h = novo('input'), q = cfg.agenda?.[nomeAgenda(r)] || '', m = /^(uteis|todos) (\d\d:\d\d)$/.exec(q);
    const nom = novo('div'); nom.append(novo('h3', '', maiuscula(r.nome)), novo('p', 'porque', maiuscula(r.porque || ORIGEM[r.de]))); cima.append(nom, botao('b2', 'Fazer agora', () => pedir(r.nome, true), `Fazer agora: ${r.nome}`)); h.type = 'time'; h.value = m?.[2] || '08:30'; h.hidden = !m; h.setAttribute('aria-label', `Horário da rotina ${r.nome}`);
    for (const [v, t] of [['', 'só quando eu pedir'], ['ligar', 'quando eu começar o dia'], ['uteis', 'de segunda a sexta, às'], ['todos', 'todos os dias, às']]) s.append(new Option(t, v)); s.value = m ? m[1] : q;
    const marcar = async () => {
      const g = { ...cfg.agenda }; delete g[nomeAgenda(r)]; if (s.value) g[r.nome] = s.value === 'ligar' ? 'ligar' : `${s.value} ${h.value || '08:30'}`; h.hidden = !['uteis', 'todos'].includes(s.value); await guardar({ agenda: g });
      avisar(!s.value ? 'Só quando você pedir.' : s.value === 'ligar' ? 'Feito. Começa amanhã, quando você mexer no computador.' : `Feito. Ela se faz sozinha às ${h.value}.`);
    };
    s.onchange = marcar; h.onchange = marcar; rot.append(s); dir.append(botao('t', 'Abrir como fluxo', () => rotinaNoQuadro(r), `Abrir a rotina ${r.nome} como fluxo`), botao('t', 'Mudar', () => editar(r), `Mudar a rotina ${r.nome}`), botao('t', 'Tirar', () => tirar('rotinas', r, `Tirei a rotina «${r.nome}».`), `Tirar a rotina ${r.nome}`));
    baixo.append(rot, h, dir); a.append(cima, rota(r.passos), baixo); return a;
  }));
  if (!l.length) $('listaRotinas').append(novo('p', 'vazio', cfg.aprender ? 'Ele ainda está conhecendo o seu dia. Enquanto isso, crie uma ou diga «cria a rotina reunião: abre o Meet e abre a agenda».' : 'Ligue «Montar rotinas e sites pelo que eu uso», em Ajustes, e elas aparecem aqui prontas.'));
  $('ideias').replaceChildren(...(sabe.ideias || []).map((i) => {
    const d = novo('div', 'ideia'), f = novo('form'), n = novo('input'); n.type = 'text'; n.maxLength = 40; n.placeholder = 'Nome da rotina'; n.setAttribute('aria-label', 'Nome da rotina'); f.append(n, novo('button', 'b2', 'Guardar'));
    f.onsubmit = async (e) => { e.preventDefault(); if (!pal(n.value)) return n.focus(); await guardar(escrita.rotinas([...lista.rotinas().filter((y) => pal(y.nome) !== pal(n.value)), { nome: n.value.trim().replace(/=/g, ' '), passos: i.passos.map((p) => `abre ${p}`) }])); sabe.ideias = sabe.ideias.filter((y) => y !== i); avisar('Rotina guardada.'); pintar(); };
    d.append(novo('p', '', `Você pediu isto em sequência em ${i.vezes} dias. Quer dar um nome?`), rota(i.passos), f); return d;
  }));
}
let edita = null, passosE = [];
function pintarPassos() {
  const anda = (i, d) => { [passosE[i], passosE[i + d]] = [passosE[i + d], passosE[i]]; pintarPassos(); };
  $('ePassos').replaceChildren(...passosE.map((p, i) => { const l = novo('li'), s = botao('', '↑', () => anda(i, -1), `Subir ${p}`), d = botao('', '↓', () => anda(i, 1), `Descer ${p}`); s.disabled = !i; d.disabled = i === passosE.length - 1; l.append(novo('span', '', maiuscula(p)), s, d, botao('', '×', () => { passosE.splice(i, 1); pintarPassos(); }, `Tirar ${p}`)); return l; }));
}
const VERBO = /^(?:abr|acess|entr|pesquis|procur|busc|vai|volt|mostr|fech|maximiz|minimiz|atualiz|resum|rol)/i, OUTRO = /^[a-zà-ú]+(?:ar|er|ir|ize|ique)\b/i;
function editar(r) {
  edita = r || null; passosE = (r?.passos || []).map((p) => (VERBO.test(p) ? p : `abre ${p}`)); $('eTitulo').textContent = r ? 'Mudar rotina' : 'Nova rotina'; $('eNome').value = r?.nome || ''; $('ePasso').value = ''; $('eErro').textContent = '';
  $('eLista').replaceChildren(...[...new Set(['Gmail', 'YouTube', 'Agenda', 'Drive', 'Maps', 'WhatsApp Web', 'Instagram', ...valendo('sites').map((s) => s.nome)])].map((n) => new Option(n))); pintarPassos(); $('editar').showModal(); $('eNome').focus();
}
// o motor também barra; aqui é para ela saber na hora
const MANDA = /\b(?:pix|assin\w+|avis\w+|ativ\w+|remov\w+|invist\w+|invest\w+|contrat\w+|depos\w+|sac(?:a|ar|que)\b|encaminh\w+|dispar\w+|compartilh\w+|impulsion\w+|descart\w+|desinstal\w+|cancel\w+|envi\w+|mand(?:a|ar|e)\b|respond\w+|pag(?:a|ar|ue)\b|compr(?:a|ar|e)\b|transfer\w+|transfir\w+|public\w+|post(?:a|ar|e)\b|apag\w+|exclu\w+|delet\w+)/;
function somarPasso() {
  const t = $('ePasso').value.trim().replace(/[;,=\n]/g, ' '); if (!t) return true;
  if (MANDA.test(liso(t)) || !VERBO.test(t) && OUTRO.test(t)) { $('eErro').textContent = 'Rotina só abre e mostra. Enviar, pagar, publicar e apagar ficam de fora.'; return false; }
  passosE.push(VERBO.test(t) ? t : `abre ${t}`); $('ePasso').value = ''; $('eErro').textContent = ''; pintarPassos(); return true;
}
$('novaRotina').onclick = () => editar(); $('eSomar').onclick = () => { somarPasso(); $('ePasso').focus(); };
$('ePasso').onkeydown = (e) => { if (e.key === 'Enter') { e.preventDefault(); somarPasso(); } }; $('eNome').onkeydown = (e) => { if (e.key === 'Enter') { e.preventDefault(); $('ePasso').focus(); } };
$('eGuardar').onclick = async () => {
  if (!somarPasso()) return; const nome = $('eNome').value.trim().replace(/[=\n]/g, ' ');
  if (!pal(nome)) { $('eErro').textContent = 'Falta o nome que você vai falar.'; return $('eNome').focus(); }
  if (!passosE.length) { $('eErro').textContent = 'Junte pelo menos uma coisa para ele abrir.'; return $('ePasso').focus(); }
  const agenda = { ...cfg.agenda }, velho = edita && nomeAgenda(edita), outroNome = edita && pal(edita.nome) !== pal(nome); if (velho && velho !== nome) { agenda[nome] = agenda[velho]; delete agenda[velho]; }
  const resto = lista.rotinas().filter((y) => pal(y.nome) !== pal(nome) && !(edita && pal(y.nome) === pal(edita.nome)));
  await guardar({ ...escrita.rotinas([...resto, { nome, passos: passosE }]), agenda, ...(outroNome ? { fora: { ...cfg.fora, [chave('rotinas', edita)]: agoraS() + 1 } } : {}) }); $('editar').close(); avisar(`Pronto. É só dizer «${nome}».`); pintar();
};

// ── sites ──
function pintarSites() {
  const busca = pal($('achaSite').value), l = valendo('sites').filter((s) => !busca || pal(`${s.nome} ${s.url}`).includes(busca)), maior = Math.max(1, ...l.map((s) => s.dias || 0));
  $('listaSites').replaceChildren(...l.map((s) => {
    const d = novo('div', 'site'), u = novo('div', 'uso'), f = novo('div', 'fim'); if (s.dias) { const i = novo('i'); i.style.setProperty('--u', Math.round(100 * s.dias / maior) + '%'); u.append(i, plural(s.dias, 'dia', 'dias')); } else u.textContent = ORIGEM[s.de];
    f.append(botao('t', 'Abrir', () => pedir(`abre ${s.nome}`), `Abrir ${s.nome}`), botao('t', 'Tirar', () => tirar('sites', s, `Tirei «${s.nome}».`), `Tirar ${s.nome}`));
    d.append(novo('b', '', [s.nome, ...(s.outros || [])].join(' ou ')), novo('span', 'url', s.url.replace(/^https?:\/\/(?:www\.)?/, '').replace(/\/$/, '')), u, f); return d;
  }));
  if (!l.length) $('listaSites').append(novo('p', 'vazio', busca ? 'Nenhum site com esse nome.' : 'Gmail, YouTube, Maps, Drive e outros já abrem pelo nome. Os seus aparecem aqui conforme você usa.'));
}
$('achaSite').oninput = pintarSites;
$('somarSite').onsubmit = async (e) => {
  e.preventDefault(); const nome = $('sNome').value.trim().replace(/=/g, ' '), u = $('sUrl').value.trim(), url = /^https?:\/\//i.test(u) ? u : 'https://' + u;
  if (!pal(nome) || !/^https?:\/\/[a-z0-9-]+(?:\.[a-z0-9-]+)+(?::\d{1,5})?(?:[/?#]\S*)?$|^https?:\/\/localhost(?::\d{1,5})?(?:\/\S*)?$/i.test(url)) { $('sErro').textContent = 'Confira o endereço: ele é como «admin.exemplo.com.br».'; return; }
  $('sErro').textContent = ''; await guardar(escrita.sites([...lista.sites().filter((s) => pal(s.nome) !== pal(nome)), { nome, url }])); e.target.reset(); avisar(`Pronto. Diga «abre ${nome}».`); pintar();
};

// ── memória ──
function pintarMemoria() {
  const l = [...valendo('recados').map((r) => ({ ...r, tipo: 'recados' })), ...valendo('palavras').map((r) => ({ ...r, tipo: 'palavras', texto: `Quando ouvir «${r.nome}», entender «${r.certo}»` }))]; $('listaRecados').replaceChildren(...l.map((r) => { const i = novo('li'), d = novo('div'); d.append(novo('p', '', r.texto), novo('small', '', maiuscula(ORIGEM[r.de]))); i.append(d, botao('t', 'Tirar', () => tirar(r.tipo, r, 'Tirei.'), `Tirar: ${r.texto}`)); return i; }));
  if (!l.length) $('listaRecados').append(novo('li', 'vazio', 'Nada guardado ainda. Quando você disser «lembra que…», aparece aqui.'));
}
$('somarRecado').onsubmit = async (e) => { e.preventDefault(); const t = $('rTexto').value.trim().replace(/\s+/g, ' '); if (!t) return; await guardar(escrita.recados([...lista.recados().filter((r) => pal(r.texto) !== pal(t)), { texto: t }])); e.target.reset(); avisar('Guardado.'); pintar(); };

// ── notas por programa ou site: valem só quando ele está na frente ──
const notasDe = () => linhas(cfg.notas).map(dupla).filter(([l, n]) => l && n), notasTexto = (l) => l.map(([a, b]) => `${a} = ${b}`).join('\n');
function pintarNotas() {
  const l = notasDe(); $('listaNotas').replaceChildren(...l.map(([lugar, nota], i) => { const li = novo('li'), d = novo('div'); d.append(novo('p', '', nota), novo('small', '', 'Só em ' + lugar)); li.append(d, botao('t', 'Tirar', async () => { const antes = cfg.notas; await guardar({ notas: notasTexto(l.filter((_, j) => j !== i)) }); pintar(); avisar('Tirei.', async () => { await guardar({ notas: antes }); pintar(); }); }, `Tirar a nota de ${lugar}: ${nota}`)); return li; }));
  if (!l.length) $('listaNotas').append(novo('li', 'vazio', 'Nenhuma ainda. Diga «no Gmail, sempre assina Abraço, Matheus», ou escreva abaixo.'));
}
$('somarNota').onsubmit = async (e) => { e.preventDefault(); const lugar = $('nLugar').value.replace(/=/g, ' ').trim().replace(/\s+/g, ' '), nota = $('nTexto').value.trim().replace(/\s+/g, ' '); if (!pal(lugar) || !nota) return; await guardar({ notas: notasTexto([...notasDe(), [lugar, nota]]) }); e.target.reset(); avisar(`Guardado, só para ${lugar}.`); pintar(); };

// ── diário ──
function pintarDiario() {
  const L = $('lista'), busca = pal($('achaDiario').value); L.replaceChildren(); $('apagar').hidden = !dias.length;
  for (const x of dias) {
    const l = x.linhas.filter((l) => !busca || pal(`${l.disse} ${(l.fez || []).join(' ')}`).includes(busca)); if (!l.length) continue;
    const b = Object.values(x.barrados).reduce((a, n) => a + n, 0), h = novo('h2', 'dia', maiuscula(new Date(x.dia + 'T12:00').toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' })));
    if (b && !busca) h.append(novo('small', '', `ignorou ${plural(b, 'barulho ou fala de outra pessoa', 'barulhos ou falas de outras pessoas')}`)); L.append(h);
    for (const i of l) {
      const e = novo('div', 'l'); e.append(novo('time', '', i.h?.slice(0, 5)), novo('p', '', i.disse), novo('span', 'ms', i.ms != null ? (i.ms / 1000).toFixed(1).replace('.', ',') + ' s' : ''), i.disse.includes('•') ? novo('span') : botao('t', 'De novo', () => pedir(i.disse), `Pedir de novo: ${i.disse}`));
      e.append(novo('span', 'fez', [...(i.fez || []), i.fim && i.fim !== 'feito' ? i.fim : ''].filter(Boolean).join(', ') || i.fim || 'nada feito')); L.append(e);
    }
  }
  if (!L.childElementCount) L.append(novo('p', 'vazio', busca ? 'Nada com essas palavras.' : cfg.diario === false ? 'O diário está desligado em Ajustes.' : 'Ainda não há nada aqui.'));
}
$('achaDiario').oninput = pintarDiario;
let certeza = 0;
$('apagar').onclick = async () => {
  const b = $('apagar'), volta = () => { certeza = 0; b.textContent = 'Apagar tudo'; };
  if (certeza) { clearTimeout(certeza); volta(); await ponte.apagarDiario(); avisar('Apagado.'); atualizar(); } else { b.textContent = 'Apagar mesmo? Não dá para desfazer'; certeza = setTimeout(volta, 5000); }
};

// ── ajustes ──
const valor = (k) => { const x = el(k); return x.type === 'checkbox' ? x.checked : x.type === 'range' ? Number(x.value) : x.value; };
async function salvar(k) { await guardar({ [k]: valor(k) }); avisar('Salvo'); }

// ── a voz ──
const pintarMinhaVoz = (tem) => { $('esquecer').hidden = !tem; $('gravarVoz').textContent = tem ? 'Ensinar de novo' : 'Ensinar a minha voz'; $('minhaVozDiz').textContent = tem ? 'Ele já conhece a sua voz.' : 'Ele ainda não conhece a sua voz: obedece a qualquer pessoa.'; $('minhaVozDiz').classList.toggle('bom', !!tem); };
$('gravarVoz').onclick = () => ponte.chegada('voz'); $('chamarAve').onclick = () => ponte.chegada('');
$('esquecer').onclick = async () => { await ponte.voz('esquecer'); avisar('Esqueci. Agora ele ouve qualquer pessoa.'); pintarMinhaVoz(false); };
Object.assign(DESENHOS, { inicio: () => { pintarInicio(); pintarLimite(); }, rotinas: pintarRotinas, sites: pintarSites, memoria: () => { pintarMemoria(); pintarNotas(); }, diario: pintarDiario });
// ── a atualização: o cartão no pé do menu, como no OpenBot (21/12/2026). Pronta: «Reiniciar»; baixando: só avisa; precisa do instalador: diz como ──
function pintarAtualizacao(a) {
  a = a || {}; const c = $('atualizacao'), t = $('atuTexto'), b = $('atuBotao'); $('versao').textContent = a.atual ? `Versão ${a.atual} · novidades` : 'Novidades';
  c.hidden = !['pronta', 'baixando', 'instalador'].includes(a.estado); c.className = 'atualizacao ' + a.estado; b.hidden = a.estado !== 'pronta';
  t.textContent = a.estado === 'pronta' ? `Versão ${a.versao} pronta` : a.estado === 'baixando' ? `Baixando a versão ${a.versao}…` : `Versão ${a.versao}: rode o instalador de novo`;
}
$('atuBotao').onclick = async () => { $('atuBotao').disabled = true; if (!(await ponte.reiniciar())) $('atuBotao').disabled = false; };
$('versao').onclick = () => ponte.abrirNovidades();
ponte.atualizacao().then(pintarAtualizacao);
ponte.receber((m) => {
  for (const f of OUVINTES) f(m);
  if (m.tipo === 'atualizacao') pintarAtualizacao(m);
  if (m.tipo === 'aba') mostrar(m.aba); if (m.tipo === 'aprendido' || m.tipo === 'situacao' || m.tipo === 'ajustado') atualizar();
});

// ── como usar ──
const P = [['Chame', ['<t>. Para abrir também pela voz, ligue a chave: o microfone fica esperando só esta frase, e o som não sai deste computador.'], ['Rasante, ativar'], 'chamar'], ['Peça como você fala', ['Ele usa o que já está aberto. Para abrir outra, diga «nova aba» ou «nova janela».'], ['Abre o YouTube', 'Clica em Rotas', 'Faz um resumo desta página']],
  ['Deixe que ele aprenda', ['Pelo que você abre todo dia, ele monta suas rotinas e dá nome aos seus sites. Tudo fica neste computador.'], ['Bom dia', 'Abre meus e-mails'], 'aprender'], ['Ensine falando', ['O que você ensina vale na hora e aparece aqui no painel, onde dá para mudar ou tirar.'], ['Lembra que eu prefiro respostas curtas', 'Salva isso como rotina obra']],
  ['Mande parar ou sair', ['«Para» interrompe o que ele está fazendo. Para fechar de vez, chame pelo nome. Esc duas vezes também fecha.'], ['Para', 'Rasante, parar']], ['Pegue o mouse quando quiser', ['Ele solta na hora. Quando você larga, ele olha a tela de novo e continua.'], []],
  ['Guarde o que você pediu, se quiser', ['O diário mostra o que você pediu e o que ele fez. Fica só neste computador e o texto some em 14 dias; sobra só a contagem, para a agenda. Sem som, sem foto, sem número de documento.'], [], 'diario'], ['Ensine a sua voz', ['São seis frases, e a ave lê junto. Depois disso ele ignora a TV e quem está por perto.'], []]];
const CHAVES = { chamar: 'Abrir pela voz', aprender: 'Aprender com o que eu uso', diario: 'Guardar o diário' }; let np = 0;
function passo(i) {
  np = Math.max(0, Math.min(P.length - 1, i)); const [t, x, f, liga] = P[np], d = document.querySelector('.passo'); d.replaceChildren(novo('h2', '', t), ...x.map((y) => novo('p', '', y.replace('<t>', comoAbrir()))), ...f.map((y) => novo('q', '', '«' + y + '»')));
  if (liga) { const l = novo('label', 'o'), c = document.createElement('input'); c.type = 'checkbox'; c.checked = el(liga).checked; c.onchange = () => { el(liga).checked = c.checked; salvar(liga); }; l.append(novo('b', '', CHAVES[liga]), c); d.append(l); }
  document.querySelector('.pontos').replaceChildren(...P.map((_, j) => novo('i', j <= np ? 'v' : ''))); $('antes').hidden = !np; $('depois').textContent = np === P.length - 1 ? 'Ensinar minha voz' : 'Próximo';
}
$('antes').onclick = () => passo(np - 1); $('depois').onclick = () => (np === P.length - 1 ? ponte.chegada('voz') : passo(np + 1));

// ── começar ──
addEventListener('focus', () => aba && atualizar());
addEventListener('DOMContentLoaded', async () => {                // só depois que as telas dos outros arquivos já se apresentaram
  const c = await ponte.lerConfig();
  cfg = c; tecla = c.atalho; for (const k of C) { const e = el(k); if (e.type === 'checkbox') e.checked = c[k]; else e.value = c[k]; e.addEventListener('change', () => salvar(k)); }
  let t; const ver = (que) => { clearTimeout(t); t = setTimeout(() => ponte.previa({ que, veu: valor('veu'), velocidade: valor('velocidade'), legenda: valor('legenda') }), 60); };
  $('veu').addEventListener('input', () => ver('veu')); $('velocidade').addEventListener('input', () => ver('cursor')); $('legenda').addEventListener('change', () => ver('legenda')); mostrar(location.hash.slice(1) || 'inicio'); abrir();
});
