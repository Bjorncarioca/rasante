#!/bin/bash
# O Rasante inteiro num comando só: descobre o chip, baixa o arquivo certo, confere, instala, deixa as vozes e o programa do Claude prontos e abre. O que falta depois é com a pessoa e a ave: as três licenças do Mac e entrar na conta.
# Uso: curl -fsSL <endereço>/instalar.sh | bash      Provas: RASANTE_DE (de onde baixar), RASANTE_SEM_ABRIR=1
set -euo pipefail

principal() {
  local DE="${RASANTE_DE:-@DE@}" SOMA_APPLE="@APPLE@" SOMA_INTEL="@INTEL@" VERSAO="@VERSAO@" CLAUDE=2.1.335      # o Claude fica numa versão com mais de 14 dias; depois ele se atualiza sozinho
  diz() { printf '\n\033[1;35m%s\033[0m\n' "$1"; }; nao() { printf '\n\033[1;31m%s\033[0m\n' "$1" >&2; exit 1; }
  [ "$(uname -s)" = Darwin ] || nao "Este comando é para Mac."
  [ "$(sw_vers -productVersion | cut -d. -f1)" -ge 13 ] || nao "O Rasante precisa do macOS 13 ou mais novo. O seu é o $(sw_vers -productVersion). Atualize em Ajustes do Sistema, Geral, Atualização de Software."
  [ "$(df -m "$HOME" | awk 'NR==2{print $4}')" -ge 5000 ] || nao "Faltam uns 5 GB livres no disco para instalar."
  local CHIP=intel SOMA="$SOMA_INTEL"; if [ "$(uname -m)" = arm64 ] || [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ]; then CHIP=apple; SOMA="$SOMA_APPLE"; fi      # o Terminal pode estar no modo Intel num Mac com chip Apple

  T="$(mktemp -d)"; trap 'hdiutil detach -quiet "$T/m" 2>/dev/null || true; rm -rf "$T"' EXIT
  diz "1 de 4 · Baixando o Rasante (uns 740 MB, Mac com chip $CHIP)"
  curl -fL --progress-bar --retry 5 --retry-delay 3 -C - -o "$T/r.dmg" "$DE/Rasante-$VERSAO-mac-$CHIP.dmg" || nao "A internet caiu no meio. Rode o comando de novo."
  [ "$(shasum -a 256 "$T/r.dmg" | cut -d' ' -f1)" = "$SOMA" ] || nao "O arquivo chegou diferente do original, e eu não instalei. Rode o comando de novo."

  diz "2 de 4 · Instalando"
  if pkill -f "Rasante.app/Contents/MacOS/Rasante" 2>/dev/null; then sleep 3; fi
  mkdir "$T/m"; hdiutil attach -quiet -nobrowse -readonly -mountpoint "$T/m" "$T/r.dmg"; local PASTA=/Applications; [ -w "$PASTA" ] || { PASTA="$HOME/Applications"; mkdir -p "$PASTA"; }
  local APP="$PASTA/Rasante.app"; rm -rf "$APP.novo"; ditto "$T/m/Rasante.app" "$APP.novo"; codesign --verify --deep --strict "$APP.novo" || nao "O aplicativo chegou incompleto. Rode o comando de novo."; { rm -rf "$APP" && mv "$APP.novo" "$APP"; } || nao "O Mac não deixou trocar o Rasante antigo. Em Ajustes do Sistema, Privacidade e Segurança, Gerenciamento de Apps, ligue o Terminal e rode o comando de novo."

  diz "3 de 4 · Vozes naturais (uns 380 MB)"
  local R="$APP/Contents/Resources/app" DADOS="$HOME/Library/Application Support/Rasante"; mkdir -p "$DADOS"
  (cd "$R" && PYTHONDONTWRITEBYTECODE=1 python/bin/python3 -X utf8 -c 'import sys; from rasante.fala import Aberta; a = Aberta(sys.argv[1]); a.tem() or a.baixar(lambda p: print(f"\r  {p}%", end="", flush=True)); print()' "$DADOS/vozes/supertonic-3") || echo "  Não deu agora. Sem problema: a ave oferece de novo."

  diz "4 de 4 · Programa do Claude"
  if PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH" command -v claude >/dev/null 2>&1; then echo "  Já estava instalado."; else curl -fsSL https://claude.ai/install.sh | bash -s "$CLAUDE" >"$T/claude.txt" 2>&1 && echo "  Instalado." || echo "  Não deu agora. Sem problema: dá para ligar depois, em Inteligência."; fi

  diz "Pronto! O Rasante está em $PASTA. Agora é com a ave: olhe para a tela."
  [ -n "${RASANTE_SEM_ABRIR:-}" ] || open "$APP"
}
principal "$@"
