// A casca ao abrir com uma versão nova na pasta de dados, sem Electron e sem tela: um Electron de mentira registra o que ela faria.   node provas/atualizar_casca.cjs
// Cada abertura é um processo node à parte; o «reinício» é outra abertura com o ambiente que a anterior deixou (app.relaunch() herda o ambiente).
const assert = require('assert'), fs = require('fs'), os = require('os'), path = require('path'), { spawnSync } = require('child_process'), Module = require('module');

if (process.argv[2] === '--filho') {      // uma abertura: carrega a principal.js instalada com o Electron de mentira
  const [, , , principal, relatorio, modo] = process.argv, dados = process.env.PROVA_DADOS, reg = { handlers: {}, protocolo: null, relaunch: 0, envNoRelaunch: null, exit: null, motor: null };
  if (process.env.PROVA_MAC) Object.defineProperty(process, 'platform', { value: 'darwin' });      // a casca do Mac (o `path` continua o do Windows: só muda o que ela decide)
  const S = new Proxy(function () {}, { get: (t, k) => (k === Symbol.toPrimitive ? () => 0 : k === 'then' ? undefined : S), apply: () => S, construct: () => S });
  const EE = require('events'), filhos = { ...require('child_process'),      // nenhum processo sobe daqui: o motor fica registrado
    spawn: (cmd, args, o = {}) => { const e = o.env || {}; reg.motor = { cmd, args, cwd: o.cwd, PYTHONPYCACHEPREFIX: e.PYTHONPYCACHEPREFIX || null, PYTHONDONTWRITEBYTECODE: e.PYTHONDONTWRITEBYTECODE || null }; return Object.assign(new EE(), { stderr: new EE(), kill: () => {} }); },
    spawnSync: () => ({ status: 0, stdout: '', stderr: '' }), execFile: (...x) => { const f = x.find((y) => typeof y === 'function'); if (f) setImmediate(() => f(null, '', '')); return S; } };
  const app = new Proxy({
    getPath: () => dados, whenReady: () => (['pronto', 'motor'].includes(modo) ? Promise.resolve() : new Promise(() => {})), requestSingleInstanceLock: () => modo !== 'segunda',
    commandLine: { hasSwitch: () => false }, relaunch: () => { reg.relaunch++; reg.envNoRelaunch = process.env.RASANTE_INSTALADO || null; },
    exit: (c) => { reg.exit = c; process.exit(0); }, quit: () => {}, setAsDefaultProtocolClient: (...x) => { reg.protocolo = x; return true; },
  }, { get: (t, k) => (k in t ? t[k] : S), set: (t, k, v) => { t[k] = v; return true; } });
  const eletron = new Proxy({ app, ipcMain: { handle: (c, f) => { reg.handlers[c] = f; }, on: () => {} } }, { get: (t, k) => (k in t ? t[k] : S) });
  const carregar = Module._load; Module._load = function (req, ...r) {
    if (req === 'electron') return eletron; if (req === 'child_process') return filhos;
    const m = carregar.call(this, req, ...r); if (/atualizar\.js$/.test(req) && m && 'CHAVE' in m) m.CHAVE = process.env.PROVA_CHAVE; return m;      // toda atualizar.js carregada (a instalada e a da pasta nova) com a chave desta prova
  };
  process.defaultApp = true;      // como no Windows: electron.exe "<instalado>\interface\camada"
  process.on('exit', () => {
    let versao = null; try { versao = reg.handlers.novidades ? reg.handlers.novidades(null, '').atual : null; } catch (e) { versao = 'erro: ' + e.message; }
    fs.writeFileSync(relatorio, JSON.stringify({ versao, env: process.env.RASANTE_INSTALADO || null, protocolo: reg.protocolo, relaunch: reg.relaunch, envNoRelaunch: reg.envNoRelaunch, exit: reg.exit, motor: reg.motor }));
  });
  if (modo === 'pronto') setTimeout(() => process.exit(0), 1500);
  if (modo === 'motor') { setTimeout(() => process.exit(0), 5200); if (process.env.PROVA_MEXER) setTimeout(() => fs.appendFileSync(process.env.PROVA_MEXER, '\nprint("mexido")\n'), 1500); }      // o motor sobe 4 s depois de pronta; quem mexe, mexe antes disso
  require(path.join(path.dirname(principal), 'atualizar.js')).CHAVE = process.env.PROVA_CHAVE;      // a chave desta prova, trocada por dentro do processo de teste
  require(principal);
  return;
}

