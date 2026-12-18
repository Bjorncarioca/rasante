"""Quem está falando: se é voz de gente (ventilador, batida e teclado não são) e se é a voz DELA (a TV e quem está ao lado não são). Dois modelos abertos pequenos, no processador, sem internet.
Voz de gente: Silero VAD 6.2 (MIT), 0,4 ms a cada 32 ms de som. De quem é a voz: CAM++ da 3D-Speaker (Apache 2.0), 35 ms para 2 s de som. Medido em 15/12/2026 contra 21 vozes: em 2 s de fala, a da pessoa dá de
0,50 para cima e as outras até 0,33; em 0,5 s já se misturam. Do cadastro guarda-se só a «assinatura» (192 números), nunca o som. Cada microfone muda a voz: cadastrada no do PC, no do notebook a dela dava 0,37
(medido em 16/12/2026). Por isso cada «Rasante, ativar» ensina a voz dela naquele microfone."""
import json, os, threading
from pathlib import Path
import numpy as np

MODELOS = Path(os.environ.get("RASANTE_MODELOS") or Path(__file__).resolve().parent.parent / "modelos")
TAXA = 16000


def _sessao(arquivo, linhas):
    import onnxruntime as ort
    o = ort.SessionOptions(); o.intra_op_num_threads = linhas; o.inter_op_num_threads = 1; o.log_severity_level = 3
    return ort.InferenceSession(str(MODELOS / arquivo), o, providers=["CPUExecutionProvider"])


class Gente:
    """A chance de haver voz humana no som, de 0 a 1. Recebe os pedaços do microfone na ordem."""
    _m, _trava = None, threading.Lock()

    def __init__(self):
        with Gente._trava:
            Gente._m = Gente._m or _sessao("silero/silero.onnx", 1)
        self.resto, self.antes, self.estado, self.p = np.zeros(0, np.float32), np.zeros(64, np.float32), np.zeros((2, 1, 128), np.float32), 0.0

    def __call__(self, bloco):
        self.resto = np.concatenate([self.resto, bloco])
        while len(self.resto) >= 512:
            x, self.resto = self.resto[:512], self.resto[512:]
            s, self.estado = self._m.run(None, {"input": np.concatenate([self.antes, x])[None].astype(np.float32), "state": self.estado, "sr": np.array(TAXA, np.int64)}); self.antes = x[-64:]; self.p = float(s[0, 0])
        return self.p


