"""O ouvido. Transcreve ENQUANTO a pessoa fala (modelo aberto Parakeet, só no processador: 3 s de fala em ~85 ms, medido em 15/12/2026) e entrega a frase fechada logo depois da pausa. Nada vai para o disco."""
import os, queue, sys, threading, time, traceback
from pathlib import Path
import numpy as np
from . import travas
from .comandos import FIXOS, Pontos
from .medidor import Medidor
from .oracoes import Oracoes, ditado, e_ordem, fechou
from .pressa import Pressa
from .vozes import aparar

TAXA = 16000
PASTA = os.environ.get("RASANTE_VOZ") or str(Path(__file__).resolve().parent.parent / "modelos" / "parakeet")
JANELA, CURTA, ELA, OUTRA = 8 * TAXA // 5, 7 * TAXA // 5, .33, .2      # 1,6 s de som dizem de quem é a voz, mesmo com conversa por trás; nota baixa: ela mal começou, e 1,4 s guardam o começo; nota para ser ela; nota para ser claramente outra pessoa
ANTES, PAUSA_MS, MAXIMO_S = 8000, 280, 14                       # guarda 0,5 s de antes da voz: o detector de gente leva até 0,2 s para ter certeza, e o começo da palavra já passou
DITADO_MS, DITADO_S = 2200, 45                                  # ditando um texto dela, a frase só fecha com 2,2 s calada: entre um item e outro do lembrete ela pensava 1,5 a 2,7 s (20/12/2026); e cabe um recado comprido


