#!/usr/bin/env bash
# Rasante no Linux: PRÉVIA, só X11 (Wayland não entra). De dentro da pasta do Rasante (git clone):
#   bash linux/instalar.sh              instala dentro da própria pasta e cria o atalho no menu
#   bash linux/instalar.sh --conferir   só diz o que falta nesta máquina, sem baixar nada
#   bash linux/instalar.sh --remover    tira o atalho do menu e o comando «rasante» (a pasta fica: apague à mão)
# O que é do Rasante fica na pasta dele: um ambiente Python só dele (as bibliotecas de requisitos.txt, com as versões presas),
# o Electron e as vozes. Cada download é conferido pela impressão digital (SHA-256). Nada é instalado no sistema: o que faltar
# (xdotool, xclip...) ele diz qual comando rodar, e você decide.
set -euo pipefail
RAIZ=$(cd "$(dirname "$0")/.." && pwd)
ELECTRON=("https://github.com/electron/electron/releases/download/v44.11.6/electron-v44.11.6-linux-x64.zip" "0852ee34438a1f9590e1cd9641dcd7e81073f480eb540bb1f192838916e5fcde")      # do SHASUMS256.txt oficial do Electron
MODELOS=("https://github.com/Bjorncarioca/rasante/releases/download/modelos-1/modelos.tar" "2f9b7ffa27ccfbf08d494636f4a0b21ed8669f5bbf104716255eaa36e2a281b0")
LISTA=("parakeet/vocab.txt 93939" "parakeet/decoder_joint-model.int8.onnx 18202004" "parakeet/encoder-model.int8.onnx 652183999" "silero/silero.onnx 1289603" "pessoa/pessoa.onnx 28281165")
BIN="$HOME/.local/bin/rasante"; MENU="${XDG_DATA_HOME:-$HOME/.local/share}/applications/rasante.desktop"

diz() { printf '%s\n' "$*"; }
para() { printf 'Não instalei: %s\n' "$*" >&2; exit 1; }

if [ "${1:-}" = "--remover" ]; then rm -f "$BIN" "$MENU"; diz "Tirei o atalho e o comando «rasante». A pasta $RAIZ ficou: apague à mão, se quiser."; exit 0; fi

