// Quem pensa: o botão que está em toda tela, a janela de escolher provedor, modelo, esforço e velocidade, e os provedores no pé da lateral, com quanto do limite já foi.
// Tudo o que aparece aqui vem do próprio provedor (os níveis que cada modelo aceita, se é grátis, se enxerga a tela): nada é lista nossa.
const NIVEL = { none: 'Sem pensar', minimal: 'Mínimo', low: 'Baixo', medium: 'Médio', high: 'Alto', xhigh: 'Muito alto', max: 'Máximo' };
const FUNDO = ['high', 'xhigh', 'max'], nivel = (e) => NIVEL[e] || maiuscula(e), leveDele = (p) => (['claude', 'codex', 'gemini'].includes(p.id) ? 'low' : '');      // nas assinaturas o Rasante já pede o leve: ela está olhando para a tela
const leveDe = (p) => { const ms = IA[p.id]?.modelos || []; return (ms.find((m) => /luna|mini|spark|flash/.test(m.id)) || ms.find((m) => m.padrao) || ms[0])?.id || ''; };      // sem escolha, o motor pega o mais leve do Codex: é ele que aparece marcado
const modeloDe = (p) => (cfg.modelos || {})[p.id] || (p.id === 'claude' ? cfg.modelo || 'claude-sonnet-5-5' : ['codex', 'gemini'].includes(p.id) ? leveDe(p) : '');
const fichaDe = (p, id = modeloDe(p)) => (IA[p.id]?.modelos || []).find((m) => m.id === id), porModelo = (p, id) => `${p.id}|${id}`;
const esforcoDe = (p, id = modeloDe(p)) => cfg.esforcos?.[porModelo(p, id)] || leveDele(p), rapidoDe = (p, id = modeloDe(p)) => cfg.rapidos?.[porModelo(p, id)] === true;
const nomeDe = (p, id = modeloDe(p)) => fichaDe(p, id)?.nome || (id ? nomeModelo(`${p.id}|${id}`).replace(meuNome(p.id) + ' ', '') : p.id === 'codex' ? 'O mais leve' : 'Escolha um modelo');
const serve = (p) => !['instalar', 'desligado', 'preparo'].includes(IA[p.id]?.estado), maisUsada = (r) => (r?.janelas || []).reduce((a, j) => (!a || j.usado > a.usado ? j : a), null);
const icone = (d, c) => { const s = svg('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }); if (c) s.setAttribute('class', c); s.append(svg('path', { d })); return s; };
const SETA = 'M8 10l4 4 4-4', RAIO = 'M13 3L5.500 13.500H11L10 21l8-11h-5.500z';

// o anel: quanto da janela mais cheia já foi. A cor nunca vai sozinha, o número está no rótulo e no cartão
function anel(p, tam = 22) {
  const r = IA[p.id], j = maisUsada(r), a = novo('span', 'anel' + (j ? j.usado >= 90 ? ' ruim' : j.usado >= 75 ? ' alerta' : ' bom' : '')); a.style.setProperty('--v', (j ? Math.min(100, j.usado) : 0) + '%'); a.append(logo(p.id, tam)); return a;
}
const resumoDe = (p) => { const j = maisUsada(IA[p.id]); return j ? `${100 - Math.round(j.usado)}% livre` : ''; };

// ── o botão ──
function pintarQuem() {
  const b = $('quem'), p = todosIA().find((x) => x.id === atual()); if (!p) return; const e = fichaDe(p)?.esforcos?.length || cfg.esforcos?.[porModelo(p, modeloDe(p))] ? esforcoDe(p) : '', t = novo('span', 'quem-nome', nomeDe(p));
  b.replaceChildren(logo(p.id, 20), t, ...(e ? [novo('span', 'quem-esforco', nivel(e))] : []), ...(rapidoDe(p) ? [icone(RAIO, 'raio')] : []), icone(SETA, 'seta')); b.setAttribute('aria-label', `Quem pensa: ${p.nome}, ${nomeDe(p)}${e ? ', esforço ' + nivel(e).toLowerCase() : ''}${rapidoDe(p) ? ', modo rápido' : ''}. Trocar`);
}

// ── os provedores no pé da lateral ──
function pintarIas() {
  const ps = todosIA().filter((p) => p.id === atual() || IA[p.id]?.janelas?.length || IA[p.id]?.gasto || (cfg.reservas || []).includes(p.id) || provado(p.id)?.ok && serve(p)).sort((a, b) => (b.id === atual()) - (a.id === atual())).slice(0, 5), f = document.activeElement?.closest?.('#ias button')?.dataset.p;
  $('ias').replaceChildren(...ps.map((p) => { const b = novo('button', p.id === atual() ? 'usa' : ''); b.type = 'button'; b.dataset.p = p.id; b.append(anel(p)); b.setAttribute('aria-label', [p.nome, p.id === atual() ? 'em uso' : '', resumoDe(p)].filter(Boolean).join(', ') + '. Ver modelos'); b.onclick = () => abrirEscolher(p.id, b); for (const q of ['mouseenter', 'focus']) b.addEventListener(q, () => cartao(p, b)); for (const q of ['mouseleave', 'blur']) b.addEventListener(q, () => { $('iasCartao').hidden = true; }); return b; }));
  if (f) TODOS('#ias button').find((b) => b.dataset.p === f)?.focus({ preventScroll: true });
}
function cartao(p, b) {
  const c = $('iasCartao'), r = IA[p.id], t = novo('div', 'ias-topo'); if (!$('escolher').hidden) return; t.append(logo(p.id, 22), novo('b', '', p.nome), ...(r?.plano ? [novo('span', '', `Plano ${maiuscula(r.plano)}`)] : [])); c.replaceChildren(t, novo('p', 'ias-modelo', [nomeDe(p), esforcoDe(p) && fichaDe(p)?.esforcos?.length ? `esforço ${nivel(esforcoDe(p)).toLowerCase()}` : ''].filter(Boolean).join(', ')));
  if (r?.janelas?.length) c.append(...r.janelas.map(medidor)); else c.append(novo('p', 'porque', r?.gasto?.mes != null ? `Gastou US$ ${Number(r.gasto.mes).toFixed(2).replace('.', ',')} neste mês.` : p.onde === 'aqui' ? 'Sem limite: roda no seu computador.' : r?.porque || 'O limite aparece depois da próxima resposta.')); if (r?.visto) c.append(novo('p', 'porque', vistoEm(r.visto)));
  c.hidden = false; const q = b.getBoundingClientRect(); c.style.left = Math.min(q.left, innerWidth - c.offsetWidth - 12) + 'px'; c.style.top = Math.max(12, q.top - c.offsetHeight - 10) + 'px';
}

// ── a janela de escolher ──
let vendo = '', procura = '', deOnde = null;
function abrirEscolher(id, de) {
  const j = $('escolher'); if (!j.hidden && deOnde === de && (!id || id === vendo)) return fecharEscolher(); vendo = id || atual(); procura = ''; deOnde = de || $('quem'); $('iasCartao').hidden = true; j.hidden = false; $('escolherAcha').value = ''; $('quem').setAttribute('aria-expanded', true); pintarEscolher(true);
  const q = deOnde.getBoundingClientRect(), w = j.offsetWidth, h = j.offsetHeight; j.style.left = Math.max(12, Math.min(innerWidth - w - 12, q.left > innerWidth / 2 ? q.right - w : q.left)) + 'px'; j.style.top = Math.max(12, Math.min(innerHeight - h - 12, q.top > innerHeight / 2 ? q.top - h - 10 : q.bottom + 8)) + 'px'; $('escolherAcha').focus({ preventScroll: true }); if (Date.now() - olhou > 60000) olhar();
}
function fecharEscolher(foco = true) { const j = $('escolher'); if (j.hidden) return; j.hidden = true; $('quem').setAttribute('aria-expanded', false); if (foco) deOnde?.focus?.({ preventScroll: true }); }
function pintarEscolher(levar) {
  if ($('escolher').hidden) return; const ps = todosIA().filter((p) => serve(p) && (p.id === atual() || p.onde !== 'chave' || p.id === 'openrouter' || chaves.includes(p.id) || p.meu)).sort((a, b) => (b.id === atual()) - (a.id === atual())), p = ps.find((x) => x.id === vendo) || ps[0]; if (!p) return; vendo = p.id; const r = IA[p.id], ms = r?.modelos || [], tem = modeloDe(p), usando = p.id === atual();
  $('escolherLado').replaceChildren(...ps.map((x) => { const b = novo('button'); b.type = 'button'; b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', x === p); b.title = x.nome; b.setAttribute('aria-label', [x.nome, resumoDe(x)].filter(Boolean).join(', ')); b.append(anel(x, 20)); b.onclick = () => { vendo = x.id; procura = $('escolherAcha').value = ''; pintarEscolher(true); }; return b; }), (() => { const b = botao('mais', '+', () => { fecharEscolher(false); mostrar('ia'); }, 'Ligar outro provedor'); b.title = 'Ligar outro provedor'; return b; })());
  $('escolherNome').textContent = p.nome; $('escolherPlano').textContent = [r?.plano ? `Plano ${maiuscula(r.plano)}` : '', resumoDe(p)].filter(Boolean).join(', ') || p.diz; $('escolherAcha').hidden = ms.length < 8; $('escolher').classList.toggle('curta', ms.length > 0 && ms.length < 5);
  const l = $('escolherLista'), quer = pal(procura).split(' ').filter(Boolean), cabem = ms.filter((m) => { const t = pal(`${m.nome} ${m.id} ${m.grupo || ''} ${m.gratis ? 'gratis gratuito free' : ''}`); return quer.every((q) => t.includes(q)); }), partes = []; let g = null;
  const linha = (m) => {
    const b = novo('button', 'mod'), t = novo('span', 'mod-nome', m.nome), sel = m.id === tem; b.type = 'button'; b.setAttribute('role', 'option'); b.setAttribute('aria-selected', sel); b.dataset.m = m.id; b.disabled = !!m.cego; b.append(novo('i', 'bola'), t); const dica = m.cego ? 'Não enxerga a tela' : m.diz || ''; if (dica) t.append(novo('small', '', dica));
    const fim = novo('span', 'mod-fim'); if (m.gratis) fim.append(novo('span', 'gratis', 'Gratuito')); else if (m.preco) { const s = novo('span', 'preco', m.preco); s.title = 'Por milhão de tokens: o que entra e o que sai'; fim.append(s); } if (m.rapido && !['openrouter'].includes(p.id)) { const s = novo('span', 'tem-raio'); s.title = 'Tem modo rápido'; s.append(icone(RAIO)); fim.append(s); } b.append(fim); b.onclick = () => escolherModelo(p, m.id); return b;
  };
  for (const m of cabem.slice(0, 400)) { const n = m.gratis && p.id === 'openrouter' ? 'Gratuitos' : m.grupo === 'opencode' ? '' : m.grupo || ''; if (n !== g) { g = n; if (n) partes.push(novo('p', 'mod-grupo', n)); } partes.push(linha(m)); }
  const nada = !r ? 'Perguntando ao provedor…' : ms.length ? 'Nenhum modelo com esse nome.' : r.estado === 'entrar' ? 'Falta entrar na conta.' : r.estado === 'chave' ? 'Falta a chave.' : r.porque || (p.tipo === 'acp' ? 'Perguntando ao provedor…' : 'Ele não contou os modelos.'); if (!partes.length) partes.push(novo('p', 'mod-nada', nada)); const onde = l.scrollTop; l.replaceChildren(...partes); if (levar) l.querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'center' }); else l.scrollTop = onde;
  // o pé: esforço e velocidade do modelo escolhido, e o que falta para ele servir
  const m = fichaDe(p), pe = $('escolherPe'), e = esforcoDe(p), s = $('escolherEsforco'), niveis = m?.esforcos || []; $('escolherEsforcoL').hidden = !niveis.length; s.replaceChildren(...(leveDele(p) ? [] : [new Option(m?.normal && NIVEL[m.normal] ? `O normal dele (${nivel(m.normal).toLowerCase()})` : 'O normal dele', '')]), ...niveis.map((n) => new Option(nivel(n), n))); s.value = niveis.includes(e) || !e ? e : ''; s.onchange = () => ajustar(p, { esforcos: s.value });
  const v = $('escolherRapido'); v.hidden = !m?.rapido; v.setAttribute('aria-pressed', rapidoDe(p)); v.onclick = () => ajustar(p, { rapidos: !rapidoDe(p) });
  const pv = provado(p.id), b = $('escolherFaz'), diz = r?.estado === 'chave' ? 'Com a chave dele, é só escolher.' : rapidoDe(p) && m?.rapido ? m.rapido : provando.has(p.id) ? 'Provando se ele enxerga a tela…' : FUNDO.includes(e) ? 'Pensa mais antes de agir: cada passo demora mais.' : usando && pv?.ok && pv.s ? `Acertou a tela de prova em ${String(pv.s).replace('.', ',')} s.` : usando && pv && !pv.ok && pv.porque ? pv.porque : niveis.length ? 'Esforço baixo responde mais depressa.' : '';
  $('escolherDiz').textContent = maiuscula(diz); const faz = r?.estado === 'chave' || p.onde === 'chave' && !chaves.includes(p.id) && !p.meu ? ['Colar a chave', () => { fecharEscolher(false); pedirChave(p); }] : r?.estado === 'entrar' ? ['Entrar na conta', async () => { await ponte.entrarNaConta(p.id); avisar('Termine na janela que abriu e volte aqui.'); }] : !usando && tem && m ? ['Usar', () => escolherModelo(p, tem)] : null; b.hidden = !faz; if (faz) { b.textContent = faz[0]; b.onclick = faz[1]; } pe.hidden = !niveis.length && v.hidden && b.hidden && !diz;
}
/** Um toque no modelo e ele já é quem pensa. O que ainda não foi provado se prova na hora: ver a tela é o que importa. */
async function escolherModelo(p, id) {
  if (p.onde === 'chave' && !p.meu && !chaves.includes(p.id)) { fecharEscolher(false); await guardar({ modelos: { ...cfg.modelos, [p.id]: id } }); pedirChave(p); return; } const antes = { provedor: atual(), modelo: cfg.modelo, modelos: cfg.modelos || {}, reservas: cfg.reservas || [] }, troca = p.id !== atual(), outro = modeloDe(p) !== id; if (!troca && !outro) return;
  await guardar({ provedor: p.id, modelos: { ...cfg.modelos, [p.id]: id }, ...(p.id === 'claude' ? { modelo: id } : {}), reservas: (cfg.reservas || []).filter((x) => x !== p.id) }); pintarTudo(); avisar(`Agora quem pensa é o ${p.nome}, ${nomeDe(p)}.`, async () => { await guardar(antes); pintarTudo(); }); if (!provado(p.id)?.ok || outro && !['claude', 'codex', 'gemini'].includes(p.id)) provar(p);
}
async function ajustar(p, o) { const k = porModelo(p, modeloDe(p)), parte = {}; for (const q in o) { const { [k]: _, ...resto } = cfg[q] || {}; parte[q] = o[q] && !(q === 'esforcos' && o[q] === leveDele(p)) ? { ...resto, [k]: o[q] } : resto; } if (p.id !== 'claude' && !(cfg.modelos || {})[p.id]) parte.modelos = { ...cfg.modelos, [p.id]: modeloDe(p) }; await guardar(parte); pintarTudo(); avisar(p.id === atual() ? 'Vale a partir do próximo pedido.' : 'Guardado.'); }
const pintarTudo = () => { pintarQuem(); pintarIas(); pintarEscolher(); if (aba === 'ia') pintarIA(); if (aba === 'inicio') pintarLimite(); };
$('quem').onclick = () => abrirEscolher(atual(), $('quem')); $('escolherAcha').oninput = () => { procura = $('escolherAcha').value; pintarEscolher(); };
document.addEventListener('pointerdown', (e) => { if (!$('escolher').hidden && !e.target.closest('#escolher,#quem,#ias,#aviso')) fecharEscolher(false); });
document.addEventListener('keydown', (e) => {
  if ($('escolher').hidden) return; if (e.key === 'Escape') { e.stopPropagation(); return fecharEscolher(); } if (!['ArrowDown', 'ArrowUp'].includes(e.key) || e.target.tagName === 'SELECT' || !e.target.closest('#escolher')) return; const ms = TODOS('#escolherLista .mod:not(:disabled)'), i = ms.indexOf(document.activeElement); if (!ms.length) return; e.preventDefault();
  if (e.key === 'ArrowUp' && i <= 0) return $('escolherAcha').focus(); ms[Math.min(ms.length - 1, i < 0 ? Math.max(0, ms.findIndex((m) => m.getAttribute('aria-selected') === 'true')) : i + (e.key === 'ArrowDown' ? 1 : -1))].focus();
}, true);
addEventListener('resize', () => fecharEscolher(false)); OUVINTES.push(async (m) => { if (m.tipo === 'escolheu') cfg = await ponte.lerConfig(); if (['provedor', 'limite', 'provado', 'trocou', 'escolheu'].includes(m.tipo)) setTimeout(pintarTudo); });
pronto.then(() => setTimeout(pintarTudo));
