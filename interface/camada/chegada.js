// A conversa da chegada, solta por cima da tela da pessoa. A ave fala, mostra as opções na tela e a pessoa escolhe com o mouse, com o teclado (o número, as setas, Enter) ou dizendo o nome da opção. Cada parte se guarda na hora; o que fica para depois aparece em Ajustes.
let cfg = {}, tecla = '', so = location.hash.slice(1), abrirPronto; const pronto = new Promise((r) => { abrirPronto = r; }), OUVINTES = [], DESENHOS = {}, atualizar = () => {};      // os nomes que o campo do atalho espera encontrar
async function guardar(parte) { const r = await ponte.gravarConfig(parte); cfg = r.cfg; tecla = cfg.atalho; return r; }
let somem; function avisar(t) { $('aviso').textContent = t; clearTimeout(somem); somem = setTimeout(() => { $('aviso').textContent = ''; }, 4000); }
// `voz`: ele fala alto; `leitor`: há um leitor de tela ligado; `mic`: dá para escolher falando; `dela`: quando a voz dela mexeu o microfone pela última vez
const M = { voz: true, leitor: false, mic: false, pensa: false, ouve: false, lendo: false, agora: null, tela: null, ops: [], vez: 0, dela: -9999, volta: [], fim: false };
const AQUI = window.CHEGADA_AQUI || {};      // o que muda no celular: o caminho, as permissões e uma frase ou outra
const ONDE = AQUI.onde || 'em Ajustes'; const ave = new AveGuia($('ceu')), boca = new Tocador((id) => { ponte.motor({ tipo: 'tocou', id }); pintarEstado(); }, (sim) => { pintarEstado(); if (sim) mexer(); });
const mexer = () => { if (boca.falando) { ave.nivel(boca.nivel()); requestAnimationFrame(mexer); } };
const DIZ_ESTADO = { falando: 'Falando', ouvindo: 'Ouvindo você', processando: 'Um instante', aguardando: 'Esperando você' };
function pintarEstado() {
  const e = boca.falando ? 'falando' : M.pensa ? 'processando' : M.ouve || performance.now() - M.dela < 900 ? 'ouvindo' : 'aguardando', p = $('estado'), t = e === 'aguardando' && M.mic && M.ops.length ? AQUI.toque || 'Esperando você: toque, tecle ou fale' : DIZ_ESTADO[e]; ave.ser(e); p.className = 'estado-ave ' + e; if (p.lastElementChild.textContent !== t) p.lastElementChild.textContent = t;
}
setInterval(pintarEstado, 250);
const dizer = (t, o = {}) => { if (M.voz && t) ponte.motor({ tipo: 'dizer', texto: t, onde: 'painel', ...o }); }, calar = () => { boca.calar(); ponte.motor({ tipo: 'calar' }); };

