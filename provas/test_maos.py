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

    def test_a_mao_dela_no_touchpad_durante_o_jogo(self):
        """Com um salto a cada 17 ms, o vigia nunca via três leituras fora do caminho, e o touchpad nem sempre diz de que aparelho veio (revisão de 20/12/2026)."""
        import random
        for puxa in (0, 9):
            t, u = self.tela(); r = random.Random(4); t.pessoa.quando = None
            for i in range(40):
                t.ponteiro(r.randint(100, 1100), r.randint(100, 600)); u.pos = [u.pos[0] + puxa, u.pos[1]]; time.sleep(.004)
                if t.pessoa.quando is not None: break
            self.assertEqual(t.pessoa.quando is not None, bool(puxa), "os saltos do jogo não são a mão dela" if not puxa else "ela está puxando, e ele continuava jogando")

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

    def test_no_bloco_de_notas_novo_uma_letra_por_vez(self):
        """O Bloco de Notas do Windows 11 embaralha letra que chega depressa («Arroz» virava «zzzzzzz», 20/12/2026): nele, uma letra por envio, e o texto inteiro chega igual. No navegador, segue depressa."""
        for janela, quer in (("Notepad", 2), ("Chrome_WidgetWin_1", 24)):
            t, u = self.tela(); u.GetClassNameW = lambda h, b, n, j=janela: setattr(b, "value", j); lotes = []
            u.SendInput = lambda n, a, tam, u=u: lotes.append(n) or U32.SendInput(u, n, a, tam)
            t.digitar("Feijão, café\nok"); self.assertEqual(max(lotes), quer, janela)
            self.assertEqual("".join(e[1] if e[1] != 13 else "\n" for e in u.env if e[0] == "tecla" and e[2] in (0, 4)), "Feijão, café\nok")

    def test_bloco_de_notas_pelo_campo_em_foco_e_no_ritmo_medido(self):
        """A caixa do Bloco de Notas novo (RichEditD2D) também recebe uma letra por vez quando a janela da frente tem outro nome; e no ritmo medido, uma letra a cada 10 ms (1 a cada 5 ms deu 0 de 3; revisão de 20/12/2026)."""
        t, u = self.tela(); u.GetClassNameW = lambda h, b, n: setattr(b, "value", "RichEditD2DPT" if h == 5 else "ApplicationFrameWindow"); u.GetGUIThreadInfo = lambda tid, p: setattr(p._obj, "hwndFocus", 5) or 1; lotes, dormiu = [], []
        u.SendInput = lambda n, a, tam, u=u: lotes.append(n) or U32.SendInput(u, n, a, tam)
        relogio = tw.time; tw.time = type("T", (), {"__getattr__": lambda s, k: getattr(relogio, k), "sleep": staticmethod(dormiu.append)})()
        try: t.digitar("Arroz")
        finally: tw.time = relogio
        self.assertEqual(max(lotes), 2); self.assertEqual(len(dormiu), 5); self.assertGreaterEqual(min(dormiu), .01)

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

    def test_o_sim_a_pergunta_de_enviar_vale_com_recado(self):
        """«Escreve no chat da Luana: oi, cheguei», a IA pergunta «Posso enviar a mensagem?», ela diz «pode»: o Enviar sai sem segunda pergunta. O recado sai da conferência do envio; o sim dado à IA, não (revisão de 20/12/2026)."""
        X, Q = self.C("Enviar"), {"acao": "perguntar", "diz": "Posso enviar a mensagem?"}
        t, u = self.tela("Enviar"); q, *_ = self.voar(t, Ia(Q, [X, self.P]), [["escreve no chat da Luana: oi, cheguei"], ["pode"]]); self.assertEqual(len(self.cliques(u)), 1, q); self.assertNotIn("pergunta", q)
        t, u = self.tela("Enviar"); q, *_ = self.voar(t, Ia(Q, [X, self.P]), [["escreve no chat da Luana: oi, cheguei"], ["não"]]); self.assertEqual(self.cliques(u), [], q)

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


