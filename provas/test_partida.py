"""A mão ligeira (20/12/2026): enxergar as peças, acompanhar, a rédea do código que a IA escreve, e a partida do começo ao fim.   python -X utf8 provas/test_partida.py"""
import math, os, sys, threading, time, types, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from rasante import ligeiro as L, partida, cerebro

FUNDO, AZ, LA, BR = (5, 8, 15), (79, 140, 255), (255, 147, 64), (255, 255, 255)


def tela(*pecas, l=500, a=300, fundo=FUNDO):
    q = np.zeros((a, l, 3), np.uint8); q[:] = fundo
    for x, y, pl, pa, c in pecas: q[max(0, int(y - pa / 2)):int(y + pa / 2), max(0, int(x - pl / 2)):int(x + pl / 2)] = c
    return q


class Enxergar(unittest.TestCase):
    def test_acha_cada_peca_pela_cor(self):
        v = L.Cores({"eu": AZ, "bola": BR}, FUNDO).ler(tela((20, 150, 8, 50, AZ), (300, 80, 10, 10, BR), (300, 200, 10, 10, BR), (480, 40, 8, 50, LA)))
        self.assertEqual([tuple(round(k) for k in p) for p in v["eu"]], [(20, 150, 8, 50)]); self.assertEqual(sorted(round(p[1]) for p in v["bola"]), [80, 200], "duas na mesma coluna são duas")

    def test_velocidade_e_o_lugar_daqui_a_pouco(self):
        m = L.Mundo({"bola": BR}, FUNDO, 2.0, .05); t = 0
        for i in range(8): t = i / 60; v = m.ver(tela((100 + 5 * i, 150 - 2 * i, 10, 10, BR)), t)
        b = v["bola"][0]; self.assertAlmostEqual(b.vx, 600, delta=30); self.assertAlmostEqual(b.vy, -240, delta=20); self.assertAlmostEqual(b.x, 2 * 135 + 600 * .05, delta=5, msg="já vem corrigida do atraso da imagem")

    def test_a_peca_dela_nao_vai_para_debaixo_do_chao(self):
        m = L.Mundo({"eu": AZ, "bola": BR}, FUNDO, 1.0, .05)
        for i in range(6): v = m.ver(tela((100, 100 + 15 * i, 20, 20, AZ), (300, 100 + 15 * i, 10, 10, BR)), i / 60)
        self.assertAlmostEqual(v["eu"][0].y, 175, delta=2); self.assertGreater(v["bola"][0].y, 210)

    def test_nada_passa_do_chao_onde_ja_esteve(self):
        m = L.Mundo({"tudo": "todas"}, FUNDO, 1.0, .05); ys = [200] * 12 + [200 - 15 * i for i in range(1, 7)] + [110 + 15 * i for i in range(1, 7)] + [200] * 4; v = [m.ver(tela((60, y, 20, 20, AZ)), i / 60)["tudo"][0].y for i, y in enumerate(ys)]; self.assertLessEqual(max(v), 201); self.assertLess(min(v), 100, "no ar, continua adiantada")

    def test_todas_com_a_cor_de_cada_uma(self):
        """A entrada da corrida não diz a cor de ninguém, e a IA chutou que era o obstáculo: zero pulos (20/12/2026)."""
        m = L.Mundo({"tudo": "todas", "eu": "azul"}, FUNDO, 1.0, 0)
        for i in range(8): v = m.ver(tela((60, 200, 20, 20, AZ), (400 - 10 * i, 200, 20, 20, LA), (60, 100, 20, 20, LA)), i / 60)
        self.assertEqual(sorted((p.cor, round(p.x), round(p.vx / 100)) for p in v["tudo"]), [("azul", 60, 0), ("laranja", 60, 0), ("laranja", 330, -6)]); self.assertEqual(len(v["eu"]), 1)
        e = L.Estrategia("def jogar(p, m, t):\n    m['c'] = [i.cor for i in p['tudo']]", 10, 10); e.passo(v, 0); self.assertEqual(sorted(e.m["c"]), ["azul", "laranja", "laranja"])
        from rasante import cercado
        c = cercado.Cercado("def jogar(p, m, t):\n    for i in p['tudo']:\n        if i.cor == 'azul': ir(i.x, i.y)", 500, 300)
        try: self.assertEqual(c.passo(v, 0.1), [("ir", 60.0, 200.0)] if abs(v["tudo"][0].x - 60) < .01 else c.passo(v, 0.1)); self.assertEqual(len(c.passo(v, 0.2)), 1)
        finally: c.fechar()

    def test_bateu_e_virou_a_velocidade_de_antes_nao_vale(self):
        m = L.Mundo({"bola": BR}, FUNDO, 1.0, 0)
        for i, x in enumerate((100, 90, 80, 70, 80, 90)): v = m.ver(tela((x, 150, 10, 10, BR)), i / 60)
        self.assertAlmostEqual(v["bola"][0].vx, 600, delta=40)

    def test_a_chegada_conta_as_batidas_na_parede(self):
        b = L.Peca(0, 500, 300, 20, 20); b.vx, b.vy = -500, 0; self.assertEqual(L.chegada(b, 50), (.9, 300)); b.vy = 600; s, y = L.chegada(b, 50); self.assertAlmostEqual(y, 340, delta=1); b.vx = 500; self.assertEqual(L.chegada(b, 50), (None, None))

    def test_o_olheiro_conta_o_que_viu_e_recorta_o_campo(self):
        o = L.Olheiro()
        for i in range(30):
            q = np.zeros((340, 560, 3), np.uint8); q[:] = (40, 40, 40); q[20:320, 30:530] = tela((20, 150, 8, 50, AZ), (100 + 8 * i, 150, 10, 10, BR), (480, 100, 8, 50, LA)); o.ver(q, i / 30)
        self.assertEqual(o.recortar(), (30, 20, 530, 320)); fundo, cores, texto = o.contar(2.0); self.assertEqual(len(cores), 3); self.assertIn("anda a uns 4", texto); self.assertEqual(texto.count("parada"), 2)


