"""A conversa entre o motor (Python) e a camada que se vê na tela (Electron): uma mensagem JSON por linha, numa porta só desta máquina, com uma senha que nasce a cada abertura."""
import json, queue, socket, sys, threading, traceback


class Canal:
    """Lado do motor. `enviar` nunca trava o voo: se a camada cair, o trabalho segue e `caiu` fica ligado."""

    def __init__(self, porta, senha, ao_receber=lambda m: None):
        self.s = socket.create_connection(("127.0.0.1", porta), timeout=5); self.s.settimeout(None)
        self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.ao_receber, self.caiu, self.fila = ao_receber, threading.Event(), queue.Queue(400)
        self._escrever({"tipo": "ola", "senha": senha})
        for f in (self._sair, self._entrar):
            threading.Thread(target=f, daemon=True).start()

    def enviar(self, tipo, **k):
        try:
            self.fila.put_nowait({"tipo": tipo, **k})
        except queue.Full:                                    # camada travada: o que é visual se perde, o voo não
            pass

    def _escrever(self, m):
        self.s.sendall((json.dumps(m, ensure_ascii=False) + "\n").encode("utf-8"))

    def _sair(self):
        try:
            while True:
                self._escrever(self.fila.get())
        except OSError:
            self.caiu.set()

    def _entrar(self):
        resto = b""
        try:
            while d := self.s.recv(65536):
                resto += d
                if len(resto) > 1_000_000:
                    break
                *linhas, resto = resto.split(b"\n")
                for l in linhas:
                    try:
                        m = json.loads(l)
                    except ValueError:
                        continue
                    if isinstance(m, dict):
                        try:
                            self.ao_receber(m)
                        except Exception:                      # uma mensagem estragada não pode deixar o motor surdo para as outras
                            traceback.print_exc(file=sys.stderr)
        except OSError:
            pass
        self.caiu.set()

    def fechar(self):
        try:
            self.s.close()
        except OSError:
            pass