def aparar(pcm, folga=1600):
    """Só o miolo falado: o silêncio das pontas não é voz de ninguém."""
    if len(pcm) < 3200:
        return pcm
    e = np.sqrt(np.mean(pcm[:len(pcm) // 320 * 320].reshape(-1, 320) ** 2, 1)); alto = np.flatnonzero(e > .25 * np.percentile(e, 90))
    return pcm[max(0, alto[0] * 320 - folga):alto[-1] * 320 + 320 + folga] if len(alto) else pcm


class Dono:
    """A voz cadastrada. `outra(pcm)` só diz que sim com certeza: na dúvida, é ela."""
    _m, _p, _trava = None, None, threading.Lock()
    LIMITES = ((.8, .24), (1.2, .30), (2.0, .36))             # (a partir de quantos segundos, abaixo de que nota é outra pessoa)
    JANELA, ELA = int(1.6 * TAXA), .33                        # um segundo e meio de som já diz de quem é a voz, mesmo com conversa por trás (medido em 16/12/2026 com 15 pessoas: 96 em 100)
    ESTRITO = .6, .20                                         # com uma pergunta esperando o «pode»: a resposta de 0,6 s para cima se confere. Mais curta que isso não dá para saber de quem é (o «pode» dela tem 0,3 s, e era SEMPRE recusado: ela repetia cinco vezes, 18/12/2026): vale quem falou por último (`Ouvido._conhecer`)

    def __init__(self, arquivo=""):
        self.arquivo, self.perfil, self.mexeu, self.mic, self.mics = Path(arquivo) if arquivo else None, None, False, "", {}      # `mics`: nome do microfone → (quantas amostras, a soma delas)
        try:
            d = json.loads(self.arquivo.read_text(encoding="utf-8")); p = np.array(d["voz"], np.float32); self.perfil = p / np.linalg.norm(p) if p.shape == (192,) and np.linalg.norm(p) > 0 else None
            self.mics = {str(k): (int(x["n"]), v) for k, x in (d.get("mics") or {}).items() if (v := np.array(x["v"], np.float32)).shape == (192,)}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass

    @classmethod
    def assinatura(cls, pcm):
        with cls._trava:
            if cls._m is None:
                from onnx_asr.preprocessors.numpy_preprocessor import KaldiPreprocessorNumpy
                cls._p, cls._m = KaldiPreprocessorNumpy("wespeaker"), _sessao("pessoa/pessoa.onnx", 2)
        f, _ = cls._p(pcm[None].astype(np.float32), np.array([len(pcm)], np.int64)); v = cls._m.run(None, {"x": (f - f.mean(1, keepdims=True)).astype(np.float32)})[0][0]
        return v / max(float(np.linalg.norm(v)), 1e-9)

    def cadastrar(self, frases):
        """De umas três frases. Devolve None se deu certo, ou o que dizer a ela."""
        boas = [x for x in (aparar(f) for f in frases) if len(x) >= 1.2 * TAXA]
        if len(boas) < 2:
            return "Ouvi pouco. Fale as frases inteiras, perto do microfone."
        v = [self.assinatura(x) for x in boas]; junta = sum(v); junta = junta / np.linalg.norm(junta)
        if min(float(x @ junta) for x in v) < .45:
            return "As frases saíram diferentes demais. Tente de novo, sem barulho nem outra pessoa falando."
        self.perfil, self.mexeu, self.mics = junta, True, {}; self.gravar(); return None

    def gravar(self):
        if self.arquivo and self.perfil is not None and self.mexeu:
            self.arquivo.parent.mkdir(parents=True, exist_ok=True); p = lambda v: [round(float(x), 5) for x in v]; self.arquivo.write_text(json.dumps({"voz": p(self.perfil), **({"mics": {k: {"n": n, "v": p(v)} for k, (n, v) in self.mics.items()}} if self.mics else {})}), encoding="utf-8"); self.mexeu = False

    def _parecida(self, v, firme=False):
        """O quanto esta assinatura é a dela, contando o que já se aprendeu deste microfone. `firme`: vai autorizar algo, e uma amostra ou duas não bastam."""
        n, s = self.mics.get(self.mic, (0, None)); nota = float(v @ self.perfil)
        if n < (4 if firme else 1):
            return nota
        m = self.perfil + s / max(float(np.linalg.norm(s)), 1e-9); return max(nota, float(v @ m) / max(float(np.linalg.norm(m)), 1e-9))

    def nota(self, pcm):
        """De -1 a 1, o quanto a voz deste som é a dela. None: não há cadastro, ou o som é curto demais para saber."""
        x = aparar(pcm); return float(self._parecida(self.assinatura(x[:6 * TAXA]))) if self.perfil is not None and len(x) >= .8 * TAXA else None

    def recorte(self, pcm, janela=int(.8 * TAXA), passo=TAXA // 5):
        """Só o pedaço em que é ela quem fala: com mais de 0,8 s da conversa dos outros na frente, o transcritor escreve os outros e esquece dela (medido em 17/12/2026: de 94 para 67 em 100)."""
        if self.perfil is None or len(pcm) < janela + 2 * passo:
            return pcm
        n = self._em_lote([pcm[i:i + janela] for i in range(0, len(pcm) - janela + 1, passo)]); quente = np.flatnonzero(n >= .55 * n.max())
        de, ate = max(0, int(quente[0]) * passo + TAXA // 20), int(quente[-1]) * passo + 3 * TAXA // 4; return pcm[de:ate] if n.max() >= .3 and ate - de >= TAXA // 2 else pcm

    def _em_lote(self, pcms):
        """As notas de vários pedaços do mesmo tamanho, de uma vez."""
        self.assinatura(pcms[0]); f = [Dono._p(x[None].astype(np.float32), np.array([len(x)], np.int64))[0] for x in pcms]
        v = Dono._m.run(None, {"x": np.concatenate([a - a.mean(1, keepdims=True) for a in f]).astype(np.float32)})[0]; return np.array([self._parecida(a / max(float(np.linalg.norm(a)), 1e-9)) for a in v])

    def ensinar(self, pcm):
        """Ela acabou de chamar pelo nome: é a voz dela NESTE microfone. Guarda-se a soma das assinaturas, e as novas pesam mais que as velhas."""
        x = aparar(pcm)
        if self.perfil is None or not self.mic or len(x) < .8 * TAXA:
            return
        n, s = self.mics.get(self.mic, (0, np.zeros(192, np.float32))); self.mics[self.mic] = min(n + 1, 99), (s if n < 12 else s * 11 / 12) + self.assinatura(x[:6 * TAXA]); self.mexeu = True

    def outra(self, pcm, estrito=False):
        """É com certeza a voz de outra pessoa? Sem cadastro, ou com fala curta demais para saber: False. `estrito`: a resposta vai autorizar algo (enviar, pagar, apagar)."""
        if self.perfil is None:
            return False
        x = aparar(pcm); dura = len(x) / TAXA; limite = max((n for s, n in self.LIMITES if dura >= s), default=None)
        if estrito:
            limite = limite or (self.ESTRITO[1] if dura >= self.ESTRITO[0] else None)
        if limite is None:
            return False
        v = self.assinatura(x[:6 * TAXA]); n = self._parecida(v, estrito); self.ultima = round(n, 2)
        if float(v @ self.perfil) > .55 and len(x) >= 1.2 * TAXA:                   # é ela, sem dúvida: a assinatura acompanha o microfone e o dia, bem devagar
            p = .97 * self.perfil + .03 * v; self.perfil, self.mexeu = p / np.linalg.norm(p), True
        return n < limite