// ── uma tela da conversa ──
const NUMERO = [['um', 'uma', 'primeira', 'primeiro'], ['dois', 'duas', 'segunda', 'segundo'], ['tres', 'terceira', 'terceiro'], ['quatro', 'quarta', 'quarto'], ['cinco', 'quinta', 'quinto'], ['seis', 'sexta', 'sexto'], ['sete', 'setima', 'setimo'], ['oito', 'oitava', 'oitavo'], ['nove', 'nona', 'nono']];
function cartao(o, i) {
  const b = botao('op' + (o.principal ? ' principal' : ''), null, () => escolher(o)), n = o.logo ? Object.assign(novo('img'), { src: o.logo, alt: '' }) : novo('span', 'num', i + 1); n.setAttribute('aria-hidden', 'true'); b.append(n, novo('b', '', o.nome)); if (o.diz) b.append(novo('small', '', o.diz));
  if (o.marcada != null) b.setAttribute('aria-pressed', !!o.marcada); b.disabled = !!o.presa; o.botao = b; return b;
}
function tela({ titulo, texto = '', fala, opcoes = [], corpo = [], pensa = false, calada = false }) {
  calar(); const vez = ++M.vez; if (M.mic) ponte.motor({ tipo: 'opcoes', ligar: true, nomes: opcoes.map((o) => o.nome) }); Object.assign(M, { tela: { titulo, texto, fala }, pensa, ouve: false, lendo: false, ops: opcoes }); $('titulo').textContent = titulo; $('texto').textContent = texto; $('corpo').replaceChildren(...corpo); $('opcoes').replaceChildren(...opcoes.map(cartao)); $('conversa').scrollTo(0, 0);
  setTimeout(() => { if (vez !== M.vez || $('corpo').contains(document.activeElement)) return; const f = opcoes.find((o) => o.principal && !o.presa)?.botao || opcoes.find((o) => !o.presa)?.botao || $('titulo'); M.calado = true; f.focus({ preventScroll: true }); M.calado = false; }, 30); if (!calada) narrar(); pintarEstado(); return vez;
}
const ditas = () => M.ops.map((o, i) => `${i + 1}: ${o.nome}${o.diz ? ', ' + o.diz : ''}`).join('. ');
const narrar = () => { const t = M.tela; if (t) dizer([t.fala ?? `${t.titulo} ${t.texto}`, cfg.acessivel && M.ops.length > 1 ? `As opções são: ${ditas()}. ${M.mic ? 'Diga, ou aperte o número.' : 'Aperte o número, ou ande com as setas e aperte Enter.'}` : ''].filter(Boolean).join('\n')); };
function escolher(o) { if (o.presa || M.fim) return; calar(); o.faz(); }
// o que ela disse: é uma opção? (o número, as palavras do nome, ou sim e não)
const SIM = ['sim', 'isso', 'quero', 'claro', 'pode', 'pode sim', 'beleza', 'ok', 'continuar', 'continua', 'vamos', 'bora', 'proximo', 'proxima', 'combinado'], NAO = ['nao', 'agora nao', 'depois', 'pular', 'pula', 'deixa para depois', 'mais tarde', 'nao quero'];
// «Zimini» por «Gemini»: uma palavra só, com até um terço das letras trocadas, e uma opção só parecida
const distancia = (a, b) => { let l = [...Array(b.length + 1).keys()]; for (let i = 1; i <= a.length; i++) { const n = [i]; for (let j = 1; j <= b.length; j++) n[j] = Math.min(n[j - 1] + 1, l[j] + 1, l[j - 1] + (a[i - 1] !== b[j - 1])); l = n; } return l[b.length]; };
const torta = (d) => { if (d.includes(' ') || d.length < 4) return null; const l = M.ops.filter((o) => pal(o.nome).split(' ').some((x) => x.length > 3 && distancia(d, x) <= Math.max(d.length, x.length) / 3)); return l.length === 1 ? l[0] : null; };
function qualOpcao(dito) {
  const d = pal(dito).replace(/^(?:(?:rasante|eu|queria|a|o|opcao|numero|escolho|prefiro) )+/, ''), p = new Set(d.split(' ')); if (!d) return null;
  const i = p.size <= 2 && !$('corpo').querySelector('.entrar') ? NUMERO.findIndex((n, k) => n.some((x) => p.has(x)) || p.has(String(k + 1))) : -1; if (i >= 0 && M.ops[i]) return M.ops[i]; if (SIM.includes(d)) return M.ops.find((o) => o.principal) || null; if (NAO.includes(d)) return M.ops.find((o) => o.nao) || null;
  const nota = M.ops.map((o) => { const n = new Set(pal([o.nome, o.apelidos].filter(Boolean).join(' ')).split(' ').filter((x) => x.length > 2)), meus = [...p].filter((x) => x.length > 2 && !/^(?:quero|queria|usar|usa|com|esse|essa|este|esta|para|por|favor|vou|fico|ficar|escolher|opcao|acho|que|melhor)$/.test(x) || n.has(x)), c = meus.filter((x) => n.has(x)).length; return c / Math.max(1, meus.length); }), m = Math.max(0, ...nota); return m >= .6 && nota.filter((x) => x === m).length === 1 ? M.ops[nota.indexOf(m)] : null;
}
function ouvir(dito, parece = '') {
  const d = pal(dito); if (!d || M.fim) return; M.dela = performance.now(); if (/^(?:volta|voltar)$/.test(d)) return $('voltar').click(); if (/^(?:repete|repetir|de novo|como|o que)$/.test(d)) return narrar(); if (/^(?:rasante )?(?:sair|fechar|parar|para)$/.test(d)) return $('sair').click();
  const o = qualOpcao(dito) || (d.split(' ').length <= 5 && parece ? M.ops.find((x) => x.nome === parece) || qualOpcao(parece) : null) || torta(d); if (o && !o.presa) { avisar(`Ouvi: ${o.nome}`); escolher(o); } else avisar(`Ouvi «${dito}». Diga o nome ou o número da opção.`);
}
const microfone = (sim) => { M.mic = sim; ponte.motor({ tipo: 'opcoes', ligar: sim, nomes: sim ? M.ops.map((o) => o.nome) : [] }); };

