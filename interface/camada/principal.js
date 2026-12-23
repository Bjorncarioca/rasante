// Rasante: a casca. Abre a camada transparente por cima da tela, liga o motor (Python) e leva as mensagens de um para o outro. Nada sai desta máquina por aqui.
const { app, BrowserWindow, Tray, Menu, Notification, globalShortcut, screen, ipcMain, nativeImage, clipboard, powerMonitor, safeStorage, shell, systemPreferences } = require('electron');
const { spawn } = require('child_process');
const crypto = require('crypto'), fs = require('fs'), net = require('net'), path = require('path'), agenda = require('./agenda.js'), mac = require('./mac.js'), { MAC } = mac;

const atualizar = require('./atualizar.js'), CASCA = process.env.RASANTE_INSTALADO || '', INSTALADO = CASCA || path.resolve(__dirname, '..', '..');
delete process.env.RASANTE_INSTALADO;      // o recado da casca instalada vale só para esta abertura: app.relaunch() herda o ambiente, e o «Reiniciar» abriria o instalado em vez da versão nova
if (CASCA && !atualizar.podeAbrir(app.getPath('userData'), path.resolve(__dirname, '..', '..'))) { app.relaunch(); app.exit(0); return; }      // casca instalada da 1.3.0 (sem a conta): a própria versão nova, que não chegou ao fim duas vezes, se recusa e fica marcada
if (!CASCA && !process.env.RASANTE_PROVA) {      // há código mais novo, já conferido, na pasta de dados? É ele que abre. O aplicativo instalado não muda
  const dados = app.getPath('userData'); let nova = null;
  for (let i = 0; i < 4 && !nova; i++) { const p = atualizar.escolher(INSTALADO, dados); if (!p) break; if (atualizar.podeAbrir(dados, p)) nova = p; }      // abriu duas vezes sem chegar ao fim: fica marcada, e vale a seguinte (ou o instalado)
  if (nova) {
    process.env.RASANTE_INSTALADO = INSTALADO;
    try { require(path.join(nova, 'interface', 'camada', 'principal.js')); return; }
    catch (e) { delete process.env.RASANTE_INSTALADO; try { atualizar.marcarRuim(dados, atualizar.versaoDe(nova), (e && e.stack) || e); } catch {} app.relaunch(); app.exit(0); return; }      // falhou ao abrir: fica marcada, e o Rasante volta ao instalado
  }
}
const RAIZ = INSTALADO, CODIGO = path.resolve(__dirname, '..', '..'), VERSAO = atualizar.versaoDe(CODIGO), PROVA = process.env.RASANTE_PROVA || '';      // RAIZ: o que veio instalado (Python, vozes, ícones); CODIGO: o código em uso (o instalado, ou a versão nova)      // prova: 'camada' (sem motor), 'visivel' (sem motor e a foto enxerga a camada)
const conferir = CODIGO === RAIZ ? null : (() => { try { const f = require(path.join(RAIZ, 'interface', 'camada', 'atualizar.js')).integra; return typeof f === 'function' ? f : null; } catch { return null; } })();      // a conferência da casca instalada (a chave dela é a que vale). A casca da 1.3.0 não confere: com ela, nada a reconferir (e a pasta que ela baixou nem tem a lista)
const PADRAO = { atalho: 'Control+Shift+Space', atalho_ver: {}, atalho_provado: '', modelo: 'claude-sonnet-5-5', velocidade: 1, veu: 1, legenda: true, instrucoes: '', sites: '', rotinas: '', microfone: '', dormir_min: 30, pronto: true, gravar: false, chamar: false, so_eu: true, diario: false, passeio: 0, aprender: false, fora: {}, agenda: {}, provedor: 'claude', modelos: {}, esforcos: {}, rapidos: {}, provedores: {}, reservas: [], provados: {}, trocar: true, abertura: true, falar: false, acessivel: false, voz_dele: '', voz_rapidez: 1, chegada: {}, conta: '', sem_mouse: true, notas: '', privado: false, autonomia: false, falar_tudo: false, contas_ia: true };      // microfone aberto, diário e aprender com o uso, só se a pessoa ligar. `fora`: o que ele aprendeu e ela tirou; `agenda`: a rotina → quando se faz sozinha
let cfg, win, tray, servidor, motor, linha, aberto = false, area = null, solido = false, digitando = false, wcfg, wche, wnov, quedas = 0, atualizacao = { estado: 'nada' };

const arquivo = () => path.join(app.getPath('userData'), 'config.json');
const ler = () => { try { return { ...PADRAO, ...JSON.parse(fs.readFileSync(arquivo(), 'utf8')) }; } catch { return { ...PADRAO }; } };
const gravar = (c) => { cfg = { ...PADRAO, ...c }; fs.mkdirSync(path.dirname(arquivo()), { recursive: true }); fs.writeFileSync(arquivo(), JSON.stringify(cfg, null, 2)); };

// ── a camada ──
function criarCamada() {
  win = new BrowserWindow({
    // «toolbar» no Windows: o Chrome, o Edge e os parecidos acham que uma janela comum deste tamanho os cobre, escondem a página e param de redesenhar (19/12/2026: a senha entrava, e a foto mostrava o campo vazio). Janela de ferramenta não conta
    ...(MAC ? { type: 'panel', enableLargerThanScreen: true } : process.platform === 'win32' ? { type: 'toolbar' } : {}), show: false, transparent: true, frame: false, resizable: false, movable: false, minimizable: false, maximizable: false, fullscreenable: false, skipTaskbar: true, focusable: false, hasShadow: false, roundedCorners: false,
    backgroundColor: '#00000000', title: 'Rasante', icon: path.join(RAIZ, 'marca/oficial/rasante.ico'),
    webPreferences: { preload: path.join(__dirname, 'ponte.js'), contextIsolation: true, nodeIntegration: false, sandbox: true, backgroundThrottling: false, autoplayPolicy: 'no-user-gesture-required' },
  });
  win.setAlwaysOnTop(true, 'screen-saver'); if (MAC) win.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true, skipTransformProcessType: true });
  win.setIgnoreMouseEvents(true, { forward: true });
  esconder(!cfg.gravar);
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  win.webContents.on('will-navigate', (e) => e.preventDefault());
  win.on('close', (e) => { if (!app.encerrando) e.preventDefault(); });
  for (const [q, sim] of [['focus', true], ['blur', false]]) win.on(q, () => { if (digitando) mandar({ tipo: 'teclado', ligado: sim }); });      // deixou a caixa aberta e foi para outra janela: o teclado já não é nosso, e ele volta a trabalhar. Clicou de novo na caixa: ele espera
  win.loadFile(path.join(__dirname, 'camada.html'));
  posicionar();
}
const esconder = (sim) => win.setContentProtection(sim && PROVA !== 'visivel');      // a pessoa vê; a foto que a IA recebe e os gravadores de tela, não. No modo de gravação a camada aparece no vídeo, e o motor fotografa pela lente (`lente.py`), que a deixa de fora
const PASTA = () => app.getPath('userData');
const paraMotor = () => { if (win && !win.isDestroyed()) mandar({ tipo: 'config', ...cfg, conta: undefined, chegada: undefined, mic_limpo: !PROVA, obras: OBRAS(), fluxos: sozinho ? sozinho.frases() : [], chaves: lerChaves(), pasta: PASTA(), janela_pid: process.pid, janela: Number(win.getNativeWindowHandle().readBigUInt64LE()) }); };
function gravarTela(sim) {                                     // quem vai fotografar sabe antes de a camada aparecer, e só esquece depois de ela sumir
  gravar({ ...cfg, gravar: sim }); menu(); mostrar({ tipo: 'config', gravar: sim });
  if (sim) { paraMotor(); setTimeout(() => esconder(!cfg.gravar), 200); } else { esconder(true); setTimeout(paraMotor, 200); }
}
let volta2 = null, escuta = null;
function sumirDaFoto(deVez) {                                   // a lente falhou: a camada sai da captura para a IA não ver o próprio desenho. Só desta vez, se foi uma falha solta; até fechar o programa, se a lente morreu. A escolha da pessoa continua gravada
  esconder(true); setTimeout(() => mandar({ tipo: 'escondida' }), 60); clearTimeout(volta2);
  if (!deVez) volta2 = setTimeout(() => esconder(!cfg.gravar), 1500); else if (cfg.gravar) mostrar({ tipo: 'responder', texto: 'Neste computador não consigo aparecer na gravação agora.' });
}
function posicionar() {                                         // cobre o monitor em que a pessoa está
  const r = area && { x: area[0], y: area[1], width: area[2] - area[0], height: area[3] - area[1] }, d = area ? screen.getDisplayMatching(MAC ? r : screen.screenToDipRect(null, r)) : screen.getDisplayNearestPoint(screen.getCursorScreenPoint());
  const b = d.bounds, a = win.getBounds();
  if (a.x !== b.x || a.y !== b.y || a.width !== b.width || a.height !== b.height) win.setBounds(b);
}
const noTopo = () => { if (aberto && win && !win.isDestroyed()) win.moveTop(); };      // janela «sempre visível» de outro programa passa na frente quando é clicada: a camada volta para cima, sem roubar o foco
const mostrar = (m) => { if (win && !win.isDestroyed()) win.webContents.send('msg', m); };
function paraJanela(m) {                                        // o motor fala em pixels da tela; a janela, em pontos dela
  const b = win.getBounds(), k = MAC ? 1 : screen.getDisplayMatching(b).scaleFactor, p = (x, y) => { const q = MAC ? { x, y } : screen.screenToDipPoint({ x: Math.round(x), y: Math.round(y) }); return [q.x - b.x, q.y - b.y]; };      // no Mac as duas línguas já são a mesma: pontos
  if (typeof m.x === 'number' && typeof m.y === 'number') [m.x, m.y] = p(m.x, m.y);
  if (Array.isArray(m.de)) m.de = p(...m.de);
  if (Array.isArray(m.pts)) m.pts = m.pts.map(([t, x, y]) => [t, ...p(x, y)]);
  for (const c of ['l', 'a']) if (typeof m[c] === 'number') m[c] /= k;
  return m;
}

