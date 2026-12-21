"""Servidor MCP do Rasante: Claude Code, Codex e Cursor mandam pedidos ao Rasante que está aberto neste computador.   python -m rasante.mcp   (ou python …/rasante/mcp.py)
JSON-RPC 2.0 pela entrada e pela saída padrão, uma mensagem por linha, escrito à mão: nenhuma dependência a mais. Quem faz é o motor, pela `portaria.py`; aqui só se traduz.
O pedido entra como se fosse dela, com as mesmas travas, e o que envia, paga, publica ou apaga só sai com o sim DELA (falado ou no botão): quem chama por aqui nunca confirma nada."""
import json, os, socket, sys, threading, time
from pathlib import Path

if __package__:
    from . import portaria
else:                                                         # pelo caminho do arquivo, de qualquer pasta: o pacote está ao lado
    sys.path[0] = str(Path(__file__).resolve().parent.parent); from rasante import portaria

VERSOES = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")      # as do protocolo que este servidor fala; a mais nova primeiro
CLIENTES = {"claude-code": "Claude Code", "claude": "Claude", "codex": "Codex", "codex-mcp-client": "Codex", "cursor": "Cursor", "cursor-vscode": "Cursor"}
FIM = ("feito", "não fez")
FECHADO = "O Rasante está fechado neste computador: abra o Rasante (o atalho, o ícone ou «Rasante, ativar») e peça de novo."
FERRAMENTAS = [
    {"name": "pedir", "description": "Pede ao Rasante (o agente de voz e tela aberto neste computador) que faça algo na tela: abrir um site ou programa, clicar, digitar, procurar, ler ou resumir a página. "
     "Entra como um pedido da pessoa, com as mesmas regras: enviar, pagar, publicar ou apagar esperam o sim da PESSOA, falado ou no botão, a não ser que ela tenha ligado a confiança em outros programas; você não confirma por ela. "
     "Devolve o que ele fez e respondeu. Se ainda estiver fazendo, ou esperando a pessoa, devolve o número do pedido para acompanhar com «estado».",
     "inputSchema": {"type": "object", "properties": {"texto": {"type": "string", "description": "O pedido, em palavras, como a pessoa diria (ex.: «abre o Gmail e me diz quantos e-mails não lidos tem»)."},
                                                      "esperar_s": {"type": "integer", "minimum": 0, "maximum": 600, "description": "Quantos segundos esperar pelo fim antes de devolver (padrão 50)."}}, "required": ["texto"]}},
    {"name": "estado", "description": "Como está o Rasante: aberto ou fechado, ocupado ou livre, o que a etiqueta da ave mostra. Com «pedido», acompanha aquele pedido (espera até «esperar_s» pelo fim).",
     "inputSchema": {"type": "object", "properties": {"pedido": {"type": "string", "description": "O número que «pedir» devolveu."}, "esperar_s": {"type": "integer", "minimum": 0, "maximum": 600}}}},
    {"name": "parar", "description": "Para o que o Rasante estiver fazendo agora (como o botão de parar da ave) e tira da fila os pedidos que ainda esperam.", "inputSchema": {"type": "object", "properties": {}}},
]


class Fechado(Exception):
    """O Rasante não atende: não está aberto, ou o endereço é de uma abertura que já acabou."""


