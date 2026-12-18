"""Há som saindo do computador? Só o volume do que está tocando, nunca o som. Serve para «pausa» não virar «toca»: a tecla de mídia do Windows é uma só para as duas coisas."""
import ctypes, sys, time
from ctypes import c_float, c_void_p, byref, POINTER


class _Guid(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]


def _guid(t):
    import uuid
    return _Guid.from_buffer_copy(uuid.UUID(t).bytes_le)


def _chamar(obj, n, *tipos_e_valores):
    """O método `n` da tabela de um objeto do Windows."""
    tipos, valores = tipos_e_valores[::2], tipos_e_valores[1::2]; tabela = ctypes.cast(obj, POINTER(POINTER(c_void_p)))[0]
    r = ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, *tipos)(tabela[n])(obj, *valores)
    if r < 0:
        raise OSError(f"o som do Windows não respondeu ({r & 0xFFFFFFFF:08x})")


def tocando(ms=350):
    """Verdadeiro se saiu algum som nos próximos `ms`; None se não dá para saber."""
    if sys.platform != "win32":
        return None
    o, soltar = ctypes.windll.ole32, []; o.CoCreateInstance.argtypes = [c_void_p, c_void_p, ctypes.c_uint32, c_void_p, c_void_p]; o.CoCreateInstance.restype = ctypes.c_long; nosso = o.CoInitializeEx(None, 0) >= 0
    try:
        e, d, m, v = c_void_p(), c_void_p(), c_void_p(), c_float()
        if o.CoCreateInstance(byref(_guid("BCDE0395-E52F-467C-8E3D-C4579291692E")), None, 23, byref(_guid("A95664D2-9614-4F35-A746-DE8DB63617E6")), byref(e)) < 0:
            return None
        soltar.append(e); _chamar(e, 4, ctypes.c_int, 0, ctypes.c_int, 1, c_void_p, byref(d)); soltar.append(d)
        _chamar(d, 3, c_void_p, byref(_guid("C02216F6-8C67-4B5B-9D00-D008E73E0064")), ctypes.c_uint32, 23, c_void_p, None, c_void_p, byref(m)); soltar.append(m)
        fim = time.perf_counter() + ms / 1000
        while True:
            _chamar(m, 3, c_void_p, byref(v))
            if v.value > .0005:
                return True
            if time.perf_counter() >= fim:
                return False
            time.sleep(.015)
    except OSError:                                            # sem alto-falante, ou trocando de aparelho
        return None
    finally:
        for x in reversed(soltar):
            try:
                _chamar(x, 2)
            except OSError:
                pass
        if nosso:
            o.CoUninitialize()
