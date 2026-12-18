// A agenda: o que foi feito, já separado em atividades, e o que vai se fazer sozinho. Ninguém preenche nada: os pedidos seguidos viram uma atividade, com o nome do lugar onde aconteceram.
const PAUSA = 20 * 60, ALTURA = 46;                              // vinte minutos sem pedir nada: começou outra atividade
let visao = 'semana', foco = new Date();
const diaDe = (d, n = 0) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n), mesmoDia = (a, b) => hojeEm(a) === hojeEm(b), juntaE = (l) => l.join(', ').replace(/, ([^,]*)$/, ' e $1');
const hora = (s) => `${String(Math.floor(s / 3600) % 24).padStart(2, '0')}:${String(Math.floor(s % 3600 / 60)).padStart(2, '0')}`;
const maisUsados = (conta, n = 2) => Object.entries(conta).sort((a, b) => b[1] - a[1]).slice(0, n).map(([k]) => k);

// os pedidos de um dia → [{ini, fim, nome, n, linhas}], do primeiro ao último
function atividades(linhas) {
  const l = [...linhas].filter((x) => /^\d\d:\d\d/.test(x.h || '')).sort((a, b) => segundos(a.h) - segundos(b.h)), r = [];
  for (const x of l) {
    const t = segundos(x.h), fim = t + Math.min(1800, (x.dura || 0) / 1000), a = r.at(-1);
    if (a && t - a.fim <= PAUSA) { a.linhas.push(x); a.fim = Math.max(a.fim, fim); } else r.push({ ini: t, fim, linhas: [x] });
  }
  for (const a of r) {
    const conta = {}; for (const x of a.linhas) { const o = x.onde || (/^abri (.+)$/.exec((x.fez || []).findLast((f) => /^abri /.test(f)) || '') || [])[1]; if (o) conta[maiuscula(o)] = (conta[maiuscula(o)] || 0) + 1; }
    a.n = a.linhas.length; a.nome = juntaE(maisUsados(conta)) || 'Pedidos soltos';
  }
  return r;
}
// dia antigo: o texto já sumiu, ficou só a conta por hora
function doResumo(r) {
  const hs = Object.keys(r?.h || {}).map(Number).sort((a, b) => a - b), l = []; for (const h of hs) { const a = l.at(-1); if (a && a.fim === h * 3600) { a.fim += 3600; a.n += r.h[h]; } else l.push({ ini: h * 3600, fim: (h + 1) * 3600, n: r.h[h], linhas: [] }); }
  for (const a of l) a.nome = juntaE(maisUsados(r.onde || {})) || 'Pedidos'; return l;
}
const feitoEm = (d) => { const k = hojeEm(d), x = dias.find((y) => y.dia === k); return x ? atividades(x.linhas) : doResumo(resumo[k]); };
// as rotinas com hora marcada, do agora para a frente, e os compromissos dela
const marcadas = (d) => [...rotinasMarcadas(d), ...compromissosDe(d)].sort((a, b) => a.ini - b.ini);
function rotinasMarcadas(d) {
  const hoje = diaDe(new Date()), agora = new Date(); if (d < hoje) return [];
  return Object.entries(cfg.agenda || {}).flatMap(([nome, q]) => { const m = /^(uteis|todos) (\d\d):(\d\d)$/.exec(q), t = m && m[2] * 3600 + m[3] * 60; return !m || m[1] === 'uteis' && [0, 6].includes(d.getDay()) || mesmoDia(d, agora) && t < agora.getHours() * 3600 + agora.getMinutes() * 60 ? [] : [{ ini: t, fim: t + 900, nome: maiuscula(nome), marcada: true }]; }).sort((a, b) => a.ini - b.ini);
}

