"""Quem espera a tela carregar é o programa, não a IA. python -X utf8 -m unittest provas/test_espera.py"""
import os, sys, threading, time, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
from rasante import telas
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


if __name__ == "__main__":
    unittest.main()
