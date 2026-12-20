"""O cercado da estratégia: o código que a IA escreveu roda num processo à parte, com pouca memória, e não no motor. A rédea (`ligeiro.Estrategia`) não deixa tocar em nada do computador, mas uma conta só já segurava tudo: «x = x * x» sessenta vezes, «round(1, -999999999)» ou
duas listas que se contêm não passam por nenhum `_passa()`, e dentro do motor paravam o ouvido, o Esc e a mão, com a tecla presa (revisão de 20/12/2026). Aqui, passou do tempo, o processo morre, e quem joga nem sente."""
import ctypes, json, os, queue, subprocess, sys, threading, time
from pathlib import Path

from . import ligeiro

MEMORIA = 700 << 20                                           # o Python com o numpy já reserva metade disto


class Quebrou(RuntimeError):
    def __str__(self):
        return self.args[0]


def _servir(le=None, diz=None):
    """O lado de dentro: recebe o código, depois as peças de cada instante, uma linha por vez, e responde com os gestos."""
    from .pressa import Pressa
    le, diz, est = le or sys.stdin, diz or sys.stdout, None
    with Pressa():                                            # sem janela, o Windows o poria nos núcleos econômicos
        for linha in le:
            d = json.loads(linha)
            try:
                if est is None:
                    est = ligeiro.Estrategia(*d); r = []
                else:
                    ps, t = d; p = {}
                    for n, l in ps.items():
                        p[n] = [ligeiro.Peca(t, *i[:4]) for i in l]
                        for q, i in zip(p[n], l):
                            q.vx, q.vy, q.idade, q.cor = i[4:]
                    r = est.passo(p, t)
                s = {"g": r}
            except Exception as x:
                s = {"tipo": type(x).__name__, "erro": str(x)[:300]}
            diz.write(json.dumps(s) + "\n"); diz.flush()


class _Limite(ctypes.Structure):
    _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("f", ctypes.c_ulong), ("mi", ctypes.c_size_t), ("ma", ctypes.c_size_t), ("n", ctypes.c_ulong), ("af", ctypes.c_size_t), ("p", ctypes.c_ulong), ("s", ctypes.c_ulong), ("io", ctypes.c_uint64 * 6), ("pm", ctypes.c_size_t), ("jm", ctypes.c_size_t), ("pp", ctypes.c_size_t), ("pj", ctypes.c_size_t)]


def _cercar(p, teto):
    """Teto de memória, e morre junto com o motor. Devolve a cerca (fechá-la mata o processo)."""
    if sys.platform != "win32":
        return None
    k = ctypes.WinDLL("kernel32"); k.CreateJobObjectW.restype = ctypes.c_void_p; k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p] * 2; k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]; k.CloseHandle.argtypes = [ctypes.c_void_p]
    j = k.CreateJobObjectW(None, None); x = _Limite(); x.f, x.pm = 0x100 | 0x2000, teto      # 0x100 = memória por processo; 0x2000 = fechou a cerca, morreu
    if not j or not k.SetInformationJobObject(j, 9, ctypes.byref(x), ctypes.sizeof(x)) or not k.AssignProcessToJobObject(j, int(p._handle)):
        p.kill(); raise OSError("não consegui cercar a estratégia")
    return lambda: k.CloseHandle(j)


class Cercado:
    """O mesmo que a `Estrategia`, do lado de fora: `passo(peças, t)` → gestos. `checar()` corre enquanto se espera: pensar numa jogada leva até 2,5 s, e ela pode mandar parar nesse meio."""
    FOLGA = .6

    def __init__(self, codigo, largura, altura, checar=lambda: None):
        self.checar, self.morto, self.solta, self.f = checar, "", None, queue.Queue()
        self.p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", "from rasante.cercado import _servir; _servir()"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", cwd=str(Path(__file__).resolve().parent.parent),
                                  env={**os.environ, "OPENBLAS_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            self.solta = _cercar(self.p, MEMORIA); threading.Thread(target=self._ler, daemon=True).start(); self._pedir([codigo, largura, altura], 10)
        except BaseException:
            self.fechar(); raise

    def _ler(self):
        for l in self.p.stdout:
            self.f.put(l)
        self.f.put("")

    def _pedir(self, d, prazo):
        if self.morto:
            raise ligeiro.Demorou(self.morto)
        fim = time.perf_counter() + prazo
        try:
            self.p.stdin.write(json.dumps(d) + "\n"); self.p.stdin.flush()
        except OSError:
            self._morreu("a função parou de responder")
        while True:
            try:
                l = self.f.get(timeout=.02); break
            except queue.Empty:
                self.checar()
                if time.perf_counter() > fim:
                    self._morreu(f"a função levou mais de {ligeiro.Estrategia.PRAZO} segundos: pense em menos jogadas e não faça contas com números enormes")
        if not l:
            self._morreu("a função gastou memória demais: não deixe listas nem números crescerem sem fim")
        r = json.loads(l)
        if "tipo" in r:
            raise {"Proibido": ligeiro.Proibido, "Demorou": ligeiro.Demorou}.get(r["tipo"], Quebrou)(r["erro"] if r["tipo"] in ("Proibido", "Demorou") else f"{r['tipo']}: {r['erro']}")
        return [tuple(g) for g in r["g"]]

    def _morreu(self, porque):
        self.morto = porque; self.fechar(); raise ligeiro.Demorou(porque)

    def passo(self, pecas, t):
        return self._pedir([{n: [[i.x, i.y, i.l, i.a, i.vx, i.vy, i.idade, i.cor] for i in l] for n, l in pecas.items()}, t], ligeiro.Estrategia.PRAZO + self.FOLGA)

    def fechar(self):
        s, self.solta = self.solta, None; self.p.kill(); s and s()
        try:
            self.p.stdin.close()
        except OSError:
            pass
        self.p.wait(2)
