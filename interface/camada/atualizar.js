// A atualização: o código novo chega sozinho, arquivo por arquivo, conferido, numa pasta só dele. O aplicativo instalado não muda: no Mac, mexer
// dentro do Rasante.app quebraria a assinatura e o Mac pediria de novo microfone, gravação de tela e acessibilidade. Ao reiniciar, a casca usa a
// pasta nova; se ela falhar ao abrir, fica marcada como ruim e o Rasante volta ao que veio instalado.
//   node atualizar.js --manifesto <raiz>     gera MANIFESTO.json (a publicação roda isto: é a lista que o Rasante confere)
const crypto = require('crypto'), fs = require('fs'), path = require('path'), https = require('https'), http = require('http');

const REPO = 'Bjorncarioca/rasante';
const CHAVE = 'MCowBQYDK2VwAyEA7PBuehu1Mp5vhet1fP5sx7xdX3gipg9+/c6YVGEvCdo=';      // a pública da assinatura de cada publicação (Ed25519). A secreta fica fora do GitHub; sem ela, ninguém publica uma lista que o Rasante aceite
const PASTAS = ['rasante', 'interface/camada', 'marca/oficial'];
const SOLTOS = ['VERSAO', 'NOVIDADES.json', 'requisitos.txt', 'mac/requisitos-mac.txt', 'mac/VERSAO'];
const FORA = /(^|\/)(node_modules|__pycache__|\.pytest_cache)(\/|$)|\.pyc$|(^|\/)package-lock\.json$/;
const TEXTO = /\.(py|js|cjs|mjs|html|css|json|txt|md|svg|ps1|sh|ya?ml|toml|in)$|(^|[\\/])VERSAO$/i;      // no Windows o instalador grava com CRLF; o GitHub guarda LF: a soma é a do texto, não a da quebra de linha

const VERSAO_BOA = /^\d{1,5}(\.\d{1,5}){0,3}$/;      // a versão da lista vira nome de pasta: «1.3.0», nunca «9/../..»
const posix = (p) => p.split(path.sep).join('/');
function soma(arquivo) {
  let b = fs.readFileSync(arquivo);
  if (TEXTO.test(arquivo)) b = Buffer.from(b.toString('latin1').replace(/\r\n/g, '\n'), 'latin1');
  return crypto.createHash('sha256').update(b).digest('hex');
}
function versaoDe(raiz) { try { return fs.readFileSync(path.join(raiz, 'VERSAO'), 'utf8').trim() || '0.0.0'; } catch { return '0.0.0'; } }
function maior(a, b) {      // «1.10.0» é maior que «1.9.3»
  const x = String(a).split('.').map((n) => parseInt(n, 10) || 0), y = String(b).split('.').map((n) => parseInt(n, 10) || 0);
  for (let i = 0; i < Math.max(x.length, y.length); i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0);
  return false;
}
function listar(raiz) {
  const fora = [];
  const andar = (rel) => {
    let itens; try { itens = fs.readdirSync(path.join(raiz, rel), { withFileTypes: true }); } catch { return; }
    for (const i of itens) {
      const r = rel ? `${rel}/${i.name}` : i.name;
      if (FORA.test(r)) continue;
      if (i.isDirectory()) andar(r); else if (i.isFile()) fora.push(r);
    }
  };
  for (const p of PASTAS) andar(p);
  for (const s of SOLTOS) if (fs.existsSync(path.join(raiz, s))) fora.push(s);
  return fora.sort();
}
function manifesto(raiz) {
  const arquivos = {}; for (const r of listar(raiz)) arquivos[r] = soma(path.join(raiz, r));
  return { versao: versaoDe(raiz), arquivos };
}