// ── o motor ──
function ouvir(pronto) {
  const senha = crypto.randomBytes(24).toString('hex');
  servidor = net.createServer((s) => {
    let resto = '', dentro = false;
    s.setNoDelay(true); s.setEncoding('utf8');
    s.on('data', (d) => {
      if (app.encerrando) return;                              // saindo: as janelas já podem não existir, e o motor ainda fala até ouvir o «sair»
      const l = (resto + d).split('\n'); resto = l.pop();
      for (const x of l) {
        let m; try { m = JSON.parse(x); } catch { continue; }
        if (dentro) receber(m);
        else if (m.tipo === 'ola' && m.senha === senha && !linha) { dentro = true; linha = s; paraMotor(); if (aberto) mandar({ tipo: 'abrir' }); despachar(); for (const x of esperando.splice(0)) mandar(x); }
        else { s.destroy(); return; }
      }
    });
    s.on('error', () => {});
    s.on('close', () => { if (dentro) { linha = null; if (app.encerrando) return; criando = []; sozinho?.caiu(); if (aberto) fechar('O motor do Rasante parou.'); } });
  });
  servidor.senha = senha; servidor.listen(0, '127.0.0.1', pronto);
}
const mandar = (m) => { if (linha) linha.write(JSON.stringify(m) + '\n'); };
const esperando = [], mandarJa = (m) => { if (linha) mandar(m); else { esperando.push(m); if (esperando.length > 30) esperando.shift(); ligarMotor(); } };      // na primeira vez a ave fala antes de o motor estar de pé: o recado espera por ele
const vivo = (w) => w && !w.isDestroyed(), aosPaineis = (m) => { for (const w of [wcfg, wche]) if (vivo(w)) w.webContents.send('msg', m); };
function ligarMotor() {
  if (motor || PROVA) return;
  const venv = MAC ? path.join(RAIZ, 'python', 'bin', 'python3') : path.join(RAIZ, '.venv', 'Scripts', 'python.exe'), py = process.env.RASANTE_PYTHON || (fs.existsSync(venv) ? venv : 'python');
  if (conferir && !conferir(CODIGO)) { mostrar({ tipo: 'responder', texto: 'O código novo do Rasante foi mexido neste computador. Vou reabrir.' }); app.relaunch(); app.quit(); return; }      // mexeram na pasta depois da conferência da abertura: o motor não sobe dela. Reaberta, a casca a recusa, abre o instalado e baixa de novo
  // versão baixada: no Windows o cache do Python vai para fora da pasta (senão o próprio motor a sujava e ela não abria mais). No Mac, nenhum prefixo: o Mac já não grava cache
  // (PYTHONDONTWRITEBYTECODE) e o Python leria do prefixo, fora da conferência, um .pyc plantado no lugar do .py conferido (medido em 21/12/2026: «PLANTADO» com o prefixo, o conferido sem ele)
  motor = spawn(py, ['-X', 'utf8', '-m', 'rasante.motor'], { cwd: CODIGO, windowsHide: true, env: { ...process.env, ...(CODIGO !== RAIZ ? { RASANTE_MODELOS: process.env.RASANTE_MODELOS || path.join(RAIZ, 'modelos'), RASANTE_VOZ: process.env.RASANTE_VOZ || path.join(RAIZ, 'modelos', 'parakeet'), ...(MAC ? {} : { PYTHONPYCACHEPREFIX: path.join(app.getPath('userData'), 'pycache') }) } : {}), ...(MAC ? { PATH: mac.caminhoDosProgramas(), PYTHONDONTWRITEBYTECODE: '1' } : {}), RASANTE_PORTA: String(servidor.address().port), RASANTE_SENHA: servidor.senha }, stdio: ['ignore', 'ignore', 'pipe'] });
  let erro = ''; motor.stderr.on('data', (d) => { erro = (erro + d).slice(-4000); });
  motor.on('error', () => { motor = null; mostrar({ tipo: 'responder', texto: 'Não achei o motor do Rasante nesta máquina.' }); });
  const nasceu = Date.now();
  motor.on('exit', (c) => { motor = null; if (c) fs.writeFile(path.join(app.getPath('userData'), 'motor-erro.txt'), erro, () => {}); if (c && CODIGO !== RAIZ && Date.now() - nasceu < 30000 && ++quedas >= 2) { atualizar.marcarRuim(app.getPath('userData'), VERSAO, 'o motor caiu ao abrir: ' + erro.slice(-400)); app.relaunch(); app.quit(); } });      // a versão nova não sobe: volta à instalada
}
// ── o microfone sem eco: uma janela que nunca aparece abre o microfone e tira dele o que sai da caixa de som (mic.js). Só fica ligada enquanto o motor pede
let wmic = null, micPronto = false, micQuer = null, micFim = null;
function microfone(m) {
  clearTimeout(micFim); micFim = null; if (app.encerrando) return;
  if (!m.ligar) { micFim = setTimeout(() => { micQuer = null; if (vivo(wmic)) wmic.webContents.send('mic', { ligar: false }); }, 2500); return; }      // do «Rasante, ativar» para o uso são dois pedidos seguidos: não desliga e liga no meio
  micQuer = { ligar: true, qual: String(m.qual || ''), tudo: process.platform === 'win32' && !process.env.RASANTE_MIC_SO_A_AVE };
  if (vivo(wmic)) { if (micPronto) wmic.webContents.send('mic', micQuer); return; }
  micPronto = false; wmic = new BrowserWindow({ show: false, width: 200, height: 120, skipTaskbar: true, webPreferences: { preload: path.join(__dirname, 'ponte-mic.js'), contextIsolation: true, sandbox: true, backgroundThrottling: false, autoplayPolicy: 'no-user-gesture-required' } });
  wmic.webContents.setWindowOpenHandler(() => ({ action: 'deny' })); wmic.webContents.on('will-navigate', (e) => e.preventDefault()); wmic.webContents.on('render-process-gone', () => { if (vivo(wmic)) wmic.destroy(); }); wmic.on('closed', () => { wmic = null; micPronto = false; });
  wmic.loadFile(path.join(__dirname, 'mic.html'));
}
const daJanelaDoMic = (e) => vivo(wmic) && e.sender === wmic.webContents;
ipcMain.on('mic-pronto', (e) => { if (daJanelaDoMic(e)) { micPronto = true; if (micQuer) wmic.webContents.send('mic', micQuer); } });
ipcMain.on('mic-som', (e, b) => { if (daJanelaDoMic(e) && micQuer && b?.byteLength === 640) mandar({ tipo: 'som', b: Buffer.from(b).toString('base64') }); });
ipcMain.on('mic-conta', (e, t) => { if (daJanelaDoMic(e)) mandar({ tipo: 'som', modo: String(t).slice(0, 60) }); });
let voando = 0, volta = null;                                 // enquanto o cursor é do Rasante, a camada não pega clique nenhum: senão ele acertaria o próprio botão de parar
function soltar(ms) {
  voando = Math.max(voando, Date.now() + ms); if (solido) { solido = false; win.setIgnoreMouseEvents(true, { forward: true }); }
  clearTimeout(volta); volta = setTimeout(() => mostrar({ tipo: 'mouse' }), voando - Date.now() + 20);      // acabou o voo: a página confere de novo onde está o mouse da pessoa
}
function receber(m) {
  if (m.tipo === 'estado') estadoDele = m.estado; if (m.tipo === 'livre') { cheia = !m.sim; return; } if (m.tipo === 'fluxo') { sozinho.recebeu(m); return; } if (m.tipo === 'quer-fluxo') { if (!sozinho.rodarFluxo(m.id, 'voz')) mostrar({ tipo: 'recado', texto: 'Já estou fazendo um fluxo' }); return; }
  if (m.tipo === 'estado' && m.estado === 'pausado') { voando = 0; clearTimeout(volta); mostrar({ tipo: 'mouse' }); }      // ela pegou o mouse: os botões da camada são dela na hora
  if (m.tipo === 'cofre') { respondeuCofre(m); return; }
  if (m.tipo === 'esconder') { sumirDaFoto(m.de_vez); return; }
  if (m.tipo === 'escolheu') { const { provedor, modelo, modelos, esforcos, rapidos, reservas } = m.cfg || {}; aplicar({ provedor, modelo, modelos, esforcos, rapidos, reservas }); if (wcfg && !wcfg.isDestroyed()) wcfg.webContents.send('msg', { tipo: 'escolheu' }); return; }      // trocou de IA falando: só estes ajustes, e mais nenhum
  if (m.tipo === 'mic') { if (!PROVA) microfone(m); return; }
  if (m.tipo === 'falar') { const w = m.onde === 'painel' && [wche, wcfg].find(vivo); if (w) w.webContents.send('msg', m); else if (m.onde === 'painel') mandar({ tipo: 'tocou', id: m.id }); else mostrar(m); return; }
  if (m.tipo === 'calar') { aosPaineis(m); mostrar(m); return; }
  if (m.tipo === 'criar') criando = m.estado === 'comecou' ? [...criando, Date.now()] : criando.slice(1);
  if (m.tipo === 'criar' && m.estado === 'pronta') { ultimaObra = m.arquivo || ''; if (wcfg && !wcfg.isDestroyed()) wcfg.webContents.send('msg', { tipo: 'criou' }); if (win && !win.isDestroyed() && !win.isVisible()) abrir(); }      // o vídeo fica pronto depois: a camada aparece para mostrar
  if (['nivel', 'vozes', 'baixando-voz', 'dito', 'cadastro'].includes(m.tipo)) { aosPaineis(m); return; }
  if (m.tipo === 'abrir') { if (sozinho.vivo() && vivo(wcfg) && !wcfg.isMinimized()) { voltaPainel = true; wcfg.minimize(); } abrir(); return; }                   // disseram «Rasante, ativar»
  if (m.tipo === 'diario') { configurar('diario'); return; }
  if (m.tipo === 'configurar') { configurar(['penas', 'voz', 'ajustes', 'senhas'].includes(m.onde) ? m.onde : 'inicio'); return; }      // «abre o seu painel», «abre as Penas»
  if (m.tipo === 'ajuste') { const c = {}; for (const [k, t] of [['falar', 'boolean'], ['privado', 'boolean'], ['notas', 'string']]) if (typeof m.cfg?.[k] === t) c[k] = m.cfg[k]; if (Object.keys(c).length) aplicar(c); if (wcfg && !wcfg.isDestroyed()) wcfg.webContents.send('msg', { tipo: 'ajustado', ...c }); return; }      // «liga a sua voz»
  if (m.tipo === 'posso') { if (m.sim) chegouAHora(m.nome); return; }
  if (m.tipo === 'sem-rotina') { semRotina(m.nome); return; }
  if (m.tipo === 'legenda') { clearTimeout(fechaDepois); fechaDepois = null; } if (sozinha && m.tipo === 'legenda') minha();                  // ela falou: agora o voo é dela
  if (['provedor', 'provado', 'limite', 'trocou'].includes(m.tipo)) { aosPaineis(m); return; }
  if (m.tipo === 'aprendido') { if (wcfg && !wcfg.isDestroyed()) wcfg.webContents.send('msg', m); return; }
  if (m.tipo === 'estado' && m.estado === 'pronto' && sozinha) { clearTimeout(sozinha); sozinha = setTimeout(acabouSozinha, 2500); }      // a rotina que se fez sozinha não deixa o microfone aberto
  if (m.tipo === 'escuta') { escuta = m; menu(); if (wcfg && !wcfg.isDestroyed()) wcfg.webContents.send('msg', { tipo: 'situacao' }); return; }
  if (m.tipo === 'mirar') { soltar(250); return; }               // ele vai ler o que há num ponto da tela: a camada sai da frente
  if (m.tipo === 'voar') soltar((m.ms || 300) + 500); else if (m.tipo === 'clicar' || m.tipo === 'rolar') soltar(350);
  if (m.tipo === 'monitor') { area = m.area; posicionar(); } else if (m.tipo === 'fechar') fechar(m.texto); else { mostrar(paraJanela(m)); if (m.tipo === 'clicar') for (const ms of [60, 200]) setTimeout(noTopo, ms); }
}

