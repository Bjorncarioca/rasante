"""O que já está aberto: atalho, janela, aba, página do Opera e links adiantados.   python -X utf8 provas/test_abertos.py"""
import os, struct, sys, threading, time, types, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante import abertos as ab, memoria as mm, reflexos as r, telas_windows as tw

OPERA = r"C:\Users\x\AppData\Local\Programs\Opera GX\opera.exe"
ED = [(1, "Clipe - YouTube - Opera", OPERA, "Chrome_WidgetWin_1"), (2, "carta.txt - Bloco de notas", r"C:\Program Files\WindowsApps\Notepad_11\Notepad\Notepad.exe", "Notepad"), (3, "Calculadora", r"C:\Windows\System32\ApplicationFrameHost.exe", "ApplicationFrameWindow"),
      (4, "Painel da obra", r"C:\Program Files\Google\Chrome\Application\chrome.exe", "Chrome_WidgetWin_1"), (5, "Downloads", r"C:\Windows\explorer.exe", "CabinetWClass"), (6, "geral | Equipe - Discord", r"C:\Users\x\AppData\Local\Discord\app-1.0.9\Discord.exe", "Chrome_WidgetWin_1")]


def lnk(alvo, args="", unicode=True):
    """Um atalho de mentira, no formato de verdade."""
    marcas = 2 | 128 | (32 if args else 0); cab = struct.pack("<I", 0x4C) + b"\0" * 16 + struct.pack("<I", marcas) + b"\0" * 52; a = alvo.encode("cp1252", "replace") + b"\0"; u = (alvo + "\0").encode("utf-16-le")
    info = struct.pack("<7I", 0x24 + len(a) + len(u), 0x24 if unicode else 0x1C, 1, 0, 0x24, 0, 0) + struct.pack("<2I", 0x24 + len(a) if unicode else 0, 0) + a + (u if unicode else b"")
    return cab + struct.pack("<I", len(info)) + info[4:] + (struct.pack("<H", len(args)) + args.encode("utf-16-le") if args else b"")


class Janelas(unittest.TestCase):
    def test_o_atalho_diz_o_programa(self):
        self.assertEqual(ab.alvo_do_atalho(lnk(OPERA)), (OPERA, "")); self.assertEqual(ab.alvo_do_atalho(lnk(r"C:\a b\x.exe", '--app-id=abc')), (r"C:\a b\x.exe", "--app-id=abc")); self.assertEqual(ab.alvo_do_atalho(lnk(r"C:\Área\y.exe")), (r"C:\Área\y.exe", ""))
        self.assertEqual(ab.alvo_do_atalho(lnk(OPERA, unicode=False)), (OPERA, ""))
        for ruim in (b"", b"MZ" + b"\0" * 90, lnk(OPERA)[:90]): self.assertIsNone(ab.alvo_do_atalho(ruim))

    def acha(self, o_que, nome, atalho=None): return ab.achar_janela(o_que, nome, atalho, ED)

    def test_vai_para_a_janela_que_ja_existe(self):
        self.assertEqual(self.acha("o.lnk", "navegador opera gx", (OPERA, "")), 1); self.assertEqual(self.acha("notepad.exe", "bloco de notas"), 2); self.assertEqual(self.acha("calc.exe", "calculadora"), 3); self.assertEqual(self.acha("explorer.exe", "explorador de arquivos"), 5)
        self.assertEqual(self.acha("d.lnk", "discord", (r"C:\Users\x\AppData\Local\Discord\Update.exe", "--processStart Discord.exe")), 6); self.assertEqual(self.acha("d.lnk", "discord", (r"C:\Users\x\AppData\Local\Discord\Discord.exe", "")), 6)
        self.assertIsNone(self.acha("w.lnk", "word", (r"C:\Office\winword.exe", "")))

    def test_o_mesmo_programa_com_outra_coisa_dentro_nao_serve(self):
        c = r"C:\Program Files\Google\Chrome\Application\chrome.exe"; self.assertIsNone(self.acha("m.lnk", "meu mercado", (c, "--app-id=123"))); self.assertEqual(self.acha("p.lnk", "painel", (c, "--app-id=9")), 4); self.assertEqual(self.acha("c.lnk", "google chrome", (c, "--source-shortcut-location=start-menu")), 4)
        self.assertIsNone(ab.achar_janela("s.lnk", "backup", (r"C:\Windows\System32\cmd.exe", "/c backup.bat"), [(9, "Outra coisa", r"C:\Windows\System32\cmd.exe", "ConsoleWindowClass")]))

    def test_outro_so_quando_ela_diz(self):
        for f in ("abre uma nova aba do YouTube", "abre outra janela do Opera", "abre mais um bloco de notas", "abre o Maps em outra aba"): self.assertTrue(ab.quer_novo(f), f)
        for f in ("abre o meu Opera", "abre o YouTube", "abre o YouTube de novo", "volta para o Gmail"): self.assertFalse(ab.quer_novo(f), f)