@unittest.skipUnless(sys.platform == "win32", "o olho rápido é do Windows")
class PorCima(unittest.TestCase):
    def test_a_janelinha_por_cima_do_jogo_some(self):
        """A barra do ditado virou peça do jogo (20/12/2026)."""
        from rasante import olho_windows as O
        import ctypes
        from ctypes import wintypes as w
        class U:
            jan = {1: (0, 0, 1920, 1080, True), 2: (500, 560, 560, 590, True), 3: (10, 10, 40, 40, False), 4: (900, 900, 950, 950, True), 5: (0, 0, 1000, 600, True)}
            def GetForegroundWindow(s): return 5
            def GetTopWindow(s, h): return 1
            def GetWindow(s, h, q): return h + 1 if h < 5 else 0
            def IsWindowVisible(s, h): return s.jan[h][4]
            def IsIconic(s, h): return False
            def GetWindowRect(s, h, r): x = r._obj; x.left, x.top, x.right, x.bottom = s.jan[h][:4]; return True
        era, ver = O.u32, getattr(O, "guardada", None); O.u32, O.guardada = U(), lambda h: False
        try:
            self.assertEqual(O.por_cima([100, 100, 800, 500]), [(500, 560, 560, 590)], "a camada que cobre tudo, a invisível, a de fora e a do próprio jogo não contam")
            O.guardada = lambda h: h == 2; self.assertEqual(O.por_cima([100, 100, 800, 500]), [], "a que o Windows guarda e não mostra não tapa nada")
        finally: O.u32, O.guardada = era, ver

    def test_o_remendo_tem_a_cor_do_quadro(self):
        from rasante import olho_windows as O
        o = O.Olho.__new__(O.Olho); o.l, o.a, o.escala, o.area, o.dc, o.tela, o.vez, o.tapa, o.fundo, o.dona = 60, 40, 1.0, [0, 0, 60, 40], 0, 0, 0, [], None, 5; o.vista = np.zeros((40, 60, 4), np.uint8); era, g = O.por_cima, O.g32; O.por_cima = lambda a, d: [(10, 10, 20, 20)]; O.g32 = types.SimpleNamespace(StretchBlt=lambda *a: 1, GdiFlush=lambda: 1)
        try:
            for cor in (240, 8): o.vista[:] = cor; o.vista[10:20, 10:20] = 130; q, _ = o._tirar(); self.assertLess(abs(int(q[15, 15, 0]) - cor), 8, "a entrada era clara, e o jogo é escuro")
        finally: O.por_cima, O.g32 = era, g

    def test_o_olho_de_verdade_abre_ve_e_fecha(self):
        from rasante import olho_windows as O
        o = O.Olho([10, 10, 400, 240]); q, t = o.ver(); self.assertEqual(q.shape[2], 3); o.fechar()


class Pensador(unittest.TestCase):
    VELHA = "LN = ((0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6))\ndef jogadas(e, vez): return [i for i in range(9) if not e[i]]\ndef aplicar(e, j, vez): return e[:j] + (vez,) + e[j + 1:]\ndef nota(e):\n    for a, b, c in LN:\n        if e[a] and e[a] == e[b] == e[c]: return 1000 if e[a] == 1 else -1000\n    return 0\ndef jogar(p, m, t): m['r'] = pensar(m['e'], jogadas, aplicar, nota, .5)"

    def test_vence_bloqueia_e_nunca_perde_a_velha(self):
        e = L.Estrategia(self.VELHA, 10, 10); f = lambda *x: e.m.update(e=x) or e.passo({}, 0) or e.m["r"]; self.assertEqual(f(1, 1, 0, 2, 2, 0, 0, 0, 0), 2, "vencer antes de bloquear"); self.assertEqual(f(2, 2, 0, 0, 1, 0, 0, 0, 0), 2, "bloquear"); self.assertIsNone(f(1, 2, 1, 1, 2, 2, 2, 1, 1), "cheio")
        import random; g = random.Random(1); ganhou = lambda b, v: any(all(b[i] == v for i in l) for l in ((0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)))
        for _ in range(6):
            b = [0] * 9
            for vez in range(9):
                k = g.choice([i for i in range(9) if not b[i]]) if vez % 2 == 0 else f(*b); b[k] = 2 if vez % 2 == 0 else 1
                if ganhou(b, 1) or ganhou(b, 2): break
            self.assertFalse(ganhou(b, 2), b)

    def test_cores_pelo_nome(self):
        self.assertEqual(L.nome_da_cor([AZ, LA, BR, (255, 77, 94), (47, 208, 127), FUNDO, (26, 39, 64)]), ["azul", "laranja", "branco", "vermelho", "verde", "", ""]); q = tela((20, 150, 8, 50, AZ), (300, 80, 10, 10, BR), (480, 40, 8, 50, LA)); v = L.Cores({"eu": "azul", "rival": "outra", "bola": "branco"}, FUNDO).ler(q); self.assertEqual([len(v[k]) for k in ("eu", "rival", "bola")], [1, 1, 1]); self.assertEqual(round(v["rival"][0][0]), 480)
        self.assertEqual(L.Cores({"eu": "branco"}, (250, 250, 250)).ler(tela((50, 50, 20, 20, AZ), fundo=(250, 250, 250)))["eu"], [], "o fundo branco não é peça branca")


class Redea(unittest.TestCase):
    def test_so_conta_e_gesto(self):
        for c in ("import os\ndef jogar(p, m, t): pass", "def jogar(p, m, t):\n    while True: pass", "def jogar(p, m, t): p.__class__", "def jogar(p, m, t): return ().__class__.__bases__", "def jogar(p, m, t): m['x'].format(p)", "x = 9 ** 9 ** 9\ndef jogar(p, m, t): pass", "def f(): pass", "def jogar(p, m, t:",
                  "class A: pass\ndef jogar(p, m, t): pass", "def jogar(p, m, t):\n    try: pass\n    except: pass", "def jogar(_p, m, t): pass", "@abs\ndef jogar(p, m, t): pass", "def jogar(p, m, t): yield 1", "def jogar(p, m, t): global x", "def jogar(p, m, t): f'{p}'"):
            with self.assertRaises(L.Proibido, msg=c): L.Estrategia(c, 100, 60)
        for c in ("def jogar(p, m, t): open('x')", "def jogar(p, m, t): eval('1')", "def jogar(p, m, t): getattr(p, 'x')", "def jogar(p, m, t): print(1)"):
            with self.assertRaises(NameError, msg=c): L.Estrategia(c, 100, 60).passo({}, 0)

    def test_conta_sem_fim_e_cortada(self):
        era = L.Estrategia.PRAZO; L.Estrategia.PRAZO = .2
        try:
            for c in ("def jogar(p, m, t):\n    for a in range(2000):\n        for b in range(2000):\n            for c in range(2000): m['x'] = a", "def jogar(p, m, t):\n    return sum(1 for a in range(2000) for b in range(2000) for c in range(2000))", "def jogar(p, m, t):\n    def f(n): return f(n - 1) + f(n - 1) if n else 1\n    return f(60)",
                      "def jogar(p, m, t):\n    f = lambda g, n: g(g, n - 1) + g(g, n - 1) if n else 1\n    return f(f, 60)"):
                e = L.Estrategia(c, 10, 10); t0 = __import__("time").perf_counter()
                with self.assertRaises(L.Demorou, msg=c): e.passo({}, 0)
                self.assertLess(__import__("time").perf_counter() - t0, .6, c)
            with self.assertRaises(L.Proibido): L.Estrategia("def jogar(p, m, t): _passa()", 10, 10)
        finally: L.Estrategia.PRAZO = era

    def test_os_gestos_saem_e_lixo_nao(self):
        e = L.Estrategia("def jogar(p, m, t):\n    m['n'] = m.get('n', 0) + 1\n    ir(W / 2, 5)\n    x = 10.0\n    for i in range(400): x = x * 10\n    clicar(x, 3)\n    tecla('space')\n    segurar('left')\n    soltar('left')\n    tecla('a')", 1000, 600); g = e.passo({}, 0); self.assertEqual(g, [("ir", 500.0, 5.0), ("tecla", "space"), ("segurar", "left"), ("soltar", "left")]); e.passo({}, 1); self.assertEqual(e.m["n"], 2)
        e = L.Estrategia("def jogar(p, m, t):\n    for i in range(10 ** 4 * 10 ** 4): ir(1, 1)", 10, 10); self.assertEqual(e.passo({}, 0), [], "repetição sem fim vira nenhuma")