// ── abrir e fechar ──
function abrir() {
  if (aberto) return; if (vivo(wche)) wche.close();
  aberto = true; area = null; posicionar(); win.showInactive(); win.setAlwaysOnTop(true, 'screen-saver');
  mostrar({ tipo: 'config', veu: cfg.veu, legenda: cfg.legenda, gravar: cfg.gravar }); mostrar({ tipo: 'estado', estado: 'chegando' });
  if (linha) mandar({ tipo: 'abrir' }); else ligarMotor();
}
function fechar(motivo) {
  minha(); clearTimeout(fechaDepois); fechaDepois = null; if (!aberto) return;
  aberto = false; estadoDele = ''; teclado(false); mandar({ tipo: 'fechar' });
  if (motivo) mostrar({ tipo: 'responder', texto: motivo });
  setTimeout(() => { if (!aberto) mostrar({ tipo: 'estado', estado: 'saindo' }); }, motivo ? 2200 : 0);
  setTimeout(() => { if (!aberto && win && !win.isDestroyed()) win.hide(); }, motivo ? 3450 : 1250);      // o voo de saída leva 1,14 s: a janela só some depois dele
}
const alternar = () => { minha(); if (aberto) fechar(); else abrir(); };
// ── pedir sem falar: pelo painel, ou a rotina que tem hora marcada ──
let fila = [], sozinha = null, feitas = null;
const despachar = () => { if (linha) for (const t of fila.splice(0)) mandar({ tipo: 'acao', acao: t }); };
function pedir(texto, rotina) {                                  // `rotina`: só vale se for mesmo o nome de uma rotina; nunca vira pedido para a IA
  const t = String(texto || '').replace(/\s+/g, ' ').trim().slice(0, 600); if (!t) return false;
  if (wcfg && !wcfg.isDestroyed()) wcfg.minimize();              // ele trabalha na janela da frente: a nossa sai do caminho
  fila.push((rotina ? 'rotina:' : 'pedido:') + t); if (!aberto) abrir(); despachar(); return true;
}
// ── fluxos e compromissos ──
let sozinho = null, estadoDele = '', cheia = false, voltaPainel = false, fechaDepois = null;
const criarSozinho = () => require('./sozinho.js')({
  pasta: PASTA, mandar: mandarJa, painel: aosPaineis, ligarMotor, mudou: () => paraMotor(),
  situacao: () => ({ aberto, ocupado: aberto && ['pensando', 'agindo', 'perguntando', 'pausado'].includes(estadoDele) || digitando && win.isFocused() || vivo(wche) || !!sozinha, motor: !!linha, trancado: powerMonitor.getSystemIdleState(60) === 'locked', parada: powerMonitor.getSystemIdleTime(), cheia }),
  acabou: ({ quem, fim, abriu, mostrou }) => {                   // abriu só para isso? Fecha sozinho: dá tempo de ler, e o microfone não fica aberto à toa. Se ela falar, o voo passa a ser dela
    if (voltaPainel && quem === 'painel' && vivo(wcfg)) { voltaPainel = false; setTimeout(() => vivo(wcfg) && !mostrou && (wcfg.restore(), wcfg.showInactive()), 900); } voltaPainel = false;
    if (abriu) { clearTimeout(fechaDepois); fechaDepois = setTimeout(() => { fechaDepois = null; fechar(); }, mostrou ? 60000 : fim === 'feito' ? 3500 : 9000); }
  },
});
let olhouTela = 0; function tiqueSozinho() { if (linha && Date.now() - olhouTela > 14000) { olhouTela = Date.now(); mandar({ tipo: 'livre' }); } sozinho.tique(); }
const DO_SOZINHO = { fluxos: () => sozinho.fluxos(), compromissos: () => sozinho.compromissos(), 'guardar-fluxo': (x) => sozinho.guardarFluxo(x), 'apagar-fluxo': (x) => sozinho.apagarFluxo(String(x)), 'guardar-compromisso': (x) => sozinho.guardarItem(x), 'apagar-compromisso': (x) => sozinho.apagarItem(String(x)), 'rodar-fluxo': (x) => { minha(); return sozinho.rodarFluxo(String(x), 'painel'); }, 'rodar-compromisso': (x) => { minha(); return sozinho.rodarItem(String(x)); }, 'parar-fluxo': () => sozinho.parar() };
ipcMain.handle('sozinho', (_, q, x) => (Object.hasOwn(DO_SOZINHO, q) ? DO_SOZINHO[q](x) : false));
const acabouSozinha = () => { sozinha = null; fechar(); }, minha = () => { clearTimeout(sozinha); sozinha = null; }, FEITAS = () => path.join(PASTA(), 'agenda.json');
const lerFeitas = () => { if (!feitas) try { feitas = JSON.parse(fs.readFileSync(FEITAS(), 'utf8')); } catch { feitas = {}; } return feitas; };
const gravarFeitas = (f) => { feitas = f; try { fs.writeFileSync(FEITAS(), JSON.stringify(f)); } catch { /* disco cheio: no pior caso, a rotina se repete */ } };
function tique(agora = new Date()) {                             // só com a pessoa no computador, destravado, sem interromper o que ela já está pedindo nem roubar a janela no meio de uma palavra
  const parada = powerMonitor.getSystemIdleTime(); if (aberto || sozinha || !linha || !Object.keys(cfg.agenda).length || powerMonitor.getSystemIdleState(60) === 'locked' || parada > 120 || parada < 3) return;
  const [nome] = agenda.vencidas(cfg.agenda, lerFeitas(), agora); if (nome) mandar({ tipo: 'posso', nome });      // quem sabe se a rotina ainda existe, e se ela não está apresentando, é o motor
}
function chegouAHora(nome) {
  if (aberto || sozinha || !cfg.agenda[nome]) return;
  gravarFeitas({ ...lerFeitas(), [nome]: agenda.doDia(cfg.agenda[nome], new Date()) }); pedir(nome, true); sozinha = setTimeout(acabouSozinha, 40000);
}
function semRotina(nome) {                                       // a rotina não existe mais (ela mandou esquecer, ou o uso mudou): a hora marcada vai junto
  if (cfg.agenda[nome]) { const g = { ...cfg.agenda }; delete g[nome]; gravar({ ...cfg, agenda: g }); paraMotor(); }
  if (sozinha) { minha(); fechar(); } else if (aberto) mostrar({ tipo: 'recado', texto: `Não achei a rotina «${nome}»` });
}
function teclado(sim) {                                          // só no modo de digitar a camada recebe o teclado; no resto do tempo ele é do programa da pessoa
  if (digitando === sim) return;
  digitando = sim; const janelas = process.platform === 'win32';
  if (!sim && janelas) win.setAlwaysOnTop(false);                // o Windows entrega o teclado à janela logo abaixo desta: por um instante ela fica no topo das comuns, e a de baixo é a da pessoa, não a barra de tarefas nem um painel flutuante. Passando por outra no caminho, o navegador volta sem teclado no campo
  win.setFocusable(sim); if (sim) win.focus(); else if (!janelas) win.blur();      // no Windows, deixar de aceitar o teclado já o solta; um segundo `blur` o tiraria de quem acabou de receber
  win.setAlwaysOnTop(true, 'screen-saver'); if (!sim && janelas) mandar({ tipo: 'foco' }); mandar({ tipo: 'teclado', ligado: sim });
}

