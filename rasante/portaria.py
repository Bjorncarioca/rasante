"""A portaria: outros programas deste computador (Claude Code, Codex, Cursor, pelo `mcp.py`) deixam pedidos para o Rasante que está aberto.
O motor publica, só para o usuário do sistema, onde atende: uma porta desta máquina e um segredo sorteado a cada abertura, em `portaria.json`, na pasta de dados.
Quem não sabe o segredo não entra; quem entra só deixa pedido. O pedido passa pelas mesmas travas de sempre, e enviar, pagar, publicar ou apagar esperam o sim da PESSOA (`voo.DeOutroPrograma`)."""
import json, os, secrets, socket, subprocess, sys, threading, time
from pathlib import Path
from . import travas

ARQUIVO, VERSAO, LINHA = "portaria.json", 1, 64 * 1024        # uma linha de conversa não passa disso


def pasta_padrao():
    """A pasta de dados do Rasante (a mesma da casca, `app.getPath('userData')`). `RASANTE_DADOS` muda: as provas usam uma pasta de mentira."""
    if p := os.environ.get("RASANTE_DADOS"):
        return Path(p)
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming") / "Rasante"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/Rasante"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "Rasante"


def gravar_so_meu(arq, dados):
    """Escreve o arquivo inteiro de uma vez, legível só pelo usuário: 0600 no Linux e no Mac; no Windows, sem herança e só com o usuário na lista de acesso."""
    arq = Path(arq); tmp = arq.with_name(f".{arq.name}.{os.getpid()}.{secrets.token_hex(4)}")
    f = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        if os.name == "nt":
            quem = f"{os.environ.get('USERDOMAIN', '')}\\{os.environ.get('USERNAME', '')}".lstrip("\\")
            subprocess.run(["icacls", str(tmp), "/inheritance:r", "/grant:r", f"{quem}:F"], capture_output=True, timeout=10, creationflags=0x08000000)      # sem janela
        os.write(f, json.dumps(dados).encode())
    finally:
        os.close(f)
    os.replace(tmp, arq)


def ler(pasta=None):
    """{porta, segredo, pid} do Rasante aberto, ou None."""
    try:
        d = json.loads((Path(pasta or pasta_padrao()) / ARQUIVO).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) and isinstance(d.get("porta"), int) and isinstance(d.get("segredo"), str) else None
    except (OSError, ValueError):
        return None


class Pedido:
    """Um pedido de outro programa e o que foi feito dele: «na fila», «fazendo», «esperando a pessoa», «feito», «não fez»."""
    VALE = 600                                                # na fila mais que dez minutos (o Rasante não abriu, ela estava ocupada): já não vale

    def __init__(self, texto, de):
        self.id, self.texto, self.de, self.quando, self.estado, self.resposta, self.feitos, self.mudou = secrets.token_hex(6), str(texto)[:2000], travas.nome(de, 30) or "outro programa", time.time(), "na fila", "", [], threading.Condition()

    def vai(self, estado, resposta=None):
        with self.mudou:
            self.estado = estado; self.resposta = self.resposta if resposta is None else str(resposta)[:6000]; self.mudou.notify_all()

    def acabou(self):
        return self.estado in ("feito", "não fez")

    def espera(self, s, ate_ela=False):
        """Espera acabar, ou parar numa pergunta à pessoa (`ate_ela`: essa também se espera), ou até `s` segundos."""
        fim, anda = time.time() + s, ("na fila", "fazendo", "esperando a pessoa") if ate_ela else ("na fila", "fazendo")
        with self.mudou:
            while self.estado in anda and (falta := fim - time.time()) > 0:
                self.mudou.wait(min(falta, 1))
        return self.conta()

    def conta(self):
        return {"id": self.id, "estado": self.estado, "resposta": self.resposta, "feitos": self.feitos[-30:], "pedido": self.texto[:200], "de": self.de}