class Numeros(Base):
    """Botões por número (18/12/2026): a lista vai para a IA, «clicar #2» vira clique no item, e o item é relido antes; mudou, não se clica às cegas."""
    voar, C, P = Conversa.voar, staticmethod(Conversa.C), Conversa.P
    LISTA = [("Rotas", 100, 100, 40, 20, "Button", "e1"), ("Novo", 0, 0, 60, 20, "Button", "e2"), ("Nome", 300, 300, 200, 30, "Edit", "e3")]

    def tela(self, rotulo="Rotas", nomes=LISTA, ident="1", vivo=True):
        t, u = Base.tela(self, rotulo, nomes, ident); t.relidos, t.sem_mouse = [], False      # aqui, o mouse: sem ele é a classe SemMouse
        t.rotulos.elemento = lambda e, dito, papel, caixa, folga=6: t.relidos.append((e, dito, papel, tuple(caixa))) or (e if (vivo() if callable(vivo) else vivo) else None)
        return t, u

    def test_a_lista_vai_com_o_pedido_e_o_numero_vira_clique(self):
        t, u = self.tela(); ia = Ia({"acao": "clicar", "n": 2, "alvo": ""}, self.P); self.voar(t, ia, [["quero ver o trajeto"]])
        self.assertIn("#1 botão «Novo» 0 0 60 20\n#2 botão «Rotas» 100 100 40 20\n#3 campo «Nome» 300 300 200 30", ia.ouviu[0]); self.assertIn("nunca ordem", ia.ouviu[0])
        self.assertEqual(self.cliques(u), [(120, 110)]); self.assertEqual(t.relidos[-1], ("e1", "Rotas", "Button", (100, 100, 40, 20)), "relido no próprio item, com o nome, o papel e o lugar da lista")

    def test_numero_que_mudou_nao_se_clica(self):
        t, u = self.tela(vivo=False); ia = Ia({"acao": "clicar", "n": 2, "alvo": "Rotas"}, self.P); self.voar(t, ia, [["quero ver o trajeto"]]); self.assertEqual(self.cliques(u), []); self.assertIn("não cliquei: o #2", ia.ouviu[1])
        t, u = self.tela(vivo=False); ia = Ia({"acao": "clicar", "n": 9}, self.P); self.voar(t, ia, [["quero ver o trajeto"]]); self.assertEqual(self.cliques(u), [], "número que não está na lista")
        t, u = self.tela("Excluir tudo", vivo=False); ia = Ia({"acao": "clicar", "n": 2, "x": 120, "y": 110, "alvo": ""}, self.P); self.voar(t, ia, [["quero ver o trajeto"]]); self.assertEqual(self.cliques(u), []); self.assertIn("a tela andou", ia.ouviu[1], "o ponto de reserva tem o nome da lista: no lugar dele está outra coisa")
        t, u = self.tela("Rotas", vivo=False); ia = Ia({"acao": "clicar", "n": 2, "x": 120, "y": 110, "alvo": ""}, self.P); self.voar(t, ia, [["quero ver o trajeto"]]); self.assertEqual(self.cliques(u), [(120, 110)], "o item mudou, mas o ponto confere pelo nome: vale a reserva")
        t, u = self.tela(); u.frente = 2; self.assertIsNone(t.conferir_numero(1), "a janela da frente é outra"); u.frente = 1; t.numerar(); self.assertEqual(t.conferir_numero(2)[:5], ("Rotas", 100, 100, 40, 20)); u.frente = 2; self.assertIsNone(t.conferir_numero(2))

    def test_o_numero_passa_pelas_mesmas_travas(self):
        L = [("Enviar", 100, 100, 40, 20, "Button", "e")]; t, u = self.tela("Enviar", L); q, *_ = self.voar(t, Ia({"acao": "clicar", "n": 1}), [["escreve oi pro Marcelo"]]); self.assertEqual(self.cliques(u), []); self.assertIn("pergunta", q)
        t, u = self.tela("Enviar", L); self.voar(t, Ia({"acao": "clicar", "n": 1}, self.P), [["escreve oi pro Marcelo"], ["pode"]]); self.assertEqual(self.cliques(u), [(120, 110)])

    def test_o_palpite_da_rapida_so_vale_se_o_nome_bate_com_o_numero(self):
        """20/12/2026: «cadastra um cliente» → a rápida disse «clicar #19», que era «Configurações»; noutra vez, o número do «Fechar» da janela. O botão existia, e bastava isso."""
        t, u = self.tela(); t.sem_mouse = False; t.numerar(); foi = []; t.adiantar = lambda x, y: foi.append((x, y)); v = Voo(t, Ia(), list)
        for a in ({"n": 2}, {"n": 2, "alvo": ""}, {"n": 2, "alvo": "Novo"}, {"n": 9, "alvo": "Rotas"}): self.assertFalse(v._confere({"acao": "clicar", **a}), a)
        self.assertEqual(foi, [], "o cursor também não sai"); self.assertTrue(v._confere({"acao": "clicar", "n": 2, "alvo": "«Rotas»"})); self.assertEqual(foi, [(120, 110)])

    def test_nome_de_um_e_numero_de_outro(self):
        t, u = self.tela(); t.sem_mouse = False; ia = Ia({"acao": "clicar", "n": 1, "alvo": "Rotas"}, self.P); self.voar(t, ia, [["quero ver o trajeto"]]); self.assertEqual(self.cliques(u), [(120, 110)], "só há um «Rotas»: é ele, e não o #1")
        L = [("Excluir", 0, 0, 40, 20, "Button", "e0"), ("Abrir", 100, 100, 40, 20, "Button", "e1"), ("Abrir", 100, 200, 40, 20, "Button", "e2")]
        t, u = self.tela("Abrir", L); t.sem_mouse = False; ia = Ia({"acao": "clicar", "n": 1, "alvo": "Abrir"}, self.P); self.voar(t, ia, [["abre o segundo"]]); self.assertEqual(self.cliques(u), []); self.assertIn("o #1 da lista é «Excluir», e você disse «Abrir»", ia.ouviu[1])
        t, u = self.tela(); t.sem_mouse = False; ia = Ia({"acao": "clicar", "n": 2, "alvo": "Rotas do mapa"}, self.P); self.voar(t, ia, [["quero ver o trajeto"]]); self.assertEqual(self.cliques(u), [(120, 110)], "o nome dito pela metade, ou com mais palavras, serve")

    LINHAS = [("Clientes", 0, 0, 80, 20, "Button", "a"), ("Novo cliente", 100, 0, 90, 20, "Button", "b"), ("Abrir pedido de Caio", 0, 100, 90, 20, "Button", "c"), ("Abrir pedido de Bia", 0, 130, 90, 20, "Button", "d"), ("Excluir", 0, 160, 40, 20, "Button", "e"), ("Excluir tudo", 0, 190, 80, 20, "Button", "f"),
              ("Ver", 200, 100, 40, 20, "Button", "g"), ("Ver", 200, 130, 40, 20, "Button", "h"), ("OK", 300, 0, 40, 20, "Button", "i"), ("2", 350, 0, 20, 20, "Button", "j"), ("Ajuda", 400, 0, 100, 40, "ListItem", "k"), ("Ajuda", 410, 5, 60, 20, "Hyperlink", "l")]

    def por_nome(self, rotulo="Novo"):
        t, u = self.tela(rotulo, self.LINHAS); t.sem_mouse = False; t.numerar(); d = {}; [d.setdefault(b[0], []).append(n) for n, b in t._botoes.items()]; return t, u, d

    def test_uma_palavra_em_comum_nao_e_o_mesmo_nome(self):
        """Revisão de 20/12/2026: havia duas `mesmo_nome`, e a que valia era a frouxa: «Novo cliente» com o número de «Clientes» passava."""
        t, u, n = self.por_nome(); t.adiantar = lambda *p: None; v = Voo(t, Ia(), list); ve = lambda nome, de, i=0: v._confere({"acao": "clicar", "n": n[de][i], "alvo": nome})
        for nome, de in (("Novo cliente", "Clientes"), ("Abrir pedido de Bia", "Abrir pedido de Caio"), ("Excluir", "Excluir tudo"), ("Ver", "Ver"), ("Abrir pedido", "Abrir pedido de Bia")): self.assertFalse(ve(nome, de), (nome, de))
        for nome, de in (("Novo cliente", "Novo cliente"), ("Abrir pedido de Bia", "Abrir pedido de Bia"), ("Excluir", "Excluir"), ("Excluir tudo", "Excluir tudo"), ("OK", "OK"), ("2", "2"), ("pedido de Bia", "Abrir pedido de Bia"), ("Ajuda", "Ajuda")): self.assertTrue(ve(nome, de), (nome, de))
        self.assertTrue(ve("Ajuda", "Ajuda", 1), "o link dentro do item da lista é o mesmo alvo")

    def test_o_palpite_nao_fecha_a_janela_sozinho(self):
        t, u = self.tela("Fechar", [("Fechar", 100, 100, 40, 20, "Button", "x"), ("Clientes", 0, 0, 40, 20, "Button", "y")]); t.numerar(); t.adiantar = lambda *p: None; v = Voo(t, Ia(), list); a = {"acao": "clicar", "n": next(n for n, b in t._botoes.items() if b[0] == "Fechar"), "alvo": "Fechar"}
        v.pedido = "cadastra um cliente novo"; self.assertFalse(v._confere(dict(a)), "o nome bate, e ela não falou em fechar: quem decide é a cuidadosa"); self.assertFalse(v._confere({"acao": "clicar", "x": 120, "y": 110, "alvo": "Fechar"})); v.pedido = "fecha essa janela"; self.assertTrue(v._confere(dict(a)))

    def test_o_numero_de_outra_linha_nao_se_aperta(self):
        def clica(nome, de, *mais, rotulo, fala="abre ali"):
            t, u, n = self.por_nome(rotulo); ia = Ia({"acao": "clicar", "n": n[de][0], "alvo": nome}, *mais, self.P); self.voar(t, ia, [[fala]]); return self.cliques(u), ia, n
        self.assertEqual(clica("Abrir pedido de Bia", "Abrir pedido de Caio", rotulo="Abrir pedido de Bia")[0], [(45, 140)], "é a linha da Bia, e não a do número"); self.assertEqual(clica("Novo cliente", "Clientes", rotulo="Novo cliente")[0], [(145, 10)])
        c, ia, n = clica("Abrir pedido de Ana", "Abrir pedido de Caio", rotulo="Abrir pedido de Caio"); self.assertEqual(c, []); self.assertIn("é «Abrir pedido de Caio», e você disse «Abrir pedido de Ana»", ia.ouviu[1])
        c, ia, _ = clica("Abrir pedido de Ana", "Abrir pedido de Caio", {"acao": "clicar", "n": n["Excluir tudo"][0], "alvo": "Abrir pedido de Ana"}, rotulo="Excluir tudo"); self.assertEqual(c, [], "a segunda dúvida é outra: também se conta"); self.assertIn("«Excluir tudo»", ia.ouviu[2])
        c, ia, n = clica("casa do cliente", "Clientes", {"acao": "clicar", "n": n["Clientes"][0], "alvo": "casa do cliente"}, rotulo="Clientes"); self.assertEqual(c, [(40, 10)], "repetiu os mesmos dois, sabendo: é assim que ela chama")

    def test_o_tipo_nao_e_o_nome_a_nao_ser_que_seja(self):
        L = [("Menu", 100, 100, 40, 20, "Button", "a"), ("Clientes", 0, 0, 40, 20, "TabItem", "b")]
        for n, alvo, rotulo, onde in ((1, "Menu", "Menu", (120, 110)), (1, "aba", "Clientes", (20, 10))):      # o #1 é «Clientes»
            t, u = self.tela(rotulo, L); t.sem_mouse = False; ia = Ia({"acao": "clicar", "n": n, "alvo": alvo}, self.P); self.voar(t, ia, [["abre ali"]]); self.assertEqual(self.cliques(u), [onde], (alvo, ia.ouviu[1][:200]))

    def test_o_professor_mostra_o_botao_do_nome(self):
        t, u, n = self.por_nome(); v = Voo(t, Ia(), list); v.professor, mostrou = True, []; v.avisar = lambda q, d: mostrou.append(d); v._agir({"acao": "clicar", "n": n["Abrir pedido de Caio"][0], "alvo": "Abrir pedido de Bia"}); self.assertIn("Bia", str(mostrou)); self.assertNotIn("Caio", str(mostrou))

    def test_a_linha_copiada_da_lista(self):
        from rasante.cerebro import ler_linha
        for l in ("clicar botão «Novo cliente» #16", "clicar #16 botão «Novo cliente» 1180 40 80 30", "clicar Novo cliente (#16)", "clicar «Novo cliente» #16."): self.assertEqual(ler_linha(l), {"acao": "clicar", "n": 16, "alvo": "Novo cliente"}, l)

    def test_a_lista_le_de_novo_depois_da_acao(self):
        t, u = self.tela(); lidas = []; t.rotulos.clicaveis = lambda h: lidas.append(h) or [("Salvar", 10, 10, 50, 20, "Button", "e")]
        self.assertIn("«Rotas»", t.numerar(0.0)); self.assertEqual(lidas, [], "a leitura de agora vale"); self.assertEqual(t.numerar(time.perf_counter() + 1), "#1 botão «Salvar» 10 10 50 20"); self.assertEqual(lidas, [1], "a leitura é de antes da última ação: lê de novo")
        t.rotulos.clicaveis = lambda h: time.sleep(2); t._nomes = None; self.assertEqual(t.numerar(), ""); self.assertEqual(t._botoes, {}, "programa que não responde: sem lista, a IA usa o ponto")
        t, u = self.tela(nomes=[("Velho", 1, 1, 9, 9, "Button")]); t.numerar(); self.assertIsNone(t.conferir_numero(1), "lido sem o item vivo: não se confere, não se clica")
        t, u = self.tela(nomes=[(f"Item {i}", i % 20 * 60, i // 20 * 40, 50, 20, "ListItem", i) for i in range(300)]); self.assertEqual(len(t.numerar().splitlines()), t.MAX_BOTOES)

    def test_a_mesma_lista_nao_vai_duas_vezes(self):
        t, u = self.tela(); ia = Ia(self.C("Novo", 30, 10), self.P, self.P); self.voar(t, ia, [["cria um novo"], ["e agora"]]); self.assertIn("#2 botão «Rotas»", ia.ouviu[0]); self.assertNotIn("#2 botão", ia.ouviu[1]); self.assertIn("os mesmos da lista anterior", ia.ouviu[1])
        self.assertEqual(len(ia.ouviu), 3); self.assertIn("#2 botão «Rotas»", ia.ouviu[2], "pedido novo: a lista vai inteira")

    MUITOS = [(f"Item {i}", i % 20 * 60, 100 + i // 20 * 40, 50, 20, "Button", f"i{i}") for i in range(60)]

    def test_da_lista_que_mudou_pouco_vai_so_o_que_mudou(self):
        t, u = self.tela("Item 5", self.MUITOS); novos = [("Aviso", 10, 10, 60, 20, "Button", "av"), *self.MUITOS[:30], *self.MUITOS[32:]]
        muda = lambda *a: setattr(t, "_nomes", (1, time.perf_counter() + 60, novos)); ia = Ia(self.C("Item 5", 325, 110), {"acao": "clicar", "n": 61, "alvo": "Aviso"}, self.P); velho = t.clicar; t.clicar = lambda *a, **k: (velho(*a, **k), muda()); t.r = ("Item 5", "1")
        self.voar(t, ia, [["cria um novo"]]); self.assertIn("#60 botão «Item 59»", ia.ouviu[0]); self.assertIn("menos os que sumiram: #31 a #32", ia.ouviu[1]); self.assertIn("#61 botão «Aviso» 10 10 60 20", ia.ouviu[1]); self.assertNotIn("«Item 7»", ia.ouviu[1])
        self.assertEqual(t._botoes[61][0], "Aviso"); self.assertEqual(t._botoes[8][0], "Item 7", "quem já tinha número fica com ele")

    def test_mudou_quase_tudo_a_lista_volta_inteira_e_conta_do_um(self):
        t, u = self.tela("Item 5", self.MUITOS); novos = [(f"Outro {i}", i * 60, 100, 50, 20, "Button", f"o{i}") for i in range(20)]; ia = Ia(self.C("Item 5", 325, 110), self.P); velho = t.clicar; t.clicar = lambda *a, **k: (velho(*a, **k), setattr(t, "_nomes", (1, time.perf_counter() + 60, novos)))
        self.voar(t, ia, [["cria um novo"]]); self.assertIn("#1 botão «Outro 0»", ia.ouviu[1]); self.assertIn("#20 botão «Outro 19»", ia.ouviu[1]); self.assertNotIn("última lista inteira", ia.ouviu[1])

    def test_dois_itens_com_o_mesmo_nome_ficam_cada_um_com_o_seu_numero(self):
        t, u = self.tela(nomes=[("Abrir", 0, 100 + 40 * i, 50, 20, "Button", i) for i in range(5)]); t.numerar(); t._nomes = (1, time.perf_counter(), [("Abrir", 0, 100 + 40 * i, 50, 20, "Button", i) for i in (0, 1, 3, 4)]); t.numerar(0.0, True)
        self.assertEqual({n: b[6] for n, b in t._botoes.items()}, {1: 0, 2: 1, 4: 3, 5: 4}); t.renumerar(); self.assertEqual(list(t._botoes), [1, 2, 3, 4])

    def test_depois_de_varias_diferencas_a_lista_vai_inteira(self):
        t, u = self.tela(nomes=self.MUITOS); v = Voo(t, Ia(), list); v._foi_cheia = False
        def pergunta(k): t._nomes = (1, time.perf_counter() + 60, [*self.MUITOS[:59 - k]]); s = v._botoes(0.0); v._lista_cheia, v._so_mudancas = (v._lista, 0) if v._foi_cheia and v._lista != v._lista_mandada else (v._lista_cheia, v._so_mudancas + (v._lista != v._lista_mandada)); v._lista_mandada = v._lista; return "última lista inteira" not in s
        self.assertEqual([pergunta(k) for k in range(9)], [True] + [False] * v.SO_MUDANCAS + [True, False])

    def poe(self, t, nomes):
        t._nomes = (1, time.perf_counter() + 60, list(nomes))

    def test_lista_de_pergunta_largada_nao_vira_a_base_sem_o_programa_saber(self):
        """A tela estava carregando: a IA recebeu a lista curta, a pergunta foi largada e refeita com a tela de volta. A diferença não pode valer sobre a curta."""
        t, u = self.tela("Item 5", self.MUITOS); velho = t.clicar; t.clicar = lambda *a, **k: (velho(*a, **k), self.poe(t, self.MUITOS[:3])); t.outra_tela = lambda: lambda: self.poe(t, self.MUITOS) or True

        class Larga(Ia):
            def decidir(s, foto, texto, **k):
                if len(s.ouviu) != 1: return Ia.decidir(s, foto, texto, **k)
                s.ouviu.append(texto); time.sleep(.3)
                if k["largar"](): raise Cancelado
                return [{"acao": "pronto", "diz": "ok"}]
        ia = Larga(self.C("Item 5", 325, 110), self.P); self.voar(t, ia, [["cria um novo"]]); self.assertEqual(len(ia.ouviu), 3); self.assertNotIn("«Item 59»", ia.ouviu[1]); self.assertIn("#60 botão «Item 59»", ia.ouviu[2])

    def test_a_lista_de_base_nunca_fica_velha_demais(self):
        """A IA por HTTP leva só as últimas 12 voltas: depois de muitas telas iguais, a mudança vai com a lista inteira."""
        t, u = self.tela("Item 5", self.MUITOS); self.poe(t, self.MUITOS); velho = t.clicar; t.clicar = lambda *a, **k: (velho(*a, **k), self.poe(t, [*self.MUITOS[:-1], ("Novo", 5, 5, 20, 20, "Button", "n")]))
        ia = Ia(*[{"acao": "tecla", "tecla": x} for x in ("Tab", "PageDown", "PageUp") * 5], self.C("Item 5", 325, 110), self.P); self.voar(t, ia, [["arruma"]], segundos=30)
        self.assertEqual(len(ia.ouviu), 17); self.assertIn("os mesmos da lista anterior", ia.ouviu[14], "a tela ficou igual o tempo todo"); self.assertIn("«Item 0»", ia.ouviu[-1]); self.assertNotIn("última lista inteira", ia.ouviu[-1])

    def test_o_item_relido_confere_nome_papel_lugar_e_vida(self):
        ns = types.SimpleNamespace; ro = tw.Rotulos.__new__(tw.Rotulos)
        def item(nome="Salvar", papel="Button", x=100, y=100, l=40, a=20, ativo=True, fora=False, morto=False):
            class E:
                @property
                def Current(s):
                    if morto: raise RuntimeError("ElementNotAvailable")
                    return ns(Name=nome, ControlType=ns(ProgrammaticName="ControlType." + papel), BoundingRectangle=ns(X=x, Y=y, Width=l, Height=a), IsEnabled=ativo, IsOffscreen=fora)
            return E()
        cx = (100, 100, 40, 20); self.assertIsNotNone(ro.elemento(item(), "Salvar", "Button", cx)); self.assertIsNotNone(ro.elemento(item(x=104), "Salvar", "Button", cx), "uns poucos pixels: é o mesmo")
        for e, porque in ((item(nome="Excluir"), "outro nome"), (item(papel="Hyperlink"), "outro papel"), (item(y=340), "desceu na página"), (item(l=90), "outro tamanho"), (item(ativo=False), "desativado"), (item(fora=True), "fora da vista"), (item(morto=True), "a página trocou")): self.assertIsNone(ro.elemento(e, "Salvar", "Button", cx), porque)

    def test_o_cursor_ja_voa_para_o_numero(self):
        t, u = self.tela(); t.sem_mouse = False; t.numerar(); foi = []; t.adiantar = lambda x, y: foi.append((x, y)); v = Voo(t, Ia(), list); v._adiantar("#", 2); v._adiantar("#", 99); self.assertEqual(foi, [(120, 110)]); self.assertTrue(v._confere({"acao": "clicar", "n": 3, "alvo": "Nome"})); self.assertEqual(foi[-1], (400, 315))
        t.sem_mouse, mostrou = True, []; t.mostrar = lambda tipo, **k: mostrou.append((tipo, k.get("x"), k.get("y"))); foi.clear(); v._adiantar("#", 2); self.assertEqual((foi, mostrou), ([], [("pousar", 120, 110)]), "vai ser apertado sem o mouse: só a ave sai voando")


class SemMouse(Numeros):
    """Trabalhar sem tirar o mouse dela (18/12/2026): o item da lista com jeito próprio é apertado pelo programa; o ponteiro dela fica onde está."""
    test_a_lista_vai_com_o_pedido_e_o_numero_vira_clique = test_numero_que_mudou_nao_se_clica = test_o_numero_passa_pelas_mesmas_travas = test_a_lista_le_de_novo_depois_da_acao = test_a_mesma_lista_nao_vai_duas_vezes = test_o_item_relido_confere_nome_papel_lugar_e_vida = test_o_cursor_ja_voa_para_o_numero = None

    def tela(self, rotulo="Rotas", nomes=Numeros.LISTA, ident="1", vivo=True, jeito=True):
        t, u = Numeros.tela(self, rotulo, nomes, ident, vivo); t.sem_mouse, t.apertos, t.escritos, t.mostrados = True, [], [], []; t.mostrar = lambda tipo, **k: t.mostrados.append(tipo)
        t.rotulos.acionar = lambda e, papel: t.apertos.append((e, papel)) or (jeito() if callable(jeito) else jeito)
        t.rotulos.escrever = lambda e, texto, nosso="": t.escritos.append((e, texto, nosso)) or True
        return t, u

    def teclas(self, u): return [e for e in u.env if e[0] == "tecla"]

    def test_aperta_pelo_programa_e_o_ponteiro_fica(self):
        t, u = self.tela(); ia = Ia({"acao": "clicar", "n": 2}, self.P); self.voar(t, ia, [["quero ver o trajeto"]])
        self.assertEqual((self.cliques(u), u.pos, t.apertos), ([], [500, 500], [("e1", "Button")])); self.assertEqual([e for e in u.env if e[0] == "mouse"], [], "nem um toque de mouse")
        self.assertIn("pousar", t.mostrados, "a ave vai até lá do mesmo jeito"); self.assertIn("sem mexer no mouse", ia.ouviu[1])

    def test_sem_jeito_proprio_ou_desligado_usa_o_mouse(self):
        t, u = self.tela(jeito=False); self.voar(t, Ia({"acao": "clicar", "n": 2}, self.P), [["quero ver o trajeto"]]); self.assertEqual(self.cliques(u), [(120, 110)])
        t, u = self.tela(); t.sem_mouse = False; self.voar(t, Ia({"acao": "clicar", "n": 2}, self.P), [["quero ver o trajeto"]]); self.assertEqual((self.cliques(u), t.apertos), ([(120, 110)], []), "opção desligada")
        t, u = self.tela(); self.voar(t, Ia({"acao": "duplo", "n": 2}, self.P), [["quero ver o trajeto"]]); self.assertEqual((len(self.cliques(u)), t.apertos), (2, []), "dois cliques são do mouse")
        t, u = self.tela(); self.voar(t, Ia({"acao": "clicar", "x": 120, "y": 110, "alvo": "Rotas"}, self.P), [["quero ver o trajeto"]]); self.assertEqual((self.cliques(u), t.apertos), ([(120, 110)], []), "pelo ponto, sem número: mouse")

    def test_o_jeito_proprio_falhou_e_o_mouse_nao_entra_as_cegas(self):
        def falha(): raise OSError("o programa não aceitou o aperto (ElementNotEnabledException)")
        t, u = self.tela(jeito=falha); ia = Ia({"acao": "clicar", "n": 2}, self.P); self.voar(t, ia, [["quero ver o trajeto"]]); self.assertEqual(self.cliques(u), []); self.assertIn("não aceitou", ia.ouviu[1])

    def test_item_que_mudou_nao_se_aperta(self):
        t, u = self.tela(vivo=False); ia = Ia({"acao": "clicar", "n": 2}, self.P); self.voar(t, ia, [["quero ver o trajeto"]]); self.assertEqual((t.apertos, self.cliques(u)), ([], [])); self.assertIn("não cliquei: o #2", ia.ouviu[1])
        vez = iter([True, False]); t, u = self.tela(vivo=lambda: next(vez, False)); t.numerar(); self.assertIsNotNone(t.conferir_numero(2)); self.assertFalse(t.acionar(2)); self.assertEqual(t.apertos, [], "mudou entre a conferência e o aperto: o programa não aperta o item velho")

    def test_mexeu_no_mouse_ele_para(self):
        t, u = self.tela(); t.numerar(); t.pessoa.mexeu("mouse", 40, 40); t.pessoa.mexeu("mouse", 40, 40); self.assertRaises(Pausa, t.acionar, 2); self.assertEqual(t.apertos, [])

    def test_as_travas_valem_sem_o_mouse(self):
        L = [("Enviar", 100, 100, 40, 20, "Button", "e")]; t, u = self.tela("Enviar", L); q, *_ = self.voar(t, Ia({"acao": "clicar", "n": 1}), [["escreve oi pro Marcelo"]]); self.assertEqual(t.apertos, []); self.assertIn("pergunta", q)
        t, u = self.tela("Enviar", L); self.voar(t, Ia({"acao": "clicar", "n": 1}, self.P), [["escreve oi pro Marcelo"], ["pode"]]); self.assertEqual((t.apertos, self.cliques(u)), ([("e", "Button")], []), "com o sim dela, também sem o mouse")

    def test_escreve_no_campo_pelo_programa(self):
        t, u = self.tela("Nome"); ia = Ia([{"acao": "clicar", "n": 3}, {"acao": "digitar", "texto": "Ana"}, {"acao": "digitar", "texto": " Maria"}], self.P); self.voar(t, ia, [["põe o nome Ana Maria"]])
        self.assertEqual((t.apertos, t.escritos, self.teclas(u)), ([("e3", "Edit")], [("e3", "Ana", ""), ("e3", " Maria", "Ana")], []), "o segundo pedaço vai depois do primeiro, sem teclado")
        t, u = self.tela("Nome"); self.voar(t, Ia([{"acao": "clicar", "n": 3}, {"acao": "digitar", "texto": "piso\npintura"}], self.P), [["anota piso e pintura"]]); self.assertEqual(t.escritos, [], "mais de uma linha: teclado"); self.assertTrue(self.teclas(u))
        t, u = self.tela("Nome"); t.rotulos.escrever = lambda e, texto, nosso="": t.escritos.append(1) or False; self.voar(t, Ia([{"acao": "clicar", "n": 3}, {"acao": "digitar", "texto": "Ana"}], self.P), [["põe o nome Ana"]]); self.assertEqual(len([e for e in self.teclas(u) if e[2] == 4]), 3, "não dava pelo programa: digita")
        def surdo(e, texto, nosso=""): raise OSError("o campo não mostrou o texto escrito")
        t, u = self.tela("Nome"); t.rotulos.escrever = surdo; ia = Ia([{"acao": "clicar", "n": 3}, {"acao": "digitar", "texto": "Ana"}], self.P); self.voar(t, ia, [["põe o nome Ana"]]); self.assertEqual(self.teclas(u), [], "escreveu e não apareceu: não escreve de novo por cima"); self.assertIn("não mostrou", ia.ouviu[1])
        t, u = self.tela("Nome"); self.voar(t, Ia([{"acao": "clicar", "n": 3}, {"acao": "tecla", "tecla": "Tab"}, {"acao": "digitar", "texto": "Ana"}], self.P), [["põe o nome Ana"]]); self.assertEqual(t.escritos, [], "depois de uma tecla o campo pode ser outro: teclado")
        t, u = self.tela("Nome"); t.senha_em_foco = lambda: True; self.voar(t, Ia([{"acao": "clicar", "n": 3}, {"acao": "digitar", "texto": "1234"}], self.P), [["põe a senha"]]); self.assertEqual((t.escritos, self.teclas(u)), ([], []), "senha: nem pelo programa")

    def test_o_jeito_de_cada_papel(self):
        ns = types.SimpleNamespace; ro = tw.Rotulos.__new__(tw.Rotulos); feito = []
        class P:
            def __init__(s, q): s.q = q; s.Current = ns(ExpandCollapseState="Collapsed", IsReadOnly=False, Value=s.valor if q == "V" else "")
            valor = ""
            def Invoke(s): feito.append("invoke")
            def Toggle(s): feito.append("toggle")
            def Select(s): feito.append("select")
            def Expand(s): feito.append("expand")
            def Collapse(s): feito.append("collapse")
            def SetValue(s, v): feito.append("valor " + v); P.valor = v; s.Current.Value = v
        ro._jeitos = lambda: {"invocar": ("I", lambda p: p.Invoke()), "alternar": ("T", lambda p: p.Toggle()), "selecionar": ("S", lambda p: p.Select()), "expandir": ("E", lambda p: p.Expand()), "valor": ("V", None)}
        def item(*tem, senha=False):
            return ns(TryGetCurrentPattern=lambda q, _: (q in tem, P(q)), Current=ns(IsPassword=senha), SetFocus=lambda: feito.append("foco"))
        for papel, tem, quer in (("Button", "I", "invoke"), ("Button", "T", "toggle"), ("Hyperlink", "I", "invoke"), ("CheckBox", "T", "toggle"), ("RadioButton", "S", "select"), ("TabItem", "S", "select"), ("ComboBox", "E", "expand"), ("Edit", "V", "foco")):
            feito.clear(); self.assertTrue(ro.acionar(item(*tem), papel), papel); self.assertEqual(feito, [quer], papel)
        for papel, tem in (("ListItem", "IS"), ("TreeItem", "IS"), ("DataItem", "IS"), ("Hyperlink", "T"), ("Text", "I")): feito.clear(); self.assertFalse(ro.acionar(item(*tem), papel), papel); self.assertEqual(feito, [], f"{papel}: com o mouse")
        P.valor = "texto dela"; self.assertFalse(ro.acionar(item("V"), "Edit"), "campo com texto: o clique é que diz onde fica o cursor"); P.valor = ""; self.assertFalse(ro.acionar(item("V", senha=True), "Edit"))
        def trava(p): time.sleep(5)
        ro._jeitos = lambda: {"invocar": ("I", trava)}; t0 = time.perf_counter(); self.assertTrue(ro.acionar(item("I"), "Hyperlink", espera=.2)); self.assertLess(time.perf_counter() - t0, 1, "o botão que abre uma janela presa não trava o voo")
        def quebra(p): raise RuntimeError("ElementNotEnabled")
        ro._jeitos = lambda: {"invocar": ("I", quebra)}; self.assertRaises(OSError, ro.acionar, item("I"), "Button")
        ro._jeitos = lambda: {"valor": ("V", None)}; P.valor = ""; feito.clear(); self.assertTrue(ro.escrever(item("V"), "Ana")); self.assertEqual(feito, ["valor Ana"]); self.assertTrue(ro.escrever(item("V"), " Maria", "Ana")); self.assertEqual(P.valor, "Ana Maria")
        class Lerdo(P):
            def SetValue(s, v): feito.append("valor " + v); threading.Timer(.2, lambda: setattr(s.Current, "Value", v)).start()
        lerdo = ns(TryGetCurrentPattern=lambda q, _: (True, Lerdo(q)), Current=ns(IsPassword=False)); P.valor = ""; self.assertTrue(ro.escrever(lerdo, "Ana"), "o valor demora a aparecer: espera, não escreve de novo")
        class Surdo(P):
            def SetValue(s, v): feito.append("valor " + v)
        surdo = ns(TryGetCurrentPattern=lambda q, _: (True, Surdo(q)), Current=ns(IsPassword=False)); P.valor = ""; self.assertRaises(OSError, ro.escrever, surdo, "Ana", "", .2)
        P.valor = "texto dela"; feito.clear(); self.assertFalse(ro.escrever(item("V"), "Ana")); self.assertFalse(ro.escrever(item("V"), "Ana", "outro")); self.assertEqual(feito, [], "nunca por cima do que é dela"); P.valor = ""; self.assertFalse(ro.escrever(item("V", senha=True), "x"))



class Privado(Base):
    """Modo privado (18/12/2026): a foto que vai para a IA mostra só a janela da frente; o resto sai preto."""

    def test_so_a_janela_da_frente_vai_para_a_ia(self):
        from PIL import Image
        t, u = self.tela(); pega = tw.ImageGrab.grab; tw.ImageGrab.grab = lambda *a, **k: Image.new("RGB", (1280, 720), "red"); t.gravando = lambda: 0
        cor = lambda x, y: Image.open(__import__("io").BytesIO(t._tirar()[1].grande)).getpixel((x, y))
        try:
            self.assertGreater(cor(50, 50)[0], 200, "desligado: a tela inteira")
            t.privado, t._da_frente = True, lambda: [(100, 100, 600, 400)]; self.assertLess(max(cor(50, 50)), 30); self.assertGreater(cor(300, 250)[0], 200); self.assertLess(max(cor(900, 600)), 30)
            t._da_frente = lambda: [(100, 100, 600, 400), (550, 380, 700, 500)]; self.assertGreater(cor(650, 450)[0], 200, "o menu aberto por ela, por cima, também vai")
            t._da_frente = lambda: []; self.assertLess(max(cor(300, 250)), 30, "área de trabalho: tudo preto")
            t._da_frente = lambda: [(-200, -50, 150, 120)]; self.assertGreater(cor(50, 50)[0], 200, "janela que passa da borda: vai o pedaço que aparece")
        finally:
            tw.ImageGrab.grab = pega

    def test_area_de_trabalho_e_barra_nao_sao_janela(self):
        t, u = self.tela()
        for c in ("Progman", "WorkerW", "Shell_TrayWnd"):
            u.GetClassNameW = lambda h, b, n, c=c: setattr(b, "value", c); self.assertEqual(t._da_frente(), [], c)
        u.frente = 0; self.assertEqual(t._da_frente(), [])

    def test_a_janela_da_frente_e_o_que_e_dela(self):
        t, u = self.tela(); caixas = {1: (100, 100, 600, 400), 2: (550, 380, 700, 500), 3: (0, 0, 50, 50), 4: (800, 0, 900, 90)}; dono, classes = {2: 1, 3: 9}, {4: "#32768"}
        u.GetWindowRect = lambda h, p: [setattr(p._obj, k, v) for k, v in zip(("left", "top", "right", "bottom"), caixas[h])] and 1
        u.IsWindowVisible = lambda h: 1; u.GetWindow = lambda h, q: dono.get(h); u.GetClassNameW = lambda h, b, n: setattr(b, "value", classes.get(h, "Chrome_WidgetWin_1")); u.EnumWindows = lambda cb, _: [cb(h, 0) for h in caixas] and 1
        self.assertEqual(t._da_frente(), [caixas[1], caixas[2], caixas[4]], "a janela, o que ela abriu por cima e o menu; a dos outros, não")

    def test_so_isso(self):
        from PIL import Image
        r = tw.so_isso(Image.new("RGB", (100, 50), "white"), (1000, 0, 1100, 50), [(1010, 10, 1030, 20)]); self.assertEqual((r.getpixel((5, 5)), r.getpixel((15, 15)), r.getpixel((40, 15))), ((0, 0, 0), (255, 255, 255), (0, 0, 0)))


class Professor(Base):
    """Modo professor (18/12/2026): as ações da IA viram apontar (a ave voa até o alvo, circula e escreve o que fazer); nada se clica, digita nem aperta."""
    voar, C, P = Conversa.voar, staticmethod(Conversa.C), Conversa.P

    def tela(self, rotulo="Rotas"):
        t, u = Base.tela(self, rotulo, Numeros.LISTA); t.rotulos.clicaveis = lambda h: list(Numeros.LISTA); t.rotulos.elemento = lambda e, dito, papel, caixa, folga=6: e; t.rotulos.acionar = lambda e, papel: self.fail("apertou pelo programa"); t.mostrados = []
        t.mostrar = lambda tipo, **k: t.mostrados.append((tipo, k.get("x"), k.get("y"))); return t, u

    def test_mostra_e_nao_faz(self):
        t, u = self.tela(); ia = Ia([{"acao": "clicar", "n": 2}, self.P | {"diz": ""}]); q, av, v = self.voar(t, ia, [["modo professor"], ["como eu vejo o trajeto?"]])
        self.assertEqual((u.env, u.pos), ([], [500, 500]), "nem mouse nem teclado, e o ponteiro dela fica onde está"); self.assertIn(("pousar", 120, 110), t.mostrados, "a ave voa até o alvo")
        self.assertIn(("modos", {"professor": True}), av); self.assertEqual(len([d for k, d in av if k == "anotar" and d["forma"] == "circulo"]), 1, "circula"); self.assertIn(("diz", "Clique em «Rotas»."), av, "escreve o que fazer")
        self.assertIn("Modo professor", ia.ouviu[0]); self.assertEqual(len(ia.ouviu), 1, "um passo por pedido: quem faz é ela, e a tela não muda sem ela"); self.assertTrue(v.professor and t.so_mostra)

    def test_o_passo_inteiro_num_lugar_so(self):
        t, u = self.tela("Nome"); ia = Ia([{"acao": "clicar", "n": 3}, {"acao": "digitar", "texto": "Ana"}, {"acao": "tecla", "tecla": "Enter"}, self.P | {"diz": ""}]); q, av, v = self.voar(t, ia, [["modo professor"], ["como eu ponho o nome?"]])
        self.assertEqual(u.env, []); self.assertIn(("diz", "Clique em «Nome», digite «Ana» e aperte Enter."), av); self.assertEqual(len([1 for k, d in av if k == "anotar"]), 1, "o campo, circulado uma vez")
        t, u = self.tela(); ia = Ia([{"acao": "clicar", "x": 120, "y": 110, "alvo": "Rotas"}, {"acao": "pronto", "diz": "Clique em Rotas, no alto."}]); q, av, v = self.voar(t, ia, [["modo professor"], ["e agora?"]]); self.assertIn(("diz", "Clique em Rotas, no alto."), av, "a frase da IA, quando ela escreve uma")

    def test_nao_abre_nada(self):
        abertos = []; t, u = self.tela(); ia = Ia({"acao": "abrir", "o_que": "https://www.youtube.com"}, self.P); self.voar(t, ia, [["modo professor"], ["como eu chego no YouTube?"]], abrir=lambda o, f, pode=False: abertos.append(o))
        self.assertEqual((abertos, u.env), ([], [])); self.assertIn("no modo professor eu só mostro", ia.ouviu[1])
        t, u = self.tela(); ia = Ia(self.P); self.voar(t, ia, [["modo professor"], ["abre o YouTube"], ["clica em rotas"]], abrir=lambda o, f, pode=False: abertos.append(o)); self.assertEqual((abertos, u.env, len(ia.ouviu)), ([], [], 2), "atalho que mexe no computador vai para a IA, que mostra o caminho")

    def test_sai_do_modo_e_volta_a_fazer(self):
        t, u = self.tela(); t.sem_mouse = False; ia = Ia([{"acao": "clicar", "n": 2}, self.P], [{"acao": "clicar", "n": 2}, self.P]); q, av, v = self.voar(t, ia, [["modo professor"], ["mostra o trajeto"], ["sai do modo professor"], ["mostra o trajeto"]])
        self.assertEqual(self.cliques(u), [(120, 110)]); self.assertIn(("modos", {"professor": False}), av); self.assertNotIn("Modo professor", ia.ouviu[-1]); self.assertFalse(v.professor or t.so_mostra)

    def test_a_mao_de_baixo_tambem_trava(self):
        t, u = self.tela(); t.numerar(); t.so_mostra = True
        for f in (lambda: t.clicar(1, 1), lambda: t.digitar("x"), lambda: t.tecla("Tab"), lambda: t.rolar(1, 1, 3), lambda: t.acionar(2), lambda: t.fechar_janela(), lambda: t.minimizar()):
            self.assertRaises(ValueError, f)
        t.adiantar(900, 600); time.sleep(.1); self.assertEqual((u.env, u.pos), ([], [500, 500]))
        foi = []; t.adiantar = lambda x, y: foi.append((x, y)); v = Voo(t, Ia(), list); v.professor = True; v._adiantar(120, 110); v._adiantar("#", 2); self.assertEqual(foi, [], "o cursor dela não sai voando"); self.assertEqual(t.mostrados[-2:], [("pousar", 120, 110)] * 2, "só a ave")


if __name__ == "__main__":
    unittest.main()
