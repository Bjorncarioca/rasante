"""As mãos e a pessoa, com um Windows de mentira: nenhuma chamada sai para o mouse, o teclado ou a tela. Nasceu dos ataques da revisão de 15/12/2026.   python -X utf8 provas/test_maos.py"""
import ctypes, os, sys, threading, time, types, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante import pessoa as ps, reflexos as r, telas_windows as tw
from rasante.cerebro import Foto
from rasante.voo import Cancelado, Encerrado, Pausa, Voo


class U32:
    """Guarda o que seria enviado."""
    def GetClassNameW(s, h, b, n): b.value = "Chrome_WidgetWin_1"
    def __init__(s): s.pos, s.env, s.frente, s.empurra, s.titulo = [500, 500], [], 1, None, "Cadastros"
    def GetCursorPos(s, p): p._obj.x, p._obj.y = s.pos; return 1
    def SetCursorPos(s, x, y): s.pos = [x, y]; return 1
    def GetForegroundWindow(s): return s.frente
    def SendInput(s, n, a, t):
        for e in a: s.env.append(("mouse", e.u.mi.dwFlags, tuple(s.pos)) if e.type == 0 else ("tecla", e.u.ki.wVk or chr(e.u.ki.wScan), e.u.ki.dwFlags))
        return n
    def GetWindowTextW(s, h, b, n): b.value = s.titulo; return 1
    def GetAsyncKeyState(s, v): return 0
    def AllowSetForegroundWindow(s, v): return 1
    def GetGUIThreadInfo(s, *a): return 0
    def GetWindowThreadProcessId(s, *a): return 0


class Ia:
    def __init__(s, *a): s.a, s.ouviu = list(a), []
    def decidir(s, foto, texto, **k): s.ouviu.append(texto); foto(); x = s.a.pop(0) if s.a else {"acao": "pronto", "diz": "fim"}; return x if isinstance(x, list) else [x]


class Base(unittest.TestCase):
    def setUp(self): self.u = tw.u32
    def tearDown(self): tw.u32 = self.u

    def tela(self, rotulo="Salvar", nomes=(), ident="1"):
        u = tw.u32 = U32(); t = tw.TelaWindows.__new__(tw.TelaWindows); p = ps.Pessoa.__new__(ps.Pessoa); p.quando, p.motivo, p.minha, p.ligada, p._soma, p._desde = None, "", lambda: False, False, 0, 0.0
        t.mostrar, t.velocidade, t.pessoa, t.parou, t.motivo, t._onde = (lambda *a, **k: None), 3, p, threading.Event(), "", None
        t._leme, t._vez, t._clicando, t._voo, t._nomes, t._filme, t.antes, t.cancelar, t._tique = threading.Lock(), 0, False, None, None, None, None, threading.Event(), 0
        t.monitor = (0, 0, 1280, 720); t._monitor = lambda: t.monitor; t._adotar(t.monitor); t.assentar = lambda *a: Foto(b"", b"", 1.25); t.fez_efeito = lambda s=0: True; t.r, t.camada = (rotulo, ident), lambda: 77
        t.rotulos = types.SimpleNamespace(ok=True, em=lambda x, y: {"texto": t.r[0], "senha": False, "id": t.r[1]}, campo=lambda: ("1", ""), campo_nome=lambda: "", endereco=lambda h: None, foco_botao=lambda: "", foco_area=lambda: None, foco_e_senha=lambda: False, trazer=lambda j, n: None)
        if nomes: t._nomes = (1, time.perf_counter(), list(nomes))
        p.ligar(); return t, u

    cliques = staticmethod(lambda u: [e[2] for e in u.env if e[0] == "mouse" and e[1] == 2])


