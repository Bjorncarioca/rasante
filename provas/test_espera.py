"""Quem espera a tela carregar é o programa, não a IA. python -X utf8 -m unittest provas/test_espera.py"""
import os, sys, threading, time, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
from rasante import telas, travas
from rasante.voo import Voo
from test_base import Falso, Ia


def tela(cheia=True, roda=None, filme=None, cor=230):
    """Uma miniatura de página. `roda`: o ângulo da rodinha de carregar; `filme`: um quadro de vídeo, grande."""
    im = Image.new("L", (160, 100), 255); d = ImageDraw.Draw(im); d.rectangle((0, 0, 160, 9), fill=60); d.rectangle((0, 95, 160, 100), fill=30)
    if cheia:
        for y in range(16, 90, 6): d.rectangle((10, y, 10 + (y * 37) % 120, y + 3), fill=cor - 190 if y % 12 else cor - 120)
    if roda is not None: d.pieslice((72, 46, 86, 60), roda, roda + 120, fill=0)
    if filme is not None: d.rectangle((20, 20, 140, 80), fill=(filme * 53) % 256)
    return im


class Filme:
    """A tela ao longo do tempo: [(até que segundo, função do tempo → miniatura)]."""
    def __init__(self, *cenas): self.cenas, self.t0, self.vezes = cenas, time.perf_counter(), 0
    def __call__(self, idade=0.0):
        t = time.perf_counter() - self.t0; self.vezes += 1
        return "foto", next((f for ate, f in self.cenas if t < ate), self.cenas[-1][1])(t)


velha, nova, branca = (lambda t: tela(cor=250)), (lambda t: tela(cor=200, roda=90)), (lambda t: tela(False)); rodinha = lambda t: tela(False, roda=int(t * 600) % 360); video = lambda t: tela(filme=int(t * 24))


class Espera(unittest.TestCase):
    def mede(self, filme, *a, **k):
        t0 = time.perf_counter(); r = telas.aguardar(filme, velha(0), *a, **k); return r, time.perf_counter() - t0

    def test_volta_assim_que_a_pagina_chega(self):
        r, t = self.mede(Filme((.6, velha), (9, nova))); self.assertTrue(r); self.assertLess(t, 1.15); self.assertGreater(t, .75)

    def test_pagina_em_branco_nao_e_pagina(self):
        r, t = self.mede(Filme((.2, velha), (1.5, branca), (9, nova))); self.assertTrue(r); self.assertGreater(t, 1.5); self.assertLess(t, 2.1)

    def test_a_rodinha_girando_ainda_e_carregamento(self):
        r, t = self.mede(Filme((2.4, rodinha), (9, nova))); self.assertTrue(r); self.assertGreater(t, 2.4); self.assertLess(t, 3)

    def test_rodinha_que_nao_acaba_tem_teto(self):
        r, t = self.mede(Filme((99, rodinha))); self.assertTrue(r); self.assertLess(t, 4.4)

    def test_video_nao_prende(self):
        r, t = self.mede(Filme((99, video))); self.assertTrue(r); self.assertLess(t, 2.4)

    def test_tela_parada_volta_no_tempo_pedido(self):
        r, t = self.mede(Filme((99, velha)), 1.0); self.assertFalse(r); self.assertLess(t, 1.3); self.assertGreaterEqual(t, 1)

    def test_larga_na_hora(self):
        t0 = time.perf_counter(); r, t = self.mede(Filme((99, rodinha)), 3, lambda: time.perf_counter() - t0 > .4); self.assertLess(t, .7)


class Assentada(unittest.TestCase):
    def mede(self, filme, base, espera=1.2, maximo=2.5):
        t0 = time.perf_counter(); j, m = telas.assentada(filme, base, espera, maximo); return m, time.perf_counter() - t0

    def test_nao_entrega_a_pagina_pela_metade(self):
        m, t = self.mede(Filme((.15, velha), (.7, branca), (9, nova)), velha(0)); self.assertFalse(telas.mudou(m, nova(0), .35)); self.assertLess(t, 1.3)

    def test_detalhe_continua_rapido(self):
        um = lambda t: tela(cor=250, roda=10); m, t = self.mede(Filme((99, um)), velha(0)); self.assertLess(t, .25)

    def test_pagina_que_fica_branca_tem_teto(self):
        m, t = self.mede(Filme((99, branca)), velha(0)); self.assertLess(t, 2.8)


    def test_o_tempo_da_foto_conta_no_compasso(self):
        """Com foto de 50 ms, somar a pausa dava 110 ms por quadro; a tela que já parou levava o dobro para ser entregue (19/12/2026)."""
        f = Filme((99, nova)); lenta = lambda idade=0.0: (time.sleep(.05), f())[1]; m, t = self.mede(lenta, velha(0)); self.assertLess(t, .36); self.assertGreaterEqual(f.vezes, 4, "página nova ainda pede três quadros iguais")

    def test_avisa_quando_a_tela_para_e_se_ela_volta_a_mexer(self):
        disse = []; pisca = lambda t: tela(cor=200 if t < .35 else 120, roda=90); telas.assentada(Filme((.15, velha), (9, pisca)), velha(0), 1.2, 2.5, calmou=lambda q: disse.append(q)); self.assertIn(None, disse, "parou, e trocou de novo"); self.assertIsNotNone(disse[-1]); self.assertGreater(disse[-1], disse[0])


