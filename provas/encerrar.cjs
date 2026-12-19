// O programa fecha mesmo que, na hora de sair, nasça uma janela nova ou o motor continue falando. Cada recado que chegava depois de a janela morrer virava um erro, o erro abria uma caixa, e a caixa
// segurava o programa para sempre (Mac, 19/12/2026: 2 de 8).   node provas/encerrar.cjs
let pw; try { pw = require(process.env.PLAYWRIGHT || 'playwright'); } catch { console.log('encerrar: pulei (falta o playwright)'); process.exit(0); }
const fs = require('fs'), os = require('os'), path = require('path'), R = path.join(__dirname, '..'), EXE = process.env.RASANTE_ELECTRON || path.join(R, 'interface/camada/node_modules/electron/dist/electron.exe');
if (!fs.existsSync(EXE)) { console.log('encerrar: pulei (falta o electron)'); process.exit(0); }
const PY = process.env.RASANTE_PYTHON || [process.resourcesPath, R].map((r) => path.join(r || '', process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python')).find((c) => fs.existsSync(c)) || 'python3';
const mata = (p) => { if (process.platform === 'win32') require('child_process').spawnSync('taskkill', ['/PID', String(p.pid), '/T', '/F']); else p.kill('SIGKILL'); };      // no Windows o processo que se vê é só a casca: matar ele sozinho deixava o programa preso na tela
const dorme = (ms) => new Promise((r) => setTimeout(r, ms));
const FALADOR = `import json, os, socket, threading, time
s = socket.create_connection(("127.0.0.1", int(os.environ["RASANTE_PORTA"]))); s.sendall((json.dumps({"tipo": "ola", "senha": os.environ["RASANTE_SENHA"]}) + "\\n").encode())
def le():
    while s.recv(65536): pass
threading.Thread(target=le, daemon=True).start(); open(os.environ["FALADOR"], "w").close()
m = "".join(json.dumps(x) + "\\n" for x in ({"tipo": "legenda", "texto": "oi", "x": 10, "y": 10}, {"tipo": "monitor", "area": None}, {"tipo": "escuta", "ligada": False, "porque": "parei"}, {"tipo": "mic", "ligar": True})).encode()
while True: s.sendall(m); time.sleep(.001)
`;
(async () => {
  for (const [nome, estraga, falador] of [['sem nada no caminho'], ['com uma janela nova no meio da saída', true], ...[1, 2, 3, 4].map((n) => [`com o motor falando até o fim, vez ${n}`, false, true])]) {
    const D = fs.mkdtempSync(path.join(os.tmpdir(), 'rasante-sai-')); fs.writeFileSync(path.join(D, 'config.json'), JSON.stringify({ pronto: !!falador, chamar: false, abertura: false, chegada: { feita: true } })); if (falador) { fs.mkdirSync(path.join(D, 'rasante')); fs.writeFileSync(path.join(D, 'rasante/__init__.py'), ''); fs.writeFileSync(path.join(D, 'rasante/motor.py'), FALADOR); }
    const a = await pw._electron.launch({ executablePath: EXE, args: [path.join(R, 'interface/camada'), '--user-data-dir=' + D], env: { ...process.env, RASANTE_PYTHON: falador ? PY : 'nao-existe', ...(falador ? { PYTHONSAFEPATH: '1', PYTHONPATH: D, FALADOR: path.join(D, 'falou') } : {}) } }), p = a.process(); await dorme(2500);
    if (falador) { for (let i = 0; i < 100 && !fs.existsSync(path.join(D, 'falou')); i++) await dorme(100); if (!fs.existsSync(path.join(D, 'falou'))) { mata(p); console.error('FALHOU: o motor falso não ligou'); process.exit(1); } await dorme(700); }
    let saiu = 0; const t0 = Date.now(); p.once('exit', () => { saiu = Date.now(); });
    a.evaluate(({ app, BrowserWindow }, estraga) => { if (estraga) app.on('before-quit', () => { globalThis.segura = new BrowserWindow({ show: false }); globalThis.segura.on('close', (e) => e.preventDefault()); }); setImmediate(() => app.quit()); }, estraga).catch(() => {});
    for (let i = 0; i < 80 && !saiu; i++) await dorme(100); if (!saiu) { mata(p); console.error(`FALHOU: ${nome}: não saiu em 8 s`); process.exit(1); } console.log(`  ok ${nome}: saiu em ${((saiu - t0) / 1000).toFixed(1)} s`); await dorme(300); fs.rmSync(D, { recursive: true, force: true, maxRetries: 20, retryDelay: 200 });
  }
  console.log('encerrar: 6 ok'); process.exit(0);
})().catch((e) => { console.error('FALHOU', e.message || e); process.exit(1); });