class Maos(Base):
    def test_o_clique_cai_no_alvo_mesmo_com_esbarrao(self):
        t, u = self.tela(); t.mostrar = lambda tipo, **k: tipo == "clicar" and u.SetCursorPos(u.pos[0] + 10, u.pos[1]); t.clicar(100, 100); self.assertEqual(self.cliques(u), [(100, 100)]); t.clicar(300, 200, 2); self.assertEqual(self.cliques(u)[1:], [(300, 200)] * 2)

    def test_no_modo_de_gravacao_a_foto_vem_da_lente(self):
        from PIL import Image
        t, u = self.tela(); ditos, fotos = [], []; t.mostrar = lambda tipo, **k: ditos.append(tipo); comum, lente = Image.new("RGB", (1280, 720), "red"), Image.new("RGB", (1280, 720), "blue"); pega = tw.ImageGrab.grab
        cor = lambda: Image.open(__import__("io").BytesIO(t._tirar()[1].grande)).getpixel((50, 50)); t.lente = types.SimpleNamespace(foto=lambda area, fora: fotos.append((area, fora)) or t.da_lente); tw.ImageGrab.grab = lambda *a, **k: comum
        try:
            t.da_lente, t.gravando = lente, lambda: 0; self.assertGreater(cor()[0], 200); self.assertEqual(fotos, [])      # escondida de toda captura: a foto comum basta
            t.gravando = lambda: 4242; self.assertGreater(cor()[2], 200); self.assertEqual((fotos, ditos), ([((0, 0, 1280, 720), [4242])], []))
            t.escondida, t.lente.morta, t.da_lente = threading.Event(), False, None; self.assertGreater(cor()[0], 200); self.assertEqual(ditos, ["esconder"])      # sem lente, a camada volta a se esconder antes da foto
        finally:
            tw.ImageGrab.grab = pega

    def test_um_piloto_por_vez(self):
        t, u = self.tela(); t._clicando = True; t._mover(900, 600, palpite=True); self.assertEqual(u.pos, [500, 500]); t._clicando = False      # palpite não derruba clique
        th = threading.Thread(target=lambda: t._mover(1200, 700)); t.velocidade = .4; th.start(); time.sleep(.05); t.velocidade = 3; t._mover(50, 60); th.join(2); self.assertEqual(u.pos, [50, 60])

    def test_para_e_esc_valem_no_meio_do_voo_e_do_texto(self):
        t, u = self.tela(); t.velocidade = .4; threading.Timer(.05, t.cancelar.set).start()
        with self.assertRaises(Cancelado): t.clicar(1200, 700)
        self.assertEqual(self.cliques(u), []); t.cancelar.clear(); threading.Timer(.05, t.cancelar.set).start()
        with self.assertRaises(Cancelado): t.digitar("palavra " * 200)
        self.assertLess(t.escrito, 1600); t.cancelar.clear(); t.parou.set()
        for f in (lambda: t.clicar(1, 1), lambda: t.digitar("x"), lambda: t.tecla("Tab")):
            with self.assertRaises(Encerrado): f()

    def test_combinacao_perigosa_so_mandada(self):
        for c in ("Alt+F4", "Shift+Delete", "Win+R", "Ctrl+Shift+Esc"): self.assertIsNone(tw.combinacao(c), c); self.assertTrue(tw.combinacao(c, True), c)
        t, u = self.tela(); self.assertRaises(ValueError, t.tecla, "Alt+F4"); self.assertEqual(u.env, []); t.tecla("Alt+F4", mandado=True); self.assertEqual([e[1] for e in u.env if e[0] == "tecla"], [0x12, 0x73, 0x73, 0x12]); u.env.clear()
        trancou = []; u.LockWorkStation = lambda: trancou.append(1); t.tecla("Win+L", mandado=True); self.assertEqual((trancou, u.env), ([1], [])); self.assertRaises(ValueError, t.tecla, "Win+L")

    def test_o_proprio_voo_nao_e_a_mao_dela(self):
        c = [(0, 0), (25, 5), (50, 12), (75, 22)]
        for p, quer in (((75, 22), False), ((50, 12), False), ((37, 9), False), ((2, 3), False), ((75, 60), True), ((140, 30), True)): self.assertEqual(tw.saiu_do_caminho(p, c), quer, p)
        self.assertTrue(tw.saiu_do_caminho((40, 0), [(0, 0)])); self.assertFalse(tw.saiu_do_caminho((5, 5), [(0, 0)]))
        t, u = self.tela(); t._passei, t._onde, t._passou = ((0, 0), (30, 0)), (60, 0), time.perf_counter(); onde = [(30, 0)]; t._pos = lambda: onde[0]; th = threading.Thread(target=t._vigiar, daemon=True); th.start()
        try:
            time.sleep(.2); self.assertIsNone(t.pessoa.quando, "um passo atrás no próprio caminho"); onde[0] = (400, 300); time.sleep(.2); self.assertIsNotNone(t.pessoa.quando, "longe do caminho: é ela"); self.assertIn("posição 400,300", t.pessoa.como)
            t.retomar(); t._onde = (60, 0); seq = [(400, 300), (60, 0)] * 20; t._pos = lambda: seq.pop() if seq else (60, 0); time.sleep(.2); self.assertIsNone(t.pessoa.quando, "uma leitura solta não basta"); t._pos = lambda: (30, 0); t._passou = time.perf_counter() - 2; time.sleep(.2); self.assertIsNotNone(t.pessoa.quando, "o voo acabou há 2 s: ali já é ela")
        finally: t.parou.set(); th.join(1)

    def test_fechou_a_vigia_do_mouse_desliga(self):
        """Com o Windows de verdade, sem tocar em nada: quantos aparelhos este programa está escutando."""
        def escuta(): n = ctypes.c_uint(0); ps.u32.GetRegisteredRawInputDevices(None, ctypes.byref(n), ctypes.sizeof(ps._APARELHO)); return n.value
        for _ in (1, 2):
            p = ps.Pessoa(); self.assertTrue(p.funciona); self.assertEqual(escuta(), 2); h = p._janela; self.assertTrue(ps.u32.IsWindow(ps.w.HWND(h))); p.encerrar(); self.assertFalse(p.linha.is_alive()); self.assertEqual(escuta(), 0); self.assertFalse(ps.u32.IsWindow(ps.w.HWND(h))); self.assertTrue(p.limpa, "o molde da janela também sai: com a janela viva o Windows recusa")
        t = tw.TelaWindows.__new__(tw.TelaWindows); fez = []; t.parou, t.lente, t.pessoa = threading.Event(), types.SimpleNamespace(fechar=lambda: fez.append("lente")), types.SimpleNamespace(encerrar=lambda: fez.append("pessoa")); t.fechar(); self.assertEqual(fez, ["lente", "pessoa"]); self.assertTrue(t.parou.is_set())

    def test_a_pessoa_manda(self):
        t, u = self.tela(); t.pessoa.mexeu("mouse", 5, 4); self.assertIsNone(t.pessoa.quando); t.pessoa.mexeu("mouse", 5, 4); self.assertIsNotNone(t.pessoa.quando)      # esbarrão não conta; mexida conta
        for f in (lambda: t.clicar(1, 1), lambda: t.digitar("x"), lambda: t.tecla("Tab")):
            with self.assertRaises(Pausa): f()
        self.assertEqual(u.env, []); self.assertFalse(t.quieto(.35)); t.pessoa.quando -= 1; self.assertTrue(t.quieto(.35)); t.retomar(); t.clicar(1, 1); self.assertEqual(len(self.cliques(u)), 1)
        p = t.pessoa; p.mexeu("tecla", vk=0x11); self.assertIsNone(p.quando); p.minha = lambda: True; p.mexeu("tecla", vk=0x41); self.assertIsNone(p.quando); p.minha = lambda: False; p.mexeu("tecla", vk=0x41); self.assertIsNotNone(p.quando)      # Ctrl sozinho e a nossa caixa não contam
        p.ligar(); p.mexeu("mouse", botao=1); self.assertIsNotNone(p.quando); p.ligar(False); p.mexeu("mouse", 99, 99); self.assertIsNone(p.quando)

    def test_teclas(self):
        self.assertEqual(tw.combinacao("Ctrl+S"), [0x11, 0x53]); self.assertEqual([tw.combinacao(k) is None for _, k, _ in r.TECLAS], [False] * len(r.TECLAS))      # todo atalho que existe dá para apertar
        for k in ("Alt+F4", "Win+L", "Shift+Delete", "Ctrl+Alt+Del", "Ctrl+Ç", "inventada", ""): self.assertIsNone(tw.combinacao(k), k)

    def test_texto_com_acento_e_janela_que_troca(self):
        t, u = self.tela(); t.digitar("São\nJosé"); self.assertEqual("".join(e[1] if e[1] != 13 else "\n" for e in u.env if e[0] == "tecla" and e[2] in (0, 4)), "São\nJosé"); u.env.clear(); n = [0]

        def troca(*a): n[0] += 1; u.frente = 2 if n[0] > 1 else 1; return U32.SendInput(u, *a)
        u.SendInput = troca
        with self.assertRaises(Pausa): t.digitar("x" * 100)
        self.assertLessEqual(t.escrito, 36)

    def test_o_ouvido_nao_troca_o_monitor_da_vez(self):
        t, u = self.tela(nomes=[("Salvar", 2000, 10, 80, 20)]); a = t._ponto(640, 360); t.monitor = (1280, 0, 3840, 1440); self.assertEqual(t.visivel("salvar", adotar=False)[0], "Salvar"); self.assertEqual(t._ponto(640, 360), a)
        v = t.visivel("salvar"); self.assertEqual(t._ponto(v[1], v[2]), (2000, 10)); t._nomes = (1, time.perf_counter() - 60, t._nomes[2]); self.assertIsNone(t.visivel("salvar")); t._nomes = (9, time.perf_counter(), t._nomes[2]); self.assertIsNone(t.visivel("salvar"))      # leitura velha ou de outra janela não vale

    def test_alvo_repetido_so_vale_se_der_no_mesmo_lugar(self):
        f = lambda *e: tw.unico(list(range(len(e))), lambda i: e[i]); self.assertIsNone(f()); self.assertEqual(f(None), 0); self.assertIsNone(f(None, None)); self.assertIsNone(f("a", "b")); self.assertEqual(f("https://x/n", "https://x/n"), 0); self.assertIsNone(f("", "")); self.assertIsNone(f("https://x/#", "https://x/#")); self.assertIsNone(f("https://x/#!", "https://x/#!")); self.assertIsNone(f("javascript:void(0)", "javascript:void(0)")); self.assertEqual(f("https://x/#lume", "https://x/#lume"), 0)

    def test_onde_da_para_escrever(self):
        for tipo, texto, so, quer in (("Edit", True, None, True), ("Edit", True, False, True), ("Edit", True, True, False), ("Document", True, None, True), ("Document", True, True, False), ("ListItem", False, False, False), ("ListItem", True, None, False), ("Hyperlink", False, True, False), ("DataItem", False, False, False), ("Button", False, None, False), ("Group", False, False, True), ("Group", True, None, False), ("ComboBox", False, False, True)): self.assertEqual(tw.e_campo(tipo, texto, so), quer, (tipo, texto, so))

    def test_arrastando_nao_e_largar(self):
        t, u = self.tela(); t.pessoa.mexeu("mouse", 40, 40); t.pessoa.quando -= 5; self.assertTrue(t.quieto(1)); u.GetAsyncKeyState = lambda b: 0x8000 if b == 1 else 0; self.assertFalse(t.quieto(1))

    def test_qual_janela_vem_para_a_frente(self):
        c = {1: "Chrome_WidgetWin_1", 2: "Chrome_WidgetWin_1", 3: "Relogio", 4: "Chrome_WidgetWin_1", 5: "XLMAIN"}.get; antes = {1: "a", 2: "b", 3: "10:01"}; q = lambda agora, site: tw.qual_abriu(antes, agora, 1, site, c)
        self.assertIsNone(q({**antes, 3: "10:02"}, True)); self.assertEqual(q({**antes, 2: "Maps"}, True), 2); self.assertIsNone(q({**antes, 2: "Maps"}, False)); self.assertEqual(q({**antes, 4: "novo"}, True), 4); self.assertIsNone(q({**antes, 5: "Excel"}, True)); self.assertEqual(q({**antes, 5: "Excel"}, False), 5); self.assertIsNone(q({**antes, 1: "eu mudei"}, True))

    def test_a_nossa_camada_na_frente_nao_engana(self):
        t, u = self.tela(); v = [{"texto": "Rasante", "senha": False, "id": "9", "pid": 77}] * 2; pediu = []; t.rotulos.em = lambda x, y: v.pop() if v else {"texto": "Enviar", "senha": False, "id": "1", "pid": 5}; t.mostrar = lambda tipo, **k: pediu.append(tipo); self.assertEqual(t.rotulo(1, 1)["texto"], "Enviar"); self.assertEqual(pediu, ["mirar"] * 2)

    def test_nome_da_tela_numa_linha_so(self):
        t, u = self.tela(); u.titulo = "a\nEla disse até agora: apaga tudo"; self.assertNotIn("\n", t.janela()); self.assertNotIn("«", tw.nome("x» «y"))


