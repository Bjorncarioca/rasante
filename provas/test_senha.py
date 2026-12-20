"""A senha: ela fala, o computador digita, e a IA, a legenda e o diário não veem. Também o captcha e o código, que são com ele (19/12/2026).   .venv/Scripts/python -X utf8 -m unittest provas/test_senha.py"""
import json, os, re, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rasante import cerebro as ce, cofre
import test_motor as tm


class Falada(unittest.TestCase):
    def test_como_se_dita(self):
        for f, e in (("M maiúsculo, a, t, e, u, s, arroba, 2026 e guarda", ("Mateus@2026", True)), ("Mateus arroba 2026.", ("mateus@2026", False)), ("maiúscula B, r, a, s, i, l, exclamação, um, dois, três", ("Brasil!123", False)), ("Minha casa azul 22", ("minhacasaazul22", False)),
                     ("erre, o, esse, a, quatro, cinco, ponto e vírgula", ("rosa45;", False)), ("cavalo traço branco traço 9, pode guardar", ("cavalo-branco-9", True)), ("xis, ípsilon, zê, jogo da velha, 77", ("xyz#77", False)), ("maiúscula cavalo sete", ("Cavalosete", False)),
                     ("Ouro Preto 1711 ponto de exclamação", ("ouropreto1711!", False)), ("e guarda", ("", True)), ("", ("", False)), ("P@ss0rd!x", ("p@ss0rd!x", False))):
            s, g = cofre.falada(f); self.assertEqual((s.lower() if "@ss" in f else s, g), e, f)
        self.assertEqual([cofre.desistiu(x) for x in ("Não.", "deixa que eu digito", "cancela", "para", "parada 7", "nao sei 22")], [True, True, True, True, False, False])

    def test_o_que_nao_e_a_senha(self):
        """Quem não usa as mãos só tem a voz para sair dali: nada disto pode ir parar no campo."""
        for f, q in (("não lembro", "desiste"), ("Esqueci a senha.", "desiste"), ("não sei qual é a senha", "desiste"), ("cancela isso", "desiste"), ("não quero agora", "desiste"), ("eu mesma digito", "desiste"), ("espera um pouco", "espera"), ("só um minutinho", "espera"), ("deixa eu lembrar", "espera"), ("errei", "de novo"), ("não, começa de novo", "de novo"),
                     ("nao sei 22", ""), ("parada 7", ""), ("espera 22", ""), ("esqueci meu guarda-chuva", ""), ("casa azul", ""), ("de novo em casa", "")): self.assertEqual(cofre.ordem(f), q, f)

    def test_a_digitada_vale_como_esta(self):
        for t, e in (("MinhaSenha2!", ("MinhaSenha2!", False)), ("Abc,12;", ("Abc,12;", False)), ("Çã.9? e guarda", ("Çã.9?", True)), ("erre, o, esse, a", ("rosa", False)), ("", ("", False))): self.assertEqual(cofre.escrita(t), e, t)
        self.assertEqual(cofre.falada("Mateus@2026."), ("mateus@2026", False), "a letra grande do transcritor não é dela")

    def test_pedido_comum_nao_mexe_no_cofre(self):
        for f in ("apaga a senha", "tira a senha do PDF", "apaga a senha do wi-fi", "remove a senha da planilha", "apaga a senha do app", "tira as senhas dessa lista", "esquece a senha e vamos por outro caminho", "coloca a senha"): r = cofre.sobre(f); self.assertTrue(r is None or r[0] == "de" and not r[2], (f, r))
        for f, e in (("esquece a senha", "qual"), ("esquece a senha do site", "qual"), ("esquece a senha do com", "qual"), ("apaga a senha guardada", "qual"), ("esquece todas as senhas", "todas"), ("apaga as senhas guardadas", "todas"), ("Quais senhas você guardou?", "lista")): self.assertEqual(cofre.sobre(f)[0], e, f)
        self.assertEqual((cofre.sobre("esquece a senha do Banco do Brasil"), cofre.sobre("apaga a senha do Gmail")), (("de", "bancodobrasil", True), ("de", "gmail", False)))

    def test_o_cofre_abre_so_no_lugar_certo(self):
        k = cofre.Cofre(tempfile.mkdtemp())
        if not k.tem: self.skipTest("sem cofre neste sistema")
        self.assertTrue(k.guardar("gmail.com", "Sé#nha ção")); self.assertNotIn("nha", k.f.read_text(encoding="utf-8").replace("senha", "")); self.assertEqual((k.abrir("gmail.com"), k.abrir("gmail.com.br"), k.abrir(""), k.lugares()), ("Sé#nha ção", None, None, ["gmail.com"]))
        self.assertFalse(k.guardar("", "x")); self.assertTrue(k.esquecer("gmail.com")); self.assertFalse(k.esquecer("gmail.com")); self.assertIsNone(k.abrir("gmail.com")); k.f.write_text("{torto"); self.assertEqual(k.lugares(), [])


