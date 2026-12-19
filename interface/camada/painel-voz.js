// A voz dele no painel: ouvir, escolher, baixar as abertas, ligar a ElevenLabs. E o painel em voz alta, para quem usa sem olhar para a tela.
let VOZES = null, vozesEm = 0, baixando = -1, porqueParou = '', haLeitor = false;
const bocaP = new Tocador((id) => ponte.motor({ tipo: 'tocou', id }), (sim) => $('vozesLista').classList.toggle('falando', sim)), dizerP = (texto, o = {}) => ponte.motor({ tipo: 'dizer', texto, onde: 'painel', ...o }), calarP = () => { if (bocaP.falando) { bocaP.calar(); ponte.motor({ tipo: 'calar' }); } };
const EXEMPLO = 'Abri o Opera para você. Qual é o próximo passo?', DE_ONDE = { sistema: 'Deste computador', aberta: 'Abertas, rodam aqui', casa: 'Do seu servidor de voz', elevenlabs: 'ElevenLabs, gastam o seu crédito' }, PLAY = 'M8 5.5v13l10.500-6.500z';
const minhaVoz = () => (VOZES?.vozes.some((v) => v.id === cfg.voz_dele) ? cfg.voz_dele : VOZES?.padrao || '');
async function escolherVoz(v) { await guardar({ voz_dele: v.id, falar: true }); $('falar').checked = $('falarVoz').checked = true; avisar(`${v.nome} é a voz dele agora, e ele responde falando.`); for (const b of TODOS('.voz-op')) { const s = b.dataset.v === v.id; b.setAttribute('aria-checked', s); b.tabIndex = s ? 0 : -1; } calarP(); dizerP(EXEMPLO, { voz: v.id }); }
function pintarVozes() {
  if (aba === 'voz' && Date.now() - vozesEm > 60000) { vozesEm = Date.now(); ponte.motor({ tipo: 'vozes' }); } const l = $('vozesLista'), onde = document.activeElement?.dataset?.v; if (!VOZES) { $('vozesDiz').textContent = 'Olhando as vozes deste computador…'; return; } const usa = minhaVoz(), pt = VOZES.vozes.filter((v) => v.lingua.startsWith('pt') || v.id === usa), todas = pt.length ? pt : VOZES.vozes; l.replaceChildren();
  for (const [de, nome] of Object.entries(DE_ONDE)) {
    const g = todas.filter((v) => v.de === de); if (!g.length) continue; l.append(novo('h3', 'vozes-de', nome));
    for (const v of g) { const b = botao('voz-op', null, () => escolherVoz(v)), s = svg('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }), t = novo('span'); s.append(svg('path', { d: PLAY })); t.append(novo('b', '', v.nome), novo('small', '', v.diz.split(',')[0])); b.dataset.v = v.id; b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', v.id === usa); b.setAttribute('aria-label', `${v.nome}, ${v.diz}. Ouvir e escolher`); b.tabIndex = v.id === usa ? 0 : -1; b.append(s, t); l.append(b); }
  }
  if (!l.querySelector('[tabindex="0"]')) l.querySelector('.voz-op')?.setAttribute('tabindex', 0); if (onde) TODOS('.voz-op').find((b) => b.dataset.v === onde)?.focus();
  $('vozesDiz').textContent = !VOZES.vozes.length ? 'Este computador não tem nenhuma voz instalada. Baixe as abertas, aqui embaixo.' : VOZES.erros?.elevenlabs ? `ElevenLabs: ${VOZES.erros.elevenlabs}.` : ''; pintarMais();
}
function pintarMais() {
  const c = [], linha = (nome, diz, ...bs) => { const a = novo('article', 'ia'), n = novo('div', 'ia-nome'), t = novo('div'), s = novo('div', 'sim'); t.append(novo('h3', '', nome), novo('p', '', diz)); s.append(...bs); n.append(t, s); a.append(n); c.push(a); return a; }, A = VOZES.aberta;
  if (!A.tem || baixando >= 0) {
    const a = linha('Vozes mais naturais', `Dez vozes abertas (${A.nome}), de graça. Rodam neste computador, sem internet depois de baixar. ${A.mb} MB.`, baixando >= 0 ? botao('b2', 'Parar', () => ponte.motor({ tipo: 'parar-baixa' })) : botao('b2', 'Baixar', () => { baixando = 0; porqueParou = ''; ponte.motor({ tipo: 'baixar-voz' }); pintarMais(); }, 'Baixar as vozes mais naturais'));
    if (baixando >= 0) { const b = novo('div', 'barra'), i = novo('i', 'bom'); i.style.width = baixando + '%'; b.append(i); b.setAttribute('role', 'progressbar'); b.setAttribute('aria-label', 'Baixando as vozes'); b.setAttribute('aria-valuenow', baixando); a.append(b, novo('p', 'porque', `${baixando}%`)); } else if (porqueParou) a.append(novo('p', 'porque', porqueParou));
  }
  linha('ElevenLabs', 'As vozes da sua conta de lá, com a sua chave. Cada frase gasta o crédito da conta.', botao('b2', VOZES.elevenlabs ? 'Trocar a chave' : 'Colar a chave', () => pedirChave({ id: 'elevenlabs', nome: 'ElevenLabs', site: 'elevenlabs' }), 'Chave da ElevenLabs')); $('vozesMais').replaceChildren(...c);
}
$('vozesLista').addEventListener('keydown', (e) => { const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key], l = TODOS('.voz-op'), i = l.indexOf(document.activeElement); if (d && i >= 0) { e.preventDefault(); const b = l[(i + d + l.length) % l.length]; for (const x of l) x.tabIndex = x === b ? 0 : -1; b.focus(); } });
$('voz_rapidez').addEventListener('change', () => { calarP(); dizerP(EXEMPLO, { rapidez: Number($('voz_rapidez').value) }); }); $('irVoz').onclick = () => mostrar('voz'); $('chaveJanela').addEventListener('close', () => { if (daChave?.id === 'elevenlabs') { vozesEm = Date.now(); ponte.motor({ tipo: 'vozes' }); } });
DESENHOS.voz = () => { $('falarVoz').checked = !!cfg.falar; pintarVozes(); };
$('falarVoz').addEventListener('change', async () => { const sim = $('falarVoz').checked; await guardar({ falar: sim }); $('falar').checked = sim; if (sim) dizerP(EXEMPLO); else calarP(); avisar(sim ? 'Ele responde falando.' : 'Ele só escreve.'); });
OUVINTES.push((m) => {
  if (m.tipo === 'ajustado' && 'falar' in m) { cfg.falar = m.falar; $('falar').checked = $('falarVoz').checked = m.falar; }      // «liga a sua voz», dito para a ave
  if (m.tipo === 'falar') { if (m.erro) avisar(m.som ? `Usei outra voz: ${m.erro}.` : `Não consegui falar: ${m.erro}.`); bocaP.tocar(m); } else if (m.tipo === 'calar') bocaP.calar(); else if (m.tipo === 'vozes') { VOZES = m; vozesEm = Date.now(); if (aba === 'voz') pintarVozes(); }
  else if (m.tipo === 'baixando-voz') { porqueParou = m.porque; baixando = m.andou < 0 || m.andou >= 100 ? -1 : m.andou; if (m.andou >= 100) avisar('As vozes novas já estão aqui.'); if (VOZES && aba === 'voz') pintarMais(); }
});

