"""Quem fala, com vozes de verdade: cadastra a voz do primeiro arquivo e mede quanto dela passa e quanto das outras é barrado, pela mesma regra do programa. Precisa do ffmpeg e do modelo em modelos/pessoa.
   python -X utf8 provas/quem_fala.py minha-voz.wav outra1.m4a outra2.mp3 …      (a sua: 30 s ou mais, falando normal)"""
import os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante.vozes import Dono


def som(p, de=0, ate=180):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(de), "-i", p, "-t", str(ate), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout, "<i2").astype(np.float32) / 32768


def pedacos(a, s):
    """Trechos de `s` segundos em que há voz."""
    n = int(s * 16000); return [x for x in (a[i:i + n] for i in range(0, len(a) - n, n)) if np.sqrt(np.mean(x * x)) > .5 * np.sqrt(np.mean(a * a))]


def medir(minha, outras):
    d = Dono(); nao = d.cadastrar(pedacos(minha[:12 * 16000], 3.5)[:3])
    if nao:
        print("o cadastro não aceitou:", nao); return 1
    perfil, ruim = d.perfil.copy(), 0; print(f"{'fala de':>8} | a sua passa | outras barradas | com pergunta na tela: a sua passa, outras barradas")
    for s in (.5, .8, 1.2, 2, 3):
        c = []
        for estrito in (False, True):
            minhas = [not d.outra(x, estrito) for x in pedacos(minha[12 * 16000:], s)[:80]]; d.perfil = perfil.copy(); delas = [d.outra(x, estrito) for a in outras for x in pedacos(a, s)[:8]]; d.perfil = perfil.copy(); c += [100 * np.mean(minhas), 100 * np.mean(delas)]
        print(f"{s:>6} s | {c[0]:>10.0f}% | {c[1]:>14.0f}% | {c[2]:>10.0f}%, {c[3]:.0f}%"); ruim += s >= 1.2 and (c[0] < 95 or c[1] < 90) or c[2] < 75 or c[3] < 90
    print("OK" if not ruim else "abaixo do esperado"); return int(bool(ruim))


if __name__ == "__main__":
    sys.exit(medir(som(sys.argv[1]), [som(p, 60 if p.endswith(".m4a") else 0) for p in sys.argv[2:]]))
