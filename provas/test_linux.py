"""Linux (prévia, X11): as mãos, os olhos e a pessoa no controle com um X de mentira (roda em qualquer computador), o laço do lado seguro onde a tela não sabe o foco,
e, se houver X de verdade e xdotool (no Linux, ou no WSL com Xvfb), uma prova real: clica, aperta tecla e escreve numa janela do `xev`.   python -X utf8 provas/test_linux.py"""
import os, re, shutil, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image
from rasante import reflexos, telas_linux as tl, travas
from rasante.voo import Encerrado, Pausa, Voo

CODIGOS = {"Escape": 9, "Control_L": 37, "Alt_L": 64, "Shift_L": 50, "Super_L": 133, "Return": 36, "Delete": 119, "F4": 70, "s": 39, "c": 54, "t": 28, "l": 46, "equal": 21, "Next": 117}


class XFalso:
    """O servidor X de mentira: um ponteiro, botões, teclas e janelas. A «pessoa» mexe com os métodos `ela_*`; o Rasante, com os de sempre."""

    def __init__(s):
        s.pos, s.botoes, s.apertadas, s.feito, s.ativa_, s.jan = [100, 100], 0, set(), [], 11, {11: ("Documento - Editor", 501, "gedit gedit"), 12: ("Firefox", 502, "navigator firefox")}

    def ponteiro(s): return s.pos[0], s.pos[1], s.botoes
    def mover(s, x, y): s.pos = [x, y]; s.feito.append(("mover", x, y))
    def botao(s, b, baixo): s.botoes = s.botoes | 0x100 if baixo and b == 1 else s.botoes & ~0x100; s.feito.append(("botao", b, baixo))
    def teclas(s): return bytes(sum(1 << (c % 8) for c in s.apertadas if c // 8 == i) for i in range(32))
    def codigo(s, n): return CODIGOS.get(n, 0)
    def tecla(s, c, baixo): (s.apertadas.add if baixo else s.apertadas.discard)(c); s.feito.append(("tecla", next(k for k, v in CODIGOS.items() if v == c), baixo)); time.sleep(.06 if baixo and c == 9 else 0)      # o X leva um instante: a vigia chega a ver o Esc dele apertado
    def ativa(s): return s.ativa_
    def janelas(s): return [s.ativa_, *[w for w in s.jan if w != s.ativa_]]
    def titulo(s, w): return s.jan.get(w, ("",))[0]
    def pid(s, w): return s.jan.get(w, ("", 0))[1]
    def classe(s, w): return s.jan.get(w, ("", 0, ""))[2]
    def area(s, w): return (0, 0, 800, 600) if w in s.jan else None
    def tamanho(s): return 1920, 1080
    def trazer(s, w): s.ativa_ = w; s.feito.append(("trazer", w))
    def fechar(s, w): s.jan.pop(w, None); s.feito.append(("fechar", w))
    def minimizar(s, w): s.feito.append(("minimizar", w))
    def ociosa(s): return 3.0
    # a pessoa
    def ela_move(s, dx): s.pos = [s.pos[0] + dx, s.pos[1]]
    def ela_aperta(s, n, quanto=.08): s.apertadas.add(CODIGOS[n]); time.sleep(quanto); s.apertadas.discard(CODIGOS[n]); time.sleep(quanto)


class Linux(unittest.TestCase):
    def setUp(self):
        self.antes = {k: tl.TelaLinux.__dict__[k] for k in ("X", "rodar", "tem", "foto")}; self.rodou = []; self.fora = tl.monitores, tl.downloads; tl.monitores, tl.downloads = list, lambda: Path(tempfile.mkdtemp())      # nada da máquina de verdade
        tl.TelaLinux.X = XFalso; tl.TelaLinux.rodar = lambda s, a, entrada=None, prazo=10: self.rodou.append((a, entrada)) or b""; tl.TelaLinux.tem = staticmethod(lambda p: f"/usr/bin/{p}" if p in ("xdotool", "xclip") else None)
        tl.TelaLinux.foto = staticmethod(lambda area: Image.new("RGB", (area[2] - area[0], area[3] - area[1]), "white")); self.t = tl.TelaLinux(); self.x = self.t.x; self.t.pessoa.ligar(); time.sleep(.08)

    def tearDown(self):
        self.t.fechar(); [setattr(tl.TelaLinux, k, v) for k, v in self.antes.items()]; tl.monitores, tl.downloads = self.fora

    def ate(self, cond, s=2):
        fim = time.time() + s
        while not cond() and time.time() < fim: time.sleep(.01)
        return cond()

    # ── as teclas ──
    def test_teclas_e_as_que_so_a_pessoa_aperta(self):
        c = tl.combinacao; self.assertEqual(c("Ctrl+S"), ["Control_L", "s"]); self.assertEqual(c("Control+Shift+Tab"), ["Control_L", "Shift_L", "Tab"]); self.assertEqual(c("Ctrl++"), ["Control_L", "equal"]); self.assertEqual(c("PageDown"), ["Next"]); self.assertIsNone(c("Ctrl+Ç"))
        for p in ("Alt+F4", "Win+L", "Shift+Delete", "Ctrl+Alt+Backspace", "Ctrl+Alt+F2", "Alt+F2", "Ctrl+Alt+T", "Ctrl+Alt+Delete"): self.assertIsNone(c(p), p)
        self.assertEqual(c("Alt+F4", True), ["Alt_L", "F4"], "«fecha o editor»: ela mandou"); self.assertIsNone(c("Ctrl+Alt+Backspace", True), "derrubar o X, nem mandado"); self.assertIsNone(c("Ctrl+Alt+T", True))

    def test_tecla_proibida_nao_aperta_nada_e_a_certa_solta_na_ordem(self):
        with self.assertRaises(ValueError): self.t.tecla("Alt+F4")
        self.assertEqual(self.x.feito, []); self.t.tecla("Ctrl+S"); self.assertEqual(self.x.feito, [("tecla", "Control_L", True), ("tecla", "s", True), ("tecla", "s", False), ("tecla", "Control_L", False)])

    # ── a pessoa no controle ──
    def test_esc_duas_vezes_dela_encerra_e_o_nosso_nao(self):
        self.t.tecla("Esc"); time.sleep(.1); self.t.tecla("Esc"); time.sleep(.15); self.assertFalse(self.t.parou.is_set(), "o Esc que ele mesmo apertou (duas vezes, como ela) não conta")
        time.sleep(.35); self.x.ela_aperta("Escape"); self.x.ela_aperta("Escape"); self.assertTrue(self.ate(self.t.parou.is_set)); self.assertRaises(Encerrado, self.t._checar)

    def test_para_solta_as_maos_no_meio(self):
        from rasante.voo import Cancelado
        self.t.quadro(); self.t.cancelar.set()
        with self.assertRaises(Cancelado): self.t.clicar(640, 360)
        with self.assertRaises(Cancelado): self.t.tecla("Ctrl+S")
        self.assertEqual([f for f in self.x.feito if f[0] in ("botao", "tecla")], [], "nada apertado depois do «para»")

    def test_ela_pega_o_mouse_e_ele_pausa_mas_esbarrao_nao_conta(self):
        self.x.ela_move(5); time.sleep(.15); self.t._checar(); self.x.ela_move(40); self.assertTrue(self.ate(lambda: self.t.pessoa.quando is not None)); self.assertEqual(self.t.pessoa.motivo, "pegou o mouse"); self.assertRaises(Pausa, self.t._checar)
        self.t.retomar(); time.sleep(.1); self.t._checar(); self.assertTrue(self.t.quieto(0))

    def test_ela_clica_ou_digita_e_ele_pausa(self):
        self.x.botoes = 0x100; self.assertTrue(self.ate(lambda: self.t.pessoa.motivo == "clicou")); self.x.botoes = 0; self.t.retomar(); time.sleep(.1)
        self.x.apertadas.add(CODIGOS["c"]); self.assertTrue(self.ate(lambda: self.t.pessoa.motivo == "voltou a digitar")); self.x.apertadas.clear(); self.t.retomar(); time.sleep(.1)
        self.t.pessoa.minha = lambda: True; self.x.apertadas.add(CODIGOS["c"]); time.sleep(.15); self.assertIsNone(self.t.pessoa.quando, "na caixa de digitar do Rasante não é ela voltando ao trabalho"); self.x.apertadas.clear()

    def test_o_clique_dele_nao_parece_dela_e_cai_no_ponto_certo(self):
        self.t.quadro(); x, y = self.t._ponto(640, 360); self.t.clicar(640, 360); time.sleep(.1); self.assertIsNone(self.t.pessoa.quando, self.t.pessoa.motivo)
        self.assertEqual(self.x.pos, [x, y]); self.assertEqual((x, y), (960, 540), "a foto da IA tem 1280 de largura; a tela, 1920"); self.assertEqual([f for f in self.x.feito if f[0] == "botao"], [("botao", 1, True), ("botao", 1, False)])
        self.assertGreater(len([f for f in self.x.feito if f[0] == "mover"]), 3, "voa em curva, não pula")

    def test_rolar_para_baixo_e_a_roda_de_baixo(self):
        self.t.quadro(); self.t.rolar(10, 10, 6); self.assertEqual([f[1] for f in self.x.feito if f[0] == "botao"], [5, 5, 5, 5])

    def test_digita_em_pedacos_e_para_se_a_janela_muda(self):
        self.t.digitar("Olá, tudo bem com você?"); self.assertEqual([a[-1] for a, _ in self.rodou], ["Olá, tudo be", "m com você?"]); self.assertTrue(all(a[:2] == ["xdotool", "type"] for a, _ in self.rodou))
        self.rodou.clear(); muda = lambda s, a, entrada=None, prazo=10: (self.rodou.append(a), setattr(self.x, "ativa_", 12)); tl.TelaLinux.rodar = muda
        with self.assertRaises(Pausa): self.t.digitar("x" * 30)
        self.assertEqual(len(self.rodou), 1, "o resto não cai na janela que entrou no meio"); self.assertEqual(self.t.escrito, 12)

    def test_sem_xdotool_diz_o_que_instalar(self):
        tl.TelaLinux.tem = staticmethod(lambda p: None)
        with self.assertRaises(OSError) as e: self.t.digitar("oi")
        self.assertIn("apt install xdotool", str(e.exception))

    # ── o que a prévia não sabe: o lado seguro ──
    def test_nao_sabe_o_foco_e_diz_isso(self):
        t = self.t; self.assertFalse(t.sabe_o_foco); self.assertEqual((t.site_da_frente(), t.url_da_frente(), t.navegar_aqui("https://x.com"), t.ir_para_site("gmail", (), "", "mail.google.com"), t.campo_em_foco(), t.nomes(), t.texto()), (None, "", False, False, None, [], ""))

    def test_senha_pelo_nome_da_janela(self):
        for titulo, quer in (("Entrar - Banco do Brasil - Mozilla Firefox", True), ("Authenticate", True), ("Desbloquear chaveiro", True), ("[sudo] password for ana", True), ("Documento - Editor", False), ("Planilha de custos", False)):
            self.x.jan[11] = (titulo, 501, ""); self.assertEqual(self.t.senha_em_foco(), quer, titulo)

    def test_a_marca_nao_pisca_com_o_contador(self):
        self.x.jan[11] = ("(3) Caixa de entrada - Gmail", 501, ""); a = self.t.marca(); self.x.jan[11] = ("(4) Caixa de entrada - Gmail", 501, ""); self.assertEqual(self.t.marca(), a); self.x.ativa_ = 12; self.assertNotEqual(self.t.marca(), a)

    def test_fecha_so_as_janelas_que_ele_abriu(self):
        self.t.parou.wait = lambda s: None      # sem esperar os 2,2 s
        self.t.abrir_na_frente(lambda: (self.x.jan.__setitem__(13, ("Calculadora", 503, "")), setattr(self.x, "ativa_", 13))); self.assertTrue(self.ate(lambda: self.t.meus))
        self.t.abrir_na_frente(lambda: None); self.t.abrir_na_frente(lambda: (self.x.jan.__setitem__(14, ("Nova aba - Firefox", 502, "")), setattr(self.x, "ativa_", 14)), site=True); time.sleep(.15)      # nada novo; e a janela que surgiu de um site pode ser a dela
        self.assertEqual(self.t.fechar_meus(), 1); self.assertEqual([f for f in self.x.feito if f[0] == "fechar"], [("fechar", 13)]); self.assertIn(11, self.x.jan); self.assertIn(14, self.x.jan)

    def test_volta_ao_programa_que_ja_esta_aberto(self):
        d = Path(tempfile.mkdtemp()) / "org.gnome.gedit.desktop"; d.write_text("[Desktop Entry]\nType=Application\nName=Text Editor\nName[pt_BR]=Editor de texto\nExec=gedit %U\nStartupWMClass=gedit\n", encoding="utf-8")
        self.x.ativa_ = 12; self.assertTrue(self.t.ir_para_programa(str(d), "editor de texto")); self.assertEqual(self.x.ativa_, 11); self.assertEqual(tl.de_desktop(str(d)), ("gedit", "gedit"))
        n = Path(d.parent / "outro.desktop"); n.write_text("[Desktop Entry]\nType=Application\nName=Outro\nExec=/opt/outro/bin/outro\n", encoding="utf-8"); self.assertFalse(self.t.ir_para_programa(str(n), "outro"))

    def test_programas_do_menu_pelo_nome_em_portugues(self):
        p = Path(tempfile.mkdtemp())
        for arq, txt in (("calc.desktop", "[Desktop Entry]\nType=Application\nName=Calculator\nName[pt_BR]=Calculadora\nExec=gnome-calculator\n"), ("oculto.desktop", "[Desktop Entry]\nType=Application\nName=Oculto\nNoDisplay=true\nExec=x\n"),
                         ("link.desktop", "[Desktop Entry]\nType=Link\nName=Site\nURL=https://x.com\n"), ("acao.desktop", "[Desktop Entry]\nType=Application\nName=Firefox\nExec=firefox\n[Desktop Action new]\nName=Nova janela\n")):
            (p / arq).write_text(txt, encoding="utf-8")
        n = reflexos.do_linux([str(p)]); self.assertEqual(set(n), {"calculadora", "calculator", "firefox"}); self.assertTrue(n["calculadora"].endswith("calc.desktop"))

    def test_microfone_pelo_programa_do_sistema(self):
        from rasante import microfone_linux as ml
        antes = ml.GRAVADORES; ml.GRAVADORES = ((sys.executable, lambda d: [sys.executable, "-c", "import sys; sys.stdout.buffer.write(bytes([0, 64]) * 1000)"]),)      # um «gravador» que manda meio volume
        try:
            m = ml.Microfone(); m.iniciar(); b = [m.ler(2) for _ in range(3)]; m.encerrar(); self.assertEqual([len(x) for x in b], [320, 320, 320]); self.assertAlmostEqual(float(b[0][0]), .5); self.assertIsNone(m.ler(.3), "o resto (40 amostras) não vira pedaço torto")
            ml.GRAVADORES = (); self.assertRaises(OSError, ml.Microfone)
        finally:
            ml.GRAVADORES = antes

    @unittest.skipUnless(sys.platform.startswith("linux"), "só no Linux")
    def test_no_linux_o_rasante_escolhe_as_pecas_do_linux_e_so_abre_site_e_programa(self):
        import rasante.microfone, rasante.telas_windows
        self.assertTrue(rasante.telas_windows.__file__.endswith("telas_linux.py")); self.assertTrue(rasante.microfone.__file__.endswith("microfone_linux.py"))
        for x in ("/usr/bin/rm", "rm -rf /", "file:///etc/passwd", "relativo.desktop"): self.assertRaises(ValueError, reflexos.abrir, x)

    def test_numa_sessao_wayland_avisa_em_vez_de_abrir(self):
        antes = os.environ.get("XDG_SESSION_TYPE"); os.environ["XDG_SESSION_TYPE"] = "wayland"
        try:
            with self.assertRaises(OSError) as e: tl.X()
            self.assertIn("Wayland", str(e.exception)); self.assertIn("X11", str(e.exception))
        finally:
            os.environ.pop("XDG_SESSION_TYPE") if antes is None else os.environ.__setitem__("XDG_SESSION_TYPE", antes)


class TelaSemFoco:
    """Uma tela que, como a prévia do Linux, não sabe o campo em foco nem o tipo dele."""
    sabe_o_foco = False

    def __init__(self, janela): self.jan, self.feito = janela, []
    def janela(self): return self.jan
    def botao_em_foco(self): return ""
    def rotulo(self, x, y): return {"texto": "", "senha": False}
    def campo_em_foco(self): return None
    def senha_em_foco(self): return False
    def assentar(self, *a): return b""
    def clicar(self, x, y, v=1): self.feito.append("clique")
    def digitar(self, x): self.feito.append("digitou " + x)
    def tecla(self, x, mandado=False): self.feito.append(x)


class TelaQueSabe(TelaSemFoco):
    sabe_o_foco = True


class Ia:
    def __init__(self, *a): self.a = list(a)
    def decidir(self, foto, texto, **k): foto(); return [self.a.pop(0) if self.a else {"acao": "pronto", "diz": "fim"}]


class LacoSemFoco(unittest.TestCase):
    """Onde a regra depende do campo em foco, a tela que não sabe fica do lado seguro."""

    def voa(self, tela, fala, acao):
        avisos, f = [], [[fala]]; Voo(tela, Ia(acao), lambda: [(x, True) for x in (f.pop(0) if f else [])], lambda q, d: avisos.append(q)).voar(lambda: not f); return [q for q in avisos if q in ("pergunta", "senha")]

    def test_enter_num_chat_do_navegador_pergunta(self):
        for Tela, quer in ((TelaSemFoco, ["pergunta"]), (TelaQueSabe, [])):
            t = Tela("WhatsApp - Mozilla Firefox"); self.assertEqual(self.voa(t, "escreve oi pra Lígia", {"acao": "tecla", "tecla": "Enter"}), quer, Tela.__name__); self.assertEqual(t.feito, [] if quer else ["Enter"])

    def test_pedido_que_fala_de_senha_nao_digita(self):
        for Tela, quer in ((TelaSemFoco, ["senha"]), (TelaQueSabe, [])):
            t = Tela("Banco - Mozilla Firefox"); self.assertEqual(self.voa(t, "a senha é 4321, entra na minha conta", {"acao": "digitar", "texto": "4321"}), quer, Tela.__name__); self.assertEqual(t.feito, [] if quer else ["digitou 4321"])


@unittest.skipUnless(sys.platform.startswith("linux") and os.environ.get("DISPLAY") and not tl.wayland() and shutil.which("xdotool") and shutil.which("xev"), "precisa de X de verdade (ou Xvfb), xdotool e xev")
class XDeVerdade(unittest.TestCase):
    """No X de verdade (Xvfb serve): a foto, o clique, a tecla e as letras com acento chegam a uma janela do `xev`, que escreve cada evento que recebe."""

    def setUp(self):
        self.log = tempfile.NamedTemporaryFile("w+", suffix=".txt", delete=False); self.xev = subprocess.Popen(["xev", "-geometry", "400x300+100+100", "-event", "keyboard", "-event", "button", "-event", "structure"], stdout=self.log, stderr=subprocess.DEVNULL)
        fim = time.time() + 5
        while "MapNotify" not in Path(self.log.name).read_text() and time.time() < fim: time.sleep(.05)
        self.t = tl.TelaLinux(); self.t.pessoa.ligar(); time.sleep(.1)

    def tearDown(self):
        self.t.fechar(); self.xev.terminate(); self.xev.wait(3); os.unlink(self.log.name)

    def visto(self, padrao, s=3):
        fim = time.time() + s
        while time.time() < fim:
            if re.search(padrao, Path(self.log.name).read_text()): return True
            time.sleep(.05)
        return False

    def test_foto_clique_tecla_e_acento_de_verdade(self):
        j, m = self.t.quadro(); l, a = self.t.x.tamanho(); self.assertEqual(self.t.area, (0, 0, l, a)); self.assertEqual(m.size, (160, 100))
        k = self.t.k; self.t.clicar(round(250 * k), round(250 * k)); self.assertTrue(self.visto(r"ButtonPress event.*\n.*\n.*state 0x0, button 1"), "o clique chegou à janela")
        self.assertEqual(self.t.x.ponteiro()[:2], (250, 250)); self.t.tecla("Ctrl+S"); self.assertTrue(self.visto(r"keysym 0x73, s\)")); self.assertTrue(self.visto(r"Control_L"))
        self.t.digitar("é"); self.assertTrue(self.visto(r"eacute"), "letra com acento, pelo xdotool"); self.assertIsNone(self.t.pessoa.quando, f"o que ele mesmo fez não parece a pessoa ({self.t.pessoa.motivo})")

    def test_a_pessoa_de_verdade_pega_o_mouse_e_aperta_esc(self):
        self.t.quadro(); self.t.clicar(round(250 * self.t.k), round(250 * self.t.k)); time.sleep(.3); self.assertIsNone(self.t.pessoa.quando)
        subprocess.run(["xdotool", "mousemove", "600", "500"], check=True); fim = time.time() + 2
        while self.t.pessoa.quando is None and time.time() < fim: time.sleep(.02)
        self.assertEqual(self.t.pessoa.motivo, "pegou o mouse"); self.assertRaises(Pausa, self.t._checar)
        for _ in (1, 2): subprocess.run(["xdotool", "keydown", "Escape", "sleep", "0.08", "keyup", "Escape", "sleep", "0.08"], check=True)      # como um dedo: a tecla fica uns 80 ms apertada
        fim = time.time() + 2
        while not self.t.parou.is_set() and time.time() < fim: time.sleep(.02)
        self.assertEqual(self.t.motivo, "Esc duas vezes")


if __name__ == "__main__":
    unittest.main()
