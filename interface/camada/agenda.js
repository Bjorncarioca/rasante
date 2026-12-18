// O que se faz sozinho, e quando. Duas famílias: a rotina com hora marcada, do jeito antigo («ligar», «uteis 08:30», «todos 08:30»), e o compromisso da agenda, com dia, hora e repetição. Só contas de calendário aqui: quem dispara é a casca.
const FORMA = /^(?:ligar|(uteis|todos) ([01]\d|2[0-3]):([0-5]\d))$/;
const dois = (n) => String(n).padStart(2, '0'), dia = (d, vira = 5) => { const x = new Date(d.getTime() - vira * 3600e3); return `${x.getFullYear()}-${dois(x.getMonth() + 1)}-${dois(x.getDate())}`; };      // o dia começa às cinco: quem trabalha até as duas da manhã ainda está no de ontem
// a de horário conta o dia do relógio: às 4h30, o de «ligar» ainda é o de ontem, e ela rodaria de novo às 5h
const doDia = (q, agora) => dia(agora, q === 'ligar' ? 5 : 0);
// as que devem rodar agora. `feitas`: {nome: o último dia em que rodou}. A de horário espera até uma hora depois (o computador podia estar desligado); mais que isso, já perdeu a graça
function vencidas(agenda, feitas, agora = new Date()) {
  return Object.entries(agenda || {}).filter(([nome, q]) => {
    const m = FORMA.exec(q); if (!m || (feitas || {})[nome] === doDia(q, agora)) return false;
    if (!m[1]) return true;
    if (m[1] === 'uteis' && [0, 6].includes(agora.getDay())) return false;
    const passou = agora.getHours() * 60 + agora.getMinutes() - (m[2] * 60 + Number(m[3])); return passou >= 0 && passou < 60;
  }).map(([nome]) => nome);
}
// ela acabou de escolher «ao ligar» no meio da tarde, ou um horário que já passou hoje: começa amanhã, não na hora em que ela escolhe
const comecaDepois = (antes, depois, feitas, agora = new Date()) => { const f = { ...feitas }; for (const n of vencidas(depois, f, agora)) if ((antes || {})[n] !== depois[n]) f[n] = doDia(depois[n], agora); return f; };

// ── compromissos: {id, titulo, faz: {tipo: 'pedido'|'fluxo'|'rotina', texto|id|nome}, quando: {data, hora, repete}, desligado, criado} ──
const DIA = /^\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])$/, HORA = /^([01]\d|2[0-3]):([0-5]\d)$/, REPETE = ['nao', 'dias', 'uteis', 'semana', 'mes'], ESPERA = 60 * 60e3;      // uma hora tentando: o computador podia estar bloqueado ou ele, no meio de outra coisa
const deTexto = (s) => { const [a, m, d] = s.split('-').map(Number); return new Date(a, m - 1, d); }, emDia = (d) => dia(d, 0), certo = (q) => !!q && DIA.test(q.data) && emDia(deTexto(q.data)) === q.data && HORA.test(q.hora) && REPETE.includes(q.repete || 'nao');
// este compromisso acontece neste dia?
function ocorre(q, d) {
  if (!certo(q)) return false; const k = emDia(d), r = q.repete || 'nao'; if (k < q.data) return false; if (k === q.data) return r !== 'uteis' || ![0, 6].includes(d.getDay()); if (r === 'dias') return true; if (r === 'uteis') return ![0, 6].includes(d.getDay()); const i = deTexto(q.data); if (r === 'semana') return i.getDay() === d.getDay();
  const fim = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate(); return r === 'mes' && d.getDate() === Math.min(i.getDate(), fim);      // dia 31 num mês de 30: cai no último
}
const naHora = (q, d) => { const [h, m] = q.hora.split(':').map(Number); return new Date(d.getFullYear(), d.getMonth(), d.getDate(), h, m); };
// o que está na hora e ainda não foi feito: [{item, dia, atraso}], do mais antigo ao mais novo. O que passou da espera sai em `perdidos`
function devidos(itens, estados, agora = new Date()) {
  const r = [], perdidos = [];
  for (const i of itens || []) {
    if (i.desligado || !certo(i.quando)) continue;
    for (const volta of [1, 0]) { const d = new Date(agora.getFullYear(), agora.getMonth(), agora.getDate() - volta); if (!ocorre(i.quando, d)) continue; const t = naHora(i.quando, d), k = emDia(d), atraso = agora - t; if (atraso < 0 || t < (i.desde || 0) || estados?.[i.id]?.[k]) continue; (atraso <= ESPERA ? r : perdidos).push({ item: i, dia: k, atraso }); }
  }
  return { agora: r.sort((a, b) => b.atraso - a.atraso), perdidos };
}
// a próxima vez, para mostrar e para acordar na hora certa
function proxima(q, agora = new Date(), ate = 400) { if (!certo(q)) return null; let d = new Date(Math.max(deTexto(q.data), new Date(agora.getFullYear(), agora.getMonth(), agora.getDate()))); for (let n = 0; n <= ate; n++) { if (ocorre(q, d) && naHora(q, d) >= agora) return naHora(q, d); d = new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1); } return null; }
// «agora mesmo» não cobra o que já passou: um compromisso criado às 15h para todo dia às 8h começa amanhã
const desde = (item, antes, agora = new Date()) => (antes && JSON.stringify(antes.quando) === JSON.stringify(item.quando) && !antes.desligado === !item.desligado ? antes.desde || 0 : +agora - 60e3);
// os gatilhos de hora dos fluxos viram compromissos
const dosFluxos = (fluxos) => (fluxos || []).flatMap((f) => (f.nos || []).filter((n) => n.tipo === 'hora' && certo(n.quando)).map((n) => ({ id: `fx:${f.id}:${n.id}`, titulo: f.nome || 'Fluxo', faz: { tipo: 'fluxo', id: f.id }, quando: n.quando, desde: n.desde || 0, desligado: !!f.desligado, doFluxo: true })));
const A = { vencidas, comecaDepois, dia, doDia, FORMA, certo, ocorre, devidos, proxima, desde, dosFluxos, naHora, emDia, deTexto, ESPERA }; if (typeof module !== 'undefined') module.exports = A; else window.AGENDA = A;