// ── o caminho ──
const guardada = () => cfg.chegada || {};
const anotar = (id, valor) => { const c = guardada(), ok = { ...c.ok }, depois = new Set(c.depois || []); if (valor) { ok[id] = valor; depois.delete(id); } else if (!ok[id]) depois.add(id); return guardar({ chegada: { ...c, ok, depois: [...depois], passo: id } }); };
let CAMINHO = AQUI.caminho || ['oi', 'voz', 'chamar', 'ia', 'fala', 'atalho', 'sozinho', 'conta', 'fim'];
function ir(id, voltando) { if (!voltando && M.agora && M.agora !== id) M.volta.push(M.agora); M.agora = id; const i = CAMINHO.indexOf(id); $('passos').replaceChildren(...CAMINHO.map((_, k) => novo('li', k <= i ? 'v' : ''))); $('passos').hidden = !!so; $('voltar').hidden = !M.volta.length || !!so; if (!so) guardar({ chegada: { ...guardada(), onde: id } }); PARTES[id](voltando); }      // `onde`: se o aplicativo sair no meio, ela volta para cá
const seguir = () => ir(so ? 'fim' : CAMINHO[CAMINHO.indexOf(M.agora) + 1] || 'fim'), depois = (id, nome = 'Agora não') => ({ nome, nao: true, faz: async () => { await anotar(id, ''); seguir(); } });
const PARTES = {
  oi() {
    const comeca = async (voz, acessivel) => { M.voz = voz; pintarSom(); await guardar({ falar: voz, acessivel }); seguir(); };
    tela({ titulo: 'Oi! Eu sou o Rasante.', texto: AQUI.oi || 'Você fala, eu olho a tela e faço: abro, clico, escrevo e procuro por você. Em dois minutos a gente deixa tudo pronto. Como você prefere?', opcoes: [{ nome: 'Ouvir você falando', apelidos: 'com voz alta falar', principal: true, diz: 'Eu falo e também escrevo na tela', faz: () => comeca(true, false) }, { nome: 'Só por escrito', apelidos: 'texto silencio', diz: 'Eu fico em silêncio', faz: () => comeca(false, false) }, { nome: 'Usar sem olhar para a tela', apelidos: 'nao enxergo cego cega acessivel', diz: 'Eu leio as opções e aviso tudo em voz alta', faz: () => comeca(true, true) }] });
  },
  async licencas() {                                             // só no Mac: ele pergunta uma vez por cada coisa
    const T = AQUI.licencas || { titulo: 'O Mac pede três licenças', texto: 'Escolha cada uma, ligue a chave do Rasante na janela que abrir e volte aqui. Eu percebo sozinho.', itens: { microfone: ['Microfone', 'para ouvir você'], tela: ['Gravação de Tela', 'para ver o que está na tela'], controle: ['Acessibilidade', 'para clicar e digitar por você'] } }, L = T.itens, era = { falta: null, vez: 0 };
    const pinta = async () => {
      const l = await ponte.licencas(); if (M.agora !== 'licencas') return; const falta = Object.keys(L).filter((k) => !l[k]); if (!falta.length) return seguir();
      if (falta.join() !== era.falta) { era.falta = falta.join(); tela({ titulo: T.titulo, texto: T.texto, calada: era.vez++ > 0, opcoes: [...Object.keys(L).map((q) => ({ nome: L[q][0], diz: l[q] ? 'Liberado' : L[q][1], marcada: !!l[q], presa: !!l[q], faz: () => ponte.pedirLicenca(q) })), depois('licencas', 'Continuar sem liberar')] }); } setTimeout(pinta, 1500);
    }; pinta();
  },
  voz() { tela({ titulo: 'Primeiro, quero conhecer a sua voz', texto: 'Eu digo uma frase e você repete, uma de cada vez, sem pressa. São seis. Assim eu obedeço a você e ignoro a TV e quem está por perto. O som não sai deste computador e não fica guardado.', opcoes: [{ nome: 'Vamos lá', apelidos: 'comecar ensinar minha voz', principal: true, faz: coleta }, depois('voz')] }); },
  chamar() {
    const p = async (sim) => { await guardar({ chamar: sim }); await anotar('chamar', sim ? 'sim' : 'não'); seguir(); };
    tela({ titulo: 'Quer me chamar pelo nome?', texto: AQUI.chamar?.texto || 'Diga «Rasante, ativar» e eu apareço. Para isso o microfone fica esperando essa frase, e só ela. O som não sai deste computador.', opcoes: [{ nome: 'Sim, quero chamar falando', principal: true, faz: () => p(true) }, { nome: AQUI.chamar?.nao || 'Não, só pelo teclado', nao: true, faz: () => p(false) }] });
  },
  async ia() {
    const E = {}; let vez = tela({ titulo: 'Quem vai pensar por mim?', texto: 'Estou olhando quais inteligências já funcionam neste computador…', pensa: true }), pintou = '', acabou = false; const L = (await ponte.listaDeProvedores()).filter((p) => !p.preparo), serve = (p) => ['pronto', 'provar'].includes(E[p.id]?.estado);
    const pinta = () => {
      if (M.agora !== 'ia' || M.vez !== vez) return; if (!acabou && !pintou && !ASSINATURAS.every((i) => E[i]) && Date.now() - chegou < 6000) return; const bons = L.filter(serve).sort((a, b) => (b.onde === 'assinatura') - (a.onde === 'assinatura')), entrar = L.filter((p) => p.onde === 'assinatura' && E[p.id]?.estado === 'entrar'),      // as assinaturas primeiro: um espera o outro por uns segundos, para a lista não ir pulando
        k = JSON.stringify([bons.map((p) => p.id), entrar.map((p) => p.id)]); if (k === pintou || !bons.length && !acabou) return; const calada = !!pintou && bons.length > 0; pintou = k;
      const usa = bons.some((p) => p.id === cfg.provedor) ? cfg.provedor : bons[0]?.id, plano = (p) => (E[p.id].plano ? `Já ligado, plano ${maiuscula(E[p.id].plano)}` : E[p.id].estado === 'pronto' ? 'Já ligado, pronto para usar' : 'Instalado aqui; eu confiro se funciona');
      const op = [...bons.slice(0, 5).map((p) => ({ nome: p.nome, logo: `logos/${p.id}.svg`, diz: plano(p), principal: p.id === usa, faz: () => usarIA(p) })), ...entrar.slice(0, 3).map((p) => ({ nome: `Entrar no ${p.nome}`, logo: `logos/${p.id}.svg`, diz: 'Precisa entrar na sua conta', faz: async () => { await ponte.entrarNaConta(p.id); avisar('Entre na sua conta na janela que abriu e volte aqui. Eu percebo sozinho.'); dizer('Entre na sua conta na janela que abriu, e volte aqui. Eu percebo sozinho.'); clearInterval(M.espia); let n = 0; M.espia = setInterval(() => (M.agora === 'ia' && n++ < 60 && !serve(p) ? ponte.motor({ tipo: 'provedores', quais: [p.id] }) : clearInterval(M.espia)), 6000); } }))];
      vez = tela(bons.length ? { titulo: 'Quem vai pensar por mim?', texto: 'Coisas simples eu faço sozinho, na hora. Para o resto eu pergunto a uma destas inteligências, que você já tem:', calada, opcoes: [...op, depois('ia', 'Decidir depois')] } : { titulo: 'Ainda não achei uma inteligência aqui', texto: 'Abrir sites, programas e rotinas já funciona sem ela. Para pedidos mais difíceis, dá para usar a assinatura do Claude, do ChatGPT ou do Google, ou uma que roda de graça neste computador.', opcoes: [...op, ...(AQUI.semAjuda ? [] : [{ nome: 'Ver como ligar', diz: 'Abre a parte Inteligência', principal: !op.length, faz: async () => { await anotar('ia', ''); sair('ia'); } }]), depois('ia', 'Decidir depois')] });
    };
    let chegou = 0; const ASSINATURAS = L.filter((p) => p.onde === 'assinatura').map((p) => p.id), espia = setInterval(() => (M.agora === 'ia' && !acabou ? chegou && pinta() : clearInterval(espia)), 500); M.ao_provedor = (r) => { chegou ||= Date.now(); E[r.id] = r; pinta(); }; const quais = L.filter((p) => p.onde !== 'chave' && p.onde !== 'aqui').map((p) => p.id), pede = async (n = 0) => { if (!await ponte.motor({ tipo: 'provedores', quais }) && n < 25 && M.agora === 'ia') setTimeout(() => pede(n + 1), 700); }; pede(); setTimeout(() => { acabou = true; pinta(); }, AQUI.espera || 14000);
  },
  fala() {
    tela({ titulo: 'E esta é a minha voz', texto: 'Olhando as vozes deste computador…', fala: '', pensa: true }); ponte.motor({ tipo: 'vozes' });
    M.ao_vozes = (v) => {
      if (M.agora !== 'fala') return; const pt = v.vozes.filter((x) => x.lingua.startsWith('pt')), de = (q, n) => pt.filter((x) => x.de === q).slice(0, n), usa = cfg.voz_dele || v.padrao, l = [...de('sistema', 2), ...de('aberta', 4), ...de('casa', 1), ...de('elevenlabs', 1)]; const minha = v.vozes.find((x) => x.id === usa); if (minha && !l.includes(minha)) l.unshift(minha); if (!l.length) l.push(...v.vozes.slice(0, 3));
      const op = l.map((x) => ({ id: x.id, nome: x.nome, diz: x.diz, marcada: x.id === usa, faz: async () => { const era = M.voz; await guardar({ voz_dele: x.id }); for (const o of op) o.botao?.setAttribute('aria-pressed', o.id === x.id); M.voz = true; dizer('Oi! Agora eu falo assim. Abri o Opera para você. Qual é o próximo passo?', { voz: x.id }); M.voz = era; } }));
      tela({ titulo: 'E esta é a minha voz', texto: l.length ? 'Escolha uma para ouvir. A que ficar marcada é a minha.' : 'Este computador não tem nenhuma voz instalada. Baixe uma, ou fico só por escrito.', opcoes: [...op, ...(v.aberta.tem ? [] : [{ nome: 'Baixar vozes mais naturais', apelidos: 'melhores', diz: `Dez vozes que rodam aqui, de graça. ${v.aberta.mb} MB`, faz: baixarVozes }]), { nome: 'Pronto, é esta', apelidos: 'ficar continuar com', principal: true, faz: perguntarFala }] });
    };
  },
  atalho() {
    const d = novo('div'); campoDeAtalho(d); tela({ titulo: 'Também dá para me abrir pelo teclado', texto: 'Este é o atalho. Para trocar, escolha o campo, aperte as teclas que quiser e confirme com Enter.', fala: `Também dá para me abrir pelo teclado. ${cfg.atalho ? `O atalho é ${TECLAS.fala(teclasDe())}. ` : ''}Para trocar, escolha o campo, aperte as teclas que quiser e confirme com Enter.`, corpo: [d], opcoes: [{ nome: 'Está bom assim', apelidos: 'continuar manter', principal: true, faz: async () => { await anotar('atalho', teclasDe().join(' + ') || 'Sem atalho'); seguir(); } }] });
  },
  sozinho() {
    const meuDia = async () => { const meus = String(cfg.rotinas || '').split('\n').filter((l) => l.trim() && pal(l.split('=')[0]) !== 'meu dia'); await guardar({ rotinas: [...meus, 'meu dia = abre o Gmail; abre a agenda'].join('\n'), agenda: { ...cfg.agenda, 'meu dia': 'uteis 08:30' } }); await anotar('sozinho', 'Meu dia, de segunda a sexta às 8h30'); avisar('Marcado: todo dia útil, às 8h30.'); seguir(); };
    tela({ titulo: 'Posso trabalhar sozinho, na hora marcada', texto: 'Na Agenda você clica num dia e escreve o que eu devo fazer. Em Fluxos, junta vários passos: abrir, ler, resumir, falar, perguntar. Quer começar com um pronto?', opcoes: [{ nome: 'Abrir meu dia às 8h30', apelidos: 'oito e meia e-mail agenda', diz: 'Todo dia útil: e-mail e agenda', principal: true, faz: meuDia }, depois('sozinho', 'Só entender por enquanto')] });
  },
  async conta(voltou) {                                                // opcional: nada do que ele faz depende disto (Castro, 19/12/2026)
    const { email } = await ponte.conta('ver'); if (M.agora !== 'conta') return; if (email) { await anotar('conta', email); if (!voltou) return seguir(); return tela({ titulo: 'Você já entrou', texto: `Esta é a sua conta: ${email}.`, fala: 'Você já entrou na sua conta.', opcoes: [{ nome: 'Continuar', principal: true, faz: seguir }] }); }
    const entra = () => tela({ titulo: 'Qual é o seu e-mail?', texto: 'Eu mando um código de 6 números para confirmar que é você.', corpo: [formEntrar({ aoDizer: (t) => dizer(t), aoEntrar: async (r) => { await anotar('conta', r.email); if (M.agora !== 'conta' || M.fim) return; tela({ titulo: r.nova ? 'Conta criada!' : 'Que bom ver você de novo!', fala: r.nova ? 'Conta criada!' : 'Que bom ver você de novo!', texto: `Você entrou como ${r.email}.`, opcoes: [{ nome: 'Continuar', principal: true, faz: seguir }] }); } })], opcoes: [depois('conta')] });
    tela({ titulo: 'Quer ter a sua conta?', texto: 'É opcional, e sem senha. Ela guarda as suas Penas e compras no seu nome, em qualquer computador. O que você fala, a memória e a agenda continuam só neste computador.', opcoes: [{ nome: 'Entrar com meu e-mail', apelidos: 'criar conta login', principal: true, faz: entra }, depois('conta')] });
  },
  async fim() {
    const c = guardada(), ok = c.ok || {}, D = { voz: 'Sua voz', ia: 'Quem pensa', fala: 'Minha voz', atalho: 'Atalho', sozinho: 'Agenda e fluxos', conta: 'Sua conta' }, quais = so && D[so] ? [so] : Object.keys(D).filter((k) => CAMINHO.includes(k)), falta = quais.filter((k) => !ok[k]), nada = falta.length === quais.length, u = novo('ul', 'resumo'); await guardar({ chegada: { ...c, feita: so ? !!c.feita : true, passo: 'fim' } });
    u.append(...quais.map((k) => { const l = novo('li', ok[k] ? 'ok' : ''), t = novo('div'), i = novo('i', '', ok[k] ? '✓' : '…'); i.setAttribute('aria-hidden', 'true'); t.append(novo('b', '', D[k]), novo('small', '', ok[k] || `Ficou para depois: está ${ONDE}`)); l.append(i, t); return l; }));
    const lista = quais.filter((k) => ok[k]).map((k) => `${D[k]}: ${k === 'conta' ? 'pronta' : ok[k]}`).join('. '), resto = falta.length && !nada; tela({ titulo: nada ? 'Tudo bem, fica para depois' : 'Pronto, estamos combinados!', texto: resto ? `O que ficou para depois está ${ONDE}, para você retomar quando quiser.` : '', fala: `${nada ? `Tudo bem, fica para depois. Está ${ONDE}.` : `Pronto, estamos combinados! ${lista}.`}${resto ? ` Ficou para depois: ${falta.map((k) => D[k]).join(', ')}. Está ${ONDE}.` : ''}`, corpo: [u], opcoes: [{ nome: 'Fazer um pedido', apelidos: 'primeiro comecar', diz: 'Eu abro e você fala', principal: true, faz: () => sair('abrir') }, { nome: 'Ver o painel', apelidos: 'ajustes', diz: AQUI.painel || 'Agenda, fluxos e ajustes', faz: () => sair('inicio') }, { nome: 'Fechar', nao: true, faz: () => sair('') }] });
  },
};

