"""A foto da tela SEM a camada do Rasante, com a camada visível para quem grava a tela. Usa a lente de aumento do Windows, que fotografa deixando de fora a janela que a gente disser (medido no notebook em 15/12/2026: 30 ms por foto; a comum, 46).
Só entra no modo de gravação: fora dele a camada some de toda captura e a foto comum basta. O vidro da lente é de uma linha de execução só, que também atende o Windows entre uma foto e outra."""
import ctypes, queue, threading
from ctypes import wintypes as w
from PIL import Image


class _Cabecalho(ctypes.Structure):
    _fields_ = [("largura", w.UINT), ("altura", w.UINT), ("formato", ctypes.c_byte * 16), ("passo", w.UINT), ("inicio", w.UINT), ("tam", ctypes.c_size_t)]


_CHEGOU = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, ctypes.c_void_p, _Cabecalho, ctypes.c_void_p, _Cabecalho, w.RECT, w.RECT, w.HANDLE)


class Vidro:
    """O pedaço que fala com o Windows. Nasce, trabalha e morre na mesma linha de execução. `dlls` = (user32, Magnification), para a prova."""

    def __init__(self, dlls=None):
        self.u, self.m = dlls or (ctypes.WinDLL("user32"), ctypes.WinDLL("Magnification.dll")); u, m = self.u, self.m; self.ligada, self.casa, self.saida = False, None, None
        m.MagSetWindowFilterList.argtypes = [w.HWND, w.DWORD, ctypes.c_int, ctypes.POINTER(w.HWND)]; m.MagSetImageScalingCallback.argtypes = [w.HWND, _CHEGOU]; m.MagSetWindowSource.argtypes = [w.HWND, w.RECT]
        u.CreateWindowExW.restype = w.HWND; u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, *[ctypes.c_int] * 4, w.HWND, w.HMENU, w.HINSTANCE, ctypes.c_void_p]
        u.SetWindowPos.argtypes = [w.HWND, w.HWND, *[ctypes.c_int] * 4, w.UINT]; u.DestroyWindow.argtypes = u.IsWindow.argtypes = [w.HWND]
        try:
            self.ligada = bool(m.MagInitialize())
            self.casa = self.ligada and u.CreateWindowExW(0x08080080, "Static", "", 0x80000000, 0, 0, 1, 1, None, None, None, None)      # nunca é mostrada: existe só para segurar o vidro
            self.vidro = self.casa and u.CreateWindowExW(0, "Magnifier", "", 0x50000000, 0, 0, 1, 1, self.casa, None, None, None)
            self._guarda = _CHEGOU(self._chegou)
            if not self.vidro or not m.MagSetImageScalingCallback(self.vidro, self._guarda):
                raise OSError("a lente do Windows não abriu")
        except Exception:
            self.fechar(); raise

    def _chegou(self, _h, dados, c, *_):
        self.saida = Image.frombuffer("RGB", (c.largura, c.altura), ctypes.string_at(dados + c.inicio, c.passo * c.altura), "raw", "BGRX", c.passo, 1); return True

    def foto(self, area, fora):
        """A imagem, ou None: o Windows não aceitou deixar a janela de fora, não fotografou, ou veio de outro tamanho (a resolução trocou no meio)."""
        x, y, x2, y2 = area; self.saida = None
        if not all(self.u.IsWindow(h) for h in fora):          # o Windows aceita calado uma janela que já não existe, e a camada sairia na foto
            return None
        self.u.SetWindowPos(self.vidro, None, 0, 0, x2 - x, y2 - y, 0x0016)
        if not self.m.MagSetWindowFilterList(self.vidro, 0, len(fora), (w.HWND * len(fora))(*fora)) or not self.m.MagSetWindowSource(self.vidro, w.RECT(x, y, x2, y2)):      # 0 = estas ficam de fora
            return None
        return self.saida if self.saida and self.saida.size == (x2 - x, y2 - y) else None

    def atender(self):
        msg = w.MSG()
        while self.u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            self.u.DispatchMessageW(ctypes.byref(msg))

    def fechar(self):
        if self.casa:
            self.u.DestroyWindow(self.casa); self.casa = None
        if self.ligada:
            self.m.MagUninitialize(); self.ligada = False


_UMA = threading.Lock()                                       # duas lentes vivas no mesmo programa: a segunda não fotografa. Ao fechar e reabrir depressa, a nova espera a velha acabar


class Lente:
    """`foto(area, fora)`: a imagem da área sem as janelas `fora`, ou None. Uma foto que falha é só uma foto; três seguidas, ou o vidro que não abre, e a lente está `morta`."""
    SEGUIDAS = 3

    def __init__(self, vidro=Vidro):
        self.vidro, self.pedidos, self.linha, self.morta, self.fechada, self.falhas = vidro, queue.Queue(), None, False, False, 0

    def foto(self, area, fora, espera=1.5):
        if self.morta or self.fechada:
            return None
        volta = queue.Queue(); self.pedidos.put((area, fora, volta))      # o pedido antes da linha: se o vidro não abrir, ela o devolve na hora
        if not self.linha:
            self.linha = threading.Thread(target=self._viver, daemon=True); self.linha.start()
        try:
            im = volta.get(timeout=espera)
        except queue.Empty:
            im = None
        if self.fechada:
            return None
        self.falhas = 0 if im else self.falhas + 1; self.morta = self.morta or self.falhas >= self.SEGUIDAS
        return None if im is None or preta(im) else im         # toda preta é suspeita, mas pode ser um filme no escuro: quem chama confere com a foto comum, e a lente continua

    def fechar(self):
        self.fechada = True; self.pedidos.put(None)

    def _viver(self):
        with _UMA:
            self._trabalhar()

    def _trabalhar(self):
        v, tam = None, None
        try:
            v = self.vidro()
            while True:
                v.atender()
                try:
                    p = self.pedidos.get(timeout=.05)
                except queue.Empty:
                    continue
                if p is None:
                    return
                im, novo = None, (p[0][2] - p[0][0], p[0][3] - p[0][1])
                try:
                    if tam and novo != tam:                    # outro monitor, outra resolução: mudar o tamanho do vidro aberto derruba o programa inteiro (medido em 15/12/2026)
                        v.fechar(); v = self.vidro()
                    tam = novo; im = v.foto(*p[:2])
                finally:
                    p[2].put(im)
        except Exception:
            self.morta = True
        finally:
            if v:
                v.fechar()
            while not self.pedidos.empty():                    # ninguém fica esperando por uma lente que acabou
                if p := self.pedidos.get():
                    p[2].put(None)


def preta(im):
    return im.resize((32, 20)).convert("L").getextrema()[1] < 6
