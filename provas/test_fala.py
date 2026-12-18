"""A voz dele e a coleta da voz dela: o que se diz, quando se cala, e a leitura guiada inteira com um microfone de mentira.   .venv/Scripts/python -X utf8 provas/test_fala.py"""
import base64, hashlib, io, json, os, queue, sys, tempfile, threading, time, types, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from rasante import fala as f, microfone, motor as mt, ouvidos, vozes
T = 16000


class Texto(unittest.TestCase):
    def test_numeros_como_se_fala(self):
        for t, e in (("São 3 itens: às 9h30, e às 14h, e 21:00", "São três itens: às nove e meia, e às catorze horas, e vinte e uma horas."), ("R$ 1.234,56", "mil duzentos e trinta e quatro reais e cinquenta e seis centavos."), ("R$ 2.000.000", "dois milhões de reais."), ("em 1/5/2026", "em primeiro de maio de dois mil e vinte e seis."), ("12,05% de 1.500 m²", "doze vírgula zero cinco por cento de mil e quinhentos metros quadrados."),
                     ("101 e 1100 e 21", "cento e um e mil e cem e vinte e um."), ("0800", "zero oito zero zero."), ("30/40 é 3/4", "trinta/quarenta é três de abril."), ("às 1h15", "às uma e quinze."), ("R$ 0,50", "cinquenta centavos."), ("R$ 1,00", "um real.")):
            self.assertEqual(f.dizivel(t), e, t)
        self.assertEqual(f.extenso(1_000_001), "um milhão e um"); self.assertEqual(f.extenso(200, True), "duzentas"); self.assertEqual(f.extenso(2_500_300), "dois milhões quinhentos mil e trezentos"); self.assertEqual(f.extenso(-4), "menos quatro")

    def test_marca_de_texto_nao_se_le(self):
        self.assertEqual(f.dizivel("**Oi** «Ana» 🎉\n- um\n- dois\n# Fim", False), "Oi Ana.\num.\ndois.\nFim."); self.assertEqual(f.dizivel("veja https://www.x.com.br/a?b=1 ou [aqui](http://y.com)", False), "veja x ponto com ponto br ou aqui."); self.assertEqual(f.dizivel("| a | b |\n|---|---|\n| c | d |", False), "a, b.\nc, d."); self.assertEqual(f.dizivel("Aperte Ctrl + Shift", False), "Aperte Control mais Shift."); self.assertEqual(f.dizivel("```\ncodigo\n```", False), "")

    def test_um_folego_por_vez(self):
        p = f.frases("Oi. " + "palavra " * 90 + "fim."); self.assertTrue(all(len(x) <= 220 for x in p)); self.assertEqual(" ".join(p).split(), ("Oi. " + "palavra " * 90 + "fim.").split()); self.assertEqual(f.frases("Abri o Opera. O que mais?", junta=0), ["Abri o Opera.", "O que mais?"]); self.assertEqual(f.frases("Abri o Opera. O que mais?"), ["Abri o Opera. O que mais?"]); self.assertEqual(f.frases("x" * 500)[0], "x" * 220); self.assertEqual(f.frases("  "), [])

    def test_diz_o_que_foi_feito(self):
        self.assertEqual(f.do_feito(["abri Opera"]), "Abri o Opera para você. Qual é o próximo passo?"); self.assertEqual(f.do_feito(["abri Gmail", "abri Agenda", "abri Gmail"], 1), "Abri o Gmail e a Agenda para você. O que mais?"); self.assertTrue(f.do_feito(["abri x.com, com a confirmação dela"]).startswith("Abri o x.com para você.")); self.assertTrue(f.do_feito(["cliquei em «Salvar»"]).startswith("Cliquei em Salvar."))
        for q in ("rolei 5 linhas", "apertei PageDown", "copiei a foto da tela", "minimizei a janela", "abri o diário"): self.assertEqual(f.do_feito([q]), "", q); self.assertNotEqual(f.do_feito([q], 0, True), "", q)
        self.assertEqual(f.do_feito([]), "")


class Voz:                                                     # 0,2 s de som por palavra
    def __init__(self): self.fez, self.cai, self.demora = [], set(), 0
    def lista(self): return [{"id": "sistema:Ana", "nome": "Ana", "diz": "", "lingua": "pt-BR", "de": "sistema"}, {"id": "sistema:Zira", "nome": "Zira", "diz": "", "lingua": "", "de": "sistema"}]
    def fazer(self, nome, texto, rapidez):
        time.sleep(self.demora)
        if nome in self.cai: raise RuntimeError("acabou o crédito")
        self.fez.append((nome, texto, rapidez)); return np.ones(int(2000 * len(texto.split())), np.int16), 10000