class Portaria:
    """Atende numa porta só desta máquina. Cada conexão começa com o segredo; errou, cai. Depois, uma mensagem JSON por linha, cada uma com o seu «id»:
    pedir {texto, espera}, pedido {qual, espera}, estado, parar {qual?}. `motor` é quem faz: `pedir_de_mcp`, `pedido_de_mcp`, `estado_de_mcp`, `parar_de_mcp`."""

    def __init__(self, motor, pasta):
        self.motor, self.pasta, self.segredo, self.fechada = motor, Path(pasta), secrets.token_urlsafe(32), threading.Event()
        self.s = socket.create_server(("127.0.0.1", 0)); self.porta = self.s.getsockname()[1]
        self.pasta.mkdir(parents=True, exist_ok=True); gravar_so_meu(self.pasta / ARQUIVO, {"porta": self.porta, "segredo": self.segredo, "pid": os.getpid(), "versao": VERSAO})
        threading.Thread(target=self._atender, daemon=True).start()

    def _atender(self):
        while not self.fechada.is_set():
            try:
                c, quem = self.s.accept()
            except OSError:
                return
            if quem[0] != "127.0.0.1":                         # a porta já é só desta máquina; a conferência é de cinto e suspensório
                c.close(); continue
            threading.Thread(target=self._conversar, args=(c,), daemon=True).start()

    def _conversar(self, c):
        trava, f = threading.Lock(), None

        def dizer(m):
            with trava:
                c.sendall((json.dumps(m, ensure_ascii=False) + "\n").encode())
        try:
            c.settimeout(5); f = c.makefile("rb"); ola = json.loads(f.readline(LINHA) or b"{}")
            if not isinstance(ola, dict) or ola.get("tipo") != "ola" or not secrets.compare_digest(str(ola.get("segredo", "")).encode(), self.segredo.encode()):
                dizer({"ok": False, "erro": "segredo errado"}); return
            de = travas.nome(ola.get("de"), 30) or "outro programa"; dizer({"ok": True, "versao": VERSAO}); c.settimeout(None)
            while not self.fechada.is_set() and (l := f.readline(LINHA)):
                try:
                    m = json.loads(l)
                except ValueError:
                    continue
                if isinstance(m, dict):
                    threading.Thread(target=self._um, args=(m, de, dizer), daemon=True).start()      # um pedido longo não segura o «estado» nem o «parar»
        except (OSError, ValueError):
            pass
        finally:
            f and f.close(); c.close()

    def _um(self, m, de, dizer):
        t, i, espera = m.get("tipo"), m.get("id"), max(0.0, min(600.0, float(m.get("espera") or 0) if isinstance(m.get("espera"), (int, float)) else 0.0))
        try:
            if t == "pedir" and (texto := " ".join(str(m.get("texto") or "").split())[:2000]):
                r = self.motor.pedir_de_mcp(texto, de).espera(espera)
            elif t == "pedido":
                p = self.motor.pedido_de_mcp(str(m.get("qual") or "")); r = p.espera(espera, True) if p else {"erro": "não conheço esse pedido"}
            elif t == "estado":
                r = self.motor.estado_de_mcp()
            elif t == "parar":
                r = {"parou": bool(self.motor.parar_de_mcp(str(m.get("qual") or "") or None))}
            else:
                r = {"erro": "não sei fazer isso" if t != "pedir" else "pedido vazio"}
            dizer({"id": i, **r})
        except OSError:
            pass
        except Exception as x:                                 # um pedido estragado não derruba a portaria
            try:
                dizer({"id": i, "erro": f"algo deu errado ({type(x).__name__})"})
            except OSError:
                pass

    def fechar(self):
        """Para de atender e tira o endereço, se ainda é o nosso."""
        self.fechada.set()
        try:
            self.s.close()
        except OSError:
            pass
        if (ler(self.pasta) or {}).get("segredo") == self.segredo:
            try:
                (self.pasta / ARQUIVO).unlink()
            except OSError:
                pass
