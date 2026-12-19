"""As Penas: a carteira, a oficina e o que se pede falando. python -X utf8 -m unittest provas/test_penas.py"""
import base64, json, os, sys, tempfile, threading, time, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante import cerebro as ce, penas as pn, reflexos as r


class Carteira(unittest.TestCase):
    def test_preco(self):
        self.assertEqual((pn.penas(.038832), pn.penas(.40), pn.penas(0), pn.penas(.0001)), (5, 48, 1, 1), "imagem medida em 17/12/2026 = 5 Penas; vídeo de 8 s = 48; nada sai de graça")

    def test_nunca_gasta_a_mesma_pena_duas_vezes(self):
        c = pn.Carteira(tempfile.mkdtemp()); c.mexer(10, "credito"); feitos = []
        ts = [threading.Thread(target=lambda: feitos.append(c.mexer(-3, "reserva"))) for _ in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual((sorted(x for x in feitos if x is not None), feitos.count(None), c.saldo()), ([1, 4, 7], 5, 1)); self.assertEqual(len(open(c.x, encoding="utf-8").read().splitlines()), 4)


class Oficina(unittest.TestCase):
    def oficina(self, faz):
        return pn.Oficina("chave-de-prova", {"imagem": faz, "video": faz})

    def espera(self, o, n, quem="a1"):
        for _ in range(200):
            if (p := o.ver(n, quem)) and p["estado"] != "criando": return p
            time.sleep(.01)
        self.fail("não acabou")

    def test_acerta_pelo_custo_de_verdade(self):
        pasta = tempfile.mkdtemp(); pn.Carteira(pasta).mexer(20, "credito"); o = self.oficina(lambda t, f, k: (b"png", "image/png", .038832))
        d = o.comecar(pasta, "a1", "imagem", "uma ave", "16:9"); self.assertEqual(d["saldo"], 14, "separa 6 antes"); p = self.espera(o, d["id"])
        self.assertEqual((p["estado"], p["penas"], p["saldo"], pn.Carteira(pasta).saldo()), ("pronta", 5, 15, 15)); self.assertIsNone(o.ver(d["id"], "a1"), "entregue uma vez só")

    def test_deu_errado_as_penas_voltam(self):
        pasta = tempfile.mkdtemp(); pn.Carteira(pasta).mexer(20, "credito")
        def falha(t, f, k): raise RuntimeError("o provedor recusou (400): conteúdo")
        o = self.oficina(falha); d = o.comecar(pasta, "a1", "imagem", "x x x", "1:1"); p = self.espera(o, d["id"]); self.assertEqual((p["estado"], p["saldo"]), ("falhou", 20)); self.assertIn("recusou", p["erro"])

    def test_sem_penas_nem_comeca(self):
        pasta = tempfile.mkdtemp(); chamou = []; o = self.oficina(lambda *a: chamou.append(a))
        with self.assertRaises(pn.SemPenas) as e: o.comecar(pasta, "a1", "video", "um gato", "9:16")
        self.assertIn("Faltam Penas", str(e.exception)); self.assertEqual(chamou, [])
        with self.assertRaises(pn.SemPenas): pn.Oficina("").comecar(pasta, "a1", "imagem", "x", "1:1")

    def test_o_pedido_de_um_nao_e_de_outro(self):
        pasta = tempfile.mkdtemp(); pn.Carteira(pasta).mexer(20, "credito"); o = self.oficina(lambda t, f, k: (time.sleep(.05), (b"x", "image/png", .01))[1])
        d = o.comecar(pasta, "a1", "imagem", "uma ave", "16:9"); self.assertIsNone(o.ver(d["id"], "b2")); self.espera(o, d["id"])

    def test_formato_torto_vira_o_padrao(self):
        pasta = tempfile.mkdtemp(); pn.Carteira(pasta).mexer(20, "credito"); visto = []; o = self.oficina(lambda t, f, k: visto.append(f) or (b"x", "image/png", .01))
        self.espera(o, o.comecar(pasta, "a1", "imagem", "uma ave", "21:9; rm -rf")["id"]); self.assertEqual(visto, ["16:9"])

    def test_nome_do_arquivo(self):
        n = pn.nome_do_arquivo("uma ave/sobre: a cidade? <hoje>", "image/png", lambda: time.strptime("2026-12-17 19:40", "%Y-%m-%d %H:%M")); self.assertEqual(n, "2026-12-17 19h40 uma avesobre a cidade hoje.png")


class Asaas:
    """O Asaas de mentira: anota o que pediram e devolve o que o de verdade devolveria."""
    def __init__(self): self.pedidos, self.links = [], {}
    def __call__(self, metodo, caminho, corpo=None):
        self.pedidos.append((metodo, caminho, corpo))
        if metodo == "POST" and caminho == "/paymentLinks": i = f"lnk_{len(self.links) + 1}"; self.links[i] = {**corpo, "id": i, "active": True}; return {"id": i, "url": f"https://www.asaas.com/c/{i}"}
        if caminho.startswith("/paymentLinks/"): i = caminho.rsplit("/", 1)[1]; self.links[i].update(corpo or {}); return dict(self.links[i])
        if caminho.startswith("/customers/"): return {"name": "Ana Souza", "email": "Ana@Exemplo.com", "cpfCnpj": "123.456.789-09", "mobilePhone": "31999990000"}
        raise AssertionError(caminho)


class Compra(unittest.TestCase):
    def caixa(self):
        self.vendas, self.asaas = [], Asaas(); self.pasta = tempfile.mkdtemp(); return pn.Caixa(self.pasta, "chave", "segredo-do-aviso", lambda **k: self.vendas.append(k), self.asaas)

    def pago(self, c, ev="PAYMENT_RECEIVED", pid="pay_1", link="lnk_1", token="segredo-do-aviso", **p):
        return c.aviso(token, {"event": ev, "payment": {"id": pid, "paymentLink": link, "value": 27.0, "billingType": "PIX", "customer": "cus_1", "status": "RECEIVED", "paymentDate": "2026-12-17", **p}})

    def espera(self, f):
        for _ in range(200):
            if f(): return
            time.sleep(.01)
        self.fail("não aconteceu")

    def test_compra_credita_uma_vez_e_o_estorno_tira(self):
        c = self.caixa(); d = c.comprar("a1b2c3d4", "PC sala", "300"); self.assertEqual(d, {"url": "https://www.asaas.com/c/lnk_1", "penas": 300, "valor": 27.0})
        _, _, corpo = self.asaas.pedidos[0]; self.assertEqual((corpo["value"], corpo["billingType"], corpo["externalReference"], corpo["notificationEnabled"]), (27.0, "UNDEFINED", "rasante-penas:a1b2c3d4:300", False))
        saldo = lambda: pn.Carteira(os.path.join(self.pasta, "a1b2c3d4")).saldo()
        self.assertEqual(self.pago(c, "PAYMENT_CONFIRMED", status="CONFIRMED", billingType="CREDIT_CARD"), (200, {"ok": True, "saldo": 300})); self.assertEqual(self.pago(c)[1], {"ja": True}, "o cartão avisa duas vezes: credita uma"); self.assertEqual(saldo(), 300)
        self.espera(lambda: self.vendas); self.assertEqual(self.vendas, [{"nome": "Ana Souza", "email": "Ana@Exemplo.com", "cpf": "12345678909", "telefone": "31999990000", "valor": 27.0, "data": __import__("datetime").date(2026, 12, 17), "pid": "pay_1", "forma": "cartao", "pacote": "300"}])
        self.espera(lambda: self.asaas.links["lnk_1"]["active"] is False); self.assertEqual(self.pago(c, "PAYMENT_REFUNDED")[1]["saldo"], 0); self.assertEqual(self.pago(c, "PAYMENT_REFUNDED")[1], {"ja": True}); self.assertEqual(saldo(), 0)

    def test_o_que_nao_e_dele(self):
        c = self.caixa(); c.comprar("a1b2c3d4", "", "100")
        self.assertEqual(self.pago(c, token="errado")[0], 401); self.assertEqual(self.pago(c, link="lnk_de_outro_produto", externalReference="guia-77"), (200, {"ignorado": True}))
        self.assertEqual(self.pago(c, "PAYMENT_CREATED"), (200, {"ignorado": True})); self.assertEqual(self.pago(c, "PAYMENT_REFUNDED", pid="pay_nunca_pago"), (200, {"ja": True}), "estorno do que não entrou não tira")
        self.assertEqual(pn.Carteira(os.path.join(self.pasta, "a1b2c3d4")).saldo(), 0); self.assertEqual(pn.Caixa(self.pasta, "chave", "").aviso("", {})[0], 401, "sem token configurado, ninguém entra")

    def test_cobranca_avulsa_pela_referencia_e_dinheiro_a_mao_fora_do_banco(self):
        c = self.caixa(); self.assertEqual(self.pago(c, link=None, externalReference="rasante-penas:a1b2c3d4:1000", status="RECEIVED_IN_CASH")[1]["saldo"], 1000); time.sleep(.15); self.assertEqual(self.vendas, [], "marcado à mão não é venda pelo aplicativo")
        self.assertEqual(self.pago(c, pid="pay_9", link=None, externalReference="rasante-penas:a1b2c3d4:7")[1], {"ignorado": True}); self.assertEqual(self.pago(c, pid="pay_8", link=None, externalReference="rasante-penas:../../x:100")[1], {"ignorado": True})

    def test_pacote_e_servidor_sem_chave(self):
        c = self.caixa()
        with self.assertRaises(ValueError): c.comprar("a1b2c3d4", "", "50")
        with self.assertRaises(pn.SemPenas): pn.Caixa(self.pasta, "", "x").comprar("a1b2c3d4", "", "100")

    def test_banco_mestre(self):
        """A venda entra como no Guia do Hóspede: cliente da Galdur, pagamento avulso e pago na data real, idempotente pelo id do Asaas."""
        import datetime, json as js, threading as th
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        vistos, tabelas = [], {"clientes": [], "pagamentos": []}

        class P(BaseHTTPRequestHandler):
            def _r(s, st, d): b = js.dumps(d).encode(); s.send_response(st); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
            def do_GET(s): vistos.append(("GET", s.path, s.headers["Authorization"])); self_t = "pagamentos" if "pagamentos" in s.path else "clientes"; s._r(200, tabelas[self_t] if "pay_1" in s.path or "clientes" in s.path else [])
            def do_POST(s):
                corpo = js.loads(s.rfile.read(int(s.headers["Content-Length"]))); vistos.append(("POST", s.path, corpo))
                if "clientes" in s.path and corpo.get("cpf_cnpj"): s._r(409, {"message": "duplicate key"}); return
                if "clientes" in s.path: tabelas["clientes"].append({"id": "c1", "status": "ativo", "email": corpo["email"]}); s._r(201, [{"id": "c1"}]); return
                tabelas["pagamentos"].append({"id": "p1"}); s._r(201, [])
            def log_message(s, *a): pass
        h = ThreadingHTTPServer(("127.0.0.1", 0), P); th.Thread(target=h.serve_forever, daemon=True).start(); self.addCleanup(h.shutdown)
        reg = pn.banco_mestre(f"http://127.0.0.1:{h.server_address[1]}", "jwt-de-prova"); dia = datetime.date(2026, 12, 17)
        reg(nome="Ana", email="ana@x.com", cpf="12345678909", telefone=None, valor=27.0, data=dia, pid="pay_1", forma="pix", pacote="300")
        posts = [v for v in vistos if v[0] == "POST"]; self.assertEqual([p[2].get("cpf_cnpj", "-") for p in posts[:2]], ["12345678909", None], "CPF de outra entidade: entra sem ele")
        self.assertEqual({k: posts[-1][2][k] for k in ("tipo", "status", "valor", "competencia", "vencimento", "pago_em", "origem", "origem_ref", "metodo", "cliente_id")}, {"tipo": "avulso", "status": "pago", "valor": 27.0, "competencia": "2026-12-01", "vencimento": "2026-12-17", "pago_em": "2026-12-17", "origem": "rasante-penas", "origem_ref": "pay_1", "metodo": "pix", "cliente_id": "c1"})
        self.assertTrue(all(v[2] == "Bearer jwt-de-prova" for v in vistos if v[0] == "GET")); n = len(vistos); reg(nome="Ana", email="ana@x.com", cpf=None, telefone=None, valor=27.0, data=dia, pid="pay_1", forma="pix", pacote="300"); self.assertEqual([v[0] for v in vistos[n:]], ["GET"], "a mesma venda não entra duas vezes")


class PelaAssinatura(unittest.TestCase):
    """O dono do servidor cria pela assinatura dele; o público, em Penas (19/12/2026)."""

    def setUp(self):
        self.pasta = tempfile.mkdtemp(); self.arq = os.path.join(self.pasta, "a.json"); self.a = pn.Assinatura(self.arq); self.respostas, self.pediu = {}, []
        self.a._pedir = lambda porta, t, f, ex: self.pediu.append((porta, t, f, list(ex))) or self.responde(porta)

    def responde(self, porta):
        r = self.respostas.get(porta, {"ok": True, "dados_base64": base64.b64encode(self.imagem(1344, 756)).decode()})
        if isinstance(r, Exception): raise r
        return r

    @staticmethod
    def imagem(l, a):
        import io
        from PIL import Image
        b = io.BytesIO(); Image.new("RGB", (l, a), "#345").save(b, "WEBP"); return b.getvalue()

    def grava(self, **k): json.dump({"donos": ["cel"], "portas": {"gemini": "/g", "chatgpt": "/c"}, **k}, open(self.arq, "w"))

    def test_so_quem_esta_na_lista(self):
        self.assertFalse(self.a.vale("cel")); self.grava(); self.assertEqual([self.a.vale(*q) for q in (("cel",), ("outro",), ("pessoa", "cel"), ("", None), ())], [True, False, True, False, False])
        self.assertFalse(pn.Assinatura("").vale("cel")); self.grava(portas={}); self.assertFalse(self.a.vale("cel")); open(self.arq, "w").write("{torto"); self.assertFalse(self.a.vale("cel"))

    def test_um_falhou_o_outro_faz_e_nunca_a_api(self):
        self.grava(); self.assertEqual(self.a.criar("x", "16:9")[1:], ("image/jpeg", "Gemini")); self.assertEqual(self.a.criar("x", "16:9", motor="chatgpt")[2], "ChatGPT")
        self.respostas = {"/g": {"erro": "sem_cota", "motivo": "a cota acabou"}}; self.assertEqual(self.a.criar("x", "16:9")[2], "ChatGPT"); self.respostas["/c"] = OSError("fora")
        with self.assertRaises(RuntimeError) as e: self.a.criar("x", "16:9")
        self.assertEqual(str(e.exception), "Gemini: a cota acabou; ChatGPT: não respondeu")

    def test_na_proporcao_pedida(self):
        import io
        from PIL import Image
        for tem, formato, sai in (((1536, 1024), "16:9", (1536, 864)), ((1024, 1536), "9:16", (864, 1536)), ((1344, 756), "16:9", (1344, 756)), ((1000, 1010), "1:1", (1000, 1010)), ((1600, 900), "1:1", (900, 900))):
            b, mime = pn.no_formato(self.imagem(*tem), formato); self.assertEqual((Image.open(io.BytesIO(b)).size, b[:2], mime), (sai, b"\xff\xd8", "image/jpeg"), (tem, formato))

    def test_na_oficina(self):
        self.grava(); api = []; o = pn.Oficina("", {"imagem": lambda *a, **k: api.append(a) or (b"x", "image/png", .04)}, self.a); pasta = os.path.join(self.pasta, "cel")

        def espera(n, quem):
            fim = time.time() + 5
            while (p := o.ver(n, quem))["estado"] == "criando" and time.time() < fim: time.sleep(.01)
            return p
        p = espera(o.comecar(pasta, "cel", "imagem", "uma ave", "9:16", [b"\xff\xd8"], "chatgpt")["id"], "cel"); self.assertEqual((p["estado"], p["penas"], p["por"], p["saldo"], api), ("pronta", 0, "ChatGPT", 0, [])); self.assertEqual(pn.Carteira(pasta).linhas(), [], "nem reserva, nem estorno"); self.assertEqual(self.pediu[0][3], [b"\xff\xd8"])
        self.assertEqual(espera(o.comecar(pasta, "pessoa", "imagem", "uma ave", "1:1", aparelho="cel")["id"], "pessoa")["por"], "Gemini", "entrou na conta: continua sendo o aparelho dele")
        with self.assertRaises(pn.SemPenas): o.comecar(pasta, "outro", "imagem", "uma ave", "1:1")
        with self.assertRaises(pn.SemPenas): o.comecar(pasta, "cel", "video", "uma ave", "16:9")
        self.respostas = {"/g": OSError(), "/c": OSError()}; p = espera(o.comecar(pasta, "cel", "imagem", "uma ave", "16:9")["id"], "cel"); self.assertEqual((p["estado"], "não respondeu" in p["erro"], api), ("falhou", True, []))

    def test_qual_ela_pediu(self):
        for f, m in (("cria com o nano banana uma ave", "gemini"), ("usa o Gemini", "gemini"), ("gera pelo chat gpt", "chatgpt"), ("faz com a ImageGen", "chatgpt"), ("cria uma ave", ""), (None, "")): self.assertEqual(pn.motor_pedido(f), m, f)
        self.assertEqual((pn.custo(0, 9, "Gemini"), pn.custo(5, 9), pn.custo(1, 9)), ("foi pela assinatura do Gemini, sem gastar Penas", "custou 5 Penas, sobraram 9", "custou 1 Pena, sobraram 9"))


class Falas(unittest.TestCase):
    def test_o_que_ela_diz(self):
        for f, e in (("Beleza, cria uma imagem de uma ave planando sobre Belo Horizonte", ("imagem", "uma ave planando sobre Belo Horizonte", "16:9")), ("faz um vídeo vertical de um gato dançando", ("video", "um gato dançando", "9:16")),
                     ("gera uma imagem quadrada do logo do café", ("imagem", "logo do café", "1:1")), ("desenha uma ilustração pro story mostrando a obra", ("imagem", "a obra", "9:16")), ("cria uma imagem de thumbnail de um gato astronauta", ("imagem", "thumbnail de um gato astronauta", "16:9"))):
            c = r.criar(f); self.assertEqual((c["tipo"], c["texto"], c["formato"]), e, f)
        for f in ("faz uma foto da tela", "faz uma imagem disso", "cria uma pasta nova", "abre a imagem", "manda a foto pro Marcelo", "cria uma imagem", "cria uma imagem de thumbnail", "gera uma imagem de stand e meio", "faz uma arte para post", "cria uma imagem de capa para o vídeo"): self.assertIsNone(r.criar(f), f)      # 19/12/2026: «de thumbnail» diz para que serve, não o que mostra; o assunto quem acha é a IA

    def test_a_ia_pede_com_uma_linha(self):
        self.assertEqual(ce.ler_linha("criar imagem 9:16 uma ave sobre a cidade"), {"acao": "criar", "tipo": "imagem", "formato": "9:16", "texto": "uma ave sobre a cidade"})
        self.assertEqual(ce.ler_linha("criar vídeo um gato")["tipo"], "video"); self.assertIsNone(ce.ler_linha("criar foto x")); self.assertIsNone(ce.ler_linha("criar imagem ab"))

    def test_a_tela_e_a_anterior_de_exemplo(self):
        for l, usa in (("usando a tela: a logo no canto", ["tela"]), ("usando a anterior: mais clara", ["anterior"]), ("usando a anterior e a tela: põe a logo", ["anterior", "tela"]), ("Usando a tela e a anterior : x y", ["anterior", "tela"])):
            a = ce.ler_linha("criar imagem 16:9 " + l); self.assertEqual((a["usando"], a["formato"]), (usa, "16:9"), l); self.assertNotIn("usando", a["texto"].lower())
        self.assertNotIn("usando", ce.ler_linha("criar imagem 16:9 uma pessoa usando a tela do computador"))      # só com os dois-pontos é exemplo
        self.assertEqual(ce.ler_linha("criar imagem 1:1 usando a tela verde um gato")["texto"], "usando a tela verde um gato")

    def test_o_celular_oferece_do_jeito_dele(self):
        from rasante import celular
        s = celular._instrucoes(); self.assertIn("criar imagem 16:9|9:16|1:1 usando a tela:", s); self.assertIn("Nunca abra Canva, Gemini, ChatGPT", s); self.assertNotIn("criar imagem|video", s); self.assertNotIn("usando a tela:", ce.SISTEMA, "o computador ainda não manda a tela de exemplo")

    def test_os_exemplos_vao_no_pedido(self):
        foi = []; antes = pn._pedir; self.addCleanup(setattr, pn, "_pedir", antes); pn._pedir = lambda m, u, k, corpo=None, **x: foi.append(corpo) or {"data": [{"b64_json": base64.b64encode(b"\x89PNGx").decode()}], "usage": {"cost": .04}}
        pn.criar_imagem("uma ave", "1:1", "k"); self.assertNotIn("input_references", foi[0])
        pn.criar_imagem("uma ave", "1:1", "k", exemplos=[b"\xff\xd8j", b"\x89PNG"]); self.assertEqual([x["image_url"]["url"].split(";")[0] for x in foi[1]["input_references"]], ["data:image/jpeg", "data:image/png"])


if __name__ == "__main__":
    unittest.main()
