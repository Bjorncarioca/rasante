"""O microfone no Mac (CoreAudio, pelo PortAudio): o som chega em pedaços de 20 ms e só existe na memória. O mesmo contrato de `microfone.py`."""
import queue, threading
import numpy as np
import sounddevice as sd

TAXA, BLOCO = 16000, 320


def _entradas():
    try:
        return [(i, str(d["name"])) for i, d in enumerate(sd.query_devices()) if d.get("max_input_channels", 0) > 0]
    except sd.PortAudioError:
        return []


def listar():
    return [n for _, n in _entradas()]


def padrao():
    """O nome do microfone que o Mac usa quando ninguém escolhe."""
    try:
        return str(sd.query_devices(kind="input")["name"])
    except (sd.PortAudioError, ValueError):
        return next(iter(listar()), "")


class Microfone:
    """`ler(espera)` devolve o próximo pedaço (float32) ou None. `preferido` é o começo do nome; sem achar, vale o padrão do Mac."""

    def __init__(self, preferido=""):
        e = _entradas()
        if not e:
            raise OSError("o Mac não tem microfone ligado")
        self.id = next((i for i, n in e if preferido and (n.startswith(preferido) or preferido.startswith(n))), None); self.fila, self.fim, self.s = queue.Queue(), threading.Event(), None

    def iniciar(self):
        def chegou(dado, n, hora, estado):
            if not self.fim.is_set():
                self.fila.put(np.frombuffer(bytes(dado), "<i2").astype(np.float32) / 32768)
        try:
            self.s = sd.RawInputStream(samplerate=TAXA, blocksize=BLOCO, device=self.id, channels=1, dtype="int16", callback=chegou); self.s.start()
        except (sd.PortAudioError, ValueError) as e:
            raise OSError(f"o Mac não abriu o microfone ({e}); confira a licença em Ajustes do Sistema, Privacidade e Segurança, Microfone") from None

    def ler(self, espera=.1):
        try:
            return self.fila.get(timeout=espera)
        except queue.Empty:
            return None

    def encerrar(self):
        if self.fim.is_set():
            return
        self.fim.set()
        if self.s:
            try:
                self.s.abort(); self.s.close()
            except sd.PortAudioError:
                pass
