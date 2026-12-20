"""Várias ações na mesma resposta da IA, com uma página que leva tempo para trocar. As peças são as de verdade (laço, `assentada`, `numerar`, `visivel`); só o Windows é de mentira: nada sai para o mouse, o teclado ou a tela.
Nasceu da revisão de 19/12/2026.   python -X utf8 provas/test_adiante.py"""
import os, sys, threading, time, types, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw
from rasante import telas_windows as tw, travas
from rasante.voo import Voo
import test_maos as tm


def figura(cor, aperto=False):
    im = Image.new("L", (160, 100), 255); d = ImageDraw.Draw(im); d.rectangle((0, 0, 160, 9), fill=60)
    for y in range(16, 90, 6): d.rectangle((10, y, 10 + (y * 37 + cor) % 120, y + 3), fill=cor)
    if aperto: d.rectangle((130, 20, 141, 27), fill=120)      # o botão afundou: um cantinho da tela
    return im


class Mundo:
    """`paginas` = {nome: [(nome, x, y, l, a, papel)]}; `vai` = {botão clicado: (página, em quantos segundos)}. Apertar muda um cantinho da tela na hora."""
    def __init__(self, paginas, vai, inicio="velha", le=0.0, mudo=()):
        self.p, self.vai, self.le, self.mudo = {p: [(*i, f"{p}/{i[0]}/{n}") for n, i in enumerate(l)] for p, l in paginas.items()}, vai, le, mudo
        self.linha, self.aperto, self.fez, self.lendo, self.pico = [(0.0, inicio)], 9e9, [], 0, 0
        t, u = tm.Base.tela(types.SimpleNamespace(), "", ()); self.t, self.u = t, u; del t.assentar, t.fez_efeito; t.sem_mouse, t.k = False, 1
        t.quadro = self.quadro; r = t.rotulos; r.em, r.clicaveis, r.elemento, r.trazer = self.em, self.clicaveis, lambda e, *a, **k: e if any(i[6] == e for i in self.agora()[1]) else None, lambda *a, **k: None
        envia = u.SendInput; u.SendInput = lambda n, a, s: self.mandou(a) or envia(n, a, s); t._links = None; self.ids = {p: 40 + 50 * n for n, p in enumerate(self.p)}

    def agora(self):
        t = time.perf_counter(); p = [p for q, p in self.linha if q <= t][-1]; return p, self.p[p]

    def quadro(self, idade=0.0):
        p, _ = self.agora(); self.t._adotar(self.t.monitor); time.sleep(.01); return b"", figura(self.ids[p], time.perf_counter() > self.aperto and p == self.linha[-2][1] if len(self.linha) > 1 else time.perf_counter() > self.aperto)

    def ali(self, x, y): return next((i for i in self.agora()[1] if i[1] <= x < i[1] + i[3] and i[2] <= y < i[2] + i[4]), None)

    def em(self, x, y):
        i = self.ali(x, y); calado = self.agora()[0] in self.mudo; return {"texto": i[0] if i and not calado else "", "senha": False, "id": i[6] if i else ""}

    def clicaveis(self, h):
        self.lendo += 1; self.pico = max(self.pico, self.lendo)
        try:
            l = self.agora()[1]; time.sleep(self.le.get(self.agora()[0], 0) if isinstance(self.le, dict) else self.le); return l
        finally:
            self.lendo -= 1

    def mandou(self, a):
        for e in a:
            if e.type == 0 and e.u.mi.dwFlags == 2:
                i = self.ali(*self.u.pos); self.fez.append((self.agora()[0], "clicou", i[0] if i else None)); self.aperto = time.perf_counter() + .02
                if i and (v := self.vai.get(i[0])): self.linha.append((time.perf_counter() + v[1], v[0]))
            elif e.type == 1 and e.u.ki.dwFlags & 4 and not e.u.ki.dwFlags & 2:
                if self.fez and self.fez[-1][1] == "digitou" and self.fez[-1][0] == self.agora()[0]: self.fez[-1] = (*self.fez[-1][:2], self.fez[-1][2] + chr(e.u.ki.wScan))
                else: self.fez.append((self.agora()[0], "digitou", chr(e.u.ki.wScan)))

    def voar(self, *respostas, pedido="abre a privacidade", falas=(), abrir=None, largar=None):
        """`falas` = [(segundos, texto)] ditas depois do pedido."""
        ia = tm.Ia(*[list(r) if isinstance(r, (list, tuple)) else r for r in respostas]); t0 = time.perf_counter(); fila = [(0, pedido), *falas]; self.avisos = []
        def ouvir():
            n = [(x, True) for q, x in fila if time.perf_counter() - t0 >= q]; fila[:] = [f for f in fila if time.perf_counter() - t0 < f[0]]; return n
        v = Voo(self.t, ia, ouvir, lambda q, d: self.avisos.append((time.perf_counter() - t0, q, d)), abrir=abrir); self.voo = v; v.voar(lambda: not fila); self.s = time.perf_counter() - t0; return ia

    cliques = property(lambda s: [(p, o) for p, q, o in s.fez if q == "clicou"])


