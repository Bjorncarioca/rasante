// O que a casca faz diferente num Mac: as três licenças que o sistema pede, o caminho dos programas, a janela por cima de tudo e o ícone da barra de cima.
const { app, systemPreferences, shell } = require('electron');
const { execFile, spawnSync } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path');

const MAC = process.platform === 'darwin';
const PAINEL = { microfone: 'Privacy_Microphone', tela: 'Privacy_ScreenCapture', controle: 'Privacy_Accessibility' };

/** O que a pessoa já deixou. Sem estas três, ele não ouve, não vê ou não mexe. */
function licencas() {
  if (!MAC) return null;
  return { microfone: systemPreferences.getMediaAccessStatus('microphone') === 'granted', tela: systemPreferences.getMediaAccessStatus('screen') === 'granted', controle: systemPreferences.isTrustedAccessibilityClient(false) };
}
// O Mac prende a Gravação de Tela e a Acessibilidade à assinatura do aplicativo. Sem conta da Apple, a assinatura é o próprio conteúdo (cdhash) e muda a cada instalador:
// a chave continua ligada nos Ajustes, mas vale para o Rasante antigo, e desligar e ligar não conserta (23/12/2026: 1.2.0 -> 1.3.1). Só apagando a entrada o Mac pergunta de novo.
const SERVICO = { tela: 'ScreenCapture', controle: 'Accessibility' }, DONO = 'br.com.rasante.app';
/** A assinatura do Rasante instalado. '' = não é o Rasante.app, a assinatura é fixa (aí a licença sobrevive à troca) ou não deu para saber. */
function assinatura() {
  const pacote = path.resolve(process.execPath, '../../..'); if (path.basename(pacote) !== 'Rasante.app') return '';
  try { return (spawnSync('/usr/bin/codesign', ['-d', '-r-', pacote], { encoding: 'utf8', timeout: 5000 }).stdout || '').match(/cdhash H"([0-9a-f]+)"/)?.[1] || ''; } catch { return ''; }
}
/** No clique em «Liberar»: a licença negada sai da lista do Mac, para ele perguntar de novo pelo Rasante de agora. Uma vez por assinatura, para nunca apagar a que a pessoa acabou de dar e só vale ao reabrir.
 * Nunca na abertura: ali um «negado» passageiro apagaria a licença boa de quem não pediu nada. Não libera nada: quem liga a chave é a pessoa.
 * `ja` = {tela, controle}: a assinatura em que cada uma foi limpa. `guarda` vem antes da limpeza, porque o Mac pode fechar o programa ao mexer na licença. */
function soltarAntiga(qual, ja, guarda) {
  if (!MAC || !SERVICO[qual] || licencas()[qual]) return false; const a = assinatura(); if (!a || (ja || {})[qual] === a) return false;
  guarda({ ...ja, [qual]: a }); if (spawnSync('/usr/bin/tccutil', ['reset', SERVICO[qual], DONO], { timeout: 5000 }).status === 0) return true;
  guarda({ ...ja }); return false;
}
/** Pede a licença do jeito do Mac e abre a tela de Ajustes certa: é lá que a pessoa liga a chave do Rasante. */
async function pedirLicenca(qual) {
  if (!MAC || !PAINEL[qual]) return null;
  if (qual === 'microfone' && await systemPreferences.askForMediaAccess('microphone').catch(() => false)) return licencas();
  if (qual === 'controle') systemPreferences.isTrustedAccessibilityClient(true);
  if (qual === 'tela') await require('electron').desktopCapturer.getSources({ types: ['screen'], thumbnailSize: { width: 1, height: 1 } }).catch(() => []);      // sem uma tentativa de ver a tela, o Rasante nem aparece na lista do Mac
  shell.openExternal(`x-apple.systempreferences:com.apple.preference.security?${PAINEL[qual]}`); return licencas();
}

/** Programa aberto pelo Finder não herda o caminho do terminal, e é nele que moram o Claude, o Codex e os outros. */
let caminho = null;
function caminhoDosProgramas() {
  if (caminho) return caminho; const casa = os.homedir(), tem = (process.env.PATH || '').split(':'); let dito = '';
  try { dito = spawnSync(process.env.SHELL || '/bin/zsh', ['-lic', 'printf "\\n@@%s@@\\n" "$PATH"'], { encoding: 'utf8', timeout: 6000 }).stdout?.match(/@@(.*)@@/)?.[1] || ''; } catch { /* terminal que não responde: valem os lugares de sempre */ }
  caminho = [...new Set([...dito.split(':'), ...tem, '/opt/homebrew/bin', '/usr/local/bin', ...['.local/bin', '.claude/local', '.npm-global/bin', '.bun/bin', '.volta/bin', '.opencode/bin'].map((x) => path.join(casa, x)), '/usr/bin', '/bin', '/usr/sbin', '/sbin'].filter(Boolean))].join(':'); return caminho;
}
/** Abre o Terminal já com o comando de entrar na conta. */
function noTerminal(nome, comando) {
  const f = path.join(app.getPath('temp'), `rasante-${nome.replace(/\W+/g, '')}.command`); fs.writeFileSync(f, `#!/bin/zsh -l\nexport PATH=${JSON.stringify(caminhoDosProgramas())}\nclear\n${comando}\n`, { mode: 0o755 }); execFile('/usr/bin/open', [f]); return true;
}

module.exports = { MAC, licencas, pedirLicenca, soltarAntiga, caminhoDosProgramas, noTerminal };
