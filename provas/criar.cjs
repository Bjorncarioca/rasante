// Imagem criada na tela: a moldura pulsa e a ave rabisca dentro dela; quando chega, a obra se revela a partir da ave.   node provas/criar.cjs [pasta das fotos]   (PLAYWRIGHT = pasta do playwright; FUNDO = foto de uma tela, opcional)
const assert = require('assert'), fs = require('fs'), os = require('os'), path = require('path'), { pathToFileURL } = require('url');
let pw; try { pw = require(process.env.PLAYWRIGHT || 'playwright'); } catch { console.log('criar: pulei (falta o playwright)'); process.exit(0); }
const CAM = path.join(__dirname, '../interface/camada/'), FOTOS = process.argv[2] || '', u = (f) => pathToFileURL(f).href;
let feitos = 0; const ok = (a, b, o) => { assert.deepStrictEqual(a, b, o); feitos++; };
(async () => {
  const nav = await pw.chromium.launch(), html = path.join(os.tmpdir(), 'rasante-criar.html'), fundo = process.env.FUNDO ? `background:url('${u(process.env.FUNDO)}') center/cover` : 'background:#e9edf3';
  fs.writeFileSync(html, `<!doctype html><meta charset=utf-8><link rel=stylesheet href="${u(CAM + 'rasante.css')}"><style>html,body{margin:0;height:100%;${fundo};overflow:hidden}</style><canvas id=arte></canvas><div id=raiz></div><script src="${u(CAM + 'rasante.js')}"></script>`);
  const abrir = async (calmo = false) => {
    const p = await (await nav.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: calmo ? 'reduce' : 'no-preference' })).newPage(); p.erros = []; p.on('pageerror', (e) => p.erros.push(e.message));
    await p.goto(u(html)); await p.evaluate(() => { window.r = new Rasante(arte, raiz); window.disse = []; r.aoResponder = (a) => disse.push(a); r.receber({ tipo: 'estado', estado: 'agindo', texto: 'Criando a imagem' }); }); return p;
  };
  const foto = async (p, n) => FOTOS && p.screenshot({ path: path.join(FOTOS, n) });
  const pintado = (p) => p.evaluate(() => { const f = r.arte, d = r.ctx.getImageData(Math.round(f.x * r.dpr), Math.round(f.y * r.dpr), Math.round(f.l * r.dpr), Math.round(f.a * r.dpr)).data; let n = 0; for (let i = 3; i < d.length; i += 4) n += d[i] > 150; return n; });
  // ── criando: moldura no meio, ave voando dentro dela, rabiscos se acumulando ──
  let p = await abrir(); await p.evaluate(() => r.receber({ tipo: 'criar', estado: 'comecou', arte: 'imagem', formato: '16:9', texto: 'uma ave sobre a cidade' }));
  await p.waitForTimeout(900); await foto(p, 'criar-1.png'); const f = await p.evaluate(() => ({ ...r.arte, riscos: r.arte.riscos.length }));
  ok(Math.abs(f.l / f.a - 16 / 9) < .02, true, 'a moldura tem o formato pedido'); ok(f.x > 0 && f.x + f.l < 1280 && f.y > 60 && f.y + f.a < 800, true, 'cabe na tela, abaixo da etiqueta'); ok(f.riscos >= 1, true, 'já rabiscou');
  const ave = await p.evaluate(() => r.cursor);  ok(ave.x >= f.x && ave.x <= f.x + f.l && ave.y >= f.y && ave.y <= f.y + f.a, true, 'a ave voa para dentro da moldura');
  ok(p.erros, [], 'nenhum erro no desenho');      // um erro dentro do quadro mata a animação de vez
  const n1 = await pintado(p); await p.waitForTimeout(1600); await foto(p, 'criar-2.png'); const n2 = await pintado(p); ok(n1 > 300 && n2 > n1, true, `o traço fica e cresce (${n1} → ${n2})`); ok(await p.evaluate(() => r.arte.riscos.length >= 2), true);
  // ── pronta: a imagem aparece no lugar da moldura, a partir da ave, com Abrir e Fechar ──
  const src = process.env.IMAGEM ? 'data:image/png;base64,' + fs.readFileSync(process.env.IMAGEM).toString('base64') : await p.evaluate(() => { const c = document.createElement('canvas'); c.width = 160; c.height = 90; const x = c.getContext('2d'); x.fillStyle = '#c8744a'; x.fillRect(0, 0, 160, 90); return c.toDataURL(); });
  await p.evaluate((src) => r.receber({ tipo: 'criar', estado: 'pronta', arte: 'imagem', src, arquivo: 'C:/x.png', penas: 5, saldo: 15, texto: 'uma ave' }), src);
  await p.waitForTimeout(350); await foto(p, 'criar-3.png'); await p.waitForTimeout(1100); await foto(p, 'criar-4.png');
  const obra = await p.evaluate(() => { const o = document.querySelector('.r-obra'), i = o.querySelector('img'), b = o.getBoundingClientRect(); return { visivel: !o.hidden, carregou: i.complete && i.naturalWidth > 0, x: b.x, y: b.y, l: b.width, dito: o.querySelector('.r-obra-dito').textContent, abrir: !o.querySelector('.r-abrir').hidden, arte: r.arte, clicavel: r.areasClicaveis().some((a) => Math.abs(a.x - b.x) < 2 && Math.abs(a.width - b.width) < 2) }; });
  ok([obra.visivel, obra.carregou, obra.abrir, obra.arte, obra.clicavel, obra.dito], [true, true, true, null, true, '5 Penas · sobram 15']); ok(Math.abs(obra.x - (f.x - 10)) < 2 && Math.abs(obra.l - (f.l + 20)) < 2, true, 'no lugar da moldura');
  await p.click('.r-abrir'); await p.click('.r-largar'); ok(await p.evaluate(() => [document.querySelector('.r-obra').hidden, disse]), [true, ['abrir-obra', 'obra-fechada']]);
  ok(p.erros, []); await p.close();
  // ── falhou: some a moldura e fica o porquê ──
  p = await abrir(); await p.evaluate(() => { r.receber({ tipo: 'criar', estado: 'comecou', arte: 'video', formato: '9:16' }); }); await p.waitForTimeout(300);
  const vert = await p.evaluate(() => r.arte.a / r.arte.l); ok(Math.abs(vert - 16 / 9) < .02, true, 'vídeo vertical'); await foto(p, 'criar-video.png');
  await p.evaluate(() => r.receber({ tipo: 'criar', estado: 'falhou', texto: 'Faltam Penas: um vídeo usa até 50 e você tem 3.' })); await p.waitForTimeout(100);
  ok(await p.evaluate(() => [r.arte, r.titulo.textContent]), [null, 'Faltam Penas: um vídeo usa até 50 e você tem 3.']); ok(p.erros, []); await p.close();
  // ── limpar tira a obra; com movimento reduzido, nada voa e nada quebra ──
  p = await abrir(true); await p.evaluate((src) => { r.receber({ tipo: 'criar', estado: 'comecou', arte: 'imagem', formato: '1:1' }); r.receber({ tipo: 'criar', estado: 'pronta', arte: 'imagem', src, arquivo: '' }); }, src); await p.waitForTimeout(150);
  ok(await p.evaluate(() => [document.querySelector('.r-obra').hidden, document.querySelector('.r-abrir').hidden]), [false, true], 'sem arquivo, sem Abrir'); await p.evaluate(() => r.receber({ tipo: 'limpar' })); ok(await p.evaluate(() => document.querySelector('.r-obra').hidden), true); ok(p.erros, []);
  // ── as Penas chegaram: a ave dá a volta, as penas explodem e caem, o número aparece e tudo some sozinho ──
  p = await abrir(); await p.evaluate(() => r.receber({ tipo: 'penas-chegaram', n: 300, saldo: 495 })); await p.waitForTimeout(250); await foto(p, 'festa-1.png');
  ok(await p.evaluate(() => [r.festa.n, r.festa.penas.length, !!r.voo?.pts]), [300, 54, true], 'a ave voa a volta e há penas para soltar'); await p.waitForTimeout(950); await foto(p, 'festa-2.png');
  const meio = await p.evaluate(() => { const f = r.festa, d = r.ctx.getImageData(Math.round((f.cx - 140) * r.dpr), Math.round((f.cy - 60) * r.dpr), Math.round(280 * r.dpr), Math.round(120 * r.dpr)).data; let n = 0; for (let i = 3; i < d.length; i += 4) n += d[i] > 200; return n; }); ok(meio > 2000, true, `o número aparece no meio (${meio})`);
  await p.waitForTimeout(900); await foto(p, 'festa-3.png'); const espalhou = await p.evaluate(() => { const f = r.festa, d = r.ctx.getImageData(0, Math.round((f.cy + 140) * r.dpr), Math.round(r.w * r.dpr), Math.round(160 * r.dpr)).data; let n = 0; for (let i = 3; i < d.length; i += 4) n += d[i] > 100; return n; }); ok(espalhou > 500, true, `as penas caem abaixo do número (${espalhou})`);
  await p.waitForTimeout(2600); ok(await p.evaluate(() => r.festa), null, 'acaba sozinha'); ok(p.erros, []); await p.close();
  p = await abrir(true); await p.evaluate(() => r.receber({ tipo: 'penas-chegaram', n: 100, saldo: 100 })); await p.waitForTimeout(1200); ok(await p.evaluate(() => r.festa.penas.length), 0, 'movimento reduzido: só o número'); ok(p.erros, []); await p.close();
  await nav.close(); fs.rmSync(html, { force: true }); console.log(`criar: ${feitos} conferências ok`);
})().catch((e) => { console.error(e); process.exit(1); });
