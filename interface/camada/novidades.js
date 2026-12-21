// «O que há de novo»: lê NOVIDADES.json pela casca (`atualizar.novidades`) e mostra por versão, em grupos. Sem nada de fora: tudo vem do código instalado.
const GRUPOS = [['novo', 'Novo'], ['melhorou', 'Melhorou'], ['corrigido', 'Corrigido']];
const MESES = 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split(' ');
const el = (tag, attrs = {}, ...filhos) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(attrs)) if (k === 'class') e.className = v; else e.setAttribute(k, v); for (const f of filhos) e.append(f); return e; };
const data = (d) => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(d || '')); return m ? `${+m[3]} de ${MESES[+m[2] - 1]} de ${m[1]}` : ''; };
function item(i) {
  const li = el('li', {}, String(i.texto || ''));
  if (i.detalhe) li.append(el('span', {}, String(i.detalhe)));
  return li;
}
async function montar() {
  const desde = new URLSearchParams(location.search).get('desde') || '', r = await window.ponte.novidades(desde), lista = document.getElementById('lista'), sub = document.getElementById('sub');
  const nova = r.lista[0];
  sub.textContent = desde && nova ? `Atualização de ${desde} para ${r.atual}${nova.data ? ' · ' + data(nova.data) : ''}` : `Versão ${r.atual}${nova && nova.versao === r.atual && nova.data ? ' · ' + data(nova.data) : ''}`;
  if (!r.lista.length) { lista.append(el('p', { class: 'vazio' }, 'Nada de novo por aqui.')); return; }
  const depois = r.lista.flatMap((v) => v.depois || []);
  if (depois.length) lista.append(el('div', { class: 'depois', role: 'note' }, el('h2', {}, '⚠ Faça isto depois da atualização'), el('ul', {}, ...depois.map((t) => el('li', {}, String(t))))));
  const varias = r.lista.length > 1;
  for (const v of r.lista) {
    if (varias) lista.append(el('h2', { class: 'versao' }, `Versão ${v.versao}${v.data ? ' · ' + data(v.data) : ''}`));
    for (const [tipo, nome] of GRUPOS) {
      const itens = (v.itens || []).filter((i) => i.tipo === tipo);
      if (itens.length) lista.append(el('div', { class: `grupo ${tipo}` }, el('h3', {}, el('i'), nome), el('ul', {}, ...itens.map(item))));
    }
  }
}
document.getElementById('ok').addEventListener('click', () => window.ponte.fecharNovidades());
document.getElementById('todas').addEventListener('click', () => window.ponte.todasAsAlteracoes());
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' || e.key === 'Enter') window.ponte.fecharNovidades(); });
montar();