// ── modo de voz, e o que ficou para depois na conversa com a ave ──
const FICOU = { conta: ['A sua conta', 'Entrar com o e-mail, para ter as Penas em todos os seus computadores'], voz: ['A sua voz', 'Para ele obedecer só a você'], ia: ['Quem pensa', 'A inteligência que ele usa nos pedidos difíceis'], fala: ['A voz do Rasante', 'Como ele fala com você'], atalho: ['O atalho', 'As teclas que abrem o Rasante'], sozinho: ['Agenda e fluxos', 'O que ele faz sozinho na hora marcada'], licencas: ['Licenças do Mac', 'Microfone, tela e acessibilidade'] };
function pintarPendentes() {
  $('acessivel').checked = !!cfg.acessivel; const l = (cfg.chegada?.depois || []).filter((k) => FICOU[k] && !(k === 'atalho' && cfg.atalho_provado)); $('pendentes').replaceChildren(); if (!l.length) return;
  $('pendentes').append(novo('h2', '', 'Ficou para depois'), ...l.map((k) => { const d = novo('div', 'o'), b = botao('b2', 'Retomar', () => ponte.chegada(k), `Retomar: ${FICOU[k][0]}`); d.append(novo('b', '', FICOU[k][0]), b, novo('small', '', FICOU[k][1])); return d; }));
}
const ajustesDeAntes = DESENHOS.ajustes; DESENHOS.ajustes = () => { ajustesDeAntes?.(); pintarPendentes(); };
$('acessivel').onchange = async () => { const sim = $('acessivel').checked; await guardar({ acessivel: sim, ...(sim ? { falar: true } : {}) }); $('falar').checked = cfg.falar; avisar(sim ? 'Pronto. Agora eu falo tudo em voz alta.' : 'Salvo'); if (sim && !haLeitor) dizerP('Pronto. Agora eu falo tudo em voz alta. Use a tecla Tab para andar pelos botões.'); };
$('falar').addEventListener('change', () => { $('falarVoz').checked = $('falar').checked; if ($('falar').checked) dizerP(EXEMPLO); });

