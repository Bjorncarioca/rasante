"""Pergunta ao Windows se quem está ali é a dona da conta: rosto, digital ou PIN (Windows Hello). Só a aba «Senhas» usa, para mostrar ou copiar uma senha guardada.
Sem pacote novo: fala direto com a peça do Windows (WinRT), por números de interface. A janela dele precisa de uma janela nossa por baixo, senão nasce escondida."""
import ctypes, sys, time, uuid


class _Id(ctypes.Structure):
    _fields_ = [("b", ctypes.c_ubyte * 16)]


def _id(t):
    return _Id.from_buffer_copy(uuid.UUID(t).bytes_le)


CLASSE = "Windows.Security.Credentials.UI.UserConsentVerifier"
FABRICA, PARA_JANELA = "af4f3f91-564c-4ddc-b8b5-973447627c65", "39e050c3-4e74-441a-8dc0-b81104df949c"
PODE, RESULTADO, ANDAMENTO = "ddd384f3-d818-5d83-ab4b-32119c28587c", "fd596ffd-2318-558f-9dbe-d21df43764a5", "00000036-0000-0000-c000-000000000046"      # IAsyncOperation<disponibilidade>, IAsyncOperation<resultado>, IAsyncInfo


def _chama(obj, n, *a):
    """O método `n` da tabela do objeto. Devolve o HRESULT."""
    tabela = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p)); return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *[type(x) if isinstance(x, ctypes._SimpleCData) else ctypes.c_void_p for x in a])(tabela[n])(obj, *a)


def _janela():
    """A pergunta do Windows que está na tela, ou 0. A que já respondeu fica um tempo escondida (14 = coberta pelo Windows): essa não conta."""
    from ctypes import wintypes as w
    u, achou = ctypes.WinDLL("user32"), []

    def uma(h, _):
        b, coberta = ctypes.create_unicode_buffer(60), w.DWORD(); u.GetClassNameW(w.HWND(h), b, 60)
        if b.value == "Credential Dialog Xaml Host" and u.IsWindowVisible(w.HWND(h)):
            ctypes.WinDLL("dwmapi").DwmGetWindowAttribute(w.HWND(h), 14, ctypes.byref(coberta), 4); achou.extend([] if coberta.value else [h])
        return not achou
    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(uma), 0); return achou[0] if achou else 0


def _trazer(antes):
    """Quem pede é o motor, e quem está na frente é o painel: o Windows abre a pergunta ATRÁS dele, e só um ícone pisca na barra de tarefas (medido em 19/12/2026, num notebook com PIN). Devolve True quando ela está na frente."""
    from .telas_windows import para_frente, u32
    h = _janela(); return bool(h and h != antes and (u32.GetForegroundWindow() == h or para_frente(h)))


def _espera(op, prazo, trazer=lambda: True):
    """O número que a operação devolveu, ou None se falhou, se a pessoa demorou ou se ela fechou. `trazer` corre até dar certo, uma vez só: depois, se ela for a outra janela, ninguém a puxa de volta."""
    info, i, fim, veio = ctypes.c_void_p(), _id(ANDAMENTO), time.time() + prazo, False
    if _chama(op, 0, ctypes.byref(i), ctypes.byref(info)) < 0:
        return None
    try:
        estado = ctypes.c_int(0)
        while _chama(info, 7, ctypes.byref(estado)) >= 0 and estado.value == 0 and time.time() < fim:      # 0 = ainda está na tela
            time.sleep(.05); veio = veio or trazer()
        if estado.value != 1:
            _chama(info, 9); return None                      # 9 = cancelar
        r = ctypes.c_int(-1); return r.value if _chama(op, 8, ctypes.byref(r)) >= 0 else None
    finally:
        _chama(info, 2)


class SemPeca(OSError):
    """Este Windows não tem a peça que pergunta."""


class _Windows:
    """As duas peças do Windows, soltas no fim."""

    def __enter__(self):
        self.rt = ctypes.WinDLL("api-ms-win-core-winrt-l1-1-0"); self.tx = ctypes.WinDLL("api-ms-win-core-winrt-string-l1-1-0"); self.soltar, self.textos = [], []; self.rt.RoInitialize(1); self.nome = self.texto(CLASSE); return self      # 1 = de qualquer linha

    def texto(self, t):
        h = ctypes.c_void_p(); self.tx.WindowsCreateString(ctypes.c_wchar_p(t), ctypes.c_uint(len(t)), ctypes.byref(h)); self.textos.append(h); return h

    def pede(self, qual, *a):
        """Chama o primeiro método da peça; devolve a operação que ele abriu."""
        f, i, op = ctypes.c_void_p(), _id(qual), ctypes.c_void_p()
        if self.rt.RoGetActivationFactory(self.nome, ctypes.byref(i), ctypes.byref(f)) < 0 or not f.value:
            raise SemPeca("o Windows não respondeu")
        self.soltar.append(f)
        if _chama(f, 6, *a, ctypes.byref(op)) < 0 or not op.value:
            raise OSError("o Windows não abriu")
        self.soltar.append(op); return op

    def __exit__(self, *_):
        for x in reversed(self.soltar):
            _chama(x, 2)
        for h in self.textos:
            self.tx.WindowsDeleteString(h)


NAO_HA = 1, 2, 3                                              # sem aparelho, ninguém cadastrou, a empresa desligou


def tem():
    """É para perguntar? Só não é quando o Windows diz com todas as letras que não há rosto, digital nem PIN. Ocupado (4: já há uma pergunta na tela), lento ou com erro não é «não há»: pergunta, e sem confirmação não mostra."""
    if sys.platform != "win32":
        return False
    try:
        with _Windows() as w:
            return _espera(w.pede(FABRICA), 10) not in NAO_HA
    except SemPeca:
        return False
    except OSError:
        return True


def dono(janela, porque, prazo=90):
    """O Windows confirmou que é ela? Falso se não confirmou, se demorou ou se ela fechou."""
    try:
        with _Windows() as w:
            i, velha = _id(RESULTADO), _janela(); return _espera(w.pede(PARA_JANELA, ctypes.c_void_p(janela), w.texto(porque), ctypes.byref(i)), prazo, lambda: _trazer(velha)) == 0      # 0 = confirmado
    except OSError:
        return False
