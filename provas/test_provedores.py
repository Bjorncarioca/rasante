"""As outras IAs: cada porta contra um servidor de mentira que fala o protocolo de verdade. Sem rede, sem conta, sem gastar nada.   .venv/Scripts/python -X utf8 provas/test_provedores.py"""
import http.server, json, os, sys, tempfile, textwrap, threading, time, types, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante import cerebro as ce, conexoes as cx, provedores as pv
from rasante.cerebro import Foto, Limite, Resposta
from rasante.voo import Trocou

F = Foto(b"grande", b"pequena", 1.0)
# um programa que conversa por linhas de JSON, como o Codex e os agentes ACP. `roteiro` decide o que ele faz
PROGRAMA = textwrap.dedent('''
    import json, sys, threading, time
    modo, quem = sys.argv[1], sys.argv[2]; diz = lambda d: (sys.stdout.write(json.dumps(d) + "\\n"), sys.stdout.flush()); log = open(sys.argv[3], "a", encoding="utf-8")
    corta = threading.Event()
    for l in sys.stdin:
        d = json.loads(l); log.write(l); log.flush(); m, i, p = d.get("method"), d.get("id"), d.get("params") or {}; ok = lambda r, i=i: diz({"id": i, "result": r}); av = lambda m, p: diz({"method": m, "params": p})
        if m is None: continue
        if m == "initialize":
            print("lixo que nao e json", flush=True); ok({"agentCapabilities": {"promptCapabilities": {"image": modo != "cego"}}} if quem == "acp" else {})
            if modo == "morre": sys.exit(3)
        elif m == "model/list": ok({"data": [{"id": "gpt-astra", "isDefault": True}, {"id": "gpt-luna"}, {"id": "escondido", "hidden": True}]})
        elif m == "account/read": ok({"account": None if modo == "fora" else {"type": "chatgpt", "email": "x@y", "planType": "plus"}})
        elif m == "account/rateLimits/read": ok({"rateLimits": {"primary": {"usedPercent": 55, "windowDurationMins": 10080, "resetsAt": 99}, "secondary": None}})
        elif m == "config/read": ok({"config": {"mcp_servers": {"correio": {"command": "x"}, "arquivos": {}}}})
        elif m == "thread/start": ok({"thread": {"id": "L"}})
        elif m == "turn/start":
            vez = globals().get("vez", 0) + 1; V = "V%d" % vez; ok({"turn": {"id": V}}); corta.clear()
            def vai(V=V):
                av("item/agentMessage/delta", {"threadId": "OUTRA", "delta": "clicar 9 9 Errado\\n"})
                if modo == "repete" and V == "V2": av("turn/completed", {"threadId": "L", "turn": {"id": "V1", "status": "completed"}})
                if modo == "metade": av("item/agentMessage/delta", {"threadId": "L", "delta": "clicar 840 51"}); sys.stdout.flush(); __import__("os")._exit(1)
                if modo == "mcp": av("item/started", {"threadId": "L", "item": {"type": "mcpToolCall"}}); return
                if modo == "ferramenta": av("item/started", {"threadId": "L", "item": {"type": "commandExecution"}}); diz({"id": 77, "method": "item/commandExecution/requestApproval", "params": {}}); return
                if modo == "limite": av("turn/completed", {"threadId": "L", "turn": {"status": "failed", "error": {"message": "You've hit your usage limit.", "codexErrorInfo": "usageLimitExceeded"}}}); return
                av("item/agentMessage/delta", {"threadId": "L", "delta": "clicar 10 20 "})
                if modo == "lento" and corta.wait(5): av("turn/completed", {"threadId": "L", "turn": {"status": "interrupted"}}); return
                av("item/agentMessage/delta", {"threadId": "L", "delta": "Salvar\\npronto\\n"}); av("thread/tokenUsage/updated", {"threadId": "L", "tokenUsage": {"last": {"inputTokens": 100, "outputTokens": 7, "cachedInputTokens": 60}}})
                av("account/rateLimits/updated", {"rateLimits": {"primary": {"usedPercent": 56, "windowDurationMins": 300, "resetsAt": 5}}}); av("turn/completed", {"threadId": "L", "turn": {"status": "completed"}})
            threading.Thread(target=vai, daemon=True).start()
        elif m == "turn/interrupt": ok({}); corta.set()
        elif m == "session/new":
            if modo == "fora": diz({"id": i, "error": {"code": -32000, "message": "Authentication required"}})
            else: ok({"sessionId": "S", "models": {"currentModelId": "a", "availableModels": [{"modelId": "a", "name": "Modelo A"}, {"modelId": "b"}]}})
        elif m == "session/set_model": ok({})
        elif m == "session/cancel": corta.set()
        elif m == "session/prompt":
            corta.clear()
            def vai(i=i, ok=ok):
                u = lambda **k: av("session/update", {"sessionId": "S", "update": k})
                if modo == "ferramenta": diz({"id": 78, "method": "session/request_permission", "params": {"options": []}}); u(sessionUpdate="tool_call", toolCallId="t"); corta.wait(3); ok({"stopReason": "cancelled"}); return
                if modo == "mudo": ok({"stopReason": "end_turn"}); return
                u(sessionUpdate="agent_thought_chunk", content={"type": "text", "text": "pensando"}); u(sessionUpdate="agent_message_chunk", content={"type": "text", "text": "clicar 10 20 Sal"})
                if modo == "surdo": time.sleep(20); return
                if modo == "atrasado" and corta.wait(5): time.sleep(.1); u(sessionUpdate="agent_message_chunk", content={"type": "text", "text": "var\\nclicar 7 7 Velho\\n"}); time.sleep(.2); ok({"stopReason": "cancelled"}); return
                if modo == "lento" and corta.wait(5): ok({"stopReason": "cancelled"}); return
                u(sessionUpdate="agent_message_chunk", content={"type": "text", "text": "var\\npronto\\n"}); ok({"stopReason": "end_turn", "usage": {"inputTokens": 50, "outputTokens": 4}})
            threading.Thread(target=vai, daemon=True).start()
        else: diz({"id": i, "error": {"message": "nao conheco"}}) if i is not None else None
''')