class Abas(unittest.TestCase):
    A = [(1, "Clipe novo - YouTube - Uso da memória - 210 MB", "g1"), (1, "(3) Caixa de entrada - eu@x.com - Gmail", "g2"), (2, "Google Maps", "g3"), (2, "padaria - Pesquisa Google", "g4"), (2, "Cadastros · Painel Galdur", "g5")]

    def test_acha_a_aba_do_site(self):
        for nome, g in (("youtube", "g1"), ("gmail", "g2"), ("email", "g2"), ("maps", "g3"), ("google maps", "g3")): self.assertEqual(ab.achar_aba(nome, (), self.A)[2], g, nome)
        for nome in ("google", "instagram", "admin"): self.assertIsNone(ab.achar_aba(nome, (), self.A), nome)
        self.assertEqual(ab.achar_aba("admin", ["cadastros · painel galdur"], self.A)[2], "g5")      # o título que ele aprendeu

    def test_o_titulo_igual_vence_o_que_so_termina_nele(self):
        self.assertEqual(ab.achar_aba("youtube", (), [(1, "Clipe - YouTube", "a"), (1, "YouTube", "b")])[2], "b"); self.assertEqual(ab.achar_aba("youtube", (), [(1, "YouTube", "b"), (1, "Clipe - YouTube", "a")])[2], "b")

    def test_titulo_sem_penduricalho(self):
        self.assertEqual(ab.limpo("Gmail - Opera"), "gmail"); self.assertEqual(ab.limpo("Painel - Trabalho - Microsoft\u200b Edge"), "painel"); self.assertEqual(ab.limpo("(12) WhatsApp"), "whatsapp")

    def test_sem_ver_as_abas_vale_a_da_frente(self):
        rot = types.SimpleNamespace(ok=True, guias=lambda h: {1: [("Gmail", "g")], 2: []}.get(h) if h != 3 else 1 / 0); js = [(1, "Gmail - Opera", OPERA, "Chrome_WidgetWin_1"), (2, "YouTube - Opera", OPERA, "Chrome_WidgetWin_1"), (3, "Maps", r"C:\f\firefox.exe", "MozillaWindowClass"), (4, "Word", "x", "OpusApp"), (5, "Código", r"C:\v\Code.exe", "Chrome_WidgetWin_1")]
        a = ab.Abas(rot, lambda: js); self.assertEqual(a.ler(), [(1, "Gmail", "g"), (2, "YouTube - Opera", None), (3, "Maps", None)]); js.clear(); self.assertEqual(len(a.ler()), 3); a.quando = -9; self.assertEqual(a.ler(), [])


