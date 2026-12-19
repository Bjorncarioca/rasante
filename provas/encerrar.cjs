// O programa fecha mesmo que, na hora de sair, o motor peça o microfone ou o sistema reative o aplicativo (no Mac isso criava uma janela nova e ele nunca saía, 19/12/2026).   node provas/encerrar.cjs
let pw; try { pw = require(process.env.PLAYWRIGHT || 'playwright'); } catch { console.log('encerrar: pulei (falta o playwright)'); process.exit(0); }
const fs = require('fs'), os = require('os'), path = require('path'), R = path.join(__dirname, '..'), EXE = process.env.RASANTE_ELECTRON || path.join(R, 'interface/camada/node_modules/electron/dist/electron.exe');
if (!fs.existsSync(EXE)) { console.log('encerrar: pulei (falta o electron)'); process.exit(0); }
const dorme = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  for (const [nome, estraga] of [['sem nada no caminho', false], ['com uma janela nova no meio da saída', true]]) {
    const D = fs.mkdtempSync(path.join(os.tmpdir(), 'rasante-sai-')); fs.writeFileSync(path.join(D, 'config.json'), JSON.stringify({ pronto: false, chamar: false, abertura: false, chegada: { feita: true } }));
    const a = await pw._electron.launch({ executablePath: EXE, args: [path.join(R, 'interface/camada'), '--user-data-dir=' + D], env: { ...process.env, RASANTE_PYTHON: 'nao-existe' } }), p = a.process(); await dorme(2500); let saiu = 0; const t0 = Date.now(); p.once('exit', () => { saiu = Date.now(); });
    a.evaluate(({ app, BrowserWindow }, estraga) => { if (estraga) app.on('before-quit', () => { globalThis.segura = new BrowserWindow({ show: false }); globalThis.segura.on('close', (e) => e.preventDefault()); }); setImmediate(() => app.quit()); }, estraga).catch(() => {});
    for (let i = 0; i < 80 && !saiu; i++) await dorme(100); if (!saiu) { p.kill(); console.error(`FALHOU: ${nome}: não saiu em 8 s`); process.exit(1); } console.log(`  ok ${nome}: saiu em ${((saiu - t0) / 1000).toFixed(1)} s`); await dorme(300); fs.rmSync(D, { recursive: true, force: true });
  }
  console.log('encerrar: 2 ok'); process.exit(0);
})().catch((e) => { console.error('FALHOU', e.message || e); process.exit(1); });
