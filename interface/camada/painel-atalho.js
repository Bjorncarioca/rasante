// O atalho que abre o Rasante: clica, aperta, vê cada tecla na hora, Enter guarda, Esc cancela. Depois de guardado, ela aperta e vê que funciona. O mesmo campo serve em Ajustes e na chegada.
const MAC_AQUI = /Mac/.test(navigator.platform), CAMPOS_DE_ATALHO = new Set(), capas = (nomes) => nomes.flatMap((n, i) => [...(i ? [novo('i', 'mais', '+')] : []), novo('kbd', '', n)]);
const teclasDe = (a = cfg.atalho) => TECLAS.mostra(a, cfg.atalho_ver, MAC_AQUI), comoAbrir = () => (cfg.atalho ? `Aperte ${teclasDe().join(' + ')}` : 'Toque na ave perto do relógio');
function campoDeAtalho(onde) {
  const campo = novo('div', 'teclado'), capa = novo('span', 'teclas'), diz = novo('p', 'atalho-diz'), botoes = novo('div', 'atalho-botoes'), mudar = botao('b2', 'Mudar', () => capturar()), tira = botao('t', 'Tirar', tirarAtalho), F = { vez: 'parado', quer: null, sabe: null, testa: '' };
  campo.tabIndex = 0; campo.setAttribute('role', 'button'); diz.setAttribute('role', 'status'); botoes.append(mudar, tira); campo.append(capa); onde.replaceChildren(campo, botoes, diz); onde.classList.add('atalho-campo');
  const falar = (t, tom = '') => { diz.textContent = t; diz.className = 'atalho-diz ' + tom; };
  function pintarCampo() {
    const n = F.vez === 'ouvindo' ? (F.quer ? F.quer.nomes : F.seguras || []) : teclasDe(); campo.classList.toggle('ouvindo', F.vez === 'ouvindo'); capa.replaceChildren(...(n.length ? capas(n) : [novo('span', 'convite-tecla', F.vez === 'ouvindo' ? 'Aperte as teclas…' : 'Nenhum atalho')]), ...(F.vez === 'ouvindo' && n.length && !F.quer ? [novo('i', 'mais', '+ …')] : []));
    campo.setAttribute('role', F.vez === 'ouvindo' ? 'application' : 'button'); campo.setAttribute('aria-label', F.vez === 'ouvindo' ? 'Capturando o atalho. Aperte as teclas; Enter guarda, Esc cancela' : cfg.atalho ? `Atalho que abre o Rasante: ${TECLAS.fala(teclasDe())}. Enter para mudar` : 'Sem atalho. Enter para escolher um'); tira.hidden = !cfg.atalho || F.vez === 'ouvindo'; mudar.textContent = F.vez === 'ouvindo' ? 'Cancelar' : cfg.atalho ? 'Mudar' : 'Escolher';
  }
  async function capturar() {
    if (F.vez === 'ouvindo') return parar('Cancelado. Ficou como estava.'); for (const o of CAMPOS_DE_ATALHO) if (o !== F && o.vez === 'ouvindo') o.parar();
    Object.assign(F, { vez: 'ouvindo', quer: null, seguras: [], testa: '', certeza: '' }); await ponte.atalhoCaptura(true); pintarCampo(); falar('Aperte a tecla ou a combinação. Enter guarda, Esc cancela.'); campo.focus();
  }
  async function parar(texto = '', tom = '') { if (F.vez !== 'ouvindo') return; F.vez = 'parado'; F.quer = null; pintarCampo(); falar(texto, tom); await ponte.atalhoCaptura(false); }
  async function guardarAtalho() {
    const q = F.quer; if (!q) return falar('Aperte primeiro a tecla que você quer. Esc cancela.'); if (q.nivel === 'nao') return falar(q.texto, 'ruim'); if (q.livre === false) return falar('Outro programa já usa essas teclas. Escolha outras.', 'ruim');
    if (q.nivel === 'cuidado' && F.certeza !== q.a) { F.certeza = q.a; return falar(`${q.texto} Enter de novo para usar mesmo assim.`, 'alerta'); }
    F.vez = 'parado'; const r = await ponte.gravarConfig({ atalho: q.a, atalho_ver: { de: q.a, nome: q.nomes.at(-1) } }); cfg = r.cfg; tecla = cfg.atalho; await ponte.atalhoCaptura(false); F.quer = null; F.testa = r.ok ? q.a : ''; for (const o of CAMPOS_DE_ATALHO) o.pintar();
    falar(r.ok ? `Guardado. Aperte ${teclasDe().join(' + ')} agora, para conferir.` : 'Outro programa já usa essas teclas. Ficou o atalho de antes.', r.ok ? 'bom' : 'ruim'); campo.focus(); atualizar();
  }
  async function tirarAtalho() {
    const antes = { atalho: cfg.atalho, atalho_ver: cfg.atalho_ver || {} }; await guardar({ atalho: '', atalho_ver: {} }); for (const o of CAMPOS_DE_ATALHO) o.pintar(); falar(cfg.chamar ? 'Sem atalho. Ele abre pela voz e pela ave perto do relógio.' : 'Sem atalho. Ele abre pela ave perto do relógio.'); campo.focus(); atualizar();
    avisar('Tirei o atalho.', async () => { await guardar(antes); for (const o of CAMPOS_DE_ATALHO) o.pintar(); falar('O atalho voltou.'); atualizar(); });
  }
  campo.addEventListener('click', () => F.vez === 'ouvindo' || capturar());
  campo.addEventListener('keydown', async (e) => {
    if (F.vez !== 'ouvindo') { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); capturar(); } return; }
    const d = TECLAS.daTecla(e, MAC_AQUI), limpa = !d.mods.length; if (limpa && d.tecla === 'Tab' || d.tecla === 'Tab' && d.mods.join() === 'Shift') { parar('Cancelado. Ficou como estava.'); return; }      // ninguém fica preso aqui dentro
    e.preventDefault(); e.stopPropagation(); if (e.repeat) return;
    if (limpa && d.tecla === 'Escape') return parar('Cancelado. Ficou como estava.'); if (limpa && d.tecla === 'Return') return guardarAtalho();
    if (!d.tecla) { F.quer = null; F.seguras = d.mods.map((m) => TECLAS.mostra(m, null, MAC_AQUI)[0]); pintarCampo(); if (!d.mods.length) falar('Essa tecla não serve de atalho. Tente outra.', 'alerta'); return; }
    const a = TECLAS.junta(d), nomes = [...d.mods.map((m) => TECLAS.mostra(m, null, MAC_AQUI)[0]), d.nome], v = TECLAS.avaliar(a, nomes, MAC_AQUI); F.quer = { a, nomes, ...v }; F.certeza = ''; pintarCampo();
    if (v.nivel === 'nao') return falar(v.texto, 'ruim'); const r = a === cfg.atalho ? { livre: true } : await ponte.atalhoConferir(a); if (F.quer?.a !== a) return; F.quer.livre = r.livre;
    falar(!r.livre ? `${nomes.join(' + ')} já é de outro programa. Aperte outras teclas.` : v.nivel === 'cuidado' ? `${v.texto} Enter guarda mesmo assim, ou aperte outras.` : `${nomes.join(' + ')} está livre. Enter guarda, Esc cancela.`, !r.livre ? 'ruim' : v.nivel === 'cuidado' ? 'alerta' : 'bom'); if (v.nivel === 'cuidado' && r.livre) F.certeza = a;
  });
  campo.addEventListener('keyup', () => { if (F.vez === 'ouvindo' && !F.quer && F.seguras?.length) { F.seguras = []; pintarCampo(); falar('Junte mais uma tecla: só essas não abrem nada. Esc cancela.', 'alerta'); } });
  campo.addEventListener('blur', () => F.vez === 'ouvindo' && parar('Cancelado. Ficou como estava.')); mudar.addEventListener('pointerdown', (e) => e.preventDefault());      // o botão «Cancelar» não pode tirar o foco antes do clique
  Object.assign(F, { parar, pintar: pintarCampo, abriu: (a) => { if (F.testa && F.testa === a) { F.testa = ''; falar(`Funciona: ${teclasDe().join(' + ')} abriu o Rasante.`, 'bom'); ponte.gravarConfig({ atalho_provado: a }).then((r) => { cfg = r.cfg; }); } } }); CAMPOS_DE_ATALHO.add(F); pintarCampo();
  if (cfg.atalho) falar(cfg.atalho_provado === cfg.atalho ? 'Clique no campo para trocar. Este já foi conferido.' : 'Clique no campo e aperte as teclas que você quer usar.'); else falar('Clique no campo e aperte as teclas que você quer usar.'); return F;
}
pronto.then(() => $('atalhoCampo') && campoDeAtalho($('atalhoCampo'))); OUVINTES.push((m) => { if (m.tipo === 'atalho-abriu') for (const f of CAMPOS_DE_ATALHO) f.abriu(m.atalho); });
DESENHOS.ajustes = () => { for (const f of CAMPOS_DE_ATALHO) if (f.vez !== 'ouvindo') f.pintar(); };