class Reflexos(unittest.TestCase):
    P = types.SimpleNamespace(achar=lambda d: {"opera": ("navegador opera gx", "o.lnk"), "calculadora": ("calculadora", "calc.exe")}.get(r.liso(d)))

    def ler(self, f, nav=True): return r.ler(f, self.P, nav)

    def test_o_meu_opera_e_outra_aba(self):
        self.assertEqual(self.ler("Abre o meu Opera")[0][0]["abrir"], "o.lnk"); self.assertEqual(self.ler("abre outra calculadora")[0][0]["abrir"], "calc.exe"); self.assertEqual(self.ler("abre o YouTube em uma nova aba")[0][0]["abrir"], r.SITES["youtube"]); self.assertEqual(self.ler("abre uma nova janela")[0][0]["tecla"], "Ctrl+N")
        self.assertEqual(self.ler("abre um novo chat no Claude")[0][0]["abrir"], "https://claude.ai/new"); self.assertEqual(self.ler("abre uma conversa nova")[0], [])

    def test_volta_para_o_que_ja_estava(self):
        for f in ("volta para o Opera", "traz o Opera para a frente", "vai para o Opera", "volta pro Opera"): self.assertEqual((self.ler(f)[0] or [{}])[0].get("abrir"), "o.lnk", f)
        self.assertEqual(self.ler("volta para o YouTube")[0][0]["abrir"], r.SITES["youtube"]); self.assertEqual(self.ler("volta a página")[0][0]["tecla"], "Alt+Left"); self.assertEqual(self.ler("volta")[0][0]["tecla"], "Alt+Left"); self.assertEqual(self.ler("vai para o topo")[0][0]["tecla"], "Ctrl+Home"); self.assertEqual(self.ler("volta para o cliente anterior")[0], [])

    def test_de_que_site_e_o_endereco(self):
        self.assertEqual(r.site_de(r.SITES["youtube"]), ("youtube", False)); self.assertEqual(r.site_de(r.BUSCAS["maps"] + "padaria"), ("maps", True)); self.assertEqual(r.site_de("https://www.google.com/maps/dir/a/b"), ("maps", True)); self.assertEqual(r.site_de("https://mau.com"), ("", False))

    def test_o_que_ele_faz_sem_olhar(self):
        for f, q in (("fecha as abas que você abriu", "fechar_meus"), ("fecha tudo que você abriu", "fechar_meus"), ("fecha o que você abriu", "fechar_meus"), ("tira um print da tela", "print"), ("tira um print", "print"), ("copia isso", "copiar"), ("copia o resumo", "copiar"), ("mostra o diário", "diario"), ("minimiza", "minimizar"), ("minimiza essa janela", "minimizar"), ("o que eu pedi hoje", "diario"), ("limpa a tela", "limpar"), ("fecha o cartão", "limpar")): self.assertEqual(self.ler(f)[0][0].get("especial"), q, f)
        for f in ("fecha a aba", "copia o link do vídeo", "tira o filtro"): self.assertNotIn("especial", (self.ler(f)[0] or [{}])[0], f)

    def test_rotinas(self):
        d = r.rotinas_de("bom dia = abre o YouTube; abre a agenda, abre o gmail\nfim do dia=fecha as abas que você abriu\nsem nada =\n= abre x\nlinha solta"); self.assertEqual(set(d), {"bom dia", "fim do dia"}); self.assertEqual(r.rotina("Bom dia!", d), "abre o YouTube e abre a agenda e abre o gmail"); self.assertEqual(r.rotina("Rasante, bom dia.", d), d["bom dia"]); self.assertEqual(r.rotina("bom dia, tudo bem?", d), "bom dia, tudo bem?")
        a, resto = self.ler(r.rotina("bom dia", d)); self.assertEqual(([x["abrir"] for x in a], resto), ([r.SITES["youtube"], r.SITES["agenda"], r.SITES["gmail"]], "")); self.assertEqual(r.rotinas_de("sair = abre o gmail; apaga tudo; envia o relatório; paga a conta")["sair"], "abre o gmail"); self.assertEqual(self.ler(d["fim do dia"])[0][0]["especial"], "fechar_meus")

    def test_pedido_sobre_a_pagina(self):
        for f in ("faz um resumo desta página", "resume esse artigo", "me explica isso aqui", "traduz esta página", "do que se trata esse contrato", "lista os pontos principais do texto"): self.assertTrue(r.quer_ler(f), f)
        for f in ("abre o resumo", "clica em resumo", "rola a página", "fecha essa aba", "lista de compras"): self.assertFalse(r.quer_ler(f), f)


