"""Quanto tempo passa entre a pessoa calar e o texto estar pronto, com fala gravada no ritmo do relógio.   .venv/Scripts/python -X utf8 provas/ouvido.py arquivo.wav…"""
import os, statistics as st, sys, time, wave
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from rasante.microfone import Arquivo
from rasante.ouvidos import Ouvido
for a in sys.argv[1:]:
    w = wave.open(a); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768; x = x[::w.getnchannels()]; n = int(len(x) * 16000 / w.getframerate()); x = np.interp(np.arange(n) * w.getframerate() / 16000, np.arange(len(x)), x).astype(np.float32)
    x = np.concatenate([np.random.default_rng(1).normal(0, .0008, 8000).astype(np.float32), x, np.random.default_rng(2).normal(0, .0008, 16000).astype(np.float32)]); ev, t0 = [], time.perf_counter()
    o = Ouvido(Arquivo(x), ao_ouvir=lambda t, f: ev.append((time.perf_counter() - t0, f, t))); t0 = time.perf_counter(); o.iniciar(); time.sleep(len(x) / 16000 + .6); o.fechar()
    prim = next((e for e in ev if not e[1]), None); print(f"\n{os.path.basename(a)} ({len(x)/16000:.1f} s): {sum(not e[1] for e in ev)} parciais, 1ª palavra na tela {prim[0]:.2f} s"); print("  frases:", [e[2] for e in ev if e[1]]); print("  calou → texto pronto:", [f"{1000*t:.0f} ms" for t in o.tempos])