// ── quem pensa: escolher e provar ──
async function usarIA(p) {
  await guardar({ provedor: p.id }); const vez = tela({ titulo: `Conferindo o ${p.nome}`, texto: 'Mostro duas telas de mentira a ele e vejo se acerta o botão. Leva uns segundos.', pensa: true }), prova = async (n = 0) => { if (!await ponte.motor({ tipo: 'provar', id: p.id }) && n < 25 && M.vez === vez) setTimeout(() => prova(n + 1), 700); }; prova();
  M.ao_provado = async (r) => {
    if (r.id !== p.id || M.vez !== vez) return; await guardar({ provados: { ...cfg.provados, [r.id]: { ok: r.ok, s: r.s, porque: r.porque, modelo: r.modelo, em: Math.floor(Date.now() / 1000) } } });
    if (r.ok) { await anotar('ia', p.nome); tela({ titulo: `Combinado: ${p.nome}`, texto: `Ele acertou a prova em ${String(r.s).replace('.', ',')} segundos.`, opcoes: [{ nome: 'Continuar', principal: true, faz: seguir }] }); return; }
    const porque = maiuscula(r.porque || 'Ele não respondeu'); tela({ titulo: `O ${p.nome} não passou na prova`, texto: /[.!?]$/.test(porque) ? porque : porque + '.', opcoes: [{ nome: 'Escolher outra', principal: true, faz: () => PARTES.ia() }, { nome: 'Tentar de novo', faz: () => usarIA(p) }, depois('ia', 'Deixar para depois')] });
  };
}