P = {"acao": "pronto", "diz": "fim"}
CLICA = lambda n, alvo="": {"acao": "clicar", "n": n, "alvo": alvo}
ENTRA = lambda nome: {"acao": "entrar", "alvo": nome}
DIGITA = lambda t: {"acao": "digitar", "texto": t}
ESPERA = {"acao": "esperar", "segundos": 2}


class Base(unittest.TestCase):
    def setUp(self): self.u = tw.u32
    def tearDown(self): tw.u32 = self.u


class BotaoErrado(Base):
    VELHA = [("Configurações", 100, 100, 100, 20, "Button"), ("Privacidade", 600, 600, 80, 20, "Hyperlink")]      # o link do rodapé

    def test_mesmo_nome_na_tela_velha(self):
        """A página nova leva 0,9 s; a velha tem, no rodapé, um link com o mesmo nome."""
        m = Mundo({"velha": self.VELHA, "nova": [("Voltar", 10, 10, 50, 20, "Button"), ("Privacidade", 200, 300, 80, 20, "TabItem")], "fim": [("Ok", 1, 1, 20, 20, "Button")]}, {"Configurações": ("nova", .9), "Privacidade": ("fim", .1)})
        m.voar([CLICA(1, "Configurações"), ENTRA("Privacidade")], P); self.assertEqual(m.cliques, [("velha", "Configurações"), ("nova", "Privacidade")])

    def test_lista_velha_quando_a_leitura_da_nova_demora(self):
        """A página nova é pesada: ler os botões dela leva 1,5 s, e o navegador ocupado não diz o que há no ponto. Não vale clicar onde o nome estava na página de antes."""
        for titulo in ("Cadastros", "Ajustes"):
            m = Mundo({"velha": self.VELHA, "nova": [("Excluir conta", 560, 590, 200, 40, "Button")]}, {"Configurações": ("nova", .1)}, le={"nova": 1.5}, mudo=("nova",)); threading.Timer(.4, lambda: setattr(m.u, "titulo", titulo)).start()
            m.voar([CLICA(1, "Configurações"), ENTRA("Privacidade")], P); self.assertEqual(m.cliques, [("velha", "Configurações")], titulo)

    def test_numero_da_lista_que_a_ia_viu(self):
        """«clicar #2 Filtros», «entrar Este mês», «clicar #3 Aplicar»: o #3 é o da lista que a IA recebeu, não o da lista relida no caminho."""
        fora = [("Filtros", 10, 100, 80, 20, "Button"), ("Aplicar", 10, 200, 80, 20, "Button")]
        m = Mundo({"velha": [("Busca", 10, 10, 80, 20, "Edit"), *fora], "nova": [("Busca", 10, 10, 80, 20, "Edit"), ("Este mês", 10, 60, 80, 20, "Button"), ("Arquivar todos", 10, 80, 80, 18, "Button"), *fora]}, {"Filtros": ("nova", .1)})
        m.voar([CLICA(2, "Filtros"), ENTRA("Este mês"), CLICA(3, "Aplicar")], P, pedido="filtra por este mês"); self.assertNotIn(("nova", "Arquivar todos"), m.cliques); self.assertEqual(m.cliques[:2], [("velha", "Filtros"), ("nova", "Este mês")])

    def test_nome_parecido_nao_e_o_nome(self):
        """«entrar NOME» sem ter visto a tela: só com exatamente aquele nome."""
        m = Mundo({"velha": self.VELHA, "nova": [("Sair de todos os aparelhos", 200, 300, 180, 20, "Button")]}, {"Configurações": ("nova", .1)})
        ia = m.voar([CLICA(1, "Configurações"), ENTRA("Sair")], P, pedido="sai da conta"); self.assertEqual(m.cliques, [("velha", "Configurações")]); self.assertIn("«Sair»", ia.ouviu[1])


    def test_mesmo_lugar_so_vale_se_a_pagina_trocou(self):
        """O menu do lado é igual nas duas páginas. Trocou o título? É a nova. Não trocou? Pode ser a de antes: quem decide é a IA, vendo."""
        for titulo, quer in (("Ajustes", [("velha", "Configurações"), ("nova", "Privacidade")]), ("(3) Cadastros", [("velha", "Configurações")])):
            m = Mundo({"velha": self.VELHA, "nova": [("Voltar", 10, 10, 50, 20, "Button"), self.VELHA[1]]}, {"Configurações": ("nova", .2)}); threading.Timer(.9, lambda: setattr(m.u, "titulo", titulo)).start()
            ia = m.voar([CLICA(1, "Configurações"), ENTRA("Privacidade")], P); self.assertEqual(m.cliques, quer, titulo); self.assertEqual("já estava na tela antes" in ia.ouviu[1], len(quer) == 1)

    def test_fora_da_parte_visivel_so_na_pagina_nova(self):
        """`trazer` rola até o link. Se a página de antes também o tinha lá embaixo, rolar agora seria entrar no dela."""
        for tinha, quer in ((True, 0), (False, 1)):
            m = Mundo({"velha": self.VELHA[:1], "nova": [("Voltar", 10, 10, 50, 20, "Button")]}, {"Configurações": ("nova", .2)}); foi = []; m.t.na_pagina = lambda n: tinha; m.t.trazer = lambda n: foi.append(n)
            m.voar([CLICA(1, "Configurações"), ENTRA("Privacidade")], P); self.assertEqual(len(foi), quer)

    def test_dois_passos_sem_perguntar(self):
        m = Mundo({"velha": self.VELHA[:1], "nova": [("Privacidade", 200, 300, 80, 20, "TabItem")], "fim": [("Voltar", 10, 10, 50, 20, "Button"), ("Cookies 12", 300, 400, 90, 20, "Button")], "ok": [("Ok", 1, 1, 20, 20, "Button")]}, {"Configurações": ("nova", .3), "Privacidade": ("fim", .3), "Cookies 12": ("ok", .1)}, le=.2)
        ia = m.voar([CLICA(1, "Configurações"), ENTRA("Privacidade"), ENTRA("Cookies")], P, pedido="abre os cookies"); self.assertEqual(m.cliques, [("velha", "Configurações"), ("nova", "Privacidade"), ("fim", "Cookies 12")]); self.assertEqual(len(ia.ouviu), 2); self.assertLess(m.s, 3.2)

    def test_esperar_entre_o_clique_e_o_entrar(self):
        """«clicar», «esperar», «entrar»: continua sendo um passo que a IA mandou sem ver a tela."""
        m = Mundo({"velha": self.VELHA, "nova": [("Voltar", 10, 10, 50, 20, "Button"), ("Privacidade", 200, 300, 80, 20, "TabItem")]}, {"Configurações": ("nova", .9)})
        m.voar([CLICA(1, "Configurações"), ESPERA, ENTRA("Privacidade")], P); self.assertEqual(m.cliques, [("velha", "Configurações"), ("nova", "Privacidade")])


