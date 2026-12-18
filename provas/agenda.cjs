// A agenda das rotinas.   node provas/agenda.cjs
const assert = require('assert'), { vencidas, comecaDepois, dia, doDia } = require('../interface/camada/agenda.js');
const t = (s) => new Date(s), A = { 'bom dia': 'uteis 08:30', obra: 'todos 14:00', inicio: 'ligar', ruim: 'uteis 25:00', x: 3 };
assert.deepStrictEqual(vencidas(A, {}, t('2026-12-16T08:30:00')), ['bom dia', 'inicio']);                // quarta
assert.deepStrictEqual(vencidas(A, { inicio: '2026-12-16' }, t('2026-12-16T08:29:59')), []);
assert.deepStrictEqual(vencidas(A, { inicio: '2026-12-16' }, t('2026-12-16T09:29:00')), ['bom dia']);    // o computador estava desligado às 8h30
assert.deepStrictEqual(vencidas(A, { inicio: '2026-12-16' }, t('2026-12-16T09:30:00')), []);
assert.deepStrictEqual(vencidas(A, { 'bom dia': '2026-12-16', inicio: '2026-12-16' }, t('2026-12-16T08:40:00')), []);
assert.deepStrictEqual(vencidas(A, { inicio: '2026-12-19' }, t('2026-12-19T08:30:00')), []);             // sábado
assert.deepStrictEqual(vencidas(A, { inicio: '2026-12-19' }, t('2026-12-19T14:10:00')), ['obra']);
assert.deepStrictEqual(vencidas(A, { inicio: '2026-12-16' }, t('2026-12-17T02:00:00')), []);             // madrugada: ainda é o dia anterior
assert.deepStrictEqual(vencidas(A, { inicio: '2026-12-16' }, t('2026-12-17T05:00:00')), ['inicio']);
assert.strictEqual(dia(t('2026-01-01T04:59:00')), '2025-12-31'); assert.deepStrictEqual(vencidas(null, null), []);
assert.deepStrictEqual(vencidas({ cedo: 'todos 04:30' }, { cedo: '2026-12-16' }, t('2026-12-16T05:01:00')), []);      // rodou às 4h31: não roda de novo quando o dia «vira»
assert.deepStrictEqual(vencidas({ cedo: 'todos 04:30' }, { cedo: '2026-12-16' }, t('2026-12-17T04:31:00')), ['cedo']); assert.strictEqual(doDia('todos 04:30', t('2026-12-16T04:31:00')), '2026-12-16');
// escolheu agora, às 15h: nada dispara na cara dela; amanhã, sim. O que já estava escolhido não muda
const f = comecaDepois({}, { inicio: 'ligar', obra: 'todos 14:30' }, {}, t('2026-12-16T15:00:00')); assert.deepStrictEqual(f, { inicio: '2026-12-16', obra: '2026-12-16' });
assert.deepStrictEqual(vencidas({ inicio: 'ligar' }, f, t('2026-12-17T07:00:00')), ['inicio']); assert.deepStrictEqual(comecaDepois({ inicio: 'ligar' }, { inicio: 'ligar' }, {}, t('2026-12-16T15:00:00')), {});
assert.deepStrictEqual(comecaDepois({}, { obra: 'todos 16:00' }, {}, t('2026-12-16T15:00:00')), {});      // ainda vai chegar a hora, hoje mesmo
console.log('agenda: 18 ok');