// ── a assinatura: a lista só vale assinada pela chave da publicação, e a pasta só abre se for exatamente a da lista (21/12/2026, revisão: sem isso, quem tomasse a
// conta do GitHub, ou um programa que plantasse uma pasta no Mac, rodaria código com o microfone, a gravação de tela e a acessibilidade já liberados) ──
const chave = () => module.exports.CHAVE;      // as provas trocam por dentro do próprio processo; nunca por variável de ambiente
const assinado = (t) => Buffer.from(String(t).replace(/\r\n/g, '\n'));      // assina-se o texto sem CRLF: quem assina no Windows depois de um checkout com autocrlf tem CRLF, e o GitHub entrega LF (a mesma armadilha do VERSAO, 4cf841b)
function confere(texto, assinatura) {
  try { return crypto.verify(null, assinado(texto), crypto.createPublicKey({ key: Buffer.from(chave(), 'base64'), format: 'der', type: 'spki' }), Buffer.from(String(assinatura).trim(), 'base64')); } catch { return false; }
}
function assinar(texto, secreta) { return crypto.sign(null, assinado(texto), crypto.createPrivateKey({ key: Buffer.from(String(secreta).trim(), 'base64'), format: 'der', type: 'pkcs8' })).toString('base64'); }
const NAO_CONTAM = new Set(['.pronta', '.abrindo', 'MANIFESTO.json', 'MANIFESTO.sig']);
function integra(p) {
  /** A pasta é exatamente a publicada: lista com assinatura que confere, a versão da lista, cada arquivo com a soma dela e nenhum arquivo a mais (um .pyc plantado conta). */
  try {
    const texto = fs.readFileSync(path.join(p, 'MANIFESTO.json'), 'utf8');
    if (!confere(texto, fs.readFileSync(path.join(p, 'MANIFESTO.sig'), 'utf8'))) return false;
    const man = JSON.parse(texto); if (!man || man.versao !== versaoDe(p) || typeof man.arquivos !== 'object') return false;
    const todos = []; const andar = (rel) => { for (const i of fs.readdirSync(path.join(p, rel), { withFileTypes: true })) { const r = rel ? `${rel}/${i.name}` : i.name; if (i.isDirectory()) andar(r); else todos.push(r); } };
    andar('');
    if (todos.some((r) => !NAO_CONTAM.has(r) && !Object.prototype.hasOwnProperty.call(man.arquivos, r))) return false;
    return Object.entries(man.arquivos).every(([r, s]) => soma(path.join(p, ...r.split('/'))) === s);
  } catch { return false; }
}

// ── as pastas de código que já chegaram ──
const pastaDeCodigo = (dados) => path.join(dados, 'codigo');
function ruins(dados) { try { return JSON.parse(fs.readFileSync(path.join(pastaDeCodigo(dados), 'ruins.json'), 'utf8')); } catch { return {}; } }
function marcarRuim(dados, versao, porque) {
  const r = ruins(dados); r[versao] = { porque: String(porque || '').slice(0, 400), quando: new Date().toISOString() };
  fs.mkdirSync(pastaDeCodigo(dados), { recursive: true }); fs.writeFileSync(path.join(pastaDeCodigo(dados), 'ruins.json'), JSON.stringify(r, null, 1));
}
function inteira(p) { return ['.pronta', 'VERSAO', 'rasante/motor.py', 'interface/camada/principal.js', 'interface/camada/atualizar.js'].every((f) => fs.existsSync(path.join(p, f))); }
function escolher(instalado, dados) {
  /** A pasta de código mais nova que está inteira, é mais nova que a instalada e não falhou. null = usa o que veio instalado. */
  const base = versaoDe(instalado), r = ruins(dados); let melhor = null, v = base;
  let nomes; try { nomes = fs.readdirSync(pastaDeCodigo(dados)); } catch { return null; }
  for (const n of nomes) {
    const p = path.join(pastaDeCodigo(dados), n), pv = versaoDe(p);
    if (n.endsWith('.baixando') || r[pv] || !maior(pv, v) || !inteira(p) || !integra(p)) continue;
    melhor = p; v = pv;
  }
  return melhor;
}
// ── abrir a versão nova: a que não chega ao fim da abertura duas vezes seguidas fica marcada (erro depois do `require`, que o try da casca não pega) ──
const ABRINDO = '.abrindo';
function podeAbrir(dados, pasta) {
  /** false = esta pasta já abriu duas vezes sem chegar ao fim: fica marcada como ruim. Quem conta é a própria versão nova (`abrindo`, depois de ganhar a vez de
   * instância única: a segunda janela aberta por cima não conta) e quem zera é ela também (`abriu`, no fim da abertura). */
  let n = 0; try { n = parseInt(fs.readFileSync(path.join(pasta, ABRINDO), 'utf8'), 10) || 0; } catch {}
  if (n < 2) return true;
  try { marcarRuim(dados, versaoDe(pasta), 'abriu duas vezes sem chegar ao fim'); } catch {}
  return false;
}
function abrindo(pasta) { let n = 0; try { n = parseInt(fs.readFileSync(path.join(pasta, ABRINDO), 'utf8'), 10) || 0; } catch {} try { fs.writeFileSync(path.join(pasta, ABRINDO), String(n + 1)); } catch {} }
function abriu(pasta) { try { fs.rmSync(path.join(pasta, ABRINDO), { force: true }); } catch {} }
function limpar(dados, manter) {
  /** Apaga as pastas antigas: fica a que está em uso e a nova. */
  let nomes; try { nomes = fs.readdirSync(pastaDeCodigo(dados)); } catch { return; }
  const ficar = new Set(manter.filter(Boolean).map((p) => path.resolve(p)));
  for (const n of nomes) {
    const p = path.join(pastaDeCodigo(dados), n);
    if (n !== 'ruins.json' && !ficar.has(path.resolve(p))) fs.rmSync(p, { recursive: true, force: true });
  }
}