class SemVolta(Base):
    def test_apagar_sem_ver_a_tela(self):
        """«apaga o e-mail do Carlos»: ela mandou apagar, então a trava deixa passar. Mas a conversa certa ainda não abriu, e o «Excluir» que está na tela é o da outra."""
        m = Mundo({"velha": [("Carlos", 100, 100, 100, 20, "ListItem"), ("Excluir", 600, 20, 60, 20, "Button")], "nova": [("Voltar", 10, 10, 50, 20, "Button"), ("Excluir", 500, 20, 60, 20, "Button")]}, {"Carlos": ("nova", .9)})
        ia = m.voar([CLICA(2, "Carlos"), ENTRA("Excluir")], P, pedido="apaga o e-mail do Carlos"); self.assertEqual(m.cliques, [("velha", "Carlos")]); self.assertIn("Excluir", ia.ouviu[1])


class TextoNoLugarErrado(Base):
    def test_esperar_no_meio_da_resposta_espera(self):
        """«clicar Entrar», «esperar 2», «digitar Ana»: a tela fica em branco na hora e a página só vem depois."""
        m = Mundo({"velha": [("Entrar", 100, 100, 100, 20, "Button")], "meio": [], "nova": [("Nome", 100, 100, 100, 20, "Edit")]}, {"Entrar": ("meio", .05)}); envia = m.mandou
        def mandou(a): envia(a); m.linha.append((m.linha[-1][0] + .6, "nova")) if len(m.linha) == 2 else None
        m.mandou = mandou; q = m.quadro; m.t.quadro = lambda idade=0.0: (b"", Image.new("L", (160, 100), 255)) if m.agora()[0] == "meio" else q(idade)
        m.voar([CLICA(1, "Entrar"), ESPERA, DIGITA("Ana")], P, pedido="entra e escreve Ana"); self.assertEqual([x for x in m.fez if x[1] == "digitou"], [("nova", "digitou", "Ana")])

    def test_digitar_depois_de_entrar_numa_tela_que_a_ia_nao_viu(self):
        """«abrir o e-mail», «entrar Escrever», «digitar Olá»: a janela de escrever ainda não abriu, e cada letra é um atalho do programa."""
        m = Mundo({"velha": [("Algo", 1, 1, 30, 20, "Button")], "nova": [("Escrever", 20, 100, 80, 30, "Button")], "carta": [("Para", 600, 300, 200, 20, "Edit")]}, {"Escrever": ("carta", .5)})
        def abrir(o, dito): m.linha.append((time.perf_counter() + .3, "nova"))
        m.voar([{"acao": "abrir", "o_que": "https://mail.google.com"}, ENTRA("Escrever"), DIGITA("Ola")], P, pedido="abre o e-mail e escreve Ola", abrir=abrir); self.assertEqual(m.cliques, [("nova", "Escrever")]); self.assertNotIn(("nova", "digitou", "Ola"), m.fez)