ipcMain.on('solido', (e, s) => { if (vivo(wche) && e.sender === wche.webContents) { wche.setIgnoreMouseEvents(!s, { forward: true }); return; } if (s && Date.now() < voando) return; if (s !== solido) { solido = s; win.setIgnoreMouseEvents(!s, { forward: true }); } });
ipcMain.on('acao', (_, a) => {
  if (a === 'digitar') teclado(true);
  else if (a === 'sair') fechar();
  else if (a === 'configurar') configurar();
  else if (a === 'fim-digitar') teclado(false);
  else if (a.startsWith('copiar-folha:')) clipboard.writeText(a.slice(13, 20013));
  else if (a === 'abrir-obra') { if (ultimaObra) shell.openPath(ultimaObra); }
  else if (a === 'obra-fechada') { /* só a tela */ }
  else { if (a.startsWith('pedido:')) teclado(false); mandar({ tipo: 'acao', acao: a.slice(0, 2000) }); }
});

// ── quem pensa: a lista de fábrica, as chaves dela e o que o motor sabe de cada um ──
const CATALOGO = JSON.parse(fs.readFileSync(path.join(__dirname, 'provedores.json'), 'utf8')), CHAVES = () => path.join(app.getPath('userData'), 'chaves.json');
// as chaves ficam trancadas pelo Windows (só esta pessoa, neste computador, abre). O painel sabe quais existem, nunca o que são
const trancadas = () => { try { return JSON.parse(fs.readFileSync(CHAVES(), 'utf8')); } catch { return {}; } };
const lerChaves = () => { const r = {}; for (const [k, v] of Object.entries(trancadas())) try { r[k] = safeStorage.decryptString(Buffer.from(v, 'base64')); } catch { /* veio de outro computador: não abre aqui */ } return r; };
ipcMain.handle('provedores-lista', () => CATALOGO);
ipcMain.handle('chaves', () => Object.keys(trancadas()));
function guardarChave(id, v) {
  if (!/^[a-z0-9][a-z0-9_-]{0,30}$/.test(id) || v && (!/^[\x21-\x7e]{1,400}$/.test(v) || !safeStorage.isEncryptionAvailable())) return false;      // chave com espaço ou quebra de linha não vai em pedido nenhum
  const t = trancadas(); if (v) t[id] = safeStorage.encryptString(v.slice(0, 400)).toString('base64'); else delete t[id]; fs.writeFileSync(CHAVES() + '.novo', JSON.stringify(t)); fs.renameSync(CHAVES() + '.novo', CHAVES()); paraMotor(); return true;
}
ipcMain.handle('chave-guardar', (_, id, v) => guardarChave(id, v));
// a conta do Rasante neste computador (Penas de imagem e vídeo): o Admin dá um código que vale uma vez, por dez minutos, e abre rasante://parear?codigo=…
const SERVIDOR = 'https://admin.galdur.com.br';
function parear(link) {
  let c = ''; try { c = new URL(link).searchParams.get('codigo') || ''; } catch { /* link torto */ }
  if (!/^[\w-]{8,60}$/.test(c)) return;
  const aviso = (texto) => { abrir(); setTimeout(() => mostrar({ tipo: 'recado', texto }), 700); };
  require('https').get(SERVIDOR + '/rasante/parear', { headers: { Authorization: 'Codigo ' + c, 'X-Aparelho': ('PC ' + require('os').hostname()).slice(0, 40), 'User-Agent': 'Rasante' }, timeout: 15000 }, (r) => {
    let b = ''; r.setEncoding('utf8'); r.on('data', (d) => { b += d; }); r.on('end', () => { let s = ''; try { s = JSON.parse(b).senha || ''; } catch { /* resposta torta */ } aviso(r.statusCode === 200 && s && guardarChave('rasante', s) ? 'Conta do Rasante ligada neste computador' : 'O código não valeu: peça outro no Admin'); });
  }).on('error', () => aviso('Não alcancei o servidor do Rasante')).on('timeout', function () { this.destroy(); });
}
// a conta da pessoa (19/12/2026): entra com o e-mail e um código. A senha do aparelho vem do servidor e fica no cofre do computador; o painel só vê o e-mail
function daConta(que, corpo) {
  return new Promise((ok) => {
    const s = lerChaves().rasante, b = JSON.stringify(corpo), r = require('https').request(SERVIDOR + '/rasante/conta/' + que, { method: 'POST', headers: { ...(s ? { Authorization: 'Bearer ' + s } : {}), 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(b), 'User-Agent': 'Rasante' }, timeout: 40000 }, (x) => {
      let t = ''; x.setEncoding('utf8'); x.on('data', (d) => { t += d; }); x.on('end', () => { let d = {}; try { d = JSON.parse(t); } catch { /* resposta torta */ } ok(x.statusCode === 200 ? d : { erro: d.erro || (x.statusCode === 429 || x.statusCode === 503 ? 'Muitos pedidos agora. Espere um minuto.' : 'O servidor respondeu torto. Tente de novo em instantes.') }); });
    });
    r.on('error', () => ok({ erro: 'Não alcancei o servidor do Rasante. Confira a internet.' })).on('timeout', function () { this.destroy(); }); r.end(b);
  });
}
const comConta = (email) => { const { conta, ...ok } = cfg.chegada.ok || {}; return { conta: email, chegada: { ...cfg.chegada, ok: email ? { ...ok, conta: email } : ok, ...(email ? { depois: (cfg.chegada.depois || []).filter((k) => k !== 'conta') } : {}) } }; };      // o e-mail também fica no que a chegada anotou: quem sai leva os dois
const contaMudou = (email) => { clearInterval(vigiaCompra); vigiaCompra = null; aplicar(comConta(email)); if (wcfg && !wcfg.isDestroyed()) wcfg.webContents.send('msg', { tipo: 'conta', email }); };
ipcMain.handle('conta', async (_, que, x) => {
  if (que === 'ver') return { email: lerChaves().rasante ? cfg.conta || '' : '' };
  if (que === 'codigo') return daConta('codigo', { email: String(x?.email || '').slice(0, 200), idioma: String(app.getLocale()).startsWith('pt') ? 'pt' : 'en' });
  if (que === 'entrar') {
    const r = await daConta('entrar', { id: String(x?.id || ''), codigo: String(x?.codigo || ''), aparelho: ('PC ' + require('os').hostname()).slice(0, 40) }); if (r.erro) return { erro: r.erro };
    if (!r.senha || !guardarChave('rasante', r.senha)) return { erro: 'Não consegui guardar a entrada no cofre deste computador.' }; contaMudou(r.email); return { email: r.email, nova: !!r.nova };
  }
  if (que === 'sair') { if (criando.some((t) => Date.now() - t < 11 * 60000)) return { erro: 'Ainda estou criando para você. Espere ficar pronto para sair: as Penas já foram separadas.' }; const r = await daConta('sair', {}); if (!r.fica) guardarChave('rasante', ''); contaMudou(''); return { email: '' }; }      // sem internet, sai deste computador do mesmo jeito
  return { erro: 'conta' };
});
let ultimaObra = '', criando = [];      // `criando`: quando começou cada imagem ou vídeo que ainda não acabou
// as Penas no painel: saldo, extrato e o que a ave já criou. Quem fala com o servidor é a casca, com a senha que está no cofre
const OBRAS = () => path.join(app.getPath('pictures'), 'Rasante');
function dasPenas(caminho) {
  return new Promise((ok) => {
    const s = lerChaves().rasante; if (!s) { ok({ conta: false }); return; }
    require('https').get(SERVIDOR + '/rasante/penas' + caminho, { headers: { Authorization: 'Bearer ' + s, 'User-Agent': 'Rasante' }, timeout: 12000 }, (r) => {
      let b = ''; r.setEncoding('utf8'); r.on('data', (d) => { b += d; }); r.on('end', () => { if (r.statusCode === 401) { ok({ conta: false }); return; } try { ok({ conta: true, ...JSON.parse(b) }); } catch { ok({ conta: true, erro: 'O servidor respondeu torto' }); } });
    }).on('error', () => ok({ conta: true, erro: 'Sem internet agora' })).on('timeout', function () { this.destroy(); });
  });
}
ipcMain.handle('penas', async (_, q) => { const d = await dasPenas(q === 'extrato' ? '/extrato' : ''); if (!q && d.conta && typeof d.email === 'string' && d.email !== (cfg.conta || '')) aplicar(comConta(d.email)); else if (!q && !d.conta && cfg.conta) aplicar(comConta('')); return d; });
// a compra abre no navegador; a casca confere o saldo a cada 5 s por até 15 min, mesmo com o painel fechado, e quando as Penas chegam a ave comemora na tela
let vigiaCompra = null;
function vigiarCompra(antes) {
  clearInterval(vigiaCompra); const fim = Date.now() + 15 * 60000;
  vigiaCompra = setInterval(async () => {
    if (Date.now() > fim) { clearInterval(vigiaCompra); vigiaCompra = null; return; }
    const d = await dasPenas(''); if (!d.conta || d.erro || !(d.saldo > antes)) return;
    clearInterval(vigiaCompra); vigiaCompra = null; const m = { tipo: 'penas-chegaram', n: d.saldo - antes, saldo: d.saldo };
    if (win && !win.isDestroyed() && !win.isVisible()) abrir(); setTimeout(() => mostrar(m), 600); if (wcfg && !wcfg.isDestroyed()) wcfg.webContents.send('msg', m);
  }, 5000);
}
ipcMain.handle('penas-comprar', async (_, pacote) => {      // a página de pagamento do Asaas abre no navegador dela; só endereço do Asaas
  if (!['100', '300', '1000'].includes(String(pacote))) return { erro: 'pacote' };
  if (!lerChaves().rasante) return { erro: 'entrar' };
  const antes = (await dasPenas('')).saldo || 0, d = await dasPenas('/comprar/' + pacote); if (d.entrar) return { erro: 'entrar' }; if (d.url && /^https:\/\/(www\.)?asaas\.com\//.test(d.url)) { shell.openExternal(d.url); vigiarCompra(antes); return { ok: true, penas: d.penas, valor: d.valor }; }
  return { erro: d.conta === false ? 'entrar' : d.erro || 'Não consegui abrir o pagamento agora.' };
});
ipcMain.handle('criacoes', async () => {
  let l = []; try { l = fs.readdirSync(OBRAS()).filter((n) => /\.(png|jpe?g|mp4)$/i.test(n)).map((n) => ({ n, t: fs.statSync(path.join(OBRAS(), n)).mtimeMs })).sort((a, b) => b.t - a.t).slice(0, 24); } catch { return []; }
  return Promise.all(l.map(async ({ n, t }) => { let img = ''; try { img = (await nativeImage.createThumbnailFromPath(path.join(OBRAS(), n), { width: 360, height: 360 })).toDataURL(); } catch { /* sem miniatura */ } return { nome: n, quando: t, video: /\.mp4$/i.test(n), img }; }));
});
ipcMain.handle('criacao-abrir', (_, n) => { const f = path.join(OBRAS(), path.basename(String(n || ''))); if (n && fs.existsSync(f)) shell.openPath(f); else shell.openPath(OBRAS()); return true; });
const SITES_DA_VOZ = { elevenlabs: 'https://elevenlabs.io/app/settings/api-keys' };
ipcMain.handle('provedor-site', (_, id) => { if (SITES_DA_VOZ[id]) { shell.openExternal(SITES_DA_VOZ[id]); return true; } const p = CATALOGO.find((x) => x.id === id); if (p?.site?.startsWith('https://')) shell.openExternal(p.site); return !!p; });
// entrar na conta é com o programa de cada um, na janela dele: o Rasante não vê senha nenhuma
// o Antigravity pode estar só dentro do OpenBot, fora do caminho do Windows
function comandoDeEntrar(p) {
  if (p.id !== 'gemini') return p.entrar; const tem = [path.join(process.env.LOCALAPPDATA || '', 'agy/bin/agy.exe')], raiz = path.join(process.env.APPDATA || '', 'OpenBot/provider-runtimes/antigravity/win32-x64');
  try { for (const v of fs.readdirSync(raiz).sort((a, b) => a.localeCompare(b, 'en', { numeric: true }))) tem.unshift(path.join(raiz, v, 'bin/antigravity.exe')); } catch { /* não tem o OpenBot */ } const c = tem.find((f) => fs.existsSync(f)); return c ? `""${c}" login"` : p.entrar;
}
ipcMain.handle('licencas', () => mac.licencas());
ipcMain.handle('licenca-pedir', (_, q) => { mac.soltarAntiga(String(q), cfg.licenca_limpa, (s) => { try { gravar({ ...cfg, licenca_limpa: s }); } catch { /* disco cheio: vale até fechar */ } }); return mac.pedirLicenca(String(q)); });
ipcMain.handle('provedor-entrar', (_, id) => { const p = CATALOGO.find((x) => x.id === id); if (MAC && p?.entrar) return mac.noTerminal(p.nome, p.entrar); if (p?.entrar) spawn('cmd.exe', ['/d', '/c', `start "${p.nome}" cmd.exe /k ${comandoDeEntrar(p)}`], { detached: true, stdio: 'ignore', windowsHide: true, windowsVerbatimArguments: true }).unref(); return !!p?.entrar; });
ipcMain.handle('motor', (_, m) => { if (['provedores', 'provar'].includes(m?.tipo)) { if (!linha) return false; mandar({ tipo: m.tipo, ...(Array.isArray(m.quais) ? { quais: m.quais.map(String) } : {}), ...(m.id ? { id: String(m.id) } : {}) }); return true; } if (!DA_VOZ.has(m?.tipo)) return false; if (m.tipo === 'cadastro' && aberto) fechar(); if (JSON.stringify(m).length > 12000) return false; mandarJa(m); return true; });
// ── a aba «Senhas»: o cofre é do motor. Daqui só vai a pergunta e volta a resposta; com uma senha à vista, o painel sai da foto da IA e das gravações de tela ──
const perguntas = new Map(); let nPergunta = 0, destapa = null;
const tapar = (sim) => { clearTimeout(destapa); if (vivo(wcfg)) wcfg.setContentProtection(sim); if (sim) destapa = setTimeout(() => tapar(false), 30000); };
function respondeuCofre({ tipo, id, ...r }) { const f = perguntas.get(id); perguntas.delete(id); if (f) f(r); else if (vivo(wcfg)) wcfg.webContents.send('msg', { tipo, contas: r.contas }); }      // só a janela da aba
async function eEla() { try { if (systemPreferences.canPromptTouchID()) await systemPreferences.promptTouchID('mostrar uma senha guardada no Rasante'); return true; } catch { return false; } }      // Mac sem digital cadastrada: não há o que perguntar
ipcMain.handle('senhas', async (e, faz, x) => {
  if (!vivo(wcfg) || e.sender !== wcfg.webContents) return { erro: 'Só o painel abre o cofre.' }; if (faz === 'tapar') { tapar(true); return {}; } if (faz === 'esconder') { clearTimeout(destapa); destapa = setTimeout(() => tapar(false), 250); return {}; }      // a senha ainda está no quadro que se vê: só volta para a foto depois de a página se redesenhar
  if (!['lista', 'guardar', 'tirar', 'ver', 'copiar'].includes(faz)) return { erro: 'Não sei fazer isso.' };
  const y = {}, id = ++nPergunta, abre = faz === 'ver' || faz === 'copiar'; for (const k of ['lugar', 'login', 'onde', 'era', 'senha']) if (typeof x?.[k] === 'string') y[k] = x[k].slice(0, 500);
  if (abre && MAC) y.conferido = await eEla(); if (abre && process.platform === 'win32') y.janela = Number(wcfg.getNativeWindowHandle().readBigUInt64LE());
  const r = await new Promise((f) => { perguntas.set(id, f); setTimeout(() => { if (perguntas.delete(id)) f({ erro: 'O motor não respondeu. Tente de novo.' }); }, abre ? 100000 : 20000); mandarJa({ tipo: 'cofre', id, faz, ...y }); });
  if (faz === 'copiar' && typeof r.senha === 'string') { const s = r.senha; delete r.senha; clipboard.writeText(s); const limpa = () => { app.off('will-quit', limpa); if (clipboard.readText() === s) clipboard.clear(); }; app.on('will-quit', limpa); setTimeout(limpa, 45000); }      // no Windows quem copia é o motor, que a deixa fora do histórico (Win+V)
  if (faz === 'lista' && MAC) r.confere = systemPreferences.canPromptTouchID(); if (faz === 'ver' && r.senha) tapar(true); return r;
});
const DA_VOZ = new Set(['dizer', 'calar', 'tocou', 'vozes', 'baixar-voz', 'parar-baixa', 'cadastro', 'cadastro-acao', 'opcoes']);
const lerJson = (f) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return {}; } };
ipcMain.handle('resumo-ler', () => lerJson(path.join(PASTA(), 'diario', 'resumo.json')));
ipcMain.handle('uso-ler', () => lerJson(path.join(PASTA(), 'uso.json')));
let animou = 0;

