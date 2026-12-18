"""O microfone direto do Windows (waveIn), sem programa no meio e sem arquivo: o som chega em pedaços de 20 ms e só existe na memória."""
import ctypes, queue, threading
from ctypes import wintypes as w
import numpy as np

TAXA, BLOCO, N = 16000, 320, 12                                # 20 ms; 12 blocos em rodízio
mm, k32 = ctypes.windll.winmm, ctypes.windll.kernel32
k32.CreateEventW.restype = w.HANDLE; k32.WaitForSingleObject.argtypes = (w.HANDLE, w.DWORD); k32.CloseHandle.argtypes = (w.HANDLE,)


class _FMT(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("tag", w.WORD), ("canais", w.WORD), ("taxa", w.DWORD), ("bps", w.DWORD), ("alinha", w.WORD), ("bits", w.WORD), ("extra", w.WORD)]


class _HDR(ctypes.Structure):
    _fields_ = [("dados", ctypes.c_void_p), ("tam", w.DWORD), ("gravado", w.DWORD), ("usuario", ctypes.c_size_t), ("flags", w.DWORD), ("voltas", w.DWORD), ("prox", ctypes.c_void_p), ("res", ctypes.c_size_t)]


class _CAPS(ctypes.Structure):
    _fields_ = [("mid", w.WORD), ("pid", w.WORD), ("versao", w.UINT), ("nome", w.WCHAR * 32), ("formatos", w.DWORD), ("canais", w.WORD), ("res", w.WORD)]


for _f, _a in (("waveInOpen", (ctypes.POINTER(w.HANDLE), w.UINT, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, w.DWORD)), ("waveInPrepareHeader", (w.HANDLE, ctypes.c_void_p, w.UINT)), ("waveInAddBuffer", (w.HANDLE, ctypes.c_void_p, w.UINT)),
               ("waveInUnprepareHeader", (w.HANDLE, ctypes.c_void_p, w.UINT)), ("waveInStart", (w.HANDLE,)), ("waveInReset", (w.HANDLE,)), ("waveInClose", (w.HANDLE,)), ("waveInGetDevCapsW", (ctypes.c_size_t, ctypes.c_void_p, w.UINT))):
    getattr(mm, _f).argtypes = _a


def listar():
    """Os nomes dos microfones (o Windows corta em 31 letras)."""
    nomes = []
    for i in range(mm.waveInGetNumDevs()):
        c = _CAPS()
        if mm.waveInGetDevCapsW(i, ctypes.byref(c), ctypes.sizeof(c)) == 0:
            nomes.append(c.nome)
    return nomes


def padrao():
    """O nome do microfone que o Windows usa quando ninguém escolhe (não é sempre o primeiro da lista)."""
    n, marcas = w.DWORD(0), w.DWORD(0); nomes = listar()
    mm.waveInMessage.argtypes = (ctypes.c_size_t, w.UINT, ctypes.c_void_p, ctypes.c_void_p); ok = mm.waveInMessage(ctypes.c_size_t(-1).value, 0x2015, ctypes.byref(n), ctypes.byref(marcas)) == 0      # DRVM_MAPPER_PREFERRED_GET
    return nomes[n.value] if ok and n.value < len(nomes) else next(iter(nomes), "")


class Microfone:
    """`ler(espera)` devolve o próximo pedaço (float32) ou None. `preferido` é o começo do nome; sem achar, vale o padrão do Windows."""

    def __init__(self, preferido=""):
        nomes = listar()
        if not nomes:
            raise OSError("o Windows não tem microfone ligado")
        self.id = next((i for i, n in enumerate(nomes) if preferido and (n.startswith(preferido[:31]) or preferido.startswith(n))), 0xFFFFFFFF)
        self.fila, self.fim = queue.Queue(), threading.Event()

    def iniciar(self):
        self.ev, self.h = k32.CreateEventW(None, False, False, None), w.HANDLE()
        f = _FMT(1, 1, TAXA, TAXA * 2, 2, 16, 0)
        if r := mm.waveInOpen(ctypes.byref(self.h), self.id, ctypes.byref(f), self.ev, None, 0x00050000):      # CALLBACK_EVENT
            raise OSError(f"o Windows não abriu o microfone (código {r}); outro programa pode estar com ele, ou a permissão está desligada")
        self.buf = [ctypes.create_string_buffer(BLOCO * 2) for _ in range(N)]; self.hdr = [_HDR(ctypes.addressof(b), BLOCO * 2) for b in self.buf]
        for x in self.hdr:
            mm.waveInPrepareHeader(self.h, ctypes.byref(x), ctypes.sizeof(x)); mm.waveInAddBuffer(self.h, ctypes.byref(x), ctypes.sizeof(x))
        mm.waveInStart(self.h); self.t = threading.Thread(target=self._girar, daemon=True); self.t.start()

    def _girar(self):
        i = 0
        while not self.fim.is_set():
            k32.WaitForSingleObject(self.ev, 200)
            while not self.fim.is_set() and self.hdr[i].flags & 1:                       # WHDR_DONE
                x = self.hdr[i]; self.fila.put(np.frombuffer(self.buf[i].raw[:x.gravado], "<i2").astype(np.float32) / 32768)
                x.flags &= ~1; mm.waveInAddBuffer(self.h, ctypes.byref(x), ctypes.sizeof(x)); i = (i + 1) % N

    def ler(self, espera=.1):
        try:
            return self.fila.get(timeout=espera)
        except queue.Empty:
            return None

    def encerrar(self):
        if self.fim.is_set():
            return
        self.fim.set()
        if hasattr(self, "t"):
            self.t.join(1); mm.waveInReset(self.h)
            for x in self.hdr:
                mm.waveInUnprepareHeader(self.h, ctypes.byref(x), ctypes.sizeof(x))
            mm.waveInClose(self.h); k32.CloseHandle(self.ev)


class Arquivo:
    """Um som gravado no lugar do microfone, no ritmo do relógio (prova)."""

    def __init__(self, pcm, ritmo=1.0):
        self.pcm, self.ritmo, self.fila, self.fim = pcm, ritmo, queue.Queue(), threading.Event()

    def iniciar(self):
        import time

        def tocar():
            self.t0 = time.perf_counter()
            for i in range(0, len(self.pcm), BLOCO):
                if self.fim.is_set():
                    return
                falta = self.t0 + (i + BLOCO) / TAXA / self.ritmo - time.perf_counter()
                if falta > 0:
                    time.sleep(falta)
                self.fila.put(self.pcm[i:i + BLOCO])
        threading.Thread(target=tocar, daemon=True).start()

    ler = Microfone.ler

    def encerrar(self):
        self.fim.set()
