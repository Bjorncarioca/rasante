// A licença presa na versão antiga, num Mac de verdade com o SIP desligado (só a máquina de prova): concede ao Rasante A, instala o B por cima, entrega o código novo e confere que a entrada velha sai uma vez só.
//   node provas/licencas_mac.cjs <A.app> <B.app> <pasta do código novo, assinada> [saída.txt]
const assert = require('assert'), fs = require('fs'), os = require('os'), path = require('path'), { spawnSync } = require('child_process');
const [, , A, B, NOVO, SAIDA] = process.argv, APP = '/Applications/Rasante.app', DADOS = path.join(os.homedir(), 'Library/Application Support/Rasante'), DB = '/Library/Application Support/com.apple.TCC/TCC.db', DONO = 'br.com.rasante.app', SERV = ['kTCCServiceScreenCapture', 'kTCCServiceAccessibility'];
const dorme = (ms) => new Promise((r) => setTimeout(r, ms)), sh = (c) => { const r = spawnSync('bash', ['-c', c], { encoding: 'utf8', maxBuffer: 1e8 }); return (r.stdout || '').trim() || (r.stderr || '').trim(); };
const log = (...x) => { const l = x.map((v) => typeof v === 'string' ? v : JSON.stringify(v)).join(' '); console.log(l); if (SAIDA) fs.appendFileSync(SAIDA, l + '\n'); };
const sql = (q) => sh(`sudo sqlite3 '${DB}' "${q}"`);
const linhas = () => sql(`SELECT service||'='||auth_value FROM access WHERE client='${DONO}' AND service IN ('${SERV.join("','")}') ORDER BY service`).split('\n').filter((x) => x.startsWith('kTCC')).map((x) => x.replace('kTCCService', ''));
const req = () => sh(`codesign -d -r- '${APP}' 2>/dev/null`).replace(/^.*designated => /s, '').trim();
function liga(valor = 2) {      // o que a chave dos Ajustes grava: a entrada com a assinatura do aplicativo que está instalado agora
  fs.writeFileSync('/tmp/req.txt', req()); const hex = sh("csreq -r /tmp/req.txt -b /tmp/req.bin && xxd -p /tmp/req.bin | tr -d '\\n'"); assert(/^[0-9a-f]+$/.test(hex), 'csreq: ' + hex);
  for (const s of SERV) { const e = sql(`INSERT OR REPLACE INTO access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,indirect_object_identifier,flags) VALUES('${s}','${DONO}',0,${valor},4,1,X'${hex}','UNUSED',0);`); assert(!e, 'sqlite: ' + e); }
  sh('sudo killall tccd; true');
}
const sai = async () => { sh("pkill -f 'Rasante.app/Contents'; true"); await dorme(2500); };
const poe = async (de) => { await sai(); sh(`rm -rf '${APP}' && ditto '${de}' '${APP}'`); assert(fs.existsSync(APP), 'não instalou'); };
const ESTADO = "(() => { const { systemPreferences: s } = process.mainModule.require('electron'); return JSON.stringify({ tela: s.getMediaAccessStatus('screen') === 'granted', controle: s.isTrustedAccessibilityClient(false) }); })()";
async function roda(porta, qual, expression) {
  let url; for (let i = 0; i < 60 && !url; i++) { await dorme(500); try { url = (await (await fetch(`http://127.0.0.1:${porta}/json`)).json()).find((x) => x.url.includes(qual) || !qual)?.webSocketDebuggerUrl; } catch { /* abrindo */ } } assert(url, 'não abriu: ' + (qual || 'casca'));
  const ws = new WebSocket(url); await new Promise((r, f) => { ws.onopen = r; ws.onerror = f; });
  const v = await new Promise((r) => { ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id === 1) r(d.result); }; ws.send(JSON.stringify({ id: 1, method: 'Runtime.evaluate', params: { returnByValue: true, expression } })); });
  ws.close(); assert(v.result && v.result.value, JSON.stringify(v)); return v.result.value;
}
const estado = async () => { await dorme(7000); return JSON.parse(await roda(9229, '', ESTADO)); };
const abre = async () => { await sai(); sh(`open '${APP}' --args --inspect=9229 --remote-debugging-port=9337`); return estado(); };      // pelo LaunchServices, como a pessoa abre: o dono da licença tem de ser o Rasante, e não o terminal
const libera = async (nome) => { await roda(9337, 'configurar.html', `(() => { const d = [...document.querySelectorAll('#licencasLista .licenca')].find((x) => x.querySelector('b').textContent === '${nome}'); d.querySelector('button').click(); return 'ok'; })()`); await dorme(6000); };      // o botão do painel, de verdade
const ligadas = () => linhas().filter((x) => x.endsWith('=2'));
const limpa = () => { try { return JSON.parse(fs.readFileSync(path.join(DADOS, 'config.json'), 'utf8')).licenca_limpa || null; } catch { return null; } };
(async () => {
  log(sh('sw_vers -productVersion'), sh('uname -m'), sh('csrutil status')); fs.mkdirSync(DADOS, { recursive: true });
  fs.writeFileSync(path.join(DADOS, 'config.json'), JSON.stringify({ passeio: 1, chegada: { vista: true }, versao_vista: '9.9.9', chamar: false, aprender: false, diario: false, pronto: false }));
  await poe(A); log('A', fs.readFileSync(APP + '/Contents/Resources/app/VERSAO', 'utf8').trim(), req()); liga(); let v = await abre(); log('1. A com a chave ligada:', v, linhas()); assert(v.tela && v.controle, 'a prova não consegue conceder: não prova nada');
  await poe(B); log('B', fs.readFileSync(APP + '/Contents/Resources/app/VERSAO', 'utf8').trim(), req()); v = await abre(); log('2. B por cima, chave ainda ligada na lista:', v, linhas()); assert(!v.tela && !v.controle && linhas().every((x) => x.endsWith('=2')) && linhas().length === 2, 'o defeito não se repetiu');
  for (const n of [0, 2]) sql(`UPDATE access SET auth_value=${n} WHERE client='${DONO}'`); sh('sudo killall tccd; true'); v = await abre(); log('3. desligar e ligar a chave:', v, linhas()); assert(!v.tela && !v.controle, 'desligar e ligar consertou');
  await sai(); const ver = fs.readFileSync(path.join(NOVO, 'VERSAO'), 'utf8').trim(), P = path.join(DADOS, 'codigo', ver); fs.mkdirSync(path.dirname(P), { recursive: true }); sh(`ditto '${NOVO}' '${P}'`); assert(require(APP + '/Contents/Resources/app/interface/camada/atualizar.js').integra(P), 'a pasta nova não confere');
  const antes = req(); v = await abre(); log('4. código', ver, 'entregue pela atualização, sem clicar em nada:', v, linhas()); assert(ligadas().length === 2 && !limpa(), 'mexeu sem a pessoa pedir');
  await libera('Gravação de Tela'); log('5. clicou em «Liberar» da tela:', linhas(), limpa()); assert(!ligadas().some((x) => x.startsWith('ScreenCapture')) && ligadas().length === 1 && antes.includes(limpa().tela), 'a entrada velha da tela ficou, ou saiu a outra');
  if (!sh('pgrep -xo Rasante')) await abre(); await libera('Acessibilidade'); log('   e da acessibilidade:', linhas(), limpa()); assert(!ligadas().length && antes.includes(limpa().controle), 'a entrada velha da acessibilidade ficou'); assert.strictEqual(req(), antes, 'o aplicativo instalado mudou');
  liga(); const agora = sh('pgrep -xo Rasante'); if (agora) { const l = await roda(9337, 'configurar.html', "document.querySelector('#licencas').hidden ? 'liberado' : 'falta'"); if (l === 'falta') { await libera('Gravação de Tela').catch(() => {}); assert.strictEqual(ligadas().length, 2, 'o segundo clique apagou a licença nova'); } log('6. chave ligada, antes de reabrir o painel diz:', l, linhas()); }
  v = await abre(); log('7. reaberto:', v, linhas()); assert(v.tela && v.controle && ligadas().length === 2, 'a licença nova não valeu');
  const pid = sh('pgrep -xo Rasante'); await roda(9229, '', "(() => { const { app } = process.mainModule.require('electron'); setTimeout(() => { app.relaunch(); app.quit(); }, 300); return 'ok'; })()"); for (let i = 0; i < 40 && [pid, ''].includes(sh('pgrep -xo Rasante')); i++) await dorme(500);
  v = await estado(); log('8. pelo «Reiniciar»:', v, linhas()); assert(sh('pgrep -xo Rasante') !== pid && ligadas().length === 2, 'o «Reiniciar» apagou a licença boa'); await sai(); log('licenças no Mac: tudo certo'); process.exit(0);
})().catch((e) => { log('FALHOU', e.message); log(sh(`sudo sqlite3 '${DB}' '.schema access' | head -30; tail -c 1500 '${DADOS}/motor-erro.txt' 2>/dev/null; pgrep -fl Rasante | cut -c1-160`)); process.exit(1); });
