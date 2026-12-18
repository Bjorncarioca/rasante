"""O ouvido com barulho: comandos falados por cima de ventilador, batidas e conversa ao fundo, e o barulho sozinho.   python -X utf8 provas/barulho.py <pasta dos comandos> [som de conversa .wav 16 kHz]
Compara o corte só por volume (como era até 15/12/2026) com o que só abre para voz de gente. Roda na velocidade da máquina, sem microfone."""
import glob, os, re, sys, time, wave
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from rasante import comandos, idioma, reflexos
from rasante.ouvidos import TAXA, Corte, Fala
from rasante.travas import liso
from rasante.vozes import Gente

G = np.random.default_rng(11); L = lambda t: re.sub(r"[^a-z0-9 ]", "", liso(t)).strip()


def som(a):
    w = wave.open(a); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768; x = x[::w.getnchannels()]; r = w.getframerate(); return x if r == TAXA else np.interp(np.arange(0, len(x), r / TAXA), np.arange(len(x)), x).astype(np.float32)


def rosa(n):
    """Ventilador: o chiado com mais grave que agudo, e o giro por cima."""
    f = np.fft.rfft(G.normal(0, 1, n)); f /= np.maximum(1, np.arange(len(f))) ** .5; x = np.fft.irfft(f, n); x /= np.abs(x).std() * 3; return (x * (1 + .25 * np.sin(2 * np.pi * 7 * np.arange(n) / TAXA))).astype(np.float32)


def batidas(n):
    x = np.zeros(n, np.float32)
    for i in range(0, n - 3000, 9000):
        j = i + int(G.integers(0, 5000)); k = max(0, min(3000, n - j)); x[j:j + k] += (G.normal(0, 1, k) * np.exp(-np.arange(k) / 350)).astype(np.float32)
    return x


def ouvir(x, gente):
    """[(texto, quando a frase fechou em s)]"""
    c, saiu = Corte(gente=Gente() if gente else None), []
    for i in range(0, len(x) - 319, 320):
        r = c.alimentar(x[i:i + 320])
        if r is not None and not isinstance(r, str):
            t = Fala.escrever(r); certo = None
            if t and not reflexos.ler(t, type("P", (), {"achar": staticmethod(lambda d: None)}), True)[0] and (cs := comandos.candidatos(t)):
                certo = Fala.comando(cs)[0]
            saiu.append((certo or t, i / TAXA))
    return [(t, q) for t, q in saiu if t and idioma.portugues(t)]


pasta = sys.argv[1]; frases = open(pasta + "/frases.txt", encoding="utf-8").read().split("\n"); arqs = sorted(glob.glob(pasta + "/*.wav"))[::int(os.environ.get("PULO", 1))]; conversa = som(sys.argv[2]) if len(sys.argv) > 2 else None
cenas = {"sala quieta": lambda n: G.normal(0, .0008, n).astype(np.float32), "ventilador": lambda n: .02 * rosa(n), "ventilador forte": lambda n: .05 * rosa(n), "batidas na mesa": lambda n: .25 * batidas(n)}
if conversa is not None:
    cenas["conversa ao fundo"] = lambda n: (lambda i: .12 * conversa[i:i + n])(int(G.integers(0, len(conversa) - n)))
Fala.carregar()
for nome, fundo in cenas.items():
    if os.environ.get("CENA", "") not in nome: continue
    for gente in (False, True):
        certos, atraso = 0, []
        for a in arqs:
            x = som(a); x = np.concatenate([np.zeros(int(1.2 * TAXA), np.float32), x, np.zeros(int(1.2 * TAXA), np.float32)]); x = x + fundo(len(x)); s = ouvir(x, gente); certos += any(L(t) == L(frases[int(os.path.basename(a)[:2])]) for t, _ in s)
        so = fundo(60 * TAXA); t0 = time.perf_counter(); falsas = ouvir(so, gente)
        print(f"{nome:18} {'só gente ' if gente else 'por volume'}: {certos}/{len(arqs)} comandos · um minuto só de barulho: {len(falsas)} frases {[t[:40] for t, _ in falsas[:4]]} ({time.perf_counter() - t0:.1f} s de máquina)", flush=True)