class Adiante(unittest.TestCase):
    """«clicar Configurações» e «entrar Privacidade» na mesma resposta: o segundo espera a tela nova, sem outra pergunta à IA (19/12/2026)."""
    def voar(self, aparece, *acoes, rotulo="Abrir"):
        t = Falso(rotulo); t.vezes, t.nasceu = 0, None; antes = t.clicar
        def clicar(x, y, v=1): t.nasceu = t.nasceu or time.perf_counter(); t.rotulo = lambda x, y: {"texto": "Privacidade" if t.vezes else rotulo, "senha": False}; antes(x, y, v)
        def visivel(n, adotar=True): t.vezes += 1; return ("Privacidade", 10, 20, 40, 10) if t.nasceu and time.perf_counter() - t.nasceu > aparece and n == "Privacidade" else None
        t.clicar, t.visivel, t.numerar = clicar, visivel, lambda d=0: ""; ia = Ia(list(acoes), {"acao": "pronto", "diz": "fim"}); f = [["abre a privacidade"]]; v = Voo(t, ia, lambda: [(x, True) for x in (f.pop(0) if f else [])], lambda q, d: None); v.voar(lambda: not f); return t, ia

    CLICA, ENTRA = {"acao": "clicar", "x": 5, "y": 5, "alvo": "Abrir"}, {"acao": "entrar", "alvo": "Privacidade"}

    def test_espera_a_tela_nova_e_segue_sem_perguntar(self):
        t, ia = self.voar(.5, self.CLICA, self.ENTRA); self.assertEqual(t.feito, ["clique", "clique"]); self.assertEqual(len(ia.ouviu), 2, "o pedido e o fim: nenhuma pergunta no meio"); self.assertIn("cliquei em «Privacidade»", ia.ouviu[1])

    def test_nao_apareceu_para_ali_e_conta(self):
        t0 = time.perf_counter(); t, ia = self.voar(99, self.CLICA, self.ENTRA, {"acao": "digitar", "texto": "perdido"}); self.assertEqual(t.feito, ["clique"], "o que vinha depois não se faz"); self.assertIn("não há nesta página", ia.ouviu[1]); self.assertLess(time.perf_counter() - t0, 4.5)


class NoLaco(unittest.TestCase):
    def voo(self, ia, aguarda, falas=("entra no portal",), **k):
        f = [[x] for x in falas[:1]]; tela = Falso("Entrar"); tela.pedidos = []
        def aguardar(minimo, largar): tela.pedidos.append(minimo); return aguarda(minimo, largar)
        tela.aguardar = aguardar; v = Voo(tela, ia, lambda: [(x, False) for x in (f.pop(0) if f else [])], lambda q, d: None, **k); v._filas = f; return v, tela, f

    def test_a_ia_sabe_se_a_tela_mudou(self):
        e = {"acao": "esperar", "segundos": 1}; ia = Ia(e, {"acao": "pronto", "diz": "ok"}); v, tela, f = self.voo(ia, lambda m, l: True); v.voar(lambda: not f); self.assertIn("a tela mudou", ia.ouviu[1]); self.assertEqual(tela.pedidos, [1])

    def test_parada_tres_vezes_nao_e_carregamento(self):
        e = {"acao": "esperar", "segundos": 1}; ia = Ia(e, e, e, {"acao": "pronto", "diz": "ok"}); v, tela, f = self.voo(ia, lambda m, l: False); v.voar(lambda: not f)
        self.assertEqual(tela.pedidos, [1, 2, 3]); self.assertNotIn("não é carregamento", ia.ouviu[2]); self.assertIn("não é carregamento", ia.ouviu[3])

    def test_falou_no_meio_da_espera_ele_ouve(self):
        e = {"acao": "esperar", "segundos": 1}; ia = Ia(e, {"acao": "pronto", "diz": "ok"})
        largou = []                                           # o laço engole erro de dentro dele: a conta se faz fora
        def aguarda(m, largar): f.append(["agora clica em sair"]); t0 = time.perf_counter(); largou.append((largar(), time.perf_counter() - t0 < .2)); return False
        v, tela, f = self.voo(ia, aguarda); v.voar(lambda: not f); self.assertEqual(largou, [(True, True)]); self.assertIn("agora clica em sair", ia.ouviu[1])

    def test_esperar_depois_do_clique_nao_espera_duas_vezes(self):
        for mudou, pedidos in ((True, []), (False, [1])):
            c, e = {"acao": "clicar", "x": 5, "y": 5, "alvo": "Entrar"}, {"acao": "esperar", "segundos": 1}; ia = Ia([c, e], {"acao": "pronto", "diz": "ok"}); v, tela, f = self.voo(ia, lambda m, l: True); tela.fez_efeito = lambda s=0: mudou
            v.voar(lambda: not f); self.assertEqual((tela.feito, tela.pedidos, len(ia.ouviu)), (["clique"], pedidos, 2))


