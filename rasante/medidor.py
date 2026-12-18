"""O que a ave sente da voz: volume, graves e agudos, umas 40 vezes por segundo, direto do microfone. Só números saem daqui; o som não."""
import numpy as np

TAXA = 16000
JANELA = 512                                                  # 32 ms


class Medidor:
    def __init__(self):
        self.resto, self.chao = np.zeros(0, np.float32), -55.0
        self.h = np.hanning(JANELA); f = np.fft.rfftfreq(JANELA, 1 / TAXA)
        self.graves, self.agudos, self.voz = (f > 80) & (f < 350), (f > 2000) & (f < 6000), (f > 80) & (f < 6000)

    def medir(self, pcm):
        """[{volume, graves, agudos}] de cada janela que entrou. O volume é relativo ao ruído da sala, que ele aprende sozinho: sala barulhenta não deixa a ave agitada."""
        x = np.concatenate([self.resto, pcm]); saida = []
        while len(x) >= JANELA:
            j, x = x[:JANELA], x[JANELA - 128:] if len(x) >= JANELA * 2 else x[JANELA:]
            db = 20 * np.log10(max(float(np.sqrt(np.mean(j * j))), 1e-6))
            self.chao += (db - self.chao) * (.08 if db < self.chao else .0015)
            e = np.abs(np.fft.rfft(j * self.h)) ** 2; t = float(e[self.voz].sum()) + 1e-12
            vol = float(np.clip((db - self.chao - 6) / 34, 0, 1))
            saida.append({"volume": round(vol, 3), "graves": round(min(1., float(e[self.graves].sum()) / t) * vol, 3), "agudos": round(min(1., 3 * float(e[self.agudos].sum()) / t) * vol, 3)})
        self.resto = x
        return saida