class Fala:
    """O modelo, carregado uma vez por processo."""
    _m, _p, som, _trava = None, None, None, threading.Lock()

    @classmethod
    def carregar(cls):
        with cls._trava:
            if cls._m is None:
                import onnx_asr, onnxruntime as ort
                o = ort.SessionOptions(); o.intra_op_num_threads = min(8, max(2, (os.cpu_count() or 4) // 2))
                cls._m = onnx_asr.load_model("nemo-parakeet-tdt-0.6b-v3", PASTA, quantization="int8", sess_options=o, providers=["CPUExecutionProvider"]); cls._m.recognize(np.zeros(TAXA, np.float32), sample_rate=TAXA)
        return cls._m

    @classmethod
    def escrever(cls, pcm):
        """O texto. Guarda em `som` o que o modelo ouviu, para a segunda pergunta (`comandos.py`) sem ouvir de novo."""
        with Pressa():
            m = cls.carregar().asr; e, n = m._encode(*m._preprocessor(pcm[None], np.array([len(pcm)], np.int64))); e = e[0][:n[0]]
            pecas = list(next(m._decoding(e[None], np.array([len(e)])))[0]); cls.som = e, pecas
        return travas.com_nome(" ".join(m._decode_tokens(pecas, None, None).text.split()))

    @classmethod
    def comando(cls, frases):
        """Das frases conhecidas, (a que o último som é, a que ele lembra)."""
        if cls._p is None:
            cls._p = Pontos(cls.carregar().asr)
        return cls._p.escolher(*cls.som, frases)


class Corte:
    """Onde há voz. Aprende o ruído da sala e não confunde estalo com fala. Puro: recebe som, devolve o que aconteceu. `gente(bloco)` = a chance de ser voz humana (`vozes.Gente`); sem ele, vale só o volume."""

    def __init__(self, pausa_ms=PAUSA_MS, gente=None):
        self.gente, self.sumiu, self.base = gente, 0, pausa_ms / 20; self.pausa, self.chao, self.buf, self.voz, self.mudo, self.n, self.calibra = pausa_ms / 20, -60.0, np.zeros(0, np.float32), 0, 0, 0, []
        self.nivel = None                                       # a altura da voz dela, em dB, quando há mais gente falando: o que é bem mais baixo que isso já é dos outros
        self.calada = self.base                                 # quantos blocos calados havia no fim da última frase fechada: a pausa do ditado (2,2 s) já voltou à curta quando o resto do ouvido pergunta onde a voz acabou

    def alimentar(self, bloco):
        """None, 'comecou', 'falando', 'pausa' (calou agora há pouco) ou um array: a frase fechada."""
        db = 20 * np.log10(max(float(np.sqrt(np.mean(bloco * bloco))), 1e-6))
        if len(self.calibra) < 12:
            self.calibra.append(db); self.chao = min(-38.0, max(-72.0, float(np.percentile(self.calibra, 25))))
        falando = self.n > 0
        if self.gente:
            self.sumiu = 0 if self.gente(bloco) >= (.35 if falando else .5) else self.sumiu + 1
        alto = (self.sumiu == 0 or falando and self.sumiu <= 8) and db > self.chao + (7 if falando else 10)      # o ventilador que ligou agora é alto, mas não é gente: o chão sobe até ele. Uma batida por cima da voz a encobre por um instante (0,16 s): a frase continua
        if falando and self.nivel is not None:
            alto = alto and db > self.nivel - 8.5
        if not falando:
            self.chao += (db - self.chao) * (.1 if db < self.chao else .004 if not alto else 0); self.chao = min(-32.0, max(-75.0, self.chao))
            self.buf = np.concatenate([self.buf, bloco])[-ANTES - len(bloco):]; self.voz = self.voz + 1 if alto else max(0, self.voz - 1)
            if self.voz < 4:
                return None
            self.n, self.mudo, self.pausa, self.maximo = self.voz, 0, self.base, MAXIMO_S      # frase nova começa com a pausa curta: um «está ditando» que chegou atrasado, da frase de antes, não vale para esta
            return "comecou"
        self.buf = np.concatenate([self.buf, bloco]); self.n += alto; self.mudo = 0 if alto else self.mudo + 1
        if self.mudo >= self.pausa + (10 if self.nivel is not None else 0) or len(self.buf) >= self.maximo * TAXA:
            n, calada = self.n, min(self.mudo, self.pausa); frase = self.fechar(); self.calada = calada      # cortada no máximo, ela ainda falava: o silêncio do fim é o que houve, não a pausa
            return frase if n >= 8 else "nada"                  # menos de 0,16 s de som alto é estalo, tosse, tecla
        return "pausa" if self.mudo == 4 else "falando"

    maximo = MAXIMO_S                                         # a conversa dos outros não acaba nunca: corta. A ordem comprida que ela dita tem o dobro (`Ouvido._escrever`): cortada no meio, a IA recebia metade da mensagem

    def ditando(self, sim):
        """Ela está ditando um texto: a frase espera o silêncio comprido e cabe mais. Disse «pronto»: volta à pausa curta, e a frase fecha logo."""
        self.pausa = max(self.base, DITADO_MS / 20) if sim else self.base
        if sim:
            self.maximo = max(self.maximo, DITADO_S)

    def fechar(self, sobra=0):
        """A frase até aqui, sem as últimas `sobra` amostras. A próxima começa do zero."""
        frase = self.buf[:len(self.buf) - sobra]; self.buf, self.n, self.voz, self.mudo, self.nivel, self.maximo, self.pausa, self.calada = np.zeros(0, np.float32), 0, 0, 0, None, MAXIMO_S, self.base, self.base; return frase

    def ficar(self, amostras):
        """Larga o que veio antes: era de outra pessoa."""
        self.buf = self.buf[-amostras:]; self.n = min(max(self.n, 50), len(self.buf) // 320)

    def altura(self, amostras):
        """A altura da voz no último pedaço, em dB."""
        x = self.buf[-amostras:]; x = x[:len(x) // 320 * 320].reshape(-1, 320); return 20 * np.log10(max(float(np.percentile(np.sqrt(np.mean(x * x, 1)), 80)), 1e-6)) if len(x) else -60.0


class Sobressai:
    """Com a ave falando, o cancelador de eco come a palavra de uma sílaba («para», «pode»): o detector de gente não a reconhece, mas ela sobressai no volume. Seis pedaços altos em dez (0,12 s) e a ave se cala: calar à toa por causa de uma tosse custa nada, falar por cima dela custa a paciência (18/12/2026).
    Aprende sozinho o quanto do som da ave ainda vaza nesta sala. Puro: recebe o volume (dB) e o chão de agora, devolve se há alguém por cima."""
    ALTOS, JANELA = 6, 10                                      # medido em três gravações no notebook: 16 de 17 falas dela cortam, inclusive «para», «pode» e «sim»; um corte à toa em 55 s da ave falando sozinha

    def __init__(self):
        self.resto, self.ult = None, []

    def __call__(self, db, chao):
        self.resto = chao + 5 if self.resto is None else self.resto; alto = db > max(chao + 13, self.resto + 9)
        self.resto += (min(db, self.resto + 12) - self.resto) * (.01 if alto else .05); self.ult = [*self.ult, alto][-self.JANELA:]; return sum(self.ult) >= self.ALTOS

    def calou(self):
        self.ult = []


class Ouvido:
    """`fonte` = `microfone.Microfone` ou `microfone.Arquivo`. `falas()` = frases fechadas [(texto, True)]; `parcial()` = o que ela disse até agora na frase aberta."""

    def __init__(self, fonte, ao_medir=None, ao_ouvir=None, pausa_ms=PAUSA_MS, ao_respirar=lambda: None, ao_comecar=lambda: None, conhecidos=lambda texto: (), vale=lambda texto: True, gente=lambda: None, outra=None, calado=lambda: False, ao_barrar=lambda porque: None, decisivo=lambda: False, nota=None, recorte=lambda pcm: pcm, por_cima=None, dele=lambda: False, calar=lambda: None, certo=lambda t: t, eco=lambda t: False, adianta=lambda: False):
        Fala.carregar()
        self.novo_corte = lambda: Corte(pausa_ms, gente()); self.outra, self.calado, self.ao_barrar, self.mudo, self.decisivo = outra, calado, ao_barrar, False, decisivo; self.por_cima = por_cima      # `decisivo()`: há uma pergunta esperando o sim dela. `outra(pcm, estrito)`: é a voz de outra pessoa? `calado()`: ele está ditando no Transcript
        self.nota, self.dela, self.alheia, self.fora, self.ate, self.manda, self.outros, self.melhor, self.ela = nota, 0, 0, 0, 0, "", -99.0, 0.0, -99.0      # `nota(pcm)`: o quanto a voz é a dela. Frase que se sabe dela, frase que começou com outra pessoa, vezes seguidas em que não era mais ela, até que amostra era, o que a linha do microfone tem de fazer, quando se ouviu outra pessoa
        self.dele, self.calar, self.certo, self.eco, self.cortou, self.por_cima_de = dele, calar, certo, eco, False, -1; self.sobressai = Sobressai()      # `dele()`: a ave está falando e o microfone vem sem eco; `calar()`: cala a ave na hora; `certo(texto)`: as palavras no lugar (`vocabulario.py`); `eco(texto)`: é o que a própria ave acabou de dizer?
        self.recorte, self.mistura = recorte, 0                 # `recorte(pcm)`: só o pedaço em que é ela; a frase dela que saiu do meio da conversa
        self.provas, self.frase, self.suspeitas = queue.Queue(), 0, {}      # quem fala é conferido por trás, enquanto ela fala: no fim da frase a resposta já está pronta
        self.fonte, self.corte, self.medidor, self.ao_medir, self.ao_ouvir = fonte, self.novo_corte(), Medidor(), ao_medir, ao_ouvir or (lambda texto, fim: None)
        self.prontas, self.pedidos, self.encerrar, self._parcial, self.calou, self.tempos = queue.Queue(), queue.Queue(), threading.Event(), "", 0.0, []
        self.conhecidos = conhecidos                            # texto torto → as frases que ele pode ser; vazio = já se entende
        self.vale = vale                                        # é português, ou é um nome que ela pode ter dito? Barulho que virou «Yeah» não é pedido
        self.morto = False
        self.adianta, self.oracoes = adianta, Oracoes()         # `adianta()`: pode fazer a primeira ordem da frase enquanto ela diz a segunda?
        self.ao_respirar, self.ao_comecar, self.custo = ao_respirar, ao_comecar, 0.0
        self._respiro = None                                    # (nº, texto): o que ela disse até a respirada de agora; None com ela falando

    # `por_cima_de`: a frase que ela começou com a ave falando. O cancelador de eco mexe na voz dela nesse pedaço, e a assinatura cai um pouco: ali só se recusa quem é claramente outro
    CALA = 10                                                  # blocos de 20 ms com voz até a ave se calar

    def iniciar(self):
        self.fonte.iniciar()
        for f in (self._escutar, self._escrever, *((self._conhecer,) if self.outra else ())):
            threading.Thread(target=self._vigiado, args=(f,), daemon=True).start()

    def _vigiado(self, f):
        """Um erro no meio de uma frase perde a frase, não o ouvido. Se não para de errar, `morto` conta ao motor: ouvir calado é pior que fechar."""
        erros = []
        while not self.encerrar.is_set():
            try:
                f()
            except Exception:
                if self.encerrar.is_set():
                    return
                traceback.print_exc(file=sys.stderr); self._respiro = None
                if f == self._escutar:
                    self.corte = self.novo_corte()
                erros = [t for t in erros if time.perf_counter() - t < 20] + [time.perf_counter()]
                if len(erros) >= 5:
                    self.morto = True; return
                time.sleep(.05)

    def _conhecer(self):
        while not self.encerrar.is_set():
            try:
                frase, pcm, ate = self.provas.get(timeout=.2)
            except queue.Empty:
                continue
            try:
                if ate:
                    self._no_meio(frase, self.nota(pcm), ate)
                else:
                    s = self.outra(pcm, self.decisivo()) and not (frase == self.por_cima_de and self.nota and (self.nota(pcm) or 1) >= OUTRA); agora = time.perf_counter()
                    if not s and self.nota and len(pcm) < 1.6 * TAXA and len(aparar(pcm)) < .8 * TAXA:      # curta demais para saber: é de quem estava falando agora há pouco
                        s = self.ela < self.outros and agora - self.outros < (20 if self.decisivo() else 8)
                    elif s:
                        self.outros = agora
                    elif len(pcm) > 1.6 * TAXA:
                        self.ela = agora
                    self.suspeitas[frase] = s
            finally:
                self.provas.task_done()

    def _no_meio(self, frase, nota, ate):
        """Gente falando sem parar em volta: a frase não acaba em silêncio. De meio em meio segundo olha-se só o último segundo e meio, e é assim que se acha onde a voz dela começou e onde parou (a mesma regra do celular, 16/12/2026)."""
        if frase != self.frase or nota is None:
            return
        sua = self.dela == frase
        if nota >= max(ELA, .6 * self.melhor if sua else 0):
            self.fora, self.ate, self.ela, self.melhor = 0, ate, time.perf_counter(), max(nota, self.melhor if sua else 0)
            if not sua and not self.manda:
                self.manda = "corta" if self.alheia == frase else "dela"
        elif sua or nota < OUTRA:
            self.outros = time.perf_counter()
            if sua:
                self.fora += 1 if nota > .4 * self.melhor else 2; self.manda = "acaba" if self.fora >= 2 else self.manda
            else:
                self.alheia = frase; self.suspeitas[frase] = True

    def _e_ela(self, frase):
        """Com a frase ainda aberta, já se sabe que a voz é a dela? Sem cadastro de voz, é. Na dúvida, não se adianta nada: espera-se a frase acabar, como sempre."""
        return not self.outra or self.dela == frase and not self.suspeitas.get(frase)

    def _estranha(self, frase, espera=0.0):
        """A frase é de outra pessoa? Espera um pouco a conferência acabar; sem resposta a tempo, vale como dela."""
        fim = time.perf_counter() + espera
        while self.provas.unfinished_tasks and time.perf_counter() < fim:
            time.sleep(.004)
        return bool(self.suspeitas.get(frase))

    def _escutar(self):
        ultima, vistas, n, voltas = 0, 0, 0, 0
        while not self.encerrar.is_set():
            b = self.fonte.ler()
            if b is None or not len(b):
                continue
            n += 1
            if n % 5 == 1 and self.calado() != self.mudo:
                self.mudo = not self.mudo; self.corte = self.novo_corte(); self._respiro = None; self.pedidos.put(("nada", None, time.perf_counter()))
            if self.mudo:
                if self.por_cima and (dito := self.por_cima(b)) is not None:      # ele estava falando e ela falou por cima: ele se cala, e a frase dela vale desde o começo
                    self.mudo, self.corte = False, self.novo_corte(); [self.corte.alimentar(dito[i:i + 320]) for i in range(0, len(dito) - 319, 320)]; self.frase += 1; vistas = voltas = 0; self.ao_comecar()
                continue
            if self.ao_medir:
                for m in self.medidor.medir(b):
                    self.ao_medir(m)
            r = self.corte.alimentar(b); agora = time.perf_counter(); m, self.manda = self.manda, ""
            if self.dele():
                if self.sobressai(20 * np.log10(max(float(np.sqrt(np.mean(b * b))), 1e-6)), self.corte.chao) and not self.cortou:
                    self.cortou = True; self.por_cima_de = self.frase + (self.corte.n == 0); self.calar()
            elif self.sobressai.ult:
                self.sobressai.calou(); self.cortou = False
            if self.corte.n >= self.CALA and not self.cortou and self.dele():      # a fala DELA vale mais que a dele, sempre: em 0,2 s a ave se cala, e o que ela está dizendo já está sendo ouvido desde a primeira sílaba
                self.cortou, self.por_cima_de = True, self.frase; self.calar()
            if m and isinstance(r, str) and r not in ("nada", "comecou"):      # o que se descobriu de quem está falando
                if m == "corta":                               # antes dela, era outra pessoa: a frase dela começa aqui
                    self.corte.ficar(CURTA if self.melhor < .5 else JANELA + TAXA // 5); self.frase += 1; vistas = 1; voltas = 2; self.pedidos.put(("nada", None, agora))
                if m in ("corta", "dela"):
                    self.dela, self.suspeitas[self.frase] = self.frase, False; self.corte.nivel = self.corte.altura(JANELA) if agora - self.outros < 10 else None
                else:                                          # ela parou, e quem continua são os outros
                    sobra = max(0, n * 320 - self.ate - TAXA // 5); r = self.corte.fechar(min(sobra, max(0, len(self.corte.buf) - TAXA // 2))); self.pedidos.put(("nada", None, agora))
                    if self.decisivo():
                        self.suspeitas.pop(self.frase, None); self.provas.put((self.frase, r, 0))
            if r is None:
                continue
            if not isinstance(r, str):                         # a frase fechou
                self.mistura = self.frase if self.dela == self.frase and agora - self.outros < 10 else self.mistura
                self.pedidos.put(("fecha", r, agora - self.corte.calada * .02, self.frase, self.corte.calada)); continue      # quando ela calou: no ditado, 2,2 s antes, não 0,28 s
            if r == "nada":
                self.pedidos.put(("nada", None, agora)); continue
            if r == "comecou" or self.corte.mudo == 0:
                self._respiro = None
            if r == "comecou":
                self.cortou = False; self.frase += 1; vistas = voltas = 0; self.suspeitas = {k: v for k, v in self.suspeitas.items() if k > self.frase - 4}; self.ao_comecar()
            if self.nota and self.corte.n >= 50 and len(self.corte.buf) // 8000 > voltas and self.provas.empty():
                voltas = len(self.corte.buf) // 8000; self.provas.put((self.frase, self.corte.buf[-JANELA:], n * 320))
            if self.outra and (r == "pausa" or not vistas and self.corte.n >= 60) and (self.dela != self.frase or self.decisivo()):      # 1,2 s de voz já dizem quem é; na pausa, confere com a frase inteira
                vistas += 1; self.provas.put((self.frase, self.corte.buf, 0))
            if r == "pausa":                                   # calou: transcreve já, sem esperar a pausa acabar, e a foto da tela é deste instante
                self.ao_respirar(); self.pedidos.put(("respiro", self.corte.buf, agora, self.frase))
            elif self.corte.n >= 18 and self.corte.mudo == 0 and self.pedidos.empty() and agora - ultima > max(.25, (1.5 if self.custo < .4 and self.adianta() else 4) * self.custo):      # falando: até 3 vezes por segundo, e menos numa máquina lenta: serve só para a frase ir aparecendo, e a última transcrição não pode pegar fila
                ultima = agora; self.pedidos.put(("parcial", self.corte.buf, agora, self.frase))

    def _serve(self, texto, frase, espera=0.0, contar=False):
        """O que vale da frase: ela inteira, só o «para», ou ''. Mandar parar vale sempre, venha de quem vier; mas o que vem emendado («para, apaga tudo») e todo o resto têm de ser português e não podem ser a voz de outra pessoa.
        Comando curto às vezes sai escrito em inglês («Fish your label» é «Fecha a aba»): com duas palavras ou mais, a dica do som o salva; uma palavra solta («Yeah») é barulho."""
        dito, _, dica = texto.partition(" (pelo som"); parou = travas.parada(dito)
        if parou == "":
            return texto
        porque = "língua" if not self.vale(dito) and not (dica and len(dito.split()) > 1) else "eco" if self.eco(dito) else "outra voz" if self.outra and self._estranha(frase, espera) else ""
        if porque and contar:
            self.ao_barrar(porque)
        return texto if not porque else "Para." if parou else ""

    def _acertar(self, texto):
        """A frase torta vira o comando que o som diz, ou leva a dica do que ele lembra. A que já se entende passa direto."""
        if not texto or not (frases := self.conhecidos(texto)):
            return texto
        certa, lembra = Fala.comando(frases)
        return certa or (f"{texto} (pelo som, lembra «{lembra}»)" if lembra in FIXOS else texto)

    def _escrever(self):
        feito, texto, certa, self._dizendo = 0, "", None, ""                 # quantas amostras a última transcrição já cobriu
        while not self.encerrar.is_set():
            try:
                q, pcm, quando, *frase = self.pedidos.get(timeout=.2)
            except queue.Empty:
                continue
            if q in ("parcial", "respiro"):
                t0 = time.perf_counter(); texto, feito, certa = self.certo(Fala.escrever(pcm)), len(pcm), None; self._parcial, self.custo = texto, time.perf_counter() - t0
                if q == "respiro" and texto:                   # pode ser o fim: já se resolve a frase torta, em vez de esperar a pausa acabar
                    certa = self._acertar(texto)
                    if self.corte.mudo >= 4 and self._serve(certa, self.frase):
                        self._respiro = (quando, self.oracoes.resto(certa) or certa)
                self._dizendo = ""
                if q == "parcial" and len(pcm) > 8 * TAXA and self.corte.n and e_ordem(texto):
                    self.corte.maximo = max(self.corte.maximo, 2 * MAXIMO_S)
                if self.corte.n and texto and frase[:1] in ([], [self.frase]):      # ditando: a frase só fecha quando ela acaba de verdade, ou quando diz que acabou. A transcrição atrasada da frase de antes não manda na de agora
                    if fechou(texto):
                        self.corte.ditando(False)
                    elif ditado(texto):                        # uma transcrição torta depois («Mandar…» em vez de «Manda…») não desliga a espera: só o fim dito por ela
                        self.corte.ditando(True)
                    elif e_ordem(texto):                       # a mesma ordem, agora com mais palavras, é curta: «Coloca a nota…» era «coloca a nota fiscal na pasta». Sem isto, a parcial ligava a espera e nada desligava
                        self.corte.ditando(False)
                if texto and self._serve(texto, self.frase):
                    self.ao_ouvir(texto, False); self._dizendo = texto
                    for ordem in self.oracoes.parcial(texto, self.adianta() and self._e_ela(self.frase)):
                        self.calou = time.perf_counter(); self.prontas.put((ordem, False))
                continue
            self._respiro = None
            if q == "fecha":
                fala = len(pcm) - (frase[1] if len(frase) > 1 else self.corte.pausa) * 320        # onde a voz acabou: o silêncio que fechou ESTA frase (`Corte.calada`). A pausa de agora já é a da próxima, e com ela o ditado inteiro era escrito de novo
                if frase and frase[0] == self.mistura:
                    pcm, texto = self.recorte(pcm), ""
                if not (texto and feito >= fala):
                    texto, certa = self.certo(Fala.escrever(pcm)), None
                texto = certa or self._acertar(texto)
                if texto := texto and self._serve(texto, *frase[:1], espera=.25, contar=True):
                    self.tempos.append(time.perf_counter() - quando); falta = self.oracoes.resto(texto)
                    if falta:
                        self.calou = quando; self.prontas.put((falta, True))
                    self.ao_ouvir(texto.split(" (pelo som")[0], True)
            feito, texto, certa, self._parcial, self._dizendo = 0, "", None, "", ""; self.oracoes.nova()

    def aberta(self):
        """Há uma frase em andamento (ou já fechada e ainda sendo escrita)?"""
        return self.corte.n > 0 or not self.pedidos.empty() or not self.prontas.empty()

    _dizendo = ""

    def dizendo(self):
        """O que ela está dizendo agora, com a frase aberta, se já se sabe que é ela e se pode ir adiantando."""
        return self._dizendo if self._dizendo and self.adianta() and self._e_ela(self.frase) else ""

    def no_meio(self):
        """Ela ainda está dizendo a frase de que já se fez uma parte? Falar agora fecharia o ouvido, e o resto da frase se perderia."""
        return bool(self.oracoes.dadas or self.oracoes.preparou)

    def respiro(self):
        """(quando, texto) se ela acabou de fazer uma pausa curtinha: pode ser o fim da frase, pode não ser."""
        return self._respiro

    def parcial(self):
        return self._parcial

    def falas(self):
        out = []
        while not self.prontas.empty():
            out.append(self.prontas.get())
        return out

    def fechar(self):
        self.encerrar.set(); self.fonte.encerrar()