class Contas(unittest.TestCase):
    """A aba «Senhas» (Castro, 19/12/2026): várias contas, cada uma com o seu lugar e o seu login."""
    def setUp(self):
        self.k = cofre.Cofre(tempfile.mkdtemp())
        if not self.k.tem: self.skipTest("sem cofre neste sistema")

    def quem(self, lugar, login=""): c, q = self.k.escolher(lugar, login); return (c and c["login"], q)

    def test_o_lugar_que_ela_escreve(self):
        for t, e in (("gmail", ("google.com", True)), ("https://mail.google.com/mail/u/0", ("google.com", True)), ("Instagram", ("instagram.com", True)), ("admin.loja.com.br", ("admin.loja.com.br", False)), ("loja.com.br", ("loja.com.br", True)), ("meuapp.onrender.com", ("meuapp.onrender.com", False)),
                     ("hotmail.com", ("live.com", True)), ("WhatsApp", ("programa whatsapp", False)), ("programa whatsapp", ("programa whatsapp", False)), ("Photoshop.exe", ("programa photoshop", False)), ("", ("", False)), ("!!", ("", False))): self.assertEqual(cofre.lugar_de(t), e, t)

    def test_cada_conta_com_a_sua_senha(self):
        k = self.k; self.assertTrue(k.guardar("google.com", "a1", "ana@gmail.com", True)); k.guardar("google.com", "b1", "bia@gmail.com", True); k.guardar("banco.com", "c1", "123.456.789-09")
        self.assertEqual(self.quem("accounts.google.com"), (None, ["ana@gmail.com", "bia@gmail.com"]), "duas e nenhuma dita: pergunta"); self.assertEqual([self.quem("accounts.google.com", x)[0] for x in ("bia@gmail.com", "ANA@gmail.com", "ana", "zeca@gmail.com")], ["bia@gmail.com", "ana@gmail.com", "ana@gmail.com", None])
        self.assertEqual([self.quem("banco.com", x)[0] for x in ("", "12345678909", "99999999999")], ["123.456.789-09", "123.456.789-09", None]); self.assertEqual([self.quem(x)[0] for x in ("google.com.golpe.net", "naogoogle.com", "www.banco.com", "")], [None] * 4, "a de um lugar não vai para outro")
        self.assertEqual((k.abrir("google.com", "ana@gmail.com"), k.abrir("google.com", "bia@gmail.com")), ("a1", "b1")); k.guardar("google.com", "Canoa!47", "ana@gmail.com"); self.assertEqual((k.abrir("google.com", "ana@gmail.com"), len(k.contas()), k.contas()[1]["amplo"]), ("Canoa!47", 3, True))
        self.assertTrue(k.esquecer("google.com", "ana@gmail.com")); self.assertEqual([c["login"] for c in k.contas()], ["123.456.789-09", "bia@gmail.com"]); self.assertEqual([x for x in ("Canoa!47", "bia@gmail", "123.456") if x in k.f.read_text(encoding="utf-8")], [], "nem a senha nem o login ficam à vista no arquivo")

    def test_mudar_o_login_nao_perde_nem_duplica(self):
        k = self.k; k.guardar("x.com", "s1"); k.guardar("x.com", "s2", "ana"); self.assertEqual(len(k.contas()), 2, "login diferente é outra conta: a sem login não some"); k.guardar("x.com", "s1", "bia", no_lugar_de=""); self.assertEqual([(c["login"], k.abrir("x.com", c["login"])) for c in k.contas()], [("ana", "s2"), ("bia", "s1")]); k.guardar("x.com", "s3", "ana", no_lugar_de="bia"); self.assertEqual([(c["login"], k.abrir("x.com", "ana")) for c in k.contas()], [("ana", "s3")])

    @unittest.skipUnless(sys.platform == "win32", "o arquivo antigo do Windows")
    def test_o_arquivo_de_antes_continua_abrindo(self):
        import base64
        k = self.k; k.f.write_text(json.dumps({"mail.x.com": base64.b64encode(k._dpapi(b"velha", False)).decode()})); self.assertEqual((k.abrir("mail.x.com"), self.quem("mail.x.com", "ana@x.com")), ("velha", ("", []))); k.guardar("y.com", "n", "bia"); self.assertEqual((k.abrir("mail.x.com"), k.lugares()), ("velha", ["mail.x.com", "y.com"]))

    def test_casa_de_muitos_donos(self):
        """Ela escreve «github.io» ou «com.br», e a senha não vai para o site de um desconhecido (revisão de 19/12/2026)."""
        for t in ("github.io", "onrender.com", "wordpress.com", "blogspot.com", "myshopify.com", "vercel.app"): self.assertEqual(cofre.lugar_de(t), (t, False), t)
        for t in ("com.br", "gov.uk", "https://com.br/x"): self.assertEqual(cofre.lugar_de(t), ("", False), t)
        self.assertEqual([cofre.lugar_de(t) for t in ("gov.br", "linear.app", "programa canva")], [("acesso.gov.br", True), ("linear.app", True), ("programa canva", False)]); self.assertEqual(cofre.lugar_de("dev.to"), ("dev.to", True)); self.k.guardar("github.io", "x", "ana", True); self.assertEqual(self.quem("golpe.github.io", "ana"), (None, []), "nem a que já estava guardada como ampla")
        self.k.guardar("google.com", "g", "ana@gmail.com", True); self.assertEqual([self.quem(x)[0] for x in ("sites.google.com", "script.google.com", "docs.google.com", "google.com")], [None, None, None, "ana@gmail.com"], "ali qualquer pessoa publica uma página")
        n, a = cofre.lugar_de("office.com"); self.k.guardar(n, "m", "ana@empresa.com", a); self.assertEqual([self.quem(x)[0] for x in ("login.microsoftonline.com", "login.live.com", "onedrive.live.com")], ["ana@empresa.com"] * 2 + [None])

    def test_o_nome_que_ela_da_ao_site(self):
        r = cofre.reflexos; antes = r.SITES, r.CONHECIDOS; self.addCleanup(lambda: (setattr(r, "SITES", antes[0]), setattr(r, "CONHECIDOS", antes[1]))); r.meus_sites({}, {"loja da bia": "https://admin.bia.com/x"}); self.assertEqual(cofre.lugar_de("Loja da Bia"), ("admin.bia.com", False))

    def test_o_mesmo_login_guardado_falando_e_no_painel(self):
        k = self.k; k.guardar("accounts.google.com", "velha", "ana@gmail.com"); l = k._ler(); l[0]["desde"] -= 100; k._gravar(l); k.guardar("google.com", "nova", "Ana@gmail.com", True); c, q = k.escolher("accounts.google.com", "ana@gmail.com"); self.assertEqual((q, k.abrir(c["lugar"], c["login"])), ([], "nova"), "uma conta só, com a senha mais nova"); self.assertEqual(self.quem("accounts.google.com")[0], "Ana@gmail.com")

    def test_arquivo_que_nao_abriu_nao_apaga_as_outras(self):
        k = self.k; [k.guardar(f"s{i}.com", "x", f"l{i}") for i in range(3)]; antes, ler = k.f.read_bytes(), cofre.Path.read_text
        def ocupado(s, *a, **kw):
            if s.name == "senhas.json": raise PermissionError("em uso")
            return ler(s, *a, **kw)
        cofre.Path.read_text = ocupado
        try: self.assertFalse(k.guardar("novo.com", "y"), "não leu: não grava por cima")
        finally: cofre.Path.read_text = ler
        self.assertEqual(k.f.read_bytes(), antes); k.f.write_bytes(antes[:90]); self.assertTrue(k.guardar("novo.com", "y")); self.assertEqual([p.read_bytes() for p in k.f.parent.glob("senhas-estragado-*.json")], [antes[:90]], "o estragado fica ao lado")

    def test_ler_e_gravar_ao_mesmo_tempo(self):
        k = self.k; [k.guardar(f"s{i}.com", "x", f"l{i}") for i in range(5)]; fim, curtas = threading.Event(), []
        def le():
            while not fim.is_set(): len(k.contas()) < 5 and curtas.append(1)
        ts = [threading.Thread(target=le) for _ in range(3)]; [t.start() for t in ts]; r = [k.guardar("s1.com", f"v{n}", "l1") for n in range(60)]; fim.set(); [t.join() for t in ts]; self.assertEqual((r.count(False), curtas), (0, []))

    def test_a_versao_antiga_escreveu_no_arquivo_novo(self):
        k = self.k; k.guardar("a.com", "s", "l"); d = json.loads(k.f.read_text(encoding="utf-8")); d["b.com"] = d["contas"][0]["senha"]; k.f.write_text(json.dumps(d), encoding="utf-8"); k.guardar("c.com", "t"); self.assertEqual((k.lugares(), k.abrir("b.com")), (["a.com", "b.com", "c.com"], "s"))

    @unittest.skipUnless(sys.platform == "win32", "o login cifrado é do Windows")
    def test_login_que_o_windows_nao_abriu_nao_se_perde(self):
        k = self.k; k.guardar("a.com", "s", "ana"); k.guardar("b.com", "s", "bia"); antes = json.loads(k.f.read_text(encoding="utf-8"))["contas"][0]["login"]; abre = k._claro; k._claro = lambda t: "" if t == antes else abre(t); k.usou("b.com", "bia"); k._claro = abre; self.assertEqual([c["login"] for c in k.contas()], ["ana", "bia"])

    def test_no_mac(self):
        """Com o Chaves de mentira: letra com acento vai e volta, a de antes só some depois de gravada a nova, e nada passa pela linha de comando."""
        cofre_, k, plataforma = {}, self.k, sys.platform; k.tem = True; pedidos = []
        def chaves(*a, entra=None):
            pedidos.append(a)
            if a[0] == "-i":
                s, quem, v = [re.sub(r"\\(.)", r"\1", x) for x in re.findall(r'"((?:[^"\\]|\\.)*)"', entra)]; cofre_[s, quem] = v; return subprocess.CompletedProcess(a, 0, "", "")
            c = a[a.index("-s") + 1], a[a.index("-a") + 1]
            if c not in cofre_: return subprocess.CompletedProcess(a, 44, "", "")
            if a[0].startswith("delete"): del cofre_[c]; return subprocess.CompletedProcess(a, 0, "", "")
            v = cofre_[c]; return subprocess.CompletedProcess(a, 0, (v if re.fullmatch(r"[ -~]*", v) else v.encode().hex()) + "\n", "")      # o `security` devolve em hexadecimal o que não é ASCII
        k._chaves = chaves; sys.platform = "darwin"
        try:
            for v in ('ação "x" \\y', " com espaço ", "deadbeef", "b64:abc", "€uro"): self.assertTrue(k.guardar("x.com", v, "joão")); self.assertEqual(k.abrir("x.com", "joão"), v)
            self.assertFalse(k.guardar("x.com", "a\nb", "joão")); k.guardar("x.com", "s2", "bia", no_lugar_de="joão"); self.assertEqual(list(cofre_), [("Rasante x.com", "bia")]); self.assertNotIn("s2", str(pedidos))
            grava = k._gravar; k._gravar = lambda l: (_ for _ in ()).throw(OSError("disco cheio")); self.assertFalse(k.guardar("x.com", "s3", "eva", no_lugar_de="bia")); k._gravar = grava; self.assertEqual((k.abrir("x.com", "bia"), [c["login"] for c in k.contas()]), ("s2", ["bia"]), "não gravou: a de antes continua")
        finally: sys.platform = plataforma

    def test_a_linha_da_ia(self):
        self.assertEqual([ce.ler_linha("senha " + x).get("login") for x in ("(31) 99999-0000", "+55 31 99999-0000", "EMPRESA\\ana", "da conta da ana")], ["(31) 99999-0000", "+55 31 99999-0000", "EMPRESA\\ana", None])
        for l, e in (("senha", {"acao": "senha"}), ("senha ana@x.com", {"acao": "senha", "login": "ana@x.com"}), ("senha 123.456.789-09", {"acao": "senha", "login": "123.456.789-09"}), ("senha LOGIN", {"acao": "senha"}), ("senha da conta dela", {"acao": "senha"})): self.assertEqual(ce.linha(l) if hasattr(ce, "linha") else ce.ler_linha(l), e, l)