// ── configurações ──
function configurar(aba) {
  if (wcfg && !wcfg.isDestroyed()) { if (aba) wcfg.webContents.send('msg', { tipo: 'aba', aba }); if (wcfg.isMinimized()) wcfg.restore(); wcfg.show(); wcfg.focus(); return; }
  wcfg = new BrowserWindow({ width: 1080, height: 780, minWidth: 420, minHeight: 480, title: 'Rasante', autoHideMenuBar: true, backgroundColor: '#150a28', icon: path.join(RAIZ, 'marca/oficial/rasante.ico'), webPreferences: { preload: path.join(__dirname, 'ponte.js'), contextIsolation: true, sandbox: true, autoplayPolicy: 'no-user-gesture-required' } });
  if (process.platform === 'win32') wcfg.setAppDetails({ appId: 'rasante', appIconPath: path.join(RAIZ, 'marca/oficial/rasante.ico'), appIconIndex: 0, relaunchCommand: `"${process.execPath}" "${path.join(RAIZ, 'interface', 'camada')}" --abrir`, relaunchDisplayName: 'Rasante' });      // o nome e a ave na barra de tarefas; fixado ali, abre o Rasante, e não o Electron
  const animar = typeof aba !== 'string' && Date.now() - animou > 4 * 3600e3; if (animar) animou = Date.now();      // a abertura é para receber, não para atrasar: uma vez a cada quatro horas
  wcfg.on('blur', () => capturando && capturar(false)); wcfg.on('closed', () => capturando && capturar(false));
  wcfg.loadFile(path.join(__dirname, 'configurar.html'), { hash: typeof aba === 'string' ? aba : 'inicio', ...(animar ? { query: { abertura: '1' } } : {}) });
}
// ── a chegada: a ave entra na tela do computador, conversa com a pessoa e deixa tudo pronto. `so`: uma parte só, pedida em Ajustes ──
function chegada(so = '') {
  if (vivo(wche)) { wche.webContents.send('msg', { tipo: 'parte', so }); wche.show(); wche.focus(); return; } if (aberto) fechar(); if (vivo(wcfg)) wcfg.minimize();      // a ave conversa por cima da tela dela, não dentro de uma janela nossa
  gravar({ ...cfg, passeio: 1, chegada: { ...cfg.chegada, vista: true, aberta: !so && !cfg.chegada.feita } }); const b = screen.getDisplayNearestPoint(screen.getCursorScreenPoint()).bounds;
  wche = new BrowserWindow({ ...b, show: false, ...(process.platform === 'win32' ? { opacity: .998 } : {}), transparent: true, frame: false, resizable: false, movable: false, maximizable: false, fullscreenable: false, hasShadow: false, roundedCorners: false, backgroundColor: '#00000000', title: 'Conhecer o Rasante', icon: path.join(RAIZ, 'marca/oficial/rasante.ico'), webPreferences: { preload: path.join(__dirname, 'ponte.js'), contextIsolation: true, sandbox: true, backgroundThrottling: false, autoplayPolicy: 'no-user-gesture-required' } });
  wche.setAlwaysOnTop(true, 'screen-saver'); wche.setIgnoreMouseEvents(true, { forward: true });      // fora dos cartões, o computador continua dela
  wche.webContents.setWindowOpenHandler(() => ({ action: 'deny' })); wche.webContents.on('will-navigate', (e) => e.preventDefault()); wche.loadFile(path.join(__dirname, 'chegada.html'), { hash: so }); wche.once('ready-to-show', () => { if (vivo(wche)) { wche.show(); wche.focus(); } });
  mandarJa({ tipo: 'chegada', aberta: true }); wche.on('blur', () => capturando && capturar(false)); wche.on('closed', () => { capturando && capturar(false); mandar({ tipo: 'chegada', aberta: false }); wche = null; if (!app.encerrando && cfg.chegada.aberta) gravar({ ...cfg, chegada: { ...cfg.chegada, aberta: false } }); });      // fechou por querer; se foi o aplicativo que saiu no meio (o Mac pede isso nas licenças), ela volta de onde parou
}
ipcMain.handle('chegada', (_, so) => { chegada(String(so || '').slice(0, 20)); return true; });
ipcMain.handle('chegada-fechar', (_, depois) => { if (vivo(wche)) wche.close(); if (depois === 'abrir') setTimeout(abrir, 250); else if (depois) configurar(String(depois)); return true; });
ipcMain.handle('leitor-de-tela', () => app.accessibilitySupportEnabled);
ipcMain.handle('abrir-som', () => { shell.openExternal(MAC ? 'x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone' : 'ms-settings:privacy-microphone'); return true; });
ipcMain.handle('config-ler', () => cfg);
// prévia: mexeu no ajuste, vê na hora, sem salvar e sem ligar o microfone
let fimPrevia = null;
ipcMain.on('previa', (_, c) => {
  if (aberto) { mostrar({ tipo: 'config', veu: c.veu, legenda: c.legenda }); return; }
  posicionar(); win.showInactive(); win.setAlwaysOnTop(true, 'screen-saver'); mostrar({ tipo: 'config', veu: c.veu, legenda: true }); mostrar({ tipo: 'previa', que: c.que, velocidade: c.velocidade, legenda: c.legenda });
  clearTimeout(fimPrevia); fimPrevia = setTimeout(() => { if (aberto) return; mostrar({ tipo: 'estado', estado: 'saindo' }); setTimeout(() => { if (!aberto && !win.isDestroyed()) { win.hide(); mostrar({ tipo: 'config', veu: cfg.veu, legenda: cfg.legenda }); } }, 1250); }, 3600);
});
const DIARIO = () => path.join(PASTA(), 'diario'), VOZ = () => path.join(PASTA(), 'voz.json');
ipcMain.handle('diario-ler', () => {
  let dias = []; try { dias = fs.readdirSync(DIARIO()).filter((f) => /^\d{4}-\d\d-\d\d\.jsonl$/.test(f)).sort().reverse(); } catch { /* ainda não há diário */ }
  let barrados = {}; try { barrados = JSON.parse(fs.readFileSync(path.join(DIARIO(), 'barrados.json'), 'utf8')); } catch { /* nada barrado */ }
  return dias.map((f) => ({ dia: f.slice(0, 10), barrados: barrados[f.slice(0, 10)] || {}, linhas: fs.readFileSync(path.join(DIARIO(), f), 'utf8').split('\n').filter(Boolean).map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean).reverse() }));
});
ipcMain.handle('diario-apagar', () => { fs.rmSync(DIARIO(), { recursive: true, force: true }); for (const f of ['habitos.json', 'uso.json']) fs.rmSync(path.join(PASTA(), f), { force: true }); mandar({ tipo: 'apagar-uso' }); mandar({ tipo: 'apagar-diario' }); return true; });
ipcMain.handle('voz-tem', () => fs.existsSync(VOZ()));
ipcMain.handle('aprendido-ler', () => { try { return JSON.parse(fs.readFileSync(path.join(PASTA(), 'aprendido.json'), 'utf8')); } catch { return {}; } });
ipcMain.handle('aprender', () => { if (linha) mandar({ tipo: 'aprender' }); return !!linha; });
ipcMain.handle('situacao', () => ({ motor: !!linha, aberto, escuta, voz: fs.existsSync(VOZ()) }));
ipcMain.handle('pedir', (_, t, rotina) => { minha(); return pedir(t, rotina); });
ipcMain.handle('voz', (_, q) => { if (!linha || q !== 'esquecer') return false; mandar({ tipo: 'esquecer-voz' }); return true; });
ipcMain.handle('config-gravar', (_, c) => aplicar(c));
function aplicar(c) {
  const n = { ...cfg }, velho = cfg.atalho, gravava = cfg.gravar;
  for (const [k, v] of Object.entries(PADRAO)) if (c && typeof c[k] === typeof v) {
    if (typeof v !== 'object') n[k] = typeof v === 'string' ? c[k].slice(0, 4000) : c[k];
    else if (c[k] && Array.isArray(c[k]) === Array.isArray(v) && JSON.stringify(c[k]).length < 20000) n[k] = c[k];
  }
  for (const [k, q] of Object.entries(n.agenda)) if (!agenda.FORMA.test(q)) delete n.agenda[k];
  gravarFeitas(agenda.comecaDepois(cfg.agenda, n.agenda, lerFeitas()));
  gravar(n); const ok = PROVA ? true : atalho(velho);
  mostrar({ tipo: 'config', veu: cfg.veu, legenda: cfg.legenda }); if (cfg.gravar !== gravava) gravarTela(cfg.gravar); else paraMotor();
  return { ok, cfg };
}
const peloAtalho = () => { const ia = !aberto; alternar(); if (ia && wcfg && !wcfg.isDestroyed()) wcfg.webContents.send('msg', { tipo: 'atalho-abriu', atalho: cfg.atalho }); };      // o painel só diz «funciona» quando o atalho de verdade abriu de verdade
const largar = (a) => { try { if (a) globalShortcut.unregister(a); } catch { /* combinação que o sistema não aceita */ } };
function atalho(velho) {
  largar(velho); if (!cfg.atalho) return true;                   // ela tirou o atalho: continua abrindo pela voz e pela ave perto do relógio
  try { if (globalShortcut.register(cfg.atalho, peloAtalho)) return true; } catch { /* idem */ }
  if (velho && velho !== cfg.atalho) { cfg.atalho = velho; gravar(cfg); globalShortcut.register(velho, peloAtalho); }
  return false;
}
// enquanto ela escolhe, o atalho de agora não vale: senão, apertar o mesmo abriria o Rasante no meio. Volta sozinho se a janela perder a vez
let capturando = null;
function capturar(sim) { clearTimeout(capturando); capturando = null; if (PROVA) return; if (sim) { largar(cfg.atalho); capturando = setTimeout(() => capturar(false), 90000); } else if (cfg.atalho && !globalShortcut.isRegistered(cfg.atalho)) atalho(); }
ipcMain.handle('atalho-captura', (_, sim) => { capturar(!!sim); return true; });
ipcMain.handle('atalho-conferir', (_, a) => { if (PROVA) return { livre: true }; try { if (globalShortcut.isRegistered(a)) return { livre: true }; const livre = globalShortcut.register(a, () => {}); if (livre) globalShortcut.unregister(a); return { livre }; } catch { return { livre: false }; } });

