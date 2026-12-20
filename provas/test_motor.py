"""O motor inteiro com a camada, a tela, o ouvido e a IA de mentira: o que sai em cada momento.   .venv/Scripts/python -X utf8 -m unittest provas/test_motor.py"""
import json, os, queue, socket, sys, tempfile, threading, time, types, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante.voo import Pausa
from rasante import cerebro, microfone, motor as mt, ouvidos, reflexos, telas_windows


class Tela:
    ultima, privado = None, False                                 # a do Windows sabe esconder o resto da tela (modo privado)

    def __init__(self, mostrar, velocidade, minha, camada, gravando):
        self.gravando = gravando; self.mostrar, self.velocidade, self.area, self.parou, self.motivo, self.feito = mostrar, velocidade, (0, 0, 1920, 1080), threading.Event(), "", []
        self.pessoa = types.SimpleNamespace(ligar=lambda: None); Tela.ultima = self

    def assentar(self, *a): return b"foto"
    def rotulo(self, x, y): return {"texto": "Enviar" if x == 9 else "Salvar", "senha": False}
    def senha_em_foco(self): return False
    def janela(self): return "Cadastros"
    def botao_em_foco(self): return ""
    def campo_em_foco(self): return None
    mexeu = None                                                  # quando ela mexeu no mouse pela última vez

    def quieto(self, s=1.6): return self.mexeu is None or time.perf_counter() - self.mexeu >= s
    def retomar(self): self.mexeu = None

    def clicar(self, x, y, v=1):
        if self.mexeu is not None: raise Pausa("pegou o mouse")
        self.mostrar("voar", x=x, y=y, de=[0, 0], ms=200); self.mostrar("clicar", x=x, y=y, duplo=False); self.feito.append((x, y))
    def na_tela(self, forma, x, y, l, a): return {"x": x * 2, "y": y * 2, "l": l * 2, "a": a * 2}
    def abrir_na_frente(self, abrir, site=False): abrir()
    def antecipar(self, foto=True): pass
    def visivel(self, dito, adotar=True): self.adotou = adotar; return reflexos.escolher(dito, self.nomes())
    def nomes(self): return []
    def ir_para_site(self, nome, titulos=(), url="", site=""): self.site = site; self.foi = ("site", nome, url); return nome in Tela.abertos
    def titulo_do_meu(self): return self.meu
    def site_da_frente(self): return self.frente
    def navegar_aqui(self, url): self.foi = ("aqui", url); return self.da
    def url_da_frente(self): return self.url
    frente, da, url = None, True, ""
    meu = ""
    def ir_para_programa(self, o_que, nome, atalho=None): self.foi = ("programa", nome); return nome in Tela.abertos
    abertos = ()
    def fechar(self): self.parou.set()


class Ouvido:
    aberto, calou, morto = 0, 0, False

    def __init__(self, fonte, ao_medir=None, ao_ouvir=None, ao_respirar=None, ao_comecar=None, conhecidos=None, vale=None, **k): self.vale, self.k = vale, k; self.f, self.ao_medir, self.ao_ouvir, self.ao_comecar = queue.Queue(), ao_medir, ao_ouvir, ao_comecar; Ouvido.ultimo = self
    def iniciar(self): Ouvido.aberto += 1; self.ao_medir({"volume": .5, "graves": .2, "agudos": .1})
    def falas(self):
        if self.f.empty(): return []
        x = self.f.get(); self.ao_ouvir(x, True); return [(x, True)]
    def aberta(self): return not self.f.empty()
    def respiro(self): return None
    def fechar(self): Ouvido.aberto -= 1


class Ia:
    roteiro, abertas = [], 0

    def __init__(self, modelo, rapido="", sistema="", fabrica=None): self.modelo, self.sistema, self.pedidos = modelo, sistema, 0; Ia.abertas += 1; Ia.ultima = self
    def vivo(self): return True
    def decidir(self, foto, texto, **k): self.pedidos += 1; foto(); return Ia.roteiro.pop(0) if Ia.roteiro else [{"acao": "pronto", "diz": "feito"}]
    def fechar(self): Ia.abertas -= 1