class AFotoQueAIaRecebe(Base):
    def test_botao_apertado_nao_e_tela_nova(self):
        """«clicar» e «esperar»: só o botão afundou. A página vem 0,35 s depois, e é ela que a IA tem de ver."""
        m = Mundo({"velha": [("Entrar", 100, 100, 100, 20, "Button")], "nova": [("Nome", 100, 100, 100, 20, "Edit")]}, {"Entrar": ("nova", .35)}); vistas = []; a = m.t.assentar
        def assentar(*k): r = a(*k); vistas.append(m.agora()[0]); return r
        m.t.assentar = assentar; m.voar([CLICA(1, "Entrar"), ESPERA], P, pedido="entra"); self.assertEqual(vistas[-1], "nova")


class APessoaNoMeio(Base):
    PAG = {"velha": BotaoErrado.VELHA[:1], "nova": [("Privacidade", 200, 300, 80, 20, "TabItem")]}

    def test_ela_mudou_de_ideia_durante_a_espera(self):
        m = Mundo(self.PAG, {"Configurações": ("nova", 1.0)}); ia = m.voar([CLICA(1, "Configurações"), ENTRA("Privacidade")], P, falas=[(.8, "não, quero segurança")]); self.assertEqual(m.cliques, [("velha", "Configurações")]); self.assertIn("quero segurança", ia.ouviu[1])

    def test_para_durante_a_espera_vale_na_hora(self):
        m = Mundo(self.PAG, {}); t0 = time.perf_counter(); threading.Timer(.9, lambda: m.t.cancelar.set()).start()
        m.voar([{"acao": "abrir", "o_que": "https://x.com"}, ENTRA("Privacidade")], P, abrir=lambda o, d: None); q = [s for s, q, d in m.avisos if q == "cancelou"]; self.assertEqual(m.cliques, []); self.assertTrue(q and q[0] < 1.5, f"largou aos {q and round(q[0], 1)} s; ela pediu aos 0,9")