class Ligacao:
    """Uma conversa com a portaria do motor, por pedido: abre, diz o segredo, pergunta, fecha."""

    def __init__(self, de, pasta=None):
        self.de, self.pasta = de, pasta

    def __call__(self, tipo, prazo=30, **k):
        d = portaria.ler(self.pasta)
        if not d:
            raise Fechado(FECHADO)
        try:
            s = socket.create_connection(("127.0.0.1", d["porta"]), timeout=5)
        except OSError:
            raise Fechado(FECHADO) from None
        try:
            s.settimeout(prazo + 10); f = s.makefile("rb"); s.sendall((json.dumps({"tipo": "ola", "segredo": d["segredo"], "de": self.de}) + "\n").encode())
            ola = json.loads(f.readline(65536) or b"{}")
            if not ola.get("ok"):
                raise Fechado("O Rasante recusou a conversa: o segredo não confere (o endereço é de uma abertura antiga). Feche e abra o Rasante.")
            s.sendall((json.dumps({"id": 1, "tipo": tipo, **k}, ensure_ascii=False) + "\n").encode()); r = json.loads(f.readline(1 << 20) or b"{}")
            if not r:
                raise Fechado("O Rasante fechou no meio do pedido.")
            return r
        except (OSError, ValueError):
            raise Fechado("O Rasante parou de responder no meio do pedido.") from None
        finally:
            s.close()


def contar(r):
    """O que se devolve a quem pediu, em palavras."""
    e, q = r.get("estado"), r.get("id", "")
    if "erro" in r:
        return r["erro"]
    feitos = "; ".join(r.get("feitos") or ())
    if e == "feito":
        return "Feito." + (f"\nResposta: {r['resposta']}" if r.get("resposta") else "") + (f"\nO que ele fez: {feitos}" if feitos else "")
    if e == "não fez":
        return f"Não fez: {r.get('resposta') or 'não consegui terminar'}." + (f"\nO que chegou a fazer: {feitos}" if feitos else "")
    if e == "esperando a pessoa":
        return f"Esperando a pessoa: «{r.get('resposta')}». Só ela responde (falando ou no botão da ave). Acompanhe com estado(pedido=\"{q}\")." + (f"\nAté aqui: {feitos}" if feitos else "")
    return f"Ainda {'na fila' if e == 'na fila' else 'fazendo'} (pedido {q}). Acompanhe com estado(pedido=\"{q}\")." + (f"\nAté aqui: {feitos}" if feitos else "")