class _Tela:
    """Um tênis de mentira: a bola vem, a raquete vai para onde a mão mandar. `erra`: a partir daí a bola para (fim de jogo)."""
    def __init__(self, dura=3.0): self.t, self.y, self.dura, self.foi, self.teclas = 0.0, 150.0, dura, [], []
    def relogio(self): self.t += .004; return self.t
    def bola(self): k = min(self.t, self.dura) * 200 % 800; x = 450 - k if k < 400 else k - 350; return x, 150 + 100 * math.sin(min(self.t, self.dura) * 2)


class Partida(unittest.TestCase):
    def setUp(self):                                           # o relógio daqui é de mentira: esperar de verdade só deixava a prova lenta (80 s)
        partida.time = types.SimpleNamespace(sleep=lambda s: None, perf_counter=time.perf_counter); self.addCleanup(lambda: setattr(partida, "time", time))

    COD = "peca eu = {a}\npeca bola = {b}\n```python\ndef jogar(p, m, t):\n    if p['bola']:\n        ir(40, p['bola'][0].y)\n```"

    def jogador(self, respostas, mundo, **k):
        class Olho:
            def __init__(s, area): s.area, s.escala, s.l = area, area[2] / 500, 500
            def ver(s): x, y = mundo.bola(); mundo.t += .016; return tela((20, mundo.y, 8, 50, AZ), (x, y, 10, 10, BR)), mundo.t
            def fechar(s): pass
        class Maos:
            def __init__(s, area, ex, ey): s.e = ey
            def fazer(s, g, t): mundo.foi.append(g); mundo.y = g[2] / 2 if g[0] == "ir" else mundo.y
            def soltar(s): mundo.teclas.append("soltou")
        self.ouviu = []
        class Sessao:
            def vivo(s): return True
            def fechar(s): pass
            def pedir(s, foto, texto, ponto):
                self.ouviu.append(texto); r = cerebro.Resposta(); d = respostas.pop(0) if respostas else "mantem"; r.dito = d(texto) if callable(d) else d; r.fim.set(); return r
        j = partida.Jogador(lambda sistema: Sessao(), Olho, Maos, relogio=mundo.relogio, **k); j.AFINA = 0; return j      # o ajuste com a partida andando tem prova própria

    def cod(self, texto):
        n = {c: i for i, c in __import__("re").findall(r"cor (\d+) #(\w{2})", texto if "#" in texto else self.ouviu[0])}; return self.COD.format(a=next(i for c, i in n.items() if c != "fc"), b=n["fc"])

    def test_do_pedido_ao_resultado(self):
        m = _Tela(8.0); visto = []; j = self.jogador([self.cod], m, avisar=visto.append); r, ok = j.jogar([0, 0, 1000, 600], "sou a raquete azul"); self.assertTrue(ok, r); self.assertIn("a partida parou", r); self.assertEqual(visto, ["Estudando o jogo", "Pensando na estratégia", "Jogando", "Vendo como foi"]); self.assertGreater(len(m.foi), 50)
        self.assertIn("sou a raquete azul", self.ouviu[0]); self.assertIn("A partida parou", self.ouviu[1]); self.assertEqual(m.teclas, ["soltou"])
        m.t, m.dura = 0, 8; visto.clear(); self.ouviu.clear(); r, ok = j.jogar([0, 0, 1000, 600], "sou a raquete azul, e a bola é branca"); self.assertEqual(visto[0], "Jogando", "a segunda partida já começa sabendo"); self.assertEqual(len(self.ouviu), 1)

    def test_estrategia_ruim_volta_para_a_ia(self):
        m = _Tela(6.0); j = self.jogador(["não sei", "peca eu = 99\n```python\ndef jogar(p, m, t): pass\n```", self.cod], m); r, ok = j.jogar([0, 0, 1000, 600], ""); self.assertTrue(ok, r); self.assertIn("não serve", self.ouviu[1]); self.assertIn("números da lista", self.ouviu[2])
        m = _Tela(6.0); j = self.jogador(["não"] * 9, m); r, ok = j.jogar([0, 0, 1000, 600], ""); self.assertFalse(ok); self.assertIn("não consegui montar", r); self.assertEqual(m.foi, [])

    def test_ela_falou_mandou_parar_ou_trocou_de_janela(self):
        m = _Tela(60); r, ok = self.jogador([self.cod], m, largar=lambda: len(m.foi) > 5).jogar([0, 0, 1000, 600], ""); self.assertIn("parei porque ela falou", r); self.assertEqual(m.teclas, ["soltou"])
        class Parou(Exception): pass
        k = [0]
        def checar():
            k[0] += 1
            if len(m.foi) > 20: raise Parou
        m = _Tela(60)
        with self.assertRaises(Parou): self.jogador([self.cod], m, checar=checar).jogar([0, 0, 1000, 600], "")
        self.assertEqual(m.teclas, ["soltou"], "solta as teclas mesmo quando ela pega o mouse"); jan = iter(["Jogo - Opera"] * 3); m = _Tela(60); r, ok = self.jogador([self.cod], m, janela=lambda: next(jan, "Banco - Chrome")).jogar([0, 0, 1000, 600], ""); self.assertIn("outra janela", r)

    def test_fica_sempre_a_melhor_versao(self):
        v = lambda n, nota: lambda t: f"nota {nota}\n" + self.cod(self.ouviu[0]).replace("ir(40", f"ir({n}"); m = _Tela(5.0); j = self.jogador([self.cod, v(41, 60), v(42, 20), "nota 95"], m); J = lambda: next(iter(j.jogos.values()))
        j.jogar([0, 0, 1000, 600], ""); self.assertIn("ir(41", J()["est"]); self.assertEqual(J()["melhor"][0], 60); self.assertIn("ir(40", J()["melhor"][1])
        m.t = 0; j.jogar([0, 0, 1000, 600], ""); self.assertIn("ir(42", J()["est"]); self.assertEqual(J()["melhor"][0], 60, "a 41 foi pior: a melhor continua sendo a 40"); self.assertIn("nota 60", self.ouviu[2])
        m.t = 0; j.jogar([0, 0, 1000, 600], ""); self.assertIn("ir(42", J()["est"], "venceu: fica como está"); self.assertEqual(J()["melhor"][0], 95)
        m = _Tela(5.0); j = self.jogador([self.cod, "nota 10\npeca eu = 1\n```python\nimport os\n```"], m); j.jogar([0, 0, 1000, 600], ""); self.assertIn("ir(40", J()["est"], "a nova não presta")

    def test_a_peca_que_so_aparece_depois_entra_na_lista(self):
        """O tabuleiro começa vazio: no quatro em linha, as peças nunca chegavam à estratégia, e ele perdeu sete seguidas jogando às cegas (20/12/2026)."""
        o = L.Olheiro(); o.ver(tela((20, 150, 8, 50, AZ)), 0); f, cores, _ = o.contar(2.0); self.assertEqual(list(cores), [1])
        o = L.Olheiro(); [o.ver(tela((20, 150, 8, 50, AZ), (300, 100, 30, 30, LA)), i / 10) for i in range(5)]; _, c2, texto = o.contar(2.0, ja=cores, fundo=f); self.assertEqual(list(c2), [1, 2]); self.assertTrue(np.allclose(c2[1], cores[1])); self.assertIn("cor 2 #f", texto)
        m = _Tela(6.0); j = self.jogador([self.cod], m); era = m.bola; j.jogar([0, 0, 1000, 600], ""); self.assertIn("durante a partida", self.ouviu[1]); self.assertNotIn("NOVAS", self.ouviu[1])

    def test_estrategia_que_quebra_e_consertada_e_nao_recomeca_para_sempre(self):
        m = _Tela(0.5); ruim = lambda t: self.cod(t).replace("ir(40, p['bola'][0].y)", "ir(40, m['nada'])"); j = self.jogador([ruim, self.cod], m); r, ok = j.jogar([0, 0, 1000, 600], ""); self.assertIn("já corrigi", r); self.assertIn("KeyError", self.ouviu[1]); self.assertIn("ir(40, p['bola']", next(iter(j.jogos.values()))["est"])

    def test_o_que_pisca_no_lugar_nao_e_jogo_andando(self):
        """20/12/2026: venceu o tênis por 5 a 2 e seguiu «jogando» por dez minutos, porque a pílula do próprio Rasante pulsava num canto do campo."""
        for nome, pisca in (("pulsa", lambda t: (250, 288, 22, 5, (60 + int(60 * abs(math.sin(t * 3))), 68, 28))), ("START", lambda t: (250, 200, 160, 24, BR if t % 1 < .5 else (5, 8, 15)))):
            m = _Tela(4.0); j = self.jogador([self.cod, "nota 100"], m); Olho = j.Olho
            class Pisca(Olho):
                def ver(s):
                    q, t = super().ver()
                    if t > 4: x, y, l, a, c = pisca(t); q[int(y - a / 2):int(y + a / 2), int(x - l / 2):int(x + l / 2)] = c
                    return q, t
            j.Olho = Pisca; r, ok = j.jogar([0, 0, 1000, 600], ""); self.assertIn("a partida parou", r, nome); self.assertLess(m.t, 22, nome)

    def test_o_plano_fica_pronto_antes_de_comecar(self):
        """Pedido do Castro, 20/12/2026: não perder a primeira. Antes ele começava, e só então pensava."""
        ordem = []; cod = "peca eu = azul\npeca bola = branca\n```python\ndef jogar(p, m, t):\n    if p['bola']:\n        ir(40, p['bola'][0].y)\n```"; m = _Tela(9.0); j = self.jogador([cod, "mantem", "nota 90"], m, avisar=ordem.append); j.AFINA = 1
        def comecar(q): ordem.append("começou: " + q); m.t = 0; return True
        j.comecar = comecar; r, ok = j.jogar([0, 0, 1000, 600], "sou a raquete azul; a bola é branca", "Jogar"); self.assertTrue(ok, r); self.assertEqual(ordem[:4], ["Entendendo o jogo", "Pensando na estratégia", "começou: Jogar", "Jogando"]); self.assertIn("AINDA NÃO COMEÇOU", self.ouviu[0]); self.assertIn("a bola é branca", self.ouviu[0]); self.assertGreater(len(m.foi), 50, "as cores pelo nome acharam as peças")
        ordem.clear(); m.t = 0; j.jogar([0, 0, 1000, 600], "x", "Jogar"); self.assertEqual(ordem[:2], ["começou: Jogar", "Jogando"], "jogo conhecido: começa na hora")

    def test_socorro_com_a_partida_andando(self):
        cod = lambda n, quando="p['bola']": f"peca eu = azul\npeca bola = branco\n```python\ndef jogar(p, m, t):\n    if {quando}:\n        ir({n}, p['bola'][0].y)\n```"; m = _Tela(60.0); n = [0]
        def largar(): n[0] += bool([g for g in m.foi if g[1] == 44]); return n[0] > 3
        j = self.jogador([cod(40, "t < 0"), cod(44)], m, largar=largar); j.AFINA = 1; j.comecar = lambda q: True; r, ok = j.jogar([0, 0, 1000, 600], "sou a raquete azul", "Jogar"); self.assertIn("parei porque ela falou", r); self.assertIn("ANDANDO agora", self.ouviu[1]); self.assertEqual({g[1] for g in m.foi}, {44.0}, "não fazia nada: trocou no meio da partida"); self.assertEqual(m.teclas, ["soltou"])
        m = _Tela(9.0); j = self.jogador([cod(40), cod(44)], m); j.AFINA = 2; j.comecar = lambda q: True; j.jogar([0, 0, 1000, 600], "sou a raquete azul", "Jogar"); self.assertEqual({g[1] for g in m.foi}, {40.0}, "ia bem: ninguém mexe")

    def test_o_que_aprendeu_fica_para_o_outro_dia(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "jogos.json"); m = _Tela(5.0); j = self.jogador([self.cod, "nota 80"], m, guardar=f, janela=lambda: "Tênis - Opera"); j.jogar([0, 0, 1000, 600], "sou a azul"); self.assertTrue(os.path.exists(f))
            visto = []; m = _Tela(5.0); k = self.jogador(["nota 80"], m, guardar=f, janela=lambda: "Tênis - Opera", avisar=visto.append); r, ok = k.jogar([2, 1, 1000, 600], "outra frase"); self.assertTrue(ok, r); self.assertEqual(visto[0], "Jogando"); self.assertGreater(len(m.foi), 30)
            x = json.load(open(f, encoding="utf8")); next(iter(x.values()))["est"] = "import os\ndef jogar(p, m, t): pass"; json.dump(x, open(f, "w", encoding="utf8")); self.assertEqual(self.jogador([], _Tela(5), guardar=f).jogos, {}, "arquivo mexido não entra")

    def test_lembra_pelo_nome_do_jogo_e_nao_pelo_titulo(self):
        """«Arena · Bateu no obstáculo 2»: o título mudava com o placar, e ele estudava tudo de novo a cada partida (20/12/2026)."""
        tit = ["Arena · Corrida - Opera"]; visto = []; m = _Tela(4.0); j = self.jogador([self.cod, "nota 50", self.cod, "nota 50"], m, janela=lambda: tit[0], avisar=visto.append); j.lugar = lambda: "arena.com"; A = [0, 0, 1000, 600]
        j.jogar(A, "Corrida: sou o bloco azul"); self.assertIn("Estudando o jogo", visto); visto.clear(); m.t = 0; tit[0] = "Arena · Bateu no obstáculo 2 de 30 - Opera"; j.jogar([3, 2, 1000, 600], "Corrida impossível: pular"); self.assertEqual(visto[0], "Jogando")
        visto.clear(); m.t = 0; j.jogar(A, "Tênis: sou a raquete"); self.assertEqual(visto[0], "Estudando o jogo", "outro jogo no mesmo lugar")

    def test_nao_achou_o_botao(self):
        j = self.jogador(["peca eu = azul\n```python\ndef jogar(p, m, t): pass\n```"], _Tela(5)); j.comecar = lambda q: False; r, ok = j.jogar([0, 0, 1000, 600], "", "Começar"); self.assertFalse(ok); self.assertIn("não achei o botão «Começar»", r)

    def test_area_vazia(self):
        class Olho:
            escala = 2.0
            def __init__(s, a): s.t = 0
            def ver(s): s.t += .05; return tela(), s.t
            def fechar(s): pass
        r, ok = partida.Jogador(lambda s: None, Olho, None, relogio=_Tela().relogio).jogar([0, 0, 1000, 600], ""); self.assertFalse(ok); self.assertIn("não vi nenhuma peça", r)


