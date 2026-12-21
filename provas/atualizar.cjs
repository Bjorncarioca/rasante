// A atualização sozinha (21/12/2026), com um servidor local no lugar do GitHub.   node provas/atualizar.cjs
const assert = require('assert'), fs = require('fs'), os = require('os'), path = require('path'), http = require('http');
const a = require('../interface/camada/atualizar.js');

assert.ok(a.maior('1.10.0', '1.9.3') && a.maior('1.3.0', '1.2.9') && !a.maior('1.3.0', '1.3.0') && !a.maior('1.2.0', '1.3.0') && a.maior('2', '1.9.9'));
const L = [{ versao: '1.3.0' }, { versao: '1.2.0' }];
assert.deepStrictEqual(a.aoAbrir({ versao_vista: '1.2.0' }, '1.3.0', L), { abrir: true, desde: '1.2.0' }, 'atualizou: o que mudou desde a vista');
assert.deepStrictEqual(a.aoAbrir({ versao_vista: '1.3.0' }, '1.3.0', L), { abrir: false });
assert.deepStrictEqual(a.aoAbrir({ versao_vista: '1.4.0' }, '1.3.0', L), { abrir: false }, 'voltou ao instalado: não mostra nada');
assert.deepStrictEqual(a.aoAbrir({ passeio: 1, chegada: {} }, '1.3.0', L), { abrir: true, desde: '1.2.0' }, 'já usava e reinstalou: só a de agora');
assert.deepStrictEqual(a.aoAbrir({ chegada: { feita: true } }, '1.3.0', L), { abrir: true, desde: '1.2.0' });
assert.deepStrictEqual(a.aoAbrir({ passeio: 0, chegada: {} }, '1.3.0', L), { abrir: false }, 'instalação nova: nada a contar');
const T = fs.mkdtempSync(path.join(os.tmpdir(), 'ras-atu-')), escrever = (raiz, rel, txt) => { fs.mkdirSync(path.dirname(path.join(raiz, rel)), { recursive: true }); fs.writeFileSync(path.join(raiz, rel), txt); };
function arvore(raiz, versao, extra = {}) {
  const base = { VERSAO: versao + '\n', 'requisitos.txt': 'numpy==2.2.6\n', 'rasante/__init__.py': '', 'rasante/motor.py': 'print("motor")\n', 'rasante/oracoes.py': 'X = 1\n', 'interface/camada/principal.js': '// casca\n', 'interface/camada/atualizar.js': '// atu\n', 'marca/oficial/rasante-simbolo.svg': '<svg/>\n', 'NOVIDADES.json': JSON.stringify([{ versao, data: '2026-12-21', itens: [{ tipo: 'novo', texto: 'x' }] }, { versao: '1.2.0', itens: [] }]) };
  for (const [rel, txt] of Object.entries({ ...base, ...extra })) if (txt !== null) escrever(raiz, rel, txt);
}
// o instalado veio do instalador do Windows: com CRLF e com lixo que não entra na lista
const inst = path.join(T, 'instalado'); arvore(inst, '1.2.0', { 'rasante/motor.py': 'print("motor")\r\n', 'rasante/__pycache__/x.pyc': 'lixo', 'interface/camada/node_modules/electron/x.js': 'lixo' });
assert.deepStrictEqual(a.listar(inst).filter((r) => /pycache|node_modules/.test(r)), [], 'lixo não entra na lista');
escrever(inst, 'VERSAO', '1.2.0\r\n'); assert.strictEqual(a.soma(path.join(inst, 'VERSAO')), require('crypto').createHash('sha256').update('1.2.0\n').digest('hex'), 'VERSAO (sem extensão) também é texto, com a barra do Windows no caminho');
assert.strictEqual(a.soma(path.join(inst, 'rasante/motor.py')), require('crypto').createHash('sha256').update('print("motor")\n').digest('hex'), 'a soma é a do texto, não a da quebra de linha');
// o publicado: 1.3.0 muda oracoes.py e ganha um arquivo
const pub = path.join(T, 'publicado'); arvore(pub, '1.3.0', { 'rasante/oracoes.py': 'X = 2\n', 'rasante/novo.py': 'Y = 1\n' });
fs.writeFileSync(path.join(pub, 'MANIFESTO.json'), JSON.stringify(a.manifesto(pub)));
const pedidos = []; let adulterar = '';
const srv = http.createServer((req, res) => {
  const rel = decodeURIComponent(req.url.replace(/^\/main\//, '')); pedidos.push(rel);
  const f = path.join(pub, ...rel.split('/'));
  if (!fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200); res.end(rel === adulterar ? 'X = 666\n' : fs.readFileSync(f));
});
srv.listen(0, '127.0.0.1', async () => {
  try {
    const de = `http://127.0.0.1:${srv.address().port}`, dados = path.join(T, 'dados');
    // 1. arquivo adulterado no caminho: nada vale, nada fica pela metade
    adulterar = 'rasante/oracoes.py'; let r = await a.procurar({ codigo: inst, instalado: inst, dados, de, mac: false });
    assert.strictEqual(r.estado, 'erro'); assert.match(r.porque, /diferente do publicado/); assert.strictEqual(a.escolher(inst, dados), null, 'pasta incompleta nunca é escolhida');
    // 2. chega inteira: baixa só o que mudou (o CRLF do instalado não conta como mudança)
    adulterar = ''; pedidos.length = 0; const avisos = [];
    r = await a.procurar({ codigo: inst, instalado: inst, dados, de, mac: false, aviso: (x) => avisos.push(x.estado) });
    assert.strictEqual(r.estado, 'pronta', JSON.stringify(r)); assert.strictEqual(r.versao, '1.3.0'); assert.deepStrictEqual(avisos, ['baixando']);
    assert.deepStrictEqual(pedidos.filter((p) => p !== 'MANIFESTO.json').sort(), ['NOVIDADES.json', 'VERSAO', 'rasante/novo.py', 'rasante/oracoes.py'], 'só o que mudou vem pela internet');
    assert.strictEqual(fs.readFileSync(path.join(r.pasta, 'rasante/oracoes.py'), 'utf8'), 'X = 2\n'); assert.ok(fs.existsSync(path.join(r.pasta, 'rasante/motor.py')));
    assert.strictEqual(a.escolher(inst, dados), r.pasta, 'ao reiniciar, abre a versão nova');
    assert.strictEqual((await a.procurar({ codigo: inst, instalado: inst, dados, de })).estado, 'pronta', 'já baixada: não baixa de novo');
    assert.strictEqual((await a.procurar({ codigo: r.pasta, instalado: inst, dados, de })).estado, 'nada', 'rodando a nova: nada a fazer');
    assert.deepStrictEqual(a.novidades(r.pasta, '1.2.0').map((v) => v.versao), ['1.3.0']);
    // 3. falhou ao abrir: fica marcada, e o Rasante volta ao instalado (e não baixa a mesma de novo)
    a.marcarRuim(dados, '1.3.0', 'teste'); assert.strictEqual(a.escolher(inst, dados), null); assert.strictEqual((await a.procurar({ codigo: inst, instalado: inst, dados, de })).estado, 'nada');
    // 4. mudou o Python por baixo: só o instalador traz
    const d2 = path.join(T, 'dados2'); escrever(pub, 'requisitos.txt', 'numpy==2.3.0\n'); fs.writeFileSync(path.join(pub, 'MANIFESTO.json'), JSON.stringify(a.manifesto(pub)));
    assert.strictEqual((await a.procurar({ codigo: inst, instalado: inst, dados: d2, de })).estado, 'instalador');
    // 5. lista com nome que sai da pasta: recusa
    const m = a.manifesto(pub); m.arquivos['../../fora.txt'] = m.arquivos.VERSAO; escrever(pub, 'requisitos.txt', 'numpy==2.2.6\n'); m.arquivos['requisitos.txt'] = a.manifesto(pub).arquivos['requisitos.txt']; fs.writeFileSync(path.join(pub, 'MANIFESTO.json'), JSON.stringify(m));
    r = await a.procurar({ codigo: inst, instalado: inst, dados: path.join(T, 'dados3'), de }); assert.strictEqual(r.estado, 'erro'); assert.match(r.porque, /nome estranho/); assert.ok(!fs.existsSync(path.join(T, 'fora.txt')));
    // 6. sem internet: erro calado, tenta de novo depois
    assert.strictEqual((await a.procurar({ codigo: inst, instalado: inst, dados, de: 'http://127.0.0.1:1' })).estado, 'erro');
    // 7. limpar deixa só a em uso e a nova
    fs.mkdirSync(path.join(dados, 'codigo', '1.1.0'), { recursive: true }); a.limpar(dados, [r.pasta, path.join(dados, 'codigo', '1.3.0')]);
    assert.deepStrictEqual(fs.readdirSync(path.join(dados, 'codigo')).sort(), ['1.3.0', 'ruins.json']);
    console.log('atualizar: tudo certo');
  } catch (e) { console.error(e); process.exitCode = 1; } finally { srv.close(); fs.rmSync(T, { recursive: true, force: true }); }
});
