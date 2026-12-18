// As teclas de um atalho: o que a pessoa aperta, o nome que o sistema entende e como se mostra. Vale no painel e nas provas.
(function () {
  const MODS = ['Control', 'Alt', 'Shift', 'Super'], DE_FORA = { ControlLeft: 'Control', ControlRight: 'Control', AltLeft: 'Alt', AltRight: 'Alt', ShiftLeft: 'Shift', ShiftRight: 'Shift', MetaLeft: 'Super', MetaRight: 'Super', OSLeft: 'Super', OSRight: 'Super' };
  const NOMES = { Space: 'Espaço', Return: 'Enter', Backspace: 'Apagar', Delete: 'Delete', Insert: 'Insert', Home: 'Home', End: 'End', PageUp: 'Page Up', PageDown: 'Page Down', Up: '↑', Down: '↓', Left: '←', Right: '→', Escape: 'Esc', Tab: 'Tab', PrintScreen: 'Print Screen', Scrolllock: 'Scroll Lock', Numlock: 'Num Lock', Capslock: 'Caps Lock', MediaPlayPause: 'Tocar/pausar', MediaNextTrack: 'Próxima faixa', MediaPreviousTrack: 'Faixa anterior', MediaStop: 'Parar mídia', VolumeUp: 'Volume +', VolumeDown: 'Volume −', VolumeMute: 'Mudo', numadd: 'Num +', numsub: 'Num −', nummult: 'Num *', numdiv: 'Num /', numdec: 'Num ,' };
  const FALADO = { '↑': 'seta para cima', '↓': 'seta para baixo', '←': 'seta para a esquerda', '→': 'seta para a direita', '⌘': 'Command', '⌥': 'Option', '⌃': 'Control', '⇧': 'Shift' };
  const CODIGO = { Space: 'Space', Enter: 'Return', NumpadEnter: 'Return', Backspace: 'Backspace', Delete: 'Delete', Insert: 'Insert', Home: 'Home', End: 'End', PageUp: 'PageUp', PageDown: 'PageDown', ArrowUp: 'Up', ArrowDown: 'Down', ArrowLeft: 'Left', ArrowRight: 'Right', Escape: 'Escape', Tab: 'Tab', PrintScreen: 'PrintScreen', ScrollLock: 'Scrolllock', NumLock: 'Numlock', CapsLock: 'Capslock', MediaPlayPause: 'MediaPlayPause', MediaTrackNext: 'MediaNextTrack', MediaTrackPrevious: 'MediaPreviousTrack', MediaStop: 'MediaStop', AudioVolumeUp: 'VolumeUp', AudioVolumeDown: 'VolumeDown', AudioVolumeMute: 'VolumeMute', NumpadAdd: 'numadd', NumpadSubtract: 'numsub', NumpadMultiply: 'nummult', NumpadDivide: 'numdiv', NumpadDecimal: 'numdec' };
  const PELO_NUMERO = { 186: ';', 187: '=', 188: ',', 189: '-', 190: '.', 191: '/', 192: '`', 219: '[', 220: '\\', 221: ']', 222: "'" };      // a mesma tecla física muda de letra conforme o teclado (o Ç do brasileiro é o ; do americano): o número é que não muda

  // o que está apertado agora: {mods, tecla, nome}. `tecla` vazia = só modificadores, ou uma tecla que não serve de atalho
  function daTecla(e, mac) {
    const segurada = DE_FORA[e.code], mods = MODS.filter((m) => ({ Control: e.ctrlKey, Alt: e.altKey, Shift: e.shiftKey, Super: e.metaKey })[m] || m === segurada); if (segurada) return { mods, tecla: '', nome: '' };
    let t = CODIGO[e.code] || '', nome = ''; const l = String(e.key || '');
    if (/^Key[A-Z]$/.test(e.code)) t = /^[a-z]$/i.test(l) ? l.toUpperCase() : e.code.slice(3); else if (/^Digit\d$/.test(e.code)) t = e.code.slice(5); else if (/^Numpad\d$/.test(e.code)) { t = 'num' + e.code.slice(6); nome = 'Num ' + e.code.slice(6); } else if (/^F(?:[1-9]|1\d|2[0-4])$/.test(e.code)) t = e.code;
    if (!t && PELO_NUMERO[e.keyCode]) { t = PELO_NUMERO[e.keyCode]; nome = l.length === 1 ? l.toUpperCase() : t; }
    return { mods, tecla: t, nome: nome || NOMES[t] || t, mac };
  }
  const junta = (d) => [...d.mods, d.tecla].join('+');
  const nomeMod = (m, mac) => (mac ? { Control: '⌃', Alt: '⌥', Shift: '⇧', Super: '⌘' } : { Control: 'Ctrl', Alt: 'Alt', Shift: 'Shift', Super: 'Win' })[m] || m;
  const separa = (a) => { const p = String(a || '').split('+'); if (p.at(-1) === '' && p.length > 1) p.splice(-2, 2, '+'); return p.filter(Boolean); };
  const mostra = (a, ver, mac) => separa(a).map((p, i, l) => (i < l.length - 1 || MODS.includes(p) ? nomeMod(p, mac) : ver?.de === a && ver.nome ? ver.nome : /^num\d$/.test(p) ? 'Num ' + p[3] : NOMES[p] || p));
  const fala = (nomes) => nomes.map((n) => FALADO[n] || n).join(' mais ');

  // o que se perde com ela. nao: o sistema nunca entrega; cuidado: dá, mas deixa de funcionar nos outros programas
  const DO_SISTEMA = { pc: { 'Control+Alt+Delete': 'abre a tela de segurança do Windows', 'Super+L': 'bloqueia o computador', 'Alt+Tab': 'troca de janela', 'Alt+Shift+Tab': 'troca de janela', 'Super+Tab': 'mostra todas as janelas', 'Control+Shift+Escape': 'abre o gerenciador de tarefas', 'Control+Escape': 'abre o menu Iniciar', 'Alt+Escape': 'troca de janela', F12: 'é reservada pelo Windows' }, mac: { 'Super+Tab': 'troca de programa', 'Super+Space': 'abre a busca do Mac', 'Alt+Super+Escape': 'força um programa a fechar', 'Super+Q': 'fecha o programa' } };
  const COMUNS = { C: 'copiar', V: 'colar', X: 'recortar', Z: 'desfazer', Y: 'refazer', A: 'selecionar tudo', S: 'salvar', P: 'imprimir', F: 'procurar', N: 'novo', O: 'abrir arquivo', T: 'nova aba', W: 'fechar aba', R: 'atualizar a página', B: 'negrito', L: 'ir para o endereço' };
  const SOZINHAS = { F1: 'a ajuda', F2: 'renomear', F3: 'procurar', F5: 'atualizar a página', F11: 'a tela cheia' };
  function avaliar(a, nomes, mac) {
    const p = separa(a), t = p.at(-1), mods = p.slice(0, -1), chefe = mac ? 'Super' : 'Control', escreve = /^(?:[A-Z0-9]|num\d|num[a-z]+|[^A-Za-z0-9])$/.test(t), n = (nomes || mostra(a, null, mac)).join(' + ');
    if (!t || MODS.includes(t)) return { nivel: 'nao', texto: `Junte mais uma tecla: ${mostra(a, null, mac).join(' + ') || 'assim'} sozinha não abre nada.` };
    const dele = DO_SISTEMA[mac ? 'mac' : 'pc'][a]; if (dele) return { nivel: 'nao', texto: `${n} ${dele}: o sistema não deixa usar. Escolha outra.` };
    if (!mods.length && ['Escape', 'Return', 'Tab'].includes(t)) return { nivel: 'nao', texto: `${n} sozinha serve para guardar, cancelar ou andar pela tela. Junte outra tecla.` };
    if (mods.every((m) => m === 'Shift') && (escreve || t === 'Space')) return { nivel: 'cuidado', texto: `${n} deixaria de escrever em todos os programas.` };
    if (!mods.length && !/^F\d+$|^Media|^Volume|lock$|^PrintScreen$|^Insert$/.test(t)) return { nivel: 'cuidado', texto: `${n} deixaria de funcionar em todos os programas.` };
    if (!mods.length && SOZINHAS[t]) return { nivel: 'cuidado', texto: `Em muitos programas, ${n} é ${SOZINHAS[t]}. Isso deixaria de funcionar.` };
    if (mods.length === 1 && mods[0] === chefe && COMUNS[t]) return { nivel: 'cuidado', texto: `${n} é ${COMUNS[t]} em quase todo programa. Isso deixaria de funcionar.` };
    if (!mac && a === 'Alt+F4') return { nivel: 'cuidado', texto: 'Alt + F4 fecha a janela em todo programa. Isso deixaria de funcionar.' };
    return { nivel: 'ok', texto: '' };
  }
  const T = { daTecla, junta, mostra, fala, avaliar, separa }; if (typeof module !== 'undefined') module.exports = T; else window.TECLAS = T;
})();