// ── a voz dele ──
function perguntarFala() {
  const p = async (falar) => { await guardar({ falar }); await anotar('fala', falar ? 'Respondo falando' : 'Só por escrito'); if (!so) M.voz = falar || cfg.acessivel; pintarSom(); seguir(); };
  tela({ titulo: 'Quer que eu responda falando?', texto: 'Depois de cada ação eu digo o que fiz: «Abri o Opera para você. Qual é o próximo passo?». Também leio as respostas e faço as perguntas em voz alta.', opcoes: [{ nome: 'Sim, responda falando', principal: true, faz: () => p(true) }, { nome: 'Não, só escreva na tela', nao: true, faz: () => p(false) }] });
}
function baixarVozes() {
  const b = novo('div', 'progresso'), i = novo('i'), n = novo('p', 'recado-leitura', 'Começando…'); b.append(i); b.setAttribute('role', 'progressbar'); b.setAttribute('aria-label', 'Baixando as vozes'); ponte.motor({ tipo: 'baixar-voz' }); let ult = 0;
  const vez = tela({ titulo: 'Baixando as vozes', texto: 'Pode continuar enquanto isso; eu aviso quando acabar.', pensa: true, corpo: [b, n], opcoes: [{ nome: 'Continuar sem esperar', principal: true, faz: perguntarFala }, { nome: 'Parar de baixar', faz: () => { ponte.motor({ tipo: 'parar-baixa' }); PARTES.fala(); } }] });
  M.ao_baixar = (m) => {
    if (m.andou < 0) { if (M.vez === vez) { n.textContent = m.porque; dizer(m.porque); M.pensa = false; } else avisar(m.porque); return; } i.style.width = m.andou + '%'; b.setAttribute('aria-valuenow', m.andou); n.textContent = `${m.andou}%`;
    if (m.andou >= ult + 25 && m.andou < 100) { ult = m.andou - m.andou % 25; if (cfg.acessivel && M.vez === vez) dizer(`${ult} por cento.`); } if (m.andou === 100) { if (M.vez === vez) PARTES.fala(); else avisar('As vozes novas já estão aqui. Escolha na parte Voz.'); }
  };
}