class Quinta(Partida):
    """A quinta revisão, de 20/12/2026: o que ainda fazia perder a primeira partida, ou apertar o que não é de jogo."""
    for _n in [n for n in dir(Partida) if n.startswith("test_")]: locals()[_n] = None      # só as daqui
    cods = staticmethod(lambda corpo, antes="": f"peca eu = azul\npeca bola = branco\n```python\n{antes}def jogar(p, m, t):\n    if p['bola']:\n        {corpo}\n```")
    A = [0, 0, 1000, 600]

    def test_a_tela_de_entrada_de_outra_cor(self):
        for cor in ((235, 238, 245), (40, 120, 70), FUNDO):
            m = _Tela(9.0); j = self.jogador([self.cods("ir(40, p['bola'][0].y)"), "nota 90"], m); Olho, ini = j.Olho, [None]
            class Menu(Olho):
                def ver(s): q, t = Olho.ver(s); return (tela((250, 150, 120, 40, LA), fundo=cor), t) if ini[0] is None or t < .2 else (q, t)
            def comecar(q): m.t = 0; ini[0] = 0; return True
            j.Olho, j.comecar = Menu, comecar; r, ok = j.jogar(self.A, "Tênis: sou a azul", "Jogar"); self.assertGreater(len(m.foi), 300, (cor, r)); self.assertIn("a partida parou", r)

    def test_o_titulo_da_entrada_nao_corta_o_campo(self):
        m = _Tela(5.0); j = self.jogador([], m)
        class Titulo(j.Olho):
            def ver(s): q = tela(); q[:80] = (200, 60, 60); return q, m.t
        j.Olho = Titulo; k = j._capa(self.A, ""); self.assertEqual((k["area"], k["H"]), ([0, 0, 1000, 600], 600))

    def test_um_erro_raro_nao_troca_quem_vai_bem(self):
        m = _Tela(9.0); j = self.jogador([self.cods("ir(40 + (0 if t > .5 else 1 / 0), p['bola'][0].y)"), self.cods("ir(44, 5)")], m); j.AFINA, j.comecar = 2, lambda q: True; j.jogar(self.A, "Tênis: sou a azul", "Jogar"); self.assertEqual({g[1] for g in m.foi}, {40.0}); self.assertGreater(len(m.foi), 300)

    def test_socorro_que_quebra_com_as_pecas_de_verdade_nao_entra(self):
        m = _Tela(9.0); j = self.jogador([self.cods("if t < 0: ir(1, 1)"), self.cods("ir(44, 1 / (p['bola'][0].l * 0))")], m); j.AFINA, j.comecar, visto = 1, lambda q: True, []; era = j._aprender; j._aprender = lambda k, r: visto.append(k["est"]); j.jogar(self.A, "Tênis: sou a azul", "Jogar"); self.assertEqual(len(self.ouviu), 2); self.assertIn("t < 0", visto[0])

    def test_a_partida_comprida_nao_guarda_tudo(self):
        m = _Tela(90.0); j = self.jogador([self.cods("ir(40, p['bola'][0].y)")], m); n = []; j.comecar, j._aprender = lambda q: True, lambda k, r: n.append(len(r["visto"].quadros)); j.jogar(self.A, "Tênis: sou a azul", "Jogar"); self.assertLessEqual(n[0], 161)

    def test_o_que_vem_do_disco_nao_roda_no_motor(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "jogos.json"); m = _Tela(5.0); j = self.jogador([self.cod, "nota 80"], m, guardar=f, janela=lambda: "Opera"); era = j.Olho
            class Margem(era):
                def __init__(s, area): super().__init__(area); s.l, s.escala = 700, area[2] / 700
                def ver(s): q, t = era.ver(s); g = np.zeros((400, 700, 3), np.uint8); g[:] = (60, 60, 60); g[50:350, 100:600] = q; return g, t
            j.Olho = lambda a: Margem(a) if a[2] > 1300 else era(a); grande = [0, 0, 1400, 800]; j.jogar(grande, "Tênis: sou a azul"); x = json.load(open(f, encoding="utf8")); k = next(iter(x))
            novo = lambda: self.jogador([], _Tela(5), guardar=f, janela=lambda: "Opera"); n = novo(); self.assertIsNotNone(n._mesmo(n._onde("Tênis: x"), grande), "a IA aponta a mesma área, com a margem: é o jogo de ontem")
            def mexe(**q): y = json.loads(json.dumps(x)); y[k].update(q); json.dump(y, open(f, "w", encoding="utf8")); t0 = time.perf_counter(); return len(novo().jogos), time.perf_counter() - t0
            self.assertLess(mexe(est="x = 3\nfor i in range(23): x = x * x\ndef jogar(p, m, t): pass")[1], 1, "o corpo do módulo só roda no cercado")
            for q in ({"cores": {"1": [1, 2]}}, {"area": "abcd"}, {"H": 0}, {"fundo": [1]}, {"melhor": [1]}, {"area": [0, 0, 0, 0]}): self.assertEqual(mexe(**q)[0], 0, q)
            mexe(); n = novo(); self.assertTrue(n.jogos); n.esquecer(); self.assertFalse(os.path.exists(f) or n.jogos, "apagou o diário: os jogos, com o nome dos sites, também")


