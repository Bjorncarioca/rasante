// A mesma conversa da chegada do computador, no celular: aqui ela encontra as mesmas funções, feitas com o que o Android tem (a voz do aparelho, o ouvido do Rasante, as permissões). Quem conduz a leitura das frases é este arquivo; o Java só fala, ouve e grava.
(() => {
  const A = window.Android, ouvintes = [], manda = (m) => { for (const f of ouvintes) f(m); }; let cfg = JSON.parse(A.config()), fala = 0, lendo = null; const tocou = new Map(), sabe = {};      // `sabe`: quem o servidor já contou que está ligado; a pergunta sai logo na primeira tela, porque ele leva uns segundos
  window.receba = (m) => { if (m.tipo === 'gravou' || m.tipo === 'aprendeu') { lendo?.chegou(m); return; } if (m.tipo === 'provedor') sabe[m.id] = m; manda(m); };
  window.CHEGADA_AQUI = {
    caminho: ['oi', 'licencas', 'voz', 'chamar', 'ia', 'fala', 'fim'], toque: 'Esperando você: toque ou fale', espera: 45000, onde: 'no painel do Rasante', painel: 'Permissões e ajustes', semAjuda: true,
    licencas: { titulo: 'O celular pede algumas permissões', texto: 'Toque em cada uma. Se abrir outra tela, libere e volte: eu percebo sozinho.', itens: { conta: ['Conta', 'Entre no Admin Galdur e toque em «Parear este aparelho»'], microfone: ['Microfone', 'Para ouvir você'], tela: ['Acesso à tela', 'Para ver e tocar por você. Só fica ligado com o Rasante aberto'], bateria: ['Não dormir', 'Para o «Rasante, ativar» continuar valendo'], atualizar: ['Atualizar sozinho', 'As versões novas entram sem você fazer nada'] } },
    oi: 'Você fala, eu olho a tela e faço: abro, toco, escrevo e procuro por você. Em dois minutos a gente deixa tudo pronto. Como você prefere?',
    chamar: { texto: 'Diga «Rasante, ativar» e eu apareço. O microfone fica esperando essa frase, e só ela. O ponto verde do microfone fica aceso, e o som não sai do celular.', nao: 'Não, só pelo toque' },
  };
  const espera = (ms) => new Promise((r) => setTimeout(r, ms)), dizer = (texto, voz = '') => { const id = ++fala; A.dizer(id, String(texto), String(voz)); return id; }, ouviuTudo = (id) => new Promise((r) => { tocou.set(id, r); setTimeout(r, 20000); });
  // ── a leitura guiada: a ave diz, ela repete, confere, confirma e passa à próxima ──
  const CAPTEI = ['Captei.', 'Muito bem.', 'Ótimo.', 'Essa ficou boa.', 'Perfeito.'];
  async function coleta(m) {
    const F = m.frases, total = F.length, e = (o) => manda({ tipo: 'cadastro', total, ...o }), feitas = m.continuar ? coleta.feitas || new Set() : new Set(), so = m.so || []; coleta.feitas = feitas; if (!m.continuar) A.esquecerLeitura(); let i = so.length ? so[0] : [...F.keys()].find((k) => !feitas.has(k)) ?? 0, acao = null, acorda = null, dizF = true, calada = 0;
    const eu = lendo = { acao: (q, k) => { acao = { q, k }; acorda?.(null); A.pararDeGravar(); A.calar(); for (const r of tocou.values()) r(); }, chegou: (x) => acorda?.(x) }, falar = async (t) => { if (m.falar) { await ouviuTudo(dizer(t)); await espera(260); } };
    while (lendo === eu) {
      if (i >= total || so.length && feitas.has(so[0]) && calada < 0) { const falta = [...F.keys()].find((k) => !feitas.has(k)); if (falta != null) { i = falta; calada = 0; continue; } e({ fase: 'aprendendo', i: total }); const r = await new Promise((ok) => { acorda = ok; A.aprender(total); }); lendo = null; e({ fase: r?.nao ? 'erro' : 'pronto', i: total, texto: r?.nao || '' }); falar(r?.nao || 'Pronto: aprendi a sua voz.'); return; }
      acao = null; if (dizF) { e({ fase: 'dizendo', i, texto: F[i] }); await falar(F[i]); } let r = null;
      if (!acao) { e({ fase: 'ouvindo', i, texto: F[i] }); r = await new Promise((ok) => { acorda = ok; A.gravar(i); }); acorda = null; }
      if (acao) { if (acao.q === 'parar') { lendo = null; e({ fase: 'parado', i, texto: 'Parei. O que você já leu está guardado.' }); return; } i = Number.isInteger(acao.k) ? acao.k : i; feitas.delete(i); dizF = true; continue; }
      if (!r || r.erro) { lendo = null; const t = 'Não consegui ligar o microfone. Veja se ele está liberado para o Rasante.'; e({ fase: 'erro', texto: t }); falar(t); return; }
      if (r.calada) { if (++calada > 3) { lendo = null; const t = 'Parei de ouvir. Quando quiser, continue de onde parou.'; e({ fase: 'parado', i, texto: t }); falar(t); return; } const t = 'Estou ouvindo. Leia quando quiser.'; e({ fase: 'espera', i, texto: t }); await falar(t); dizF = false; continue; }
      e({ fase: 'conferindo', i }); const porque = r.s < 1.2 ? 'Ouvi pouco. Leia a frase inteira, sem pressa.' : r.baixo ? 'Sua voz chegou baixinha. Chegue mais perto do celular.' : ''; if (porque) { e({ fase: 'de-novo', i, texto: porque }); await falar(porque); dizF = false; continue; }
      feitas.add(i); calada = 0; dizF = true; e({ fase: 'captei', i }); await falar(CAPTEI[i % CAPTEI.length]); if (so.length) { i = total; continue; } i = [...F.keys()].find((k) => k > i && !feitas.has(k)) ?? total;
    }
  }
  const MOTOR = {
    dizer: (m) => dizer(m.texto, m.voz), calar: () => A.calar(), tocou: (m) => { tocou.get(m.id)?.(); tocou.delete(m.id); A.tocou(m.id); }, opcoes: (m) => A.opcoes(!!m.ligar, JSON.stringify(m.nomes || [])), vozes: () => A.vozes(), provedores: () => { for (const m of Object.values(sabe)) manda(m); if (!Object.keys(sabe).length) A.ia(''); }, provar: (m) => A.ia(String(m.id)),
    cadastro: (m) => { coleta(m); }, 'cadastro-acao': (m) => lendo?.acao(m.q, m.i),
  };
  if (JSON.parse(A.licencas()).conta) A.ia('');
  window.ponte = {
    receber: (f) => ouvintes.push(f), lerConfig: async () => cfg, gravarConfig: async (c) => { cfg = { ...cfg, ...JSON.parse(JSON.stringify(c)) }; A.guardar(JSON.stringify(c)); return { ok: true, cfg }; }, motor: async (m) => { MOTOR[m.tipo]?.(m); return true; },
    listaDeProvedores: async () => JSON.parse(A.provedores()), entrarNaConta: async () => false, licencas: async () => JSON.parse(A.licencas()), pedirLicenca: async (q) => A.pedirLicenca(q), leitorDeTela: async () => A.leitor(), mudo: async () => A.mudo(), ajustesDoMicrofone: async () => A.pedirLicenca('ajustes'), atalhoCaptura: async () => true, atalhoConferir: async () => ({ livre: true }), solido: () => {}, fecharChegada: async (para) => A.fechar(String(para || '')),
  };
})();
