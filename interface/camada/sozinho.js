// Os fluxos e os compromissos: guarda, dispara na hora e anota como foi. Quem executa é o motor; aqui só se sabe o que, quando e o resultado. Nada disso sai do computador.
const fs = require('fs'), path = require('path'), A = require('./agenda.js');
const GATILHOS = new Set(['mandar', 'hora', 'ligar']), ID = /^[a-z0-9-]{1,40}$/i, curto = (t, n) => String(t ?? '').slice(0, n);

// `casa`: {pasta(), mandar(m), painel(m), situacao(): {aberto, ocupado, motor, trancado, parada}, ligarMotor(), abriuPorMim(sim), mudou()}
module.exports = (casa) => {
  const F = () => path.join(casa.pasta(), 'fluxos.json'), C = () => path.join(casa.pasta(), 'compromissos.json'), abrir = (f, vazio) => { try { return { ...vazio, ...JSON.parse(fs.readFileSync(f, 'utf8')) }; } catch { return vazio; } };
  const gravar = (f, d) => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f + '.novo', JSON.stringify(d)); fs.renameSync(f + '.novo', f); };      // a luz que cai no meio da gravação não leva os fluxos embora
  const fx = abrir(F(), { fluxos: [], corridas: {} }), ag = abrir(C(), { itens: [], estados: {}, ligou: {} }); let n = 0; const vivas = new Map(), espera = {}; let pediuTela = 0;
  for (const e of Object.values(ag.estados)) for (const x of Object.values(e)) if (x.e === 'fazendo') Object.assign(x, { e: 'falhou', texto: 'O computador ou o Rasante fechou no meio.' });
  for (const c of Object.values(fx.corridas)) if (!c.fim) Object.assign(c, { fim: 'falhou', texto: 'O Rasante fechou no meio.' });
  const todos = () => [...ag.itens, ...A.dosFluxos(fx.fluxos)], fluxo = (id) => fx.fluxos.find((f) => f.id === id), temLigar = (f) => !f.desligado && f.nos.some((x) => x.tipo === 'ligar');
  const contar = () => { casa.mudou(); casa.painel({ tipo: 'sozinho' }); };

  // ── guardar ──
  function guardarFluxo(f) {
    if (!f || !ID.test(f.id) || !Array.isArray(f.nos) || f.nos.length > 80 || JSON.stringify(f).length > 200000) return false; const antes = fluxo(f.id), ids = new Set(f.nos.map((x) => x.id));
    const novo = { id: f.id, nome: curto(f.nome, 60).trim() || 'Fluxo sem nome', nos: f.nos.filter((x) => ID.test(x.id)), ligas: (Array.isArray(f.ligas) ? f.ligas : []).filter((l) => ids.has(l.de) && ids.has(l.para)).slice(0, 200), desligado: !!f.desligado, criado: antes?.criado || Date.now(), mudou: Date.now() };
    for (const x of novo.nos) if (x.tipo === 'hora') x.desde = A.desde({ quando: x.quando, desligado: novo.desligado }, antes && { ...antes.nos.find((y) => y.id === x.id), desligado: antes.desligado });
    if (temLigar(novo) && !(antes && temLigar(antes))) ag.ligou[f.id] = A.dia(new Date());      // escolheu «quando eu começar o dia» no meio da tarde: começa amanhã
    fx.fluxos = antes ? fx.fluxos.map((x) => (x.id === f.id ? novo : x)) : [...fx.fluxos, novo].slice(-100); gravar(F(), fx); gravar(C(), ag); contar(); return novo;
  }
  function apagarFluxo(id) { const f = fluxo(id); if (!f) return false; fx.fluxos = fx.fluxos.filter((x) => x.id !== id); delete fx.corridas[id]; ag.itens = ag.itens.filter((i) => !(i.faz.tipo === 'fluxo' && i.faz.id === id)); gravar(F(), fx); gravar(C(), ag); contar(); return true; }
  function guardarItem(i) {
    if (!i || !ID.test(i.id) || !A.certo(i.quando) || !['pedido', 'fluxo', 'rotina'].includes(i.faz?.tipo)) return false; const antes = ag.itens.find((x) => x.id === i.id), faz = { tipo: i.faz.tipo, texto: curto(i.faz.texto, 2000), id: curto(i.faz.id, 40), nome: curto(i.faz.nome, 60) }; if (faz.tipo === 'pedido' && !faz.texto.trim() || faz.tipo === 'fluxo' && !fluxo(faz.id)) return false;
    const { data, hora, repete = 'nao' } = i.quando, novo = { id: i.id, titulo: curto(i.titulo, 80).trim() || curto(faz.texto || faz.nome || fluxo(faz.id)?.nome, 60), faz, quando: { data, hora, repete }, desligado: !!i.desligado, criado: antes?.criado || Date.now() }; novo.desde = A.desde(novo, antes);
    ag.itens = antes ? ag.itens.map((x) => (x.id === i.id ? novo : x)) : [...ag.itens, novo].slice(-500); gravar(C(), ag); contar(); return novo;
  }
  function apagarItem(id) { const i = ag.itens.find((x) => x.id === id); if (!i) return false; ag.itens = ag.itens.filter((x) => x.id !== id); gravar(C(), ag); contar(); return i; }

  // ── executar ──
  const dentro = (f, fundo = 0) => ({ ...f, nos: f.nos.map((x) => { if (x.tipo !== 'fluxo' || fundo > 2) return x; const o = fluxo(x.fluxo); return { ...x, fluxo_dentro: o ? dentro(o, fundo + 1) : x.rotina ? { id: 'rotina', nome: x.rotina, nos: [{ id: '1', tipo: 'pedir', texto: `faz a rotina ${x.rotina}` }], ligas: [] } : null }; }) });
  const doItem = (i) => (i.faz.tipo === 'fluxo' ? fluxo(i.faz.id) : { id: `ag-${i.id}`, nome: i.titulo, nos: [{ id: '1', tipo: 'pedir', texto: i.faz.tipo === 'rotina' ? `faz a rotina ${i.faz.nome}` : i.faz.texto }], ligas: [] });
  function rodar(f, { quem = 'painel', item = '', dia = '' } = {}) {
    if (!f || vivas.size) return false; const c = ++n; vivas.set(c, { id: f.id, quem, item, dia, em: Date.now() }); if (fluxo(f.id)) { fx.corridas[f.id] = { corrida: c, em: Date.now(), quem, nos: {}, fim: '', texto: '' }; gravar(F(), fx); }
    if (item) { (ag.estados[item] ||= {})[dia] = { e: 'fazendo', em: Date.now(), texto: '' }; podar(); gravar(C(), ag); } pediuTela = casa.situacao().aberto ? 0 : c; casa.mandar({ tipo: 'fluxo', corrida: c, quem, fluxo: dentro(f) }); contar(); return c;
  }
  const podar = () => { const corte = A.emDia(new Date(Date.now() - 120 * 864e5)); for (const [id, e] of Object.entries(ag.estados)) { for (const d of Object.keys(e)) if (d < corte) delete e[d]; if (!Object.keys(e).length) delete ag.estados[id]; } };      // quatro meses de «como foi» bastam
  const parar = () => { if (!vivas.size) return false; casa.mandar({ tipo: 'parar-fluxo' }); return true; };
  // o motor conta cada etapa e o fim
  function recebeu(m) {
    const v = vivas.get(m.corrida); if (!v) return; const c = fx.corridas[v.id]?.corrida === m.corrida ? fx.corridas[v.id] : null;
    if (m.no) { if (c) c.nos[m.no] = { estado: m.estado, texto: curto(m.texto, 400), ms: m.ms || 0 }; casa.painel({ tipo: 'fluxo', id: v.id, no: m.no, estado: m.estado, texto: m.texto, ms: m.ms }); return; }
    vivas.delete(m.corrida); if (c) { Object.assign(c, { fim: m.fim, texto: curto(m.texto, 6000), levou: Date.now() - v.em }); for (const x of Object.values(c.nos)) if (x.estado === 'fazendo') x.estado = m.fim === 'feito' ? 'feito' : 'parado'; gravar(F(), fx); }
    if (v.item) { const texto = curto(m.texto, 6000), volta = m.fim === 'ocupado'; if (volta) delete ag.estados[v.item][v.dia]; else ag.estados[v.item][v.dia] = { e: m.fim === 'feito' ? 'feito' : m.fim === 'parado' ? 'parado' : 'falhou', em: v.em, levou: Date.now() - v.em, texto }; gravar(C(), ag); }
    casa.painel({ tipo: 'fluxo', id: v.id, fim: m.fim, texto: m.texto, quem: v.quem }); casa.acabou({ ...v, fim: m.fim, abriu: pediuTela === m.corrida && m.abriu, mostrou: m.mostrou }); pediuTela = 0; contar();
  }
  const caiu = () => { for (const c of [...vivas.keys()]) recebeu({ corrida: c, fim: 'falhou', texto: 'O motor do Rasante parou no meio.' }); };

  // ── a hora chegou? ──
  function tique(agora = new Date()) {
    const s = casa.situacao(), { agora: l, perdidos } = A.devidos(todos(), ag.estados, agora);
    for (const { item, dia } of perdidos) { (ag.estados[item.id] ||= {})[dia] = { e: 'perdeu', em: +agora, texto: espera[item.id] || 'O computador estava desligado nessa hora.' }; delete espera[item.id]; } if (perdidos.length) { gravar(C(), ag); contar(); }
    const liga = !l.length && !s.trancado && !s.aberto && s.parada >= 3 && s.parada <= 120 ? fx.fluxos.find((f) => temLigar(f) && ag.ligou[f.id] !== A.dia(agora)) : null; if (!l.length && !liga) return null; if (vivas.size) return null;
    const id = l[0]?.item.id, porque = s.trancado ? 'O computador estava bloqueado nessa hora.' : s.ocupado ? 'Eu estava no meio de outro pedido seu.' : s.cheia ? 'Havia um vídeo, um jogo ou uma apresentação em tela cheia.' : !s.motor ? 'O motor do Rasante ainda estava ligando.' : '';
    if (porque) { if (!s.motor) casa.ligarMotor(); if (id && espera[id] !== porque) { espera[id] = porque; casa.painel({ tipo: 'sozinho' }); } return null; }
    if (liga) { ag.ligou[liga.id] = A.dia(agora); gravar(C(), ag); return rodar(liga, { quem: 'ligar' }); }
    delete espera[id]; const f = doItem(l[0].item); if (!f) { (ag.estados[id] ||= {})[l[0].dia] = { e: 'falhou', em: +agora, texto: 'O fluxo deste compromisso foi apagado.' }; gravar(C(), ag); contar(); return null; } return rodar(f, { quem: 'agenda', item: id, dia: l[0].dia });
  }
  const frases = () => fx.fluxos.filter((f) => !f.desligado).flatMap((f) => f.nos.filter((x) => x.tipo === 'mandar').map((x) => ({ id: f.id, frase: curto(x.frase || f.nome, 60) })));
  return { fluxos: () => fx, compromissos: () => ({ itens: todos(), estados: ag.estados, espera }), guardarFluxo, apagarFluxo, guardarItem, apagarItem, rodarFluxo: (id, quem) => rodar(fluxo(id), { quem }), rodarItem: (id) => { const i = todos().find((x) => x.id === id); return i ? rodar(doItem(i), { quem: 'painel', item: i.id, dia: A.emDia(new Date()) }) : false; }, parar, recebeu, caiu, tique, frases, vivo: () => vivas.size > 0 };
};
module.exports.GATILHOS = GATILHOS;
