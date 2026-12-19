"""A conta de cada pessoa: e-mail, código e uma carteira só. python -X utf8 provas/test_pessoas.py   (a parte do servidor precisa do pacote websockets)"""
import json, os, sys, tempfile, threading, time, unittest, urllib.error, urllib.request
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante import celular as c, penas as pn, pessoas as ps

SEGREDO = "segredo-do-admin-para-a-prova-1234"


class Gente(unittest.TestCase):
    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp()); self.porteiro, self.contas = c.Porteiro(self.pasta), c.Porteiro(self.pasta, "contas.json"); self.cartas, self.t = [], [1_800_000_000.0]
        self.g = ps.Gente(self.pasta, (self.porteiro, self.contas), lambda para, codigo, idioma: self.cartas.append((para, codigo, idioma)), lambda: self.t[0])

    def recusa(self, status, f, *a):
        with self.assertRaises(ps.Recusa) as e: f(*a)
        self.assertEqual(e.exception.status, status, e.exception.frase); return e.exception.frase

    def entra(self, email, nome="PC sala", senha=""):
        self.t[0] += 60; i = self.g.pedir(email)["id"]; return self.g.entrar(i, self.cartas[-1][1], nome, senha)

    def test_email(self):
        for bom, vira in (("Ana@Exemplo.com ", "ana@exemplo.com"), ("a.b+c@sub.empresa.com.br", "a.b+c@sub.empresa.com.br")): self.assertEqual(ps.arruma(bom), vira)
        for ruim in ("", "ana", "ana@", "@x.com", "ana@x", "a b@x.com", "ana@x.com\nBcc: todos@x.com", "ana@-x.com", "a..b@x.com", "x" * 200 + "@x.com", None, 5, "ana@x.com,bia@x.com", "<ana@x.com>"): self.assertEqual(ps.arruma(ruim), "", ruim); self.recusa(400, self.g.pedir, ruim)
        self.assertEqual(self.cartas, [])

    def test_entra_com_o_codigo_uma_vez(self):
        i = self.g.pedir("Ana@Exemplo.com", "en")["id"]; (para, codigo, idioma), = self.cartas; self.assertEqual((para, idioma), ("ana@exemplo.com", "en")); self.assertRegex(codigo, r"^\d{6}$")
        self.assertNotIn(codigo, (self.pasta / "entradas.json").read_text(), "o código não fica escrito em lugar nenhum")
        r = self.g.entrar(i, f" {codigo[:3]} {codigo[3:]} ", "PC sala"); self.assertEqual((r["email"], r["nova"]), ("ana@exemplo.com", True)); eu = self.contas.quem(r["senha"])["pessoa"]; self.assertRegex(eu, r"^[0-9a-f]{8}$"); self.assertEqual(self.g.email(eu), "ana@exemplo.com")
        self.assertIn("venceu", self.recusa(403, self.g.entrar, i, codigo)); self.recusa(403, self.g.entrar, "nao-existe", codigo); self.recusa(403, self.g.entrar, None, None)

    def test_codigo_errado_vencido_e_trocado(self):
        i = self.g.pedir("ana@x.com")["id"]; codigo = self.cartas[-1][1]; errado = "000000" if codigo != "000000" else "111111"
        self.assertIn("4 vezes", self.recusa(403, self.g.entrar, i, errado)); [self.recusa(403, self.g.entrar, i, errado) for _ in range(3)]; self.assertIn("Peça outro", self.recusa(403, self.g.entrar, i, errado)); self.recusa(403, self.g.entrar, i, codigo)
        self.t[0] += 60; i = self.g.pedir("ana@x.com")["id"]; self.t[0] += ps.VALE_S + 1; self.recusa(403, self.g.entrar, i, self.cartas[-1][1])
        i = self.g.pedir("ana@x.com")["id"]; velho = self.cartas[-1][1]; self.t[0] += 60; j = self.g.pedir("ana@x.com")["id"]; self.assertTrue(self.g.entrar(i, velho)["nova"], "outro pedido com o mesmo e-mail não mata o código que ela tem na mão"); self.assertFalse(self.g.entrar(j, self.cartas[-1][1])["nova"])
        self.t[0] += 60; a, b = self.g.pedir("bia@x.com")["id"], self.g.pedir("caio@x.com")["id"]
        if self.cartas[-1][1] != self.cartas[-2][1]: self.recusa(403, self.g.entrar, a, self.cartas[-1][1])

    def test_freio_de_codigos(self):
        self.g.pedir("ana@x.com"); self.assertIn("Espere um minuto", self.recusa(429, self.g.pedir, "ANA@x.com")); self.g.pedir("bia@x.com")
        for _ in range(ps.POR_HORA - 1): self.t[0] += 60; self.g.pedir("ana@x.com")
        self.t[0] += 60; self.assertIn("hora", self.recusa(429, self.g.pedir, "ana@x.com")); self.t[0] += 3600; self.g.pedir("ana@x.com")
        antes, ps.POR_DIA = ps.POR_DIA, ps.POR_HORA + 3
        try: self.g.pedir("d@x.com"); self.recusa(429, self.g.pedir, "e@x.com"); self.t[0] += 86400; self.g.pedir("e@x.com")
        finally: ps.POR_DIA = antes

    def test_um_lugar_so_nao_trava_a_casa_nem_enche_a_caixa_de_ninguem(self):
        self.entra("cliente@x.com"); self.assertEqual(sum(not self.nao(self.g.pedir, f"e{i}@x.com", "pt", "203.0.113.9") for i in range(60)), ps.POR_LUGAR); self.g.pedir("novo@x.com", "pt", "198.51.100.7"); self.assertEqual((ps.lugar("2001:db8::1") == ps.lugar("2001:db8::ffff"), ps.lugar("torto"), "203.0.113" in (self.pasta / "entradas.json").read_text()), (True, "", False), "o endereço não fica escrito")
        n = 0
        for i in range(60): self.t[0] += 700; n += not self.nao(self.g.pedir, f"vi.ti.ma+{i}@gmail.com", "pt", f"198.51.100.{i}")
        self.assertEqual(n, ps.POR_CAIXA); antes, ps.POR_DIA = ps.POR_DIA, 5
        try: self.recusa(429, self.g.pedir, "outro@x.com"); self.g.pedir("cliente@x.com")      # cheio para e-mail novo; quem já tem conta entra
        finally: ps.POR_DIA = antes

    def test_um_estranho_de_um_lugar_so_nao_tranca_ninguem(self):
        feitos = 0
        for _ in range(24 * 60): self.t[0] += 60; feitos += not self.nao(self.g.pedir, "ana@x.com", "pt", "203.0.113.9"); self.assertFalse(feitos in (3, 5) and self.travou("ana@x.com"))
        self.assertEqual(feitos, ps.LUGAR_CAIXA); self.t[0] += 60
        for _ in range(12): self.t[0] += 60; i = self.g.pedir("ana@x.com", "pt", "198.51.100.7")["id"]; self.g.entrar(i, self.cartas[-1][1])      # código que entrou não conta: ela entra quantas vezes quiser

    def travou(self, email):
        """Pelo freio de hora ou de dia, a pessoa, de outro lugar, ficaria de fora agora? (sem gastar um pedido)"""
        antes = (self.pasta / "entradas.json").read_bytes(); self.t[0] += 46
        try: return self.nao(self.g.pedir, email, "pt", "198.51.100.7")
        finally: self.t[0] -= 46; (self.pasta / "entradas.json").write_bytes(antes)

    def nao(self, f, *a):
        try: f(*a); return False
        except ps.Recusa: return True

    def test_o_que_estava_no_meio_vai_junto(self):
        solta = threading.Event(); falha = lambda *a: solta.wait(5) and (_ for _ in ()).throw(RuntimeError("não saiu")); self.g.oficina = o = pn.Oficina("k", {"video": falha}); self.g.caixa = k = pn.Caixa(self.pasta, "c", "t", asaas=lambda *a: {"id": "lnk", "url": "https://www.asaas.com/c/1"}, dono=self.g.dono)
        s, i = self.contas.abrir("PC"); pn.Carteira(self.pasta / i).mexer(50, "compra", valor=5); k.comprar(i, "PC", "300"); n = o.comecar(self.pasta / i, i, "video", "uma ave", "")["id"]; self.entra("ana@x.com", senha=s); eu = self.contas.quem(s)["pessoa"]; self.g.sair(s); solta.set(); fim = time.time() + 5
        while o.pedidos[n]["estado"] == "criando" and time.time() < fim: time.sleep(.01)
        self.assertEqual((o.ver(n, i), o.ver(n, eu)["estado"], pn.Carteira(self.pasta / eu).saldo()), (None, "falhou", 50), "o vídeo é dela, e as Penas voltaram para a conta"); aviso = lambda ev: k.aviso("t", {"event": ev, "payment": {"id": "p1", "paymentLink": "lnk", "value": 27}})[1]["saldo"]
        self.assertEqual((aviso("PAYMENT_RECEIVED"), self.g.lista()[0]["comprou"], aviso("PAYMENT_REFUNDED"), self.g.lista()[0]["comprou"], pn.Carteira(self.pasta / i).saldo()), (350, 32.0, 50, 5.0, 0), "boleto que cai depois de sair, e o estorno, são da conta")

    def test_reinicio_no_meio_da_passagem(self):
        s, i = self.contas.abrir("PC"); pn.Carteira(self.pasta / i).mexer(120, "compra", valor=10); bom = pn.Carteira.mexer; vez = []
        def cai(c, *a, **k):
            vez.append(1)
            if len(vez) == 2: raise KeyboardInterrupt
            return bom(c, *a, **k)
        pn.Carteira.mexer = cai
        try: self.assertRaises(KeyboardInterrupt, self.entra, "ana@x.com", "PC", s)
        finally: pn.Carteira.mexer = bom
        self.assertNotIn("pessoa", self.contas.quem(s), "caiu no meio: o painel ainda oferece «Entrar»"); (p,) = self.g.lista(); eu = p["id"]; self.assertEqual(p["saldo"], 0); [ps.Gente(self.pasta, (self.porteiro, self.contas)) for _ in range(2)]; self.assertEqual((pn.Carteira(self.pasta / eu).saldo(), pn.Carteira(self.pasta / i).saldo()), (120, 0))

    def test_o_email_que_nao_saiu_nao_conta(self):
        def cai(*a): raise OSError("rede")
        bom, self.g.levar = self.g.levar, cai; self.assertIn("Não consegui mandar", self.recusa(502, self.g.pedir, "ana@x.com")); self.g.levar = bom; self.g.pedir("ana@x.com"); self.g.levar = None; self.recusa(503, self.g.pedir, "bia@x.com")
        self.assertIsNone(ps.carteiro("", "", "", "")); self.assertIsNone(ps.carteiro("smtp.x", "587", "a@x.com", ""))

    def test_uma_conta_em_dois_computadores(self):
        a, b = self.entra("ana@x.com", "PC sala"), self.entra("ana@x.com", "Notebook"); self.assertEqual((a["nova"], b["nova"]), (True, False)); self.assertNotEqual(a["senha"], b["senha"]); pa, pb = self.contas.quem(a["senha"]), self.contas.quem(b["senha"]); self.assertEqual(pa["pessoa"], pb["pessoa"]); self.assertNotEqual(pa["id"], pb["id"])
        outra = self.entra("bia@x.com"); self.assertNotEqual(self.contas.quem(outra["senha"])["pessoa"], pa["pessoa"])
        (bia, ana) = sorted(self.g.lista(), key=lambda x: x["email"], reverse=True); self.assertEqual((ana["email"], sorted(x["nome"] for x in ana["aparelhos"]), ana["saldo"], ana["comprou"]), ("ana@x.com", ["Notebook", "PC sala"], 0, 0)); self.assertEqual(len(bia["aparelhos"]), 1)

    def test_o_que_o_aparelho_tinha_vai_para_a_conta(self):
        s, i = self.contas.abrir("PC antigo"); pn.Carteira(self.pasta / i).mexer(120, "compra", valor=10); r = self.entra("ana@x.com", senha=s); self.assertEqual(r["senha"], s, "o mesmo aparelho, agora com dono"); eu = self.contas.quem(s)["pessoa"]
        self.assertEqual((pn.Carteira(self.pasta / i).saldo(), pn.Carteira(self.pasta / eu).saldo()), (0, 120)); self.entra("ana@x.com", senha=s); self.assertEqual(pn.Carteira(self.pasta / eu).saldo(), 120, "entrar de novo não soma outra vez"); self.assertEqual((self.g.dono(i), self.g.dono(eu), self.g.dono("ffffffff")), (eu, eu, "ffffffff"))
        outra = self.entra("bia@x.com", senha=s); self.assertNotEqual(outra["senha"], s, "o aparelho é da Ana: a Bia entra num novo, e as Penas da Ana ficam com ela"); self.assertEqual(pn.Carteira(self.pasta / eu).saldo(), 120)

    def test_aparelho_do_admin_e_sair(self):
        s = self.porteiro.parear(self.porteiro.codigo(), "PC do dono"); r = self.entra("dono@x.com", senha=s); self.assertEqual(r["senha"], s); self.assertTrue(self.porteiro.quem(s)["pessoa"]); self.g.sair(s); self.assertNotIn("pessoa", self.porteiro.quem(s), "sair não despareia o celular nem o computador do dono")
        r = self.entra("ana@x.com"); eu = self.contas.quem(r["senha"])["pessoa"]; pn.Carteira(self.pasta / eu).mexer(9, "credito"); self.g.sair(r["senha"]); self.assertIsNone(self.contas.quem(r["senha"])); self.g.sair("x" * 40); r = self.entra("ana@x.com"); self.assertEqual((self.contas.quem(r["senha"])["pessoa"], pn.Carteira(self.pasta / eu).saldo()), (eu, 9), "as Penas ficam na conta")

    def test_a_carta(self):
        m = ps.carta("contato@casa.com", "ana@x.com", "012345"); self.assertEqual((m["Subject"], m["To"], m["From"]), ("012345 é o seu código do Rasante", "ana@x.com", "Rasante <contato@casa.com>")); partes = [p.get_content() for p in m.iter_parts()]; self.assertEqual(len(partes), 2); [self.assertIn("012345", p) for p in partes]; self.assertIn("10 minutos", partes[0])
        self.assertEqual(ps.carta("a@x.com", "b@x.com", "1", "en")["Subject"], "1 is your Rasante code"); self.assertEqual(ps.carta("a@x.com", "b@x.com", "1", "xx")["Subject"], "1 é o seu código do Rasante")


