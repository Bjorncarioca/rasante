// As Penas no painel: o saldo, criar agora, o que a ave já criou e o extrato. Quem fala com o servidor é a casca, com a senha do cofre.
const NOMES_PENAS = { credito: 'Penas recebidas', estorno: 'Não saiu: nada cobrado', compra: 'Compra de Penas', estorno_compra: 'Compra devolvida', juntou: 'Penas que já estavam neste computador' };
let formatoPena = '', euSou = '', depoisDeEntrar = null;
// a conta: quem é, entrar e sair. Comprar sem conta abre o mesmo formulário e segue de onde parou
function pintarConta() {
  const n = $('navConta'); n.replaceChildren(novo('span', '', euSou || 'Entrar na sua conta')); n.title = euSou; n.classList.toggle('tem', !!euSou); n.setAttribute('aria-label', euSou ? `Sua conta: ${euSou}` : 'Entrar na sua conta');
  $('contaEntrar').hidden = !!euSou; $('contaSair').hidden = !euSou; $('penasComprar').className = euSou ? 'b' : 'b2'; if (euSou) { $('contaCaixa').hidden = true; $('contaForm').replaceChildren(); }
}
function abrirEntrar(segue) {
  depoisDeEntrar = segue || depoisDeEntrar; $('contaCaixa').hidden = false; const meio = $('contaForm').querySelector('.codigo'); if (meio) { meio.focus(); $('contaCaixa').scrollIntoView({ block: 'nearest' }); return; }      // o código já foi pedido: clicar de novo não o joga fora
  $('contaForm').replaceChildren(formEntrar({ aoEntrar: async (r) => {
    euSou = r.email; pintarConta(); avisar(r.nova ? 'Conta criada. Boas-vindas!' : 'Você entrou.'); await pintarPenas(); const f = depoisDeEntrar; depoisDeEntrar = null; if (f) f(); else $('penasComprar').focus();
  } })); $('contaCaixa').scrollIntoView({ block: 'nearest' });
}
$('contaEntrar').onclick = () => abrirEntrar(); $('navConta').onclick = () => { mostrar('penas'); if (!euSou) abrirEntrar(); };
$('contaSair').onclick = async () => { $('contaSair').disabled = true; const r = await ponte.conta('sair'); $('contaSair').disabled = false; if (r?.erro) { avisar(r.erro); return; } clearInterval(esperaCompra); esperaCompra = null; $('penasCompra').textContent = ''; depoisDeEntrar = null; euSou = ''; pintarConta(); await pintarPenas(); avisar('Você saiu da conta neste computador.'); $('contaEntrar').focus(); };
async function pintarPenas() {
  if (!ponte.penas) return;
  const d = await ponte.penas(), n = $('navPenas'), pode = d.conta && !d.erro; euSou = !d.conta ? '' : d.erro ? euSou || (await ponte.conta('ver')).email : d.email || ''; pintarConta();
  $('penasSaldo').textContent = pode ? d.saldo.toLocaleString('pt-BR') : '—'; $('penasNome').textContent = pode && d.saldo === 1 ? 'Pena' : 'Penas';
  n.hidden = !pode; n.textContent = pode ? (d.saldo >= 10000 ? Math.floor(d.saldo / 1000) + ' mil' : d.saldo.toLocaleString('pt-BR')) : '';
  $('penasConta').textContent = d.erro ? `${d.erro}. Tente de novo em instantes.` : euSou ? `Na conta ${euSou}. Uma imagem usa 5 Penas; um vídeo, 48.` : 'Entre com o seu e-mail para comprar Penas e usar em todos os seus computadores. Uma imagem usa 5 Penas; um vídeo, 48.';
  $('criarImagem').disabled = !pode || d.saldo < 6; $('criarVideo').disabled = !pode || d.saldo < 50;
  if (aba === 'penas') { pintarCriacoes(); pintarExtrato(pode); }
}
const legendaDaObra = (o) => o.nome.replace(/^\d{4}-\d{2}-\d{2} \d{2}h\d{2} /, '').replace(/\.\w+$/, '');
async function pintarCriacoes() {
  const l = await ponte.criacoes(), c = $('criacoes'); c.replaceChildren();
  if (!l.length) { c.append(novo('p', 'd vazio', 'Ainda nada por aqui. O que a ave criar aparece nesta galeria e fica guardado em Imagens, na pasta Rasante.')); return; }
  for (const o of l) {
    const b = botao('criacao', null, () => ponte.abrirCriacao(o.nome), `Abrir ${legendaDaObra(o)}`);
    if (o.img) { const i = novo('img'); i.src = o.img; i.alt = ''; b.append(i); } else b.append(novo('span', 'sem', o.video ? 'Vídeo' : 'Imagem'));
    if (o.video) b.append(novo('span', 'selo', 'Vídeo')); b.append(novo('small', '', legendaDaObra(o))); c.append(b);
  }
}
const quandoFoi = (t) => { const d = new Date(String(t).replace(' ', 'T')); return isNaN(d) ? '' : d.toLocaleString('pt-BR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }); };
async function pintarExtrato(tem) {
  const ul = $('penasExtrato'); ul.replaceChildren(); if (!tem) return;
  const l = ((await ponte.penas('extrato')).extrato || []).filter((x) => x.motivo !== 'reserva' && !(x.motivo === 'juntou' && !x.penas)).slice(0, 15);      // a reserva e o acerto viram uma linha só: o que custou
  if (!l.length) { ul.append(novo('li', 'd', 'Nenhum movimento ainda.')); return; }
  for (const x of l) {
    const q = x.motivo === 'criou' ? -(x.cobrado || 0) : x.motivo === 'estorno' ? 0 : x.penas, li = novo('li');
    li.append(novo('span', '', x.motivo === 'criou' ? (x.tipo === 'video' ? 'Vídeo criado' : 'Imagem criada') : NOMES_PENAS[x.motivo] || x.motivo), novo('time', '', quandoFoi(x.quando)), novo('b', q < 0 ? 'menos' : q > 0 ? 'mais' : '', (q > 0 ? '+' : '') + q.toLocaleString('pt-BR'))); ul.append(li);
  }
}
for (const b of TODOS('#penasFormato button')) b.onclick = () => { formatoPena = b.dataset.f; for (const x of TODOS('#penasFormato button')) x.setAttribute('aria-checked', x === b); };
function criarPelaAve(video) {
  const t = $('penasTexto').value.trim(); if (t.length < 3) { $('penasDiz').textContent = 'Descreva o que você quer ver.'; $('penasTexto').focus(); return; }
  ponte.pedir(`cria ${video ? 'um vídeo' : 'uma imagem'}${formatoPena ? ' ' + formatoPena : ''} de ${t}`); $('penasTexto').value = '';
  $('penasDiz').textContent = video ? 'A ave está criando o vídeo na tela. Ele aparece quando ficar pronto, em uns 2 minutos.' : 'A ave está criando na tela. Em uns 10 segundos a imagem aparece.';
}
$('penasCriar').onsubmit = (e) => { e.preventDefault(); criarPelaAve(false); }; $('criarVideo').onclick = () => criarPelaAve(true);
const abreFecha = (b, caixa) => { const abre = $(caixa).hidden; $(caixa).hidden = !abre; $(b).setAttribute('aria-expanded', abre); };
$('penasO').onclick = () => abreFecha('penasO', 'penasExplica'); $('penasComprar').onclick = () => abreFecha('penasComprar', 'penasPacotes'); $('penasPasta').onclick = () => ponte.abrirCriacao('');
// a compra: o Asaas abre no navegador, e o saldo é conferido a cada 5 s por até 15 min; quando as Penas chegam, ela fica sabendo aqui
let esperaCompra = null;
async function comprarPacote(b) {
  const p = b.dataset.p; for (const x of TODOS('.pacote')) x.disabled = true; $('penasCompra').textContent = 'Abrindo o pagamento…';
  const antes = Number(($('penasSaldo').textContent || '0').replace(/\D/g, '')) || 0, r = await ponte.comprarPenas(p); for (const x of TODOS('.pacote')) x.disabled = false;
  if (r?.erro === 'entrar') { $('penasCompra').textContent = 'Entre com o seu e-mail e o pagamento abre em seguida.'; abrirEntrar(() => { if ($('penasPacotes').hidden) abreFecha('penasComprar', 'penasPacotes'); comprarPacote(b); }); return; }
  if (!r?.ok) { $('penasCompra').textContent = `${r?.erro || 'Não consegui abrir o pagamento.'} Tente de novo em instantes.`; return; }
  $('penasCompra').textContent = `O pagamento de ${r.penas.toLocaleString('pt-BR')} Penas abriu no seu navegador. Assim que ele cair, elas aparecem aqui.`; clearInterval(esperaCompra); const fim = Date.now() + 15 * 60000;
  esperaCompra = setInterval(async () => {
    const d = await ponte.penas(); if (d.conta && !d.erro && d.saldo > antes) { clearInterval(esperaCompra); esperaCompra = null; await pintarPenas(); $('penasCompra').textContent = `Chegaram ${(d.saldo - antes).toLocaleString('pt-BR')} Penas. Obrigado!`; avisar(`Chegaram ${(d.saldo - antes).toLocaleString('pt-BR')} Penas.`); }
    else if (Date.now() > fim) { clearInterval(esperaCompra); esperaCompra = null; $('penasCompra').textContent = 'Ainda não vi o pagamento. Se você pagou por boleto, ele cai em até 3 dias úteis.'; }
  }, 5000);
}
for (const b of TODOS('.pacote')) b.onclick = () => comprarPacote(b);
DESENHOS.penas = pintarPenas;
OUVINTES.push((m) => {
  if (m.tipo === 'conta' && m.email !== euSou) pintarPenas();      // entrou pela conversa da chegada
  if (m.tipo === 'criou') pintarPenas();
  if (m.tipo === 'penas-chegaram') { clearInterval(esperaCompra); esperaCompra = null; pintarPenas(); $('penasCompra').textContent = `Chegaram ${m.n.toLocaleString('pt-BR')} Penas. Obrigado!`; }      // quem viu primeiro foi a casca
});
pintarPenas();