const atu = require('../interface/camada/atualizar.js'), K = require('crypto').generateKeyPairSync('ed25519'), PUB = K.publicKey.export({ type: 'spki', format: 'der' }).toString('base64'), SEC = K.privateKey.export({ type: 'pkcs8', format: 'der' }).toString('base64');
const T = fs.mkdtempSync(path.join(os.tmpdir(), 'ras-casca-')), CAMADA = path.join(__dirname, '..', 'interface', 'camada'); process.on('exit', () => fs.rmSync(T, { recursive: true, force: true }));
function montar(raiz, versao, extra = {}) {
  fs.cpSync(CAMADA, path.join(raiz, 'interface', 'camada'), { recursive: true, filter: (f) => !/node_modules|package-lock\.json|__pycache__/.test(f) });
  for (const [r, t] of Object.entries({ VERSAO: versao + '\n', 'rasante/motor.py': '', ...extra })) { fs.mkdirSync(path.dirname(path.join(raiz, r)), { recursive: true }); fs.writeFileSync(path.join(raiz, r), t); }
}
const I = path.join(T, 'instalado'); montar(I, '1.3.0');
const casca = path.join(I, 'interface', 'camada'), base = { ...process.env, RASANTE_SEM_ATUALIZAR: '1', RASANTE_PYTHON: path.join(T, 'sem-python.exe'), PROVA_CHAVE: PUB };
delete base.RASANTE_INSTALADO; delete base.RASANTE_PROVA;
function dadosCom(nome, versao, extra) {
  const D = path.join(T, nome), P = path.join(D, 'codigo', versao); montar(P, versao, { '.pronta': '{}', ...extra });
  const t = JSON.stringify(atu.manifesto(P)); fs.writeFileSync(path.join(P, 'MANIFESTO.json'), t); fs.writeFileSync(path.join(P, 'MANIFESTO.sig'), atu.assinar(t, SEC));      // publicada: assinada com a chave da prova
  fs.writeFileSync(path.join(D, 'config.json'), JSON.stringify({ passeio: 1, chegada: { vista: true }, versao_vista: versao, pronto: false }));      // sem chegada, sem novidades e sem motor
  return D;
}
function abrir(D, env = {}, modo = '', principal = path.join(casca, 'principal.js')) {
  const rel = path.join(T, `rel-${Math.random().toString(36).slice(2)}.json`);
  const r = spawnSync(process.execPath, [__filename, '--filho', principal, rel, modo],{ env: { ...base, PROVA_DADOS: D, ...env }, encoding: 'utf8', timeout: 20000 });
  assert.ok(fs.existsSync(rel), `a abertura não terminou: ${(r.stderr || '').slice(-800)}`);
  return JSON.parse(fs.readFileSync(rel, 'utf8'));
}
const abrindo = (D, v) => { try { return fs.readFileSync(path.join(D, 'codigo', v, '.abrindo'), 'utf8'); } catch { return null; } };
try {
  // 1. abre a versão nova, e o recado da casca instalada não fica no ambiente
  const D = dadosCom('dados', '1.3.2');
  const r1 = abrir(D);
  assert.strictEqual(r1.versao, '1.3.2', 'abre a versão nova');
  assert.strictEqual(r1.env, null, 'RASANTE_INSTALADO não sobra no ambiente: o reinício herda o ambiente');
  assert.deepStrictEqual(r1.protocolo && r1.protocolo[2], [casca], 'rasante:// aponta para a casca instalada, não para a pasta da versão (que a limpeza apaga)');
  // 2. o reinício (app.relaunch herda o ambiente) abre de novo a versão nova, não o instalado
  const r2 = abrir(D, r1.env ? { RASANTE_INSTALADO: r1.env } : {});
  assert.strictEqual(r2.versao, '1.3.2', 'reiniciar não volta ao instalado');
  // 3. a versão que abre e não chega ao fim (erro depois do require): na terceira vez fica marcada e vale o instalado
  assert.strictEqual(abrindo(D, '1.3.2'), '2', 'cada abertura que não chegou ao fim conta');
  const r3 = abrir(D);
  assert.strictEqual(r3.versao, '1.3.0', 'duas aberturas sem chegar ao fim: volta ao instalado');
  assert.match((JSON.parse(fs.readFileSync(path.join(D, 'codigo', 'ruins.json'), 'utf8'))['1.3.2'] || {}).porque || '', /duas vezes/);
  // 4. a segunda janela (outra instância aberta por cima, pelo atalho ou por rasante://) não conta
  const D2 = dadosCom('dados2', '1.3.2');
  abrir(D2, {}, 'segunda'); abrir(D2, {}, 'segunda'); abrir(D2, {}, 'segunda');
  assert.strictEqual(abrindo(D2, '1.3.2'), null, 'a instância que não ganhou a vez não conta abertura');
  // 5. chegou ao fim da abertura: a conta zera
  const D3 = dadosCom('dados3', '1.3.2'), r5 = abrir(D3, {}, 'pronto');
  assert.strictEqual(r5.versao, '1.3.2'); assert.strictEqual(abrindo(D3, '1.3.2'), null, 'abriu inteira: a conta zera');
  // 6. quebra no require: fica marcada, reinicia, e o reinício já não leva o recado da casca
  const D4 = dadosCom('dados4', '1.3.2', { 'interface/camada/principal.js': 'throw new Error("quebrada de propósito")' }), r6 = abrir(D4);
  assert.strictEqual(r6.relaunch, 1); assert.strictEqual(r6.exit, 0); assert.strictEqual(r6.envNoRelaunch, null);
  assert.match(JSON.parse(fs.readFileSync(path.join(D4, 'codigo', 'ruins.json'), 'utf8'))['1.3.2'].porque, /quebrada de propósito/);
  assert.strictEqual(abrir(D4).versao, '1.3.0', 'depois de marcada, abre o instalado');
  // 7. casca instalada antiga (a 1.3.0 publicada não pergunta `podeAbrir`): a própria versão nova, com duas aberturas sem fim, se recusa
  const D5 = dadosCom('dados5', '1.3.2', { '.abrindo': '2' }), nova5 = path.join(D5, 'codigo', '1.3.2', 'interface', 'camada', 'principal.js'), rel7 = path.join(T, 'rel7.json');
  spawnSync(process.execPath, [__filename, '--filho', nova5, rel7, ''], { env: { ...base, PROVA_DADOS: D5, RASANTE_INSTALADO: I }, encoding: 'utf8', timeout: 20000 });
  const r7 = JSON.parse(fs.readFileSync(rel7, 'utf8'));
  assert.strictEqual(r7.relaunch, 1, 'reinicia'); assert.strictEqual(r7.exit, 0); assert.strictEqual(r7.envNoRelaunch, null);
  assert.ok((JSON.parse(fs.readFileSync(path.join(D5, 'codigo', 'ruins.json'), 'utf8'))['1.3.2']), 'fica marcada: a casca antiga, ao reabrir, pula ela');
  // 8. pasta da versão nova adulterada depois do download (ou plantada sem a assinatura certa): a casca abre o instalado
  const D6 = dadosCom('dados6', '1.3.2'); fs.appendFileSync(path.join(D6, 'codigo', '1.3.2', 'interface', 'camada', 'novidades.js'), '\n// plantado\n');
  assert.strictEqual(abrir(D6).versao, '1.3.0', 'adulterada: abre o instalado');
  // 9 a 12. o motor (4 s depois de pronta; nenhum processo sobe aqui, ele fica registrado)
  const comMotor = (D, v = '1.3.2') => { fs.writeFileSync(path.join(D, 'config.json'), JSON.stringify({ passeio: 1, chegada: { vista: true }, versao_vista: v, pronto: true })); return D; };
  const D7 = comMotor(dadosCom('dados7', '1.3.2')), r9 = abrir(D7, {}, 'motor');      // 9. controle: conferida, o motor sobe dela, com o cache do Python fora dela (Windows)
  assert.ok(r9.motor, 'o motor subiu'); assert.strictEqual(r9.relaunch, 0); assert.strictEqual(path.resolve(r9.motor.cwd), path.join(D7, 'codigo', '1.3.2'));
  assert.ok(r9.motor.PYTHONPYCACHEPREFIX && !path.resolve(r9.motor.PYTHONPYCACHEPREFIX).startsWith(path.join(D7, 'codigo')), 'Windows: o cache do Python fora da pasta conferida');
  const D8 = comMotor(dadosCom('dados8', '1.3.2')), r10 = abrir(D8, { PROVA_MEXER: path.join(D8, 'codigo', '1.3.2', 'rasante', 'motor.py') }, 'motor');      // 10. mexeram depois da conferência da abertura
  assert.strictEqual(r10.motor, null, 'o motor não sobe da pasta mexida'); assert.strictEqual(r10.relaunch, 1, 'reabre: a casca a recusa e baixa de novo');
  const D9 = comMotor(dadosCom('dados9', '1.3.2')), r11 = abrir(D9, { PROVA_MAC: '1' }, 'motor');      // 11. Mac: nenhum prefixo de cache (um .pyc plantado nele rodaria no lugar do .py conferido)
  assert.ok(r11.motor, 'o motor subiu no Mac'); assert.strictEqual(r11.motor.PYTHONPYCACHEPREFIX, null); assert.strictEqual(r11.motor.PYTHONDONTWRITEBYTECODE, '1');
  // 12. casca da 1.3.0 (sem `integra`) com a pasta que a 1.3.0 baixou (sem a lista dentro): o motor sobe, sem reabrir em roda
  const I0 = path.join(T, 'instalado-130'); montar(I0, '1.3.0'); fs.appendFileSync(path.join(I0, 'interface', 'camada', 'atualizar.js'), '\nmodule.exports.integra = undefined;      // a 1.3.0 não tinha\n');
  const D10 = comMotor(dadosCom('dados10', '1.3.2')); for (const f of ['MANIFESTO.json', 'MANIFESTO.sig']) fs.rmSync(path.join(D10, 'codigo', '1.3.2', f));
  const r12 = abrir(D10, { RASANTE_INSTALADO: I0 }, 'motor', path.join(D10, 'codigo', '1.3.2', 'interface', 'camada', 'principal.js'));
  assert.ok(r12.motor, 'o motor sobe com a casca antiga'); assert.strictEqual(r12.relaunch, 0, 'sem reabrir em roda');
  console.log('atualizar_casca: tudo certo');
} catch (e) { console.error(e); process.exitCode = 1; } finally { fs.rmSync(T, { recursive: true, force: true }); }
