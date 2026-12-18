"""Faz a «pessoa» das provas: frases ditas por uma voz do computador, no formato do microfone (16 kHz).   python provas/fazer_fala.py <pasta> <voz> "nome=texto" …"""
import os, sys, wave
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from rasante.fala import Boca
b = Boca(lambda *a, **k: None, dict); voz = next(v["id"] for v in b.sistema().lista() if v["nome"] == sys.argv[2])
for x in sys.argv[3:]:
    nome, _, texto = x.partition("="); s, taxa = b._som(voz, texto, 1.0); s = s.astype(np.float32); y = np.interp(np.arange(0, len(s), taxa / 16000), np.arange(len(s)), s); n = np.abs(y) > 200; y = y[max(0, n.argmax() - 1600):len(y) - n[::-1].argmax() + 1600]
    with wave.open(os.path.join(sys.argv[1], nome + ".wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(y.astype("<i2").tobytes())