class UmaLeituraPorVez(Base):
    def test_figura_que_pisca_nao_empilha_leituras(self):
        """Uma animação lenta (um quadro a cada 0,12 s) faz a tela «parar» e «mexer» sem fim: cada parada abria outra leitura da janela inteira, todas ao mesmo tempo."""
        m = Mundo({"velha": [("Ok", 100, 100, 100, 20, "Button")]}, {}, le=.6); t0 = time.perf_counter(); m.t.quadro = lambda idade=0.0: (b"", figura(40 + 90 * (int((time.perf_counter() - t0) / .13) % 2)))
        m.t.antes = figura(250); m.t.assentar(1.2, 2.5); m.t.numerar(m.t.parada_desde); self.assertLessEqual(m.pico, 2)

    def test_a_leitura_em_andamento_serve(self):
        """O ganho da mudança: a lista começa a ser lida assim que a tela para, e `numerar` só espera o resto dela."""
        m = Mundo({"velha": [("Ok", 100, 100, 100, 20, "Button")], "nova": [("Nome", 100, 100, 100, 20, "Edit")]}, {}, le=.3); m.t.antes = m.quadro()[1]; m.linha.append((time.perf_counter() + .2, "nova")); vezes = []; c = m.t.rotulos.clicaveis; m.t.rotulos.clicaveis = lambda h: vezes.append(1) or c(h)
        t = time.perf_counter(); m.t.assentar(1.2, 2.5); t1 = time.perf_counter(); self.assertIn("«Nome»", m.t.numerar(max(t, m.t.parada_desde))); self.assertEqual(len(vezes), 1); self.assertLess(time.perf_counter() - t1, .27)

    def test_voltou_a_mexer_a_leitura_de_antes_nao_serve(self):
        m = Mundo({"velha": [("Ok", 100, 100, 100, 20, "Button")], "meio": [("Carregando", 1, 1, 90, 20, "Button")], "nova": [("Nome", 100, 100, 100, 20, "Edit")]}, {}, le=.05); m.t.antes = m.quadro()[1]; t = time.perf_counter(); m.linha += [(t + .1, "meio"), (t + .3, "nova")]
        m.t.assentar(1.2, 2.5); l = m.t.numerar(max(t, m.t.parada_desde)); self.assertIn("«Nome»", l); self.assertNotIn("Carregando", l)

    def test_video_que_nao_para_pede_lista_de_agora(self):
        """Ela falou enquanto a página trocava, e os nomes foram lidos ali, da página velha. Com um vídeo na tela, ela nunca «para»: a lista tem de ser lida depois da foto."""
        m = Mundo({"velha": [("Ok", 100, 100, 100, 20, "Button")], "nova": [("Nome", 100, 100, 100, 20, "Edit")]}, {}); t0 = time.perf_counter(); m.linha.append((t0 + .3, "nova")); m.t.quadro = lambda idade=0.0: (b"", figura(int((time.perf_counter() - t0) * 900) % 200)); m.t.antes = figura(250)
        threading.Timer(.1, m.t._ler_botoes).start(); m.t.assentar(1.2, 1.0); self.assertIn("«Nome»", m.t.numerar(max(t0, m.t.parada_desde)))

    def test_a_leitura_velha_nao_passa_por_cima_da_nova(self):
        m = Mundo({"velha": [("Ok", 100, 100, 100, 20, "Button")], "nova": [("Nome", 100, 100, 100, 20, "Edit")]}, {}, le={"velha": .5}); m.linha.append((time.perf_counter() + .1, "nova")); m.t._pede_nomes = threading.Event(); m.t._pede_nomes.set()
        th = threading.Thread(target=m.t._nomear, daemon=True); th.start(); time.sleep(.2); m.t._ler_botoes(); time.sleep(.5); m.t.parou.set(); self.assertEqual([x[0] for x in m.t._nomes[2]], ["Nome"])