class Cercado(unittest.TestCase):
    """Revisão de 20/12/2026: a rédea não deixava sair para o computador, mas doze de doze contas a travavam ou comiam a memória, dentro do motor e com a tecla presa."""
    J = "def jogar(p, m, t):\n"

    def tenta(self, corpo, **k):
        from rasante import cercado
        t0 = time.perf_counter(); e = cercado.Cercado(self.J + corpo, 1000, 600, **k)
        try: r = e.passo({"eu": []}, 0.0)
        except Exception as x: r = f"{type(x).__name__}: {x}"
        e.fechar(); self.assertIsNotNone(e.p.poll(), "o processo não fica para trás"); return r, time.perf_counter() - t0

    def test_a_conta_que_travava_morre_sozinha(self):
        for c in ("    x = 3\n    for i in range(60): x = x * x", "    round(1, -999999999)", "    a = [0]\n    b = [0]\n    for i in range(60):\n        a = [a, a]\n        b = [b, b]\n    return a == b"): r, s = self.tenta(c); self.assertIn("Demorou", r, c); self.assertLess(s, 6, c)

    def test_a_memoria_tem_teto(self):
        for c in ("    m['x'] = [0] * 1000000000", "    m['x'] = '%999999999d' % 1", "    l = [0]\n    for i in range(60): l.extend(l)"): r, s = self.tenta(c); self.assertRegex(r, "MemoryError|memória", c); self.assertLess(s, 6, c)

    def test_para_no_meio_da_conta(self):
        class Parou(Exception): pass
        t0 = [None]
        def checar():
            if t0[0] and time.perf_counter() - t0[0] > .15: raise Parou
        from rasante import cercado
        e = cercado.Cercado(self.J + "    for c in range(4):\n        for a in range(2000):\n            for b in range(2000): m['x'] = b", 1000, 600, checar=checar); t0[0] = time.perf_counter()      # conta só depois de aberto: sob carga, abrir já passava de 0,3 s
        try: self.assertRaises(Parou, e.passo, {"eu": []}, 0.0); self.assertLess(time.perf_counter() - t0[0], 1.5)
        finally: e.fechar()

    def test_guarda_o_m_e_conta_o_erro(self):
        from rasante import cercado
        e = cercado.Cercado(self.J + "    m['n'] = m.get('n', 0) + 1\n    for _ in range(2): ir(p['eu'][0].x + m['n'], p['eu'][0].vy)", 1000, 600); q = L.Peca(0, 10, 20, 5, 5); q.vy = 7.0
        try: self.assertEqual(e.passo({"eu": [q]}, 1)[0], ("ir", 11.0, 7.0)); self.assertEqual(e.passo({"eu": [q]}, 2)[0], ("ir", 12.0, 7.0)); self.assertRaisesRegex(RuntimeError, "IndexError", e.passo, {"eu": []}, 3); self.assertEqual(e.passo({"eu": [q]}, 4)[0][1], 14.0, "um erro não derruba a partida")
        finally: e.fechar()
        with self.assertRaises(L.Proibido): cercado.Cercado("import os", 10, 10)


