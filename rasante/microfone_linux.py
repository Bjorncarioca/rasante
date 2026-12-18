"""O microfone no Linux (prévia): pelo programa de gravar que já vem com o sistema (PipeWire, PulseAudio ou ALSA), em som cru pela saída dele. Nenhuma biblioteca Python a mais.
O som chega em pedaços de 20 ms e só existe na memória. O mesmo contrato de `microfone.py`."""
import queue, shutil, subprocess, threading, time
import numpy as np

TAXA, BLOCO = 16000, 320
GRAVADORES = (("pw-record", lambda d: ["pw-record", "--rate", "16000", "--channels", "1", "--format", "s16", *(["--target", d] if d else []), "-"]),
              ("parecord", lambda d: ["parecord", "--raw", "--rate=16000", "--channels=1", "--format=s16le", *([f"--device={d}"] if d else [])]),
              ("arecord", lambda d: ["arecord", "-q", "-t", "raw", "-f", "S16_LE", "-r", "16000", "-c", "1", *(["-D", d] if d else [])]))
FALTA = "não achei um programa de gravar som: instale «pipewire-bin», «pulseaudio-utils» ou «alsa-utils» (veja linux/COMO-INSTALAR.txt)"


def _rodar(*a):
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=4).stdout if shutil.which(a[0]) else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def gravador():
    """(nome, como chamar) do primeiro programa de gravar que existe, ou None."""
    return next(((n, f) for n, f in GRAVADORES if shutil.which(n)), None)


def listar():
    """Os nomes das entradas de som: as do PulseAudio/PipeWire, se ele estiver de pé; senão, as do ALSA."""
    if l := [x.split("\t")[1] for x in _rodar("pactl", "list", "short", "sources").splitlines() if x.count("\t") >= 2 and ".monitor" not in x.split("\t")[1]]:
        return l
    return [x for x in _rodar("arecord", "-L").splitlines() if x and not x[0].isspace() and x not in ("null",)] or (["default"] if gravador() else [])


def padrao():
    """O nome da entrada que o sistema usa quando ninguém escolhe."""
    return _rodar("pactl", "get-default-source").strip() or next(iter(listar()), "")


class Microfone:
    """`ler(espera)` devolve o próximo pedaço (float32) ou None. `preferido` é o começo do nome; sem achar, vale o padrão do sistema."""

    def __init__(self, preferido=""):
        self.g = gravador()
        if not self.g:
            raise OSError(FALTA)
        self.id = next((n for n in listar() if preferido and (n.startswith(preferido) or preferido.startswith(n))), ""); self.fila, self.fim, self.p = queue.Queue(), threading.Event(), None

    def iniciar(self):
        try:
            self.p = subprocess.Popen(self.g[1](self.id), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        except OSError as e:
            raise OSError(f"o Linux não abriu o microfone ({e})") from None
        threading.Thread(target=self._girar, daemon=True).start()

    def _girar(self):
        resto = b""
        while not self.fim.is_set():
            d = self.p.stdout.read(BLOCO * 2)
            if not d:                                          # o gravador morreu: quem lê percebe pelo silêncio, como no Windows
                return
            resto += d
            while len(resto) >= BLOCO * 2:
                self.fila.put(np.frombuffer(resto[:BLOCO * 2], "<i2").astype(np.float32) / 32768); resto = resto[BLOCO * 2:]

    def ler(self, espera=.1):
        try:
            return self.fila.get(timeout=espera)
        except queue.Empty:
            return None

    def encerrar(self):
        if self.fim.is_set():
            return
        self.fim.set()
        if self.p:
            self.p.terminate()
            try:
                self.p.wait(2)
            except subprocess.TimeoutExpired:
                self.p.kill()


class Arquivo:
    """Um som gravado no lugar do microfone, no ritmo do relógio (prova)."""

    def __init__(self, pcm, ritmo=1.0):
        self.pcm, self.ritmo, self.fila, self.fim = pcm, ritmo, queue.Queue(), threading.Event()

    def iniciar(self):
        def tocar():
            t0 = time.perf_counter()
            for i in range(0, len(self.pcm), BLOCO):
                if self.fim.is_set():
                    return
                if (falta := t0 + (i + BLOCO) / TAXA / self.ritmo - time.perf_counter()) > 0:
                    time.sleep(falta)
                self.fila.put(self.pcm[i:i + BLOCO])
        threading.Thread(target=tocar, daemon=True).start()

    ler = Microfone.ler

    def encerrar(self):
        self.fim.set()
