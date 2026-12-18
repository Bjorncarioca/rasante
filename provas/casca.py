"""Abre e fecha a casca de prova (a camada de verdade, sem motor)."""
import json, os, subprocess, time
from rasante.canal import Canal
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def abrir(modo):
    dados = os.path.join(os.environ["TEMP"], "rasante-prova-" + modo); porta = os.path.join(dados, "prova-porta.json")
    if os.path.exists(porta): os.remove(porta)
    p = subprocess.Popen([os.path.join(R, "interface/camada/node_modules/electron/dist/electron.exe"), os.path.join(R, "interface/camada"), "--user-data-dir=" + dados], env={**os.environ, "RASANTE_PROVA": modo})
    fim = time.time() + 20
    while not os.path.exists(porta) and time.time() < fim: time.sleep(.1)
    d = json.load(open(porta)); rec = []; c = Canal(d["porta"], d["senha"], rec.append); time.sleep(1.2)
    return p, c, rec


def fechar(p, c):
    c.fechar(); p.terminate(); p.wait(8); subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True); time.sleep(.6)
