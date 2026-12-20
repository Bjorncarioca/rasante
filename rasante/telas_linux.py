"""A tela de verdade no Linux (PRÉVIA, só X11): olhos (foto da tela), mãos (mouse e teclado) e a pessoa no controle. O mesmo contrato de `telas_windows.TelaWindows`: o resto do Rasante não sabe em que computador está.
Nenhuma biblioteca Python a mais: o mouse, as teclas e as janelas vão pela própria biblioteca do X (libX11, libXtst e libXss, que vêm com o sistema), e o texto pelo `xdotool`.
Wayland não entra nesta prévia: lá um programa não fotografa a tela nem mexe no mouse sem passar pelo portal do sistema. Numa sessão Wayland, ele avisa e não abre.
O que esta prévia NÃO sabe (no Windows é o UI Automation; no Mac, a Acessibilidade): o nome do botão em cada ponto, o campo em foco, o texto da página e o endereço na barra.
Onde uma regra depende disso, fica do lado seguro (`sabe_o_foco = False`): pergunta antes de Enter e de Delete, não digita onde o pedido ou a janela falam de senha, abre em outra aba em vez de reaproveitar."""
import ctypes, ctypes.util, io, os, re, shutil, subprocess, threading, time
from pathlib import Path
from PIL import Image
from .memoria import Baixados
from .rota import desenho, resumo, rota
from .telas import LARGURA_IA, aguardar, assentada, mudou, trocou
from .travas import liso, nome
from .voo import Cancelado, Encerrado, Pausa

L = ctypes.c_ulong                                            # Window e Atom, no X, são «unsigned long»
BOTOES, CURSOR = 0x700, 0                                     # Button1Mask|Button2Mask|Button3Mask; CurrentTime
NAVEGADORES = ("firefox", "chrome", "chromium", "google-chrome", "brave", "brave-browser", "vivaldi", "opera", "microsoft-edge", "epiphany", "librewolf", "zen")
SENHA = re.compile(r"\b(?:senha|password|passphrase|passcode|login|log in|sign in|entrar|autentica\w*|authenticat\w*|unlock|desbloque\w*|keyring|chaveiro|pinentry|polkit|sudo)\b")
FALTA_XDOTOOL = "para digitar, o Rasante usa o programa «xdotool»: sudo apt install xdotool (veja linux/COMO-INSTALAR.txt)"


def wayland():
    """A sessão é Wayland? Aí esta prévia não serve (a foto e o mouse dependem do X)."""
    return os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"