class Metade(unittest.TestCase):
    """«abre os pedidos e mostra o da Bia»: um clique e «pronto» não é o pedido inteiro (19/12/2026)."""
    C, E, P = {"acao": "clicar", "x": 5, "y": 5, "alvo": "Entrar"}, {"acao": "entrar", "alvo": "Entrar"}, lambda s, d="": {"acao": "pronto", "diz": d}

    def voar(self, fala, *ia, **k):
        t = Falso("Entrar"); t.visivel = lambda n, adotar=True: ("Entrar", 10, 20, 40, 10); f, dito = [[fala]], []; ia = Ia(*ia); v = Voo(t, ia, lambda: [(x, True) for x in (f.pop(0) if f else [])], lambda q, d: q == "diz" and dito.append(d), **k)
        v.habitos = self.h = type("H", (), {"aprendeu": [], "caminho": lambda s, *a: None, "achar": lambda s, *a: None, "aprender": lambda s, *a: s.aprendeu.append(a), "__getattr__": lambda s, n: lambda *a, **k: None})(); v.voar(lambda: not f); return t, ia, dito

    def test_conta_o_que_ela_pediu(self):
        for fala, n in (("abre os pedidos, depois abre o pedido da Bia e mostra a nota fiscal dela", 3), ("vai em configurações, entra em privacidade e desativa o histórico", 3), ("clica em Salvar", 1), ("abre o relatório de vendas e me fala o total do mês", 2),
                        ("cadastra um cliente novo: nome João Silva, e-mail joao@exemplo.com, cidade Belo Horizonte, e salva", 2), ("escreve João, Maria e José", 1), ("por favor abre o e-mail", 1), ("obrigado", 0), ("open settings and turn off history", 2), ("", 0)):
            self.assertEqual(travas.passos(fala), n, fala)

    def test_parou_no_primeiro_passo_olha_de_novo(self):
        t, ia, dito = self.voar("abre os pedidos e clica no da Bia", [self.C, self.P()], self.C, self.P("Abri o da Bia.")); self.assertEqual((t.feito, dito), (["clique", "clique"], ["Abri o da Bia."])); self.assertIn("mais de uma coisa", ia.ouviu[1]); self.assertEqual(self.h.aprendeu, [], "meia tarefa não vira atalho")

    def test_pediu_para_ouvir_e_ele_ia_calar(self):
        t, ia, dito = self.voar("abre o relatório e me fala o total", [self.C, self.E, self.P()], self.P("O total é 9 mil.")); self.assertEqual(dito, ["O total é 9 mil."]); self.assertIn("pediu para ouvir", ia.ouviu[1])

    def test_uma_coisa_so_nao_gasta_outra_pergunta(self):
        t, ia, dito = self.voar("clica em entrar", [self.C, self.P("Pronto.")]); self.assertEqual((len(ia.ouviu), dito), (1, ["Pronto."]))

    def test_so_uma_vez_por_pedido(self):
        t, ia, dito = self.voar("abre os pedidos e mostra o da Bia", [self.C, self.P()], [self.E, self.P("Já está.")]); self.assertEqual((len(ia.ouviu), dito), (2, ["Já está."]))

    def test_abrir_ja_na_pesquisa_vale_pelas_duas(self):
        for url, n in (("https://www.youtube.com/results?search_query=gatos", 1), ("https://www.youtube.com", 2)):
            t, ia, dito = self.voar("abre o YouTube e procura gatos", [{"acao": "abrir", "o_que": url}, self.P("Aí estão.")], self.P("Aí estão."), abrir=lambda *a, **k: ""); self.assertEqual((len(ia.ouviu), dito), (n, ["Aí estão."]), url)


if __name__ == "__main__":
    unittest.main()
