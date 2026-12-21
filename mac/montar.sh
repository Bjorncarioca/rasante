#!/bin/bash
# Monta o Rasante.app e o .dmg num Mac.   mac/montar.sh <pasta com os modelos> [saída]
# O aplicativo leva tudo dentro: a casca (Electron), o Python, as bibliotecas e os modelos de voz. Quem recebe não instala nada além dele.
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"; MODELOS="$1"; SAIDA="${2:-$RAIZ/mac/saida}"; ARQ="$(uname -m)"; VERSAO="$(tr -d '[:space:]' < "$RAIZ/mac/VERSAO")"
PY_DATA=20261124; PY_VERSAO=3.13.18; [ "$ARQ" = arm64 ] && { PY_ARQ=aarch64; NOME=apple; } || { PY_ARQ=x86_64; NOME=intel; }
mkdir -p "$SAIDA"; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT; A="$T/Rasante.app"; R="$A/Contents/Resources"

echo "== casca"; (cd "$RAIZ/interface/camada" && npm ci --silent && { [ -d node_modules/electron/dist/Electron.app ] || node node_modules/electron/install.js; })
cp -R "$RAIZ/interface/camada/node_modules/electron/dist/Electron.app" "$A"; mv "$A/Contents/MacOS/Electron" "$A/Contents/MacOS/Rasante"; rm -f "$R/default_app.asar"
mkdir "$R/app"; (cd "$RAIZ" && git archive HEAD rasante interface marca LEIA-ME.md VERSAO NOVIDADES.json mac/VERSAO mac/requisitos-mac.txt) | tar -x -C "$R/app"; rm -rf "$R/app/interface/prototipo" "$R/app/rasante/celular.py"
echo '{"name":"rasante","productName":"Rasante","version":"'"$VERSAO"'","main":"interface/camada/principal.js"}' > "$R/app/package.json"
cp -R "$MODELOS" "$R/app/modelos"

echo "== python"; BASE="https://github.com/astral-sh/python-build-standalone/releases/download/$PY_DATA"; F="cpython-$PY_VERSAO+$PY_DATA-$PY_ARQ-apple-darwin-install_only_stripped.tar.gz"
curl -fsSL "$BASE/${F/+/%2B}" -o "$T/py.tgz"; curl -fsSL "$BASE/SHA256SUMS" | grep " $F\$" | sed "s# .*#  $T/py.tgz#" | shasum -a 256 -c -
tar -xzf "$T/py.tgz" -C "$R/app"; PY="$R/app/python/bin/python3"; "$PY" -m pip install -q --disable-pip-version-check --only-binary :all: --require-hashes -r "$RAIZ/mac/requisitos-mac.txt"
rm -rf "$R/app/python/lib/python3.13/"{test,idlelib,tkinter,ensurepip,turtledemo} "$R/app/python/share" "$R/app/python/include"; find "$R/app" -name "__pycache__" -type d -prune -exec rm -rf {} +

echo "== nome e ícone"; I="$T/rasante.iconset"; mkdir "$I"; M="$RAIZ/marca/oficial"
for t in 16 32 128 256 512; do sips -z $t $t "$M/icone-512.png" --out "$I/icon_${t}x${t}.png" >/dev/null; [ $t -lt 512 ] && sips -z $((t*2)) $((t*2)) "$M/icone-512.png" --out "$I/icon_${t}x${t}@2x.png" >/dev/null; done
iconutil -c icns "$I" -o "$R/rasante.icns"; rm -f "$R/electron.icns"; P="$A/Contents/Info.plist"; pl() { /usr/libexec/PlistBuddy -c "$1" "$P"; }; poe() { pl "Set :$1 $2" >/dev/null 2>&1 || pl "Add :$1 string $2"; }
poe CFBundleExecutable Rasante; poe CFBundleName Rasante; poe CFBundleDisplayName Rasante; poe CFBundleIdentifier br.com.rasante.app; poe CFBundleIconFile rasante.icns; poe CFBundleShortVersionString "$VERSAO"; poe CFBundleVersion "$VERSAO"; poe LSMinimumSystemVersion 13.0
poe NSMicrophoneUsageDescription "O Rasante ouve o que você pede. O som é transcrito neste Mac e não é guardado."; poe NSAppleEventsUsageDescription "O Rasante abre programas a seu pedido."; poe NSScreenCaptureUsageDescription "O Rasante olha a tela quando você pede algo."
pl "Delete :CFBundleURLTypes" 2>/dev/null || true; pl "Add :CFBundleURLTypes array"; pl "Add :CFBundleURLTypes:0 dict"; pl "Add :CFBundleURLTypes:0:CFBundleURLName string Rasante"; pl "Add :CFBundleURLTypes:0:CFBundleURLSchemes array"; pl "Add :CFBundleURLTypes:0:CFBundleURLSchemes:0 string rasante"; pl "Delete :ElectronAsarIntegrity" 2>/dev/null || true
for h in "" " (GPU)" " (Plugin)" " (Renderer)"; do H="$A/Contents/Frameworks/Electron Helper$h.app"; [ -d "$H" ] || continue; mv "$H/Contents/MacOS/Electron Helper$h" "$H/Contents/MacOS/Rasante Helper$h"; P="$H/Contents/Info.plist"; poe CFBundleExecutable "Rasante Helper$h"; poe CFBundleName "Rasante Helper$h"; poe CFBundleIdentifier br.com.rasante.app.helper; mv "$H" "$A/Contents/Frameworks/Rasante Helper$h.app"; done

echo "== assinatura"; find "$R/app/python" \( -name "*.so" -o -name "*.dylib" \) -print0 | xargs -0 -n 50 codesign --force -s - 2>/dev/null; codesign --force -s - "$R/app/python/bin/python3.13"; codesign --force --deep -s - "$A"; codesign --verify --deep --strict "$A" && echo "assinatura íntegra (sem conta da Apple)"
cp -R "$A" "$SAIDA/"; D="$T/dmg"; mkdir "$D"; mv "$A" "$D/"; ln -s /Applications "$D/Aplicativos"; cp "$RAIZ/mac/COMO-INSTALAR.txt" "$D/"
hdiutil create -quiet -volname Rasante -srcfolder "$D" -ov -format ULFO "$SAIDA/Rasante-$VERSAO-mac-$NOME.dmg"; ls -lh "$SAIDA"/*.dmg; shasum -a 256 "$SAIDA"/*.dmg