class Servidor(unittest.TestCase):
    """Pela rede, como o painel faz: entrar, comprar, receber, ver no Admin, sair."""

    def test_de_ponta_a_ponta(self):
        links = {}

        def asaas(s, metodo, caminho, corpo=None):
            if caminho == "/paymentLinks": k = f"lnk_{len(links) + 1}"; links[k] = corpo; return {"id": k, "url": f"https://www.asaas.com/c/{k}"}
            return {"name": "Ana Souza", "email": "outro@x.com"} if caminho.startswith("/customers/") else {}
        antes = pn.Caixa._asaas; self.addCleanup(setattr, pn.Caixa, "_asaas", antes); pn.Caixa._asaas = asaas
        os.environ.update(RASANTE_ASAAS_CHAVE="c" * 30, RASANTE_ASAAS_TOKEN="t" * 32, RASANTE_SMTP_CASA="smtp.x", RASANTE_SMTP_PORTA="587", RASANTE_SMTP_USUARIO="contato@x.com", RASANTE_SMTP_SENHA="s" * 16)
        s = c.servir(os.path.join(tempfile.mkdtemp(), "d"), 0, segredo=SEGREDO); self.addCleanup(s.shutdown); threading.Thread(target=s.serve_forever, daemon=True).start(); self.assertFalse([k for k in os.environ if k.startswith("RASANTE_SMTP")], "a IA que nasce do servidor não herda a senha do e-mail")
        cartas, vendas = [], []; self.assertTrue(callable(s.gente.levar)); s.gente.levar = lambda para, codigo, idioma: cartas.append(codigo); s.caixa.banco = lambda **k: vendas.append(k)
        a, b = s.socket.getsockname()[1], s.aviso.server_address[1]

        def vai(porta, caminho, auth="", corpo=None, **h):
            r = urllib.request.Request(f"http://127.0.0.1:{porta}{caminho}", json.dumps(corpo).encode() if corpo is not None else None, {"Authorization": auth, "X-Aparelho": "PC sala", "Content-Type": "application/json", **h})
            try:
                with urllib.request.urlopen(r, timeout=5) as x: return x.status, json.loads(x.read())
            except urllib.error.HTTPError as e: t = e.read(); return e.code, json.loads(t) if t[:1] == b"{" else {}
        conta = lambda que, corpo, senha="": vai(b, "/rasante/conta/" + que, "Bearer " + senha, corpo)
        velha = vai(a, "/rasante/penas/conta", "Nova conta")[1]; st, r = vai(a, "/rasante/penas/comprar/100", "Bearer " + velha["senha"]); self.assertEqual((st, r["entrar"]), (403, True)); self.assertIn("e-mail", r["erro"]); self.assertEqual(links, {})
        self.assertEqual(conta("codigo", {"email": "torto"})[0], 400); st, r = conta("codigo", {"email": "ana@x.com"}); self.assertEqual(st, 200); self.assertEqual(conta("codigo", {"email": "ana@x.com"})[0], 429); self.assertEqual(conta("entrar", {"id": r["id"], "codigo": "x"})[0], 403)
        st, e = conta("entrar", {"id": r["id"], "codigo": cartas[0], "aparelho": "PC sala"}, velha["senha"]); self.assertEqual((st, e["email"], e["senha"]), (200, "ana@x.com", velha["senha"])); auth = "Bearer " + e["senha"]
        self.assertEqual(vai(a, "/rasante/penas", auth)[1]["email"], "ana@x.com"); st, r = vai(a, "/rasante/penas/comprar/300", auth); self.assertEqual((st, r["penas"]), (200, 300)); eu = s.gente.lista()[0]["id"]; self.assertEqual(links["lnk_1"]["externalReference"], f"rasante-penas:{eu}:300")
        pago = lambda pid, **k: vai(b, "/rasante/penas/asaas", corpo={"event": "PAYMENT_RECEIVED", "payment": {"id": pid, "value": 27.0, "billingType": "PIX", "customer": "cus_1", "status": "RECEIVED", "paymentDate": "2026-12-19", **k}}, **{"asaas-access-token": "t" * 32})
        self.assertEqual(pago("pay_1", paymentLink="lnk_1")[1]["saldo"], 300); self.assertEqual(vai(a, "/rasante/penas", auth)[1]["saldo"], 300); fim = time.time() + 3
        while not vendas and time.time() < fim: time.sleep(.02)
        self.assertEqual((vendas[0]["email"], vendas[0]["nome"]), ("ana@x.com", "Ana Souza"), "a venda é de quem entrou, não do e-mail que digitaram no pagamento")
        self.assertEqual(pago("pay_2", externalReference=f"rasante-penas:{velha['id']}:100")[1]["saldo"], 400, "cobrança do aparelho, de antes da conta, também vai para ela")
        st, r = vai(a, "/rasante/gestao/pessoas", "Admin " + SEGREDO); (p,) = r["pessoas"]; self.assertEqual((p["email"], p["saldo"], p["comprou"], len(p["aparelhos"]), r["sem_conta"]), ("ana@x.com", 400, 54.0, 1, 0)); self.assertEqual(vai(a, f"/rasante/gestao/penas/{eu}:10", "Admin " + SEGREDO)[1], {"saldo": 410})
        self.assertEqual(vai(a, "/rasante/gestao/pessoas", auth)[0], 401, "a lista é só do Admin"); self.assertEqual(conta("lista", {})[0], 404); self.assertEqual(vai(b, "/rasante/conta/codigo", corpo={"email": "x" * 5000})[0], 404)
        self.assertEqual(vai(b, "/rasante/conta/codigo", corpo={"email": "z@x.com"}, Origin="https://outro.com")[0], 403); self.assertEqual(conta("sair", {}, e["senha"]), (200, {"ok": True, "fica": False})); self.assertEqual(vai(a, "/rasante/penas", auth)[0], 401)


if __name__ == "__main__":
    try:
        import websockets  # noqa: F401
    except ImportError:
        del Servidor; print("pessoas: sem o websockets, só a parte sem servidor")
    unittest.main()