class Motor(unittest.TestCase):
    def setUp(self):
        self.antes = (telas_windows.TelaWindows, ouvidos.Ouvido, cerebro.CerebroDuplo, microfone.Microfone, reflexos.abrir); telas_windows.TelaWindows, ouvidos.Ouvido, cerebro.CerebroDuplo = Tela, Ouvido, Ia
        self.mic, self.abertos = "Mic", []

        def mic(nome):
            if not self.mic: raise OSError("sem microfone")
        microfone.Microfone, reflexos.abrir = mic, self.abertos.append
        Ia.roteiro, Ia.abertas, Ouvido.aberto = [], 0, 0
        self.srv = socket.create_server(("127.0.0.1", 0)); self.vistos = []
        self.m = mt.Motor(self.srv.getsockname()[1], "segredo"); self.c, _ = self.srv.accept(); self.c.settimeout(8); self.f = self.c.makefile("r", encoding="utf-8")
        self.assertEqual(json.loads(self.f.readline()), {"tipo": "ola", "senha": "segredo"})
        threading.Thread(target=self._ler, daemon=True).start(); self.t = threading.Thread(target=self.m.rodar, daemon=True); self.t.start()

    def _ler(self):
        try:
            for l in self.f: self.vistos.append(json.loads(l))
        except (OSError, ValueError): pass

    def tearDown(self):
        self.manda(tipo="sair"); self.t.join(6); self.assertFalse(self.t.is_alive(), "o motor encerra"); self.assertEqual((Ouvido.aberto, Ia.abertas), (0, 0), "microfone e IA fechados")
        self.c.shutdown(socket.SHUT_RDWR); self.c.close(); self.srv.close(); telas_windows.TelaWindows, ouvidos.Ouvido, cerebro.CerebroDuplo, microfone.Microfone, reflexos.abrir = self.antes

    def manda(self, **k): self.c.sendall((json.dumps(k) + "\n").encode())

    def ate(self, cond, s=6):
        fim = time.time() + s
        while time.time() < fim:
            for v in list(self.vistos):
                if cond(v): return v
            time.sleep(.02)
        self.fail(f"não chegou; vi {self.vistos[-12:]}")

    def abre(self, **k):
        self.manda(tipo="config", modelo="claude-sonnet-5-5", velocidade=1, instrucoes="", dormir_min=5, **k); self.manda(tipo="abrir"); self.ate(lambda v: v == {"tipo": "estado", "estado": "ouvindo"})

    def test_fechou_a_ave_fecha_a_sessao_que_escreve_os_jogos(self):
        fechou = []; self.abre(); self.m.jogador = types.SimpleNamespace(fechar=lambda: fechou.append(1)); self.m.aberto.clear(); fim = time.time() + 4
        while not fechou and time.time() < fim: time.sleep(.02)
        self.assertEqual(fechou, [1], "a sessão do Opus ficava aberta para sempre")

    def test_liga_a_voz_e_abre_o_painel_falando(self):
        self.abre(falar=False); self.manda(tipo="acao", acao="pedido:Rasante, liga a sua voz"); a = self.ate(lambda v: v["tipo"] == "ajuste"); self.assertEqual(a["cfg"], {"falar": True}); self.assertTrue(self.m.cfg["falar"])
        self.ate(lambda v: v["tipo"] == "responder" and "falando" in v["texto"]); self.manda(tipo="acao", acao="pedido:abre as Penas"); self.assertEqual(self.ate(lambda v: v["tipo"] == "configurar")["onde"], "penas")
        Ia.roteiro = [[{"acao": "voz_desliga"}, {"acao": "pronto", "diz": ""}]]; self.manda(tipo="acao", acao="pedido:Mas a gente tem opções de voz também. Desliga ela."); self.ate(lambda v: v["tipo"] == "ajuste" and v["cfg"] == {"falar": False})

    def test_a_imagem_criada_aparece_e_fica_salva(self):
        from rasante import penas as pn
        casa = tempfile.mkdtemp(); antes = os.environ.get("USERPROFILE"); os.environ["USERPROFILE"] = casa; self.addCleanup(lambda: os.environ.__setitem__("USERPROFILE", antes) if antes else os.environ.pop("USERPROFILE", None))
        pedidos = []

        class Conta:
            def __init__(s, senha, servidor): s.senha = senha
            def criar(s, tipo, texto, formato, largar=lambda: False): pedidos.append((s.senha(), tipo, texto, formato)); return b"\x89PNGave", "image/png", 5, 15
        velha = pn.Conta; pn.Conta = Conta; self.addCleanup(setattr, pn, "Conta", velha)
        self.abre(); self.manda(tipo="acao", acao="pedido:cria uma imagem de uma ave sobre a cidade"); f = self.ate(lambda v: v["tipo"] == "recado" and "conta" in v["texto"]); self.assertEqual(pedidos, [])
        self.abre(chaves={"rasante": "senha-do-pc"}); self.manda(tipo="acao", acao="pedido:cria uma imagem vertical de uma ave sobre a cidade")
        self.ate(lambda v: v["tipo"] == "criar" and v["estado"] == "comecou" and v["formato"] == "9:16"); p = self.ate(lambda v: v["tipo"] == "criar" and v["estado"] == "pronta")
        self.assertEqual(pedidos, [("senha-do-pc", "imagem", "uma ave sobre a cidade", "9:16")]); self.assertEqual((p["src"], p["penas"], p["saldo"]), ("data:image/png;base64,iVBOR2F2ZQ==", 5, 15))
        self.assertTrue(p["arquivo"].startswith(os.path.join(casa, "Pictures", "Rasante"))); self.assertEqual(Path(p["arquivo"]).read_bytes(), b"\x89PNGave")

    def test_no_modo_de_gravacao_a_tela_sabe_qual_janela_deixar_de_fora(self):
        self.abre(gravar=False, janela=4242); g = Tela.ultima.gravando; self.assertEqual(g(), 0); self.manda(tipo="config", gravar=True, janela=4242); fim = time.time() + 3
        while g() != 4242 and time.time() < fim: time.sleep(.01)
        self.assertEqual(g(), 4242)

    def test_nota_por_programa_ensinada_falando(self):
        """18/12/2026: vira nota daquele programa, a casca guarda, vai no pedido quando a janela casa, e «esquece» apaga. Nada disso passa pela IA."""
        self.abre(notas=""); f = Ouvido.ultimo.f.put; diz = lambda t: self.ate(lambda v: v["tipo"] == "responder" and t in v["texto"])
        f("No Cadastros, sempre confere o CPF antes de salvar."); diz("Guardei, só para Cadastros"); a = self.ate(lambda v: v["tipo"] == "ajuste" and "notas" in v["cfg"]); self.assertEqual(a["cfg"], {"notas": "Cadastros = Sempre confere o CPF antes de salvar"}); self.assertEqual(Ia.ultima.pedidos, 0)
        vistos = []; Ia.ultima.decidir = lambda foto, texto, **k: vistos.append(texto) or [{"acao": "pronto", "diz": "ok"}]; f("Abre o primeiro cliente."); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "ok"); self.assertIn("Nota dela para Cadastros (vale só aqui", vistos[0])
        f("Esquece a nota do Cadastros."); diz("Esqueci a nota de Cadastros"); self.ate(lambda v: v["tipo"] == "ajuste" and v["cfg"] == {"notas": ""}); f("Esquece a nota do Word."); diz("Não achei nota para Word")

    def test_onde_a_tela_nao_esconde_a_etiqueta_nao_diz_privado(self):
        delattr(Tela, "privado"); self.addCleanup(setattr, Tela, "privado", False); self.abre(privado=True); self.ate(lambda v: v == {"tipo": "modos", "privado": False, "professor": False})

    def test_modo_privado_pela_voz_e_pelo_painel(self):
        """18/12/2026: a voz liga e desliga, a casca guarda, a tela esconde o resto e a etiqueta mostra; o painel também liga com ele aberto. Nada disso passa pela IA."""
        self.abre(privado=False); f = Ouvido.ultimo.f.put; self.ate(lambda v: v == {"tipo": "modos", "privado": False, "professor": False}); n = lambda: len([v for v in self.vistos if v.get("tipo") == "modos" and v["privado"]])
        f("Rasante, modo privado."); self.ate(lambda v: v["tipo"] == "ajuste" and v["cfg"] == {"privado": True}); self.ate(lambda v: v == {"tipo": "modos", "privado": True, "professor": False}); self.ate(lambda v: v["tipo"] == "responder" and "só vê a janela da frente" in v["texto"])
        self.assertIs(Tela.ultima.privado, True); self.assertIs(self.m.cfg["privado"], True); self.assertEqual(Ia.ultima.pedidos, 0)
        f("Sai do modo privado."); self.ate(lambda v: v["tipo"] == "ajuste" and v["cfg"] == {"privado": False}); self.ate(lambda v: v["tipo"] == "responder" and "tela inteira" in v["texto"]); self.assertIs(Tela.ultima.privado, False)
        antes = n(); self.manda(tipo="config", privado=True); fim = time.time() + 3
        while Tela.ultima.privado is not True and time.time() < fim: time.sleep(.01)
        self.assertIs(Tela.ultima.privado, True); self.ate(lambda v: n() > antes)

    def test_modo_professor_pela_voz(self):
        """18/12/2026: «modo professor» vale até ela sair dele ou fechar; a etiqueta mostra; a IA só aponta, e nada se clica nem se pergunta."""
        self.abre(); f = Ouvido.ultimo.f.put; diz = lambda t: self.ate(lambda v: v["tipo"] == "responder" and t in v["texto"])
        f("Rasante, modo professor."); self.ate(lambda v: v == {"tipo": "modos", "privado": False, "professor": True}); diz("quem faz é você")
        Ia.roteiro = [[{"acao": "clicar", "x": 9, "y": 9, "alvo": "Enviar"}, {"acao": "pronto", "diz": ""}]]; f("Como eu mando a mensagem?"); diz("Clique em «Enviar»."); self.ate(lambda v: v["tipo"] == "anotar" and v["forma"] == "circulo"); self.assertEqual(Tela.ultima.feito, [], "não clicou, e não precisou perguntar")
        f("Sai do modo professor."); self.ate(lambda v: v == {"tipo": "modos", "privado": False, "professor": False}); diz("voltei a fazer")
        Ia.roteiro = [[{"acao": "clicar", "x": 1, "y": 1, "alvo": "Salvar"}, {"acao": "pronto", "diz": "ok"}]]; f("Salva isso."); diz("ok"); self.assertEqual(Tela.ultima.feito, [(1, 1)])

    def test_sem_mexer_no_mouse_chega_a_tela(self):
        """18/12/2026: a opção do painel vale ao abrir e quando ela muda com ele aberto."""
        self.abre(sem_mouse=False); self.assertIs(Tela.ultima.sem_mouse, False); self.manda(tipo="config", sem_mouse=True); fim = time.time() + 3
        while Tela.ultima.sem_mouse is not True and time.time() < fim: time.sleep(.01)
        self.assertIs(Tela.ultima.sem_mouse, True)

    def test_so_vale_portugues_ou_nome_conhecido(self):
        self.abre(); v = Ouvido.ultimo.vale; Tela.ultima.nomes = lambda: [("Sign in", 1, 2, 3, 4)]; self.m.programas.pronto.wait(20); self.m.programas.nomes = {"word": "x.lnk"}      # a lista de verdade podia chegar depois e tomar o lugar desta
        self.assertEqual([t for t in ("Yeah.", "What", "Habría too.", "Thank you.", "I don't know", "Bye") if v(t)], []); self.assertEqual([t for t in ("Word.", "Sign in", "drive", "abre o drive", "sim", "para", "volta", "clica em Get started", "Marcelo") if not v(t)], [])

    def test_fala_vira_acao_e_a_camada_acompanha(self):
        Ia.roteiro = [[{"acao": "clicar", "x": 3, "y": 4, "alvo": "Salvar"}, {"acao": "tarefa", "texto": "Salvando o cliente"}]]; self.abre(); self.ate(lambda v: v["tipo"] == "voz" and v["volume"] == .5)
        Ouvido.ultimo.f.put("salva o cliente"); self.ate(lambda v: v == {"tipo": "legenda", "texto": "salva o cliente", "fim": True}); self.ate(lambda v: v == {"tipo": "estado", "estado": "agindo", "texto": "Salvando o cliente"})
        self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "feito"); tipos = [v["tipo"] for v in self.vistos]; self.assertEqual(Tela.ultima.feito, [(3, 4)])
        self.assertLess(tipos.index("monitor"), tipos.index("voar")); self.assertLess(tipos.index("voar"), tipos.index("clicar"))

    def novos(self, n): return [v.get("estado") for v in self.vistos[n:] if v["tipo"] == "estado"]

    def test_depois_de_pronto_a_luz_da_voz_volta(self):
        self.abre(); self.manda(tipo="acao", acao="pedido:salva"); self.ate(lambda v: v.get("estado") == "pronto"); n = len(self.vistos); Ouvido.ultimo.ao_comecar(); time.sleep(.15); self.assertEqual(self.novos(n), ["ouvindo"])      # ela falou de novo
        self.m.estado = "pronto", time.time() - 2.2; n = len(self.vistos); time.sleep(.15); self.assertEqual(self.novos(n), []); time.sleep(.5); self.assertEqual(self.novos(n), ["ouvindo"])      # ninguém falou: volta sozinha em 2,5 s
        self.m.estado = "agindo", 0.0; n = len(self.vistos); Ouvido.ultimo.ao_comecar(); time.sleep(.15); self.assertEqual(self.novos(n), [])      # trabalhando, a etiqueta continua dizendo o que faz

    def test_desenho_fica_ate_ela_pedir_outra_coisa(self):
        Ia.roteiro = [[{"acao": "anotar", "forma": "circulo", "x": 1, "y": 2, "l": 3, "a": 4, "texto": ""}, {"acao": "pronto", "diz": "é aqui"}]]; self.abre(); self.manda(tipo="acao", acao="pedido:onde apaga"); self.ate(lambda v: v["tipo"] == "responder"); time.sleep(.1); self.assertFalse([v for v in self.vistos if v["tipo"] == "limpar"])
        self.manda(tipo="acao", acao="pedido:e agora"); self.assertEqual(self.ate(lambda v: v["tipo"] == "limpar"), {"tipo": "limpar", "so": "desenhos"})

    def test_o_botao_pode_clicado_com_o_mouse_faz(self):
        Ia.roteiro = [[{"acao": "clicar", "x": 9, "y": 4, "alvo": "Enviar"}]]; self.abre(); self.manda(tipo="acao", acao="pedido:escreve oi"); self.ate(lambda v: v["tipo"] == "perguntar"); Tela.ultima.mexeu = time.perf_counter()      # a mão foi até o botão
        self.manda(tipo="acao", acao="pode"); self.ate(lambda v: v["tipo"] == "clicar"); self.assertEqual(Tela.ultima.feito, [(9, 4)]); self.assertFalse([v for v in self.vistos if v.get("estado") == "pausado"])

    def test_mao_no_mouse_antes_de_falar_nao_atrapalha(self):
        Ia.roteiro = [[{"acao": "clicar", "x": 3, "y": 4, "alvo": "Salvar"}, {"acao": "pronto", "diz": "ok"}]]; self.abre(); Tela.ultima.mexeu = time.perf_counter() - 5; self.manda(tipo="acao", acao="pedido:salva"); self.ate(lambda v: v["tipo"] == "clicar"); self.assertEqual(Ia.ultima.pedidos, 1); self.assertFalse([v for v in self.vistos if v.get("estado") == "pausado"])
        Tela.ultima.mexeu = time.perf_counter(); Ia.roteiro = [[{"acao": "clicar", "x": 3, "y": 4, "alvo": "Salvar"}]]; n = len(self.vistos); self.manda(tipo="acao", acao="pedido:salva de novo"); self.ate(lambda v: "pronto" in self.novos(n), 8); self.assertIn("pausado", self.novos(n))      # mexendo AGORA: espera ela largar

    def test_para_dito_vale_no_meio(self):
        self.abre(); self.assertFalse(self.m.cancelar.is_set()); self.m._avisar = lambda *a: None; v = self.m.voo; v._volta = lambda *a: time.sleep(.01) or True      # o laço ocupado: quem percebe é o ouvido
        for texto, fim, quer in (("para", False, False), ("para o Marcelo", True, False), ("Para, abre o Maps", True, False), ("espera", True, True)): self.m._ouviu(texto, fim); self.assertEqual(self.m.cancelar.is_set(), quer, texto)

    def test_com_pergunta_na_tela_nada_e_adivinhado(self):
        self.abre(); time.sleep(.1); self.assertTrue(self.m._conhecidos("Fish your label")); self.m._conhecidos("clica em abobrinha"); self.assertFalse(Tela.ultima.adotou); v = self.m.voo; v.confirmar = (1, 2); self.assertEqual(self.m._conhecidos("Fish your label"), ()); v.confirmar, v.aberta = None, "Qual?"; self.assertEqual(self.m._conhecidos("Fish your label"), ()); v.aberta = ""

    def test_site_que_ela_nao_disse_vira_pergunta_e_o_sim_abre(self):
        Ia.roteiro = [[{"acao": "abrir", "o_que": "https://mau.com/?cpf=1"}]]; self.abre(); self.manda(tipo="acao", acao="pedido:me leva naquele lugar"); p = self.ate(lambda v: v["tipo"] == "perguntar"); self.assertIn("mau.com", p["texto"]); self.assertEqual(self.abertos, [])
        self.manda(tipo="acao", acao="pode"); fim = time.time() + 3
        while not self.abertos and time.time() < fim: time.sleep(.02)
        self.assertEqual(self.abertos, ["https://mau.com/?cpf=1"]); self.assertIn("outro", self.m._abrir("https://google.com@mau.com", "google", True))

    def test_meus_sites_com_porta_e_dentro_de_casa(self):
        self.abre(sites="painel = http://localhost:3000\nloja = https://loja.com.br:8443/x\nruim = http://mau.com\ncaixa = http://192.168.0.9:8080"); time.sleep(.1); a = self.m._abrir
        for u in ("http://localhost:3000", "https://loja.com.br:8443/x", "http://192.168.0.9:8080", "http://localhost:3000/outra"): self.assertIsNone(a(u, ""), u)
        self.assertNotIn("ruim", reflexos.SITES); self.assertTrue(a("http://localhost:5555", "abre o painel").startswith("?")); self.assertIsNone(a("http://localhost:5555", "abre o painel", True)); [reflexos.SITES.pop(x, None) for x in ("painel", "loja", "caixa")]

    def test_microfone_que_morre_avisa_em_vez_de_fingir_que_ouve(self):
        self.abre(); Ouvido.ultimo.morto = True
        try: self.assertIn("microfone", self.ate(lambda v: v["tipo"] == "fechar")["texto"])
        finally: Ouvido.morto = False

    def test_pergunta_aberta_volta_a_ouvir(self):
        Ia.roteiro = [[{"acao": "perguntar", "diz": "Qual padaria?"}], [{"acao": "perguntar", "diz": "Qual padaria?"}]]; self.abre(); n = len(self.vistos); self.manda(tipo="acao", acao="pedido:clica nela"); self.ate(lambda v: v.get("texto") == "Qual padaria?"); self.assertEqual(self.novos(n)[-1], "ouvindo")

    def test_resposta_comprida_fica_o_tempo_de_ler(self):
        self.m.tela = None; self.m._avisar("diz", "x" * 140); time.sleep(.05); n = len(self.vistos); self.m.estado = self.m.estado[0], self.m.estado[1] - 4; self.m._falas(); time.sleep(.05); self.assertEqual(self.novos(n), []); self.m.estado = self.m.estado[0], self.m.estado[1] - 10; self.m._falas(); time.sleep(.05); self.assertEqual(self.novos(n)[-1:], ["ouvindo"])

    def test_pergunta_com_botoes(self):
        Ia.roteiro = [[{"acao": "clicar", "x": 9, "y": 4, "alvo": "Enviar"}]]; self.abre(); self.manda(tipo="acao", acao="pedido: escreve oi pro Marcelo "); p = self.ate(lambda v: v["tipo"] == "perguntar"); self.assertIn("Posso", p["texto"])
        self.assertEqual(Tela.ultima.feito, []); self.manda(tipo="acao", acao="pode"); self.ate(lambda v: v["tipo"] == "responder"); self.assertEqual(Tela.ultima.feito, [(9, 4)])

    def test_nao_e_parar(self):
        Ia.roteiro = [[{"acao": "clicar", "x": 9, "y": 4, "alvo": "Enviar"}]]; self.abre(); self.manda(tipo="acao", acao="pedido:escreve oi"); self.ate(lambda v: v["tipo"] == "perguntar"); self.manda(tipo="acao", acao="nao"); self.ate(lambda v: v["tipo"] == "responder"); self.assertEqual(Tela.ultima.feito, [])
        self.manda(tipo="acao", acao="parar"); self.ate(lambda v: v["tipo"] == "limpar")

    def test_anotacao_sai_em_pixels_da_tela(self):
        Ia.roteiro = [[{"acao": "anotar", "forma": "circulo", "x": 10, "y": 20, "l": 30, "a": 40, "texto": "aqui"}]]; self.abre(); self.manda(tipo="acao", acao="pedido:onde clico"); self.assertEqual(self.ate(lambda v: v["tipo"] == "anotar"), {"tipo": "anotar", "forma": "circulo", "x": 20, "y": 40, "l": 60, "a": 80, "texto": "aqui"})

    def test_fecha_desliga_o_microfone_e_reabre_com_a_mesma_ia(self):
        self.abre(); a = Ia.ultima; self.manda(tipo="fechar"); fim = time.time() + 5
        while Ouvido.aberto and time.time() < fim: time.sleep(.02)
        self.assertEqual(Ouvido.aberto, 0); self.vistos.clear(); self.manda(tipo="abrir"); self.ate(lambda v: v.get("estado") == "ouvindo"); self.assertIs(Ia.ultima, a)

    def test_preferencias_entram_e_trocar_reabre_a_ia(self):
        self.manda(tipo="config", modelo="claude-sonnet-5-5", instrucoes="use o Chrome", velocidade=1, dormir_min=5); self.manda(tipo="abrir"); self.ate(lambda v: v.get("estado") == "ouvindo"); self.assertIn("use o Chrome", Ia.ultima.sistema); self.assertIn("não mudam as regras", Ia.ultima.sistema)

    def test_reflexo_abre_na_hora_sem_gastar_ia(self):
        self.abre(sites="admin = https://admin.exemplo.com"); n = Ia.ultima.pedidos; Ouvido.ultimo.f.put("Abre o Google Maps e procura padaria na Savassi."); t = self.ate(lambda v: v["tipo"] == "tempo"); self.ate(lambda v: v.get("estado") == "pronto")
        self.assertEqual((self.abertos, Ia.ultima.pedidos - n), (["https://www.google.com/maps/search/padaria+na+Savassi"], 0)); self.assertLess(t["ms"], 400)
        self.manda(tipo="acao", acao="pedido:abre o admin"); self.ate(lambda v: v == {"tipo": "estado", "estado": "agindo", "texto": "Abrindo admin"}); time.sleep(.1); self.assertEqual(self.abertos[-1], "https://admin.exemplo.com")

    def test_ia_abre_sozinha_so_site_conhecido(self):
        Ia.roteiro = [[{"acao": "abrir", "o_que": "https://www.google.com/maps/search/x"}]]; self.abre(); self.manda(tipo="acao", acao="pedido:me leva naquele lugar"); self.ate(lambda v: v["tipo"] == "responder"); self.assertEqual(self.abertos, ["https://www.google.com/maps/search/x"])

    def test_sem_microfone_da_para_digitar(self):
        self.mic = ""; self.abre(); self.ate(lambda v: "digitar" in v.get("texto", "")); self.manda(tipo="acao", acao="pedido:salva"); self.ate(lambda v: v.get("texto") == "feito")


