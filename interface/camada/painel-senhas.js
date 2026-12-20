// A aba «Senhas»: um cartão por conta, com o logo do site, o login e a senha em pontinhos. O cofre é do motor; aqui chega tudo, menos a senha, que só vem quando ela toca no olhinho (Castro, 19/12/2026).
const SITE_BONITO = { 'acesso.gov.br': 'gov.br', 'google.com': 'Google', 'accounts.google.com': 'Google', 'live.com': 'Microsoft', 'login.live.com': 'Microsoft', 'facebook.com': 'Facebook', 'instagram.com': 'Instagram', 'github.com': 'GitHub', 'linkedin.com': 'LinkedIn', 'netflix.com': 'Netflix', 'programa whatsapp': 'WhatsApp', 'programa chatgpt': 'ChatGPT' };
const LOGO_DAQUI = { Google: 'logos/google.svg' }, VE_S = 20;      // por quantos segundos a senha fica à vista
let contasS = null, iconesS = {}, confereS = true, editaS = null, aVista = null, tirandoS = null;
const lugarS = (c) => c.lugar.replace(/^programa /, ''), apelidoS = (l) => { const s = valendo('sites').find((x) => x.url.replace(/^https?:\/\/(?:www\.)?/, '').split(/[/?#]/)[0] === l); return s && maiuscula(s.nome); };      // o nome que ela já dá a este site
const nomeS = (c) => SITE_BONITO[c.lugar] || apelidoS(c.lugar) || (c.lugar.startsWith('programa ') ? maiuscula(lugarS(c)) : lugarS(c)), rotuloS = (c) => `${nomeS(c)}${c.login ? `, ${c.login}` : ''}`, mesmaS = (a, b) => a && b && a.lugar === b.lugar && a.login === b.login;
const quandoS = (t) => { const d = Math.round((new Date().setHours(12, 0, 0, 0) - new Date(t * 1000).setHours(12, 0, 0, 0)) / 864e5); return d <= 0 ? 'hoje' : d === 1 ? 'ontem' : d < 30 ? `há ${d} dias` : `em ${new Date(t * 1000).toLocaleDateString('pt-BR')}`; };
const desenhoS = (id) => { const s = svg('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }), u = svg('use', { href: `#i-${id}` }); s.append(u); return s; };
const iconeS = (id, dica, f, c = '') => { const b = botao(`ic ${c}`, '', f, dica); b.title = dica; b.append(desenhoS(id)); return b; };
async function cofreS(faz, x) { const r = (ponte.senhas && await ponte.senhas(faz, x)) || { erro: 'Este painel não abre o cofre.' }; if (Array.isArray(r.contas)) contasS = r.contas; if (r.icones) Object.assign(iconesS, r.icones); return r; }
function esconderS() { if (!aVista) return; clearTimeout(aVista.some); aVista = null; ponte.senhas('esconder'); if (aba === 'senhas') pintarSenhas(); }

// logo quase todo branco (o do GitHub no navegador escuro) some num fundo branco
function claroS(i) {
  const c = document.createElement('canvas'), x = c.getContext('2d', { willReadFrequently: true }); c.width = c.height = 24; let l = 0, n = 0;
  try { x.drawImage(i, 0, 0, 24, 24); const d = x.getImageData(0, 0, 24, 24).data; for (let k = 0; k < d.length; k += 4) if (d[k + 3] > 60) { l += (d[k] * .3 + d[k + 1] * .59 + d[k + 2] * .11); n++; } } catch { return false; } return n > 0 && l / n > 215;
}
// o rosto da conta: o logo que o navegador dela já conhece; sem ele, a inicial numa cor que é sempre a mesma para aquele site
function rostoS(c) {
  const r = novo('span', 'rosto'), src = LOGO_DAQUI[nomeS(c)] || iconesS[c.lugar], cor = [...c.lugar].reduce((h, x) => (h * 31 + x.charCodeAt(0)) % 360, 7); r.setAttribute('aria-hidden', 'true');
  if (src) { const i = novo('img'); i.alt = ''; i.onload = () => r.classList.toggle('escuro', claroS(i)); i.src = src; r.append(i); } else { r.classList.add('letra'); r.style.setProperty('--h', cor); r.textContent = nomeS(c).charAt(0).toUpperCase(); } return r;
}
function cartaoS(c) {
  const d = novo('article', 'conta'), cima = novo('div', 'cima'), quem = novo('div', 'quem-e'), mexe = novo('div', 'mexe'), vendo = mesmaS(aVista?.c, c); d.setAttribute('aria-label', rotuloS(c));
  quem.append(novo('h3', '', nomeS(c)), novo('p', c.login ? '' : 'falta', c.login || 'Sem login anotado')); mexe.append(iconeS('mudar', `Mudar ${rotuloS(c)}`, () => abrirS(c)), iconeS('lixo', `Tirar ${rotuloS(c)}`, () => { tirandoS = c; pintarSenhas(); $('listaSenhas').querySelector('.certeza .b')?.focus(); })); cima.append(rostoS(c), quem, mexe);
  const campo = novo('div', vendo ? 'segredo vendo' : 'segredo'), texto = novo('code', '', vendo ? aVista.senha : '••••••••••••'); texto.setAttribute('aria-hidden', 'true');      // escondida do leitor da tela: é por ele que a IA lê os botões
  const copia = iconeS('copiar', `Copiar a senha de ${rotuloS(c)}`, async () => { const r = await cofreS('copiar', c); if (r.erro) { avisar(r.erro); return; } copia.classList.add('feito'); copia.replaceChildren(desenhoS('certo')); setTimeout(() => { copia.classList.remove('feito'); copia.replaceChildren(desenhoS('copiar')); }, 2000); avisar('Copiada. Em 45 segundos eu a tiro da área de transferência.'); });
  campo.append(texto, vendo ? iconeS('olho-fechado', 'Esconder a senha', esconderS, 'olho') : iconeS('olho', `Mostrar a senha de ${rotuloS(c)}`, async () => {
    esconderS(); const r = await cofreS('ver', c); if (r.erro) { avisar(r.erro); return; } aVista = { c, senha: r.senha, ate: Date.now() + VE_S * 1000, some: setTimeout(esconderS, VE_S * 1000) }; pintarSenhas(); $('listaSenhas').querySelector('.vendo .olho')?.focus({ preventScroll: true });
  }, 'olho'), copia);
  if (vendo) { const t = novo('i', 'tempo'); t.style.animationDuration = `${VE_S}s`; t.style.animationDelay = `${(aVista.ate - Date.now()) / 1000 - VE_S}s`; campo.append(t); }
  quem.firstChild.title = lugarS(c); d.append(cima, campo, novo('small', 'uso', c.usada ? `Usada ${quandoS(c.usada)}` : c.desde ? `Guardada ${quandoS(c.desde)}` : 'Ainda não usada'));
  if (mesmaS(tirandoS, c)) {      // apagada, a senha não volta: pergunta uma vez, no próprio cartão
    const q = novo('div', 'certeza'), larga = () => { tirandoS = null; pintarSenhas(); }, b = novo('div', 'sim'); b.append(botao('b', 'Tirar', async () => { tirandoS = null; const r = await cofreS('tirar', c); avisar(r.erro || `Esqueci a senha de ${rotuloS(c)}.`); pintarSenhas(); }), botao('b2', 'Deixar', larga)); q.append(novo('p', '', c.login ? `Tirar ${c.login}?` : `Tirar a conta do ${nomeS(c)}?`), novo('span', '', `${c.login ? `${nomeS(c)}. ` : ''}Depois de tirada, a senha não volta.`), b); q.onkeydown = (e) => { if (e.key === 'Escape') larga(); }; d.append(q);
  }
  return d;
}
function vazioS(busca) {
  const v = novo('div', 'nada'); if (busca) { v.append(novo('p', '', 'Nenhuma conta com esse nome.')); return v; }
  const c = novo('span', 'chave'); c.append(desenhoS('senhas')); v.append(c, novo('h3', '', 'Nenhuma senha ainda'), novo('p', '', 'Guarde uma aqui. Ou peça «entra na minha conta» e, quando ele pedir a senha, termine com «e guarda».'), botao('b', 'Guardar a primeira', () => abrirS())); return v;
}
function pintarSenhas() {
  const l = $('listaSenhas'), busca = pal($('achaSenha').value); if (!contasS) { l.replaceChildren(...Array.from({ length: 4 }, () => novo('div', 'conta espera'))); return; }
  const v = contasS.filter((c) => !busca || pal(`${nomeS(c)} ${c.lugar} ${c.login}`).includes(busca)).sort((a, b) => nomeS(a).localeCompare(nomeS(b), 'pt-BR') || a.login.localeCompare(b.login)), n = contasS.length;
  $('senhasBarra').hidden = !n; $('senhasSoma').textContent = `${plural(n, 'conta trancada', 'contas trancadas')} neste computador`; $('novaSenha').hidden = !n; $('senhasSemPin').hidden = confereS || !n; l.classList.toggle('sem', !v.length); l.replaceChildren(...(v.length ? v.map(cartaoS) : [vazioS(busca)]));
}
async function carregarS() { const r = await cofreS('lista'); if (r.erro) { contasS = contasS || []; pintarSenhas(); avisar(r.erro); return; } confereS = r.confere !== false; pintarSenhas(); }

// guardar uma nova, ou mudar a que já está
let tapaS = null; const olhoDoCampo = (ver) => { clearInterval(tapaS); if (ver) tapaS = setInterval(() => ponte.senhas?.('tapar'), 15000); const b = $('senhaOlho'); $('senhaValor').type = ver ? 'text' : 'password'; b.setAttribute('aria-pressed', ver); b.setAttribute('aria-label', ver ? 'Esconder a senha' : 'Mostrar a senha que estou digitando'); b.replaceChildren(desenhoS(ver ? 'olho-fechado' : 'olho')); ponte.senhas?.(ver ? 'tapar' : 'esconder'); };
function abrirS(c) {
  esconderS(); editaS = c || null; $('senhaTitulo').textContent = c ? 'Mudar a conta' : 'Guardar uma senha'; $('senhaOnde').value = c ? lugarS(c) : ''; $('senhaLogin').value = c?.login || ''; $('senhaValor').value = ''; $('senhaValor').placeholder = c ? 'Em branco, fica a mesma' : ''; $('senhaErro').textContent = ''; olhoDoCampo(false);
  $('senhaLugares').replaceChildren(...[...new Set(['Gmail', 'Instagram', 'Facebook', 'LinkedIn', 'GitHub', ...valendo('sites').map((s) => s.url.replace(/^https?:\/\/(?:www\.)?/, '').split(/[/?#]/)[0])])].map((n) => new Option(n))); $('senhaJanela').showModal(); $(c ? 'senhaLogin' : 'senhaOnde').focus();
}
$('senhaOlho').onclick = () => { olhoDoCampo($('senhaValor').type === 'password'); $('senhaValor').focus(); };
$('senhaGuardar').onclick = async () => {
  const onde = $('senhaOnde').value.trim(), login = $('senhaLogin').value.trim(), senha = $('senhaValor').value, e = $('senhaErro'); if (!onde) { e.textContent = 'Diga de que site ou programa ela é.'; return $('senhaOnde').focus(); } if (!senha && !editaS) { e.textContent = 'Falta a senha.'; return $('senhaValor').focus(); }
  const r = await cofreS('guardar', { onde: editaS && onde === lugarS(editaS) ? editaS.lugar : onde, login, senha, ...(editaS ? { lugar: editaS.lugar, era: editaS.login } : {}) }); if (r.erro) { e.textContent = r.erro; return; }
  $('senhaValor').value = ''; $('senhaJanela').close(); avisar(r.lugar?.startsWith('programa ') ? `Guardada para o programa ${onde}. É um site? Então escreva o endereço dele, como exemplo.com.br.` : `Guardada. Diga «entra na minha conta do ${onde}».`); pintarSenhas();
};
$('senhaJanela').addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target.matches('input')) { e.preventDefault(); $('senhaGuardar').click(); } }); $('senhaJanela').addEventListener('close', () => { $('senhaValor').value = ''; olhoDoCampo(false); });
$('novaSenha').onclick = () => abrirS(); $('achaSenha').oninput = pintarSenhas; addEventListener('blur', esconderS);
DESENHOS.senhas = () => { if (!contasS) carregarS(); pintarSenhas(); };
OUVINTES.push((m) => { if (m.tipo === 'cofre' && Array.isArray(m.contas)) { contasS = m.contas; if (aba === 'senhas') carregarS(); } });