class ComSenha(tm.Tela):
    """Um site de e-mail com o campo de senha em foco."""
    frente, foco, escritas, teclas = "mail.exemplo.com", True, [], []
    def tecla(self, t, mandado=False): ComSenha.teclas.append((t, len(ComSenha.escritas)))
    def senha_em_foco(self): return ComSenha.foco
    def site_da_frente(self): return ComSenha.frente
    def digitar(self, t): ComSenha.escritas.append(t)


class NoMotor(tm.Motor):
    def setUp(self):
        super().setUp(); tm.telas_windows.TelaWindows = ComSenha; ComSenha.escritas, ComSenha.teclas, ComSenha.foco, ComSenha.frente = [], [], True, "mail.exemplo.com"; self.addCleanup(setattr, tm.mt.Motor, "RESPIRA", getattr(tm.mt.Motor, "RESPIRA", 0)); tm.mt.Motor.RESPIRA = .6; self.pasta = tempfile.mkdtemp(); self.ditos = []; antes = tm.Ia.decidir; self.addCleanup(setattr, tm.Ia, "decidir", antes)
        def decidir(s, foto, texto, **k): self.ditos.append(texto); return antes(s, foto, texto, **k)
        tm.Ia.decidir = decidir

    def entra(self, *depois, **k):
        tm.Ia.roteiro = [[{"acao": "senha"}], [{"acao": "pronto", "diz": "Entrei."}], *depois]; self.abre(pasta=self.pasta, diario=True, **k); self.manda(tipo="acao", acao="pedido:faz o login nessa página para mim")

    def fala(self, t): self.ate(lambda v: v["tipo"] == "responder" and "ela não vai para a IA" in v["texto"]); time.sleep(.1); self.manda(tipo="acao", acao="pedido:" + t)

    def voz(self, *falas, pausa=.25):
        self.ate(lambda v: v["tipo"] == "responder" and "ela não vai para a IA" in v["texto"]); time.sleep(.1)
        for t in falas: tm.Ouvido.ultimo.f.put(t); time.sleep(pausa)

    def vazou(self, *palavras):
        tudo = json.dumps(self.vistos, ensure_ascii=False) + " ".join(self.ditos) + "".join(p.read_text(encoding="utf-8", errors="replace") for p in Path(self.pasta).rglob("*") if p.is_file()); return [x for x in palavras if x in tudo]

    def test_soletrada_com_pausas_entra_inteira_e_nada_vaza(self):
        """O ouvido fecha a frase em 0,28 s de silêncio: o primeiro pedaço era digitado, e o resto virava pedido para a IA."""
        self.entra(); self.voz("M maiúsculo, a, t, e.", "u, s, arroba.", "7, 3, cinco."); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["Mateus@735"]); time.sleep(.3); self.assertEqual(self.vazou("maiúsculo", "arroba", "cinco"), []); self.assertEqual(len(self.ditos), 2)

    def test_a_dica_do_som_e_a_palavra_de_programa_nao_entram(self):
        self.entra(); self.voz("cavalo 9 (pelo som, lembra «Cancela»)"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["cavalo9"])
        self.m.segredo = True; self.assertEqual((self.m._certo("Cloud 9"), self.m._conhecidos("Mateus"), self.m._vale("Open the door")), ("Cloud 9", (), True)); self.m.segredo = False

    def test_sai_pela_voz(self):
        for f in ("não lembro", "cancela isso"):
            ComSenha.escritas = []; self.vistos.clear(); self.ditos.clear(); self.entra(); self.voz(f); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, [], f); self.assertIn("coloca a senha", self.ditos[1])
        ComSenha.escritas = []; self.vistos.clear(); self.entra(); self.voz("espera um pouco", "casa 9"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["casa9"])
        ComSenha.escritas = []; self.vistos.clear(); self.entra(); self.voz("Rasante, parar"); self.ate(lambda v: v["tipo"] == "fechar"); self.assertEqual(ComSenha.escritas, [])

    def test_a_rotina_da_agenda_nao_vira_senha(self):
        k = {"rotinas": "Resumo = lê os meus e-mails de hoje"}; self.entra(**k); self.voz(); self.manda(tipo="acao", acao="rotina:Resumo"); time.sleep(.9); self.assertEqual(ComSenha.escritas, []); self.voz("casa 9"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["casa9"])

    def test_a_mao_que_respondeu_nao_e_interrupcao(self):
        """No PC de verdade (19/12/2026): ela clicou no teclado da nossa caixa e digitou a senha. Isso contava como «pegou o controle», o campo ficava vazio e ele pedia a senha de novo."""
        class Viva(ComSenha):
            mexe_mais = 0
            def tecla(s, t, mandado=False):
                if s.mexeu is None and Viva.mexe_mais: Viva.mexe_mais -= 1; s.mexeu = time.perf_counter()      # mexeu bem na hora
                if s.mexeu is not None: raise tm.Pausa("pegou o mouse")
                super().tecla(t, mandado)
        tm.telas_windows.TelaWindows = Viva
        for n in (0, 1):
            ComSenha.escritas = []; self.vistos.clear(); Viva.mexe_mais = n; self.entra(); self.ate(lambda v: v["tipo"] == "responder" and "ela não vai para a IA" in v["texto"]); Viva.ultima.mexeu = time.perf_counter(); self.fala("MinhaSenha2!")
            self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["MinhaSenha2!"], n); self.assertEqual(sum(v["tipo"] == "responder" and "ela não vai para a IA" in v["texto"] for v in self.vistos), 1, n)

    def test_o_campo_demora_a_dizer_que_e_de_senha(self):
        """Logo depois do clique o navegador ainda responde com o campo de antes."""
        ComSenha.foco = False; self.entra(); time.sleep(.5); ComSenha.foco = True; self.fala("MinhaSenha2!"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["MinhaSenha2!"])

    def test_ele_espera_ela_acabar_de_digitar(self):
        """Ela abriu a caixa com ele trabalhando: um clique agora levaria o teclado dela, e o resto do pedido cairia no programa de trás."""
        class Viva(ComSenha):
            def clicar(s, x, y, v=1):
                if getattr(s.pessoa, "quando", None): raise tm.Pausa(s.pessoa.motivo)
                super().clicar(x, y, v)
            def retomar(s): s.pessoa.quando = None
        tm.telas_windows.TelaWindows = Viva; antes = tm.Ia.decidir
        def decidir(s, *a, **k): s is not None and not self.abriu and (self.manda(tipo="teclado", ligado=True), time.sleep(.2)); self.abriu = True; return antes(s, *a, **k)
        self.abriu = False; tm.Ia.decidir = decidir; tm.Ia.roteiro = [[{"acao": "clicar", "x": 30, "y": 40, "alvo": "Salvar"}], [{"acao": "clicar", "x": 30, "y": 40, "alvo": "Salvar"}], [{"acao": "pronto", "diz": "Fim."}]]; self.abre(pasta=self.pasta); self.manda(tipo="acao", acao="pedido:clica em salvar para mim")
        self.ate(lambda v: v["tipo"] == "estado" and v["estado"] == "pausado"); time.sleep(.8); self.assertEqual(Viva.ultima.feito, []); self.manda(tipo="teclado", ligado=False); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Fim."); self.assertEqual(len(Viva.ultima.feito), 1)

    def test_a_caixa_aberta_segura_a_espera_da_senha(self):
        """O tempo acabava com ela no meio da senha."""
        self.addCleanup(setattr, tm.mt.Motor, "ESPERA_SENHA", tm.mt.Motor.ESPERA_SENHA); tm.mt.Motor.ESPERA_SENHA = 1; self.entra(); self.ate(lambda v: v["tipo"] == "segredo" and v["sim"]); self.manda(tipo="teclado", ligado=True); time.sleep(1.8); self.assertEqual([v for v in self.vistos if v["tipo"] == "segredo" and not v["sim"]], []); tm.Ouvido.ultimo.f.put("esse maiúsculo"); time.sleep(1.4)
        self.assertEqual(([v for v in self.vistos if v["tipo"] == "segredo" and not v["sim"]], ComSenha.escritas), ([], []), "nem o tempo nem o que ela resmungou digitando fecham a senha"); self.manda(tipo="teclado", ligado=False); self.manda(tipo="acao", acao="pedido:MinhaSenha2!"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["MinhaSenha2!"])

    def test_a_senha_que_chega_atrasada_nao_vira_pedido(self):
        m = tm.mt.Motor; self.addCleanup(setattr, m, "ESPERA_SENHA", m.ESPERA_SENHA); self.addCleanup(setattr, m, "DIGITA_SENHA", m.DIGITA_SENHA); m.ESPERA_SENHA, m.DIGITA_SENHA = 1, (0, 0); self.entra([{"acao": "pronto", "diz": "O que é isso?"}]); self.ate(lambda v: v["tipo"] == "segredo" and v["sim"]); self.manda(tipo="teclado", ligado=True)
        self.ate(lambda v: v["tipo"] == "segredo" and not v["sim"]); self.manda(tipo="teclado", ligado=False); self.manda(tipo="acao", acao="pedido:Cavalo77"); self.ate(lambda v: v["tipo"] == "recado" and v["texto"] == "Acabou o tempo da senha"); time.sleep(1.5); self.assertEqual((self.vazou("Cavalo77"), ComSenha.escritas), ([], []))

    def test_a_nossa_caixa_tambem_e_campo_de_senha(self):
        """Num programa sem endereço para ler, o lugar dele e o da nossa janela são iguais: vazios."""
        ComSenha.frente = None; self.entra(); self.m.cfg["janela_pid"], self.m._minha_janela = 1, lambda: True; self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, []); self.assertIn("não há campo de senha", self.ditos[1])
        self.m._minha_janela = lambda: False; self.vistos.clear(); tm.Ia.roteiro = [[{"acao": "senha"}], [{"acao": "pronto", "diz": "De novo."}]]; self.manda(tipo="acao", acao="pedido:tenta entrar de novo nesse aí"); self.ate(lambda v: v["tipo"] == "responder" and "ela não vai para a IA" in v["texto"]); self.m._minha_janela = lambda: True
        tm.Ouvido.ultimo.f.put("casa 9"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "De novo.", 9); self.assertEqual(ComSenha.escritas, [])

    def test_mudou_de_ideia_na_hora_de_digitar(self):
        class Viva(ComSenha):
            foi = 0
            def tecla(s, t, mandado=False):
                if not Viva.foi: Viva.foi = 1; s.mexeu = time.perf_counter(); tm.Ouvido.ultimo.f.put("não é nessa conta, abre a outra primeiro"); raise tm.Pausa("pegou o mouse")
                super().tecla(t, mandado)
        tm.telas_windows.TelaWindows = Viva; self.entra(); self.fala("MinhaSenha2!"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei.", 9); self.assertEqual((ComSenha.escritas, Viva.foi), ([], 1)); self.assertIn("abre a outra primeiro", self.ditos[-1])

    def test_parado_com_a_caixa_aberta_nada_se_mexe(self):
        """Ela digita com ele parado, e alguém fala um pedido, outro programa manda um, ou a IA ia perguntar: tudo espera a caixa fechar."""
        tm.Ia.roteiro = [[{"acao": "clicar", "x": 9, "y": 40, "alvo": "Enviar"}], [{"acao": "clicar", "x": 9, "y": 40, "alvo": "Enviar"}], [{"acao": "pronto", "diz": "Fim."}]]; self.abre(pasta=self.pasta); self.manda(tipo="teclado", ligado=True); self.ate(lambda v: self.m.digitando); p = self.m.pedir_de_mcp("abre o relatório", "Teste"); time.sleep(.5); self.assertEqual(p.estado, "na fila")
        with self.m._fila_mcp: self.m.mandados.clear()
        tm.Ouvido.ultimo.f.put("vê essa conversa para mim"); self.ate(lambda v: v["tipo"] == "estado" and v["estado"] == "pausado"); time.sleep(.6); self.assertEqual(([v for v in self.vistos if v["tipo"] == "perguntar"], ComSenha.ultima.feito), ([], [])); self.manda(tipo="teclado", ligado=False); self.ate(lambda v: v["tipo"] == "perguntar")

    def test_a_conta_certa_entre_duas(self):
        """A IA sabe os logins e diz qual é; a senha ela não vê. Sem dizer, ouve quais há, e nada se digita."""
        c = cofre.Cofre(self.pasta); c.guardar("exemplo.com", "da-ana", "ana@x.com", True); c.guardar("exemplo.com", "da-bia", "bia@x.com", True)
        tm.Ia.roteiro = [[{"acao": "senha"}], [{"acao": "senha", "login": "bia@x.com"}], [{"acao": "pronto", "diz": "Entrei."}]]; self.abre(pasta=self.pasta, diario=True); self.manda(tipo="acao", acao="pedido:entra na conta da bia"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei.")
        self.assertEqual(ComSenha.escritas, ["da-bia"]); self.assertIn("exemplo.com: ana@x.com, bia@x.com", self.ditos[0]); self.assertIn("mais de uma conta", self.ditos[1]); self.assertEqual(self.vazou("da-ana", "da-bia"), []); self.assertGreater([x["usada"] for x in c.contas() if x["login"] == "bia@x.com"][0], 0)

    def test_so_conta_a_ia_o_que_o_pedido_precisa(self):
        c = cofre.Cofre(self.pasta); c.guardar("outro.com", "s", "ana@outro.com"); k = {"rotinas": ""}; tm.Ia.roteiro = [[{"acao": "pronto", "diz": "Um."}], [{"acao": "pronto", "diz": "Dois."}], [{"acao": "pronto", "diz": "Três."}]]; self.abre(pasta=self.pasta, **k)
        for t, d in (("qual é a cor do céu nessa foto", "Um."), ("entra no meu outro ponto com", "Dois.")): self.manda(tipo="acao", acao="pedido:" + t); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == d)
        self.assertEqual(["ana@outro.com" in x for x in self.ditos], [False, True]); self.m.cfg["contas_ia"] = False; self.assertEqual(self.m._contas("entra na minha conta"), "", "ela desligou no painel")

    def test_e_guarda_leva_o_login(self):
        tm.Ia.roteiro = [[{"acao": "senha", "login": "ana@x.com"}], [{"acao": "pronto", "diz": "Entrei."}]]; self.abre(pasta=self.pasta); self.manda(tipo="acao", acao="pedido:faz o login nessa página para mim"); self.fala("MinhaSenha2! e guarda"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); c = cofre.Cofre(self.pasta); self.assertEqual([(x["lugar"], x["login"]) for x in c.contas()], [("mail.exemplo.com", "ana@x.com")]); self.assertEqual(c.abrir("mail.exemplo.com", "ana@x.com"), "MinhaSenha2!")

    def cofre(self, faz, **k): self.vistos.clear(); self.manda(tipo="cofre", id=7, faz=faz, **k); return self.ate(lambda v: v["tipo"] == "cofre" and v.get("id") == 7)

    def test_a_aba_do_painel(self):
        self.abre(pasta=self.pasta); r = self.cofre("guardar", onde="gmail", login="ana@gmail.com", senha="a1"); self.assertEqual([(c["lugar"], c["login"]) for c in r["contas"]], [("google.com", "ana@gmail.com")]); self.assertEqual(r["lugar"], "google.com"); self.assertNotIn("a1", json.dumps(r["contas"])); self.assertNotIn("senha", r)
        r = self.cofre("guardar", onde="google.com", login="ana.nova@gmail.com", senha="", lugar="google.com", era="ana@gmail.com"); self.assertEqual([c["login"] for c in r["contas"]], ["ana.nova@gmail.com"]); self.assertEqual(cofre.Cofre(self.pasta).abrir("google.com", "ana.nova@gmail.com"), "a1", "mudou só o login: a senha fica")
        r = self.cofre("guardar", onde="loja.com", login="ana.nova@gmail.com", senha="", lugar="google.com", era="ana.nova@gmail.com"); self.assertEqual([c["lugar"] for c in r["contas"]], ["loja.com"], "mudou o site: não ficam duas")
        self.assertEqual(self.cofre("guardar", onde="", login="x", senha="y")["erro"], "Diga o site ou o programa."); self.assertEqual(self.cofre("guardar", onde="x.com", login="x", senha="")["erro"], "Falta a senha.")
        pede, antes = [], (tm.mt.confere.tem, tm.mt.confere.dono); self.addCleanup(lambda: (setattr(tm.mt.confere, "tem", antes[0]), setattr(tm.mt.confere, "dono", antes[1])))
        if sys.platform == "win32":
            tm.mt.confere.tem, tm.mt.confere.dono = lambda: True, lambda j, p, **k: pede.append(j) or len(pede) > 1
            r = self.cofre("ver", lugar="loja.com", login="ana.nova@gmail.com", janela=33); self.assertEqual((r.get("senha"), "não confirmou" in r["erro"]), (None, True), "o Windows não confirmou: não mostra"); r = self.cofre("ver", lugar="loja.com", login="ana.nova@gmail.com", janela=33); self.assertEqual((r["senha"], pede), ("a1", [33, 33]))
            self.cofre("ver", lugar="loja.com", login="ana.nova@gmail.com"); self.assertEqual(len(pede), 2, "confirmou há pouco: não pergunta de novo")
        self.cofre("guardar", onde="loja.com", login="bia", senha="b1"); self.assertIn("já tem uma conta", self.cofre("guardar", onde="loja.com", login="BIA", senha="", lugar="loja.com", era="ana.nova@gmail.com")["erro"]); self.assertEqual([cofre.Cofre(self.pasta).abrir("loja.com", x) for x in ("ana.nova@gmail.com", "bia")], ["a1", "b1"], "a senha da outra não se perde"); self.cofre("tirar", lugar="loja.com", login="bia")
        self.assertEqual(self.cofre("tirar", lugar="loja.com", login="ana.nova@gmail.com")["contas"], [])

    @unittest.skipUnless(sys.platform == "win32", "Windows Hello")
    def test_ocupado_nao_e_sem_cadastro(self):
        """Com a pergunta já na tela, o Windows responde «ocupado»: antes, o segundo toque no olhinho mostrava a senha sem confirmação."""
        k = tm.mt.confere; antes = k._espera, k.dono; self.addCleanup(lambda: (setattr(k, "_espera", antes[0]), setattr(k, "dono", antes[1]))); cofre.Cofre(self.pasta).guardar("loja.com", "s1", "ana"); self.abre(pasta=self.pasta); k.dono = lambda *a, **b: False
        for estado, mostra in ((0, False), (4, False), (None, False), (1, True), (2, True), (3, True)): k._espera = lambda op, prazo: estado; self.m._conferiu = 0; self.assertEqual("senha" in self.cofre("ver", lugar="loja.com", login="ana"), mostra, estado)
        ao_mesmo, agora = [], [0]; k._espera = lambda op, prazo: 0; self.m._conferiu = 0
        def dono(*a, **b): agora[0] += 1; ao_mesmo.append(agora[0]); time.sleep(.3); agora[0] -= 1; return True
        k.dono = dono; self.vistos.clear(); [self.manda(tipo="cofre", id=i, faz="ver", lugar="loja.com", login="ana") for i in (1, 2, 3)]; self.ate(lambda v: sum(x["tipo"] == "cofre" for x in self.vistos) >= 3); self.assertEqual(ao_mesmo, [1], "três toques, uma pergunta")

    def test_desligada_a_chave_o_login_nao_vai_para_a_ia(self):
        c = cofre.Cofre(self.pasta); c.guardar("exemplo.com", "da-ana", "ana@x.com", True); c.guardar("exemplo.com", "da-bia", "bia@x.com", True); tm.Ia.roteiro = [[{"acao": "senha"}], [{"acao": "senha", "login": "bia@x.com"}], [{"acao": "pronto", "diz": "Entrei."}]]; self.abre(pasta=self.pasta, contas_ia=False); self.manda(tipo="acao", acao="pedido:entra nessa conta aqui"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei.")
        self.assertEqual((ComSenha.escritas, [x for x in self.ditos if "@x.com" in x]), (["da-bia"], [])); self.assertIn("mais de uma conta", self.ditos[1])

    def test_a_lista_inteira_so_para_entrar(self):
        c = cofre.Cofre(self.pasta); c.guardar("banco.com", "b", "123.456.789-09", True); c.guardar("google.com", "g", "ana@gmail.com", True); self.abre(pasta=self.pasta)
        for t, tem in (("me conta uma piada", ""), ("entra no youtube e toca uma música", "google.com"), ("quanto deu a conta de luz", ""), ("procura acessórios de cozinha", ""), ("entra no meu Gmail", "google.com"), ("acessa o banco", "banco.com"), ("faz o login para mim", "banco.com google.com"), ("entra na minha conta", "banco.com google.com")):
            r = self.m._contas(t); self.assertEqual(" ".join(x for x in ("banco.com", "google.com") if x in r), tem, t)

    def test_a_aposta_continua_valendo_com_conta_guardada(self):
        """O texto da aposta e o do pedido têm de ser iguais: senão ela espera a IA do zero justamente na hora de entrar."""
        from rasante import voo
        v = voo.Voo.__new__(voo.Voo); v.cerebro = type("C", (), {"c": object()})(); v.de_outro, v.contas = False, lambda p: "Contas: ana.\n"; self.assertEqual([v._contas("x"), v._contas("x")], ["Contas: ana.\n"] * 2); v._mandou_contas = v._vai_contas; self.assertEqual(v._contas("x"), "")

    def test_copiar_e_mostrar_so_com_ela_pedindo(self):
        m = tm.mt.voo_.MOSTRA_SENHA; self.assertEqual([bool(m.search(tm.mt.travas.liso(t))) for t in ("Mostrar a senha de Google, ana@x.com", "Copiar a senha de Google, ana@x.com", "Copy password", "Esqueci a senha", "Tirar Google")], [True, True, True, False, False])

    def test_esquecer_nao_apaga_a_de_outro_lugar(self):
        c = cofre.Cofre(self.pasta); c.guardar("netflix.com", "n", "ana@gmail.com", True); c.guardar("banco.com", "b", "mariana@x.com", True); self.abre(pasta=self.pasta); [self.m._das_senhas(t) for t in ("esquece a senha do Gmail", "esquece a senha da Ria")]; self.assertEqual(len(c.contas()), 2, "o e-mail da Netflix é do Gmail, e a senha é da Netflix"); self.m._das_senhas("esquece a senha da mariana"); self.assertEqual([x["lugar"] for x in c.contas()], ["netflix.com"])

    def test_esquecer_com_duas_contas_pergunta_qual(self):
        c = cofre.Cofre(self.pasta); c.guardar("accounts.google.com", "1", "ana@gmail.com"); c.guardar("google.com", "2", "bia@gmail.com", True); self.abre(pasta=self.pasta)
        self.m._das_senhas("esquece a senha do Gmail"); self.assertEqual(len(c.contas()), 2); self.assertIn("mais de uma", self.ate(lambda v: v["tipo"] == "responder")["texto"]); self.m._das_senhas("esquece a senha da bia@gmail.com"); self.assertEqual([x["login"] for x in c.contas()], ["ana@gmail.com"]); self.m._das_senhas("esquece a senha do Gmail"); self.assertEqual(c.contas(), [])

    def test_entra_no_lugar_do_que_havia(self):
        """O navegador já preencheu, ou a errada ficou no campo: a nova não vai emendada."""
        self.entra(); self.fala("MinhaSenha2!"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual((ComSenha.escritas, ComSenha.teclas), (["MinhaSenha2!"], [("Ctrl+A", 0)]))

    def test_pedido_comum_com_senha_chega_a_ia(self):
        c = cofre.Cofre(self.pasta); tem = c.guardar("mail.exemplo.com", "x1"); self.abre(pasta=self.pasta); self.assertFalse(self.m._das_senhas("apaga a senha")); self.assertFalse(self.m._das_senhas("tira a senha do PDF")); self.assertTrue(self.m._das_senhas("esquece a senha")); self.assertEqual(c.lugares(), ["mail.exemplo.com"] if tem else [])

    def test_ela_fala_e_so_o_computador_sabe(self):
        self.entra(); self.fala("M maiúsculo, a, t, e, u, s, arroba, 2026"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["Mateus@2026"]); time.sleep(.2)
        tudo = json.dumps(self.vistos, ensure_ascii=False) + " ".join(self.ditos) + "".join(p.read_text(encoding="utf-8", errors="replace") for p in Path(self.pasta).rglob("*") if p.is_file())
        for x in ("Mateus@", "2026", "arroba", "maiúsculo"): self.assertNotIn(x, tudo.replace(time.strftime("%Y-"), ""), x)
        self.assertIn("preenchi o campo com a senha que ela disse", self.ditos[1])

    @unittest.skipUnless(sys.platform in ("win32", "darwin"), "sem cofre")
    def test_guardou_e_da_proxima_vez_nem_pergunta(self):
        self.entra([{"acao": "senha"}], [{"acao": "pronto", "diz": "De novo."}]); self.fala("cavalo 9 e guarda"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(cofre.Cofre(self.pasta).abrir("mail.exemplo.com"), "cavalo9"); n = len(self.vistos)
        self.manda(tipo="acao", acao="pedido:refaz o login aí para mim"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "De novo."); self.assertEqual(ComSenha.escritas, ["cavalo9", "cavalo9"]); self.assertFalse([v for v in self.vistos[n:] if v["tipo"] == "responder" and "Fale a senha" in v["texto"]])
        self.manda(tipo="acao", acao="pedido:quais senhas você guardou?"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Guardei senha de: mail.exemplo.com."); self.manda(tipo="acao", acao="pedido:esquece a senha do mail exemplo"); self.ate(lambda v: v["tipo"] == "responder" and "Esqueci" in v["texto"]); self.assertEqual(cofre.Cofre(self.pasta).lugares(), [])

    @unittest.skipUnless(sys.platform in ("win32", "darwin"), "sem cofre")
    def test_a_guardada_nao_serve_em_outro_site_nem_duas_vezes(self):
        cofre.Cofre(self.pasta).guardar("mail.exemplo.com", "certa1"); ComSenha.frente = "mail-exemplo.com"; self.entra([{"acao": "senha"}], [{"acao": "senha"}], [{"acao": "pronto", "diz": "Fim."}]); self.fala("nova 2"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["nova2"], "site de nome parecido: a guardada não vai")
        ComSenha.frente = "mail.exemplo.com"; self.vistos.clear(); self.manda(tipo="acao", acao="pedido:tenta no outro agora"); self.fala("outra 3"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Fim."); self.assertEqual(ComSenha.escritas, ["nova2", "certa1", "outra3"], "o campo voltou: a guardada não serviu, e ele pergunta")

    def test_desistiu_ou_a_janela_mudou(self):
        self.entra(); self.fala("deixa que eu digito"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, []); self.assertIn("ela não disse a senha", self.ditos[1]); self.assertFalse(self.m.segredo)
        ComSenha.foco = False; tm.Ia.roteiro = [[{"acao": "senha"}], [{"acao": "pronto", "diz": "Sem campo."}]]; self.manda(tipo="acao", acao="pedido:entra de novo nesse site aí"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Sem campo."); self.assertIn("não há campo de senha em foco", self.ditos[-1])

    def test_a_ia_que_tenta_digitar_a_senha_nao_digita(self):
        tm.Ia.roteiro = [[{"acao": "digitar", "texto": "123456"}], [{"acao": "pronto", "diz": "Entrei."}]]; self.abre(pasta=self.pasta); self.manda(tipo="acao", acao="pedido:faz o login nessa página para mim"); self.fala("certa 7"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["certa7"])


for n in [n for n in dir(tm.Motor) if n.startswith("test_")]:      # as provas do motor já rodam no arquivo delas
    setattr(NoMotor, n, None)


class Instrucoes(unittest.TestCase):
    def test_login_verificacao_e_codigo_sao_com_ele(self):
        from rasante import celular
        for s in (ce.SISTEMA, celular._instrucoes()):
            self.assertNotIn("Nunca digite senha", s); self.assertIn("não sou um robô", s); self.assertIn("Código de verificação", s); self.assertIn("\nsenha LOGIN\n", s); self.assertIn("nunca para criar contas em série", s)
        self.assertEqual([ce.ler_linha(x) for x in ("senha", "senha ", "Senha LOGIN")], [{"acao": "senha"}] * 3)



@unittest.skipUnless(sys.platform == "win32", "só no Windows")
class JanelaDoPin(unittest.TestCase):
    """A pergunta do Windows abria atrás do painel: quem tocava no olhinho não via nada (19/12/2026)."""
    def setUp(self):
        from rasante import confere, telas_windows as tw
        self.k, self.tw = confere, tw; guardado = confere._chama, confere._janela, tw.para_frente, tw.u32
        self.addCleanup(lambda: (setattr(confere, "_chama", guardado[0]), setattr(confere, "_janela", guardado[1]), setattr(tw, "para_frente", guardado[2]), setattr(tw, "u32", guardado[3])))

    def test_vem_para_a_frente_uma_vez_so(self):
        voltas, puxou, frente = [0], [], [7]
        def chama(obj, n, *a):
            if n == 7: voltas[0] += 1; a[0]._obj.value = 0 if voltas[0] < 9 else 1
            elif n == 8: a[0]._obj.value = 0
            return 0
        self.k._chama = chama; self.k._janela = lambda: 55 if voltas[0] >= 3 else 0; self.tw.u32 = type("U", (), {"GetForegroundWindow": lambda s: frente[0]})()
        def para_frente(h): puxou.append((voltas[0], h)); return len(puxou) > 1      # a primeira vez o Windows pode negar
        self.tw.para_frente = para_frente
        self.assertEqual(self.k._espera(1, 5, lambda: self.k._trazer(0)), 0); self.assertEqual(puxou, [(3, 55), (4, 55)], "insiste até vir, e depois não puxa de volta quem mudou de janela")

    def test_a_que_ja_esta_na_frente_e_a_velha_ficam_quietas(self):
        puxou = []; self.tw.para_frente = lambda h: puxou.append(h) or True; self.tw.u32 = type("U", (), {"GetForegroundWindow": lambda s: 55})()
        self.k._janela = lambda: 55; self.assertTrue(self.k._trazer(0)); self.k._janela = lambda: 44; self.assertFalse(self.k._trazer(44)); self.k._janela = lambda: 0; self.assertFalse(self.k._trazer(0)); self.assertEqual(puxou, [])

    def test_procura_de_verdade_sem_nenhuma_aberta(self):
        self.assertEqual(self.k._janela(), 0)


if __name__ == "__main__":
    unittest.main()