class Fala(unittest.TestCase):
    def setUp(self):
        self.saiu, self.cfg, self.v = [], {}, Voz(); self.b = f.Boca(lambda t, **k: self.saiu.append((t, k)), lambda: self.cfg); self.b.do_sistema = self.v; self.b.casa = types.SimpleNamespace(lista=list); os.environ.pop("RASANTE_VOZ_ABERTA", 0); self.cfg["pasta"] = tempfile.mkdtemp()

    def ate(self, q, s=3):
        fim = time.time() + s
        while not q() and time.time() < fim: time.sleep(.01)
        self.assertTrue(q(), self.saiu)

    def test_fala_em_pedacos_e_sabe_quando_acabou(self):
        n = self.b.dizer("Um dois três. " * 12); self.assertTrue(self.b.falando()); self.ate(lambda: self.saiu and self.saiu[-1][1].get("fim")); ps = [k for t, k in self.saiu]; self.assertGreater(len(ps), 1); self.assertEqual({p["id"] for p in ps}, {n}); self.assertEqual([p["fim"] for p in ps], [False] * (len(ps) - 1) + [True]); self.assertEqual(len(base64.b64decode(ps[0]["som"])) % 2, 0); self.assertEqual(self.v.fez[0][0], "Ana", "sem escolher, vale a voz em português do sistema")
        self.assertTrue(self.b.falando()); self.assertFalse(self.b.espere(n, 0)); self.b.tocou(n); self.assertTrue(self.b.espere(n, 0)); time.sleep(.3); self.assertFalse(self.b.falando(), "a tela avisou que acabou de tocar")

    def test_calar_e_na_hora_e_vale_para_a_fila(self):
        self.v.demora = .15; a, b = self.b.dizer("Primeira coisa."), self.b.dizer("Segunda coisa."); time.sleep(.05); self.b.calar(); self.assertFalse(self.b.falando()); self.assertTrue(self.b.espere(b, 0)); time.sleep(.5); self.assertEqual([t for t, _ in self.saiu], ["calar"]); c = self.b.dizer("Terceira."); self.ate(lambda: self.saiu[-1][0] == "falar" and self.saiu[-1][1]["id"] == c)
        self.b.calar(); n = len(self.saiu); self.b.calar(); self.assertEqual(len(self.saiu), n, "já calada, não avisa de novo")

    def test_a_voz_escolhida_caiu(self):
        self.cfg["voz_dele"] = "sistema:Cara"; self.v.cai = {"Cara"}; self.b.dizer("Oi."); self.ate(lambda: self.saiu); self.assertEqual((self.saiu[0][1]["erro"], self.v.fez[0][0]), ("acabou o crédito", "Ana")); self.b.dizer("Olá."); self.ate(lambda: len(self.saiu) > 1); self.assertNotIn("erro", self.saiu[1][1], "avisa uma vez só"); self.v.cai = {"Cara", "Ana"}; n = self.b.dizer("De novo."); self.ate(lambda: len(self.saiu) > 2); self.assertEqual((self.saiu[2][1]["som"], self.saiu[2][1]["fim"]), ("", True)); self.assertTrue(self.b.espere(n, 1))

    def test_frase_repetida_nao_se_faz_de_novo(self):
        for _ in range(3): self.b.dizer("Captei.")
        self.ate(lambda: len(self.saiu) == 3); self.assertEqual(len(self.v.fez), 1); self.b.dizer("Captei.", rapidez=1.5); self.ate(lambda: len(self.saiu) == 4); self.assertEqual(self.v.fez[-1][2], 1.5)

    def test_lista_junta_as_origens_e_uma_que_falha_nao_esconde_as_outras(self):
        l = self.b.lista(); self.assertEqual([v["nome"] for v in l["vozes"]], ["Ana", "Zira"]); self.assertEqual((l["padrao"], l["aberta"]["tem"], l["elevenlabs"], l["erros"]), ("sistema:Ana", False, False, {}))
        class R(io.BytesIO):
            def __enter__(s): return s
            def __exit__(s, *a): pass
        ped = []; self.cfg["chaves"] = {"elevenlabs": "k1"}; self.b.abrir = lambda r, timeout=0: ped.append(r) or R(json.dumps({"voices": [{"voice_id": "abc123XYZ", "name": "Corvo", "labels": {"gender": "male"}}, {"voice_id": "../x", "name": "mau"}]}).encode() if r.full_url.endswith("voices") else b"\x01\x00" * 50); l = self.b.lista(); self.assertEqual([v["id"] for v in l["vozes"] if v["de"] == "elevenlabs"], ["elevenlabs:abc123XYZ"])
        self.b.dizer("São 3 reais.", voz="elevenlabs:abc123XYZ"); self.ate(lambda: self.saiu); c = json.loads(ped[-1].data); self.assertEqual((c["text"], c["language_code"], ped[-1].get_header("Xi-api-key")), ("São 3 reais.", "pt", "k1")); self.b.abrir = lambda *a, **k: (_ for _ in ()).throw(OSError("sem rede")); self.assertEqual((self.b.lista()["erros"], len(self.b.lista()["vozes"])), ({"elevenlabs": "sem rede"}, 2))

    def test_baixar_confere_e_continua_de_onde_parou(self):
        velhos = f.Aberta.ARQUIVOS; self.addCleanup(setattr, f.Aberta, "ARQUIVOS", velhos); dados = {"a/um.bin": b"um" * 9, "dois.bin": b"dois"}; f.Aberta.ARQUIVOS = {k: hashlib.sha256(v).hexdigest() for k, v in dados.items()}; ped = []
        class R(io.BytesIO):
            def __enter__(s): return s
            def __exit__(s, *a): pass
        ruim = {"dois.bin"}; self.b.abrir = lambda r, timeout=0: ped.append(r.full_url.split("/")[-1]) or R(b"trocado" if r.full_url.endswith("dois.bin") and ruim else dados["a/um.bin" if "um.bin" in r.full_url else "dois.bin"]); av = []; self.b.baixar(lambda p, porque: av.append((p, porque))); self.assertEqual(av[-1][0], -1); self.assertIn("diferente do original", av[-1][1]); self.assertFalse(self.b.aberta().tem()); self.assertEqual([p.name for p in self.b.pasta().rglob("*.*") if p.is_file()], ["um.bin"], "o que veio errado não fica")
        ruim.clear(); ped.clear(); av.clear(); self.b.baixar(lambda p, porque: av.append((p, porque))); self.assertEqual((ped, av[-1]), (["dois.bin"], (100, ""))); self.assertTrue(self.b.aberta().tem())

    def test_ela_fala_por_cima(self):
        calou = []; nota = [.2]; p = f.PorCima(lambda x: nota[0], lambda b: .9, lambda: calou.append(1)); b = np.zeros(320, np.float32); self.assertTrue(all(p(b) is None for _ in range(120))); self.assertEqual(calou, [], "a voz dele na caixa de som não o interrompe"); nota[0] = .6; r = [x for _ in range(20) if (x := p(b)) is not None]; self.assertEqual((len(r), len(calou)), (1, 1)); self.assertGreater(len(r[0]), T)
        q = f.PorCima(lambda x: .9, lambda b: .1, lambda: calou.append(2)); self.assertTrue(all(q(b) is None for _ in range(200)), "batida e teclado não são voz")


