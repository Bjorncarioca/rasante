// A atualização: o código novo chega sozinho, arquivo por arquivo, conferido, numa pasta só dele. O aplicativo instalado não muda: no Mac, mexer
// dentro do Rasante.app quebraria a assinatura e o Mac pediria de novo microfone, gravação de tela e acessibilidade. Ao reiniciar, a casca usa a
// pasta nova; se ela falhar ao abrir, fica marcada como ruim e o Rasante volta ao que veio instalado.
//   node atualizar.js --manifesto <raiz>     gera MANIFESTO.json (a publicação roda isto: é a lista que o Rasante confere)
const crypto = require('crypto'), fs = require('fs'), path = require('path'), https = require('https'), http = require('http');

const REPO = 'Bjorncarioca/rasante';
const PASTAS = ['rasante', 'interface/camada', 'marca/oficial'];
const SOLTOS = ['VERSAO', 'NOVIDADES.json', 'requisitos.txt', 'mac/requisitos-mac.txt', 'mac/VERSAO'];
const FORA = /(^|\/)(node_modules|__pycache__|\.pytest_cache)(\/|$)|\.pyc$|(^|\/)package-lock\.json$/;
const TEXTO = /\.(py|js|cjs|mjs|html|css|json|txt|md|svg|ps1|sh|ya?ml|toml|in)$|(^|[\\/])VERSAO$/i;      // no Windows o instalador grava com CRLF; o GitHub guarda LF: a soma é a do texto, não a da quebra de linha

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
    if (n.endsWith('.baixando') || r[pv] || !maior(pv, v) || !inteira(p)) continue;
    melhor = p; v = pv;
  }
  return melhor;
}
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
function baixar(url, { bytes = false, limite = 20e6, espera = 20000, cabecalhos = {} } = {}) {
  return new Promise((ok, falha) => {
    const lib = url.startsWith('http://') ? http : https;
    const r = lib.get(url, { headers: { 'User-Agent': 'Rasante', ...cabecalhos }, timeout: espera }, (res) => {
      if ([301, 302, 307, 308].includes(res.statusCode) && res.headers.location) { res.resume(); return baixar(new URL(res.headers.location, url).href, { bytes, limite, espera, cabecalhos }).then(ok, falha); }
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
    else { base = `https://raw.githubusercontent.com/${REPO}`; ref = (await baixar(`https://api.github.com/repos/${REPO}/commits/main`, { cabecalhos: { Accept: 'application/vnd.github.sha' } })).trim(); }      // o registro exato: todos os arquivos vêm da mesma publicação
    if (!/^[0-9a-f]{40}$|^main$/.test(ref)) throw new Error('o GitHub respondeu outra coisa');
    const man = JSON.parse(await baixar(`${base}/${ref}/MANIFESTO.json`));
    const atual = versaoDe(codigo);
    if (!man || !man.versao || !man.arquivos || !maior(man.versao, atual)) return { estado: 'nada', versao: atual };
    const destino = path.join(pastaDeCodigo(dados), man.versao);
    if (ruins(dados)[man.versao]) return { estado: 'nada', versao: atual, porque: 'essa versão falhou ao abrir aqui' };
    if (inteira(destino)) return { estado: 'pronta', versao: man.versao, pasta: destino, de: atual };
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

module.exports = { aoAbrir, versaoDe, maior, listar, manifesto, soma, escolher, marcarRuim, ruins, limpar, procurar, novidades, inteira, REPO };

if (require.main === module && process.argv[2] === '--manifesto') {
  const raiz = path.resolve(process.argv[3] || path.join(__dirname, '..', '..')), m = manifesto(raiz);
  fs.writeFileSync(path.join(raiz, 'MANIFESTO.json'), JSON.stringify(m, null, 1) + '\n');
  console.log(`MANIFESTO.json: versão ${m.versao}, ${Object.keys(m.arquivos).length} arquivos`);
}