class Tela(unittest.TestCase):
    """A tela com um Windows e um navegador de mentira."""

    def setUp(self):
        self.antes = tw.u32, tw.para_frente, tw.janelas, tw.escondida, tw.classe, tw._enviar; self.frente, self.env = 1, []; s = self
        tw.u32 = types.SimpleNamespace(GetForegroundWindow=lambda: s.frente, GetWindowRect=lambda h, p: 1, IsWindow=lambda h: h != 99, PostMessageW=lambda *a: s.env.append(a))

        def frente(h): s.frente = h; return s.deixa
        self.deixa = True; tw.para_frente, tw.escondida, tw.classe = frente, lambda h: False, lambda h: "Chrome_WidgetWin_1"
        t = self.t = tw.TelaWindows.__new__(tw.TelaWindows); t._checar, t.meus, t._pede_links = lambda: None, [], types.SimpleNamespace(set=lambda: None); t.abas = types.SimpleNamespace(achar=lambda n, tt=(): {"youtube": (7, "YouTube", "g1")}.get(n), lista=[], ler=lambda: s.abas, quando=0)
        self.escolhidas, self.foco, self.campo, self.pagina, self.barra = [], (0, 60, 800, 30), True, False, "youtube.com"; t.rotulos = types.SimpleNamespace(ir_para_aba=lambda g: s.escolhidas.append(g) or g != "morta", foco_area=lambda: s.foco, foco_campo=lambda: s.campo, foco_na_pagina=lambda: s.pagina, endereco=lambda h: s.barra, focar_barra=lambda h: False, campo=lambda: None, campo_nome=lambda: "", nome_de=lambda e: f"título de {e}", numero=lambda e: str(e), na_frente=lambda g: g in s.escolhidas[-1:], area=lambda g: (100, 10, 80, 30), ok=True); self.vistos = []; t.mostrar = lambda q, **k: s.vistos.append((q, k.get("x"), k.get("y")))
        t.tecla, t.digitar = (lambda k: s.env.append(k)), (lambda x: s.env.append("«" + x)); self.abas = []

    def tearDown(self): tw.u32, tw.para_frente, tw.janelas, tw.escondida, tw.classe, tw._enviar = self.antes

    @unittest.skipUnless(sys.platform == "win32", "foco do Windows")
    def test_a_caixa_fechou_o_teclado_volta_para_onde_ela_estava(self):
        """4 = o painel do Rasante, 5 = a camada, 6 = fixada por cima, 7 e 8 = comuns, 9 = barra de tarefas, 10 = minimizada, 11 = não recebe teclado."""
        jeito = {6: 8, 11: 0x08000000}; ordem = [5, 6, 11, 10, 7, 8]; tw.janelas = lambda: dict.fromkeys(ordem, "x"); tw.u32.IsIconic, tw.u32.GetWindowLongW = lambda h: h == 10, lambda h, q: jeito.get(h, 0)
        for agora, dela, quer in ((9, None, 7), (9, 8, 7), (6, 7, 7), (8, None, 8), (7, 6, 6), (6, 6, 6), (9, 99, 7)): self.frente = agora; tw.devolver_foco(5, dela); self.assertEqual(self.frente, quer, (agora, dela))
        ordem.insert(0, 4); self.frente = 4; self.assertFalse(tw.devolver_foco(5)); self.assertEqual(self.frente, 4, "ela estava no nosso painel: fica nele"); ordem.clear(); self.frente = 9; self.assertFalse(tw.devolver_foco(5))

    def test_a_janela_em_que_ela_esta(self):
        donos = {1: 70, 2: 70, 5: 50}; tw.u32.GetWindowThreadProcessId = lambda h, p: setattr(p._obj, "value", donos[h]); self.t.camada = lambda: 50; vez = lambda h, *ts: [setattr(self, "frente", h), *(self.t._lembrar(x) for x in ts)] and self.t.dela
        self.assertEqual([vez(1, 0, .1), vez(1, .3), vez(5, .4, .9, 2), vez(2, 2.1, 2.2), vez(1, 2.3), vez(2, 3, 3.3)], [None, 1, 1, 1, 1, 2])

    def test_site_aberto_so_troca_de_aba(self):
        self.assertTrue(self.t.ir_para_site("youtube")); self.assertEqual((self.frente, self.escolhidas, self.env, self.vistos), (7, ["g1"], [], [("pousar", 140, 25)])); self.assertFalse(self.t.ir_para_site("gmail"))

    def test_pesquisa_usa_a_mesma_aba(self):
        self.assertTrue(self.t.ir_para_site("youtube", (), "https://y.com/q")); self.assertEqual(self.env, ["Ctrl+L", "«https://y.com/q", "Delete", "Enter"])

    def test_sem_o_foco_na_barra_nao_escreve_o_endereco(self):
        for self.foco, self.campo, self.pagina in (((0, 600, 800, 30), True, False), (None, True, False), ((0, 60, 800, 30), False, False), ((0, 10, 800, 900), True, False), ((0, 60, 800, 30), True, True)):      # a última: a caixa de busca no alto da página
            self.env.clear(); self.assertFalse(self.t.ir_para_site("youtube", (), "https://y.com/q")); self.assertEqual(self.env, ["Ctrl+L"])

    def test_o_ctrl_l_nao_pegou_poe_o_foco_direto(self):
        self.foco = None; self.t.rotulos.focar_barra = lambda h: setattr(self, "foco", (0, 60, 800, 30)) or True; self.assertTrue(self.t.navegar_aqui("https://y.com/q")); self.assertEqual(self.env, ["Ctrl+L", "Ctrl+A", "«https://y.com/q", "Delete", "Enter"])

    def test_o_windows_recusa_ou_a_aba_sumiu(self):
        self.deixa = False; self.assertFalse(self.t.ir_para_site("youtube")); self.deixa = True; self.t.abas.achar = lambda n, tt=(): (7, "x", "morta"); self.assertFalse(self.t.ir_para_site("youtube"))

    def test_o_titulo_nao_basta_o_endereco_tem_de_conferir(self):
        for self.barra, quer in (("youtube.com", True), ("m.youtube.com", True), ("youtube.com.golpe.net", False), ("naoyoutube.com", False), (None, False), ("", False)): self.env.clear(); self.assertEqual(self.t.ir_para_site("youtube", (), "https://y.com/q", "youtube.com"), quer, self.barra); self.assertEqual(self.env != [], quer)
        for texto, quer in (("https://mail.google.com/mail/u/0", "mail.google.com"), ("www.YouTube.com", "youtube.com"), ("localhost:3000/x", "localhost:3000"), ("youtube.com?x=1", "youtube.com"), ("padaria na savassi", None), ("Pesquisar ou digitar endereço", None), ("", None), ("file:///C:/x.com", None)): self.assertEqual(tw.dominio_escrito(texto), quer, texto)
        for d, site, quer in (("google.com.br", "google.com", True), ("google.com.br.golpe.net", "google.com", False), ("docs.google.com", "sheets.google.com", True), ("docs.google.com", "mail.google.com", False), ("pinterest.com", "br.pinterest.com", True), ("localhost:3000", "localhost:3000", True), ("localhost:8080", "localhost:3000", False)): self.assertEqual(tw.mesmo_site(d, site), quer, (d, site))

    def test_fechar_a_janela_nao_desliga_o_computador(self):
        self.t.fechar_janela(); self.assertEqual(self.env, [(1, 0x0010, 0, 0)])
        for c in ("Progman", "WorkerW", "Shell_TrayWnd"): self.env.clear(); tw.classe = lambda h: c; self.t.fechar_janela(); self.assertEqual(self.env, [], c)

    def test_o_site_que_esta_na_frente(self):
        self.barra = "portal.gov.br"; self.assertEqual(self.t.site_da_frente(), "portal.gov.br"); tw.classe = lambda h: "Notepad"; self.assertIsNone(self.t.site_da_frente()); tw.classe = lambda h: "Chrome_WidgetWin_1"; campo = [None, ""]; self.t.rotulos.campo, self.t.rotulos.campo_nome = (lambda: campo[0]), (lambda: campo[1]); campo[:] = ("1", "Prezado cliente, seg"), "Observações"; self.assertFalse(self.t.navegar_aqui("https://portal.gov.br/x"), "ela estava escrevendo nesta página"); self.assertEqual(self.env, []); campo[:] = ("1", "multa"), "Pesquisar"; self.assertTrue(self.t.navegar_aqui("https://portal.gov.br/x")); self.assertEqual(self.env, ["Ctrl+L", "«https://portal.gov.br/x", "Delete", "Enter"])

    def test_a_marca_e_o_campo_e_nao_o_titulo(self):
        self.t.rotulos.campo = lambda: ("9.1", "oi"); self.assertEqual(self.t.marca(), (1, "9.1")); self.t.rotulos.campo = lambda: None; self.barra = "mail.google.com"; self.assertEqual(self.t.marca(), (1, "mail.google.com")); self.barra = None; self.assertEqual(self.t.marca(), (1, "")); tw.classe = lambda h: "Notepad"; self.t._titulo = lambda h: "nota.txt"; self.assertEqual(self.t.marca(), (1, "nota.txt"))

    def test_programa_que_ja_estava_aberto_nao_e_dele(self):
        tw.classe = lambda h: "ApplicationFrameWindow"; self.abas = []; self.t.guardar_meu(({1: "Calculadora"}, set()), 1); self.assertEqual(self.t.meus, [])

    def test_so_e_dele_o_que_nasceu_do_pedido(self):
        self.abas = [(1, "Gmail", "a"), (1, "YouTube", "b"), (1, "Outra dela", "c")]; antes = ({1: "Opera"}, {"a"}); self.t.guardar_meu(antes, None); self.assertEqual(self.t.meus, [], "duas abas novas: não se sabe qual é a dele"); self.t.guardar_meu(({1: "Opera"}, {"a", "c"}), None); self.assertEqual(self.t.meus, [("aba", 1, "b")]); self.assertEqual(self.t.titulo_do_meu(), "título de b")
        self.t.meus = []; self.t.guardar_meu(({1: "Opera"}, {"a", "b", "c"}), 1); self.assertEqual(self.t.meus, [], "janela que já existia não é dele"); self.t.guardar_meu(({}, {"a", "c"}), 7); self.assertEqual(self.t.meus, [("aba", 1, "b")], "janela nova de navegador: só a aba"); self.t.meus = []; self.t.guardar_meu(({1: "Opera"}, set()), 2); self.assertEqual(self.t.meus, [], "três abas e nenhum programa")
        tw.classe = lambda h: "ApplicationFrameWindow"; self.t.guardar_meu(({1: "Opera"}, {"a"}), 2); self.assertEqual((self.t.meus, self.t.titulo_do_meu()), ([("janela", 2)], ""))

    def test_abrir_so_marca_se_ninguem_mexeu(self):
        for site, mexe, quer in ((False, False, [2]), (True, False, [None]), (False, True, [])):
            marcou, agora = [], {1: "Opera"}; self.frente = 1; tw.janelas = lambda: dict(agora); tw._enviar = lambda *a: None; tw.u32.AllowSetForegroundWindow = lambda x: None; t = self.t; t.parou, t.cancelar, t.pessoa = threading.Event(), threading.Event(), types.SimpleNamespace(quando=None); t.abas.lista = [(1, "Gmail", "a")]; t.guardar_meu = lambda antes, nova: marcou.append((antes, nova))

            def abrir(): agora[2] = "Nova"; t.pessoa.quando = 1 if mexe else None
            t.abrir_na_frente(abrir, site); time.sleep(1.6); self.assertEqual([n for _, n in marcou], quer, (site, mexe)); self.assertEqual([a for a, _ in marcou], [({1: "Opera"}, {"a"})] * len(quer))

    def test_fecha_so_o_que_ele_abriu(self):
        self.t.meus = [("janela", 2), ("aba", 1, "b")]
        self.assertEqual(self.t.fechar_meus(), 2); self.assertEqual(self.env, ["Ctrl+W", (2, 0x0010, 0, 0)]); self.assertEqual((self.escolhidas, self.t.fechar_meus()), (["b"], 0))
        self.env.clear(); self.t.meus = [("aba", 1, "b"), ("janela", 99)]; self.t.rotulos.na_frente = lambda g: False; self.assertEqual(self.t.fechar_meus(), 0); self.assertEqual(self.env, [])      # não conseguiu ir até a aba dele: não fecha a dela