function bandeja() {
  let i = nativeImage.createFromPath(path.join(RAIZ, 'marca/oficial/icone-32.png')); if (MAC) i = i.resize({ width: 18, height: 18 });
  tray = new Tray(i); tray.setToolTip('Rasante'); if (!MAC) tray.on('click', alternar);      // no Mac, clicar abre o menu
  atalho(); menu();
}
function menu() {
  if (!tray) return;
  const livre = !!cfg.atalho && globalShortcut.isRegistered(cfg.atalho), dica = livre ? `   (${cfg.atalho.replace('Control', 'Ctrl').replace('Space', 'Espaço').replaceAll('+', ' + ')})` : '';
  tray.setToolTip(cfg.chamar && escuta?.ligada ? 'Rasante: o microfone espera por «Rasante, ativar»' : 'Rasante');
  tray.setContextMenu(Menu.buildFromTemplate([...(atualizacao.estado === 'pronta' ? [{ label: `Reiniciar para atualizar (versão ${atualizacao.versao})`, click: reiniciar }, { type: 'separator' }] : atualizacao.estado === 'instalador' ? [{ label: `Versão ${atualizacao.versao}: rode o instalador de novo`, click: () => shell.openExternal(`https://github.com/${atualizar.REPO}#install`) }, { type: 'separator' }] : []), { label: 'Abrir o Rasante' + dica, click: abrir }, { label: 'Abrir pela voz: «Rasante, ativar»' + (cfg.chamar && escuta && !escuta.ligada && escuta.porque ? `   (parado: ${escuta.porque})` : ''), type: 'checkbox', checked: cfg.chamar, click: (i) => { gravar({ ...cfg, chamar: i.checked }); escuta = null; menu(); paraMotor(); } }, { label: 'Aparecer na gravação de tela', type: 'checkbox', checked: cfg.gravar, click: (i) => gravarTela(i.checked) }, { label: 'Ajustes', click: () => configurar() }, { label: 'Diário de uso', click: () => configurar('diario') }, { label: 'Conhecer o Rasante', click: () => chegada() }, { label: `O que há de novo (versão ${VERSAO})`, click: () => abrirNovidades(true) }, { label: 'Mandar o Rasante para alguém', click: convidar }, { type: 'separator' }, { label: 'Sair', click: () => app.quit() }]));
}

