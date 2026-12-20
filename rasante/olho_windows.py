"""O olho e a mão da mão ligeira, no Windows: foto só do pedaço do jogo, já reduzida, e gestos sem espera nenhuma. Quem pensa é `ligeiro.py`."""
import ctypes, threading, time
from ctypes import wintypes as w

import numpy as np

u32, g32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
for f in (u32.GetTopWindow, u32.GetWindow, u32.GetForegroundWindow):
    f.restype = ctypes.c_void_p
u32.GetTopWindow.argtypes, u32.GetWindow.argtypes, u32.GetWindowRect.argtypes, u32.IsWindowVisible.argtypes, u32.IsIconic.argtypes = [ctypes.c_void_p], [ctypes.c_void_p, w.UINT], [ctypes.c_void_p, ctypes.POINTER(w.RECT)], [ctypes.c_void_p], [ctypes.c_void_p]
for f, r, a in ((u32.GetDC, ctypes.c_void_p, [ctypes.c_void_p]), (u32.ReleaseDC, ctypes.c_int, [ctypes.c_void_p] * 2), (g32.CreateCompatibleDC, ctypes.c_void_p, [ctypes.c_void_p]), (g32.SelectObject, ctypes.c_void_p, [ctypes.c_void_p] * 2), (g32.DeleteObject, ctypes.c_int, [ctypes.c_void_p]), (g32.DeleteDC, ctypes.c_int, [ctypes.c_void_p]),
                (g32.CreateDIBSection, ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_void_p, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.DWORD]), (g32.StretchBlt, ctypes.c_int, [ctypes.c_void_p, *[ctypes.c_int] * 4, ctypes.c_void_p, *[ctypes.c_int] * 4, w.DWORD]), (g32.SetStretchBltMode, ctypes.c_int, [ctypes.c_void_p, ctypes.c_int])):
    f.restype, f.argtypes = r, a


class _CAB(ctypes.Structure):
    _fields_ = [("t", w.DWORD), ("l", w.LONG), ("a", w.LONG), ("p", w.WORD), ("b", w.WORD), ("c", w.DWORD), ("i", w.DWORD), ("x", w.LONG), ("y", w.LONG), ("u", w.DWORD), ("m", w.DWORD)]


def guardada(h):
    """Janela que o Windows diz visível e não mostra (programa da loja suspenso, outra área de trabalho)."""
    v = w.DWORD(); ctypes.windll.dwmapi.DwmGetWindowAttribute(w.HWND(h), 14, ctypes.byref(v), 4); return bool(v.value)


def por_cima(area, dona=None):
    """As janelinhas de outros programas que estão por cima do jogo (a barra de um ditado, um aviso, um relógio): [(x, y, x, y)] em pontos da tela. Para quem joga não existem, e já foram tomadas por peça (20/12/2026: a barra do ditado virou
    obstáculo, adversário e bola). Camada que cobre quase tudo é transparente, ou ninguém estaria jogando: não conta."""
    dona = dona or u32.GetForegroundWindow(); x, y, l, a = area; s = []; h = u32.GetTopWindow(None); r = w.RECT()
    for _ in range(600):
        if not h or h == dona:
            break
        if u32.IsWindowVisible(h) and not u32.IsIconic(h) and u32.GetWindowRect(h, ctypes.byref(r)):
            x0, y0, x1, y1 = max(x, r.left), max(y, r.top), min(x + l, r.right), min(y + a, r.bottom)
            if x1 > x0 and y1 > y0 and (x1 - x0) * (y1 - y0) < .2 * l * a and not guardada(h):
                s.append((x0, y0, x1, y1))
        h = u32.GetWindow(h, 2)
    return s


class Olho:
    """A área do jogo em pontos da tela (x, y, largura, altura), vista com `lado` pontos de largura."""

    def __init__(self, area, lado=500, seguido=True):
        self.area = [int(v) for v in area]; self.l = min(lado, self.area[2]); self.a = max(1, round(self.area[3] * self.l / self.area[2])); self.escala = self.area[2] / self.l
        self.tela = u32.GetDC(None); self.dc = g32.CreateCompatibleDC(self.tela); p = ctypes.c_void_p(); c = _CAB(ctypes.sizeof(_CAB), self.l, -self.a, 1, 32, 0, 0, 0, 0, 0, 0)
        self.bmp = g32.CreateDIBSection(self.dc, ctypes.byref(c), 0, ctypes.byref(p), None, 0); self.antes = g32.SelectObject(self.dc, self.bmp); g32.SetStretchBltMode(self.dc, 3)
        self.dona, self.vez, self.tapa, self.fundo = u32.GetForegroundWindow(), 0, [], None
        self.vista = np.ctypeslib.as_array(ctypes.cast(p, ctypes.POINTER(ctypes.c_ubyte)), (self.a, self.l, 4))
        self._cv, self._ult, self._lido, self._fim, self._erro, self._linha = threading.Condition(), None, 0, False, None, None
        if seguido:                                            # uma linha só fotografa, e quem joga pensa enquanto isso: a foto espera o quadro seguinte da tela (~15 ms), e foto e conta, uma depois da outra, passavam de 16,7 ms e perdiam um quadro em dois (notebook, 20/12/2026)
            self._linha = threading.Thread(target=self._fotografar, daemon=True); self._linha.start()

    def _fotografar(self):
        n = 0
        while not self._fim:
            try:
                r = self._tirar()
            except OSError as e:
                r = e
            n += 1
            with self._cv:
                self._ult = r, n; self._cv.notify_all()
            if isinstance(r, OSError):
                time.sleep(.05)

    def ver(self):
        """(a imagem em vermelho, verde e azul; a hora em que foi tirada). Sempre uma foto que ainda não se viu."""
        if not self._linha:
            return self._tirar()
        with self._cv:
            if not self._cv.wait_for(lambda: self._ult and self._ult[1] > self._lido or self._fim, 1.0):
                raise OSError("a tela parou de chegar")
            if self._fim:
                raise OSError("o olho fechou")
            r, self._lido = self._ult
        if isinstance(r, OSError):
            raise r
        return r

    def _tirar(self):
        x, y, l, a = self.area; t = time.perf_counter()
        if not g32.StretchBlt(self.dc, 0, 0, self.l, self.a, self.tela, x, y, l, a, 0x00CC0020):
            raise OSError("não consegui ver a tela")
        g32.GdiFlush(); q = self.vista[:, :, 2::-1].copy()
        if not self.vez % 90:                                  # de segundo e meio em segundo e meio: um aviso pode aparecer no meio
            e = self.escala; self.tapa = [(int((a0 - x) / e), int((b0 - y) / e), int((a1 - x) / e) + 1, int((b1 - y) / e) + 1) for a0, b0, a1, b1 in por_cima(self.area, self.dona)]
        self.vez += 1
        if self.tapa:                                          # o fundo é o deste quadro: com o da tela de entrada, o remendo virava peça no primeiro segundo e meio
            from .ligeiro import fundo_de
            self.fundo = fundo_de(q).astype(np.uint8)
        for x0, y0, x1, y1 in self.tapa:
            q[y0:y1, x0:x1] = self.fundo
        return q, t

    def fechar(self):
        with self._cv:
            self._fim = True; self._cv.notify_all()
        if self._linha:
            self._linha.join(1)
        g32.SelectObject(self.dc, self.antes); g32.DeleteObject(self.bmp); g32.DeleteDC(self.dc); u32.ReleaseDC(None, self.tela)


