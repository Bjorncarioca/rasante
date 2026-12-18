"""O microfone sem o som do próprio computador. Quem tira o eco é a casca (o cancelador do Chromium, o mesmo das chamadas de vídeo): ela sabe o que está saindo da caixa de som, apaga isso e manda o resto.
Medido em 18/12/2026 no notebook, com ele falando alto: no microfone cru, 89% do tempo parecia gente falando e a frase dela saía misturada com a dele; aqui, 0%, e a frase dela sai inteira. Vídeo e música de outro programa também somem.
Começa pelo microfone cru, que abre em 50 ms (ela aperta o atalho e já fala), e troca sozinho quando o limpo chega. Se o limpo parar, volta ao cru: ouvir com eco é melhor que não ouvir."""
import base64, queue, sys, threading, time
import numpy as np
from . import microfone


class Limpo:
    """Para quem usa, é um `microfone.Microfone`. `limpo` diz se o som de agora já vem sem eco: é isso que libera ouvir enquanto ele fala."""
    PROVA, SUMIU = 12, 1.5                                     # pedaços de 20 ms seguidos até confiar nele; segundos sem som nenhum até desistir

    def __init__(self, enviar, preferido="", cru=None):
        self.enviar, self.preferido, self.novo_cru = enviar, preferido, cru or microfone.Microfone
        self.cru, self.fila, self.limpo, self.fim, self.ultimo, self.modo = self.novo_cru(preferido), queue.Queue(), False, threading.Event(), 0.0, ""

    def iniciar(self):
        self.cru.iniciar(); self.enviar("mic", ligar=True, qual=self.preferido)

    def chegou(self, m):
        """A casca mandou som (base64, 16 bits, 16 kHz), ou contou em que modo abriu."""
        if m.get("modo"):
            self.modo = str(m["modo"]); return
        try:
            x = np.frombuffer(base64.b64decode(m.get("b") or ""), "<i2").astype(np.float32) / 32768
        except (ValueError, TypeError):
            return
        if len(x) and not self.fim.is_set():
            self.fila.put(x); self.ultimo = time.perf_counter()

    def ler(self, espera=.1):
        if self.limpo:
            try:
                return self.fila.get(timeout=espera)
            except queue.Empty:
                if time.perf_counter() - self.ultimo > self.SUMIU and not self.fim.is_set():      # a casca caiu, ou o aparelho saiu da tomada
                    print("microfone: o som limpo parou, voltei ao cru", file=sys.stderr); self.limpo = False
                    try:
                        self.cru = self.novo_cru(self.preferido); self.cru.iniciar(); self.enviar("mic", ligar=True, qual=self.preferido)
                    except OSError as e:
                        print("microfone:", e, file=sys.stderr); self.ultimo = time.perf_counter(); self.limpo = True
                return None
        if self.fila.qsize() >= self.PROVA and time.perf_counter() - self.ultimo < .3:
            velho, self.cru, self.limpo = self.cru, None, True
            while self.fila.qsize() > 3:                       # o que já se ouviu pelo cru não se ouve de novo
                self.fila.get_nowait()
            threading.Thread(target=velho.encerrar, daemon=True).start(); return self.fila.get(timeout=espera)
        return self.cru.ler(espera)

    def encerrar(self):
        if self.fim.is_set():
            return
        self.fim.set(); self.enviar("mic", ligar=False)
        if self.cru:
            self.cru.encerrar()