function pintarAgenda() {
  const hoje = new Date(), c = $('agendaCorpo'), semana = [...Array(7)].map((_, i) => diaDe(foco, i - foco.getDay())), so = (d, o) => d.toLocaleDateString('pt-BR', o); c.className = 'agenda-' + visao;
  for (const b of TODOS('#agendaVisao button')) b.setAttribute('aria-pressed', b.dataset.v === visao);
  const [a, b] = [semana[0], semana[6]]; $('agendaTitulo').textContent = maiuscula(visao === 'dia' ? so(foco, { weekday: 'long', day: 'numeric', month: 'long' }) : visao === 'mes' ? so(foco, { month: 'long', year: 'numeric' }) : a.getMonth() === b.getMonth() ? `${a.getDate()} a ${so(b, { day: 'numeric', month: 'long' })}` : `${so(a, { day: 'numeric', month: 'short' })} a ${so(b, { day: 'numeric', month: 'short' })}`);
  $('agendaTitulo').classList.toggle('so-leitor', visao === 'mes'); $('agMes').textContent = MESES[foco.getMonth()]; $('agAno').textContent = foco.getFullYear(); $('agMes').setAttribute('aria-label', `Mês: ${MESES[foco.getMonth()]}. Trocar`); $('agAno').setAttribute('aria-label', `Ano: ${foco.getFullYear()}. Trocar`); if ($('agMes').getAttribute('aria-expanded') !== 'true') $('agMes').setAttribute('aria-expanded', 'false');
  const ds = visao === 'dia' ? [diaDe(foco)] : visao === 'semana' ? semana : diasDoMes(foco).filter((d) => d.getMonth() === foco.getMonth()), feito = ds.map(feitoEm), n = feito.flat().reduce((s, x) => s + x.n, 0), onde = {};
  for (const d of ds) { const x = dias.find((y) => y.dia === hojeEm(d)); if (x) for (const l of x.linhas) { if (l.onde) onde[l.onde] = (onde[l.onde] || 0) + 1; } else for (const [k, v] of Object.entries(resumo[hojeEm(d)]?.onde || {})) onde[k] = (onde[k] || 0) + v; }
  $('agendaSoma').textContent = n ? `${plural(n, 'pedido', 'pedidos')} em ${plural(feito.flat().length, 'atividade', 'atividades')}${maisUsados(onde, 1).length ? `. Mais em ${juntaE(maisUsados(onde))}` : ''}.` : cfg.diario === false ? 'O diário está desligado em Ajustes: sem ele, a agenda não tem o que mostrar.' : 'Nada por aqui ainda. O que você pedir aparece sozinho.';
  c.replaceChildren(...({ dia: verDia, semana: verSemana, mes: verMes }[visao])(ds, hoje));
}
function bloco(x, d, alto) {
  const est = x.item && ESTADO_MARC[x.estado], b = botao('bloco' + (x.marcada ? ' marcada' : '') + (x.item ? ' ag-' + x.estado : ''), null, () => (x.item ? marcar(d, '', x.item) : x.marcada ? mostrar('rotinas') : irPara(d, 'dia', x.ini)), `${hora(x.ini)}, ${x.nome}${x.item ? `, ${est[0].toLowerCase()}` : x.marcada ? ', rotina com hora marcada' : `, ${plural(x.n, 'pedido', 'pedidos')}`}`);
  b.append(novo('b', '', x.nome)); if (alto >= 38) b.append(novo('span', '', x.item ? `${hora(x.ini)}, ${est[0].toLowerCase()}` : x.marcada ? `${hora(x.ini)}, sozinha` : `${hora(x.ini)}, ${plural(x.n, 'pedido', 'pedidos')}`)); if (est?.[1]) b.append(novo('i', 'ag-selo', est[1])); b.title = `${hora(x.ini)} ${x.nome}`; return b;
}
// clicar no vazio de uma hora marca ali; com o teclado, cada dia tem o seu botão
function vazios(col, d, ini, fim) { const passou = diaDe(d) < diaDe(new Date()); for (let h = ini; h < fim; h++) { const t = `${String(h).padStart(2, '0')}:00`, b = botao('ag-vao', null, (e) => marcar(d, e.detail && e.offsetY > ALTURA / 2 ? t.replace(':00', ':30') : t), `Marcar ${d.toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' })}, às ${h}h`); b.style.top = (h - ini) * ALTURA + 'px'; b.style.height = ALTURA + 'px'; b.tabIndex = -1; b.disabled = passou; col.append(b); } }
function andarNosVaos(e) { const d = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[e.key], b = e.target.closest('.ag-vao'); if (!d || !b) return; e.preventDefault(); const cs = TODOS('.coluna'), c = cs.indexOf(b.parentElement), i = [...b.parentElement.querySelectorAll('.ag-vao')].indexOf(b), a = cs[c + d[0]]?.querySelectorAll('.ag-vao')[i + d[1]]; if (a && !a.disabled) { b.tabIndex = -1; a.tabIndex = 0; a.focus(); } }
function verSemana(ds, hoje) {
  const tudo = ds.map((d) => [...feitoEm(d), ...marcadas(d)]), ini = Math.max(0, Math.min(8, ...tudo.flat().map((x) => Math.floor(x.ini / 3600)))), fim = Math.min(24, Math.max(18, ...tudo.flat().map((x) => Math.ceil(x.fim / 3600)))), g = novo('div', 'grade' + (ds.length === 1 ? ' um' : '')), topo = novo('div', 'grade-topo' + (ds.length === 1 ? ' um' : '')); g.onkeydown = andarNosVaos; g.style.height = (fim - ini) * ALTURA + 'px'; topo.append(novo('span'));
  for (const d of ds) { const b = botao(mesmoDia(d, hoje) ? 'hoje' : '', null, () => irPara(d, 'dia'), `Ver ${d.toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' })}`); b.append(novo('span', '', d.toLocaleDateString('pt-BR', { weekday: 'short' }).replace('.', '')), novo('b', '', d.getDate())); topo.append(b); }
  const hs = novo('div', 'horas'); for (let h = ini; h < fim; h++) { const e = novo('span', '', `${h}h`); e.style.top = (h - ini) * ALTURA + 'px'; hs.append(e); } g.append(hs);
  ds.forEach((d, i) => {
    const col = novo('div', 'coluna' + (mesmoDia(d, hoje) ? ' hoje' : '')); let piso = 0; col.style.setProperty('--h', ALTURA + 'px'); vazios(col, d, ini, fim);
    for (const x of tudo[i].sort((a, b) => a.ini - b.ini)) { const alto = Math.max(25, (x.fim - x.ini) / 3600 * ALTURA), topo2 = Math.max(piso, (x.ini / 3600 - ini) * ALTURA), b = bloco(x, d, alto); b.style.top = topo2 + 'px'; b.style.height = alto + 'px'; piso = topo2 + alto + 2; col.append(b); }
    if (mesmoDia(d, hoje)) { const l = novo('i', 'agora'); l.style.top = (hoje.getHours() + hoje.getMinutes() / 60 - ini) * ALTURA + 'px'; col.append(l); } g.append(col);
  });
  (g.querySelector('.coluna.hoje .ag-vao:not(:disabled)') || g.querySelector('.ag-vao:not(:disabled)'))?.setAttribute('tabindex', 0); return ds.length === 1 ? [g] : [topo, g];
}
function verDia([d], hoje) {
  const l = [...feitoEm(d), ...marcadas(d)].sort((a, b) => a.ini - b.ini), lista = novo('div', 'ag-lista'), grade = novo('div', 'ag-dia'); grade.append(...verSemana([d], hoje)); if (!l.length) { lista.append(novo('p', 'vazio', 'Nenhuma atividade neste dia.')); return [grade, lista]; }
  lista.append(...l.map((x) => {
    const a = novo('article', 'atividade' + (x.marcada ? ' marcada' : '')), t = novo('div', 'quando'), m = novo('div'); a.id = 'at' + Math.floor(x.ini); t.append(novo('time', '', hora(x.ini))); if (!x.marcada && hora(x.fim) !== hora(x.ini)) t.append(novo('span', '', `até ${hora(x.fim)}`));
    m.append(novo('h3', '', x.nome), novo('p', 'porque', x.item ? `${ESTADO_MARC[x.estado][0]}${x.texto && x.estado !== 'feito' ? `: ${FLUXO.curto(x.texto, 160)}` : ''}` : x.marcada ? 'Rotina com hora marcada: ela se faz sozinha' : plural(x.n, 'pedido', 'pedidos')));
    if (x.item) { const s = novo('div', 'sim'); if (x.estado === 'feito' && x.texto) s.append(botao('t', 'Ver o resultado', () => mostrarResultado(x.texto), `Ver o resultado de ${x.nome}`)); s.append(botao('t', 'Abrir', () => marcar(d, '', x.item), `Abrir ${x.nome}`)); m.append(s); }
    if (x.linhas?.length) { const u = novo('ul'); u.append(...x.linhas.map((i) => { const e = novo('li'); e.append(novo('time', '', i.h.slice(0, 5)), novo('p', '', i.disse), novo('span', '', (i.fez || []).slice(0, 4).join(', ') || i.fim || '')); return e; })); m.append(u, botao('t', 'Ver o fluxo', () => verFluxo(hojeEm(d), x.linhas[0].h))); } else if (!x.marcada) m.append(novo('p', 'porque', 'O texto dos pedidos some em 14 dias. Ficou a contagem.'));
    a.append(t, m); return a;
  })); return [grade, lista];
}
const diasDoMes = (f) => { const p = new Date(f.getFullYear(), f.getMonth(), 1), u = new Date(f.getFullYear(), f.getMonth() + 1, 0), r = []; for (let d = diaDe(p, -p.getDay()); d <= u || d.getDay(); d = diaDe(d, 1)) r.push(d); return r; };
function verMes(_, hoje) {
  const ds = diasDoMes(foco), t = novo('div', 'mes-topo'), g = novo('div', 'mes'), f = ds.map(feitoEm), ns = f.map((l) => l.reduce((s, x) => s + x.n, 0)), maior = Math.max(1, ...ns); t.append(...['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'].map((x) => novo('span', '', x)));
  g.append(...ds.map((d, i) => { const ms = marcadas(d), m = ms.length, b = novo('div', `cel${d.getMonth() === foco.getMonth() ? '' : ' fora'}${mesmoDia(d, hoje) ? ' hoje' : ''}`), nomeDia = d.toLocaleDateString('pt-BR', { day: 'numeric', month: 'long' }), velho = diaDe(d) < diaDe(hoje);
    const num = botao('cel-dia', d.getDate(), (e) => { e.stopPropagation(); irPara(d, 'dia'); }, `${nomeDia}: ${plural(f[i].length, 'atividade', 'atividades')}, ${plural(ns[i], 'pedido', 'pedidos')}${m ? `, ${plural(m, 'marcação', 'marcações')}` : ''}. Ver o dia`), mais = botao('cel-mais', velho ? '' : '+', (e) => { e.stopPropagation(); if (velho) irPara(d, 'dia'); else marcar(d); }, velho ? `Ver ${nomeDia}` : `Marcar em ${nomeDia}`); mais.tabIndex = velho ? -1 : 0; b.append(mais);
    b.append(num, ...ms.slice(0, ns[i] ? 1 : 2).map((x) => { const e = botao('cel-item' + (x.item ? ' ag-' + x.estado : ''), `${hora(x.ini)} ${x.nome}`, (ev) => { ev.stopPropagation(); if (x.item) marcar(d, '', x.item); else mostrar('rotinas'); }, `${hora(x.ini)}, ${x.nome}`); return e; })); const sobra = m - (ns[i] ? 1 : 2); if (sobra > 0) b.append(novo('small', '', `e mais ${sobra}`)); if (ns[i]) { const h = novo('i'); h.style.setProperty('--q', (ns[i] / maior).toFixed(2)); b.append(h, novo('small', '', plural(ns[i], 'pedido', 'pedidos'))); } return b; }));
  return [t, g];
}
function irPara(d, v, ini) { foco = diaDe(d); visao = v || visao; pintarAgenda(); document.querySelector('main').scrollTo(0, 0); if (ini != null) $('at' + Math.floor(ini))?.scrollIntoView({ block: 'center' }); }
for (const b of TODOS('#agendaVisao button')) b.onclick = () => irPara(foco, b.dataset.v);
const andar = (n) => irPara(visao === 'mes' ? new Date(foco.getFullYear(), foco.getMonth() + n, 1) : diaDe(foco, n * (visao === 'dia' ? 1 : 7)));
$('agendaAntes').onclick = () => andar(-1); $('agendaDepois').onclick = () => andar(1); $('agendaHoje').onclick = () => irPara(new Date());

