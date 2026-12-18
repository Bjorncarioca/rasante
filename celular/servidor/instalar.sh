#!/usr/bin/env bash
# Instala ou atualiza o motor do celular nesta máquina. Uso: instalar.sh PACOTE.tar   (como root). Guarda a versão anterior em /opt/rasante/antes.
set -euo pipefail
id rasante >/dev/null 2>&1 || useradd --system --home-dir /var/lib/rasante --shell /usr/sbin/nologin rasante
install -d -m 755 /opt/rasante; install -d -m 700 /etc/rasante; [ -f /etc/rasante/gestao.env ] && chmod 600 /etc/rasante/gestao.env; N=$(mktemp -d /opt/rasante/nova.XXXX); tar --no-same-owner -xf "$1" -C "$N"; chown -R root:root "$N"; chmod -R a+rX,go-w "$N"
[ -x /opt/rasante/venv/bin/python ] || python3 -m venv /opt/rasante/venv
/opt/rasante/venv/bin/pip install -q --disable-pip-version-check -r "$N/celular/servidor/requisitos.txt"
(cd "$N" && /opt/rasante/venv/bin/python -B -X utf8 -c "import rasante.celular as c; c._instrucoes()")
install -m 644 "$N/celular/servidor/rasante-celular.service" /etc/systemd/system/rasante-celular.service
rm -rf /opt/rasante/antes; [ -d /opt/rasante/atual ] && mv /opt/rasante/atual /opt/rasante/antes; mv "$N" /opt/rasante/atual
systemctl daemon-reload; systemctl enable -q rasante-celular; systemctl restart rasante-celular; sleep 2; systemctl is-active rasante-celular
