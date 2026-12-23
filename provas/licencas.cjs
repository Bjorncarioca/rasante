// A limpeza da licença presa na versão antiga, sem Mac: quando limpa, quando não limpa e o que guarda.   node provas/licencas.cjs [mac.js]
const assert = require('assert'), Module = require('module'), path = require('path'), ARQ = path.resolve(process.argv[2] || path.join(__dirname, '../interface/camada/mac.js'));
let tela, controle, saida, chamou, falha; const carrega = Module._load;
Module._load = (n, ...r) => n === 'electron' ? { app: {}, shell: {}, systemPreferences: { getMediaAccessStatus: (q) => q === 'screen' ? tela : 'granted', isTrustedAccessibilityClient: () => controle } }
  : n === 'child_process' ? { execFile() {}, spawnSync: (c, a) => { chamou.push([path.posix.basename(c), ...a].join(' ')); return c.endsWith('codesign') ? { stdout: saida, status: 0 } : { status: falha ? 1 : 0 }; } } : carrega(n, ...r);
const poe = (plataforma, exe) => { Object.defineProperty(process, 'platform', { value: plataforma, configurable: true }); Object.defineProperty(process, 'execPath', { value: exe, configurable: true }); delete require.cache[ARQ]; return require(ARQ); };
const APP = path.resolve('/Applications/Rasante.app/Contents/MacOS/Rasante'), zera = () => chamou.filter((x) => x.startsWith('tccutil'));
const caso = (nome, o, q, ja, quer, guardou, limpou) => { tela = o.tela || 'denied'; controle = !!o.controle; saida = o.saida ?? 'designated => cdhash H"aa11"\n'; falha = o.falha; chamou = []; const g = [], r = poe(o.so || 'darwin', o.exe || APP).soltarAntiga(q, ja, (s) => { g.push(s); chamou.push('guarda'); }); assert.strictEqual(r, quer, nome); assert.deepStrictEqual(g, guardou, nome); assert.deepStrictEqual(zera(), limpou, nome); console.log('  ok', nome); };
const T = 'tccutil reset ScreenCapture br.com.rasante.app', C = 'tccutil reset Accessibility br.com.rasante.app';
caso('tela presa: limpa só ela', {}, 'tela', undefined, true, [{ tela: 'aa11' }], [T]); assert(chamou.indexOf('guarda') < chamou.indexOf(T), 'guarda antes de limpar');
caso('acessibilidade presa: limpa só ela e lembra da outra', {}, 'controle', { tela: 'aa11' }, true, [{ tela: 'aa11', controle: 'aa11' }], [C]);
caso('segundo clique antes de reabrir: não apaga a que acabou de ser dada', {}, 'tela', { tela: 'aa11' }, false, [], []);
caso('instalador novo: limpa outra vez', {}, 'tela', { tela: 'velha' }, true, [{ tela: 'aa11' }], [T]);
caso('liberada: não mexe', { tela: 'granted' }, 'tela', {}, false, [], []); caso('acessibilidade liberada: não mexe', { controle: true }, 'controle', {}, false, [], []);
caso('microfone: não é daqui', {}, 'microfone', {}, false, [], []); caso('pedido estranho: nada', {}, 'All', {}, false, [], []);
caso('assinatura fixa (conta da Apple): a licença sobrevive, não limpa', { saida: 'designated => identifier "br.com.rasante.app" and anchor apple generic' }, 'tela', {}, false, [], []);
caso('o Mac recusou: desfaz a marca, tenta no próximo clique', { falha: true }, 'tela', { controle: 'x' }, false, [{ controle: 'x', tela: 'aa11' }, { controle: 'x' }], [T]);
caso('rodando do código, fora do Rasante.app: não mexe', { exe: path.resolve('/x/Electron.app/Contents/MacOS/Electron') }, 'tela', {}, false, [], []);
caso('Windows: nada', { so: 'win32' }, 'tela', {}, false, [], []);
const pr = require('fs').readFileSync(path.join(__dirname, '../interface/camada/principal.js'), 'utf8'); assert.strictEqual((pr.match(/soltarAntiga/g) || []).length, 1, 'a limpeza é chamada num lugar só'); assert(/handle\('licenca-pedir'[^\n]*soltarAntiga\([^\n]*pedirLicenca\(/.test(pr), 'no clique em «Liberar», antes de pedir'); console.log('  ok só o clique em «Liberar» limpa');
console.log('licenças: tudo certo');