class NoCelular(unittest.TestCase):
    def tela(self, *nos):
        from rasante import celular as c
        t = c.TelaCelular(types.SimpleNamespace(caiu=threading.Event()), (720, 1560)); t.chegou({"n": 1, "pacote": "x", "titulo": "x", "nos": [dict({"b": b, "t": tx}, **k) for tx, b, k in nos]}); return t

    def test_o_nome_da_linha_e_o_titulo_dela(self):
        linha = ("Privacidade Permissões, atividade da conta", [0, 300, 720, 120], {"c": 1, "j": 2}); t = self.tela(linha, ("Privacidade", [40, 310, 300, 40], {"d": 1}), ("Sair de todos os aparelhos", [0, 600, 720, 120], {"c": 1}))
        v = t.visivel("Privacidade"); self.assertEqual(v[0], linha[0]); self.assertTrue(t.exato("Privacidade", v)); self.assertFalse(t.exato("Sair", t.visivel("Sair")))

    def test_as_instrucoes_nao_falam_de_numero_de_botao(self):
        from rasante import celular as c
        s = c._instrucoes(); self.assertNotRegex(s, r"#\d|#N"); self.assertNotIn("limite de 4", s)


class NoLinux(unittest.TestCase):
    def test_sem_os_nomes_nao_espera(self):
        from test_base import Falso, Ia
        t = Falso("Abrir"); t.sabe_os_nomes = False; t.visivel = lambda n, adotar=True: None; ia = Ia([{"acao": "clicar", "x": 5, "y": 5, "alvo": "Abrir"}, ENTRA("Privacidade")], P); f = [["abre"]]; t0 = time.perf_counter()
        Voo(t, ia, lambda: [(x, True) for x in (f.pop(0) if f else [])], lambda q, d: None).voar(lambda: not f); self.assertLess(time.perf_counter() - t0, 1); self.assertIn("use o ponto", ia.ouviu[1])


