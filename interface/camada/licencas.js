// As três licenças que o Mac pede. Nos outros computadores esta parte não existe.
const PEDE = { microfone: ['Microfone', 'Para ouvir você.'], tela: ['Gravação de Tela', 'Para ver o que está na tela quando você pede. Depois de ligar, o Mac pede para abrir o Rasante de novo.'], controle: ['Acessibilidade', 'Para mover o mouse, clicar e digitar por você.'] };
async function pintarLicencas() {
  const l = await ponte.licencas?.(); $('licencas').hidden = !l || Object.values(l).every(Boolean); if (!l || $('licencas').hidden) return; $('licencasLista').replaceChildren(...Object.keys(PEDE).map((q) => {
    const d = novo('div', 'licenca' + (l[q] ? ' ok' : '')), t = novo('div'); t.append(novo('b', '', PEDE[q][0]), novo('small', '', PEDE[q][1])); d.append(t, l[q] ? novo('span', 'estado bom', 'Liberado') : botao('b2', 'Liberar', async () => { await ponte.pedirLicenca(q); pintarLicencas(); }, `Liberar ${PEDE[q][0]}`)); return d;
  }));
}
pintarLicencas(); setInterval(() => { if (!$('licencas').hidden && document.visibilityState === 'visible') pintarLicencas(); }, 2000);
