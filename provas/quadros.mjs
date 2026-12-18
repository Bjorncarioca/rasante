// Quantos quadros por segundo a camada faz nesta máquina, e quanto processador gasta, em cada estado.   node provas/quadros.mjs   (abre a camada por cima da tela por uns 40 s; não toca em mouse nem teclado)
import { spawn, execFileSync } from 'child_process'; import path from 'path'; import os from 'os'; import fs from 'fs'; import { fileURLToPath } from 'url';
const R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), D = path.join(os.tmpdir(), 'rasante-quadros-' + Date.now()), P = 9377; fs.mkdirSync(D);
const c = spawn(path.join(R, 'interface/camada/node_modules/electron/dist/electron.exe'), [path.join(R, 'interface/camada'), '--user-data-dir=' + D, '--remote-debugging-port=' + P], { env: { ...process.env, RASANTE_PROVA: 'camada' }, stdio: 'ignore' });
const dorme = (ms) => new Promise((r) => setTimeout(r, ms));
try {
  let alvo; for (let i = 0; i < 60 && !alvo; i++) { await dorme(300); try { alvo = (await (await fetch(`http://127.0.0.1:${P}/json`)).json()).find((x) => x.url.includes('camada.html')); } catch { /* ainda abrindo */ } }
  const ws = new WebSocket(alvo.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r)); let n = 0; const espera = new Map(); ws.onmessage = (e) => { const m = JSON.parse(e.data); espera.get(m.id)?.(m.result?.result?.value); };
  const roda = (f, ...a) => new Promise((r) => { espera.set(++n, r); ws.send(JSON.stringify({ id: n, method: 'Runtime.evaluate', params: { expression: `(${f})(...${JSON.stringify(a)})`, awaitPromise: true, returnByValue: true } })); });
  const cpu = () => Number(execFileSync('powershell', ['-NoProfile', '-c', `$i=@(${c.pid}); $t=Get-CimInstance Win32_Process -Filter "Name='electron.exe'"; $t | ? { $_.CommandLine -like '*${path.basename(D)}*' } | % { (Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue).CPU } | measure -Sum | % { $_.Sum.ToString([Globalization.CultureInfo]::InvariantCulture) }`], { encoding: 'utf8' }).trim() || 0);
  console.log('tela', JSON.stringify(await roda(() => [innerWidth, innerHeight, devicePixelRatio])));
  for (const [nome, que] of [['ouvindo, calado', 'quieto'], ['ouvindo, com voz', 'voz'], ['cursor voando', 'voo'], ['escrevendo no cartão', 'cartao']]) {
    const a = cpu(), t = Date.now();
    const r = await roda((que) => new Promise((fim) => {
      const r = window.rasante, w = innerWidth, h = innerHeight, q = []; let desenhos = 0; const d0 = r.aurora; r.receber({ tipo: 'estado', estado: que === 'voo' || que === 'cartao' ? 'agindo' : 'ouvindo' }); const fr = r.ctx.clearRect.bind(r.ctx); r.ctx.clearRect = (...a) => { desenhos++; fr(...a); };
      let k = 0; const rel = setInterval(() => { k++; if (que === 'voz' || que === 'quieto') r.receber({ tipo: 'voz', volume: que === 'voz' ? .4 + .3 * Math.sin(k) : 0, graves: .3, agudos: .2 }); if (que === 'voo' && k % 14 === 0) r.receber({ tipo: 'voar', x: w * (.2 + .6 * ((k / 14) % 2)), y: h * (.3 + .4 * ((k / 28) % 1)), ms: 260 }); if (que === 'cartao' && k % 3 === 0) r.receber({ tipo: 'escrever', texto: 'Resumo da página:\n' + '- um ponto importante do texto que está na tela\n'.repeat(Math.min(12, 1 + k / 12 | 0)), fim: false }); }, 45);
      let ant = performance.now(); const t0 = ant; const passo = (t) => { q.push(t - ant); ant = t; if (t - t0 < 7000) requestAnimationFrame(passo); else { clearInterval(rel); delete r.ctx.clearRect; q.sort((a, b) => a - b); fim({ fps: Math.round(1000 * q.length / 7000), pior1: Math.round(q[q.length * .99 | 0]), desenhos: Math.round(desenhos / 7) }); } }; requestAnimationFrame(passo);
    }), que);
    const g = 100 * (cpu() - a) / ((Date.now() - t) / 1000); console.log(`${nome.padEnd(22)} ${r.fps} quadros/s · 1% piores ${r.pior1} ms · ${r.desenhos} desenhos/s · ${g.toFixed(0)}% de um núcleo`);
  }
  ws.close();
} finally { try { execFileSync('taskkill', ['/F', '/T', '/PID', String(c.pid)], { stdio: 'ignore' }); } catch { /* já saiu */ } await dorme(800); fs.rmSync(D, { recursive: true, force: true }); }
