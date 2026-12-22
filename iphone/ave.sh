#!/bin/sh
# Põe dentro do aplicativo a mesma ave do computador e do Android. Uso: ave.sh PASTA_DE_DESTINO
set -e
AQUI="$(cd "$(dirname "$0")/.." && pwd)"; mkdir -p "$1/fontes"
for f in rasante.js rasante.css ligar.js tocador.js; do cp "$AQUI/interface/camada/$f" "$1/"; done
cp "$AQUI/interface/camada/fontes/"*.woff2 "$1/fontes/"
for f in celular.html celular.css ponte-celular.js pronta.js; do cp "$AQUI/celular/app/src/main/assets/$f" "$1/"; done