class X:
    """O servidor X pela biblioteca dele, sem pacote Python. Só o que precisa ser rápido: o mouse a 120 quadros por segundo e a vigia a 50. Um pedido por vez (a Xlib não é segura entre linhas)."""

    def __init__(self, tela=None):
        if wayland():
            raise OSError("esta é uma sessão Wayland, e a prévia do Linux só funciona no X11: na tela de entrada, escolha a sessão «Xorg» (ou «X11») e abra de novo")
        acha = lambda n, so: ctypes.util.find_library(n) or so
        try:
            self.x, self.t = ctypes.CDLL(acha("X11", "libX11.so.6")), ctypes.CDLL(acha("Xtst", "libXtst.so.6"))
        except OSError:
            raise OSError("faltam as bibliotecas do X (libx11-6 e libxtst6): veja linux/COMO-INSTALAR.txt") from None
        try:
            self.ss = ctypes.CDLL(acha("Xss", "libXss.so.1"))
        except OSError:
            self.ss = None
        x, P, I, U = self.x, ctypes.c_void_p, ctypes.c_int, ctypes.c_uint
        x.XInitThreads(); x.XOpenDisplay.restype = P; x.XOpenDisplay.argtypes = (ctypes.c_char_p,)
        for f, a, r in (("XDefaultRootWindow", (P,), L), ("XQueryPointer", (P, L, *[ctypes.POINTER(L)] * 2, *[ctypes.POINTER(I)] * 4, ctypes.POINTER(U)), I), ("XQueryKeymap", (P, ctypes.c_char_p), I),
                        ("XKeysymToKeycode", (P, L), ctypes.c_ubyte), ("XStringToKeysym", (ctypes.c_char_p,), L), ("XInternAtom", (P, ctypes.c_char_p, I), L), ("XFlush", (P,), I), ("XFree", (P,), I),
                        ("XGetWindowProperty", (P, L, L, ctypes.c_long, ctypes.c_long, I, L, ctypes.POINTER(L), ctypes.POINTER(I), ctypes.POINTER(L), ctypes.POINTER(L), ctypes.POINTER(P)), I),
                        ("XGetGeometry", (P, L, ctypes.POINTER(L), *[ctypes.POINTER(I)] * 2, *[ctypes.POINTER(U)] * 4), I), ("XTranslateCoordinates", (P, L, L, I, I, ctypes.POINTER(I), ctypes.POINTER(I), ctypes.POINTER(L)), I),
                        ("XDisplayWidth", (P, I), I), ("XDisplayHeight", (P, I), I), ("XSendEvent", (P, L, I, ctypes.c_long, P), I), ("XIconifyWindow", (P, L, I), I), ("XSetErrorHandler", (P,), P)):
            getattr(x, f).argtypes, getattr(x, f).restype = a, r
        for f, a in (("XTestFakeMotionEvent", (P, I, I, I, L)), ("XTestFakeButtonEvent", (P, U, I, L)), ("XTestFakeKeyEvent", (P, U, I, L))):
            getattr(self.t, f).argtypes, getattr(self.t, f).restype = a, I
        self._quieto = ctypes.CFUNCTYPE(I, P, P)(lambda d, e: 0); x.XSetErrorHandler(self._quieto)      # janela que fechou no meio de uma pergunta não derruba o programa
        self.d = x.XOpenDisplay((tela or os.environ.get("DISPLAY") or "").encode() or None)
        if not self.d:
            raise OSError("não consegui falar com o X (DISPLAY vazio ou sem permissão): abra o Rasante de dentro da sessão gráfica")
        self.raiz, self.trava, self._atomos = x.XDefaultRootWindow(self.d), threading.RLock(), {}

    def atomo(self, n):
        if n not in self._atomos:
            self._atomos[n] = self.x.XInternAtom(self.d, n.encode(), 0)
        return self._atomos[n]

    def ponteiro(self):
        """(x, y, botões apertados)."""
        a, b, c, m = L(), L(), [ctypes.c_int() for _ in range(4)], ctypes.c_uint()
        with self.trava:
            self.x.XQueryPointer(self.d, self.raiz, ctypes.byref(a), ctypes.byref(b), *map(ctypes.byref, c), ctypes.byref(m))
        return c[0].value, c[1].value, m.value

    def mover(self, x, y):
        with self.trava:
            self.t.XTestFakeMotionEvent(self.d, -1, int(x), int(y), CURSOR); self.x.XFlush(self.d)

    def botao(self, b, baixo):
        with self.trava:
            self.t.XTestFakeButtonEvent(self.d, b, 1 if baixo else 0, CURSOR); self.x.XFlush(self.d)

    def teclas(self):
        """As 256 teclas, uma por bit: quais estão apertadas agora."""
        b = ctypes.create_string_buffer(32)
        with self.trava:
            self.x.XQueryKeymap(self.d, b)
        return b.raw

    def codigo(self, nome):
        with self.trava:
            k = self.x.XStringToKeysym(nome.encode()); return self.x.XKeysymToKeycode(self.d, k) if k else 0

    def tecla(self, codigo, baixo):
        with self.trava:
            self.t.XTestFakeKeyEvent(self.d, codigo, 1 if baixo else 0, CURSOR); self.x.XFlush(self.d)

    def _prop(self, w, nome, tipo=0):
        """(formato, bytes) de uma propriedade da janela; (0, b"") se não há."""
        t, f, n, depois, p = L(), ctypes.c_int(), L(), L(), ctypes.c_void_p()
        with self.trava:
            if self.x.XGetWindowProperty(self.d, w, self.atomo(nome), 0, 4096, 0, tipo, ctypes.byref(t), ctypes.byref(f), ctypes.byref(n), ctypes.byref(depois), ctypes.byref(p)) != 0 or not p.value:
                return 0, b""
            try:
                return f.value, ctypes.string_at(p.value, n.value * {8: 1, 16: 2, 32: ctypes.sizeof(L)}.get(f.value, 1))
            finally:
                self.x.XFree(p)

    def _numeros(self, w, nome):
        f, b = self._prop(w, nome); s = ctypes.sizeof(L)
        return [int.from_bytes(b[i:i + s], "little") for i in range(0, len(b), s)] if f == 32 else []

    def ativa(self):
        return next(iter(self._numeros(self.raiz, "_NET_ACTIVE_WINDOW")), 0)

    def janelas(self):
        """Da de cima para a de baixo."""
        return list(reversed(self._numeros(self.raiz, "_NET_CLIENT_LIST_STACKING") or self._numeros(self.raiz, "_NET_CLIENT_LIST")))

    def titulo(self, w):
        return (self._prop(w, "_NET_WM_NAME")[1] or self._prop(w, "WM_NAME")[1]).decode("utf-8", "replace") if w else ""

    def pid(self, w):
        return next(iter(self._numeros(w, "_NET_WM_PID")), 0) if w else 0

    def classe(self, w):
        return self._prop(w, "WM_CLASS")[1].decode("utf-8", "replace").lower().replace("\0", " ").strip() if w else ""

    def area(self, w):
        """(x, y, largura, altura) da janela na tela, ou None."""
        r, c, u, ox, oy, f = L(), [ctypes.c_int() for _ in range(2)], [ctypes.c_uint() for _ in range(4)], ctypes.c_int(), ctypes.c_int(), L()
        with self.trava:
            if not w or not self.x.XGetGeometry(self.d, w, ctypes.byref(r), *map(ctypes.byref, c), *map(ctypes.byref, u)):
                return None
            self.x.XTranslateCoordinates(self.d, w, self.raiz, 0, 0, ctypes.byref(ox), ctypes.byref(oy), ctypes.byref(f))
        return ox.value, oy.value, u[0].value, u[1].value

    def tamanho(self):
        with self.trava:
            return self.x.XDisplayWidth(self.d, 0), self.x.XDisplayHeight(self.d, 0)

    def _pedir(self, w, tipo, *dados):
        """Pede ao gerenciador de janelas (EWMH): trazer para a frente, fechar."""
        e = (L * 24)(); ctypes.memset(e, 0, ctypes.sizeof(e)); i = ctypes.cast(e, ctypes.POINTER(ctypes.c_int)); i[0] = 33      # ClientMessage
        o = ctypes.sizeof(L); base = ctypes.addressof(e)
        for off, v in ((o * 4, w), (o * 5, self.atomo(tipo))):
            L.from_address(base + off).value = v
        ctypes.c_int.from_address(base + o * 6).value = 32
        for k, v in enumerate(dados):
            L.from_address(base + o * 7 + k * o).value = v
        with self.trava:
            self.x.XSendEvent(self.d, self.raiz, 0, 0x180000, e); self.x.XFlush(self.d)      # SubstructureRedirect|SubstructureNotify

    def trazer(self, w):
        self._pedir(w, "_NET_ACTIVE_WINDOW", 2, 0, 0)

    def fechar(self, w):
        self._pedir(w, "_NET_CLOSE_WINDOW", 0, 2)

    def minimizar(self, w):
        with self.trava:
            self.x.XIconifyWindow(self.d, w, 0); self.x.XFlush(self.d)

    def ociosa(self):
        """Segundos desde o último toque no teclado ou no mouse (extensão de descanso de tela), ou None."""
        if not self.ss:
            return None

        class Info(ctypes.Structure):
            _fields_ = [("janela", L), ("estado", ctypes.c_int), ("tipo", ctypes.c_int), ("ate", L), ("ociosa", L), ("eventos", L)]
        self.ss.XScreenSaverAllocInfo.restype = ctypes.POINTER(Info); self.ss.XScreenSaverQueryInfo.argtypes = (ctypes.c_void_p, L, ctypes.POINTER(Info))
        with self.trava:
            i = self.ss.XScreenSaverAllocInfo()
            try:
                return self.ss.XScreenSaverQueryInfo(self.d, self.raiz, i) and i.contents.ociosa / 1000 or None
            finally:
                self.x.XFree(i)


