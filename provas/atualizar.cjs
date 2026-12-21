// A atualização sozinha (21/12/2026), com um servidor local no lugar do GitHub.   node provas/atualizar.cjs
const assert = require('assert'), fs = require('fs'), os = require('os'), path = require('path'), http = require('http');
const a = require('../interface/camada/atualizar.js');
const sha = (s) => require('crypto').createHash('sha256').update(s).digest('hex');
// a assinatura: um par de chaves só desta prova; a pública entra por dentro do processo (nunca por variável de ambiente)
const par = (k = require('crypto').generateKeyPairSync('ed25519')) => ({ pub: k.publicKey.export({ type: 'spki', format: 'der' }).toString('base64'), sec: k.privateKey.export({ type: 'pkcs8', format: 'der' }).toString('base64') });
const CHAVE = par(), OUTRA = par(); a.CHAVE = CHAVE.pub;
function publicar(dir, man, sec = CHAVE.sec) { const t = JSON.stringify(man); fs.writeFileSync(path.join(dir, 'MANIFESTO.json'), t); fs.writeFileSync(path.join(dir, 'MANIFESTO.sig'), a.assinar(t, sec)); }
const assinarPasta = (p, sec) => publicar(p, a.manifesto(p), sec);

assert.ok(a.maior('1.10.0', '1.9.3') && a.maior('1.3.0', '1.2.9') && !a.maior('1.3.0', '1.3.0') && !a.maior('1.2.0', '1.3.0') && a.maior('2', '1.9.9'));
assert.ok(a.maior('1.3.1', '1.3.0') && !a.maior('1.3.0', '1.3.1'), 'o terceiro número conta');
const L = [{ versao: '1.3.0' }, { versao: '1.2.0' }];
assert.deepStrictEqual(a.aoAbrir({ versao_vista: '1.2.0' }, '1.3.0', L), { abrir: true, desde: '1.2.0' }, 'atualizou: o que mudou desde a vista');
assert.deepStrictEqual(a.aoAbrir({ versao_vista: '1.3.0' }, '1.3.0', L), { abrir: false });
assert.deepStrictEqual(a.aoAbrir({ versao_vista: '1.4.0' }, '1.3.0', L), { abrir: false }, 'voltou ao instalado: não mostra nada');
assert.deepStrictEqual(a.aoAbrir({ passeio: 1, chegada: {} }, '1.3.0', L), { abrir: true, desde: '1.2.0' }, 'já usava e reinstalou: só a de agora');
assert.deepStrictEqual(a.aoAbrir({ chegada: { feita: true } }, '1.3.0', L), { abrir: true, desde: '1.2.0' });
assert.deepStrictEqual(a.aoAbrir({ passeio: 0, chegada: {} }, '1.3.0', L), { abrir: false }, 'instalação nova: nada a contar');
const T = fs.mkdtempSync(path.join(os.tmpdir(), 'ras-atu-')); process.on('exit', () => fs.rmSync(T, { recursive: true, force: true }));      // também quando uma asserção de cima falha
const escrever =(raiz, rel, txt) => { fs.mkdirSync(path.dirname(path.join(raiz, rel)), { recursive: true }); fs.writeFileSync(path.join(raiz, rel), txt); };
function arvore(raiz, versao, extra = {}) {
  const base = { VERSAO: versao + '\n', 'requisitos.txt': 'numpy==2.2.6\n', 'rasante/__init__.py': '', 'rasante/motor.py': 'print("motor")\n', 'rasante/oracoes.py': 'X = 1\n', 'interface/camada/principal.js': '// casca\n', 'interface/camada/atualizar.js': '// atu\n', 'marca/oficial/rasante-simbolo.svg': '<svg/>\n', 'NOVIDADES.json': JSON.stringify([{ versao, data: '2026-12-21', itens: [{ tipo: 'novo', texto: 'x' }] }, { versao: '1.2.0', itens: [] }]) };
  for (const [rel, txt] of Object.entries({ ...base, ...extra })) if (txt !== null) escrever(raiz, rel, txt);
}
// a janela «O que há de novo»: da mais nova para a mais velha, e nada depois da versão em uso; a reinstalação mostra só a de agora
const nov = path.join(T, 'novidades'); arvore(nov, '1.3.0', { 'NOVIDADES.json': JSON.stringify([{ versao: '1.2.0' }, { versao: '1.4.0' }, { versao: '1.3.0' }, { versao: '1.1.0' }]) });
assert.deepStrictEqual(a.novidades(nov, '').map((v) => v.versao), ['1.3.0', '1.2.0', '1.1.0']);
assert.deepStrictEqual(a.aoAbrir({ passeio: 1 }, '1.3.0', a.novidades(nov, '')), { abrir: true, desde: '1.2.0' });
// o instalado veio do instalador do Windows: com CRLF e com lixo que não entra na lista
const inst = path.join(T, 'instalado'); arvore(inst, '1.2.0', { 'rasante/motor.py': 'print("motor")\r\n', 'rasante/__pycache__/x.pyc': 'lixo', 'interface/camada/node_modules/electron/x.js': 'lixo' });
assert.deepStrictEqual(a.listar(inst).filter((r) => /pycache|node_modules/.test(r)), [], 'lixo não entra na lista');
escrever(inst, 'VERSAO', '1.2.0\r\n'); assert.strictEqual(a.soma(path.join(inst, 'VERSAO')), require('crypto').createHash('sha256').update('1.2.0\n').digest('hex'), 'VERSAO (sem extensão) também é texto, com a barra do Windows no caminho');
assert.strictEqual(a.soma(path.join(inst, 'rasante/motor.py')), require('crypto').createHash('sha256').update('print("motor")\n').digest('hex'), 'a soma é a do texto, não a da quebra de linha');
// o publicado: 1.3.0 muda oracoes.py e ganha um arquivo. Quem publica no Windows tem o VERSAO com CRLF; o GitHub entrega LF
const pub = path.join(T, 'publicado'); arvore(pub, '1.3.0', { 'rasante/oracoes.py': 'X = 2\n', 'rasante/novo.py': 'Y = 1\n', VERSAO: '1.3.0\r\n' });
publicar(pub, a.manifesto(pub)); escrever(pub, 'VERSAO', '1.3.0\n');
const pedidos = []; let adulterar = '', servir = pub;
const srv = http.createServer((req, res) => {
  if (req.url.startsWith('/roda/')) { res.writeHead(302, { location: req.url }); return res.end(); }      // redirecionamento em roda
  const rel = decodeURIComponent(req.url.replace(/^\/main\//, '')); pedidos.push(rel);
  if (rel === 'rasante/grande.bin') { res.writeHead(200); return res.end(Buffer.alloc(21e6)); }
  const f = path.join(servir, ...rel.split('/'));
  if (!fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200); res.end(rel === adulterar ? 'X = 666\n' : fs.readFileSync(f));
});
const comPrazo = (p, ms = 15000) => Promise.race([p, new Promise((ok) => setTimeout(() => ok({ estado: 'NÃO TERMINOU' }), ms))]);
srv.listen(0, '127.0.0.1', async () => {
  try {
    const de = `http://127.0.0.1:${srv.address().port}`, dados = path.join(T, 'dados');
    // 1. arquivo adulterado no caminho: nada vale, nada fica pela metade
    adulterar = 'rasante/oracoes.py'; let r = await a.procurar({ codigo: inst, instalado: inst, dados, de, mac: false });
    assert.strictEqual(r.estado, 'erro'); assert.match(r.porque, /diferente do publicado/); assert.strictEqual(a.escolher(inst, dados), null, 'pasta incompleta nunca é escolhida');
    assert.ok(!fs.existsSync(path.join(dados, 'codigo', '1.3.0')), 'a pasta final só nasce inteira');
    arvore(path.join(dados, 'codigo', '1.3.9'), '1.3.9'); assert.strictEqual(a.escolher(inst, dados), null, 'sem .pronta não abre'); fs.rmSync(path.join(dados, 'codigo', '1.3.9'), { recursive: true });
    // 2. chega inteira: baixa só o que mudou (o CRLF do instalado não conta como mudança)
    adulterar = ''; pedidos.length = 0; const avisos = [];
    r = await a.procurar({ codigo: inst, instalado: inst, dados, de, mac: false, aviso: (x) => avisos.push(x.estado) });
    assert.strictEqual(r.estado, 'pronta', JSON.stringify(r)); assert.strictEqual(r.versao, '1.3.0'); assert.deepStrictEqual(avisos, ['baixando']);
    assert.deepStrictEqual(pedidos.filter((p) => !p.startsWith('MANIFESTO.')).sort(), ['NOVIDADES.json', 'VERSAO', 'rasante/novo.py', 'rasante/oracoes.py'], 'só o que mudou vem pela internet');
    assert.strictEqual(fs.readFileSync(path.join(r.pasta, 'rasante/oracoes.py'), 'utf8'), 'X = 2\n'); assert.ok(fs.existsSync(path.join(r.pasta, 'rasante/motor.py')));
    assert.strictEqual(a.escolher(inst, dados), r.pasta, 'ao reiniciar, abre a versão nova');
    assert.strictEqual((await a.procurar({ codigo: inst, instalado: inst, dados, de })).estado, 'pronta', 'já baixada: não baixa de novo');
    assert.strictEqual((await a.procurar({ codigo: r.pasta, instalado: inst, dados, de })).estado, 'nada', 'rodando a nova: nada a fazer');
    assert.deepStrictEqual(a.novidades(r.pasta, '1.2.0').map((v) => v.versao), ['1.3.0']);
    // a pasta baixada é exatamente a publicada: trocar um arquivo, plantar um .pyc ou um arquivo a mais, e ela não abre
    assert.ok(a.integra(r.pasta), 'a pasta baixada confere com a lista assinada');
    const alvo = path.join(r.pasta, 'rasante', 'oracoes.py'); fs.writeFileSync(alvo, 'import os  # plantado\n'); assert.strictEqual(a.escolher(inst, dados), null, 'arquivo trocado depois do download: não abre'); fs.writeFileSync(alvo, 'X = 2\n');
    escrever(r.pasta, 'rasante/__pycache__/oracoes.cpython-313.pyc', 'x'); assert.strictEqual(a.escolher(inst, dados), null, '.pyc plantado: não abre'); fs.rmSync(path.join(r.pasta, 'rasante', '__pycache__'), { recursive: true });
    escrever(r.pasta, 'sitecustomize.py', 'x'); assert.strictEqual(a.escolher(inst, dados), null, 'arquivo a mais: não abre'); fs.rmSync(path.join(r.pasta, 'sitecustomize.py'));
    assert.strictEqual(a.escolher(inst, dados), r.pasta, 'de volta exatamente como publicada: abre');
    // pasta plantada à mão (outro programa do mesmo usuário): sem assinatura, ou assinada com outra chave, é ignorada
    const plant = path.join(dados, 'codigo', '9.9.9'); arvore(plant, '9.9.9', { '.pronta': '{}' }); assert.strictEqual(a.escolher(inst, dados), r.pasta, 'sem assinatura: ignorada');
    assinarPasta(plant, OUTRA.sec); assert.strictEqual(a.escolher(inst, dados), r.pasta, 'assinada com outra chave: ignorada'); fs.rmSync(plant, { recursive: true });
    // várias versões baixadas: abre a mais nova (1.10 é maior que 1.9, e vem antes na ordem das pastas)
    const d4 = path.join(T, 'dados4'); for (const v of ['1.9.0', '1.10.0']) { arvore(path.join(d4, 'codigo', v), v, { '.pronta': '{}' }); assinarPasta(path.join(d4, 'codigo', v)); }
    assert.strictEqual(a.escolher(inst, d4), path.join(d4, 'codigo', '1.10.0'));
    // 3. falhou ao abrir: fica marcada, e o Rasante volta ao instalado (e não baixa a mesma de novo)
    a.marcarRuim(dados, '1.3.0', 'teste'); assert.strictEqual(a.escolher(inst, dados), null); assert.strictEqual((await a.procurar({ codigo: inst, instalado: inst, dados, de })).estado, 'nada');
    // 3b. abriu e não chegou ao fim: a terceira abertura não vem; chegar ao fim zera a conta
    const d8 = path.join(T, 'dados8'), p8 = path.join(d8, 'codigo', '1.3.0'); arvore(p8, '1.3.0', { '.pronta': '{}' }); assinarPasta(p8);
    assert.ok(a.podeAbrir(d8, p8)); a.abrindo(p8); a.abriu(p8); a.abrindo(p8); assert.ok(a.podeAbrir(d8, p8), 'chegou ao fim: a conta zerou');
    a.abrindo(p8); assert.ok(!a.podeAbrir(d8, p8), 'duas sem chegar ao fim'); assert.ok(a.ruins(d8)['1.3.0']); assert.strictEqual(a.escolher(inst, d8), null);
    // 4. mudou o Python por baixo: só o instalador traz
    const d2 = path.join(T, 'dados2'); escrever(pub, 'requisitos.txt', 'numpy==2.3.0\n'); publicar(pub, a.manifesto(pub));
    assert.strictEqual((await a.procurar({ codigo: inst, instalado: inst, dados: d2, de })).estado, 'instalador');
    // 5. lista com nome que sai da pasta: recusa
    const m = a.manifesto(pub); m.arquivos['../../fora.txt'] = m.arquivos.VERSAO; escrever(pub, 'requisitos.txt', 'numpy==2.2.6\n'); m.arquivos['requisitos.txt'] = a.manifesto(pub).arquivos['requisitos.txt']; publicar(pub, m);
    r = await a.procurar({ codigo: inst, instalado: inst, dados: path.join(T, 'dados3'), de }); assert.strictEqual(r.estado, 'erro'); assert.match(r.porque, /nome estranho/); assert.ok(!fs.existsSync(path.join(T, 'dados3', 'fora.txt')) && !fs.existsSync(path.join(T, 'fora.txt')));
    // 5b. versão da lista que sai da pasta («9/../../../fora-versao» vira nome de pasta): recusa, e nada fora da pasta de dados é apagado ou escrito
    const pv = path.join(T, 'pub-versao'), V = '9/../../../fora-versao'; arvore(pv, V); publicar(pv, a.manifesto(pv)); servir = pv;
    escrever(T, 'fora-versao/importante.txt', 'não apagar');
    r = await a.procurar({ codigo: inst, instalado: inst, dados: path.join(T, 'dados7'), de }); servir = pub;
    assert.strictEqual(r.estado, 'erro', JSON.stringify(r)); assert.ok(fs.existsSync(path.join(T, 'fora-versao', 'importante.txt')), 'nada fora da pasta de dados é apagado'); assert.ok(!fs.existsSync(path.join(T, 'fora-versao', 'rasante')));
    // 5c. a lista diz uma versão e o VERSAO baixado diz outra: recusa
    const m5 = a.manifesto(pub); m5.versao = '1.3.3'; publicar(pub, m5);
    r = await a.procurar({ codigo: inst, instalado: inst, dados: path.join(T, 'dados5'), de }); assert.strictEqual(r.estado, 'erro'); assert.match(r.porque, /incompleta/);
    // 5d. arquivo grande demais: recusa sem esperar o fim
    const m6 = a.manifesto(pub); m6.arquivos['rasante/grande.bin'] = sha('x'); publicar(pub, m6);
    r = await a.procurar({ codigo: inst, instalado: inst, dados: path.join(T, 'dados6'), de }); assert.strictEqual(r.estado, 'erro'); assert.match(r.porque, /grande demais/);
    publicar(pub, a.manifesto(pub));
    // 5e. redirecionamento em roda: desiste (antes ficava pedindo para sempre, e a procura seguinte nunca vinha)
    r = await comPrazo(a.procurar({ codigo: inst, instalado: inst, dados: path.join(T, 'dados9'), de: `${de}/roda` }));
    assert.strictEqual(r.estado, 'erro', JSON.stringify(r)); assert.match(r.porque, /redirecionamento recusado/);
    // 5f. lista sem assinatura, ou assinada com outra chave: nada baixa
    publicar(pub, a.manifesto(pub), OUTRA.sec); r = await a.procurar({ codigo: inst, instalado: inst, dados: path.join(T, 'dados10'), de }); assert.strictEqual(r.estado, 'erro'); assert.match(r.porque, /assinatura/);
    fs.rmSync(path.join(pub, 'MANIFESTO.sig')); r = await a.procurar({ codigo: inst, instalado: inst, dados: path.join(T, 'dados10'), de }); assert.strictEqual(r.estado, 'erro'); assert.ok(!fs.existsSync(path.join(T, 'dados10', 'codigo')), 'nada foi baixado');
    // 5g. quem publica no Windows assina a lista com CRLF (checkout com autocrlf) e o GitHub entrega LF: vale do mesmo jeito; conteúdo mudado continua não valendo
    const lf = JSON.stringify(a.manifesto(pub), null, 1) + '\n', crlf = lf.replace(/\n/g, '\r\n');
    fs.writeFileSync(path.join(pub, 'MANIFESTO.json'), lf); fs.writeFileSync(path.join(pub, 'MANIFESTO.sig'), a.assinar(crlf, CHAVE.sec));
    r = await a.procurar({ codigo: inst, instalado: inst, dados: path.join(T, 'dados11'), de }); assert.strictEqual(r.estado, 'pronta', JSON.stringify(r)); assert.ok(a.integra(r.pasta));
    assert.ok(lf.includes('"versao": "1.3.0"') && !a.confere(lf.replace('"versao": "1.3.0"', '"versao": "1.3.9"'), a.assinar(crlf, CHAVE.sec)), 'a assinatura ainda pega conteúdo mudado');
    publicar(pub, a.manifesto(pub));
    // 6. sem internet: erro calado, tenta de novo depois
    assert.strictEqual((await a.procurar({ codigo: inst, instalado: inst, dados, de: 'http://127.0.0.1:1' })).estado, 'erro');
    // 7. limpar deixa só a em uso e a nova (e a lista das ruins)
    for (const v of ['1.1.0', '1.2.5']) fs.mkdirSync(path.join(dados, 'codigo', v), { recursive: true });
    a.limpar(dados, [path.join(dados, 'codigo', '1.2.5'), path.join(dados, 'codigo', '1.3.0')]);      // 1.2.5 = a em uso; 1.3.0 = a nova
    assert.deepStrictEqual(fs.readdirSync(path.join(dados, 'codigo')).sort(), ['1.2.5', '1.3.0', 'ruins.json']);
    console.log('atualizar: tudo certo');
  } catch (e) { console.error(e); process.exitCode = 1; } finally { srv.close(); fs.rmSync(T, { recursive: true, force: true }); setTimeout(() => process.exit(), 100).unref(); }
});