// ── a atualização: procura de três em três horas; o código novo chega conferido numa pasta própria e vale ao reiniciar (`atualizar.js`) ──
const publica = (r) => ({ estado: r.estado, versao: r.versao || '', de: r.de || VERSAO, atual: VERSAO });
function avisarAtualizacao(r) {
  const antes = atualizacao.estado + atualizacao.versao; atualizacao = r; aosPaineis({ tipo: 'atualizacao', ...publica(r) }); menu();
  if (r.estado === 'pronta' && antes !== 'pronta' + r.versao && cfg.avisada !== r.versao && Notification.isSupported()) {      // uma vez por versão, fora do painel também: quem não abre o painel fica sabendo
    const n = new Notification({ title: `Rasante ${r.versao} pronto`, body: 'Reinicie para usar a versão nova: no painel ou no menu do Rasante, em «Reiniciar».' }); n.on('click', reiniciar); n.show(); gravar({ ...cfg, avisada: r.versao });
  }
}
let procurando = false, outraVez = null;
async function procurarAtualizacao() {
  if (PROVA || process.env.RASANTE_SEM_ATUALIZAR || procurando) return;
  procurando = true;
  try {
    const r = await atualizar.procurar({ codigo: CODIGO, instalado: RAIZ, dados: app.getPath('userData'), mac: MAC, aviso: (a) => { atualizacao = a; aosPaineis({ tipo: 'atualizacao', ...publica(a) }); } });
    if (r.estado === 'erro') { if (atualizacao.estado === 'baixando') avisarAtualizacao({ estado: 'nada' }); clearTimeout(outraVez); outraVez = setTimeout(procurarAtualizacao, 20 * 60e3); return; }      // sem internet, GitHub fora, cópia do GitHub atrasada: tenta em 20 minutos, não em 3 horas      // sem internet, GitHub fora: tenta na próxima volta
    avisarAtualizacao(r);
    if (r.estado === 'pronta') atualizar.limpar(app.getPath('userData'), [CODIGO !== RAIZ && CODIGO, r.pasta]);
  } finally { procurando = false; }
}
function reiniciar() { app.relaunch(); app.quit(); }      // a saída de sempre: o motor recebe «sair» e fecha direito
function abrirNovidades(todas, desde = '') {
  if (vivo(wnov)) { wnov.show(); wnov.focus(); return; }
  wnov = new BrowserWindow({ width: 460, height: 660, resizable: false, minimizable: false, maximizable: false, fullscreenable: false, title: 'O que há de novo no Rasante', autoHideMenuBar: true, backgroundColor: '#150a28', icon: path.join(RAIZ, 'marca/oficial/rasante.ico'), webPreferences: { preload: path.join(__dirname, 'ponte.js'), contextIsolation: true, sandbox: true } });
  wnov.loadFile(path.join(__dirname, 'novidades.html'), { query: { desde: todas ? '' : desde } });
  wnov.on('closed', () => { wnov = null; if (cfg.versao_vista !== VERSAO) gravar({ ...cfg, versao_vista: VERSAO }); });
}
function novidadesAoAbrir() {
  /** Abriu numa versão nova: mostra o que mudou desde a última vista. Instalação nova não tem o que contar; quem já usava e reinstalou vê só a versão de agora. */
  if (PROVA || cfg.versao_vista === VERSAO) return;
  const d = atualizar.aoAbrir(cfg, VERSAO, atualizar.novidades(CODIGO, ''));
  if (d.abrir) abrirNovidades(false, d.desde); else gravar({ ...cfg, versao_vista: VERSAO });
}
function convidar() {
  /** O jeito de instalar, nos dois sistemas, pronto para colar no WhatsApp: o irmão do Castro mostrou para os amigos e eles pediram (21/12/2026). */
  clipboard.writeText(`Rasante: você fala, ele vê a tela e faz. Grátis para uso pessoal.\n\nNo Mac: abra o Terminal, cole e aperte Enter:\ncurl -fsSL https://github.com/${atualizar.REPO}/releases/latest/download/instalar.sh | bash\n\nNo Windows: abra o PowerShell, cole e aperte Enter:\nirm https://raw.githubusercontent.com/${atualizar.REPO}/main/instalar.ps1 | iex\n\nMais: https://github.com/${atualizar.REPO}`);
  if (Notification.isSupported()) new Notification({ title: 'Copiado', body: 'O jeito de instalar no Mac e no Windows está copiado. É só colar na conversa.' }).show();
}
ipcMain.handle('atualizacao', () => publica(atualizacao));
ipcMain.handle('reiniciar', () => { if (atualizacao.estado === 'pronta') reiniciar(); return atualizacao.estado === 'pronta'; });
ipcMain.handle('novidades', (_, desde) => ({ atual: VERSAO, desde: String(desde || ''), lista: atualizar.novidades(CODIGO, String(desde || '')) }));
ipcMain.handle('novidades-abrir', () => abrirNovidades(true));
ipcMain.handle('novidades-fechar', () => { if (vivo(wnov)) wnov.close(); });
ipcMain.handle('novidades-todas', () => shell.openExternal(`https://github.com/${atualizar.REPO}/commits/main`));
ipcMain.handle('convidar', () => convidar());

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.setAppUserModelId('rasante');
  if (!PROVA && !app.commandLine.hasSwitch('user-data-dir')) { if (process.defaultApp) app.setAsDefaultProtocolClient('rasante', process.execPath, [path.join(RAIZ, 'interface', 'camada')]); else app.setAsDefaultProtocolClient('rasante'); }      // o Admin abre por rasante://abrir. Sempre a casca instalada: a pasta da versão nova some na limpeza, e quem abre por ela pula a escolha
  if (CODIGO !== RAIZ) atualizar.abrindo(CODIGO);      // conta esta abertura da versão nova; `abriu`, no fim dela, apaga a conta (`podeAbrir`)
  app.on('second-instance', (_, argv) => { const p = argv.find((a) => a.startsWith('rasante://parear')); if (p) parear(p); else if (argv.some((a) => a.startsWith('rasante://configurar'))) configurar(); else abrir(); });
  app.whenReady().then(() => {
    cfg = ler(); const meio = !!cfg.chegada.aberta && !cfg.chegada.feita; sozinho = criarSozinho(); criarCamada(); if (!PROVA) bandeja();
    if (MAC && !PROVA) { if (app.isPackaged || !process.defaultApp) app.setLoginItemSettings({ openAtLogin: true, openAsHidden: true }); const l = mac.licencas(); if (cfg.chegada.vista && !meio && (!l.microfone || !l.tela || !l.controle)) configurar('inicio'); }      // a primeira coisa que ela vê é o que falta liberar
    screen.on('display-metrics-changed', posicionar); setInterval(noTopo, 400); if (!PROVA) { setInterval(tique, 20000); setInterval(tiqueSozinho, 5000); }
    ouvir(() => {
      if (PROVA === 'painel') { configurar(); return; }      // prova: só a janela, com os dados da pasta de prova
      if (PROVA) { fs.writeFileSync(path.join(app.getPath('userData'), 'prova-porta.json'), JSON.stringify({ porta: servidor.address().port, senha: servidor.senha })); console.log('PRONTO'); }
      const nova = !PROVA && (meio || !cfg.passeio && !cfg.chegada.vista); if (nova) setTimeout(() => chegada(), 600);      // a primeira vez neste computador, ou a chegada que ficou no meio
      if (cfg.pronto) setTimeout(ligarMotor, 4000);               // o motor já fica de pé: no atalho, é só falar
      if (!nova) setTimeout(novidadesAoAbrir, 2500);
      if (!PROVA) { setTimeout(procurarAtualizacao, 45000); setInterval(procurarAtualizacao, 3 * 3600e3); }
      const p = process.argv.find((a) => a.startsWith('rasante://parear')); if (p && !PROVA) parear(p);
      if (PROVA || !nova && process.argv.some((a) => a.includes('abrir'))) { if (win.webContents.isLoading()) win.webContents.once('did-finish-load', abrir); else abrir(); }
      if (CODIGO !== RAIZ) atualizar.abriu(CODIGO);      // a versão nova chegou ao fim da abertura: a conta de `abrindo` zera
    });
  });
  app.on('window-all-closed', () => {});
  if (MAC) { app.on('activate', () => { if (cfg && !app.encerrando) configurar(); }); app.on('open-url', (e, u) => { e.preventDefault(); if (u.startsWith('rasante://parear')) { parear(u); return; } if (cfg) (u.startsWith('rasante://configurar') ? configurar : abrir)(); }); }
  app.on('before-quit', () => { app.encerrando = true; process.on('uncaughtException', () => app.exit(0)); mandar({ tipo: 'sair' }); setTimeout(() => motor && motor.kill(), 1500); setTimeout(() => app.exit(0), 4000); });      // uma janela aberta no meio da saída (o motor pedindo o microfone, o Mac reativando) segurava o programa para sempre
  app.on('will-quit', () => globalShortcut.unregisterAll());
}