_um_x = None


def _x():
    global _um_x
    _um_x = _um_x or X(); return _um_x


def _rodar(args, entrada=None, prazo=10):
    """Um programa do sistema; OSError se não existe ou falhou."""
    if not shutil.which(args[0]):
        raise OSError(f"falta o programa «{args[0]}»")
    r = subprocess.run(args, input=entrada, capture_output=True, timeout=prazo)
    if r.returncode:
        raise OSError(f"«{args[0]}» falhou: {r.stderr.decode(errors='replace').strip()[:200]}")
    return r.stdout


def requisitos():
    """O que falta nesta máquina para a prévia, em palavras (lista vazia = nada)."""
    falta = [] if shutil.which("xdotool") else ["xdotool (para digitar)"]
    if not (shutil.which("xclip") or shutil.which("xsel")):
        falta.append("xclip ou xsel (para «copia isso» e «tira um print»)")
    try:
        X()
    except OSError as e:
        falta.insert(0, str(e))
    return falta


# ── o que o motor pergunta sem ter uma tela aberta ──
def pid_da_frente():
    x = _x(); return x.pid(x.ativa())


def programa_da_frente():
    p = pid_da_frente()
    try:
        return os.path.basename(os.readlink(f"/proc/{p}/exe")) if p else ""
    except OSError:
        return Path(f"/proc/{p}/comm").read_text().strip() if p and Path(f"/proc/{p}/comm").exists() else ""