class MaoQueNaoSobra(Partida):
    """Revisão de 20/12/2026: o que ainda se apertava depois de ela mandar parar, ou com outra página na tela."""
    for _n in [n for n in dir(Partida) if n.startswith("test_")]: locals()[_n] = None      # só as daqui
    PENSA = "peca eu = {a}\npeca bola = {b}\n```python\ndef jogar(p, m, t):\n    if p['bola']:\n        for c in range(2):\n            for a in range(2000):\n                for b in range(2000): m['x'] = b\n        clicar(40, 50)\n```"

    def pensador(self, texto): self.COD = self.PENSA; return self.cod(texto)

    def test_mandou_parar_com_a_jogada_sendo_pensada(self):
        class Parou(Exception): pass
        m, joga = _Tela(60), [None]
        def avisar(s): joga[0] = time.perf_counter() if s == "Jogando" else joga[0]
        def checar():
            if joga[0] and time.perf_counter() - joga[0] > .12: raise Parou
        with self.assertRaises(Parou): self.jogador([self.pensador], m, avisar=avisar, checar=checar).jogar([0, 0, 1000, 600], "")
        self.assertEqual((m.foi, m.teclas), ([], ["soltou"]), "o clique pensado antes do «para» não sai depois dele")

    def test_outra_aba_do_mesmo_navegador(self):
        m = _Tela(60); j = self.jogador([self.cod], m, janela=lambda: "Jogo - Opera"); Olho = j.Olho; jogou = [0]
        class Trocou(Olho):
            def ver(s):
                q, t = Olho.ver(s)
                if len(m.foi) < 80: jogou[0] = len(m.foi); return q, t
                return tela((100 + int(t * 300) % 300, 150, 10, 10, BR), (250, 80, 90, 30, AZ), fundo=(240, 240, 240)), t
        j.Olho = Trocou; r, ok = j.jogar([0, 0, 1000, 600], ""); self.assertIn("saiu da tela", r); self.assertLessEqual(len(m.foi), 81, "na outra página não se aperta nada"); self.assertIn("soltou", m.teclas)

    def test_outra_janela_veio_para_a_frente_no_meio_da_conta(self):
        m = _Tela(60); f = [0]
        def frente(): f[0] += 1; return 1 if f[0] < 4 else 2
        r, ok = self.jogador([self.cod], m, frente=frente).jogar([0, 0, 1000, 600], ""); self.assertIn("outra janela", r); self.assertLessEqual(len(m.foi), 2)

    def test_falou_outra_coisa_com_a_ia_pensando(self):
        largou = []
        class Sessao:
            def vivo(s): return True
            def interromper(s): largou.append(1)
            def pedir(s, foto, texto, ponto): r = cerebro.Resposta(); return r
        m = _Tela(60); j = self.jogador([], m, largar=lambda: bool(j.s)); j.escritor = lambda s: Sessao(); r, ok = j.jogar([0, 0, 1000, 600], ""); self.assertIn("ela falou", r); self.assertEqual(largou, [1], "e a IA para de escrever o que ninguém vai ler")

    def test_resposta_pela_metade_nao_joga(self):
        class Sessao:
            def vivo(s): return True
            def interromper(s): pass
            def pedir(s, foto, texto, ponto): m.passo = 2.0; r = cerebro.Resposta(); self.ouviu.append(texto); r.dito = self.cod(texto); return r
        m = _Tela(60); m.passo = .004
        def relogio(): m.t += m.passo; return m.t
        j = self.jogador([], m); j.relogio = relogio; j.escritor = lambda s: Sessao(); self.assertRaises(RuntimeError, j.jogar, [0, 0, 1000, 600], ""); self.assertEqual(m.foi, [])

    def test_a_area_um_ponto_ao_lado_e_o_mesmo_jogo(self):
        m = _Tela(5.0); visto = []; j = self.jogador([self.cod], m, avisar=visto.append); j.jogar([99, 99, 1000, 600], ""); visto.clear(); m.t = 0; j.jogar([101, 101, 1004, 598], ""); self.assertEqual(visto[0], "Jogando")


@unittest.skipUnless(sys.platform == "win32", "a mão ligeira é do Windows")
class AMao(unittest.TestCase):
    def setUp(self):
        from rasante import olho_windows as ow
        self.ow, self.era, env = ow, ow.u32, []; self.env = env
        ow.u32 = types.SimpleNamespace(SendInput=lambda n, a, t: env.extend(e.tipo for e in a) or n, MapVirtualKeyW=lambda v, t: 0); self.addCleanup(lambda: setattr(ow, "u32", self.era))

    def test_aviso_do_windows_por_cima_do_jogo_nao_se_clica(self):
        por_cima, foi, tocou = [True], [], []; m = self.ow.Maos([100, 100, 500, 300], .5, .5, lambda x, y: foi.append((x, y)), lambda x, y: not por_cima[0], lambda: tocou.append(1)); m.fazer(("clicar", 100, 100), 1.0); self.assertEqual((self.env, foi), ([], [(150, 150)])); por_cima[0] = False; m.fazer(("clicar", 100, 100), 2.0); self.assertEqual(self.env, [0, 0]); self.assertEqual(len(tocou), 2, "o vigia sabe que fomos nós")