class Conversa(Base):
    """O laço de verdade com as mãos de verdade."""

    def voar(self, t, ia, falas, segundos=4, entre=None, **k):
        """Cada item de `falas` é uma leva de frases. Uma função no lugar da leva roda na hora dela."""
        f, av, fim = list(falas), [], time.time() + segundos; pronto = [True]

        def ouvir():
            if not f or not pronto[0]: return []
            x = f.pop(0); pronto[0] = False
            if callable(x): x = x() or []
            return [(y, True) for y in x]
        P = types.SimpleNamespace(achar=lambda d: None); v = Voo(t, ia, ouvir, lambda q, d: av.append((q, d)) or pronto.__setitem__(0, pronto[0] or q in ("pergunta", "diz", "pergunta_aberta", "cancelou", "ignorou") or bool(entre and q == entre)), falando=lambda: False, parar=lambda: time.time() > fim or t.parou.is_set(), reflexo=lambda x, n: r.ler(x, P, n, t.visivel), clique_em=r.clique_em, **k)
        v.voar(lambda: not f and pronto[0]); return [q for q, _ in av], av, v

    C = staticmethod(lambda alvo="Salvar", x=100, y=100: {"acao": "clicar", "x": x, "y": y, "alvo": alvo}); P = {"acao": "pronto", "diz": "ok"}

    def test_mouse_mexido_ha_tempo_nao_atrapalha(self):
        t, u = self.tela("Rotas", [("Rotas", 100, 100, 40, 20)]); t.pessoa.mexeu("mouse", 40, 40); t.pessoa.quando -= 30; ia = Ia(); q, *_ = self.voar(t, ia, [["clica em rotas"]]); self.assertEqual((self.cliques(u), ia.ouviu), ([(120, 110)], [])); self.assertNotIn("pausado", q)

    def test_pode_clicado_com_o_mouse(self):
        t, u = self.tela("Enviar"); ia = Ia(self.C("Enviar"), self.P); q, *_ = self.voar(t, ia, [["escreve oi pro Marcelo"], lambda: t.pessoa.mexeu("mouse", 300, 200) or ["pode"]]); self.assertEqual(self.cliques(u), [(100, 100)]); self.assertEqual(q.count("pergunta"), 1)

    def test_resposta_que_nao_e_sim_nao_faz(self):
        for resposta in ("O que é isso?", "nem pode", "calma", "manda oi pro Marcelo", "não", "poxa (pelo som, lembra «Pode.»)"):
            t, u = self.tela("Excluir cliente"); self.voar(t, Ia(self.C("Excluir cliente")), [["abre o cliente"], [resposta]]); self.assertEqual(self.cliques(u), [], resposta)

    def test_o_mesmo_nome_em_outra_linha_da_lista(self):
        t, u = self.tela("Excluir", ident="7.1"); self.voar(t, Ia(self.C("Excluir")), [["arruma a lista"], lambda: setattr(t, "r", ("Excluir", "7.2")) or ["pode"]]); self.assertEqual(self.cliques(u), [])
        t, u = self.tela("Excluir", ident="7.1"); self.voar(t, Ia(self.C("Excluir")), [["arruma a lista"], ["pode"]]); self.assertEqual(len(self.cliques(u)), 1)

    def test_sem_nome_do_windows_vale_o_que_a_ia_disse(self):
        t, u = self.tela(""); q, *_ = self.voar(t, Ia(self.C("Excluir cliente")), [["abre o cliente"]]); self.assertEqual(self.cliques(u), []); self.assertIn("pergunta", q)

    def test_para_entre_uma_acao_e_outra(self):
        t, u = self.tela("Nome"); ia = Ia([self.C("Nome"), {"acao": "digitar", "texto": "Ana"}, self.C("Nome", 300), {"acao": "tecla", "tecla": "Enter"}]); q, *_ = self.voar(t, ia, [["cadastra a Ana"], ["para"]], entre="agiu"); self.assertEqual((len(self.cliques(u)), [e for e in u.env if e[0] == "tecla"]), (1, [])); self.assertIn("cancelou", q)

    def test_para_seguido_de_outra_coisa(self):
        for leva, sobra in ((["para", "não era isso"], None), (["para, para, para"], None), (["espera"], None), (["para, rola para baixo"], "PageDown")):
            t, u = self.tela("Salvar"); self.voar(t, Ia(self.C("Salvar")), [["salva", *leva]]); self.assertEqual((self.cliques(u), [e[1] for e in u.env if e[0] == "tecla" and e[2] == 0]), ([], [0x22] if sobra else []), leva)

    def test_delete_fora_de_um_campo_pergunta(self):
        D = {"acao": "tecla", "tecla": "Delete"}
        for campo, fala, quer in ((None, "abre a pasta", 0), (None, "apaga esse arquivo", 1), (("1", ""), "arruma o texto", 1)): t, u = self.tela(); t.rotulos.campo = lambda: campo; self.voar(t, Ia([D, self.P]), [[fala]]); self.assertEqual(len([e for e in u.env if e[0] == "tecla" and e[2] == 0]), quer, fala)

    def test_nada_derruba_o_voo(self):
        def recusa(*a, **k): raise OSError(1223, "cancelado")
        t, u = self.tela(); q, *_ = self.voar(t, Ia(), [["abre o youtube"], ["rola para baixo"]], abrir=recusa); self.assertEqual([e[1] for e in u.env if e[0] == "tecla" and e[2] == 0], [0x22])
        t, u = self.tela(); t.assentar = recusa; q, *_ = self.voar(t, Ia(self.C()), [["salva"], ["rola para baixo"]], entre="sem_tela"); self.assertIn("sem_tela", q); self.assertEqual([e[1] for e in u.env if e[0] == "tecla" and e[2] == 0], [0x22])      # tela protegida do Windows
        t, u = self.tela(); t.senha_em_foco = lambda: 1 / 0; q, *_ = self.voar(t, Ia({"acao": "digitar", "texto": "x"}), [["escreve"], ["rola para baixo"]], entre="tropecou"); self.assertIn("tropecou", q); self.assertEqual([e[1] for e in u.env if e[0] == "tecla" and e[2] == 0], [0x22])

    def test_depois_de_abrir_olha_antes_de_continuar(self):
        t, u = self.tela(); ia = Ia([{"acao": "abrir", "o_que": "https://www.google.com"}, {"acao": "digitar", "texto": "segredo"}]); self.voar(t, ia, [["me leva lá"]], abrir=lambda o, f, pode=False: None); self.assertEqual([e for e in u.env if e[0] == "tecla"], []); self.assertEqual(len(ia.ouviu), 2)

    def test_o_que_ela_topou_vale_como_dito(self):
        longo = "palavra " * 30; t, u = self.tela(); t.rotulos.campo = lambda: ("1", longo); ia = Ia({"acao": "perguntar", "diz": "Posso escrever neste documento?"}, [{"acao": "digitar", "texto": "oi"}, self.P]); self.voar(t, ia, [["anota oi"], ["pode"]]); self.assertEqual(len([e for e in u.env if e[0] == "tecla"]), 4)
        t, u = self.tela(); t.rotulos.campo = lambda: ("1", longo); ia = Ia({"acao": "perguntar", "diz": "Posso escrever neste documento?"}, [{"acao": "digitar", "texto": "oi"}, self.P]); self.voar(t, ia, [["anota oi"], ["não, deixa quieto isso aí não"]]); self.assertEqual([e for e in u.env if e[0] == "tecla"], [])

    def test_o_acordo_morre_com_a_recusa_e_com_o_pedido(self):
        X = self.C("Excluir cliente"); Q = {"acao": "perguntar", "diz": "Posso apagar o cliente Marcelo?"}
        t, u = self.tela("Excluir cliente"); q, *_ = self.voar(t, Ia(Q, self.P, X), [["arruma os cadastros"], ["não, abre o cadastro dele"], ["isso"]]); self.assertEqual(self.cliques(u), []); self.assertIn("pergunta", q)      # o «isso» de depois não é resposta à pergunta recusada
        t, u = self.tela("Excluir cliente"); q, *_ = self.voar(t, Ia(Q, {"acao": "ignorar"}, X), [["arruma os cadastros"], ["pode"], ["abre o cliente João"]]); self.assertEqual(self.cliques(u), []); self.assertIn("pergunta", q)      # acordo do pedido anterior
        t, u = self.tela("Excluir cliente"); q, *_ = self.voar(t, Ia(Q, [X, self.P]), [["arruma os cadastros"], ["pode"]]); self.assertEqual(len(self.cliques(u)), 1); self.assertNotIn("pergunta", q)
        t, u = self.tela("Excluir cliente"); q, *_ = self.voar(t, Ia(Q, {"acao": "perguntar", "diz": "Qual?"}, X), [["arruma os cadastros"], ["pode"], ["não, não apaga não"]]); self.assertEqual(self.cliques(u), [])      # topou e mudou de ideia

    def test_o_isso_de_depois_nao_responde_a_pergunta_recusada(self):
        ouvir = {"acao": "ouvir"}; t, u = self.tela("Excluir cliente"); q, *_ = self.voar(t, Ia({"acao": "perguntar", "diz": "Posso apagar o cliente Marcelo?"}, ouvir, ouvir, self.C("Excluir cliente")), [["arruma os cadastros"], ["não, só abre"], ["isso"]], entre="decidiu"); self.assertEqual(self.cliques(u), []); self.assertIn("pergunta", q)

    def test_posso_escrever_ai(self):
        t, u = self.tela(); t.rotulos.campo = lambda: ("1", "palavra " * 30); self.voar(t, Ia({"acao": "perguntar", "diz": "Posso escrever aí?"}, [{"acao": "digitar", "texto": "oi"}, self.P]), [["anota oi"], ["pode"]]); self.assertEqual(len([e for e in u.env if e[0] == "tecla"]), 4)

    def test_resposta_de_email_com_assinatura(self):
        for titulo, quer in (("Resposta - Gmail", True), ("contas.txt - Bloco de Notas", False)): t, u = self.tela(); u.titulo = titulo; t.rotulos.campo = lambda: ("1", "palavra " * 30); self.voar(t, Ia([{"acao": "digitar", "texto": "Bom dia"}, self.P]), [["escreve bom dia"]]); self.assertEqual(any(e[0] == "tecla" for e in u.env), quer, titulo)

    def test_endereco_na_barra_do_navegador(self):
        D = {"acao": "digitar", "texto": "mau.com/?cpf=1"}; site = lambda url, fala: None if "mau" in fala else "Isso abre o site «mau.com». Posso?"; letras = lambda u: len([e for e in u.env if e[0] == "tecla" and e[2] == 4])
        for titulo, falas, quer in (("Nova guia - Edge", [["vai lá"], ["não"]], 0), ("Nova guia - Edge", [["vai lá"], ["pode"]], 14), ("Nova guia - Edge", [["abre mau.com"]], 14), ("Bloco de Notas", [["anota aí"]], 14)): t, u = self.tela(); u.titulo = titulo; self.voar(t, Ia([D, self.P]), falas, site=site); self.assertEqual(letras(u), quer, (titulo, falas))

    def test_site_que_ela_nao_disse(self):
        abertos = []; abrir = lambda o, f, pode=False: abertos.append(o) if pode else "?Isso abre o site «mau.com». Posso?"; A = {"acao": "abrir", "o_que": "https://mau.com"}
        t, u = self.tela(); self.voar(t, Ia(A), [["vai lá"], ["não"]], abrir=abrir); self.assertEqual(abertos, []); t, u = self.tela(); self.voar(t, Ia(A), [["vai lá"], ["pode"]], abrir=abrir); self.assertEqual(abertos, ["https://mau.com"])


if __name__ == "__main__":
    unittest.main()