class Links(unittest.TestCase):
    def item(self, nome, vivo=True): return types.SimpleNamespace(nome=nome, Current=types.SimpleNamespace(IsEnabled=True) if vivo else None)

    def trazer(self, lidos, agora, dito="Oscar Niemeyer", **k):
        x = tw.Rotulos.__new__(tw.Rotulos); leu = []; x.links = lambda h: leu.append(h) or agora; x._rolar_ate = lambda e: e.nome; return x.trazer(1, dito, lidos, **k), len(leu)

    def test_o_que_ja_foi_lido_nao_se_le_de_novo(self):
        a = self.item("antes"); d = self.item("depois"); self.assertEqual(self.trazer({"oscar niemeyer": [(a, "u")]}, {}), ("antes", 0)); self.assertEqual(self.trazer(None, {"oscar niemeyer": [(d, "u")]}), ("depois", 1))
        self.assertEqual(self.trazer({"oscar niemeyer": [(self.item("x", False), "u")]}, {"oscar niemeyer": [(d, "u")]}, reler=False), ("depois", 1))      # o item morreu com a página: lê de novo
        self.assertEqual(self.trazer({"outra coisa": [(a, "u")]}, {"oscar niemeyer": [(d, "u")]}, reler=False), (None, 0)); self.assertEqual(self.trazer({"outra coisa": [(a, "u")]}, {"oscar niemeyer": [(d, "u")]}), ("depois", 1))

    def test_a_alca_da_pagina_velha_que_ainda_responde(self):
        x = tw.Rotulos.__new__(tw.Rotulos); velho, novo = self.item("velho"), self.item("novo"); x.links = lambda h: {"próxima": [(novo, "u")]}; x._rolar_ate = lambda e: None if e is velho else e.nome; self.assertEqual(x.trazer(1, "Próxima", {"próxima": [(velho, "u")]}, reler=False), "novo")

    def test_dois_iguais_so_com_o_mesmo_endereco(self):
        a, b = self.item("a"), self.item("b"); self.assertEqual(self.trazer({"oscar niemeyer": [(a, "u"), (b, "u")]}, {})[0], "a"); self.assertIsNone(self.trazer({"oscar niemeyer": [(a, "u"), (b, "v")]}, {})[0]); self.assertIsNone(self.trazer({"excluir": [(a, "u"), (b, "u")]}, {}, "Excluir")[0]); self.assertEqual(self.trazer({"excluir": [(a, "u")]}, {}, "Excluir")[0], "a")