// ── buscar ──
function baixar(url, { bytes = false, limite = 20e6, espera = 20000, cabecalhos = {}, saltos = 5 } = {}) {
  return new Promise((ok, falha) => {
    const lib = url.startsWith('http://') ? http : https;
    const r = lib.get(url, { headers: { 'User-Agent': 'Rasante', ...cabecalhos }, timeout: espera }, (res) => {
      if ([301, 302, 307, 308].includes(res.statusCode) && res.headers.location) {      // no máximo cinco saltos, e de https nunca para http: um redirecionamento em roda prendia a procura para sempre
        res.resume(); const prox = new URL(res.headers.location, url).href;
        if (saltos <= 0 || (url.startsWith('https:') && !prox.startsWith('https:'))) return falha(new Error(`redirecionamento recusado em ${url}`));
        return baixar(prox, { bytes, limite, espera, cabecalhos, saltos: saltos - 1 }).then(ok, falha);
      }
      if (res.statusCode !== 200) { res.resume(); return falha(new Error(`${res.statusCode} em ${url}`)); }
      const partes = []; let n = 0;
      res.on('data', (d) => { n += d.length; if (n > limite) { r.destroy(); falha(new Error('arquivo grande demais')); } else partes.push(d); });
      res.on('end', () => { const b = Buffer.concat(partes); ok(bytes ? b : b.toString('utf8')); });
      res.on('error', falha);
    });
    r.on('timeout', () => r.destroy(new Error('a internet não respondeu')));
    r.on('error', falha);
  });
}
const somaDe = (b, rel) => crypto.createHash('sha256').update(TEXTO.test(rel) ? Buffer.from(b.toString('latin1').replace(/\r\n/g, '\n'), 'latin1') : b).digest('hex');

async function procurar({ codigo, instalado, dados, mac = process.platform === 'darwin', de = process.env.RASANTE_ATUALIZAR_DE || '', aviso = () => {} }) {
  /** Há versão nova? {estado: 'nada' | 'pronta' | 'instalador' | 'erro', versao, pasta, porque}. 'instalador' = mudou o Python por baixo: só o instalador traz. */
  try {
    let base, ref;
    if (de) { base = de.replace(/\/$/, ''); ref = 'main'; }      // prova: um servidor local no lugar do GitHub
    else {
      base = `https://raw.githubusercontent.com/${REPO}`;
      try { ref = (await baixar(`https://api.github.com/repos/${REPO}/commits/main`, { cabecalhos: { Accept: 'application/vnd.github.sha' } })).trim(); } catch { ref = 'main'; }      // o registro exato: todos os arquivos vêm da mesma publicação. Sem a API (60 perguntas por hora por endereço, divididas com a casa inteira): main, conferido arquivo por arquivo; se a cópia do GitHub misturar publicações, a conferência recusa e tenta mais tarde
    }
    if (!/^[0-9a-f]{40}$|^main$/.test(ref)) throw new Error('o GitHub respondeu outra coisa');
    const texto = await baixar(`${base}/${ref}/MANIFESTO.json`), sig = await baixar(`${base}/${ref}/MANIFESTO.sig`, { limite: 4096 });
    if (!confere(texto, sig)) throw new Error('a assinatura da lista publicada não confere');
    const man = JSON.parse(texto);
    const atual = versaoDe(codigo);
    if (!man || typeof man.arquivos !== 'object' || !man.arquivos || !VERSAO_BOA.test(String(man.versao))) throw new Error(`a lista publicada veio estranha (versão ${String(man && man.versao).slice(0, 40)})`);
    if (!maior(man.versao, atual)) return { estado: 'nada', versao: atual };
    const destino = path.join(pastaDeCodigo(dados), man.versao);
    if (ruins(dados)[man.versao]) return { estado: 'nada', versao: atual, porque: 'essa versão falhou ao abrir aqui' };
    if (inteira(destino) && integra(destino)) return { estado: 'pronta', versao: man.versao, pasta: destino, de: atual };
    const req = mac ? 'mac/requisitos-mac.txt' : 'requisitos.txt';
    if (man.arquivos[req] && fs.existsSync(path.join(instalado, req)) && soma(path.join(instalado, req)) !== man.arquivos[req]) return { estado: 'instalador', versao: man.versao };
    aviso({ estado: 'baixando', versao: man.versao });
    const tmp = destino + '.baixando'; fs.rmSync(tmp, { recursive: true, force: true });
    const nomes = Object.keys(man.arquivos); let i = 0, baixados = 0;
    const um = async () => {
      while (i < nomes.length) {
        const rel = nomes[i++], quer = man.arquivos[rel];
        if (rel.includes('..') || path.isAbsolute(rel) || !/^[\w./ -]+$/.test(rel)) throw new Error(`nome estranho na lista: ${rel}`);
        const alvo = path.join(tmp, ...rel.split('/')), aqui = path.join(codigo, ...rel.split('/'));
        fs.mkdirSync(path.dirname(alvo), { recursive: true });
        if (fs.existsSync(aqui) && soma(aqui) === quer) { fs.copyFileSync(aqui, alvo); continue; }
        const b = await baixar(`${base}/${ref}/${rel.split('/').map(encodeURIComponent).join('/')}`, { bytes: true });
        if (somaDe(b, rel) !== quer) throw new Error(`${rel} chegou diferente do publicado`);
        fs.writeFileSync(alvo, b); baixados++;
      }
    };
    await Promise.all(Array.from({ length: 6 }, um));
    if (versaoDe(tmp) !== man.versao || !['VERSAO', 'rasante/motor.py', 'interface/camada/principal.js', 'interface/camada/atualizar.js'].every((f) => fs.existsSync(path.join(tmp, f)))) throw new Error('a versão nova chegou incompleta');
    fs.writeFileSync(path.join(tmp, 'MANIFESTO.json'), texto); fs.writeFileSync(path.join(tmp, 'MANIFESTO.sig'), String(sig).trim());
    fs.writeFileSync(path.join(tmp, '.pronta'), JSON.stringify({ versao: man.versao, de: atual, commit: ref, baixados, quando: new Date().toISOString() }));
    fs.rmSync(destino, { recursive: true, force: true }); fs.renameSync(tmp, destino);
    return { estado: 'pronta', versao: man.versao, pasta: destino, de: atual, baixados };
  } catch (e) {
    return { estado: 'erro', porque: String(e && e.message || e) };
  }
}