// ── a coleta da voz dela ──
function coleta() {
  const F = FRASES_DA_VOZ, frase = novo('p', 'leitura', F[0]), pontos = novo('ol', 'frases-pontos'), recado = novo('p', 'recado-leitura'), feitas = new Set(); let i = 0, acabou = false; recado.setAttribute('role', 'status'); microfone(false);
  const agir = (q, k) => { calar(); ponte.motor({ tipo: 'cadastro-acao', q, i: k }); }, comeca = (o = {}) => { acabou = false; mostrarLeitura(); pinta(); ponte.motor({ tipo: 'cadastro', frases: F, falar: M.voz, ...o }); };
  const B = F.map((_, k) => { const b = botao('', k + 1, () => (acabou ? comeca({ so: [k], continuar: true }) : agir('repetir', k))), l = novo('li'); l.append(b); pontos.append(l); return b; });
  const pinta = () => B.forEach((b, k) => { b.className = feitas.has(k) ? 'feita' : k === i && !acabou ? 'vez' : ''; b.textContent = feitas.has(k) ? '✓' : k + 1; b.setAttribute('aria-label', `Frase ${k + 1} de ${F.length}${feitas.has(k) ? ', captada. Repetir' : k === i ? ', agora' : ''}`); });
  const mostrarLeitura = () => { tela({ titulo: 'Repita comigo', texto: M.voz ? 'Eu digo a frase. Quando ela ficar verde, é a sua vez.' : 'Quando a frase ficar verde, leia em voz alta.', calada: true, corpo: [frase, pontos, recado], opcoes: [{ nome: 'Repetir esta frase', apelidos: 'de novo', faz: () => agir('repetir', i) }, { nome: 'Parar um pouco', faz: () => agir('parar') }] }); M.lendo = true; };
  M.ao_cadastro = async (m) => {
    if (M.agora !== 'voz' || M.fim) return; if (Number.isInteger(m.i)) i = m.i; if (m.texto && ['dizendo', 'ouvindo'].includes(m.fase)) frase.textContent = m.texto; frase.className = 'leitura' + ({ ouvindo: ' vez', espera: ' vez', captei: ' ok', 'de-novo': ' nao' }[m.fase] || ''); M.ouve = ['ouvindo', 'espera'].includes(m.fase); M.pensa = ['conferindo', 'aprendendo'].includes(m.fase);
    if (m.fase === 'captei') feitas.add(i); if (m.fase === 'de-novo') feitas.delete(i); recado.textContent = { dizendo: 'Escute…', ouvindo: 'Agora você: leia em voz alta.', conferindo: 'Conferindo…', captei: `Captei a frase ${i + 1}.`, aprendendo: 'Aprendendo a sua voz…' }[m.fase] || m.texto || ''; pinta(); pintarEstado();
    if (m.fase === 'pronto') { acabou = true; M.ouve = false; await anotar('voz', `${F.length} frases lidas`); await guardar({ so_eu: true }); pinta(); tela({ titulo: 'Pronto: já conheço a sua voz', texto: 'A partir de agora eu obedeço a você. Ficou na dúvida com alguma frase? Toque no número dela para repetir.', calada: true, corpo: [pontos], opcoes: [{ nome: 'Continuar', principal: true, faz: seguir }, { nome: 'Ler tudo de novo', faz: () => { feitas.clear(); i = 0; comeca(); } }] }); microfone(true); }
    if (m.fase === 'parado') { tela({ titulo: 'Pausa', texto: m.texto, calada: true, corpo: [pontos], opcoes: [{ nome: 'Continuar de onde parei', principal: true, faz: () => { microfone(false); comeca({ continuar: true }); } }, depois('voz', 'Deixar para depois')] }); microfone(true); }
    if (m.fase === 'erro') { acabou = true; const semMic = /microfone/i.test(m.texto || ''); tela({ titulo: 'Não deu certo ainda', texto: m.texto, calada: true, opcoes: [{ nome: 'Tentar de novo', principal: true, faz: () => { microfone(false); comeca({ continuar: true }); } }, ...(semMic ? [{ nome: 'Abrir os ajustes do microfone', faz: () => ponte.ajustesDoMicrofone() }] : []), depois('voz', 'Deixar para depois')] }); if (!semMic) microfone(true); }
  }; comeca();
}

