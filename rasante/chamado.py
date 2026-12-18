"""Com o Rasante fechado, escuta só o próprio nome: «Rasante, ativar». O som é transcrito aqui mesmo e jogado fora; de conversa comprida só se olha se é a voz dela e se o nome apareceu. O microfone aberto não deixa a máquina dormir: com
ela largada há 10 minutos na bateria, ou 4 horas na tomada, ele para de escutar, e volta no primeiro toque."""
import ctypes, re, sys, threading, time, traceback
from difflib import SequenceMatcher
import numpy as np
from . import travas
from .comandos import ossos
from .ouvidos import TAXA, Corte, Fala
from .vozes import aparar

JANELA, CAUDA = 8 * TAXA // 5, 4 * TAXA                        # 1,6 s dizem de quem é a voz; em 4 s cabe o chamado inteiro
QUENTE, OUTRA, INSISTE = .22, .15, 30                          # nota da voz: no meio da conversa vale conferir o que foi dito; claramente outra pessoa; segundos para o segundo chamado abrir assim mesmo
FRASE, MAXIMA = "Rasante, ativar.", 6.0                        # segundos: «Rasante, ativar, abre o Maps e procura padaria» cabe; uma conversa, não


class _Ultimo(ctypes.Structure):
    _fields_ = [("s", ctypes.c_uint), ("t", ctypes.c_uint)]


def largado_ha():
    """Segundos desde o último toque no teclado ou no mouse."""
    if sys.platform == "darwin":
        from . import telas_windows
        return telas_windows.largado_ha()
    p = _Ultimo(8, 0); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(p)); return ((ctypes.windll.kernel32.GetTickCount() - p.t) & 0xFFFFFFFF) / 1000


class _Energia(ctypes.Structure):
    _fields_ = [("tomada", ctypes.c_ubyte), ("bateria", ctypes.c_ubyte), ("carga", ctypes.c_ubyte), ("poupa", ctypes.c_ubyte), ("resta", ctypes.c_uint), ("cheia", ctypes.c_uint)]


def quanto_esperar():
    """Segundos de máquina largada até parar de escutar."""
    if sys.platform == "darwin":
        from . import telas_windows
        return 600 if telas_windows.na_bateria() else 4 * 3600
    e = _Energia(); ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(e)); return 600 if e.tomada == 0 else 4 * 3600


def entender(pcm, falou, escrever=None, comando=None):
    """None = não me chamaram; texto = me chamaram, e este é o pedido que veio junto ('' = só abrir). `falou` = segundos de voz."""
    if not .35 <= falou <= MAXIMA:
        return None
    t = (escrever or Fala.escrever)(pcm); r = travas.mandou_ativar(t)
    if r is not None or not t or len(t.split()) > 4:
        return r
    o, quero = ossos(t), ossos(FRASE)                          # saiu torto: se os ossos lembram, pergunta ao som
    return "" if SequenceMatcher(None, o, quero).ratio() >= .6 and (comando or Fala.comando)([FRASE])[0] else None


def _tem(pcm):
    """O chamado está neste som, com ou sem mais gente falando?"""
    t = Fala.escrever(pcm)
    return travas.chamou_no_meio(t) or bool(set(re.findall(r"[a-z]+", travas.liso(t))) & travas.ATIVA) and Fala.comando([FRASE])[0] is not None      # ouviu só o «ativar»: pergunta ao som pela frase inteira