// ── o que mudou, para a janela «O que há de novo» ──
function novidades(raiz, desde) {
  /** As versões depois de `desde`, da mais nova para a mais velha. */
  let todas = []; try { todas = JSON.parse(fs.readFileSync(path.join(raiz, 'NOVIDADES.json'), 'utf8')); } catch { return []; }
  return (Array.isArray(todas) ? todas : []).filter((v) => v && v.versao && (!desde || maior(v.versao, desde)) && !maior(v.versao, versaoDe(raiz))).sort((a, b) => (maior(a.versao, b.versao) ? -1 : 1));
}

function aoAbrir(cfg, versao, lista) {
  /** Abrir «O que há de novo» agora? {abrir, desde}. Atualizou: o que mudou desde a última vista. Já usava e reinstalou por cima (o instalador não guarda a versão vista):
   * só a versão de agora. Instalação nova: nada a contar. «Já usava» é a mesma regra da casca para não mostrar a chegada de novo (passeio, ou a chegada vista ou feita). */
  const c = cfg || {}, ch = c.chegada || {}, vista = c.versao_vista || '';
  if (vista === versao) return { abrir: false };
  if (vista) return maior(versao, vista) ? { abrir: true, desde: vista } : { abrir: false };
  if ((c.passeio || ch.vista || ch.feita) && lista && lista.length) return { abrir: true, desde: lista[1] ? lista[1].versao : '0.0.0' };
  return { abrir: false };
}

module.exports = { CHAVE, confere, assinar, integra, aoAbrir, versaoDe, maior, listar, manifesto, soma, escolher, marcarRuim, ruins, limpar, procurar, novidades, inteira, podeAbrir, abrindo, abriu, REPO };

if (require.main === module && process.argv[2] === '--assinar') {      // a publicação: RASANTE_ASSINATURA (a secreta, do .env) assina o MANIFESTO.json; confere com a pública embutida antes de gravar
  const raiz = path.resolve(process.argv[3] || path.join(__dirname, '..', '..')), texto = fs.readFileSync(path.join(raiz, 'MANIFESTO.json'), 'utf8');
  let sig = ''; try { sig = assinar(texto, process.env.RASANTE_ASSINATURA || ''); } catch { console.error('a chave secreta (RASANTE_ASSINATURA) está faltando ou torta: nada assinado'); process.exit(1); }
  if (!confere(texto, sig)) { console.error('a chave secreta não é a par da pública embutida: nada assinado'); process.exit(1); }
  fs.writeFileSync(path.join(raiz, 'MANIFESTO.sig'), sig + '\n'); console.log('MANIFESTO.sig: assinado e conferido');
}
if (require.main === module && process.argv[2] === '--manifesto') {
  const raiz = path.resolve(process.argv[3] || path.join(__dirname, '..', '..')), m = manifesto(raiz);
  fs.writeFileSync(path.join(raiz, 'MANIFESTO.json'), JSON.stringify(m, null, 1) + '\n');
  console.log(`MANIFESTO.json: versão ${m.versao}, ${Object.keys(m.arquivos).length} arquivos`);
}