// ── o pé, o teclado e quem usa sem olhar ──
const pintarSom = () => { $('som').textContent = M.voz ? 'Tirar a voz' : 'Ligar a voz'; }, pararLeitura = () => { if (M.lendo) ponte.motor({ tipo: 'cadastro-acao', q: 'parar' }); M.lendo = false; };
$('som').onclick = () => { if (M.voz) calar(); M.voz = !M.voz; pintarSom(); if (M.voz) narrar(); }; $('repetir').onclick = () => { if (M.lendo) return M.ops[0].faz(); const era = M.voz; calar(); M.voz = true; narrar(); M.voz = era; }; $('voltar').onclick = () => { pararLeitura(); const v = M.volta.pop(); if (v) { calar(); microfone(true); ir(v, true); } };
function sair(para = '') { if (M.fim) return; calar(); pararLeitura(); microfone(false); if (para !== 'abrir') dizer(M.agora === 'fim' ? 'Até já.' : `Até já. O que faltou está ${ONDE}.`); M.fim = true; $('conversa').classList.add('some'); ponte.solido(false); ave.sair(); setTimeout(() => ponte.fecharChegada(para), ave.calmo.matches ? 400 : para === 'abrir' ? 900 : 1500); }
$('sair').onclick = () => sair('');
addEventListener('keydown', (e) => {
  if (e.defaultPrevented || e.target.closest?.('.teclado.ouvindo')) return; if (e.key === 'Escape') { e.preventDefault(); return sair(''); } if (e.ctrlKey || e.altKey || e.metaKey || e.target.matches?.('input')) return; if (/^[1-9]$/.test(e.key) && M.ops[e.key - 1]) { e.preventDefault(); return escolher(M.ops[e.key - 1]); }
  const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key], l = M.ops.map((o) => o.botao).filter((b) => !b.disabled); if (d && l.length) { e.preventDefault(); const i = l.indexOf(document.activeElement); l[i < 0 ? 0 : (i + d + l.length) % l.length].focus(); }
});
addEventListener('focusin', (e) => {
  if (!cfg.acessivel || M.leitor || M.calado || M.lendo) return; const b = e.target, i = M.ops.findIndex((o) => o.botao === b), t = b.getAttribute('aria-label') || [b.querySelector('b')?.textContent, b.querySelector('small')?.textContent].filter(Boolean).join(', ') || b.textContent; if (t && b.matches('button,[tabindex="0"]')) { calar(); dizer(`${i >= 0 ? `${i + 1}: ` : ''}${t}${b.getAttribute('aria-pressed') === 'true' ? ', escolhida' : ''}`); }
});
// o mouse só é dela em cima dos cartões; no resto, ele passa direto para o que a pessoa tem aberto
let solido = null, ultimo = [-9, -9]; const conferirMouse = () => { const e = document.elementFromPoint(...ultimo), s = !M.fim && !!e?.closest('.op,.dito,.entrar,#pe,.teclado,.atalho-botoes,.frases-pontos button,.leitura,.resumo,button'); if (s !== solido) { solido = s; ponte.solido(s); } };
addEventListener('mousemove', (e) => { ultimo = [e.clientX, e.clientY]; conferirMouse(); }); addEventListener('mouseleave', () => { ultimo = [-9, -9]; conferirMouse(); }); setInterval(conferirMouse, 150);
const RECEBE = {
  falar: (m) => { if (m.erro && m.som) avisar(`Usei outra voz: ${m.erro}.`); boca.tocar(m); }, calar: () => boca.calar(), nivel: (m) => { if (!boca.falando) { ave.nivel(m); if (m.volume > .22) { M.dela = performance.now(); pintarEstado(); } } }, dito: (m) => { if (m.sem_microfone) M.mic = false; else if (!M.lendo) ouvir(m.texto, m.parece); },
  cadastro: (m) => M.ao_cadastro?.(m), vozes: (m) => M.ao_vozes?.(m), 'baixando-voz': (m) => M.ao_baixar?.(m), provedor: (m) => M.ao_provedor?.(m), provado: (m) => M.ao_provado?.(m), parte: (m) => { pararLeitura(); so = PARTES[m.so] ? m.so : ''; M.volta = []; ir(so || 'oi', true); },
};
ponte.receber((m) => { for (const f of OUVINTES) f(m); RECEBE[m.tipo]?.(m); });
(async () => {
  cfg = await ponte.lerConfig(); tecla = cfg.atalho; const [l, leitor] = await Promise.all([ponte.licencas?.(), ponte.leitorDeTela()]); M.leitor = !!leitor; M.voz = !leitor; for (const i of ['titulo', 'texto']) $(i).setAttribute('aria-live', leitor ? 'assertive' : 'off'); if (l && !AQUI.caminho) CAMINHO.splice(1, 0, 'licencas'); if (await ponte.mudo?.()) M.voz = false; pintarSom(); abrirPronto(); so = PARTES[so] && so !== 'oi' ? so : '';
  const pousar = (ms) => ave.ir(innerWidth / 2, innerWidth < 600 ? Math.min(150, innerHeight * .16) : innerHeight < 760 ? 82 : 102, innerHeight < 760 && innerWidth >= 600 ? 92 : 116, ms); pousar(1500); addEventListener('resize', () => pousar(0)); const g = guardada(), meio = !so && g.aberta && !g.feita && g.onde !== 'oi' && CAMINHO.includes(g.onde) ? g.onde : ''; if (meio && !cfg.falar) { M.voz = false; pintarSom(); }
  setTimeout(() => { microfone(true); if (meio) M.volta.push('oi'); ir(so || meio || 'oi'); if (meio) avisar('Voltei. A gente continua de onde parou.'); }, ave.calmo.matches ? 0 : 900);
})();
