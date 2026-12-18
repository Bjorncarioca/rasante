// As Penas no painel: o saldo, criar agora, o que a ave já criou e o extrato. Quem fala com o servidor é a casca, com a senha do cofre.
const NOMES_PENAS = { credito: 'Penas recebidas', estorno: 'Não saiu: nada cobrado' };
let formatoPena = '';
async function pintarPenas() {
  if (!ponte.penas) return;
  const d = await ponte.penas(), n = $('navPenas'), pode = d.conta && !d.erro;
  $('penasSaldo').textContent = pode ? d.saldo.toLocaleString('pt-BR') : '—'; $('penasNome').textContent = pode && d.saldo === 1 ? 'Pena' : 'Penas';
  n.hidden = !pode; n.textContent = pode ? (d.saldo >= 10000 ? Math.floor(d.saldo / 1000) + ' mil' : d.saldo.toLocaleString('pt-BR')) : '';
  $('penasConta').textContent = !d.conta ? 'Sua conta de Penas nasce na primeira compra, aqui mesmo: escolha um pacote abaixo. Uma imagem usa 5 Penas; um vídeo, 48.' : d.erro ? `${d.erro}. Tente de novo em instantes.` : `Na sua conta do Rasante${d.aparelho ? ', como ' + d.aparelho : ''}. Uma imagem usa 5 Penas; um vídeo, 48.`;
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
  const l = ((await ponte.penas('extrato')).extrato || []).filter((x) => x.motivo !== 'reserva').slice(0, 15);      // a reserva e o acerto viram uma linha só: o que custou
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
  if (!r?.ok) { $('penasCompra').textContent = r?.erro === 'conta' ? 'Não consegui abrir a sua conta agora.' : `${r?.erro || 'Não consegui abrir o pagamento.'} Tente de novo em instantes.`; return; }
  $('penasCompra').textContent = `O pagamento de ${r.penas.toLocaleString('pt-BR')} Penas abriu no seu navegador. Assim que ele cair, elas aparecem aqui.`; clearInterval(esperaCompra); const fim = Date.now() + 15 * 60000;
  esperaCompra = setInterval(async () => {
    const d = await ponte.penas(); if (d.conta && !d.erro && d.saldo > antes) { clearInterval(esperaCompra); esperaCompra = null; await pintarPenas(); $('penasCompra').textContent = `Chegaram ${(d.saldo - antes).toLocaleString('pt-BR')} Penas. Obrigado!`; avisar(`Chegaram ${(d.saldo - antes).toLocaleString('pt-BR')} Penas.`); }
    else if (Date.now() > fim) { clearInterval(esperaCompra); esperaCompra = null; $('penasCompra').textContent = 'Ainda não vi o pagamento. Se você pagou por boleto, ele cai em até 3 dias úteis.'; }
  }, 5000);
}
for (const b of TODOS('.pacote')) b.onclick = () => comprarPacote(b);
DESENHOS.penas = pintarPenas;
OUVINTES.push((m) => {
  if (m.tipo === 'criou') pintarPenas();
  if (m.tipo === 'penas-chegaram') { clearInterval(esperaCompra); esperaCompra = null; pintarPenas(); $('penasCompra').textContent = `Chegaram ${m.n.toLocaleString('pt-BR')} Penas. Obrigado!`; }      // quem viu primeiro foi a casca
});
pintarPenas();