class _RATO(ctypes.Structure):
    _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("d", w.DWORD), ("f", w.DWORD), ("t", w.DWORD), ("e", ctypes.c_size_t)]


class _TECLA(ctypes.Structure):
    _fields_ = [("vk", w.WORD), ("sc", w.WORD), ("f", w.DWORD), ("t", w.DWORD), ("e", ctypes.c_size_t)]


class _U(ctypes.Union):
    _fields_ = [("m", _RATO), ("k", _TECLA)]


class _ENT(ctypes.Structure):
    _fields_ = [("tipo", w.DWORD), ("u", _U)]


VK = {"left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28, "space": 0x20, "enter": 0x0D, **{c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"}}
NOSSA = 0x0D17AD1                                             # o mesmo carimbo de `telas_windows`: o vigia sabe que o toque é nosso


u32.WindowFromPoint.restype, u32.WindowFromPoint.argtypes = ctypes.c_void_p, [w.POINT]; u32.GetAncestor.restype, u32.GetAncestor.argtypes = ctypes.c_void_p, [ctypes.c_void_p, w.UINT]; u32.GetForegroundWindow.restype = ctypes.c_void_p


def da_frente(x, y):
    """Quem recebe um clique neste ponto é a janela da frente? Um aviso do Windows aparece por cima do jogo sem tomar a frente."""
    return u32.GetAncestor(u32.WindowFromPoint(w.POINT(int(x), int(y))), 2) == u32.GetForegroundWindow()


class Maos:
    """Os gestos da estratégia, na área do jogo e em mais lugar nenhum. Solta tudo no fim."""

    def __init__(self, area, escala_x=1.0, escala_y=1.0, levar=u32.SetCursorPos, pode=lambda x, y: True, tocamos=lambda: None):
        self.pode, self.tocamos = pode, tocamos               # `pode(x, y)`: ali em cima está mesmo a janela do jogo, e não um aviso do Windows? `tocamos()`: o vigia fica sabendo que o toque foi nosso
        self.area, self.ex, self.ey, self.presas, self.tocou, self.ult, self.levar = area, escala_x, escala_y, set(), {}, None, levar      # `levar(x, y)`: o motor leva o ponteiro por ali, para saber que foi ele, e não a pessoa

    def _enviar(self, *e):
        a = (_ENT * len(e))(*e); self.tocamos(); u32.SendInput(len(e), a, ctypes.sizeof(_ENT))

    def _t(self, n, solta=False):
        vk = VK[n]; self._enviar(_ENT(1, _U(k=_TECLA(vk, u32.MapVirtualKeyW(vk, 0), (2 if solta else 0) | (1 if vk in (0x25, 0x26, 0x27, 0x28) else 0), 0, NOSSA))))

    def _b(self, f):
        self._enviar(_ENT(0, _U(m=_RATO(0, 0, 0, f, 0, NOSSA))))

    def ponto(self, x, y):
        ax, ay, l, a = self.area; return ax + max(2, min(l - 3, round(x * self.ex))), ay + max(2, min(a - 3, round(y * self.ey)))

    def fazer(self, g, t):
        q = g[0]
        if q in ("ir", "clicar"):
            p = self.ponto(g[1], g[2])
            if p != self.ult:
                self.levar(*p); self.ult = p
            if q == "clicar" and t - self.tocou.get("rato", -9) > .03 and self.pode(*p):
                self.tocou["rato"] = t; self._b(2); self._b(4)
        elif g[1] in VK:
            if q == "tecla" and t - self.tocou.get(g[1], -9) > .05:
                self.tocou[g[1]] = t; self._t(g[1]); self._t(g[1], True)
            elif q == "segurar" and g[1] not in self.presas:
                self.presas.add(g[1]); self._t(g[1])
            elif q == "soltar" and g[1] in self.presas:
                self.presas.discard(g[1]); self._t(g[1], True)

    def soltar(self):
        for n in list(self.presas):
            self._t(n, True)
        self.presas.clear()
