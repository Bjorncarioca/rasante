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

module.exports = { MAC, licencas, pedirLicenca, caminhoDosProgramas, noTerminal };
