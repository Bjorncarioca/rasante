"""Só nas provas: troca o microfone por arquivos de som deixados numa pasta (RASANTE_MIC_FALSO). O resto do programa é o de verdade."""
import os, sys
P = os.environ.get("RASANTE_MIC_FALSO")
if P and "rasante.motor" in " ".join(sys.orig_argv):
    sys.path.insert(0, os.getcwd())
    import time, wave
    if os.environ.get("RASANTE_PILHA"):                        # onde cada linha do motor está, a cada 20 s
        import faulthandler; faulthandler.dump_traceback_later(20, repeat=True, file=open(os.environ["RASANTE_PILHA"], "w")); sys.stderr = open(os.environ["RASANTE_PILHA"] + ".err", "w", buffering=1, encoding="utf-8")
    import numpy as np
    from rasante import microfone

    class Falso:
        """Silêncio de sala; `fala.wav` entra assim que aparece; `fundo.wav`, se existir, toca sem parar por baixo."""
        def __init__(self, nome=""): self.r, self.t, self.som, self.pos, self.fundo, self.pf = np.random.default_rng(3), None, None, 0, None, 0
        def iniciar(self): self.t = time.perf_counter()
        def encerrar(self): pass

        def _abrir(self, f):
            try:
                with wave.open(f) as w: x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
                return x if len(x) else None
            except (OSError, EOFError, wave.Error): return None

        def ler(self, espera=.1):
            self.t += .02; f = self.t - time.perf_counter(); f > 0 and time.sleep(f); b = self.r.normal(0, .0008, 320).astype(np.float32); arq, fun = os.path.join(P, "fala.wav"), os.path.join(P, "fundo.wav")
            if self.som is None and os.path.exists(arq):
                self.som, self.pos = self._abrir(arq), 0
                try: os.remove(arq)
                except OSError: self.som = None
            if os.path.exists(fun):
                self.fundo = self.fundo if self.fundo is not None else self._abrir(fun)
                if self.fundo is not None: p = self.fundo[self.pf:self.pf + 320]; b[:len(p)] += p; self.pf = (self.pf + 320) % max(1, len(self.fundo) - 320)
            else: self.fundo = None
            if self.som is not None:
                p = self.som[self.pos:self.pos + 320]; self.pos += 320; b[:len(p)] += p
                if self.pos >= len(self.som): self.som = None
            return b
    microfone.Microfone, microfone.listar = Falso, lambda: ["Microfone de prova"]
    from rasante import chamado
    chamado.largado_ha.__code__ = (lambda: 0.0).__code__      # a prova roda com a máquina largada; para ela, há alguém por perto
