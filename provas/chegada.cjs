// A ave entra voando pela esquerda e pousa no meio do topo, mesmo com o motor respondendo na hora; e sai inteira pela direita.   node provas/chegada.cjs [pasta das fotos]
const assert = require('assert'), fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
let pw; try { pw = require(process.env.PLAYWRIGHT || 'playwright'); } catch { console.log('chegada: pulei (falta o playwright)'); process.exit(0); }
const pagina = pathToFileURL(path.join(__dirname, '../interface/camada/camada.html')).href, fotos = process.argv[2]; let feitos = 0; const ok = (a, o) => { assert.ok(a, o); feitos++; };
(async () => {
  const nav = await pw.chromium.launch(), W = 1600, H = 900;
  const abrir = async (calmo = false) => {
    const p = await (await nav.newContext({ viewport: { width: W, height: H }, reducedMotion: calmo ? 'reduce' : 'no-preference' })).newPage(); p.erros = []; p.on('pageerror', (e) => p.erros.push(e.message));
    await p.addInitScript(() => { window.acoes = []; window.ponte = { receber: (f) => { window.receba = f; }, acao: (a) => window.acoes.push(a), solido() {} }; });
    await p.goto(pagina); await p.evaluate(() => { window.voo = []; const r = window.rasante, a = r.ave.bind(r); r.ave = (x, y, tam, ang, asa, cauda, brilho, chao) => { window.voo.push({ t: performance.now(), x, y, tam, topo: tam > 34.5 || chao }); return a(x, y, tam, ang, asa, cauda, brilho, chao); }; }); return p;
  };
  // `depois`: [ms, recado]; devolve por onde a ave do topo passou desde o primeiro recado
  const roteiro = async (p, recados, ate) => p.evaluate(async ([recados, ate]) => { window.voo.length = 0; const t0 = performance.now(); for (const [ms, m] of recados) setTimeout(() => window.receba(m), ms); await new Promise((f) => setTimeout(f, ate)); return window.voo.map((v) => ({ ...v, t: Math.round(v.t - t0) })); }, [recados, ate]);
  const E = (estado, texto) => ({ tipo: 'estado', estado, ...(texto ? { texto } : {}) });
  const chega = (v, o) => {
    ok(v[0].x < 0, `${o}: começa fora da tela, à esquerda (começou em ${Math.round(v[0].x)})`);
    for (const [a, b] of [[0, .12], [.12, .3], [.3, .45]]) ok(v.some((q) => q.x >= a * W && q.x < b * W), `${o}: é vista entre ${a} e ${b} da tela`);
    const passo = Math.max(...v.slice(1).map((q, i) => Math.abs(q.x - v[i].x))); ok(passo < W * .12, `${o}: voa, não pula (maior salto ${Math.round(passo)} px)`);
    ok(Math.abs(v.at(-1).x - W / 2) < 3, `${o}: pousa no meio`); const no = v.find((q) => Math.abs(q.x - W / 2) < 3).t; ok(no > 900 && no < 2000, `${o}: pousa em ${no} ms`);
  };
  let p = await abrir();
  chega(await roteiro(p, [[0, E('chegando')]], 2300), 'motor ainda ligando');
  for (const ms of [5, 60, 400]) { await roteiro(p, [[0, E('saindo')]], 1300); chega(await roteiro(p, [[0, E('chegando')], [ms, E('ouvindo')]], 2300), `ouvindo em ${ms} ms`); }
  ok(await p.evaluate(() => !document.querySelector('.r-ave').hidden && getComputedStyle(document.querySelector('.r-topo')).opacity === '1' && document.querySelector('.r-titulo').textContent === 'Ouvindo'), 'depois do pouso, a etiqueta e o clique na ave voltam');
  // os modos na etiqueta (18/12/2026)
  const modo = () => p.evaluate(() => { const m = document.querySelector('.r-modo'); return m.hidden ? '' : m.textContent; }), diz = (m) => p.evaluate((m) => window.receba({ tipo: 'modos', ...m }), m);
  ok(await modo() === '', 'sem modo, a etiqueta fica como sempre'); await diz({ privado: true, professor: false }); ok(await modo() === 'Privado', 'a etiqueta mostra o modo privado'); await diz({ privado: true, professor: true }); ok(await modo() === 'Privado · Professor', 'e os dois juntos');
  await diz({ privado: false, professor: true }); ok(await modo() === 'Professor', 'só o professor'); await diz({ privado: false, professor: false }); ok(await modo() === '', 'desligou: some da etiqueta'); ok(p.erros.length === 0, p.erros.join());
  // pedido dito junto com o chamado: ele já trabalha, e a ave chega do mesmo jeito
  await roteiro(p, [[0, E('saindo')]], 1300); chega((await roteiro(p, [[0, E('chegando')], [5, E('ouvindo')], [250, E('pensando')], [500, E('agindo', 'Abrir o Gmail')], [520, { tipo: 'voar', x: 900, y: 600, ms: 400 }]], 2300)).filter((q) => q.topo), 'pedido junto com o chamado');
  // sair: vai até fora da tela, pela direita, antes de a casca esconder a janela
  const casca = fs.readFileSync(path.join(__dirname, '../interface/camada/principal.js'), 'utf8'); ok(/\bsem_mouse: true\b/.test(casca.match(/const PADRAO = \{[^\n]*\};/)[0]), 'trabalhar sem mexer no mouse vem ligado de fábrica'); const some = Number(/win\.hide\(\); \}, motivo \? \d+ : (\d+)\)/.exec(casca)[1]);
  await roteiro(p, [[0, E('ouvindo')]], 300); const s = (await roteiro(p, [[0, E('saindo')]], 1600)).filter((q) => q.t < some); ok(s.at(-1).x > W, `sai inteira antes de a janela sumir em ${some} ms (estava em ${Math.round(s.at(-1).x)})`);
  // mudou de ideia no meio da chegada: sai de onde está
  const v = await roteiro(p, [[0, E('chegando')], [700, E('saindo')]], 2100); ok(Math.max(...v.slice(1).map((q, i) => Math.abs(q.x - v[i].x))) < W * .12, 'sai de onde está, sem pular');
  // digitar logo na chegada: o campo tem de receber as letras
  await roteiro(p, [[0, E('chegando')], [100, E('digitando')]], 400); ok(await p.evaluate(() => document.activeElement === document.querySelector('form input') && getComputedStyle(document.querySelector('.r-topo')).opacity === '1'), 'digitar não espera o voo');
  // quem desligou as animações do Windows não vê voo nenhum
  const q = await abrir(true), c = await roteiro(q, [[0, E('chegando')], [60, E('ouvindo')]], 500); ok(c.every((x) => Math.abs(x.x - W / 2) < 3), 'sem animação: já no meio'); ok(await q.evaluate(() => !document.querySelector('.r-ave').hidden), 'sem animação: a ave clica');
  if (fotos) { await roteiro(p, [[0, E('saindo')]], 1300); await p.addStyleTag({ content: 'html{background:#2b3350!important}' }); p.evaluate(() => { window.receba({ tipo: 'estado', estado: 'chegando' }); setTimeout(() => window.receba({ tipo: 'estado', estado: 'ouvindo' }), 40); }); for (let i = 0; i < 8; i++) { await p.screenshot({ path: path.join(fotos, `chegada-${i}.png`) }); } }
  assert.deepStrictEqual([...p.erros, ...q.erros], []); console.log('chegada:', feitos, 'ok'); await nav.close();
})().catch((e) => { console.log(e.message); process.exit(1); });