// ── o painel em voz alta: o nome do controle em que ela parou, o estado dele e os avisos. Com um leitor de tela ligado, quem fala é ele ──
ponte.leitorDeTela?.().then((s) => { haLeitor = !!s; }); const falaSo = () => cfg.acessivel && !haLeitor && document.hasFocus();
function nomeFalado(e) {
  const rotulo = e.getAttribute('aria-label') || document.querySelector(`label[for="${e.id}"]`)?.textContent || e.closest('label')?.firstChild?.textContent || e.placeholder || e.textContent, t = e.type, r = e.getAttribute('role');
  const estado = t === 'checkbox' ? (e.checked ? 'ligado' : 'desligado') : r === 'tab' ? (e.getAttribute('aria-selected') === 'true' ? 'parte aberta' : 'parte') : r === 'radio' ? (e.getAttribute('aria-checked') === 'true' ? 'escolhida' : '') : e.tagName === 'SELECT' ? e.selectedOptions[0]?.textContent : t === 'range' ? `${String(e.value).replace('.', ',')}` : /^(?:text|search|password|time|date)$/.test(t) ? `campo de escrever${t !== 'password' && e.value ? ', ' + e.value : ''}` : e.getAttribute('aria-pressed') === 'true' ? 'escolhido' : e.disabled ? 'indisponível' : '';
  return [String(rotulo || '').replace(/\s+/g, ' ').trim().slice(0, 160), estado].filter(Boolean).join(', ');
}
let falaEm; const lerFoco = (e) => { if (!falaSo() || !(e instanceof HTMLElement) || !e.matches('button,input,select,textarea,summary,a,[tabindex]')) return; clearTimeout(falaEm); falaEm = setTimeout(() => { const t = nomeFalado(e); if (t) { calarP(); dizerP(t); } }, 90); };
addEventListener('focusin', (e) => lerFoco(e.target)); addEventListener('change', (e) => { if (/^(?:checkbox|range|select-one)$/.test(e.target.type) && e.target.id !== 'acessivel' && e.target.id !== 'voz_rapidez') lerFoco(e.target); });
new MutationObserver((l) => { if (!falaSo()) return; const a = l.map((x) => (x.target.nodeType === 1 ? x.target : x.target.parentElement)?.closest('[role=alert],#aviso')).find((x) => x?.textContent.trim()); if (a) { clearTimeout(falaEm); dizerP(a.querySelector('span')?.textContent || a.textContent); } }).observe(document.body, { subtree: true, childList: true, characterData: true });
