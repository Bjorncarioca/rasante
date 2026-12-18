"""Quando a PESSOA mexe no mouse ou digita. Usa a entrada crua do Windows: ela conta de qual aparelho veio cada toque (os nossos não têm aparelho) e não fica no meio do caminho, então não
atrasa o mouse de ninguém, como faria um gancho. Nenhuma tecla é guardada: só o horário."""
import ctypes, threading, time
from ctypes import wintypes as w

u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
u32.DefWindowProcW.argtypes, u32.DefWindowProcW.restype = (w.HWND, w.UINT, w.WPARAM, w.LPARAM), ctypes.c_ssize_t
u32.CreateWindowExW.restype = w.HWND
u32.CreateWindowExW.argtypes = (w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID)
u32.UnregisterClassW.argtypes = (w.LPCWSTR, w.HINSTANCE)
k32.GetModuleHandleW.restype, k32.GetModuleHandleW.argtypes = w.HINSTANCE, (w.LPCWSTR,)


class _CLASSE(ctypes.Structure):
    _fields_ = [("style", w.UINT), ("proc", WNDPROC), ("a", ctypes.c_int), ("b", ctypes.c_int), ("inst", w.HINSTANCE), ("icone", w.HANDLE), ("cursor", w.HANDLE), ("fundo", w.HANDLE), ("menu", w.LPCWSTR), ("nome", w.LPCWSTR)]


class _APARELHO(ctypes.Structure):
    _fields_ = [("pagina", w.USHORT), ("uso", w.USHORT), ("flags", w.DWORD), ("janela", w.HWND)]


class _CABECA(ctypes.Structure):
    _fields_ = [("tipo", w.DWORD), ("tam", w.DWORD), ("aparelho", w.HANDLE), ("wp", w.WPARAM)]


class _MOUSE(ctypes.Structure):
    _fields_ = [("flags", w.USHORT), ("_", w.USHORT), ("botoes", w.USHORT), ("dado", w.USHORT), ("crus", w.ULONG), ("dx", w.LONG), ("dy", w.LONG), ("extra", w.ULONG)]


class _TECLA(ctypes.Structure):
    _fields_ = [("make", w.USHORT), ("flags", w.USHORT), ("reservado", w.USHORT), ("vk", w.USHORT), ("msg", w.UINT), ("extra", w.ULONG)]


SOLTAS = {0x10, 0x11, 0x12, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x1B}      # Shift, Ctrl, Alt, Win e Esc sozinhos não são «a pessoa voltou a trabalhar»


class Pessoa:
    """`quando` é o horário da última mexida dela (None = ainda não mexeu). Só conta depois de `ligar()`."""

    def __init__(self, minha_janela=lambda: False):
        self.quando, self.motivo, self.minha, self.ligada, self._soma, self._desde = None, "", minha_janela, False, 0, 0.0
        self.ok = threading.Event(); self.linha = threading.Thread(target=self._ouvir, daemon=True); self.linha.start(); self.ok.wait(2)

    def ligar(self, sim=True):
        self.quando, self._soma, self.ligada = None, 0, sim

    def encerrar(self):
        """O Rasante fechou: o Windows para de mandar cada movimento do mouse para cá. Espera acabar, porque desligar vale para o programa todo: feito depois, calaria a vigia da próxima abertura."""
        u32.PostThreadMessageW(self._quem, 0x0012, 0, 0); self.linha.join(1)      # 0x12 = WM_QUIT

    def parada_ha(self):
        return float("inf") if self.quando is None else time.perf_counter() - self.quando

    def mexeu(self, tipo, dx=0, dy=0, botao=0, vk=0):
        """Um toque de verdade. Esbarrão de mouse (menos de 12 px em meio segundo) não conta."""
        if not self.ligada:
            return
        agora = time.perf_counter()
        if tipo == "mouse" and not botao:
            self._soma = (self._soma if agora - self._desde < .5 else 0) + abs(dx) + abs(dy)
            if self._soma == abs(dx) + abs(dy):
                self._desde = agora
            if self._soma < 12:
                return
        elif tipo == "tecla" and (vk in SOLTAS or self.minha()):
            return
        self.quando, self.motivo, self.como = agora, "pegou o mouse" if tipo == "mouse" else "voltou a digitar", f"aparelho: {tipo} {dx},{dy} botão {botao}"

    def _proc(self, h, msg, wp, lp):
        if msg == 0x00FF:                                     # WM_INPUT
            n = w.UINT(0); c = ctypes.sizeof(_CABECA)
            u32.GetRawInputData(ctypes.c_void_p(lp), 0x10000003, None, ctypes.byref(n), c)
            b = ctypes.create_string_buffer(n.value)
            if n.value >= c and u32.GetRawInputData(ctypes.c_void_p(lp), 0x10000003, b, ctypes.byref(n), c) == n.value:
                cab = _CABECA.from_buffer(b)
                if cab.aparelho:                              # toque nosso (SendInput) chega sem aparelho
                    if cab.tipo == 0:
                        m = _MOUSE.from_buffer(b, c); self.mexeu("mouse", m.dx, m.dy, m.botoes)
                    elif cab.tipo == 1:
                        t = _TECLA.from_buffer(b, c)
                        if not t.flags & 1:
                            self.mexeu("tecla", vk=t.vk)
        return u32.DefWindowProcW(h, msg, wp, lp)

    def _ouvir(self):
        self._quem = k32.GetCurrentThreadId(); self._p = WNDPROC(self._proc); inst = k32.GetModuleHandleW(None); nome = f"RasantePessoa{id(self)}"
        c = _CLASSE(0, self._p, 0, 0, inst, None, None, None, None, nome); u32.RegisterClassW(ctypes.byref(c))
        h = u32.CreateWindowExW(0, nome, nome, 0, 0, 0, 0, 0, w.HWND(-3), None, inst, None)      # -3 = janela só de mensagem, invisível
        self._janela = h; a = (_APARELHO * 2)(_APARELHO(1, 2, 0x100, h), _APARELHO(1, 6, 0x100, h))                   # mouse e teclado, mesmo com outra janela na frente
        self.funciona = bool(h and u32.RegisterRawInputDevices(a, 2, ctypes.sizeof(_APARELHO))); self.ok.set()
        m = w.MSG()
        while u32.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            u32.DispatchMessageW(ctypes.byref(m))
        u32.RegisterRawInputDevices((_APARELHO * 2)(_APARELHO(1, 2, 1, None), _APARELHO(1, 6, 1, None)), 2, ctypes.sizeof(_APARELHO)); u32.DestroyWindow(w.HWND(h)); self.limpa = bool(u32.UnregisterClassW(nome, inst))      # 1 = tira