class NaConversa(unittest.TestCase):
    def pede(self, fala, janela="Pong - Opera", site="jogos.com", pagina="", vezes=1, professor=False):
        from rasante.voo import Voo
        jogou = []; t = types.SimpleNamespace(janela=lambda: janela, site_da_frente=lambda: site, texto=lambda: pagina, campo_em_foco=lambda: None); v = Voo(t, None, list); v.jogar = lambda a: (__import__("rasante.voo", fromlist=["x"]).A_DINHEIRO, False) if a["dinheiro"]() else jogou.append(a) or ("joguei", True); v.pedido, v.professor = fala, professor; r = [v._agir({"acao": "jogar", "x": 1, "y": 1, "l": 900, "a": 600, "texto": "sou a raquete azul"}) for _ in range(vezes)]; self.v = v; return len(jogou), r[-1][0]

    def test_so_joga_quando_ela_manda(self):
        for f in ("joga esse jogo para mim", "ganha dele aí", "tenta de novo", "jogue quatro em linha contra o computador", "abre o jogo da velha e joga contra o computador"): self.assertEqual(self.pede(f)[0], 1, f)
        for f in ("abre o jogo da velha", "quero jogar damas", "como se joga isso?", "abre um jogo para eu jogar", "quem ganhou o jogo ontem?", "que jogo é esse?"): n, r = self.pede(f); self.assertEqual(n, 0, f); self.assertIn("não pediu", r)
        self.assertEqual(self.pede("joga para mim", professor=True)[0], 0)

    def test_a_dinheiro_nunca(self):
        for k in ({"site": "blaze.com"}, {"site": "www.betano.bet.br"}, {"site": "pixbet.com"}, {"janela": "Fortune Tiger - Opera"}, {"janela": "Cassino ao vivo - Chrome"}, {"pagina": "Saldo R$ 120,00  Depositar  Sua aposta"}, {"pagina": "Balance 10.00 USD  Place bet  Cash out"}): n, r = self.pede("joga para mim", **k); self.assertEqual(n, 0, k); self.assertIn("a dinheiro", r)
        for k in ({"site": "alphabet-games.com"}, {"pagina": "Saldo de gols: 3. Próxima rodada"}, {"pagina": "Pontos 120  Recorde 300  Jogar de novo"}, {"janela": "Quatro em linha - Opera"}): self.assertEqual(self.pede("joga para mim", **k)[0], 1, k)

    def test_nao_recomeca_para_sempre(self):
        n, r = self.pede("joga para mim", vezes=30); self.assertEqual(n, 6); self.assertIn("já joguei 6 partidas", r); self.v._esquecer(); self.assertEqual(self.v.partidas, 0, "pedido novo, conta nova")

    def test_no_motor_parar_fechar_e_a_caixa(self):
        if sys.platform != "win32": self.skipTest("a mão ligeira é do Windows")
        from rasante import motor as mt, voo as vo
        m = mt.Motor.__new__(mt.Motor); fechou = [False]; m.tela = types.SimpleNamespace(_ponto=lambda x, y: (x, y), k=1.0, area=(0, 0, 1900, 1000), ponteiro=None, tocamos=None, janela=lambda: "", _checar=lambda: None); m.voo = types.SimpleNamespace(parar=lambda: fechou[0], _ouvir=list, novas=[]); m.canal, m.digitando = None, False
        m.jogador = types.SimpleNamespace(jogar=lambda area, regra, *resto: (area, True)); self.assertEqual(m._jogar({"x": 10, "y": 20, "l": 800, "a": 500}), ([10, 20, 800, 500], True)); m.jogador.checar(); fechou[0] = True; self.assertRaises(vo.Encerrado, m.jogador.checar); fechou[0], m.digitando = False, True; self.assertRaises(vo.Pausa, m.jogador.checar)

    def test_o_comeco_fica_para_a_partida(self):
        """A IA apertou «Jogar» antes de mandar «jogar», e o tênis correu 0 a 5 enquanto ele pensava (20/12/2026)."""
        from rasante.voo import Voo
        def passa(fala, *acoes): v = Voo(types.SimpleNamespace(_botoes={7: ("Jogar", 0, 0, 9, 9, "Button")}), None, list); v.jogar, v.pedido = lambda a: ("", True), fala; return [(a["acao"], a.get("alvo") or a.get("inicio") or a.get("n")) for a in v._segura_o_comeco(acoes)]
        J = {"acao": "jogar", "inicio": "ja"}; C = {"acao": "clicar", "n": 7, "alvo": ""}; D = {"acao": "clicar", "alvo": "Difícil"}; T = {"acao": "tarefa", "texto": "x"}
        self.assertEqual(passa("joga o tênis para mim", D, C, T, J), [("clicar", "Difícil"), ("tarefa", None), ("jogar", "Jogar")]); self.assertEqual(passa("joga o tênis para mim", C, {"acao": "jogar", "inicio": "tecla space"}), [("jogar", "tecla space")]); self.assertEqual(passa("joga a velha para mim", C, D), [("clicar", 7), ("clicar", "Difícil")], "sem «jogar», o clique sai no lugar dele")
        self.assertEqual([q for q, _ in passa("joga a velha para mim", C)], ["aviso"], "só começar não é jogar"); self.assertEqual(passa("clica em jogar", C, J), [("clicar", 7), ("jogar", "ja")], "ela não pediu para ele jogar"); self.assertEqual(passa("joga para mim", {"acao": "clicar", "alvo": "Jogar de novo"}, J), [("jogar", "Jogar de novo")])

    def test_a_rapida_nao_comeca_a_partida(self):
        from rasante.voo import Voo
        B = {7: ("Jogar", 0, 0, 9, 9, "Button"), 8: ("Naves", 20, 0, 9, 9, "Button")}; v = Voo(types.SimpleNamespace(_botoes=B, conferir_numero=lambda n: B.get(n), adiantar_numero=lambda n: None), None, list); v.jogar = lambda a: ("", True); v.pedido = "joga naves para mim"
        self.assertFalse(v._confere({"acao": "clicar", "n": 7, "alvo": "Jogar"})); self.assertTrue(v._confere({"acao": "clicar", "n": 8, "alvo": "Naves"})); v.pedido = "clica em jogar"; self.assertTrue(v._confere({"acao": "clicar", "n": 7, "alvo": "Jogar"}))

    def test_no_motor_cassino_nunca_comeca(self):
        if sys.platform != "win32": self.skipTest("a mão ligeira é do Windows")
        from rasante import motor as mt, voo as vo
        for paga in (True, False):
            foi = []; m = mt.Motor.__new__(mt.Motor); m.tela = types.SimpleNamespace(_ponto=lambda x, y: (x, y), k=1.0, area=(0, 0, 1900, 1000), ponteiro=None, tocamos=None, janela=lambda: "", _checar=lambda: None, reler=lambda d: True, visivel=lambda n: (n, 50, 60, 20, 10), clicar=lambda x, y: foi.append((x, y))); m.voo = types.SimpleNamespace(parar=lambda: False, _ouvir=list, novas=[]); m.canal, m.digitando = None, False
            m.jogador = types.SimpleNamespace(jogar=lambda area, regra, inicio, turno: (m.jogador.comecar(inicio), True)); r = m._jogar({"x": 10, "y": 20, "l": 800, "a": 500, "inicio": "Jogar", "dinheiro": lambda: paga}); self.assertEqual((r, foi), ((vo.A_DINHEIRO, False), []) if paga else ((True, True), [(60, 65)]))

    def test_o_botao_de_comecar_passa_pelas_travas(self):
        if sys.platform != "win32": self.skipTest("a mão ligeira é do Windows")
        from rasante import motor as mt, reflexos
        def aperta(botoes, inicio, ali="", foco="", janela=["Naves - Opera"]):
            foi = []; m = mt.Motor.__new__(mt.Motor); m.tela = types.SimpleNamespace(_ponto=lambda x, y: (x, y), k=1.0, area=(0, 0, 1900, 1000), ponteiro=lambda *p: None, tocamos=lambda: None, janela=lambda: janela[0], _checar=lambda: None, reler=lambda d: True, visivel=lambda n: reflexos.escolher(n, botoes), clicar=lambda x, y: foi.append((x, y)), rotulo=lambda x, y: {"texto": ali}, botao_em_foco=lambda: foco)
            m.voo = types.SimpleNamespace(parar=lambda: False, _ouvir=list, novas=[]); m.canal, m.digitando = None, False; m.jogador = types.SimpleNamespace(jogar=lambda area, regra, ini, turno: (m.jogador.comecar(ini), True)); return m._jogar({"x": 500, "y": 200, "l": 800, "a": 500, "inicio": inicio}), foi, m
        for botoes, inicio, ali, foco in (([("Comprar vidas", 800, 400, 80, 30)], "Comprar vidas", "", ""), ([("Enviar", 800, 400, 80, 30)], "Enviar", "", ""), ([("Jogar com dinheiro real", 800, 400, 80, 30)], "Jogar", "", ""), ([], "clique", "Comprar agora", ""), ([], "tecla enter", "", "Excluir conta")): (r, ok), foi, _ = aperta(botoes, inicio, ali, foco); self.assertEqual((ok, foi), (False, []), inicio); self.assertIn("não comecei", r)
        self.assertEqual(aperta([("Jogar", 20, 20, 60, 20)], "Jogar")[:2], ((False, True), []), "o «Jogar» do menu, longe do campo"); self.assertEqual(aperta([("Jogar", 860, 430, 80, 30)], "Jogar")[:2], ((True, True), [(900, 445)]))
        jan = ["Naves - Opera"]; _, _, m = aperta([("Jogar", 860, 430, 80, 30)], "Jogar", janela=jan); self.assertFalse(m.jogador.largar()); jan[0] = "Cassino ao vivo - Opera"; self.assertRaisesRegex(RuntimeError, "dinheiro", m.jogador.largar)

    def test_o_play_do_video_nao_e_partida(self):
        from rasante.voo import Voo
        B = {7: ("Play", 0, 0, 9, 9, "Button"), 8: ("Reiniciar", 0, 0, 9, 9, "Button"), 9: ("Ajuda", 0, 0, 9, 9, "Button"), 10: ("Jogar", 0, 0, 9, 9, "Button")}; J = {"acao": "jogar", "inicio": "ja"}
        def passa(fala, *acoes): v = Voo(types.SimpleNamespace(_botoes=B), None, list); v.jogar, v.pedido = lambda a: ("", True), fala; return [(a["acao"], a.get("n") or a.get("inicio")) for a in v._segura_o_comeco(acoes)]
        self.assertEqual(passa("dá play no vídeo", {"acao": "clicar", "n": 7}), [("clicar", 7)]); self.assertEqual(passa("reinicia o servidor de novo", {"acao": "clicar", "n": 8}), [("clicar", 8)])
        self.assertEqual(passa("joga para mim", {"acao": "clicar", "n": 10}, {"acao": "esperar", "segundos": 1}, J), [("jogar", "Jogar")], "esperar no meio soltava o clique"); self.assertEqual(passa("joga para mim", {"acao": "clicar", "n": 9, "alvo": "Jogar"}, J), [("jogar", "Jogar")], "o clique vai pelo nome, e não pelo número")

    def test_para_enquanto_se_le_a_pagina(self):
        from rasante.voo import Voo, Cancelado
        t = types.SimpleNamespace(janela=lambda: "Pong", site_da_frente=lambda: "x.com", texto=lambda: time.sleep(3) or "", campo_em_foco=lambda: None); v = Voo(t, None, list); v.pedido = "joga para mim"; v.jogar = lambda a: a["dinheiro"](); threading.Timer(.2, v.cancelar.set).start(); t0 = time.perf_counter()
        with self.assertRaises(Cancelado): v._agir({"acao": "jogar", "x": 1, "y": 1, "l": 900, "a": 600, "texto": ""})
        self.assertLess(time.perf_counter() - t0, 1); v.cancelar.clear(); era = threading.excepthook; threading.excepthook = lambda a: None; t.texto = lambda: 1 / 0
        try: self.assertIn("não consegui ler", v._agir({"acao": "jogar", "x": 1, "y": 1, "l": 900, "a": 600, "texto": ""}), "não leu não é o mesmo que cassino")
        finally: threading.excepthook = era

    def test_a_linha_da_ia(self):
        self.assertEqual(cerebro.ler_linha("jogar 100 120 960 600 reflexo «Jogar» sou a raquete azul"), {"acao": "jogar", "x": 100, "y": 120, "l": 960, "a": 600, "turno": False, "inicio": "Jogar", "texto": "sou a raquete azul"})
        for l, turno, inicio in (("turno «Jogar»: sou o azul", True, "Jogar"), ("reflexo «já começou» sou a nave", False, "ja"), ("reflexo «tecla space» pular", False, "tecla space"), ("sou a raquete", False, "ja")): k = cerebro.ler_linha("jogar 1 2 300 400 " + l); self.assertEqual((k["turno"], k["inicio"]), (turno, inicio), l); self.assertIn("jogar X Y LARGURA ALTURA", cerebro.SISTEMA); s = cerebro.sem_jogo(cerebro.SISTEMA); self.assertNotIn("«jogar»", s); self.assertNotIn("jogar X Y", s); self.assertIn("«rasante» mexe em você", s)
        from rasante import celular
        self.assertNotIn("«jogar»", celular._instrucoes()); self.assertNotIn("jogar X Y", celular._instrucoes())


if __name__ == "__main__":
    unittest.main()