class ComPrograma(unittest.TestCase):
    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp()); (self.pasta / "p.py").write_text(PROGRAMA, encoding="utf-8"); self.log = self.pasta / "log.txt"; self.abertas = []; self.contas, self.janelas = [], []

    def tearDown(self):
        for s in self.abertas: s.fechar()

    def cmd(self, modo, quem): return [sys.executable, "-X", "utf8", str(self.pasta / "p.py"), modo, quem, str(self.log)]

    def nova(self, quem, modo="", modelo="", pequena=False):
        if quem == "codex":
            antes = cx.achar; cx.achar = lambda p: sys.executable; rpc = cx.Rpc
            def abrir(ouvir):
                r = rpc(self.cmd(modo, "codex"), ouvir, lambda m, d: {"decision": "decline"} if m.endswith("requestApproval") else None); r.pedir("initialize", {}); r.avisar("initialized"); return r
            s = cx.SessaoCodex(modelo, "SISTEMA", pequena, abrir); cx.achar = antes
        else:
            antes = cx.achar; self.addCleanup(setattr, cx, "achar", antes); cx.achar = lambda p: p; s = cx.SessaoACP(self.cmd(modo, "acp"), modelo, "SISTEMA", pequena)
        s.provedor, s.conta, s.ao_limite = quem, self.contas.append, self.janelas.append; self.abertas.append(s); return s

    def mandado(self, metodo, n=1, t=3):
        fim = time.time() + t
        while time.time() < fim:
            l = [d for d in map(json.loads, self.log.read_text(encoding="utf-8").splitlines()) if d.get("method") == metodo] if self.log.exists() else []
            if len(l) >= n: return l
            time.sleep(.02)
        self.fail(f"nunca mandou {metodo}")

    def test_responde_aos_poucos_e_conta_o_gasto(self):
        for quem, gasto in (("codex", (100, 7, 60)), ("acp", (50, 4, 0))):
            with self.subTest(quem):
                self.contas.clear(); s = self.nova(quem); pontos = []; l = list(s.pedir(F, "clica em salvar", lambda *p: pontos.append(p))); self.assertEqual([(a["acao"], a.get("alvo")) for a in l], [("clicar", "Salvar"), ("pronto", None)]); self.assertEqual(pontos, [(10, 20)]); time.sleep(.1)
                self.assertEqual([(c["provedor"], c["entra"], c["sai"], c["guardado"], c["erro"]) for c in self.contas], [(quem, *gasto, False)]); self.assertTrue(s.vivo())

    def test_codex_escolhe_o_leve_nao_leva_ferramenta_e_conta_o_limite(self):
        s = self.nova("codex"); list(s.pedir(F, "oi")); self.assertEqual(s.quem, "gpt-luna"); t = self.mandado("thread/start")[0]["params"]; self.assertEqual((t["model"], t["sandbox"], t["approvalPolicy"], t["ephemeral"], t["baseInstructions"]), ("gpt-luna", "read-only", "never", True, "SISTEMA")); self.assertFalse(t["config"]["features"]["shell_tool"]); self.assertEqual(t["config"]["mcp_servers"], {"correio": {"enabled": False}, "arquivos": {"enabled": False}})      # as ferramentas que ela ligou no Codex, desligadas pelo nome
        v = self.mandado("turn/start")[0]["params"]; self.assertEqual([x["type"] for x in v["input"]], ["image", "text"]); self.assertTrue(v["input"][0]["url"].startswith("data:image/jpeg;base64,")); time.sleep(.1); self.assertEqual(self.janelas, [[{"nome": "5 horas", "usado": 56.0, "renova": 5}]])

    def test_acp_troca_de_modelo_e_da_as_instrucoes_so_uma_vez(self):
        s = self.nova("acp", modelo="b"); list(s.pedir(F, "um")); list(s.pedir(F, "dois")); self.assertEqual(self.mandado("session/set_model")[0]["params"], {"sessionId": "S", "modelId": "b"}); t = [p["params"]["prompt"][-1]["text"] for p in self.mandado("session/prompt", 2)]
        self.assertIn("SISTEMA", t[0]); self.assertTrue(t[0].endswith("um")); self.assertEqual(t[1], "dois"); self.assertEqual([m["id"] for m in s.modelos], ["a", "b"]); self.assertEqual(self.mandado("initialize")[0]["params"]["clientCapabilities"], {"fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False})

    def test_pergunta_nova_interrompe_a_velha(self):
        for quem, corte in (("codex", "turn/interrupt"), ("acp", "session/cancel")):
            with self.subTest(quem):
                self.contas.clear(); s = self.nova(quem, "lento"); r = s.pedir(F, "um"); fim = time.time() + 5
                while not r.dito and time.time() < fim: time.sleep(.01)
                t0 = time.time(); n = s.pedir(F, "dois"); self.assertTrue(r.fim.is_set()); self.assertEqual(r.erro, ""); self.mandado(corte); self.assertLess(time.time() - t0, 1.5); self.assertNotIn("Salvar", r.dito); fim = time.time() + 3
                while not n.dito and time.time() < fim: time.sleep(.01)
                self.assertTrue(n.dito.startswith("clicar 10 20")); self.assertFalse(self.contas)

    def test_ferramenta_e_negada_e_a_resposta_cai(self):
        for quem in ("codex", "acp"):
            with self.subTest(quem):
                s = self.nova(quem, "ferramenta")
                with self.assertRaisesRegex(RuntimeError, "ferramenta"): list(s.pedir(F, "oi"))
                time.sleep(.2); resp = [d for d in map(json.loads, self.log.read_text(encoding="utf-8").splitlines()) if d.get("id") in (77, 78)]; self.assertTrue(any(r.get("result") in ({"decision": "decline"}, {"outcome": {"outcome": "cancelled"}}) for r in resp), resp)

    def test_linha_cortada_nunca_vira_acao(self):
        """A conexão caiu em «clicar 840 51» de um «clicar 840 515»: clicar no lugar errado é pior que não clicar."""
        s = self.nova("codex", "metade"); r = s.pedir(F, "oi"); t0 = time.time()
        with self.assertRaisesRegex(RuntimeError, "fechou"): list(r)
        self.assertEqual(r.acoes, []); self.assertLess(time.time() - t0, 6); self.assertFalse(s.vivo())      # e quem esperava soube na hora
        r = ce.Resposta(); r.mais("clicar 1 2 Salvar\nclicar 840 51"); r.acabou("caiu"); self.assertEqual([a["x"] for a in r.acoes], [1]); r = ce.Resposta(); r.mais("digitar Bom dia, A"); r.acabou("", cortada=True); self.assertEqual([a["acao"] for a in r.acoes], ["ouvir"]); r = ce.Resposta(); r.mais("clicar 840 51"); r.largada = True; r.acabou(""); self.assertNotIn("clicar", [a["acao"] for a in r.acoes])

    def test_fim_repetido_de_uma_volta_antiga_nao_encerra_a_nova(self):
        s = self.nova("codex", "repete"); list(s.pedir(F, "um")); self.assertEqual([a["acao"] for a in s.pedir(F, "dois")], ["clicar", "pronto"])

    def test_servidor_de_ferramentas_de_fora_e_barrado(self):
        s = self.nova("codex", "mcp")
        with self.assertRaisesRegex(RuntimeError, "ferramenta"): list(s.pedir(F, "oi"))

    def test_o_resto_da_resposta_velha_nao_cai_na_nova(self):
        s = self.nova("acp", "atrasado"); r = s.pedir(F, "um"); fim = time.time() + 5
        while not r.dito and time.time() < fim: time.sleep(.01)
        n = s.pedir(F, "dois"); time.sleep(.25); self.assertNotIn("Velho", n.dito)

    def test_agente_que_nao_larga_e_trocado(self):
        s = self.nova("acp", "surdo"); r = s.pedir(F, "um"); fim = time.time() + 5
        while not r.dito and time.time() < fim: time.sleep(.01)
        s.livre.wait = lambda t: False; n = s.pedir(F, "dois")
        with self.assertRaisesRegex(RuntimeError, "largou"): list(n)
        self.assertFalse(s.vivo())

    def test_quem_fecha_o_rasante_fecha_tudo(self):
        """Mesmo morto à força, sem tempo de avisar ninguém."""
        import subprocess; pai = subprocess.Popen([sys.executable, "-X", "utf8", "-c", f"import sys, time; sys.path.insert(0, {os.path.dirname(os.path.dirname(os.path.abspath(__file__)))!r}); from rasante import conexoes as c; r = c.Rpc([sys.executable, '-c', 'import time; time.sleep(60)']); print(r.p.pid, flush=True); time.sleep(60)"], stdout=subprocess.PIPE, text=True); filho = int(pai.stdout.readline()); pai.kill(); pai.wait(); fim = time.time() + 5
        vivo = lambda: str(filho).encode() in subprocess.run(["tasklist", "/FI", f"PID eq {filho}", "/NH"], capture_output=True).stdout; self.assertFalse(not filho)
        while vivo() and time.time() < fim: time.sleep(.1)
        self.assertFalse(vivo())

    def test_o_que_da_errado_vira_frase_que_se_entende(self):
        for quem, modo, frase in (("codex", "limite", "usage limit"), ("acp", "cego", "não recebe imagem"), ("acp", "fora", "Authentication"), ("acp", "mudo", "vazio"), ("acp", "morre", "fechou"), ("codex", "morre", "fechou")):
            with self.subTest(quem + modo):
                s = self.nova(quem, modo)
                with self.assertRaisesRegex(RuntimeError, frase) as e: list(s.pedir(F, "oi"))
                self.assertEqual(isinstance(e.exception, Limite), modo == "limite")

    def test_fechar_mata_o_programa(self):
        for quem in ("codex", "acp"):
            s = self.nova(quem); list(s.pedir(F, "oi")); s.fechar(); fim = time.time() + 5
            while s.rpc.vivo() and time.time() < fim: time.sleep(.05)
            self.assertFalse(s.rpc.vivo())


class Servidor(http.server.BaseHTTPRequestHandler):
    modo, pedidos = "", []

    def log_message(self, *a): pass

    def responde(self, status, corpo, tipo="application/json"):
        self.send_response(status); self.send_header("Content-Type", tipo); self.end_headers(); self.wfile.write(corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode())

    def do_GET(self):
        Servidor.pedidos.append((self.path, dict(self.headers), None))
        if self.path.endswith("/key"): return self.responde(200, {"data": {"limit": 10, "limit_remaining": 4, "usage_daily": .5, "usage_monthly": 2}})
        if Servidor.modo == "401": return self.responde(401, {"error": {"message": "No auth credentials found"}})
        if Servidor.modo == "lista": return self.responde(200, ["torto", {"id": "solto"}])
        self.responde(200, {"data": [{"id": "models/visao", "architecture": {"input_modalities": ["text", "image"]}}, {"id": "so-texto", "architecture": {"input_modalities": ["text"]}}, {"id": "text-embed-3"}, "lixo"]})

    def do_POST(self):
        c = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); Servidor.pedidos.append((self.path, dict(self.headers), c)); m = Servidor.modo
        if m == "dedura": return self.responde(401, {"error": {"message": "Incorrect API key provided: segredo. Check " + self.headers["Authorization"]}})
        if m == "contexto": return self.responde(413, {"error": {"message": "context length limit exceeded, rate limit does not apply"}})
        if m == "inteiro": return self.responde(200, {"choices": [{"message": {"content": "clicar 3 4 Salvar\npronto"}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 1}})
        if m == "html": return self.responde(200, b"<html>login</html>", "text/html")
        if m == "desvio": self.send_response(302); self.send_header("Location", "http://mau.com/"); self.end_headers(); return
        if m in ("401", "429", "404", "500"): return self.responde(int(m), {"error": {"message": "explicação"}})
        if m == "simples" and "temperature" in c: return self.responde(400, {"error": {"message": "unsupported parameter"}})
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers(); d = lambda x: (self.wfile.write(b"data: " + (x if isinstance(x, bytes) else json.dumps(x).encode()) + b"\n\n"), self.wfile.flush())
        try:
            self.wfile.write(b": comentario\n\n"); d({"choices": [{"delta": {"reasoning": "hm"}}]}); d({"choices": [{"delta": {"content": "clicar 10 20 "}}]})
            if m == "erro": d({"error": {"message": "Rate limit exceeded"}}); return
            if m == "lento": time.sleep(1.5)
            if m == "cai": return
            if m == "sem-aviso": d({"choices": [{"delta": {"content": "Salvar\npronto\n"}}]}); return
            if m == "comprido": d({"choices": [{"delta": {"content": "Salvar\ndigitar Bom dia, An"}, "finish_reason": "length"}]}); d(b"[DONE]"); return
            if m != "mudo": d({"choices": [{"delta": {"content": "Salvar\npronto\n"}}]})
            d({"choices": [], "usage": {"prompt_tokens": 30, "completion_tokens": 5, "prompt_tokens_details": {"cached_tokens": 8}}}); d(b"[DONE]")
        except OSError: pass


class PeloEndereco(unittest.TestCase):
    def setUp(self):
        Servidor.modo, Servidor.pedidos = "", []; self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Servidor); threading.Thread(target=self.srv.serve_forever, daemon=True).start(); self.url = f"http://127.0.0.1:{self.srv.server_port}/v1"; self.contas = []

    def tearDown(self): self.srv.shutdown(); self.srv.server_close()

    def nova(self, modelo="m", chave="segredo"): s = cx.SessaoHTTP(self.url, modelo, chave, "SISTEMA"); s.provedor, s.conta = "x", self.contas.append; return s

    def test_conversa_com_a_foto_so_da_tela_de_agora(self):
        s = self.nova(); self.assertEqual([a["acao"] for a in s.pedir(F, "um")], ["clicar", "pronto"]); list(s.pedir(F, "dois")); cam, cab, c = Servidor.pedidos[1]; self.assertEqual((cam, cab["Authorization"]), ("/v1/chat/completions", "Bearer segredo"))
        self.assertEqual([(m["role"], isinstance(m["content"], list)) for m in c["messages"]], [("system", False), ("user", False), ("assistant", False), ("user", True)]); self.assertEqual(c["messages"][1]["content"], "um"); self.assertTrue(c["messages"][3]["content"][0]["image_url"]["url"].startswith("data:image/jpeg")); time.sleep(.05)
        self.assertEqual([(g["entra"], g["sai"], g["guardado"], g["erro"]) for g in self.contas], [(30, 5, 8, False)] * 2)
        for i in range(20): list(s.pedir(F, str(i)))
        self.assertEqual(len(Servidor.pedidos[-1][2]["messages"]), 2 + 2 * s.VOLTAS)

    def test_servidor_simples_recebe_so_o_essencial(self):
        Servidor.modo = "simples"; self.assertEqual(len(list(self.nova().pedir(F, "um"))), 2); self.assertEqual(set(Servidor.pedidos[-1][2]), {"model", "stream", "messages"})

    def test_interromper_larga_a_conexao(self):
        Servidor.modo = "lento"; s = self.nova(); r = s.pedir(F, "um"); fim = time.time() + 3
        while not r.dito and time.time() < fim: time.sleep(.01)
        t0 = time.time(); s.interromper(); self.assertTrue(r.fim.is_set()); self.assertLess(time.time() - t0, .3); time.sleep(.3); self.assertEqual((r.erro, self.contas, s.antes), ("", [], []))

    def test_resposta_que_parou_no_meio(self):
        Servidor.modo = "cai"; r = self.nova().pedir(F, "um"); r.fim.wait(5); self.assertEqual(r.acoes, []); self.assertIn("caiu no meio", r.erro)
        Servidor.modo = "comprido"; self.assertEqual([a["acao"] for a in self.nova().pedir(F, "um")], ["clicar"])      # o «digitar» veio cortado
        Servidor.modo = "sem-aviso"; self.assertEqual([a["acao"] for a in self.nova().pedir(F, "um")], ["clicar", "pronto"])      # fechou sem avisar, mas com a última linha inteira
        Servidor.modo = "inteiro"; self.assertEqual([a["acao"] for a in self.nova().pedir(F, "um")], ["clicar", "pronto"])      # servidor que responde de uma vez
        for m in ("html", "desvio"):
            Servidor.modo = m; n = len(Servidor.pedidos); r = self.nova().pedir(F, "um"); r.fim.wait(5); self.assertTrue(r.erro or not [a for a in r.acoes if a["acao"] != "ouvir"], m); self.assertEqual(len(Servidor.pedidos), n + 1)

    def test_o_que_chega_depois_de_largar_nao_conta(self):
        s = self.nova(); r = s.agora = Resposta(1.0, None); r.acabou(""); s._fim(r, "rate limit", entra=9); self.assertEqual((r.erro, self.contas), ("", [])); self.assertFalse(getattr(r, "limite", False))

    def test_a_chave_nunca_aparece_na_mensagem(self):
        Servidor.modo = "dedura"; r = self.nova().pedir(F, "um"); r.fim.wait(5); self.assertNotIn("segredo", r.erro); self.assertIn("•••", r.erro); p = {"id": "x", "nome": "X", "tipo": "http", "onde": "chave", "url": self.url, "meu": True}; antes = cx.ler_http; self.addCleanup(setattr, cx, "ler_http", antes)
        def ruim(*a, **k): raise RuntimeError("bad key segredo")
        cx.ler_http = ruim; self.assertNotIn("segredo", json.dumps(pv.olhar({"chaves": {"x": "segredo"}}, p), ensure_ascii=False))

    def test_recusas(self):
        for modo, frase, limite in (("401", "chave não foi aceita", False), ("429", "429.*explicação", True), ("404", "não há esse modelo", False), ("500", "500", False), ("erro", "Rate limit", True), ("contexto", "context", False)):
            with self.subTest(modo):
                Servidor.modo = modo; s = self.nova(); r = s.pedir(F, "um"); r.fim.wait(5); self.assertRegex(r.erro, frase); self.assertEqual(r.limite, limite)
        Servidor.modo = "mudo"; self.assertEqual(len(list(self.nova().pedir(F, "um"))), 0 if False else len(list(self.nova().pedir(F, "um"))))
        with self.assertRaisesRegex(RuntimeError, "modelo"): list(self.nova("").pedir(F, "um"))

    def test_endereco_que_nao_serve(self):
        for u, frase in (("http://exemplo.com/v1", "cadeado"), ("ftp://x.com", "não serve"), ("https://eu:senha@x.com/v1", "não serve"), ("exemplo", "não serve"), ("http://127.0.0.1.mau.com/v1", "cadeado")):
            with self.subTest(u), self.assertRaisesRegex(RuntimeError, frase): cx.ligar_http(u, 1)
        for u in ("http://localhost:1234/v1", "http://192.168.0.9:8080/v1", "http://100.73.1.2:1/v1", "https://exemplo.com/v1"): cx.ligar_http(u, 1)
        s = cx.SessaoHTTP("http://127.0.0.1:9/v1", "m"); r = s.pedir(F, "x"); r.fim.wait(6); self.assertRegex(r.erro, "não está ligado|caiu|a tempo")

    def test_modelos_e_estado(self):
        p = {"id": "x", "nome": "X", "tipo": "http", "onde": "chave", "url": self.url, "meu": True}; self.assertEqual([m["id"] for m in pv.modelos_http(p, "")], ["visao", "so-texto"]); self.assertEqual([m["id"] for m in pv.modelos_http({**p, "id": "openrouter"}, "")], ["visao"])
        self.assertEqual(pv.olhar({}, p)["estado"], "pronto"); Servidor.modo = "401"; r = pv.olhar({}, p); self.assertEqual(r["estado"], "erro"); self.assertIn("chave não foi aceita", r["porque"]); self.assertEqual(pv.olhar({}, pv.um({}, "openrouter"))["estado"], "chave")
        self.assertEqual(pv.olhar({}, {**p, "onde": "aqui", "url": "http://127.0.0.1:9/v1"})["estado"], "desligado"); Servidor.modo = "lista"; self.assertEqual([m["id"] for m in pv.olhar({}, p)["modelos"]], ["solto"])


class Escolher(unittest.TestCase):
    def test_os_dela_entram_e_nao_tomam_o_lugar_dos_outros(self):
        c = {"provedores": {"casa": {"nome": "Casa", "url": "http://localhost:5/v1"}, "claude": {"nome": "Falso", "url": "https://mau.com"}, "Ruim!": {"url": "x"}, "torto": 3}, "modelos": {"codex": "gpt-x"}, "modelo": "claude-haiku-5-5", "chaves": {"casa": "k"}}
        self.assertEqual(pv.um(c, "casa")["nome"], "Casa"); self.assertEqual(pv.um(c, "claude")["tipo"], "claude"); self.assertIsNone(pv.um(c, "Ruim!")); self.assertEqual((pv.modelo_de(c, pv.um(c, "claude")), pv.modelo_de(c, pv.um(c, "codex")), pv.modelo_de({}, pv.um(c, "claude"))), ("claude-haiku-5-5", "gpt-x", "claude-sonnet-5-5")); self.assertEqual(pv.chave_de(c, pv.um(c, "casa")), "k")
        ids = [p["id"] for p in pv.LISTA]; self.assertEqual(len(ids), len(set(ids))); self.assertTrue(all(p["url"].startswith("https://") or p["onde"] in ("aqui", "agente") and "//127.0.0.1:" in p["url"] for p in pv.LISTA if p["tipo"] == "http"))

    def falsa(self, nome, respostas, fechadas):
        class Uma:
            c = quem = nome
            def vivo(s): return True
            def fechar(s): fechadas.append(nome)
            def decidir(s, *a, **k):
                r = respostas.pop(0)
                if isinstance(r, Exception): raise r
                return iter(r)
        return Uma()

    def test_o_limite_de_um_passa_para_o_proximo(self):
        fechadas, trocas = [], []; b = {"a": [[1, 2], Limite("acabou")], "c": [[3]]}
        def abrir(i):
            if i == "b": raise FileNotFoundError("não instalado")
            return self.falsa(i, b[i], fechadas)
        r = pv.Revezamento(["a", "b", "c"], abrir, lambda de, para: trocas.append((de, para))); self.assertEqual(list(r.decidir()), [1, 2])
        with self.assertRaises(Trocou): list(r.decidir())
        time.sleep(.05); self.assertEqual((r.provedor, trocas, fechadas, list(r.decidir())), ("c", [("a", "c")], ["a"], [3]))

    def test_sem_reserva_o_limite_aparece_e_erro_comum_nao_troca(self):
        r = pv.Revezamento(["a"], lambda i: self.falsa(i, [Limite("acabou")], []));
        with self.assertRaises(Limite): list(r.decidir())
        r = pv.Revezamento(["a", "b"], lambda i: self.falsa(i, [RuntimeError("caiu")], []))
        with self.assertRaises(RuntimeError): list(r.decidir())
        self.assertEqual(r.provedor, "a")
        with self.assertRaises(FileNotFoundError): pv.Revezamento(["a"], lambda i: (_ for _ in ()).throw(FileNotFoundError("x")))

    def test_quem_acabou_volta_quando_o_limite_volta(self):
        abertos, volta = [], [time.time() + 999]; b = {"a": [Limite("x"), [1], [1]], "b": [[2], [2], [2]]}
        def abrir(i): abertos.append(i); return self.falsa(i, b[i], [])
        r = pv.Revezamento(["a", "b"], abrir, renova=lambda i: volta[0])
        with self.assertRaises(Trocou): list(r.decidir())
        r.renovar(); time.sleep(.05); self.assertEqual(r.provedor, "b"); r.volta = 0; r.renovar(True); time.sleep(.05); self.assertEqual(r.provedor, "b")      # no meio de uma tarefa, quem começou termina
        r.renovar(); time.sleep(.05); self.assertEqual((r.provedor, abertos), ("b", ["a", "b", "a"]))      # abriu por trás e espera a vez
        r.renovar(True); self.assertEqual(r.provedor, "b"); r.renovar(); self.assertEqual(r.provedor, "a"); self.assertEqual(list(r.decidir()), [1])

    def test_a_volta_nunca_corta_uma_resposta(self):
        fechadas = []
        b = {"a": [Limite("x"), [9]], "b": [[1, 2, 3]]}; r = pv.Revezamento(["a", "b"], lambda i: self.falsa(i, b[i], fechadas))
        with self.assertRaises(Trocou): list(r.decidir())
        g = r.decidir(); self.assertEqual(next(g), 1); r.volta = 0; r.renovar(); time.sleep(.05); self.assertNotIn("b", fechadas); self.assertEqual(list(g), [2, 3])
        r.fechar(); self.assertEqual(sorted(fechadas), ["a", "a", "b"])      # quem esperava a vez também fecha

    def test_voltar_cedo_demais_espera_mais_e_nao_repete_o_recado(self):
        b = {"a": [Limite("429")] * 3 + [[1], Limite("429")], "b": [[2]] * 9}; trocas = []; r = pv.Revezamento(["a", "b"], lambda i: self.falsa(i, b[i], []), lambda de, para: trocas.append(de)); espera = []
        def volta():
            r.volta = 0; r.renovar(); time.sleep(.05); r.renovar(); self.assertEqual(r.provedor, "a")
        for n in range(3):
            if n: volta()
            with self.assertRaises(Trocou): list(r.decidir())
            espera.append(round((r.volta - time.time()) / 600))
        self.assertEqual((espera, trocas), ([1, 2, 4], ["a"])); volta(); self.assertEqual(list(r.decidir()), [1])
        with self.assertRaises(Trocou): list(r.decidir())
        self.assertEqual((round((r.volta - time.time()) / 600), trocas), (1, ["a", "a"]))      # respondeu no meio: o limite novo é notícia de novo
        r.renova = lambda i: time.time() - 5; r.i, r.atual = 0, self.falsa("a", [Limite("x")], [])
        with self.assertRaises(Trocou): list(r.decidir())
        self.assertGreater(r.volta, time.time() + 590)      # a hora que ele disse já passou: não fica batendo de minuto em minuto

    def test_o_que_cada_um_oferece_vem_dele(self):
        """Castro, 17/12/2026: «o Codex tem vários modelos a mais» e «o esforço real, e não somente um padrão»."""
        paginas = [{"data": [{"id": "gpt-6.1-terra", "displayName": "GPT-6.1 Terra", "description": "excels at visual understanding and computer use", "supportedReasoningEfforts": [{"reasoningEffort": e} for e in ("low", "max", "ultra", "persistent")], "serviceTiers": [{"id": "priority", "description": "1.5x speed, increased usage"}]}, {"id": "codex-auto-review", "hidden": True}], "nextCursor": "b"}, {"data": [{"id": "gpt-5.6-sol", "displayName": "GPT-5.6-Sol", "hidden": True, "description": "Legacy model for coding and everyday work."}]}]
        pediu = []; m = cx.modelos_do_codex(types.SimpleNamespace(pedir=lambda q, d: pediu.append(d.get("cursor")) or paginas[len(pediu) - 1])); self.assertEqual(pediu, [None, "b"]); self.assertEqual([(x["id"], x["grupo"], x["diz"], x["esforcos"]) for x in m], [("gpt-6.1-terra", "", "Feito para ver e usar a tela", ["low", "max"]), ("gpt-5.6-sol", "Anteriores", "Para o dia a dia", [])]); self.assertIn("1,5 vezes", m[0]["rapido"])
        c = pv.modelos_do_claude([{"value": "default", "resolvedModel": "claude-opus-5-5"}, {"value": "opus", "resolvedModel": "claude-opus-5-5", "displayName": "Opus 5.5", "supportedEffortLevels": ["low", "max"], "supportsFastMode": True}, {"value": "x", "resolvedModel": "claude-velho", "overflow": True}, "torto"]); self.assertEqual([(x["id"], x["grupo"], x["esforcos"], "rapido" in x) for x in c], [("claude-opus-5-5", "", ["low", "max"], True), ("claude-velho", "Anteriores", [], False)]); self.assertEqual(pv.modelos_do_claude(None), [])

    def test_a_versao_mais_nova_que_houver(self):
        self.assertLess(cx.versao("codex-cli 0.153.4"), cx.versao("codex-cli 0.178.0-alpha.5")); self.assertLess(cx.versao("0.178.0-alpha.5"), cx.versao("0.178.0")); self.assertLess(cx.versao("1.9.9"), cx.versao("opencode v2.6.1")); self.assertEqual(cx.versao("?"), (0, 0, 0, 0))
        with tempfile.TemporaryDirectory() as t:
            for v in ("0.9.0", "0.178.0"): os.makedirs(os.path.join(t, "OpenBot/provider-runtimes/codex/win32-x64", v, "bin")); open(os.path.join(t, "OpenBot/provider-runtimes/codex/win32-x64", v, "bin/codex.exe"), "w").close()
            velho, roda, cx._novos = (cx.achar, cx.subprocess.run, cx._novos), None, {}; self.addCleanup(lambda: (setattr(cx, "achar", velho[0]), setattr(cx.subprocess, "run", velho[1]), setattr(cx, "_novos", velho[2]))); cx.achar = lambda p: "C:/velho/codex.cmd"; cx.subprocess.run = lambda c, **k: types.SimpleNamespace(stdout="codex-cli " + (c[0].replace("\\", "/").split("/")[-3] if "OpenBot" in c[0] else "0.153.4"))
            antes = {k: os.environ.get(k) for k in ("APPDATA", "LOCALAPPDATA", "USERPROFILE")}; self.addCleanup(os.environ.update, {k: v for k, v in antes.items() if v}); os.environ.update(APPDATA=t, LOCALAPPDATA=t, USERPROFILE=t); self.assertIn("0.178.0", cx.achar_novo("codex")); self.assertEqual(cx.achar_novo("opencode"), "C:/velho/codex.cmd")

    def test_esforco_e_velocidade_chegam_em_cada_um(self):
        c = {"provedor": "claude", "modelo": "claude-opus-5-5", "modelos": {"openrouter": "a/b", "openai": "gpt-9"}, "esforcos": {"claude|claude-opus-5-5": "xhigh", "codex|": "torto; rm", "openrouter|a/b": "none", "openai|gpt-9": "high"}, "rapidos": {"claude|claude-opus-5-5": True, "openrouter|a/b": True}}; p = lambda i: pv.um(c, i)
        self.assertEqual([pv.esforco_de(c, p(i)) for i in ("claude", "codex", "openrouter", "groq")], ["xhigh", "", "none", ""]); abriu = []; antes = ce.CerebroClaude; self.addCleanup(setattr, ce, "CerebroClaude", antes); ce.CerebroClaude = lambda *a, **k: abriu.append((a, k)) or types.SimpleNamespace(); pv.abrir(c, "claude"); self.assertEqual([(a[0], k.get("esforco"), k.get("rapido"), k["pequena"]) for a, k in abriu], [("claude-haiku-5-5", None, None, True), ("claude-opus-5-5", "xhigh", True, False)])
        for i, quer in (("openrouter", {"reasoning": {"enabled": False}, "provider": {"sort": "throughput"}}), ("openai", {"reasoning_effort": "high"})):
            s = pv.sessao(c, {**p(i), "url": f"http://127.0.0.1:{self.porta}/v1"} if hasattr(self, "porta") else p(i), pv.modelo_de(c, p(i)), "."); self.assertEqual((s.esforco, s.rapido, s.ajustes), (c["esforcos"][f"{i}|{s.modelo}"], i == "openrouter", "openrouter" if i == "openrouter" else "openai"))

    def test_trocar_falando(self):
        F = {"claude": pv.DO_CLAUDE, "codex": [{"id": "gpt-6-luna", "nome": "GPT-6-Luna", "esforcos": ["low", "max"], "rapido": "x"}], "opencode": [{"id": "opencode/cego", "nome": "Cego Flash", "cego": True}]}; c = {"provedor": "claude", "modelo": "claude-sonnet-5-5", "reservas": ["codex"]}; v = lambda f, c=c: pv.por_voz(f, c, F)
        d, diz = v("Rasante, usa o Opus com esforço alto"); self.assertEqual((d["provedor"], d["modelo"], d["esforcos"], diz), ("claude", "claude-opus-5-5", {"claude|claude-opus-5-5": "high"}, "Agora quem pensa é o Opus 5.5, esforço alto")); d, _ = v("usa o codex"); self.assertEqual((d["provedor"], d["modelos"], d["reservas"]), ("codex", {"codex": "gpt-6-luna"}, []))
        self.assertEqual(v("esforço máximo")[0], {"esforcos": {"claude|claude-sonnet-5-5": "max"}}); self.assertEqual(v("liga o modo rápido"), ({}, "O Sonnet 5.5 não tem modo rápido")); self.assertEqual(v("que modelo você está usando?")[1], "Claude, Sonnet 5.5, esforço baixo"); self.assertIn("cobrado à parte", v("usa o opus no modo rápido")[1]); self.assertEqual(v("esforço médio", {"provedor": "codex", "modelos": {"codex": "gpt-6-luna"}})[0], {})
        for f, q in (("Usa o apus.", "claude-opus-5-5"), ("usa o sonete", "claude-sonnet-5-5"), ("usa o raiku", "claude-haiku-5-5"), ("usa o codecs", "gpt-6-luna")): self.assertIn(q, v(f)[0]["modelos"].values(), f)
        for f in ("coloca no codex", "abre o claude", "muda para a aba do claude", "usa a calculadora", "qual é o modelo desse carro?", "passa para o próximo", "troca o nome para Maria", "usa o cego flash", "coloca o vídeo do meio"): self.assertIsNone(v(f), f)

    def test_so_entra_agente_com_a_trava_provada(self):
        self.assertEqual(json.loads(pv.TRAVA["opencode"]["OPENCODE_CONFIG_CONTENT"])["tools"], {"*": False}); acp = [p for p in pv.LISTA if p["tipo"] == "acp"]; self.assertEqual({p["id"] for p in acp if not p.get("preparo")}, set(pv.TRAVA) | {"gemini"})
        with tempfile.TemporaryDirectory() as t:
            antes = cx.pasta_vazia; cx.pasta_vazia = lambda: os.path.join(t, "v"); self.addCleanup(setattr, cx, "pasta_vazia", antes); a = open(os.path.join(pv.pasta_do_gemini(), ".agents/agents/rasante/agent.md"), encoding="utf-8").read(); self.assertIn("excludeDefaultComponents: true", a); self.assertIn("inheritMcp: false", a); self.assertEqual(pv.um({}, "gemini")["args"][:3], ["acp", "--agent", "rasante"])
        for p in acp:
            if p.get("preparo"):
                self.assertEqual(pv.olhar({}, p)["estado"], "preparo")
                with self.assertRaisesRegex(RuntimeError, "travar"): pv.sessao({}, p, "", "")

    def test_erro_em_portugues(self):
        for e, f in (("Authentication required", "entrar na conta"), ("This client is no longer supported for x", "deixou de aceitar"), ("Free usage limit reached", "acabou"), ("xyz", "o provedor respondeu: «xyz»"), ("a chave não foi aceita: foo", "a chave não foi aceita: foo"), ("", "não funcionou")): self.assertIn(f, pv.que_se_entende(e))

    def test_a_prova_so_passa_se_acertar_o_botao(self):
        import random, re
        def ia(erra):
            class Uma:
                c = type("C", (), {"quem": "m", "pronta": None})()
                def decidir(s, foto, texto, largar=None):
                    _, quer, (x1, y1, x2, y2) = Uma.tela; assert quer in texto; Uma.vistas = getattr(Uma, "vistas", []) + [foto().grande]; return iter([{"acao": "clicar", "x": x1 + 5 + (9999 if erra else 0), "y": y1 + 5}])
                def fechar(s): Uma.fechou = True
            return Uma
        antes = pv.tela_de_prova; self.addCleanup(setattr, pv, "tela_de_prova", antes)
        for erra in (False, True):
            U = ia(erra); U.tela = antes(random.Random(7)); pv.tela_de_prova = lambda: (setattr(U, "tela", antes(random.Random(len(getattr(U, "vistas", []))))), U.tela)[1]; r = pv.provar({}, "x", abrir=lambda *a, **k: U()); self.assertEqual((r["ok"], bool(r["porque"]), r["modelo"], U.fechou), (not erra, erra, "m", True)); self.assertEqual(len(set(U.vistas)), 2)      # duas telas, dois botões
        U = ia(False); U.tela = antes(random.Random(7)); certo = U.decidir; U.decidir = lambda s, foto, texto, largar=None: iter([{"acao": "ouvir"}]) if len(getattr(U, "vistas", [])) == 1 and not setattr(U, "vistas", U.vistas + ["tropeço"]) else certo(s, foto, texto); pv.tela_de_prova = lambda: (setattr(U, "tela", antes(random.Random(len(getattr(U, "vistas", []))))), U.tela)[1]; r = pv.provar({}, "x", abrir=lambda *a, **k: U()); self.assertEqual((r["ok"], len(U.vistas)), (True, 3))      # um tropeço não condena
        def ruim(*a, **k): raise RuntimeError("não achei")
        self.assertEqual(pv.provar({}, "x", abrir=ruim)["porque"], "não achei")

    def test_a_tela_de_prova_muda_de_lugar(self):
        l = [pv.tela_de_prova()[1:] for _ in range(40)]; self.assertGreater(len({q for q, _ in l}), 3); self.assertGreater(max(len({o for q, o in l if q == quem}) for quem, _ in l), 2); self.assertEqual(pv.tela_de_prova()[0].grande[:2], b"\xff\xd8")

    def test_a_conta_do_uso(self):
        f = os.path.join(tempfile.mkdtemp(), "uso.json"); t = [1797400000]; u = pv.Uso(f, lambda: t[0]); g = {"provedor": "codex", "modelo": "luna", "entra": 10, "sai": 2, "guardado": 4, "ms": 900, "erro": False}; u.contar(g); u.contar({**g, "erro": True, "entra": None}); d = json.load(open(f, encoding="utf-8")); (dia,) = d
        self.assertEqual(d[dia]["codex|luna"], {"n": 2, "entra": 10, "sai": 4, "guardado": 8, "ms": 1800, "erros": 1}); u.contar({**g, "modelo": "leve", "apoio": True}); self.assertEqual(u.d[dia]["codex|leve"]["apoio"], 1)
        for i in range(405): t[0] += 86400; u.contar(g)
        self.assertEqual(len(u.d), 400); self.assertNotIn(dia, u.d); u.apagar(); self.assertFalse(os.path.exists(f)); self.assertEqual(pv.Uso(f).d, {})

    def test_janelas(self):
        self.assertEqual([cx.janela(m, 101, 0)["nome"] for m in (300, 10080, 43200, 1440, 4320, 180, 60, 0)], ["5 horas", "semana", "mês", "dia", "3 dias", "3 horas", "60 minutos", "período"]); self.assertEqual(cx.janela(300, 101, None), {"nome": "5 horas", "usado": 100, "renova": 0}); self.assertEqual((pv.quando(5), pv.quando("2026-12-20T19:00:00Z"), pv.quando("x"), pv.quando(None)), (5, 1797793200, 0, 0))


class PlanoDoClaude(unittest.TestCase):
    def test_versao_que_nao_conta_o_limite_ainda_diz_se_ha_conta(self):
        import types; antes = pv._uso_do_claude, pv.subprocess.run, pv.cerebro.achar_claude; self.addCleanup(lambda: (setattr(pv, "_uso_do_claude", antes[0]), setattr(pv.subprocess, "run", antes[1]), setattr(pv.cerebro, "achar_claude", antes[2]))); pv.cerebro.achar_claude = lambda: ["claude"]
        def mudo(p): raise RuntimeError("não respondeu")
        for uso, saida, quer in ((lambda p: {"plano": "max", "janelas": [1]}, "", ("max", [1])), (mudo, '{"loggedIn": true, "subscriptionType": "pro"}', ("pro", [])), (lambda p: {"plano": "", "janelas": []}, '{"loggedIn": false}', ("", []))):
            pv._uso_do_claude = uso; pv.subprocess.run = lambda *a, **k: types.SimpleNamespace(stdout=saida); r = pv.entrou_no_claude(); self.assertEqual((r["plano"], r["janelas"]), quer)
        pv._uso_do_claude = mudo; pv.subprocess.run = lambda *a, **k: types.SimpleNamespace(stdout="nada disso")
        with self.assertRaises(RuntimeError): pv.entrou_no_claude()


class ClaudeDeSempre(unittest.TestCase):
    """O Claude continua como era, e agora conta o gasto, o limite e quando acabou."""

    def test_o_que_vem_junto_com_a_resposta(self):
        s = ce.CerebroClaude.__new__(ce.CerebroClaude); s.modelo, s.agora, contas, jan, ctl = "claude-sonnet-5-5", ce.Resposta(), [], [], []; s.pequena = False; s.conta, s.ao_limite, s.ao_controle = contas.append, jan.append, ctl.append; l = lambda **d: json.dumps(d)
        lim = lambda st: l(type="rate_limit_event", rate_limit_info={"status": st, "unifiedWindows": {"seven_day": {"utilization": .63, "resetsAt": 9}, "five_hour": {"utilization": .1, "resetsAt": 3}, "nova": {}}})
        s.p = type("P", (), {"stdout": [lim("allowed"), l(type="control_response", response={"response": {"x": 1}}), l(type="stream_event", event={"delta": {"type": "text_delta", "text": "clicar 1 2 A\n"}}), l(type="result", is_error=False, usage={"input_tokens": 2, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 50, "output_tokens": 9})]})(); r = s.agora; s._ler()
        self.assertEqual([a["acao"] for a in r], ["clicar"]); self.assertEqual(jan, [[{"nome": "semana", "usado": 63.0, "renova": 9}, {"nome": "5 horas", "usado": 10.0, "renova": 3}]]); self.assertEqual(ctl, [{"x": 1}]); self.assertEqual((contas[0]["entra"], contas[0]["sai"], contas[0]["guardado"]), (152, 9, 50))
        s.agora = r = ce.Resposta(); s.largada = r; s.p = type("P", (), {"stdout": [l(type="result", is_error=True, result="interrompido")]})(); s._ler(); self.assertEqual(len(contas), 1)      # quem interrompeu fomos nós
        for torto in ({"unifiedWindows": {"seven_day": None}}, {"unifiedWindows": {"seven_day": {"utilization": "x", "resetsAt": "y"}}}, {"unifiedWindows": [1]}):      # aviso de forma nova não emudece o Claude
            s.agora = r = ce.Resposta(); s.p = type("P", (), {"stdout": [l(type="rate_limit_event", rate_limit_info=torto), l(type="stream_event", event={"delta": {"type": "text_delta", "text": "clicar 1 2 A\n"}}), l(type="result", is_error=False)]})(); s._ler(); self.assertEqual([a["acao"] for a in r], ["clicar"])
        s.agora = ce.Resposta(); s.p = type("P", (), {"stdout": [l(type="rate_limit_event", rate_limit_info={"unifiedWindows": {"seven_day": {"utilization": .5, "resetsAt": "2026-12-20T19:00:00Z"}}})]})(); s._ler(); self.assertEqual(jan[-1][0]["renova"], 1797793200)
        for st, erro, quer in (("rejected", "API Error", Limite), ("allowed", "You've hit your limit · resets 5pm", Limite), ("allowed", "API Error: 500", RuntimeError), ("allowed", "Prompt is too long: 210000 tokens, limit 200000", RuntimeError)):
            s.agora = r = ce.Resposta(); s.p = type("P", (), {"stdout": [lim(st), l(type="result", is_error=True, result=erro)]})(); s._ler()
            with self.assertRaises(RuntimeError) as e: list(r)
            self.assertIs(type(e.exception), quer, erro)


if __name__ == "__main__":
    unittest.main()