class MeiaTarefa(unittest.TestCase):
    """«pronto» na mesma resposta do clique, com mais coisa no pedido: olha de novo, uma vez. Mas só quando falta mesmo, e nunca depois do que não tem volta."""
    C, A = {"acao": "clicar", "x": 5, "y": 5, "alvo": "Entrar"}, {"acao": "achar", "texto": "Pix do João"}
    E, D = {"acao": "escrever", "texto": "São três pontos."}, {"acao": "digitar", "texto": "oi"}
    PR = staticmethod(lambda d="": {"acao": "pronto", "diz": d})

    def voar(self, fala, *ia, rotulo="Entrar", janela="", **k):
        from test_base import Falso, Ia
        t = Falso(rotulo); t.jan = janela; t.achar = lambda x: (x, 1, 1, 9, 9); f, dito = [[fala]], []; ia = Ia(*ia); Voo(t, ia, lambda: [(x, True) for x in (f.pop(0) if f else [])], lambda q, d: q in ("diz", "escrever") and dito.append(d), **k).voar(lambda: not f); return t, ia, dito

    def test_a_resposta_escrita_e_a_resposta(self):
        """Texto inteiro no cartão e «pronto»: não mexeu em nada, então não há tela nova para olhar. Pedir de novo fazia a IA escrever tudo outra vez."""
        t, ia, dito = self.voar("resume essa página e me fala os pontos principais", [self.E, self.PR()], [self.E, self.PR()]); self.assertEqual((len(ia.ouviu), len([d for d in dito if d])), (1, 1))

    def test_achou_e_respondeu(self):
        t, ia, dito = self.voar("abre o extrato e procura o Pix do João", self.C, [self.A, self.PR("Foi no dia 3.")]); self.assertEqual((len(ia.ouviu), dito), (2, ["Foi no dia 3."]))

    def test_o_recado_dela_para_outra_pessoa_nao_e_ordem(self):
        """Mensagem mandada, «pronto»: olhar de novo com «faça o que falta» é pedir para mandar outra vez."""
        for fala in ("manda pro Marcelo: me diz se você vem", "manda para o João: abre o portão, liga a luz e fecha a porta", "escreve abre a porta e entra, e manda"):
            t, ia, dito = self.voar(fala, [self.D, {"acao": "clicar", "x": 5, "y": 5, "alvo": "Enviar"}, self.PR()], rotulo="Enviar"); self.assertEqual((len(ia.ouviu), t.feito), (1, ["digitou oi", "clique"]), fala)

    def test_depois_do_que_nao_tem_volta_nao_se_pede_mais(self):
        t, ia, dito = self.voar("abre a conversa do João e envia o que está escrito", [{"acao": "clicar", "x": 5, "y": 5, "alvo": "Enviar"}, self.PR()], rotulo="Enviar"); self.assertEqual((len(ia.ouviu), t.feito), (1, ["clique"]))
        t, ia, dito = self.voar("abre a conversa do João e envia o que está escrito", [{"acao": "tecla", "tecla": "Enter"}, self.PR()], janela="João - WhatsApp"); self.assertEqual((len(ia.ouviu), t.feito), (1, ["Enter"]))

    def test_o_recado_diz_para_nao_repetir(self):
        t, ia, dito = self.voar("abre os ajustes e liga o modo escuro", [self.C, self.PR()], self.PR()); self.assertIn("Não repita", ia.ouviu[1])
        t, ia, dito = self.voar("me fala onde fica o botão", [self.A, self.PR()], self.PR("No alto.")); self.assertIn("pediu para ouvir", ia.ouviu[1]); self.assertNotIn("mais de uma coisa", ia.ouviu[1]); self.assertIn("No alto.", dito)

    def test_conta_de_ordens(self):
        for fala, n in (("escreve abre a porta e entra", 1), ("manda para o João: abre o portão, liga a luz e fecha a porta", 1), ("fala pra Ana: fecha a porta e apaga a luz", 1), ("abre a conversa da Lu e responde: entra e fecha a porta", 2),
                        ("clica em salvar, não, clica em cancelar", 1), ("abre o Gmail, quer dizer, abre o Outlook", 1), ("abre os pedidos, não mexe em nada, e clica no da Bia", 2), ("vai lá e clica em Salvar", 1), ("abre o relatório e me mostra", 1), ("abre o relatório e mostra pra mim", 1),
                        ("faz o seguinte, abre o e-mail", 1), ("clica em salvar, clica em salvar", 1), ("vai em configurações e clica em privacidade", 2), ("abre o relatório de vendas e me fala o total do mês", 2), ("cadastra um cliente novo: nome João, e salva", 2)):
            self.assertEqual(travas.passos(fala), n, fala)

    def test_abrir_a_porta_de_entrada_nao_vale_por_duas(self):
        """O Gmail abre sempre em /mail/u/0: isso não é «e clica em Escrever»."""
        for url, n in (("https://mail.google.com/mail/u/0/#inbox", 2), ("https://www.google.com/maps", 2), ("https://www.linkedin.com/feed/", 2), ("https://www.google.com/maps/search/padaria", 1), ("https://www.youtube.com/feed/library", 1), ("https://mail.google.com/mail/u/0/#inbox?compose=new", 1), ("https://mail.google.com/mail/u/0/#settings/general", 1)):
            t, ia, dito = self.voar("abre o site e clica em Escrever", [{"acao": "abrir", "o_que": url}, self.PR()], self.PR(), abrir=lambda *a, **k: ""); self.assertEqual(len(ia.ouviu), n, url)

    def test_professor_nao_muda(self):
        from test_base import Falso, Ia
        t = Falso("Entrar"); f = [["abre os pedidos e mostra o da Bia"]]; ia = Ia([self.C, self.PR()]); v = Voo(t, ia, lambda: [(x, True) for x in (f.pop(0) if f else [])], lambda q, d: None); v.professor = True; v.voar(lambda: not f); self.assertEqual((len(ia.ouviu), t.feito), (1, []))


if __name__ == "__main__":
    unittest.main()