def largado_ha():
    try:
        return _x().ociosa() or 0.0
    except OSError:
        return 0.0


def na_bateria():
    """Fora da tomada? Pelo que o próprio Linux conta em /sys."""
    for p in Path("/sys/class/power_supply").glob("*"):
        try:
            if (p / "type").read_text().strip() == "Mains":
                return (p / "online").read_text().strip() == "0"
        except OSError:
            continue
    return False


def downloads():
    """A pasta de downloads que o sistema usa (`xdg-user-dir`), ou ~/Downloads."""
    try:
        return Path(_rodar(["xdg-user-dir", "DOWNLOAD"], prazo=3).decode().strip() or Path.home() / "Downloads")
    except (OSError, subprocess.SubprocessError):
        return Path.home() / "Downloads"


def monitores():
    """[(x0, y0, x1, y1)] de cada monitor (`xrandr`); vazio se não deu para saber."""
    try:
        return [(int(m[3]), int(m[4]), int(m[3]) + int(m[1]), int(m[4]) + int(m[2])) for m in re.finditer(r"^\s*\d+: \S+ (\d+)/\d+x(\d+)/\d+\+(\d+)\+(\d+)", _rodar(["xrandr", "--listmonitors"], prazo=3).decode(), re.M)][:8]
    except (OSError, subprocess.SubprocessError, ValueError):
        return []


# teclas do Rasante (a língua é a do Windows: «Ctrl+S», «Alt+Left», «Win+D») → nomes do X
TECLAS = {"enter": "Return", "esc": "Escape", "escape": "Escape", "tab": "Tab", "backspace": "BackSpace", "delete": "Delete", "del": "Delete", "home": "Home", "end": "End", "pageup": "Prior", "pagedown": "Next",
          "up": "Up", "down": "Down", "left": "Left", "right": "Right", "space": "space", "espaco": "space", "win": "Super_L", "ctrl": "Control_L", "control": "Control_L", "alt": "Alt_L", "shift": "Shift_L",
          "volumeup": "XF86AudioRaiseVolume", "volumedown": "XF86AudioLowerVolume", "volumemute": "XF86AudioMute", "proximafaixa": "XF86AudioNext", "faixaanterior": "XF86AudioPrev", "tocarpausar": "XF86AudioPlay",
          "=": "equal", "mais": "equal", "-": "minus", "menos": "minus", **{f"f{i}": f"F{i}" for i in range(1, 13)}}
# fecham a janela ou a sessão, derrubam o X, trocam de terminal, apagam sem lixeira ou abrem um terminal: só a pessoa
PROIBIDAS = {frozenset(x) for x in (("alt", "f4"), ("win", "l"), ("ctrl", "alt", "delete"), ("ctrl", "shift", "esc"), ("shift", "delete"), ("win", "r"), ("ctrl", "alt", "backspace"), ("alt", "f2"), ("ctrl", "alt", "t"), ("ctrl", "alt", "l"),
                                        *(("ctrl", "alt", f"f{i}") for i in range(1, 13)))}
PERIGOSAS = {frozenset(x) for x in (("alt", "f4"), ("win", "l"), ("shift", "delete"), ("ctrl", "shift", "esc"), ("win", "r"))}      # estas ela pode mandar com todas as letras (`travas.mandou_o_perigoso`); as outras, nunca


def combinacao(texto, mandado=False):
    """«Ctrl+S» → ["Control_L", "s"]. Tecla que não conheço ou combinação proibida: None, e nada é apertado."""
    p = [{"control": "ctrl", "escape": "esc", "del": "delete"}.get(x, x) for x in (y.strip().lower() for y in str(texto).replace("++", "+mais").split("+")) if x]
    if not p or frozenset(p) in PROIBIDAS and not (mandado and frozenset(p) in PERIGOSAS):
        return None
    k = [TECLAS.get(x) or (x if len(x) == 1 and x.isalnum() and x.isascii() else None) for x in p]
    return None if None in k else k