class Chamado:
    """`fonte`: o microfone. `ao_chamar(pedido)`: chamaram. `dono`: a voz cadastrada (`vozes.Dono`), ou None para ouvir todo mundo. `calado()`: ele está ditando no Transcript. `ao_barrar(porque)`: chamaram, mas com outra voz."""

    def __init__(self, fonte, ao_chamar, gente=lambda: None, dono=None, calado=lambda: False, largado=largado_ha, dorme=quanto_esperar, ao_barrar=lambda porque: None):
        self.fonte, self.ao_chamar, self.gente, self.dono, self.calado, self.largado, self.dorme, self.ao_barrar = fonte, ao_chamar, gente, dono, calado, largado, dorme, ao_barrar
        self.fim, self.linha, self.acabou, self.teimou = threading.Event(), None, threading.Event(), -INSISTE

    def iniciar(self):
        self.fonte.iniciar(); self.linha = threading.Thread(target=self._escutar, daemon=True); self.linha.start()

    def _pode(self, pcm, agora, nota=None):
        """Alguém disse o nome e «ativar». É a voz dela? Microfone novo ou barulho derrubam a nota da voz dela: aqui, que só abre a janela, basta não ser claramente de outra pessoa. Quem insiste também abre: ficar trancado para fora é pior."""
        nota = nota if nota is not None else self.dono and self.dono.nota(pcm)
        if nota is not None and nota < OUTRA and agora - self.teimou > INSISTE:
            self.teimou = agora; self.ao_barrar("chamado"); return False
        if nota is not None and nota >= OUTRA:
            self.dono.ensinar(pcm)
        return not self.fim.is_set()

    def _no_meio(self, cauda, agora):
        """Gente falando sem parar: a frase não acaba, e o nome pode ter sido dito ali no meio. Transcreve-se só o trecho em que a voz é a dela: com os outros juntos, o nome se perde."""
        de, ate = (int((agora - x) * TAXA) for x in (self.desde, self.ate)); pcm = cauda[-de - JANELA - TAXA // 5:len(cauda) - max(0, ate - TAXA // 5)]
        return _tem(self.dono.recorte(pcm) if self.dono else pcm) and self._pode(self.dela if self.dela is not None else pcm[-JANELA:], agora, self.melhor or None)

    def _escutar(self):
        try:
            corte, n, ditou, falou, cauda = Corte(320, self.gente()), 0, False, 0, np.zeros(0, np.float32); voltas, sua, quente, devo, nome, so_nome, self.dela, self.melhor, self.desde, self.ate = 0, True, False, 0, -9.0, None, None, 0, 0, 0
            while not self.fim.is_set():
                b = self.fonte.ler()
                if b is None or not len(b):
                    continue
                n += 1; agora = n * .02
                if n % 5 == 0 and self.calado():               # ditado que termina junto com a frase ainda é ditado: olha enquanto ela fala, não só no fim
                    ditou = True
                if n % 50 == 0 and self.largado() > self.dorme():
                    return
                r, cauda = corte.alimentar(b), np.concatenate([cauda, b])[-CAUDA:]
                if r is None:
                    ditou = ditou and corte.n > 0; continue    # silêncio: o ditado de antes não apaga o chamado de depois
                if isinstance(r, str):
                    if r == "comecou":
                        voltas, sua, quente, devo, self.dela, self.melhor = 2, True, False, 0, None, 0
                    falou = corte.n * .02
                    if r == "nada" or corte.n // 25 < voltas or ditou:
                        continue
                    nota, antes = self.dono and self.dono.nota(cauda[-JANELA:]), quente; quente = nota is None or nota >= QUENTE      # de meio em meio segundo de voz: é ela quem fala agora?
                    sua = quente if voltas == 2 else sua; voltas = corte.n // 25 + 1; devo = devo + 1 if quente else devo
                    if quente:
                        self.desde, self.ate = self.desde if antes else agora, agora
                    if quente and nota is not None and nota >= self.melhor:
                        self.melhor, self.dela = nota, cauda[-JANELA:]
                    if devo and (not quente or devo >= 3 and (not sua or falou > MAXIMA)):      # ela se calou e os outros seguem falando, ou ela fala há um tempo no meio deles. A frase que é só dela espera a pausa, que traz o pedido inteiro
                        devo = 0
                        if self._no_meio(cauda, agora):
                            self.ao_chamar(""); return
                        if not quente:
                            self.dela, self.melhor = None, 0
                    continue
                ditado, ditou = ditou or self.calado(), False
                if ditado:
                    continue
                dito = []; pedido = entender(r, falou, lambda p: dito.append(Fala.escrever(p)) or dito[-1]); t = dito[-1] if dito else ""
                if pedido is None and agora - len(r) / TAXA - nome < 2.5:      # «Rasante…» e, depois de uma pausa, «ativar»: os dois juntos se entendem, um «ativar» sozinho quase nunca
                    pedido = entender(np.concatenate([so_nome, aparar(r)]), min(falou + .5, MAXIMA))
                if travas.chamou(t) == "":
                    nome, so_nome = agora, aparar(r)
                if pedido is not None and self._pode(r, agora) or pedido is None and devo and self._no_meio(cauda, agora):
                    self.ao_chamar(pedido or ""); return
        except Exception:
            traceback.print_exc(file=sys.stderr)
        finally:
            self.fonte.encerrar(); self.acabou.set()

    def parar(self):
        self.fim.set(); self.acabou.wait(2)