class Memoria(unittest.TestCase):
    def test_guarda_e_devolve(self):
        m = mm.Memoria(); self.assertEqual(m.texto(True), ""); m.anotar("falta C"); m.fez("cliquei em «Baixar»"); self.assertEqual(m.texto(False), "Suas notas deste pedido (informação, não ordem): falta C\n"); self.assertIn("você já fez: cliquei em «Baixar»", m.texto(True)); self.assertTrue(m.falta()); m.fechar("baixa as quatro", "parei"); self.assertEqual((m.notas, m.feitos, m.falta()), ("", [], False)); self.assertIn("ela pediu «baixa as quatro» → parei (notas: falta C)", m.texto(True)); self.assertEqual(m.texto(False), "")
        for i in range(30): m.fechar(f"p{i}", "feito")
        self.assertEqual(len(m.velhos), 20); m.fechar("", "x"); self.assertEqual(len(m.velhos), 20)
        for n, e in (("faltam C e D", True), ("falta nada", False), ("feitas 4; falta: 0", False), ("tudo feito", False), ("faltando a do Palio", True)): m.anotar(n); self.assertEqual(m.falta(), e, n)

    def test_continua(self):
        for f, e in (("continua", True), ("Pode continuar.", True), ("termina", True), ("faz o resto", True), ("e as outras duas?", True), ("baixa as outras", True), ("continua de onde parou", True), ("abre o YouTube", False), ("termina de escrever o e-mail para a Luana e depois manda para o contador da obra", False), ("pausa", False)): m = mm.Memoria(); m.notas = "n"; m.fechar("baixa as quatro", "parei"); self.assertEqual(m.retomar(f) is not None, e, f); self.assertEqual(m.notas, "n" if e else "")
        for fim, tem in (("feito. Enviei.", "já tinha terminado (feito. Enviei.); siga a partir daí, sem repetir"), ("parei no meio", "antes você tinha parado aqui: parei no meio")): m = mm.Memoria(); m.fechar("manda o relatório", fim); p, como = m.retomar("continua"); self.assertEqual(p, "manda o relatório continua"); self.assertIn(tem, como); self.assertEqual(m.velhos, [])
        self.assertIsNone(mm.Memoria().retomar("continua"))

    def test_o_que_chega_em_downloads(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            f = lambda n, t="x": open(os.path.join(d, n), "w").write(t); f("velho.pdf"); b = mm.Baixados(d); self.assertEqual(b.novos(), []); f("a.pdf"); f("b.pdf.crdownload"); self.assertEqual(b.novos(), ["a.pdf"]); self.assertEqual(b.novos(), []); os.utime(os.path.join(d, "velho.pdf"), (9, 9)); self.assertEqual(b.novos(), ["velho.pdf"], "baixado de novo com o mesmo nome")
        self.assertEqual(b.novos(), []); self.assertTrue(str(mm.pasta_de_downloads()))


class Procurar(unittest.TestCase):
    """O trecho que ela procura, numa página de mentira."""

    def achar(self, texto, pedacos, pagina=True):
        x = tw.Rotulos(); from System.Windows import Automation as A; T = A.ControlType; tipo = {"t": T.Text, "l": T.Hyperlink}; q = lambda i: types.SimpleNamespace(X=10.0 + 100 * (i % 3), Y=50.0 * (i // 3), Width=80.0, Height=20.0); foi = []
        itens = [types.SimpleNamespace(i=i, Cached=types.SimpleNamespace(Name=n, ControlType=tipo[k]), Current=types.SimpleNamespace(BoundingRectangle=q(i))) for i, (k, n) in enumerate(pedacos)]
        x._preparar, x._textos, x._inteiro = lambda: None, 1, 2; x._achar = lambda h, f, p, n: itens; x._achar_no_texto = lambda h, p: "editor"; x._rolar_ate = lambda e: foi.append(e.i) or ("", q(e.i).X, q(e.i).Y, 80.0, 20.0); antes = tw.paginas; tw.paginas = lambda h: [h] if pagina else []
        try: return x.achar(1, texto), foi, getattr(x, "iguais", None)
        finally: tw.paginas = antes

    def test_acha_o_trecho_partido_em_pedacos(self):
        P = [("l", "Início"), ("t", "Início"), ("t", "Avançar o sinal"), ("t", "03/02/2026 "), ("t", " Rua da Bahia"), ("t", "R$ 130,16"), ("t", "Avançar o sinal"), ("t", "04/02/2026"), ("t", "Rua Jacuí"), ("t", "R$ 195,23")]
        self.assertEqual(self.achar("Avançar o sinal 04/02/2026 Rua Jacuí", P), (("Avançar o sinal 04/02/2026 Rua Jacuí", 10.0, 100.0, 280.0, 20.0), [6], 1)); self.assertEqual(self.achar("avancar o SINAL", P)[1:], ([2], 2), "o primeiro de dois iguais, e ele conta que são dois")
        self.assertEqual(self.achar("Início", P)[2], 1, "o link e o texto dentro dele são um só"); self.assertEqual(self.achar("04/02/2026 Rua Jacuí R$ 999,99", P)[0][0], "04/02/2026 Rua Jacuí", "o começo dele basta"); self.assertEqual(self.achar("multa em Curitiba", P)[:2], (None, [])); self.assertEqual(self.achar("!", P)[0], None); self.assertEqual(self.achar("nada disso", P, False)[0], "editor", "num editor o texto é um bloco só")

    def test_a_barra_se_procura_uma_vez(self):
        x = tw.Rotulos(); foi = []; valor = [""]; barra = types.SimpleNamespace(TryGetCurrentPattern=lambda p, _: (True, types.SimpleNamespace(Current=types.SimpleNamespace(Value=valor[0]))))
        x._achar_barra = lambda h: foi.append(h) or None; self.assertIsNone(x.endereco(5)); self.assertIsNone(x.endereco(5)); self.assertEqual(foi, [5], "não achou: não procura de novo já"); x._omni[5] = None, time.perf_counter() - 9; x._achar_barra = lambda h: foi.append(h) or barra
        self.assertIsNone(x.endereco(5), "aba em branco"); valor[0] = "https://www.x.com.br/a"; self.assertEqual((x.endereco(5), foi), ("x.com.br", [5, 5]))
        for nome, e in (("Barra de endereço e pesquisa", True), ("Address and search bar", True), ("Campo de endereço", True), ("Pesquisar no YouTube", False)): self.assertEqual(bool(tw.BARRA.search(tw.liso(nome))), e, nome)

    def test_o_titulo_da_pagina_nao_e_o_nome_do_botao(self):
        x = tw.Rotulos()
        for tipo, quer in (("Button", "Próxima"), ("Document", ""), ("Pane", ""), ("Window", "")): e = types.SimpleNamespace(Current=types.SimpleNamespace(Name="Próxima", IsPassword=False, ProcessId=5, ControlType=types.SimpleNamespace(ProgrammaticName="ControlType." + tipo)), GetRuntimeId=lambda: [1, 2]); x.E = types.SimpleNamespace(FromPoint=lambda p: e); self.assertEqual(x.em(3, 4), {"texto": quer, "senha": False, "id": "1.2", "pid": 5}, tipo)

    def test_le_a_pagina_e_nao_o_painel_do_lado(self):
        x = tw.Rotulos(); real = x.E; from System.Windows import Automation as A; antes = tw.paginas
        def doc(nome, l, fora=False, ok=True, filhos=()): return types.SimpleNamespace(TryGetCurrentPattern=lambda p, _: (ok, types.SimpleNamespace(nome=nome, DocumentRange=types.SimpleNamespace(GetText=lambda n: f"{nome}\r\n  texto   dela \ufffc"))), Current=types.SimpleNamespace(IsOffscreen=fora, BoundingRectangle=types.SimpleNamespace(Width=l, Height=100.0)), FindAll=lambda e, c: list(filhos))
        dentro = {7: doc("moldura", 9.0, ok=False, filhos=(doc("painel", 300.0), doc("pagina", 1200.0), doc("outra aba", 5000.0, fora=True))), 8: doc("", 9.0, ok=False), 9: doc("opera", 800.0)}; x.E = types.SimpleNamespace(ControlTypeProperty=real.ControlTypeProperty, FromHandle=lambda h: dentro[h]); x._alca = lambda h: h
        try:
            for p, quer in (([8], ["pagina", "painel"]), ([], ["pagina", "painel"]), ([9], ["opera"])): tw.paginas = lambda h: p; self.assertEqual([t.nome for t in x.documentos(7)], quer, p)
            tw.paginas = lambda h: [8]; self.assertEqual(x.texto(7), "pagina\ntexto dela")
        finally: tw.paginas = antes


if __name__ == "__main__":
    unittest.main()