class Mic:
    """Lê o que a prova manda: cada item é uma frase lida (com a assinatura dela), ou None = fica calada."""
    roteiro, agora, aberto = [], None, 0

    def __init__(self, nome=""): pass
    def iniciar(self): Mic.aberto += 1; self.fila = []
    def encerrar(self): Mic.aberto -= 1
    def ler(self, espera=.1):
        if self.m.boca.falando(): self.ouviu_ele = True; time.sleep(.001); return np.zeros(320, np.float32)
        if not self.fila and Mic.roteiro:
            x = Mic.roteiro.pop(0); Mic.agora = x
            if x: self.fila = [np.full(320, x.get("alto", .2), np.float32) * np.where(np.arange(320) % 8 < 4, 1, -1).astype(np.float32)] * int(x.get("s", 2) * 50) + [np.zeros(320, np.float32)] * 50
        time.sleep(.0004); return self.fila.pop(0) if self.fila else np.zeros(320, np.float32)


class Coleta(unittest.TestCase):
    F = ["primeira frase bem comprida", "segunda frase tambem grande", "terceira leitura deste roteiro", "quarta coisa para dizer agora"]

    def setUp(self):
        troca = lambda o, n, v: (self.addCleanup(setattr, o, n, getattr(o, n)), setattr(o, n, v)); self.saiu = []; m = self.m = mt.Motor.__new__(mt.Motor); self.pasta = tempfile.mkdtemp(); m.cfg = {"pasta": self.pasta}; m.sair, m.aberto = threading.Event(), threading.Event(); m.chamado = m.dono = m.tela = None; m.vez_fala, m.feitos, m.dito_no_cartao, m.quer_cad = 0, [], "", None
        m.canal = types.SimpleNamespace(enviar=lambda t, **k: (self.saiu.append((t, k)), t == "falar" and k["fim"] and m.boca.tocou(k["id"]))); m.boca = f.Boca(m.canal.enviar, lambda: m.cfg); m.boca.do_sistema = v = Voz(); self.v = v; v.fazer = lambda nome, t, r: (v.fez.append(t), (np.ones(40, np.int16), 10000))[1]
        Mic.m, Mic.roteiro, Mic.aberto = m, [], 0; troca(microfone, "Microfone", Mic); troca(vozes, "Gente", lambda: lambda b: .95 if abs(b).max() > .001 else .02); troca(ouvidos.Fala, "escrever", classmethod(lambda c, x: Mic.agora["t"])); troca(vozes.Dono, "assinatura", classmethod(lambda c, x: (lambda v: v / np.linalg.norm(v))(np.eye(1, 192, 0, np.float32)[0] + np.array(Mic.agora.get("v", 0), np.float32) * np.eye(1, 192, 1, np.float32)[0])))
        # a assinatura é a do som, não a do momento: cada altura de som é uma pessoa
        vozes.Dono.assinatura = classmethod(lambda c, x: np.eye(1, 192, int(round(float(np.abs(x).max()) * 10)), np.float32)[0])

    def fases(self): return [(k["fase"], k.get("i")) for t, k in self.saiu if t == "cadastro"]
    def le(self, *i, **k): return [{"t": self.F[j], **k} for j in i]
    def roda(self, **k): self.m._cadastrar({"frases": self.F, **k}); return self.fases()

    def test_diz_ouve_confirma_e_passa_a_proxima(self):
        Mic.roteiro = self.le(0, 1, 2, 3); fs = self.roda(); self.assertEqual([x for x in fs if x[0] == "captei"], [("captei", i) for i in range(4)]); self.assertEqual(fs[:5], [("dizendo", 0), ("ouvindo", 0), ("conferindo", 0), ("captei", 0), ("dizendo", 1)]); self.assertEqual(fs[-2:], [("aprendendo", 4), ("pronto", 4)]); self.assertEqual([x.strip(".") for x in self.v.fez if x.strip(".") in self.F], self.F, "a ave diz cada frase"); self.assertIn("Pronto: aprendi a sua voz.", self.v.fez); self.assertIsNotNone(self.m._dono().perfil); self.assertTrue(os.path.exists(os.path.join(self.pasta, "voz.json"))); self.assertEqual(Mic.aberto, 0); self.assertTrue(any(t == "nivel" and k["volume"] > .1 for t, k in self.saiu), "a onda segue o som dela")

    def test_amostra_ruim_se_repete_e_diz_por_que(self):
        Mic.roteiro = [{"t": self.F[0], "s": 1}, {"t": "outra coisa completamente"}, *self.le(0, 1), {"t": self.F[2], "alto": .6}, *self.le(2, 3)]; fs = self.roda(); t = [k["texto"] for n, k in self.saiu if n == "cadastro" and k["fase"] == "de-novo"]; self.assertEqual(len(t), 3); self.assertIn("Ouvi pouco", t[0]); self.assertIn("outras palavras", t[1]); self.assertIn("outra voz", t[2]); self.assertEqual(fs[-1], ("pronto", 4)); self.assertTrue(all(x in self.v.fez for x in t), "o erro também é dito")

    def test_calada_ele_lembra_e_depois_solta_o_microfone_sem_perder_nada(self):
        self.m.LEMBRA = .25; Mic.roteiro = [*self.le(0, 1), None]; fs = self.roda(); self.assertEqual(sum(a == "espera" for a, _ in fs), 3); self.assertEqual(fs[-1], ("parado", 2)); self.assertEqual(Mic.aberto, 0); self.assertIsNone(self.m._dono().perfil); self.saiu.clear(); Mic.roteiro = self.le(2, 3); fs = self.roda(continuar=True); self.assertEqual([x for x in fs if x[0] == "captei"], [("captei", 2), ("captei", 3)], "continua de onde parou"); self.assertEqual(fs[-1], ("pronto", 4))

    def test_repetir_uma_no_meio_e_parar(self):
        self.m.LEMBRA = 9; Mic.roteiro = [*self.le(0, 1), None]; l = threading.Thread(target=self.roda, daemon=True); l.start(); fim = time.time() + 5
        while ("ouvindo", 2) not in self.fases() and time.time() < fim: time.sleep(.005)
        Mic.roteiro = self.le(0); self.m.quer_cad.put(("repetir", 0)); fim = time.time() + 5
        while self.fases().count(("captei", 0)) < 2 and time.time() < fim: time.sleep(.005)
        self.assertEqual(self.fases().count(("captei", 0)), 2)
        while self.fases()[-1] != ("ouvindo", 2) and time.time() < fim: time.sleep(.005)
        self.assertEqual(self.fases()[-1], ("ouvindo", 2), "depois de repetir, volta para a que faltava"); self.m.quer_cad.put(("parar", None)); l.join(3); self.assertEqual(self.fases()[-1], ("parado", 2)); self.assertFalse(self.m.gravando_voz)

    def test_sem_microfone_diz_o_que_fazer(self):
        def nao(*a): raise OSError("nada")
        microfone.Microfone = nao; self.assertEqual(self.roda()[-1], ("erro", None)); fim = time.time() + 2
        while not self.v.fez and time.time() < fim: time.sleep(.01)
        self.assertIn("liberado", self.v.fez[-1]); self.assertFalse(self.m.gravando_voz)

    def test_respostas_faladas_so_se_ela_quis(self):
        m = self.m; m.boca.dizer = lambda t, *a, **k: self.v.fez.append(t); m._estado = lambda *a: None; m.diario = types.SimpleNamespace(fez=lambda *a: None, marcar=lambda **k: None, aberto=None); m.estado = "x", 0
        def conta(*ev): self.v.fez.clear(); [m._contar(*e) for e in ev]; return self.v.fez[:]
        self.assertEqual(conta(("agiu", "abri Opera"), ("diz", "")), []); m.cfg["falar"] = True; m.vez_fala = 0; self.assertEqual(conta(("agiu", "abri Opera"), ("diz", "")), [], "fez o que ela mandou: não conta, ela está vendo"); self.assertEqual(conta(("agiu", "abri Opera"), ("diz", "Pronto, o Opera está aberto.")), []); m.fala_dela = "quando vence a multa"; self.assertEqual(conta(("agiu", "cliquei em «X»"), ("diz", "A multa vence dia 5. Quer que eu abra?")), ["A multa vence dia 5."]); m.fala_dela = "";
        m.cfg["falar_tudo"] = True; self.assertEqual(conta(("agiu", "abri Opera"), ("diz", "")), ["Abri o Opera para você. Qual é o próximo passo?"], "quem escolheu ouvir tudo ouve tudo"); m.cfg["falar_tudo"] = False; self.assertEqual(conta(("diz", "")), [], "o feito de antes não volta")
        self.assertEqual(conta(("agiu", "rolei 3 linhas"), ("diz", "")), []); m.cfg["acessivel"] = True; self.assertEqual(conta(("agiu", "rolei 3 linhas"), ("diz", "")), ["Rolei 3 linhas."]); m.cfg["acessivel"] = False; self.assertEqual(conta(("pergunta", "Isso envia «Oi». Posso?")), ["Isso envia «Oi». Posso?"]); self.assertEqual(conta(("pergunta_aberta", "Qual deles?")), ["Qual deles?"]); self.assertEqual(conta(("parou", "")), ["Parei."])
        longo = "Uma frase do resumo que é bem comprida para caber sozinha aqui. " * 14; r = conta(("escrever", {"texto": longo, "fim": True}), ("diz", ""))[0]; self.assertLess(len(r), 110); m.cfg["acessivel"] = True; self.assertEqual(conta(("escrever", {"texto": longo, "fim": True}), ("diz", "")), [longo], "quem não vê a tela ouve tudo")


if __name__ == "__main__":
    unittest.main()
