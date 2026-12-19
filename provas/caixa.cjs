// A caixa de digitar e os botões da ave: o clique que o Windows engole, a caixa que não some com ela digitando, e o balão que não cobre o «parar» (19/12/2026).   node provas/caixa.cjs
const assert = require('assert'), fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
let pw; try { pw = require(process.env.PLAYWRIGHT || 'playwright'); } catch { console.log('caixa: pulei (falta o playwright)'); process.exit(0); }
let feitos = 0; const igual = (a, b, o) => { assert.deepStrictEqual(a, b, o); feitos++; };
(async () => {
  const nav = await pw.chromium.launch(), p = await (await nav.newContext({ viewport: { width: 1600, height: 900 } })).newPage(), erros = []; p.on('pageerror', (e) => erros.push(e.message));
  await p.addInitScript(() => { window.acoes = []; window.ponte = { receber: (f) => { window.receba = f; }, acao: (a) => window.acoes.push(a), solido() {}, motor() {} }; });
  await p.goto(pathToFileURL(path.join(__dirname, '../interface/camada/camada.html')).href);
  const diz = (...ms) => p.evaluate((ms) => ms.forEach((m) => window.receba(m)), ms), E = (estado, o) => ({ tipo: 'estado', estado, ...o }), acoes = () => p.evaluate(() => window.acoes.splice(0)), aberta = () => p.evaluate(() => !document.querySelector('form').hidden), estado = () => p.evaluate(() => window.rasante.estado);
  const soSolta = (s, n = 1) => p.evaluate(([s, n]) => { const e = document.querySelector(s), q = e.getBoundingClientRect(); for (let i = 0; i < n; i++) e.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, clientX: q.x + 4, clientY: q.y + 4 })); }, [s, n]);
  await diz(E('ouvindo')); await p.waitForTimeout(150);
  // o «apertar» não veio: o clique nasce do «soltar», uma vez só; com o par inteiro, quem clica é o navegador
  await soSolta('.r-tecla'); igual([await acoes(), await aberta()], [['digitar'], true], 'soltar sem apertar vale como clique'); await p.keyboard.press('Escape'); igual([await acoes(), await aberta()], [['fim-digitar'], false], 'Esc devolve o teclado');
  await p.click('.r-tecla'); igual(await acoes(), ['digitar'], 'o clique inteiro não vale dois'); await p.keyboard.press('Escape'); await acoes();
  await soSolta('.r-ave', 2); igual((await acoes()).includes('configurar'), true, 'dois toques na ave abrem o painel'); await p.waitForTimeout(500); await soSolta('.r-ave'); igual(await acoes(), [], 'um toque só na ave não abre nada');
  // ele trabalha e muda de estado: a caixa fica, e Esc mostra o que ele estava fazendo
  await diz(E('agindo', { texto: 'Abrir o Gmail' })); await p.click('.r-tecla'); await p.keyboard.type('quero'); await diz(E('pensando', { texto: '' }), E('agindo', { texto: 'Clicar' }), E('pausado'), E('pronto'), E('ouvindo')); await p.keyboard.type(' outra coisa');
  igual([await aberta(), await p.inputValue('form input')], [true, 'quero outra coisa'], 'a caixa não some com ela digitando'); await acoes(); await p.keyboard.press('Enter'); igual([await acoes(), await estado()], [['pedido:quero outra coisa'], 'pensando'], 'Enter manda');
  await diz(E('agindo', { texto: 'A' })); await p.click('.r-tecla'); await diz(E('pronto', { texto: '' })); await p.keyboard.press('Escape'); igual(await estado(), 'pronto', 'Esc volta ao que ele está fazendo agora, não ao de antes'); await acoes();
  // uma pergunta tira a caixa: o teclado não fica preso na ave
  await diz(E('agindo')); await p.click('.r-tecla'); await acoes(); await diz(E('perguntando')); igual([await aberta(), await acoes()], [false, ['fim-digitar']], 'a pergunta devolve o teclado');
  // a espera da senha acabou com ela digitando: a caixa sai, e o resto não vira um pedido para a IA
  await diz({ tipo: 'segredo', sim: true }, E('perguntando')); await p.click('.r-tecla'); await p.keyboard.type('Minha'); await acoes(); await diz({ tipo: 'segredo', sim: false }, { tipo: 'limpar' }, E('agindo', { texto: 'Preenchendo a senha' })); await p.keyboard.type('Senha2!'); await p.keyboard.press('Enter'); igual([await aberta(), await acoes(), await estado()], [false, ['fim-digitar'], 'agindo'], 'o resto da senha não vira pedido');
  // abriu a caixa e falou: com ela vazia, vale a voz; com algo escrito, a caixa fica
  await diz(E('ouvindo')); await p.click('.r-tecla'); await acoes(); await diz({ tipo: 'legenda', texto: 'abre', fim: false }); igual(await aberta(), true, 'ainda falando'); await diz({ tipo: 'legenda', texto: 'abre o Gmail', fim: true }); igual([await aberta(), await acoes()], [false, ['fim-digitar']], 'preferiu falar');
  await p.click('.r-tecla'); await p.keyboard.type('a'); await diz({ tipo: 'legenda', texto: 'outra pessoa', fim: true }); igual(await aberta(), true, 'alguém falou, e ela está digitando'); await p.keyboard.press('Escape'); await acoes();
  // apertou no programa dela e soltou em cima do nosso «Pode»: não é um clique. O mouse que chegou solto, e cujo «apertar» o Windows engoliu, é
  const passa = (s, ...botoes) => p.evaluate(async ([s, botoes]) => { const e = document.querySelector(s), q = e.getBoundingClientRect(), o = (b) => ({ bubbles: true, clientX: q.x + 5, clientY: q.y + 5, buttons: b }); dispatchEvent(new MouseEvent('mousemove', { clientX: 5, clientY: 800 })); for (const b of botoes) { e.dispatchEvent(new MouseEvent('mousemove', o(b))); await new Promise((r) => setTimeout(r, b ? 5 : 70)); } e.dispatchEvent(new PointerEvent('pointerup', { ...o(0), button: 0 })); }, [s, botoes]);
  for (const [botoes, quer] of [[[1], []], [[1, 1, 1], []], [[0, 1], []], [[0, 0, 1], ['pode']], [[0], ['pode']]]) { await diz(E('perguntando'), { tipo: 'perguntar', texto: 'Isso paga R$ 900. Posso?', segundos: 60 }); await p.waitForTimeout(30); await acoes(); await passa('.r-pode', ...botoes); igual(await acoes(), quer, 'soltar no «Pode» depois de ' + botoes); }
  // o balão nunca cobre a etiqueta nem o botão de parar
  for (const [w, h] of [[1366, 650], [1600, 900], [1920, 1040], [2560, 1400]]) {
    await p.setViewportSize({ width: w, height: h }); await p.waitForTimeout(60); const cobre = await p.evaluate(([w, h]) => { const r = (s) => document.querySelector(s).getBoundingClientRect(), l = []; window.receba({ tipo: 'estado', estado: 'pronto' }); for (const t of ['Não guardei nenhuma senha.', 'Guardei senha de: localhost. '.repeat(6), 'Guardei senha de: localhost. '.repeat(60)]) for (let y = 8; y < h; y += 2) { window.receba({ tipo: 'responder', texto: t, x: w / 2 + 60, y }); const a = r('.r-aviso'), c = r('.r-parar'); if (a.left < c.right && a.right > c.left && a.top < c.bottom && a.bottom > c.top) l.push(y); } return l; }, [w, h]); igual(cobre, [], `o balão cobre o parar em ${w}x${h}`);
  }
  await p.setViewportSize({ width: 1600, height: 900 });
  for (const [x, y] of [[800, 70], [880, 40], [700, 120], [850, 160]]) for (const texto of ['Não guardei nenhuma senha.', 'Guardei senha de: localhost. '.repeat(6)]) {
    await diz(E('pronto'), { tipo: 'responder', texto, x, y }); await p.waitForTimeout(60); const b = await p.evaluate(() => { const r = (s) => { const q = document.querySelector(s).getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; }; return [r('.r-aviso'), r('.r-parar')]; });
    const [a, c] = b; igual(a[0] < c[2] && a[2] > c[0] && a[1] < c[3] && a[3] > c[1], false, `o balão cobre o parar com o alvo em ${x},${y}: ${JSON.stringify(b)}`);
  }
  // no celular a etiqueta é maior e fica mais embaixo (19/12/2026: o balão cobria o parar)
  await p.addStyleTag({ content: '.r-topo{top:132px!important} .r-parar{width:44px!important;height:44px!important}' });
  for (const y of [20, 70, 150, 230]) { await diz(E('ouvindo'), { tipo: 'responder', texto: 'Não guardei nenhuma senha.', x: 800, y }); const [a, c] = await p.evaluate(() => ['.r-aviso', '.r-parar'].map((s) => { const q = document.querySelector(s).getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; })); igual(a[1] >= c[3] || a[3] <= c[1], true, `etiqueta baixa, alvo em ${y}: ${JSON.stringify([a, c])}`); }
  igual(erros, [], 'sem erro na página');
  // a janela: de ferramenta no Windows (o navegador não conta como cobertura) e solta o teclado por cima da janela dela
  const c = fs.readFileSync(path.join(__dirname, '../interface/camada/principal.js'), 'utf8'), t = c.slice(c.indexOf('function teclado('), c.indexOf('ipcMain.on(\'solido\'')); igual(/win = new BrowserWindow\(\{[^}]*\{[^}]*\} : process\.platform === 'win32' \? \{ type: 'toolbar' \}/.test(c), true, 'a camada é janela de ferramenta');
  igual(t.indexOf('win.setAlwaysOnTop(false)') > 0 && t.indexOf('win.setAlwaysOnTop(false)') < t.indexOf('win.setFocusable(sim)'), true, 'desce antes de soltar');
  igual(/\['focus', true\], \['blur', false\]\]\) win\.on\(q, \(\) => \{ if \(digitando\) mandar\(\{ tipo: 'teclado', ligado: sim \}\)/.test(c), true, 'foi para outra janela com a caixa aberta: ele volta a trabalhar');
  await nav.close(); console.log(`caixa: ${feitos} ok`);
})().catch((e) => { console.error(e.message || e); process.exit(1); });