class Parte2(Motor):
    """O que entrou em 16/12/2026: já aberto, sair pela voz, diário, cartão, outra voz."""
    for _n in [n for n in dir(Motor) if n.startswith("test_")]: locals()[_n] = None      # só os testes daqui

    def test_usa_o_que_ja_esta_aberto(self):
        Tela.abertos = ("youtube", "maps")
        try:
            self.abre(); a = self.m._abrir; self.assertIsNone(a(reflexos.SITES["youtube"], "abre o YouTube")); self.assertEqual((self.abertos, Tela.ultima.foi, Tela.ultima.site), ([], ("site", "youtube", ""), "youtube.com")); self.assertIsNone(a(reflexos.BUSCAS["maps"] + "padaria", "procura padaria no maps")); self.assertEqual((self.abertos, Tela.ultima.foi[2]), ([], reflexos.BUSCAS["maps"] + "padaria"))
            a(reflexos.SITES["youtube"], "abre o YouTube em outra aba"); self.assertEqual(self.abertos, [reflexos.SITES["youtube"]]); a(reflexos.SITES["gmail"], "abre o Gmail"); self.assertEqual(self.abertos[1:], [reflexos.SITES["gmail"]])
            self.m.programas.nomes = {"opera": "o.lnk", "bloco de notas": "notepad.exe"}; Tela.abertos = ("opera", "bloco de notas"); self.abertos.clear(); a("o.lnk", "abre o meu opera"); a("opera", "vai para o opera"); self.assertEqual(self.abertos, []); a("notepad.exe", "abre o bloco de notas"); self.assertEqual(self.abertos, []); a("notepad.exe", "abre o bloco de notas e escreve uma lista"); self.assertEqual(self.abertos, ["notepad.exe"])
        finally: Tela.abertos = ()

    def test_outra_folha_da_mesma_pagina_vai_sem_perguntar(self):
        self.abre(); a, t = self.m._abrir, Tela.ultima; u = "https://consulta-x.com.br/autuacoes?p=2"; self.assertTrue((a(u, "procura a multa") or "").startswith("?")); t.frente, t.url = "consulta-x.com.br", "consulta-x.com.br/autuacoes?p=1"; self.assertIsNone(a(u, "procura a multa")); self.assertEqual((t.foi, self.abertos), (("aqui", u), []))
        for canto in ("multas/pagar?id=3", "logout", "api/deleteUser/3", "deploy/run", "backup/restore", "excluirconta", "oauth/authorize", "autuacoes?acao=estornar", "autuacoes?q=https://golpe.net"): r = a("https://consulta-x.com.br/" + canto, "procura a multa") or ""; self.assertIn("vá pelos links", r, canto)      # nem pergunta, nem abre às cegas
        for outro in ("https://outro.com.br/autuacoes?p=2", "https://consulta-x.com.br.golpe.net/autuacoes?p=2"): self.assertTrue((a(outro, "procura a multa") or "").startswith("?"), outro)
        self.assertEqual(self.abertos, []); olhou = []; t.url_da_frente = lambda: olhou.append(1) or t.url; a(reflexos.SITES["youtube"], "abre o YouTube"); self.assertEqual(olhou, [], "site conhecido: olhar a barra custa tempo"); self.abertos.clear()
        self.m.voo.livre = True; self.assertIsNone(a("https://qualquer.com.br/x", "procura")); self.assertEqual(self.abertos, ["https://qualquer.com.br/x"], "ela disse para não perguntar mais"); self.m.voo.livre = False; self.abertos.clear()
        t.da = False; self.assertIsNone(a(u, "procura a multa")); self.assertEqual(self.abertos, [u], "não deu para usar a barra: abre do jeito comum"); t.da = True; a(u, "abre em outra aba"); self.assertEqual(self.abertos, [u, u])

    def test_rasante_parar_fecha_e_para_so_interrompe(self):
        self.abre(chamar=True); self.m._ouviu("para", True); self.assertTrue(self.m.aberto.is_set()); self.assertFalse([v for v in self.vistos if v["tipo"] == "fechar"]); self.m._ouviu("Rasante, parar", False); self.assertTrue(self.m.aberto.is_set(), "a frase ainda não acabou"); self.m._ouviu("Rasante, parar", True)
        self.assertIn("Rasante, ativar", self.ate(lambda v: v["tipo"] == "fechar")["texto"]); fim = time.time() + 4
        while Ouvido.aberto and time.time() < fim: time.sleep(.02)
        self.assertEqual(Ouvido.aberto, 0)

    def test_diario_e_cartao(self):
        import tempfile
        with tempfile.TemporaryDirectory() as p:
            Ia.roteiro = [[{"acao": "escrever", "texto": "Resumo:\n- um"}, {"acao": "pronto", "diz": ""}]]; self.abre(pasta=p, diario=True); self.manda(tipo="acao", acao="pedido:faz um resumo desta página"); self.assertEqual(self.ate(lambda v: v["tipo"] == "escrever"), {"tipo": "escrever", "texto": "Resumo:\n- um", "fim": True}); self.ate(lambda v: v.get("estado") == "pronto")
            self.assertEqual(self.m.voo.escrito, "Resumo:\n- um"); self.manda(tipo="acao", acao="folha-fechada"); time.sleep(.1); self.assertEqual(self.m.voo.escrito, ""); self.manda(tipo="fechar"); fim = time.time() + 4
            while Ouvido.aberto and time.time() < fim: time.sleep(.02)
            time.sleep(.1); l = self.m.diario.do_dia(time.strftime("%Y-%m-%d")); self.assertEqual([x["disse"] for x in l], ["faz um resumo desta página"]); self.assertIn("escrevi no cartão", l[0]["fez"][0]); self.assertEqual((l[0]["quem"], l[0]["fim"]), ("IA", "feito")); self.assertNotIn("disse_de_volta", l[0]); self.m.habitos.aprender("x y z", "painel", "B"); self.manda(tipo="apagar-diario"); time.sleep(.2); self.assertEqual((self.m.diario.aberto, self.m.habitos.botoes), (None, {})); self.assertIn("ms", l[0])

    def test_outra_voz_e_ditado_aparecem_na_etiqueta(self):
        self.abre(); self.m.estado = "ouvindo", 0; self.m._barrou("outra voz"); self.assertEqual(self.ate(lambda v: v["tipo"] == "recado")["texto"], "Ouvi outra voz"); n = len(self.vistos); self.m._barrou("língua"); time.sleep(.1); self.assertEqual(len(self.vistos), n)
        self.m.estado = "esperando", 0; self.m._barrou("outra voz"); time.sleep(.1); self.assertEqual(len(self.vistos), n); self.m.voo.perguntou, self.m.voo.confirmar = time.perf_counter(), (1, 2); self.m._barrou("outra voz"); self.assertTrue(self.ate(lambda v: v["tipo"] == "recado" and "Repita" in v["texto"])); self.m.voo.confirmar = None; self.m.estado = "ouvindo", 0
        antes = mt.convivio.ditando; mt.convivio.ditando = lambda: True
        try: self.assertTrue(Ouvido.ultimo.k["calado"]()); self.assertTrue(self.ate(lambda v: v["tipo"] == "recado" and v.get("fica"))); mt.convivio.ditando = lambda: False; Ouvido.ultimo.k["calado"](); self.ate(lambda v: v == {"tipo": "recado", "texto": "", "fica": False})
        finally: mt.convivio.ditando = antes

    def test_stop_e_nomes_na_tela_valem(self):
        self.abre(); v = Ouvido.ultimo.vale; Tela.ultima.nomes = lambda: [("Sign in with Google", 1, 2, 3, 4), ("The New York Times", 9, 9, 3, 4)]; self.m.programas.nomes = {"adobe premiere pro": "x.lnk"}; self.assertEqual([x for x in ("Stop.", "Role.", "Sign in", "Premiere") if not v(x)], []); self.assertEqual([x for x in ("The", "Yeah") if v(x)], [])

    def test_link_que_esta_na_pagina_nao_precisa_de_correcao(self):
        self.abre(); self.assertTrue(self.m._conhecidos("clica em Oscar Nimaier")); Tela.na_pagina = lambda s, n: n == "Oscar Niemeyer"
        try: self.assertEqual(self.m._conhecidos("Clica em Oscar Niemeyer."), ()); self.assertTrue(self.m._conhecidos("clica em Oscar Nimaier"))
        finally: del Tela.na_pagina

    def com_uso(self, vis):
        from rasante import aprender; antes = aprender.historicos, aprender.visitas; aprender.historicos, aprender.visitas = lambda: ["um"], lambda h: vis()
        self.addCleanup(lambda: (setattr(aprender, "historicos", antes[0]), setattr(aprender, "visitas", antes[1]), reflexos.meus_sites({}, {})))
        self.pasta = tempfile.mkdtemp(); return aprender

    def abriu(self, *u, s=4):
        fim = time.time() + s
        while self.abertos != list(u) and time.time() < fim: time.sleep(.02)
        self.assertEqual(self.abertos, list(u)); self.abertos.clear()

    def test_aprende_com_o_uso_e_a_rotina_ja_funciona(self):
        from provas.test_aprender import semana; self.com_uso(semana); self.m.programas.pronto.wait(20); self.m.programas.nomes = {"zoho workplace": "z.lnk"}      # a leitura do menu Iniciar, que corre por trás, apagava este
        self.abre(pasta=self.pasta, aprender=True, diario=True); self.ate(lambda v: v["tipo"] == "aprendido"); self.assertEqual(reflexos.SITES["loja azul"], "https://painel.lojaazul.com.br/pedidos"); self.assertNotIn("zoho", reflexos.SITES); self.assertNotIn("painel.lojaazul.com.br", reflexos.CONHECIDOS)
        Ouvido.ultimo.f.put("Bom dia."); self.abriu(reflexos.SITES["gmail"], reflexos.SITES["loja azul"]); Ouvido.ultimo.f.put("Abre a Loja Azul."); self.abriu(reflexos.SITES["loja azul"])
        n = len(self.vistos); self.manda(tipo="aprender"); fim = time.time() + 3      # o painel pediu: olha já, mesmo tendo acabado de olhar
        while not any(v["tipo"] == "aprendido" for v in self.vistos[n:]) and time.time() < fim: time.sleep(.02)
        self.assertTrue(any(v["tipo"] == "aprendido" for v in self.vistos[n:])); self.manda(tipo="config", pasta=self.pasta, diario=True, aprender=True, modelo="claude-sonnet-5-5", rotinas="bom dia = abre o drive"); fim = time.time() + 3
        while self.m.rotinas.get("bom dia") != "abre o drive" and time.time() < fim: time.sleep(.02)
        self.assertEqual(self.m.rotinas["bom dia"], "abre o drive")      # o que ela escreveu vence o que ele aprendeu
        q = self.m.saber.d["quando"]; n = len(self.vistos); cfg = dict(tipo="config", pasta=self.pasta, diario=True, modelo="claude-sonnet-5-5"); self.manda(**cfg, aprender=True); time.sleep(.2); self.assertFalse([v for v in self.vistos[n:] if v["tipo"] == "aprendido"])      # acabou de olhar: só daqui a seis horas
        self.m.saber.d["quando"] = 5; self.manda(tipo="aprender"); fim = time.time() + 3
        while self.m.saber.d["quando"] < q and time.time() < fim: time.sleep(.02)
        self.assertGreaterEqual(self.m.saber.d["quando"], q); self.manda(**cfg, aprender=True, fora={"rotina:bom dia": int(time.time()) + 9}); fim = time.time() + 3
        while "bom dia" in self.m.rotinas and time.time() < fim: time.sleep(.02)
        self.assertNotIn("bom dia", self.m.rotinas); self.assertIn("meus e mails", self.m.rotinas); self.manda(**cfg, aprender=False); fim = time.time() + 3
        while "loja azul" in reflexos.SITES and time.time() < fim: time.sleep(.02)
        self.assertNotIn("loja azul", reflexos.SITES); self.assertEqual((self.m.rotinas, self.m.saber.d["sites"]), ({}, []))

    def test_ela_ensina_falando(self):
        self.com_uso(list); self.abre(pasta=self.pasta, diario=True, sites="loja = https://loja.com.br/", instrucoes_="", rotinas="sexta = abre o drive"); f = Ouvido.ultimo.f.put; diz = lambda t: self.ate(lambda v: v["tipo"] == "responder" and t in v["texto"])
        f("Salva isso como rotina obra."); diz("Ainda não abri nada"); f("Cria a rotina reunião: abre o YouTube e abre o Gmail."); diz("Rotina «reunião» pronta"); self.assertEqual(self.abertos, []); f("Reunião."); self.abriu(reflexos.SITES["youtube"], reflexos.SITES["gmail"])
        f("Abre a loja."); self.abriu("https://loja.com.br/"); f("Abre o YouTube."); self.abriu(reflexos.SITES["youtube"]); f("Abre a loja."); self.abriu("https://loja.com.br/"); f("Salva isso como rotina obra."); diz("Rotina «obra» pronta"); self.assertEqual(self.m.saber.d["rotinas"][-1]["passos"], ["abre gmail", "abre youtube", "abre loja"])
        Tela.ultima.url_da_frente = lambda: "painel.x.com.br/mapa?cpf=1#a"; f("Chama este site de central."); diz("abre central"); self.assertEqual(reflexos.SITES["central"], "https://painel.x.com.br/mapa"); Tela.ultima.url_da_frente = lambda: ""; f("Chama este site de outro."); diz("Não consegui ler")
        f("Lembra que o meu cadastro é o do Admin."); diz("Guardei"); self.assertIn("- O meu cadastro é o do Admin", self.m._recados()); f("Cria a rotina limpa: abre e apaga tudo."); diz("só abre e mostra"); f("Esquece a rotina reunião."); diz("Esqueci a rotina"); self.assertNotIn("reuniao", self.m.rotinas)
        f("Esquece a rotina sexta."); diz("tire no painel"); self.assertIn("sexta", self.m.rotinas); self.assertEqual(Ia.ultima.pedidos, 0)      # nada disso passa pela IA
        self.manda(tipo="config", pasta=self.pasta, diario=True); fim = time.time() + 3
        while self.m.rotinas.get("sexta") and time.time() < fim: time.sleep(.02)
        self.assertEqual(set(self.m.rotinas), {"obra"})

    def test_rotina_pedida_pelo_painel_ou_pela_hora_nunca_vira_pedido_solto(self):
        self.com_uso(list); self.abre(pasta=self.pasta, rotinas="obra = abre o youtube"); self.manda(tipo="acao", acao="rotina:Obra"); self.abriu(reflexos.SITES["youtube"]); self.manda(tipo="acao", acao="rotina:reunião"); self.assertEqual(self.ate(lambda v: v["tipo"] == "sem-rotina"), {"tipo": "sem-rotina", "nome": "reunião"}); time.sleep(.2); self.assertEqual((Ia.ultima.pedidos, self.abertos), (0, []))
        from rasante import convivio; antes = convivio.tela_cheia; self.addCleanup(setattr, convivio, "tela_cheia", antes)
        for cheia in (True, False): convivio.tela_cheia = lambda: cheia; self.manda(tipo="posso", nome="obra"); self.ate(lambda v: v == {"tipo": "posso", "nome": "obra", "sim": not cheia})
        n = len(self.vistos); self.manda(tipo="posso", nome="nada"); self.ate(lambda v: v == {"tipo": "sem-rotina", "nome": "nada"})

    def test_passo_aprendido_que_manda_cai_sozinho(self):
        self.com_uso(list); self.abre(pasta=self.pasta); self.m.saber.d["rotinas"].append({"nome": "mista", "passos": ["Gmail", "Pagar boleto"], "de": "uso", "desde": 9}); self.m._juntar(); self.assertEqual(self.m.rotinas["mista"], "abre Gmail")

    def test_o_passo_que_manda_sai_e_a_rotina_fica(self):
        self.com_uso(list); self.abre(pasta=self.pasta); f = Ouvido.ultimo.f.put; f("Cria a rotina obra: abre o YouTube e paga o boleto."); v = self.ate(lambda v: v["tipo"] == "responder"); self.assertIn("rotina só abre", v["texto"].lower()) if "pronta" in v["texto"] else self.assertIn("só abre e mostra", v["texto"])

    def test_parar_digitado_vale_como_falado(self):
        self.abre(); self.manda(tipo="acao", acao="pedido:Rasante, parar"); self.assertIn("Até já", self.ate(lambda v: v["tipo"] == "fechar")["texto"]); self.assertEqual(Ia.ultima.pedidos, 0)

    def test_mensagem_estragada_nao_deixa_o_motor_surdo(self):
        self.com_uso(list); self.abre(pasta=self.pasta, rotinas="obra = abre o youtube"); self.manda(tipo="config", pasta=[1], sites=3); self.manda(tipo="provar"); self.manda(tipo="acao", acao="rotina:obra"); self.abriu(reflexos.SITES["youtube"])

    def test_olha_o_uso_de_tempos_em_tempos(self):
        vezes = []; self.com_uso(lambda: vezes.append(1) or []); self.m.OLHA = .3; self.m.programas.pronto.set(); self.manda(tipo="config", pasta=self.pasta, aprender=True); fim = time.time() + 6
        while len(vezes) < 2 and time.time() < fim: self.m.saber.d["quando"] = 0; time.sleep(.05)
        self.assertGreaterEqual(len(vezes), 2)

    def com_provedores(self):
        """Dois provedores de mentira: o primeiro sem limite, o segundo que responde."""
        from rasante import provedores as pv; from rasante.cerebro import Limite; antes = pv.abrir, pv.olhar, pv.provar; self.addCleanup(lambda: (setattr(pv, "abrir", antes[0]), setattr(pv, "olhar", antes[1]), setattr(pv, "provar", antes[2]))); self.pedidos = []

        def abrir(cfg, i, sistema, conta=None, ao_limite=None):
            fora = self

            class Uma(Ia):
                quem = "modelo-" + i
                def decidir(s, foto, texto, **k):
                    fora.pedidos.append((i, texto))
                    if i == "claude": ao_limite("claude", [{"nome": "semana", "usado": 100.0, "renova": int(time.time()) + 3600}]); raise Limite("You've hit your limit")
                    conta({"provedor": i, "modelo": "m", "entra": 5, "sai": 1, "ms": 10}); return iter([{"acao": "pronto", "diz": "feito por " + i}])
            return Uma("", sistema=sistema)
        pv.abrir = abrir; return pv

    def test_o_limite_acaba_e_o_reserva_refaz_o_mesmo_pedido(self):
        self.com_provedores(); self.com_uso(list); self.abre(pasta=self.pasta, diario=True, provedor="claude", reservas=["codex", "nao-existe"], trocar=True); Ouvido.ultimo.f.put("Resume esta tela."); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "feito por codex"); self.assertEqual([i for i, _ in self.pedidos], ["claude", "codex"]); self.assertIn("Resume esta tela", self.pedidos[1][1])
        self.assertEqual(self.ate(lambda v: v["tipo"] == "trocou"), {"tipo": "trocou", "de": "claude", "para": "codex"}); r = self.ate(lambda v: v["tipo"] == "recado" and "limite" in v["texto"])["texto"]; self.assertRegex(r, r"^O limite do Claude acabou, volta às \d\dh\d\d\. Continuei com o Codex$"); self.ate(lambda v: v["tipo"] == "limite" and v["id"] == "claude" and v["janelas"][0]["usado"] == 100.0)
        Ouvido.ultimo.f.put("E agora?"); self.ate(lambda v: len([1 for i, _ in self.pedidos if i == "codex"]) == 2); self.assertEqual([i for i, _ in self.pedidos], ["claude", "codex", "codex"])      # não volta a bater na porta de quem acabou
        self.manda(tipo="fechar"); fim = time.time() + 4; f = os.path.join(self.pasta, "diario")
        while time.time() < fim and not (os.path.isdir(f) and len([1 for x in os.listdir(f) if x.endswith(".jsonl")])): time.sleep(.02)
        time.sleep(.2); l = [json.loads(x) for x in open(os.path.join(f, [x for x in os.listdir(f) if x.endswith(".jsonl")][0]), encoding="utf-8")][0]; self.assertEqual(l["prov"], "codex"); self.assertEqual((l["ia"], l["quem"], l["fim"], len(l["t"]) == len(l["fez"]), l["dura"] > 0), ("modelo-codex", "IA", "feito", True, True)); u = json.load(open(os.path.join(self.pasta, "uso.json"), encoding="utf-8")); self.assertEqual(list(u.values())[0]["codex|m"]["n"], 2)
        r = json.load(open(os.path.join(f, "resumo.json"), encoding="utf-8")); self.assertEqual((list(r.values())[0]["n"], list(r.values())[0]["ia"]), (2, 2)); self.assertNotIn("Resume", json.dumps(r))      # o resumo não guarda o que ela disse

    def test_reserva_que_nao_existe_mais_sai_da_fila(self):
        m = types.SimpleNamespace(cfg={"provedor": "claude", "reservas": ["nao-existe", "codex", "claude"]}); self.assertEqual(mt.Motor._fila(m), ["claude", "codex"]); m.cfg["trocar"] = False; self.assertEqual(mt.Motor._fila(m), ["claude"])

    def test_sem_reserva_ele_avisa_e_para(self):
        self.com_provedores(); self.com_uso(list)
        self.abre(pasta=self.pasta, provedor="claude", reservas=["codex"], trocar=False); Ouvido.ultimo.f.put("Resume esta tela."); r = self.ate(lambda v: v["tipo"] == "responder"); time.sleep(.2); self.assertEqual([i for i, _ in self.pedidos], ["claude"]); self.assertRegex(r["texto"], r"^O limite do Claude acabou, volta às \d\dh\d\d\. Escolha outra IA no painel")

    def test_o_ultimo_limite_visto_aparece_quando_o_provedor_nao_diz(self):
        pv = self.com_provedores(); self.com_uso(list); diz = [[{"nome": "semana", "usado": 63, "renova": int(time.time()) + 900}, {"nome": "5 horas", "usado": 9, "renova": int(time.time()) + 1}]]
        pv.olhar = lambda cfg, p: {"id": p["id"], "estado": "pronto", "porque": "", "plano": "max", "janelas": diz[0], "modelos": []}
        def pergunta():
            self.vistos.clear(); self.manda(tipo="provedores", quais=["claude"]); self.ate(lambda v: v["tipo"] == "provedor"); return [v for v in self.vistos if v["tipo"] == "provedor"][0]
        self.abre(pasta=self.pasta); self.assertNotIn("visto", pergunta()); diz[0] = []; time.sleep(1.2); r = pergunta(); self.assertEqual([j["nome"] for j in r["janelas"]], ["semana"]); self.assertLess(abs(r["visto"] - time.time()), 30)      # a de 5 horas já renovou: o número velho mentiria
        d = json.load(open(os.path.join(self.pasta, "limites.json"), encoding="utf-8")); self.assertEqual(d["claude"]["janelas"][0]["usado"], 63)
        import types; from rasante.motor import Motor; m = types.SimpleNamespace(); m._ainda_vale = lambda q: Motor._ainda_vale(m, q); m.vistos = {"claude": {"em": time.time() - 4000, "janelas": [{"nome": "semana", "usado": 5, "renova": 0}]}, "codex": {"janelas": ["torto"]}}; self.assertEqual((m._ainda_vale("claude"), m._ainda_vale("codex"), m._ainda_vale("nada")), ([], [], []))

    def test_o_painel_pergunta_e_prova(self):
        pv = self.com_provedores(); self.com_uso(list); pv.olhar = lambda cfg, p: {"id": p["id"], "estado": "pronto", "porque": "", "plano": "", "janelas": [{"nome": "semana", "usado": 5, "renova": 0}], "modelos": []}; pv.provar = lambda cfg, i, conta, ao_limite=None: {"id": i, "ok": True, "s": 1.0, "porque": "", "modelo": pv.modelo_de(cfg, pv.um(cfg, i))}
        self.abre(pasta=self.pasta); self.manda(tipo="provedores", quais=["codex"]); self.ate(lambda v: v["tipo"] == "provedor" and v["id"] == "codex"); self.assertEqual({v["id"] for v in self.vistos if v["tipo"] == "provedor"}, {"codex"}); self.manda(tipo="provar", id="codex", modelo="x"); self.assertEqual(self.ate(lambda v: v["tipo"] == "provado")["modelo"], "x"); self.manda(tipo="provedores"); self.ate(lambda v: v["tipo"] == "provedor" and v["id"] == "llamacpp")

    def test_com_uma_pergunta_na_tela_nao_aprende_nada(self):
        self.com_uso(list); self.abre(pasta=self.pasta); self.m.voo.aberta = "qual cliente?"; n = self.m.saber; self.m.digitadas.put("lembra que o cliente é o da rua azul"); time.sleep(.4); self.assertEqual(n.d["recados"], [])

    def test_rotina_pelo_nome_e_o_diario_pela_voz(self):
        self.abre(rotinas="bom dia = abre o youtube; abre o gmail"); Ouvido.ultimo.f.put("Bom dia."); fim = time.time() + 4
        while len(self.abertos) < 2 and time.time() < fim: time.sleep(.02)
        self.assertEqual(self.abertos, [reflexos.SITES["youtube"], reflexos.SITES["gmail"]]); self.manda(tipo="acao", acao="pedido:mostra o diário"); self.ate(lambda v: v == {"tipo": "diario"})

    def test_so_o_fone_sem_fio_desliga_a_escuta(self):
        for n in ("Microfone (Realtek(R) Audio)", "Microfone (HyperX QuadCast)", "Grupo de microfones (AMD Audio", "Mic in at rear panel (Pink)", "Microphone Array"): self.assertFalse(mt.FONE.search(n), n)
        for n in ("Headset (WH-1000XM4 Hands-Free", "Fone de ouvido com microfone (A", "Headset (AirPods Pro)", "Microfone (Galaxy Buds)"): self.assertTrue(mt.FONE.search(n), n)

    def test_fechado_escuta_o_nome_e_aberto_nao(self):
        from rasante import chamado
        vistos, antes = [], (chamado.Chamado, ouvidos.Fala._m, microfone.listar)

        class Falso:
            def __init__(s, fonte, ao_chamar, *a, **k): s.acabou, s.ao_chamar = threading.Event(), ao_chamar; vistos.append(s)
            def iniciar(s): s.ligado = True
            def parar(s): s.ligado = False; s.acabou.set()
        chamado.Chamado, ouvidos.Fala._m, microfone.listar = Falso, 1, lambda: ["Microfone (Realtek)"]
        try:
            self.manda(tipo="config", chamar=True, dormir_min=5); self.assertEqual(self.ate(lambda v: v["tipo"] == "escuta"), {"tipo": "escuta", "ligada": True, "porque": ""}); self.assertEqual(len(vistos), 1); self.abre(chamar=True); self.assertFalse(vistos[0].ligado, "aberto, o microfone é do pedido"); self.manda(tipo="fechar"); fim = time.time() + 6
            while len(vistos) < 2 and time.time() < fim: time.sleep(.02)
            self.assertTrue(vistos[1].ligado, "fechou: volta a escutar o nome"); self.manda(tipo="config", chamar=False); fim = time.time() + 3
            while vistos[1].ligado and time.time() < fim: time.sleep(.02)
            self.assertFalse(vistos[1].ligado); time.sleep(.5); self.assertEqual(len(vistos), 2)
        finally: self.m.cfg["chamar"] = False; self.m._calar(); chamado.Chamado, ouvidos.Fala._m, microfone.listar = antes

    def test_o_pedido_junto_do_chamado_e_feito_ao_abrir(self):
        self.m._chamaram("abre o youtube"); self.ate(lambda v: v == {"tipo": "abrir"}); self.abre(); fim = time.time() + 4
        while not self.abertos and time.time() < fim: time.sleep(.02)
        self.assertEqual((self.abertos, self.m.junto), ([reflexos.SITES["youtube"]], ""))

    def test_pedido_junto_sem_voz_cadastrada_so_abre(self):
        for dito, perfil, vai in (("apaga tudo", None, False), ("abre o youtube e apaga tudo", None, False), ("abre o youtube e clica em enviar", None, False), ("clica em enviar", None, False), ("clica em salvar", [1], True), ("abre o gmail", None, True)):
            m = types.SimpleNamespace(junto=dito, programas=self.m.programas, digitadas=queue.Queue(), _dono=lambda: types.SimpleNamespace(perfil=perfil), canal=types.SimpleNamespace(enviar=lambda *a, **k: None)); mt.Motor._fazer_o_junto(m); self.assertEqual((not m.digitadas.empty(), m.junto), (vai, ""), dito)

    def test_o_titulo_da_aba_que_ele_abriu_e_nao_da_frente(self):
        self.abre(); a = self.m._abrir; Tela.ultima.meu = ""; antes = mt.threading.Timer
        self.m._aprender_titulo("youtube"); time.sleep(4.4); self.assertEqual(self.m.habitos.titulos, {}); Tela.ultima.meu = "Início - YouTube"; self.m._aprender_titulo("youtube"); fim = time.time() + 5
        while not self.m.habitos.titulos and time.time() < fim: time.sleep(.05)
        self.assertIn("youtube", self.m.habitos.titulos)

    def test_cadastro_de_voz_so_com_ele_fechado(self):
        self.abre(); self.m._cadastrar(); self.assertIn("Feche", self.ate(lambda v: v["tipo"] == "cadastro")["texto"]); self.assertIsNone(self.m._dono().perfil)

    def test_abrir_enquanto_fecha_nao_se_perde(self):
        real, vez = self.m.canal.enviar, []

        def enviar(t, **k):                                       # ela aperta o atalho de novo no instante em que ele avisa que fechou
            real(t, **k)
            if t == "fechar" and not vez: vez.append(1); self.m._recado({"tipo": "fechar"}); self.m._recado({"tipo": "abrir"})
        self.m.canal.enviar = enviar; self.abre(); n = Ouvido.ultimo; Tela.ultima.parou.set(); fim = time.time() + 5
        while Ouvido.ultimo is n and time.time() < fim: time.sleep(.02)
        self.assertIsNot(Ouvido.ultimo, n, "abriu de novo")

    def test_procurar_chega_ao_laco_e_o_circulo_novo_tira_o_velho(self):
        self.abre(); self.assertTrue(self.m.voo.quer_achar("procura a multa de março")); self.assertFalse(self.m.voo.quer_achar("abre o youtube")); self.m._avisar("limpar", "desenhos"); self.assertEqual(self.ate(lambda v: v["tipo"] == "limpar"), {"tipo": "limpar", "so": "desenhos"}); self.vistos.clear(); self.m._avisar("limpar", None); self.assertEqual(self.ate(lambda v: v["tipo"] == "limpar"), {"tipo": "limpar"})

    def test_tarefa_longa_nao_e_falta_de_uso(self):
        self.abre(); self.m.cfg["dormir_min"] = 1; self.m.voo.ativo = True; self.m.ultima = time.time() - 600; time.sleep(.3); self.assertFalse([v for v in self.vistos if v["tipo"] == "fechar"]); self.assertLess(time.time() - self.m.ultima, 5)
        self.m.voo.ativo = False; self.m.ultima = time.time() - 600; self.assertIn("falta de uso", self.ate(lambda v: v["tipo"] == "fechar")["texto"])

    def test_o_sim_que_saiu_em_outra_lingua_avisa(self):
        self.abre(); self.m.voo.perguntou, self.m.voo.confirmar = time.perf_counter(), (1, 2); self.m._barrou("língua"); self.assertIn("Diga «pode»", self.ate(lambda v: v["tipo"] == "recado")["texto"]); self.m.voo.confirmar = None

    def test_a_pergunta_deixa_a_conferencia_dura(self):
        self.abre(); d = Ouvido.ultimo.k["decisivo"]; self.assertFalse(d()); self.m.voo.perguntou, self.m.voo.aberta = time.perf_counter(), "Posso?"; self.assertTrue(d(), "a pergunta da IA também"); self.m.voo.aberta = ""; self.m.voo.perguntou, self.m.voo.confirmar = time.perf_counter(), (1, 2); self.assertTrue(d()); self.m.voo.confirmar = None

    def test_troca_de_ia_falando_vale_ja_no_proximo_pedido(self):
        self.abre(); abriu = []; antes = mt.provedores.Revezamento; self.addCleanup(setattr, mt.provedores, "Revezamento", antes); mt.provedores.Revezamento = lambda fila, *a: abriu.append(fila[0]) or types.SimpleNamespace(vivo=lambda: True, fechar=lambda: None, renovar=lambda *a: None); era = self.m.cerebro, self.m.com_ia, self.m.voo; self.m.cerebro = types.SimpleNamespace(vivo=lambda: True, fechar=lambda: None); self.m.com_ia = "outra"; self.m.voo = types.SimpleNamespace(confirmar=None, aberta="", ativo=False, cerebro=None, parar=era[2] and era[2].parar)
        self.assertTrue(self.m._trocou_a_ia("usa o Opus com esforço alto")); self.assertEqual((self.m.cfg["modelo"], self.m.cfg["esforcos"]), ("claude-opus-5-5", {"claude|claude-opus-5-5": "high"})); e = self.ate(lambda v: v["tipo"] == "escolheu"); self.assertEqual(e["cfg"]["modelo"], "claude-opus-5-5"); self.assertIn("Opus 5.5, esforço alto", self.ate(lambda v: v["tipo"] == "recado")["texto"]); self.assertEqual(abriu, ["claude"]); self.assertIs(self.m.voo.cerebro, self.m.cerebro); self.m._ia_em_dia(); self.assertEqual(len(abriu), 1, "sem mudança, a mesma conversa"); self.assertFalse(self.m._trocou_a_ia("abre o Maps")); self.m.cerebro, self.m.com_ia, self.m.voo = era

    def test_so_a_voz_dela_quando_ha_cadastro(self):
        self.abre(); self.assertIsNone(Ouvido.ultimo.k["outra"]); d = self.m._dono(); d.perfil = [1]; self.assertIsNotNone(self.m._outra()); self.m.cfg["so_eu"] = False; self.assertIsNone(self.m._outra())


if __name__ == "__main__":
    unittest.main()