# ── 1. o que esta máquina precisa ter ──
conferir() {
  local falta=() pacotes=() py
  [ "$(uname -m)" = "x86_64" ] || falta+=("um computador de 64 bits Intel/AMD (x86_64): esta prévia não tem o Electron de ARM")
  if [ "${XDG_SESSION_TYPE:-}" = "wayland" ]; then falta+=("uma sessão X11: esta é Wayland. Na tela de entrada, escolha «Ubuntu em Xorg» (ou a sessão X11 da sua distribuição)"); fi
  [ -n "${DISPLAY:-}" ] || falta+=("a sessão gráfica (DISPLAY vazio): rode de dentro dela, não por SSH")
  py=$(command -v python3 || true)
  if [ -z "$py" ] || ! "$py" -c 'import sys; sys.exit(0 if (3, 11) <= sys.version_info[:2] <= (3, 13) else 1)' 2>/dev/null; then falta+=("Python 3.11, 3.12 ou 3.13 (python3)"); pacotes+=(python3); fi
  [ -n "$py" ] && ! "$py" -c 'import venv, ensurepip' 2>/dev/null && pacotes+=(python3-venv)
  for p in xdotool:xdotool xrandr:x11-xserver-utils curl:curl unzip:unzip sha256sum:coreutils xdg-open:xdg-utils; do command -v "${p%%:*}" >/dev/null || pacotes+=("${p#*:}"); done
  command -v xclip >/dev/null || command -v xsel >/dev/null || pacotes+=(xclip)
  command -v pw-record >/dev/null || command -v parecord >/dev/null || command -v arecord >/dev/null || pacotes+=(pulseaudio-utils)
  command -v gio >/dev/null || command -v gtk-launch >/dev/null || pacotes+=(libglib2.0-bin)
  local libs; libs=$("$(command -v ldconfig || echo /sbin/ldconfig)" -p 2>/dev/null || true)      # lida uma vez: «ldconfig | grep -q», com pipefail, acusa falta à toa quando a lista é grande
  for l in libX11.so.6:libx11-6 libXtst.so.6:libxtst6 libXss.so.1:libxss1 libnss3.so:libnss3 libgbm.so.1:libgbm1 "libasound.so.2:libasound2t64 (ou libasound2)"; do grep -qF "${l%%:*}" <<<"$libs" || pacotes+=("${l#*:}"); done
  for f in "${falta[@]}"; do diz "  falta: $f"; done
  if [ ${#pacotes[@]} -gt 0 ]; then diz "  faltam programas do sistema. No Ubuntu e no Debian:"; diz "    sudo apt install ${pacotes[*]}"; diz "  (em outras distribuições, os pacotes de nome parecido)"; fi
  [ ${#falta[@]} -eq 0 ] && [ ${#pacotes[@]} -eq 0 ]
}

if [ "${1:-}" = "--conferir" ]; then
  if conferir; then diz "Esta máquina tem tudo o que a prévia do Linux precisa."; else exit 1; fi; exit 0
fi
conferir || para "falta o que está acima. Instale e rode de novo."

baixar() {    # baixar URL DESTINO SHA256: confere, e se não bate, apaga e para. RASANTE_DE troca os endereços por uma pasta local (provas)
  local url=$1 dest=$2 soma=$3
  if [ -n "${RASANTE_DE:-}" ]; then cp "$RASANTE_DE/$(basename "$url")" "$dest"; else curl -fL --retry 5 --retry-delay 3 --progress-bar -o "$dest" "$url" || para "não consegui baixar $(basename "$url"). A internet caiu? Rode de novo."; fi
  echo "$soma  $dest" | sha256sum -c --status - || { rm -f "$dest"; para "$(basename "$dest") chegou diferente do original, e nada foi instalado. Rode de novo."; }
}
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

# ── 2. o Python dele, com as versões presas ──
if [ ! -x "$RAIZ/.venv/bin/python" ]; then
  diz "1 de 4 - Python e bibliotecas (uma vez, alguns minutos)"
  python3 -m venv "$RAIZ/.venv" || para "o python3 não criou o ambiente (falta python3-venv?)"
  "$RAIZ/.venv/bin/python" -m pip install -q --disable-pip-version-check --require-hashes -r "$RAIZ/requisitos.txt" || { rm -rf "$RAIZ/.venv"; para "as bibliotecas do Python não instalaram. Rode de novo."; }
fi
"$RAIZ/.venv/bin/python" -c "import importlib.util as u, sys; sys.exit(0 if all(u.find_spec(m) for m in ('numpy', 'PIL', 'onnxruntime', 'onnx_asr')) else 1)" || { rm -rf "$RAIZ/.venv"; para "falta uma biblioteca do Python. Rode de novo."; }

# ── 3. o Electron (a janela transparente da ave) ──
if [ ! -x "$RAIZ/linux/electron/electron" ]; then
  diz "2 de 4 - Electron (uns 100 MB)"; baixar "${ELECTRON[0]}" "$TMP/electron.zip" "${ELECTRON[1]}"
  mkdir -p "$RAIZ/linux/electron"; unzip -q -o "$TMP/electron.zip" -d "$RAIZ/linux/electron"
fi

# ── 4. as vozes, que rodam neste computador ──
modelos_ok() { for m in "${LISTA[@]}"; do f="$RAIZ/modelos/${m% *}"; [ -f "$f" ] && [ "$(stat -c %s "$f")" = "${m#* }" ] || return 1; done; }
if ! modelos_ok; then
  diz "3 de 4 - Vozes (uns 700 MB)"; baixar "${MODELOS[0]}" "$TMP/modelos.tar" "${MODELOS[1]}"
  mkdir -p "$RAIZ/modelos"; tar -xf "$TMP/modelos.tar" -C "$RAIZ/modelos"; modelos_ok || para "as vozes não abriram inteiras. Rode de novo."
fi

# ── 5. o comando e o atalho ──
diz "4 de 4 - Atalho"
mkdir -p "$(dirname "$BIN")" "$(dirname "$MENU")"
cat > "$BIN" <<EOF
#!/bin/sh
# o Rasante desta pasta: $RAIZ
export RASANTE_PYTHON="$RAIZ/.venv/bin/python" RASANTE_MODELOS="$RAIZ/modelos"
exec "$RAIZ/linux/electron/electron" "$RAIZ/interface/camada" "\$@"
EOF
chmod +x "$BIN"
cat > "$MENU" <<EOF
[Desktop Entry]
Type=Application
Name=Rasante
Comment=Você fala, ele vê a tela e faz (prévia do Linux)
Exec=$BIN --abrir
Icon=$RAIZ/marca/oficial/icone-256.png
Terminal=false
Categories=Utility;Accessibility;
EOF
diz ""; diz "Pronto. O Rasante está no menu (e no comando «rasante»); abre com Ctrl+Shift+Espaço."
diz "É uma prévia: leia linux/COMO-INSTALAR.txt para saber o que ainda não funciona aqui."
[ -u "$RAIZ/linux/electron/chrome-sandbox" ] || diz "Se ele não abrir e reclamar do «chrome-sandbox», veja a seção SANDBOX de linux/COMO-INSTALAR.txt."
