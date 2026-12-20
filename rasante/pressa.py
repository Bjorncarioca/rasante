"""O motor roda sem janela, e o Windows põe quem não tem janela nos núcleos econômicos: no PC com núcleos de dois tipos, cada transcrição levava 0,28 a 0,46 s em vez de 0,06 a 0,13 s (medido em 20/12/2026).
Com o Rasante aberto, ou ouvindo o próprio nome, pede os núcleos rápidos; no resto do tempo devolve a escolha ao Windows, para não gastar bateria."""
import ctypes, sys, threading

_trava, _quantos = threading.Lock(), 0


class _Ritmo(ctypes.Structure):
    _fields_ = [("versao", ctypes.c_ulong), ("controle", ctypes.c_ulong), ("estado", ctypes.c_ulong)]


def _pedir(sim):
    """Devolve se o Windows aceitou; fora do Windows 10/11 não faz nada."""
    if sys.platform != "win32":
        return False
    try:
        k = ctypes.WinDLL("kernel32"); k.GetCurrentProcess.restype = ctypes.c_void_p; k.SetProcessInformation.argtypes = ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong
        r = _Ritmo(1, 1 if sim else 0, 0); return bool(k.SetProcessInformation(k.GetCurrentProcess(), 4, ctypes.byref(r), ctypes.sizeof(r)))      # 4 = ProcessPowerThrottling; controle 1 = a velocidade; estado 0 = sem freio
    except (OSError, AttributeError):
        return False


class Pressa:
    """`with Pressa():` os núcleos rápidos enquanto durar. Um dentro do outro vale até o de fora acabar."""

    def __enter__(self):
        global _quantos
        with _trava:
            _quantos += 1
            if _quantos == 1:
                _pedir(True)

    def __exit__(self, *_):
        global _quantos
        with _trava:
            _quantos -= 1
            if not _quantos:
                _pedir(False)