class Servidor:
    """Lê da entrada, responde na saída. Cada chamada de ferramenta corre à parte: um «pedir» comprido não segura o «parar»."""

    def __init__(self, entrada=None, saida=None, pasta=None):
        self.entrada, self.saida, self.pasta = entrada or sys.stdin.buffer, saida or sys.stdout.buffer, pasta
        self.trava, self.de, self.versao, self.largados, self.vivos = threading.Lock(), "outro programa", VERSOES[0], set(), {}

    def mandar(self, m):
        with self.trava:
            self.saida.write((json.dumps(m, ensure_ascii=False) + "\n").encode()); self.saida.flush()

    def rodar(self):
        while l := self.entrada.readline():
            try:
                m = json.loads(l)
            except ValueError:
                self.mandar({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "não é JSON"}}); continue
            for x in m if isinstance(m, list) else [m]:
                self.receber(x)
        for t in list(self.vivos.values()):                    # a entrada fechou: quem chamou foi embora; o que já foi pedido continua no Rasante
            t.join(.1)

    def receber(self, m):
        if not isinstance(m, dict) or m.get("jsonrpc") != "2.0" or not isinstance(m.get("method"), str):
            if isinstance(m, dict) and ("result" in m or "error" in m):      # resposta a algo que nunca perguntamos
                return
            self.mandar({"jsonrpc": "2.0", "id": m.get("id") if isinstance(m, dict) else None, "error": {"code": -32600, "message": "pedido JSON-RPC inválido"}}); return
        metodo, i, p = m["method"], m.get("id"), m.get("params") if isinstance(m.get("params"), dict) else {}
        if "id" not in m:                                      # aviso: não tem resposta
            if metodo == "notifications/cancelled" and (q := p.get("requestId")) is not None:
                self.largados.add(q)
            return
        if metodo == "initialize":
            c = p.get("clientInfo") if isinstance(p.get("clientInfo"), dict) else {}; nome = str(c.get("name") or "")
            self.de = CLIENTES.get(nome.lower(), str(c.get("title") or nome or "outro programa"))[:30]; self.versao = p.get("protocolVersion") if p.get("protocolVersion") in VERSOES else VERSOES[0]
            self.mandar({"jsonrpc": "2.0", "id": i, "result": {"protocolVersion": self.versao, "capabilities": {"tools": {"listChanged": False}}, "serverInfo": {"name": "rasante", "title": "Rasante", "version": "1.0.0"},
                                                                 "instructions": "O Rasante é o agente de voz e tela da pessoa, aberto neste computador. Peça com «pedir» o que precisa ser feito na tela dela. Enviar, pagar, publicar e apagar esperam o sim da pessoa, a não ser que ela tenha ligado a confiança em outros programas: você não confirma por ela."}})
        elif metodo == "ping":
            self.mandar({"jsonrpc": "2.0", "id": i, "result": {}})
        elif metodo == "tools/list":
            self.mandar({"jsonrpc": "2.0", "id": i, "result": {"tools": FERRAMENTAS}})
        elif metodo == "tools/call":
            t = threading.Thread(target=self._chamar, args=(i, str(p.get("name") or ""), p.get("arguments") if isinstance(p.get("arguments"), dict) else {}), daemon=True); self.vivos[i] = t; t.start()
        else:
            self.mandar({"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": f"não conheço «{metodo[:60]}»"}})

    def _chamar(self, i, nome, a):
        try:
            texto, erro = self._ferramenta(i, nome, a), False
        except Fechado as x:
            texto, erro = str(x), True
        except ValueError as x:
            if str(x) == "ferramenta":
                self.vivos.pop(i, None); self.mandar({"jsonrpc": "2.0", "id": i, "error": {"code": -32602, "message": f"não há ferramenta «{nome[:40]}»"}}); return
            texto, erro = str(x), True
        self.vivos.pop(i, None)
        if i not in self.largados:                             # quem pediu desistiu: não se responde
            self.mandar({"jsonrpc": "2.0", "id": i, "result": {"content": [{"type": "text", "text": texto}], "isError": erro}})

    def _ferramenta(self, i, nome, a):
        fala, espera = Ligacao(self.de, self.pasta), max(0, min(600, int(a["esperar_s"]))) if isinstance(a.get("esperar_s"), (int, float)) and not isinstance(a.get("esperar_s"), bool) else 50
        if nome == "estado":
            if q := str(a.get("pedido") or ""):
                return self._acompanhar(fala, q, espera, i)
            r = fala("estado"); p = r.get("pedido_de_fora")
            return f"Rasante {r.get('rasante')}; {'ocupado' if r.get('ocupado') else 'livre'}; agora: {r.get('fazendo')}." + (f" Na fila: {r['na_fila']}." if r.get("na_fila") else "") + (f"\nPedido de fora em andamento ({p['de']}, {p['id']}): {contar(p)}" if p else "")
        if nome == "parar":
            fala("parar"); return "Parei o que o Rasante estava fazendo e tirei da fila os pedidos que esperavam."
        if nome != "pedir":
            raise ValueError("ferramenta")
        texto = " ".join(str(a.get("texto") or "").split())
        if not texto:
            raise ValueError("Diga o pedido em «texto».")
        r = fala("pedir", texto=texto[:2000], espera=0)
        return self._acompanhar(fala, r["id"], espera, i) if "id" in r else contar(r)

    def _acompanhar(self, fala, q, espera, i):
        """Pergunta de vinte em vinte segundos até acabar, até o prazo, ou até quem chamou desistir (aí o pedido sai da fila ou é parado)."""
        fim = time.time() + espera
        while True:
            r = fala("pedido", qual=q, espera=max(0, min(20, fim - time.time())), prazo=25)
            if i in self.largados and r.get("estado") not in FIM:
                fala("parar", qual=q); return "Largado a pedido de quem chamou."
            if r.get("estado") in FIM or "erro" in r or time.time() >= fim:
                return contar(r)


def main():
    Servidor().rodar(); return 0


if __name__ == "__main__":
    sys.exit(main())