class Pessoa:
    """Quando a PESSOA mexe no mouse, clica ou digita. Nenhuma tecla é lida, só se há alguma apertada. Quem olha é a vigia da tela (`TelaLinux._vigiar`)."""
    funciona, como = True, ""

    def __init__(self, minha_janela=lambda: False):
        self.quando, self.motivo, self.minha, self.ligada, self.desde = None, "", minha_janela, False, 0.0

    def ligar(self, sim=True):
        self.quando, self.ligada, self.desde = None, sim, time.perf_counter()

    def encerrar(self):
        self.ligada = False

    def parada_ha(self):
        return float("inf") if self.quando is None else time.perf_counter() - self.quando


def _longe(p, caminho, folga=12):
    return min(abs(p[0] - a) + abs(p[1] - b) for a, b in caminho) > folga


class TelaLinux:
    iguais, calma, escrito, sabe_o_foco = 1, False, 0, False   # `sabe_o_foco`: o laço fica do lado seguro onde a regra depende do campo em foco
    X, rodar, tem = X, staticmethod(_rodar), staticmethod(shutil.which)      # as provas trocam pelo X e pelos programas de mentira

    def __init__(self, mostrar=lambda tipo, **k: None, velocidade=1.0, minha_janela=lambda: False, camada=lambda: None, gravando=lambda: 0):
        self.mostrar, self.velocidade, self.camada, self.gravando = mostrar, velocidade, camada, gravando; self.x = self.X(); self.escondida = threading.Event()
        self._baixados, self.pessoa = Baixados(downloads()), Pessoa(minha_janela); self._monitores = monitores()
        self.antes, self._filme, self._onde, self._voo, self._vez, self._clicando, self._voando, self.motivo, self.meus, self._passei, self._passou = None, None, None, None, 0, False, False, "", [], (), 0.0
        self._nosso, self._nosso_esc, self._ref, self._ref_de = 0.0, 0.0, None, -1.0      # `_nosso`: até quando a tecla ou o botão apertado é nosso
        self.parou, self.cancelar, self._pede, self._leme = threading.Event(), threading.Event(), threading.Event(), threading.Lock()
        self.quadro()
        for f in (self._vigiar, self._fotografar):
            threading.Thread(target=f, daemon=True).start()

    # ── a pessoa manda ──
    def _pos(self):
        return self.x.ponteiro()[:2]

    def _vigiar(self):
        esc, antes, longe, cod = [], False, 0, self.x.codigo("Escape")
        while not self.parou.is_set():
            try:
                mapa = self.x.teclas(); x, y, m = self.x.ponteiro()
            except OSError:
                time.sleep(.1); continue
            agora = bool(cod and mapa[cod // 8] >> (cod % 8) & 1)
            if agora and not antes and time.perf_counter() - self._nosso_esc > .3:
                esc = [t for t in esc if time.perf_counter() - t < .8] + [time.perf_counter()]
                if len(esc) >= 2 and not self.parou.is_set():
                    self.motivo = "Esc duas vezes"; self.parou.set()
            antes = agora; p = self.pessoa
            if p.ligada and p.quando is None:
                if p.desde != self._ref_de:                    # ligou de novo: a mão parada de agora é o ponto de partida
                    self._ref, self._ref_de, longe = (x, y), p.desde, 0
                nosso = time.perf_counter() < self._nosso or self._clicando
                with self._leme:
                    caminho = (*self._passei, self._onde) if self._onde and time.perf_counter() - self._passou < 1 else (self._onde or self._ref,)
                longe = longe + 1 if caminho[0] and _longe((x, y), caminho) else 0
                if m & BOTOES and not nosso:
                    p.quando, p.motivo = time.perf_counter(), "clicou"
                elif any(mapa) and not agora and not nosso and not p.minha():
                    p.quando, p.motivo = time.perf_counter(), "voltou a digitar"
                elif longe >= 3:                               # três leituras seguidas (60 ms) longe de onde o nosso cursor está: é a mão dela
                    longe, self._onde = 0, None; p.quando, p.motivo, p.como = time.perf_counter(), "pegou o mouse", f"posição {x},{y}"
            time.sleep(.02)

    def _checar(self):
        if self.parou.is_set():
            raise Encerrado(self.motivo)
        if self.cancelar.is_set():
            raise Cancelado
        if self.pessoa.quando is not None:
            raise Pausa(self.pessoa.motivo)

    def quieto(self, s=1.6):
        return self.pessoa.parada_ha() >= s and not self.x.ponteiro()[2] & BOTOES

    def retomar(self):
        with self._leme:
            self._onde = None
        self.pessoa.ligar()

    # ── janelas ──
    def _frente(self):
        """A janela da frente que não é a nossa camada: (número, processo, título)."""
        meu = self.camada() or 0
        for w in [self.x.ativa(), *self.x.janelas()]:
            if w and (p := self.x.pid(w)) != meu:
                return w, p, self.x.titulo(w)
        return 0, 0, ""

    def janela(self):
        return nome(self._frente()[2], 200)

    def ir_para_programa(self, o_que, nome_, atalho=None):
        """Traz para a frente a janela que esse programa já tem (pelo arquivo .desktop: o executável e a classe da janela). False = não está aberto."""
        self._checar(); exe, cls = de_desktop(o_que)
        for w in self.x.janelas():
            p = self.x.pid(w); c = self.x.classe(w)
            if p and p != (self.camada() or 0) and (cls and cls in c.split() or exe and (exe in c.split() or _exe(p) == exe)):
                self.x.trazer(w); fim = time.perf_counter() + .9
                while time.perf_counter() < fim:
                    if self.x.ativa() == w:
                        return True
                    time.sleep(.03)
                return False
        return False

    def ir_para_site(self, nome_, titulos=(), url="", site=""):
        """Sem ler a barra de endereço (prévia), não dá para conferir o site da aba: abre em outra, que é o lado seguro."""
        self._checar(); return False

    def site_da_frente(self):
        return None

    def url_da_frente(self):
        return ""

    def navegar_aqui(self, url):
        return False

    def titulo_do_meu(self):
        return self.x.titulo(self.meus[-1][1]) if self.meus else ""

    def abrir_na_frente(self, abrir, site=False, maximo=5.0):
        """Abre. A janela nova que nasceu do pedido é dele (para «fecha o que você abriu»); aba nova não se sabe ao certo, então não conta."""
        self._checar(); antes = set(self.x.janelas()); abrir()

        def guardar():
            self.parou.wait(2.2)
            if self.parou.is_set() or self.pessoa.quando is not None or site:
                return
            if (w := self.x.ativa()) and w not in antes:
                self.meus.append(("janela", w))
        threading.Thread(target=guardar, daemon=True).start()

    def fechar_janela(self):
        self._checar(); w = self._frente()[0]
        if w:
            self.x.fechar(w)

    def minimizar(self):
        self._checar(); w = self._frente()[0]
        if w:
            self.x.minimizar(w)

    def fechar_meus(self):
        n, meus, self.meus = 0, self.meus, []; vivas = set(self.x.janelas())
        for _, w in reversed(meus):
            self._checar()
            if w in vivas:
                self.x.fechar(w); n += 1
        return n

    # ── olhos ──
    def _monitor(self):
        """O monitor da janela da frente; sem saber, a tela inteira."""
        l, a = self.x.tamanho(); w = self._frente()[0]; r = self.x.area(w) if w else None
        if r and self._monitores:
            cx, cy = r[0] + r[2] / 2, r[1] + r[3] / 2
            return next((m for m in self._monitores if m[0] <= cx < m[2] and m[1] <= cy < m[3]), self._monitores[0])
        return 0, 0, l, a

    @staticmethod
    def foto(area):
        """A tela de verdade: pela biblioteca de imagens (que fala com o X direto); sem ela, por um programa de captura."""
        try:
            from PIL import ImageGrab
            return ImageGrab.grab(bbox=area, xdisplay=os.environ.get("DISPLAY") or None).convert("RGB")
        except (OSError, ImportError, AttributeError, ValueError):
            pass
        g = f"{area[2] - area[0]}x{area[3] - area[1]}+{area[0]}+{area[1]}"
        for a in (["maim", "-g", g], ["import", "-window", "root", "-crop", g, "png:-"]):
            try:
                return Image.open(io.BytesIO(_rodar(a, prazo=5))).convert("RGB")
            except (OSError, subprocess.SubprocessError):
                continue
        raise OSError("não consegui fotografar a tela: instale «maim» ou «imagemagick»")

    def _tirar(self):
        t0, area = time.perf_counter(), self._monitor(); im = self.foto(area); p = im.resize((LARGURA_IA, round(im.height * LARGURA_IA / im.width)), Image.BILINEAR); q = p.resize((1024, round(p.height * 1024 / LARGURA_IA)), Image.BILINEAR); g, h = io.BytesIO(), io.BytesIO()
        from .cerebro import Foto
        p.save(g, "JPEG", quality=60); q.save(h, "JPEG", quality=60); return t0, Foto(g.getvalue(), h.getvalue(), LARGURA_IA / 1024), q.convert("L").resize((160, 100)), area

    def antecipar(self, foto=True):
        if foto:
            self._pede.set()

    def _fotografar(self):
        while not self.parou.is_set():
            if self._pede.wait(.2):
                self._pede.clear()
                try:
                    self._filme = self._tirar()
                except OSError:
                    pass

    def quadro(self, idade=0.0):
        f = self._filme
        if not (f and idade and time.perf_counter() - f[0] < idade):
            f = self._tirar()
        self._adotar(f[3]); return f[1], f[2]

    def _adotar(self, area):
        self.area = area; self.larg, self.alt = area[2] - area[0], area[3] - area[1]; self.k = LARGURA_IA / self.larg

    def assentar(self, espera_mudar=0.0, maximo=2.5, passo=.06):
        j, self.antes = assentada(self.quadro, self.antes if espera_mudar else None, espera_mudar, maximo, passo, 0 if maximo else .5, largar=self.cancelar.is_set); return j

    def aguardar(self, minimo=1.0, largar=lambda: False):
        return aguardar(self.quadro, self.antes, minimo, largar)

    def trocou(self, espera=.3):
        return trocou(self.quadro, self.antes, espera)

    def fez_efeito(self, espera=1.2):
        t0 = time.perf_counter()
        while not (foi := mudou(self.antes, self.quadro()[1], .35, fino=True)) and time.perf_counter() - t0 <= espera:
            time.sleep(.04)
        return foi

    # ── o que esta prévia não sabe: fica do lado seguro ──
    sabe_os_nomes = False                                     # «entrar NOME» não tem como achar: não adianta esperar a tela nova

    def nomes(self):
        return []

    def visivel(self, dito, adotar=True):
        return None

    def trazer(self, dito):
        self._checar(); return None

    def achar(self, texto):
        self._checar(); return None

    def na_pagina(self, dito):
        return False

    def texto(self):
        return ""

    def rotulo(self, x, y):
        return {"texto": "", "senha": False, "id": "", "pid": 0}

    def campo_em_foco(self):
        return None

    def nome_do_campo(self):
        return ""

    def botao_em_foco(self):
        return ""

    def senha_em_foco(self):
        """Sem saber o tipo do campo, vale o nome da janela: login, senha, desbloqueio, chaveiro, pedido de sudo."""
        return bool(SENHA.search(liso(self._frente()[2])))

    def marca(self):
        """A janela, e o título sem os números (o contador de não lidos do Gmail pisca)."""
        w, _, t = self._frente(); return w, re.sub(r"\d+", "", t)

    def baixados(self):
        return self._baixados.novos()

    # ── mãos ──
    def _ponto(self, x, y):
        return self.area[0] + max(0, min(self.larg - 1, round(x / self.k))), self.area[1] + max(0, min(self.alt - 1, round(y / self.k)))

    def _mover(self, x, y, palpite=False):
        self._checar(); px, py = self._ponto(x, y)
        with self._leme:
            if palpite and self._clicando:
                return
            self._vez += 1; meu = self._vez; ox, oy = self._pos(); self._passei = ()
        caminho = rota(ox, oy, px, py, self.velocidade, calma=self.calma); t0 = time.perf_counter(); self.mostrar("voar", x=px, y=py, de=[ox, oy], ms=round(1000 * caminho[-1][0]), pts=resumo(caminho, ox, oy), calma=self.calma); self._voando = True
        try:
            for t, cx, cy in caminho:
                while (falta := t - (time.perf_counter() - t0)) > 0:
                    time.sleep(min(falta, .004))
                self._checar()
                with self._leme:
                    if self._vez != meu:
                        return
                    self.x.mover(round(cx), round(cy)); self._passei = (*self._passei[-5:], (round(cx), round(cy))); self._onde, self._passou = self._passei[-1], time.perf_counter()
        finally:
            self._voando = False

    def adiantar(self, x, y):
        def ir():
            try:
                self._mover(x, y, palpite=True)
            except (Pausa, Encerrado, Cancelado):
                pass
        t = threading.Thread(target=ir, daemon=True); self._voo = t, (x, y); t.start()

    def clicar(self, x, y, vezes=1):
        with self._leme:
            self._clicando = True
        try:
            if (v := self._voo) and v[1] == (x, y):
                v[0].join(1)
            self._voo = None; alvo = self._ponto(x, y)
            if self._pos() != alvo:
                self._mover(x, y)
            time.sleep(.02); self._checar(); self.mostrar("clicar", x=alvo[0], y=alvo[1], duplo=vezes == 2)
            with self._leme:
                if self._pos() != alvo:
                    self.x.mover(*alvo)
                self._onde = alvo
                for _ in range(vezes):
                    self.x.botao(1, True); time.sleep(.012); self.x.botao(1, False); time.sleep(.02)
                self._nosso = time.perf_counter() + .25
        finally:
            self._clicando = False

    def digitar(self, t):
        """Pelo `xdotool`, que escreve qualquer letra, com acento ou não. De doze em doze: se ela mexeu ou a janela trocou, o resto não cai no lugar errado."""
        if not self.tem("xdotool"):
            raise OSError(FALTA_XDOTOOL)
        alvo = self._frente()[0]; self.escrito = 0; x, y = self._pos(); self.mostrar("digitar", x=x, y=y, l=0, a=0); t = t.replace("\r", "")
        for i in range(0, len(t), 12):
            self._checar()
            if self._frente()[0] != alvo:
                raise Pausa("a janela mudou enquanto eu digitava")
            self.escrito = i + 12; self._nosso = time.perf_counter() + 5
            try:
                self.rodar(["xdotool", "type", "--delay", "8", "--", t[i:i + 12]])
            finally:
                self._nosso = time.perf_counter() + .25

    def tecla(self, t, mandado=False):
        k = combinacao(t, mandado)
        if not k:
            raise ValueError(f"tecla «{t}» não é minha")
        c = [self.x.codigo(n) for n in k]
        if 0 in c:
            raise ValueError(f"tecla «{t}» não existe neste teclado")
        self._checar(); self._nosso = time.perf_counter() + 5
        if "Escape" in k:
            self._nosso_esc = time.perf_counter()
        try:
            for v in c:
                self.x.tecla(v, True)
            for v in reversed(c):
                self.x.tecla(v, False)
        finally:
            self._nosso = time.perf_counter() + .25

    def midia(self, quer):
        """Pausa ou solta o que está tocando, pelo `playerctl`, se ele existe. Falso = não era o caso; a IA olha a tela."""
        try:
            agora = self.rodar(["playerctl", "status"], prazo=3).decode().strip()
            if (agora == "Playing") != (quer == "pausar"):
                return False
            self.rodar(["playerctl", "pause" if quer == "pausar" else "play"], prazo=3); return True
        except (OSError, subprocess.SubprocessError):
            return False

    def rolar(self, x, y, linhas):
        self._mover(x, y); o = self._onde or (0, 0); self.mostrar("rolar", x=o[0], y=o[1], linhas=linhas)
        for _ in range(max(1, round(abs(linhas) / 3))):            # um dente da roda são três linhas
            self._checar(); self.x.botao(5 if linhas > 0 else 4, True); self.x.botao(5 if linhas > 0 else 4, False); time.sleep(.01)

    def na_tela(self, forma, x, y, l=0, a=0):
        return desenho(forma, *self._ponto(x, y), l / self.k, a / self.k, self.area)

    def copiar(self, t):
        for a in (["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
            if self.tem(a[0]):
                self.rodar(a, str(t).encode()); return
        raise OSError("para copiar, instale «xclip»")

    def print(self):
        if not self.tem("xclip"):
            raise OSError("para copiar a foto, instale «xclip»")
        b = io.BytesIO(); self.foto(self.area).save(b, "PNG"); self.rodar(["xclip", "-selection", "clipboard", "-t", "image/png"], b.getvalue())

    def fechar(self):
        self.parou.set(); self.pessoa.encerrar()


TelaWindows = TelaLinux                                       # é com este nome que o motor a procura (`__init__.py`)


def _exe(pid):
    try:
        return os.path.basename(os.readlink(f"/proc/{pid}/exe")).lower()
    except OSError:
        return ""


def de_desktop(arq):
    """(executável, classe da janela) de um arquivo .desktop."""
    try:
        t = Path(arq).read_text(encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        return "", ""
    e = re.search(r"^Exec\s*=\s*(\S+)", t, re.M); c = re.search(r"^StartupWMClass\s*=\s*(.+)$", t, re.M)
    return (os.path.basename(e[1].strip('"')).lower() if e else ""), (c[1].strip().lower() if c else "")


def mesmo_site(d, site):
    return bool(d) and (d == site or d.endswith("." + site))
