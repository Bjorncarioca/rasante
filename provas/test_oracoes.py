"""Agir enquanto ela fala (20/12/2026, contra o Skydive): as ordens que já se entregam antes de a frase acabar, o que tem de esperar, e as que saem em fila sem IA."""
import sys, threading, time, unittest
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
from rasante import oracoes, reflexos, travas
from rasante.oracoes import Oracoes
from rasante import voo as voo_
from rasante.voo import Voo
from test_base import Falso, Ia


def falar(frase, pode=True):
    """As palavras chegando uma a uma, como a transcrição de quem está falando. ([(com quantas palavras, a ordem)], o resto)."""
    o, saiu, w = Oracoes(), [], frase.split()
    for i in range(1, len(w) + 1): saiu += [(i, x) for x in o.parcial(" ".join(w[:i]), pode)]
    return saiu, o.resto(frase)


class Ordens(unittest.TestCase):
    def test_a_primeira_sai_quando_ela_comeca_a_segunda(self):
        s, r = falar("abre os pedidos, depois abre o pedido da Bia e mostra a nota fiscal dela"); self.assertEqual(([x for _, x in s], r), (["abre os pedidos", "abre o pedido da Bia"], "mostra a nota fiscal dela")); self.assertLessEqual(s[0][0], 6, "não espera a frase acabar (são 14 palavras)")
        self.assertEqual(falar("vai em configurações, entra em privacidade e desativa o histórico"), ([(5, "vai em configurações"), (9, "entra em privacidade")], "desativa o histórico"))
        self.assertEqual(falar("abre o YouTube e procura gatos e clica no primeiro"), ([(9, "abre o YouTube e procura gatos")], "clica no primeiro"), "o site e a busca são um endereço só")

    def test_o_que_tem_de_esperar_ela_acabar(self):
        for f in ("clica em comprar e confirma", "abre os pedidos, não, abre os clientes", "escreve para a Ana: abre a porta e entra", "se tiver mensagem nova, abre o WhatsApp e responde", "quando chegar o e-mail, abre ele e me avisa", "manda oi para a Ana e abre o Instagram", "apaga o primeiro e abre o segundo",
                  "responde que sim e volta", "desativa o histórico e volta", "abre os pedidos quer dizer os clientes e clica no primeiro", "paga o boleto e fecha a aba", "publica o post e abre o perfil"): self.assertEqual(falar(f), ([], f), f)
        self.assertEqual(falar("abre o Gmail e apaga o e-mail do Carlos e abre o WhatsApp"), ([(6, "abre o Gmail")], "apaga o e-mail do Carlos e abre o WhatsApp"), "o que vem depois do que não tem volta também espera")
        self.assertEqual(falar("abre os pedidos e clica no primeiro", pode=False), ([], "abre os pedidos e clica no primeiro"))

    def test_nao_e_outra_ordem(self):
        for f in ("quero abrir o relatório de vendas", "clica no botão salvar", "abre a pasta de compra e venda", "qual é a conta que vence amanhã", "João, Maria e José", "abre o", ""): self.assertEqual(falar(f), ([], f), f)

    def test_a_ultima_palavra_ainda_muda(self):
        o = Oracoes(); self.assertEqual(o.parcial("abre os pedidos e abre"), [], "ainda pode ser «abre os pedidos e abre-latas»: espera repetir"); self.assertEqual(o.parcial("abre os pedidos e abre o"), ["abre os pedidos"]); self.assertEqual(o.parcial("abre os pedidos e abre o da Bia"), [], "não entrega duas vezes")
        o = Oracoes(); o.parcial("abre os pedido e abre a"); o.parcial("abre os pedido e abre a Bia"); self.assertEqual(o.resto("Abre os pedidos, e abre a Bia."), "abre a Bia.", "a transcrição final acertou uma letra: continua sendo a mesma ordem")
        self.assertEqual(o.resto("Fecha tudo e abre a Bia."), "Fecha tudo e abre a Bia.", "mudou o começo: vai inteira"); o.nova(); self.assertEqual(o.resto("abre a Bia"), "abre a Bia")


class Site(Falso):
    """Um site de mentira: cada clique troca a tela, depois de `demora`."""
    def __init__(self, paginas, demora=0.0):
        super().__init__(); self.p, self.onde, self.vem, self.demora, self.t = paginas, "/", None, demora, 0.0
    def _ver(self):
        if self.vem and time.perf_counter() >= self.t: self.onde, self.vem = self.vem, None
        return self.p[self.onde]
    def nomes(self): return [(n, 10, 20 + 60 * i, 200, 40) for i, n in enumerate(self._ver())]
    def visivel(self, d, adotar=True): return reflexos.escolher(d, self.nomes())
    def rotulo(self, x, y): return {"texto": next((n[0] for n in self.nomes() if n[2] <= y < n[2] + 40), ""), "senha": False}
    def reler(self, desde): return True
    def assentar(self, *a):
        while self.vem and self.vem in self.p and self.demora < .5: self._ver(); time.sleep(.005)
        return b""
    def clicar(self, x, y, v=1): n = self.rotulo(x, y)["texto"]; self.feito.append(n); self.vem, self.t = self._ver().get(n) or self.vem, time.perf_counter() + self.demora
    def fez_efeito(self, s=0): return True


PAGINAS = {"/": {"Pedidos": "/p", "Configurações": "/c"}, "/p": {"Pedidos": "/p", "Configurações": "/c", "Abrir pedido de Ana": "/a", "Abrir pedido de Bia": "/b", "Cancelar pedido de Caio": "/x"}, "/b": {"Ver nota fiscal": "/n", "Voltar": "/p"}, "/n": {"Baixar": "/n"}, "/c": {"Conta": "/o", "Privacidade": "/v"}, "/v": {"Desativar histórico": "/f", "Excluir conta": "/x"}, "/f": {}, "/a": {}, "/x": {}, "/o": {}}


class Programas:
    nomes = {}
    def achar(self, n): return None


class EmFila(unittest.TestCase):
    def voar(self, *falas, ia=(), demora=.02, **k):
        t, ia = Site(PAGINAS, demora), Ia(*ia); f, dito = [list(x) for x in falas], []
        v = Voo(t, ia, lambda: f.pop(0) if f else [], lambda q, d: dito.append((q, d)), reflexo=lambda x, nav: reflexos.ler(x, Programas(), True, t.visivel), clique_em=reflexos.clique_em, **k); v.voar(lambda: not f); self.v, self.dito = v, dito; return t, ia

    def test_a_frase_inteira_sai_sem_ia(self):
        for fala, fez in (("vai em configurações, entra em privacidade e desativa o histórico", ["Configurações", "Privacidade", "Desativar histórico"]), ("abre os pedidos, depois abre o pedido da Bia e mostra a nota fiscal dela", ["Pedidos", "Abrir pedido de Bia", "Ver nota fiscal"])):
            t, ia = self.voar([(fala, True)]); self.assertEqual((t.feito, ia.ouviu), (fez, []), fala)

    def test_entregue_aos_pedacos_enquanto_ela_fala(self):
        t, ia = self.voar([("abre os pedidos", False)], [], [("abre o pedido da Bia", False)], [], [("mostra a nota fiscal dela", True)]); self.assertEqual((t.feito, ia.ouviu), (["Pedidos", "Abrir pedido de Bia", "Ver nota fiscal"], []))

    def test_a_ia_so_faz_o_que_o_botao_nao_diz(self):
        t, ia = self.voar([("abre os pedidos e me fala quantos são", True)], ia=[{"acao": "pronto", "diz": "São três."}]); self.assertEqual(t.feito, ["Pedidos"]); self.assertEqual(len(ia.ouviu), 1); self.assertIn("cliquei em «Pedidos»", ia.ouviu[0]); self.assertTrue(ia.ouviu[0].split("Ela disse até agora")[1].split("\n")[0].endswith("me fala quantos são"), "a IA só recebe o que falta")

    def test_o_que_o_botao_faz_a_mais_nao_se_aperta(self):
        t, ia = self.voar([("abre os pedidos e abre o pedido do Caio", True)], ia=[{"acao": "pronto", "diz": "Não achei."}]); self.assertEqual(t.feito, ["Pedidos"], "«Cancelar pedido de Caio» não é abrir")
        t, ia = self.voar([("vai em configurações, entra em privacidade e exclui a conta", True)]); self.assertEqual((t.feito, len(ia.ouviu)), (["Configurações", "Privacidade"], 1), "o que não tem volta é com a IA, que olha a tela antes")

    def test_pagina_lenta_nao_aperta_o_botao_da_tela_velha(self):
        t = Site({"/": {"Pedidos": "/p", "Conta": "/x"}, "/p": {"Pedidos": "/p", "Conta": "/o"}, "/x": {}, "/o": {}}, 5); ia = Ia({"acao": "pronto", "diz": "ok"}); f = [[("abre os pedidos e abre a conta", True)]]
        Voo(t, ia, lambda: f.pop(0) if f else [], reflexo=lambda x, nav: reflexos.ler(x, Programas(), True, t.visivel), clique_em=reflexos.clique_em).voar(lambda: not f); self.assertEqual(t.feito, ["Pedidos"], "«Conta» é a da tela de antes: quem olha é a IA"); self.assertEqual(len(ia.ouviu), 1)

    def test_a_ia_sabe_que_a_ordem_esta_inteira(self):
        fala = [True]; t, ia = self.voar([("abre o relatório de vendas", False)], ia=[{"acao": "pronto", "diz": ""}], falando=lambda: fala and (fala.pop() if len(fala) > 9 else True)); self.assertIn("esta ordem já está completa", ia.ouviu[0]); self.assertNotIn("(ainda falando)", ia.ouviu[0])


class NoOuvido(unittest.TestCase):
    def ouvir(self, textos, fim, **k):
        from rasante import ouvidos as o; antes = o.Fala.carregar, o.Fala.escrever; self.addCleanup(lambda: (setattr(o.Fala, "carregar", antes[0]), setattr(o.Fala, "escrever", antes[1]))); o.Fala.carregar = classmethod(lambda c: None); o.Fala.escrever = classmethod(lambda c, p: p if isinstance(p, str) else "")
        class T(str): pass
        x = o.Ouvido(type("F", (), {"iniciar": lambda s: None, "encerrar": lambda s: None, "ler": lambda s: time.sleep(.01)})(), **k); x._acertar = lambda t: t; saiu = []
        th = threading.Thread(target=x._escrever, daemon=True); th.start(); x.frase = 1
        for t in textos: x.pedidos.put(("parcial", t, time.perf_counter())); time.sleep(.03); saiu += x.falas()
        meio = list(saiu); x._fecha = True; x.pedidos.put(("fecha", fim, time.perf_counter(), 1)); x.corte.pausa = 0; time.sleep(.08); saiu = x.falas(); x.encerrar.set(); th.join(1); return meio, saiu

    P = ["abre os", "abre os pedidos e", "abre os pedidos e abre o", "abre os pedidos e abre o da Bia"]
    def test_entrega_no_meio_e_o_resto_no_fim(self):
        self.assertEqual(self.ouvir(self.P, "Abre os pedidos e abre o da Bia.", adianta=lambda: True), ([("abre os pedidos", False)], [("abre o da Bia.", True)])); self.assertEqual(self.ouvir(self.P, "Abre os pedidos e abre o da Bia."), ([], [("Abre os pedidos e abre o da Bia.", True)]), "desligado, é como sempre foi")

    def test_com_voz_cadastrada_so_se_ja_se_sabe_que_e_ela(self):
        self.assertEqual(self.ouvir(self.P, "Abre os pedidos e abre o da Bia.", adianta=lambda: True, outra=lambda p, e: False), ([], [("Abre os pedidos e abre o da Bia.", True)]))


Emenda = getattr(oracoes, "Emenda", str)


class Revisao(unittest.TestCase):
    """O que a revisão de 20/12/2026 achou: cada uma falhava."""
    voar = EmFila.voar

    def test_so_sai_antes_o_que_so_mostra(self):
        for f in ("faz um pix para a Ana e abre o Gmail", "faz o pagamento e abre o Gmail", "esvazia a lixeira e abre o Gmail", "finaliza o pedido e abre o próximo", "ativa a campanha e abre o gerenciador", "compartilha a tela e abre o Meet", "liga pra Ana e abre a agenda", "fecha a aba e abre o Gmail", "clica em finalizar compra e abre o Gmail",
                  "lembra que eu prefiro o Chrome e abre os links nele", "a partir de agora, abre o Gmail e mostra só os não lidos", "bom dia, abre o Gmail e abre a agenda", "o João chegou em casa e vai na loja amanhã", "eu fui no mercado, compra pão pra mim", "fecha a porta e volta aqui",
                  "abre o WhatsApp e pede pra Ana, abre a loja mais cedo", "abre o site, mas salva antes", "abre os pedidos, abre não, os clientes", "abre a pasta corta e cola do João", "abre o perfil da empresa, marca Nike do Brasil"): self.assertEqual(falar(f), ([], f), f)

    def test_chamar_pelo_nome_nao_atrasa_e_o_verbo_ser_nao_some(self):
        s, r = falar("Rasante, abre os pedidos, depois abre o da Bia e mostra a nota"); self.assertEqual(([x for _, x in s], r), (["Rasante, abre os pedidos", "abre o da Bia"], "mostra a nota")); self.assertEqual([x for _, x in falar("tá bom, abre os pedidos e abre o da Bia")[0]], ["tá bom, abre os pedidos"]); self.assertEqual([x for _, x in falar("quero que você abra os pedidos e mostra o da Bia")[0]], ["quero que você abra os pedidos"])
        s, r = falar("abre o Uber e vê quanto é, depois abre o 99 agora"); self.assertEqual(([x for _, x in s], r), (["abre o Uber e vê quanto é"], "abre o 99 agora"), "«é» não é «e»")

    def test_a_transcricao_final_trocou_o_nome(self):
        for antes, fim, falta in (("abre o pedido da Bia e mostra a nota", "Abre o pedido da Lia e mostra a nota.", "Abre o pedido da Lia e mostra a nota."), ("abre o pedido 15 e mostra a nota", "Abre o pedido 50 e mostra a nota.", "Abre o pedido 50 e mostra a nota."),
                                  ("abre os pedidos, abre o da Bia e mostra a nota", "Abre os pedidos, abre o da Lia e mostra a nota.", "abre o da Lia e mostra a nota.")):
            o = Oracoes(); [o.parcial(" ".join(antes.split()[:i])) for i in range(1, 20)]; self.assertEqual(o.resto(fim), falta); self.assertIsInstance(o.resto(fim), Emenda)

    def test_botao_de_outra_pessoa_ou_de_outra_coisa(self):
        e = lambda dito, *n: (a := reflexos.escolher(dito, [(x, 10, 20 + 60 * i, 200, 40) for i, x in enumerate(n)])) and a[0]
        for dito, *n in (("pedido da Ana", "Abrir pedido de Ana Alencar", "Abrir pedido de Ana Costa"), ("pedido da Bia", "Pedido de Bia Xavier", "Pedido de Bia Souza"), ("pedido de Caio", "Cancelar pedido de Caio"), ("pedido 123", "Cancelar pedido 123"), ("pedido da Bia", "Cancela pedido de Bia"), ("pedido da Bia", "Delete pedido Bia"), ("nota do cliente", "Cliente sem nota")): self.assertIsNone(e(dito, *n), (dito, n))
        self.assertEqual(e("pedido da Bia", "Cancelar pedido de Bia", "Abrir pedido de Bia"), "Abrir pedido de Bia"); self.assertEqual(e("cancelar pedido 123", "Cancelar pedido 123", "Abrir pedido 123"), "Cancelar pedido 123")

    def test_ordem_que_e_o_botao_so_se_da_para_desfazer(self):
        ler = lambda f, *n: reflexos.ler(f, Programas(), True, lambda d: reflexos.escolher(d, [(x, 10, 20 + 60 * i, 200, 40) for i, x in enumerate(n)]))[0]
        for f, b in (("aprova o pagamento da Ana", "Aprovar pagamento de Ana"), ("estorna a venda da Ana", "Estornar venda de Ana"), ("cancela a nota fiscal da Bia", "Cancelar nota fiscal de Bia"), ("liga para a Ana", "Ligar para Ana"), ("entra aí", "Entrar"), ("fecha", "Fechar"), ("conta", "Contar")): self.assertEqual(ler(f, b), [], f)
        for f, b in (("desativa o histórico", "Desativar histórico"), ("mostra o boleto de março", "Ver boleto de março"), ("ativa a conta", "Ativar conta")): self.assertTrue(ler(f, b), f)

    def test_site_lento_nao_aperta_o_botao_da_janela_de_antes(self):
        abriu = []; antes = dict(PAGINAS); PAGINAS["/"] = {**antes["/"], "Inscrições": "/x"}
        try: t, ia = self.voar([("abre o YouTube e clica em Inscrições", True)], ia=[{"acao": "pronto", "diz": ""}], abrir=lambda o, *a: abriu.append(o))
        finally: PAGINAS["/"] = antes["/"]
        self.assertEqual((len(abriu), t.feito, len(ia.ouviu)), (1, [], 1))

    def test_frase_nova_com_o_menu_no_mesmo_lugar_e_na_hora(self):
        m = {"Pedidos": "/p", "Clientes": "/c", "Próxima": "/p"}; antes = dict(PAGINAS); PAGINAS.clear(); PAGINAS.update({"/": m, "/p": m, "/c": m})
        try: t, ia = self.voar([("abre os pedidos", True)], [], [("abre os clientes", True)], [], [("clica em próxima", True)], [], [("clica em próxima", True)])
        finally: PAGINAS.clear(); PAGINAS.update(antes)
        self.assertEqual((t.feito, ia.ouviu), (["Pedidos", "Clientes", "Próxima", "Próxima"], []))

    def test_conversa_cortada_no_meio_continua_sendo_conversa(self):
        antes = dict(PAGINAS["/"]); PAGINAS["/"]["Entrar em contato"] = PAGINAS["/"]["Entrar"] = "/x"; f = [[("abre a porta", False)], [], [(Emenda("entra em contato"), True)]]
        try: t, ia = self.voar(*f, ia=[{"acao": "ignorar"}, {"acao": "ignorar"}], falando=lambda: True)
        finally: PAGINAS["/"].clear(); PAGINAS["/"].update(antes)
        self.assertEqual(t.feito, []); self.assertEqual(len(ia.ouviu), 2); self.assertIn("ignorar", ia.ouviu[0]); self.assertIn("abre a porta e entra em contato", ia.ouviu[1])

    def test_o_resto_da_frase_nao_e_o_sim(self):
        antes = dict(PAGINAS["/"]); PAGINAS["/"].clear(); PAGINAS["/"]["Publicar"] = "/x"
        try: t, ia = self.voar([("abre o anúncio da Ana", False)], [], [], [(Emenda("vai em frente"), True)], ia=[{"acao": "clicar", "x": 20, "y": 30, "alvo": "Publicar"}, {"acao": "pronto", "diz": "ok"}], falando=lambda: True)
        finally: PAGINAS["/"].clear(); PAGINAS["/"].update(antes)
        self.assertIn("pergunta", [q for q, _ in self.dito]); self.assertEqual(t.feito, [], "ela nem tinha visto a pergunta")

    def test_a_ia_sabe_o_que_ja_se_fez_da_mesma_frase(self):
        class C(Ia): c = object()
        t, f, ia = Site(PAGINAS, .02), [[("qual é a capital da França?", True)], [], [], [("abre os pedidos", False)], [], [(Emenda("abre o pedido da Bia"), False)], [], [(Emenda("me fala o telefone dela"), True)]], C({"acao": "pronto", "diz": "Paris"}, {"acao": "pronto", "diz": "3333"})
        Voo(t, ia, lambda: f.pop(0) if f else [], reflexo=lambda x, nav: reflexos.ler(x, Programas(), True, t.visivel), clique_em=reflexos.clique_em, falando=lambda: bool(f)).voar(lambda: not f); self.assertEqual(t.feito, ["Pedidos", "Abrir pedido de Bia"]); self.assertIn("abre o pedido da Bia", ia.ouviu[-1])

    def test_o_resto_da_frase_nao_entra_no_que_se_aprende(self):
        aprendeu = []; h = type("H", (), {"lembrar": lambda *a: None, "caminho": lambda *a: None, "esquecer": lambda *a: None, "aprender": lambda s, *a: aprendeu.append(a), "aprender_caminho": lambda *a: None})(); conta = {"acao": "clicar", "x": 20, "y": 90, "alvo": "Configurações"}
        self.voar([("abre o painel de vendas", False)], [(Emenda("mostra o gráfico do mês"), True)], ia=[[conta, {"acao": "pronto", "diz": ""}], {"acao": "pronto", "diz": "ok"}], falando=lambda: True, habitos=h); self.assertEqual(aprendeu, [("abre o painel de vendas", "", "Configurações")])

    def test_a_aposta_e_o_mesmo_texto_do_pedido(self):
        n, apostou = [0], []
        def falas(): n[0] += 1; return {1: [("abre os pedidos", False)], 40: [(Emenda("me fala quantos são"), True)]}.get(n[0], [])
        t, ia = Site(PAGINAS, .01), Ia({"acao": "pronto", "diz": "três"}); ia.apostar = lambda foto, texto: apostou.append(texto)
        Voo(t, ia, falas, reflexo=lambda x, nav: reflexos.ler(x, Programas(), True, t.visivel), clique_em=reflexos.clique_em, falando=lambda: n[0] < 40, respiro=lambda: (1.0, "me fala quantos são") if 20 < n[0] < 40 else None).voar(lambda: n[0] > 45)
        corta = lambda x: x[x.index("Você fez"):] if "Você fez" in x else x[x.index("Ela disse até"):]; self.assertEqual([corta(x) for x in apostou], [corta(ia.ouviu[0])])


class NoMotor(unittest.TestCase):
    def motor(self, **cfg):
        import queue, types
        from rasante import motor as mt
        m = mt.Motor.__new__(mt.Motor); m.cfg, m.digitadas, m.corrida, m.voo, m.estado, m.portaria, m.rotinas, self.disse = {"falar": True, **cfg}, queue.Queue(), None, types.SimpleNamespace(confirmar=None, aberta="", professor=False, missao=None), ("ouvindo", 0), None, {}, []
        m.boca = types.SimpleNamespace(dizer=self.disse.append); m.ouvido = types.SimpleNamespace(no_meio=lambda: self.meio, falas=list, parcial=lambda: self.parcial); return m

    def test_ele_so_fala_quando_ela_acaba_a_frase(self):
        m, self.meio = self.motor(), True; m._dizer("Cliquei em Pedidos."); m._falas(); self.assertEqual(self.disse, [], "com a boca falando o ouvido fecha, e o resto da frase dela se perde"); self.meio = False; m._falas(); m._falas(); self.assertEqual(self.disse, ["Cliquei em Pedidos."])

    def test_o_nome_de_um_fluxo_nao_se_parte(self):
        m, self.parcial = self.motor(fluxos=[{"id": "1", "frase": "Abre a loja e confere os pedidos"}]), "abre a loja e confere os"; self.assertFalse(m._adianta()); self.parcial = "abre a loja e abre os"; self.assertTrue(m._adianta())


LOJA = {"/": {"Pedidos": "/p", "Relatórios": "/r", "Conta": "/k"}, "/r": {"Pedidos": "/p", "Relatórios": "/r", "Vendas": "/v", "Estoque": "/e"}, "/v": {"Semana 1": "/v"}, "/p": {"Pedidos": "/p", "Abrir pedido de Bia": "/b", "Cancelar pedido de Caio": "/x"}, "/b": {"Voltar": "/p"}, "/e": {}, "/k": {}}


class MaisCedo(unittest.TestCase):
    """O segundo acerto contra o Skydive (20/12/2026): a ordem sai na primeira confirmação, a ave voa antes do clique, e o item que mora numa lista do menu abre sem IA."""
    def voar(self, *falas, ia=(), paginas=LOJA, dizendo=None, demora=.02):
        t, ia = Site(paginas, demora), Ia(*ia); t.voou = []; t.adiantar = lambda x, y: t.voou.append(t.rotulo(x, y)["texto"]); f, dito = [list(x) for x in falas], []
        v = Voo(t, ia, lambda: f.pop(0) if f else [], lambda q, d: dito.append((q, d)), reflexo=lambda x, nav: reflexos.ler(x, Programas(), True, t.visivel), clique_em=reflexos.clique_em); v.dizendo = dizendo; v.voar(lambda: not f); self.v = v; return t, ia

    def test_lida_inteira_um_instante_antes_ja_e_a_segunda_vez(self):
        o = Oracoes(); self.assertEqual(o.parcial("Vai em configurações."), []); self.assertEqual(o.parcial("Vai em configurações, entra em."), ["Vai em configurações"])
        o = Oracoes(); self.assertEqual(o.parcial("Vai em confidência."), []); self.assertEqual(o.parcial("Vai em configurações, entra em."), [], "a primeira leitura era outra: espera repetir")
        o = Oracoes(); o.parcial("Abre os pedidos."); o.nova(); self.assertEqual(o.parcial("Abre os pedidos e abre a"), [], "frase nova não herda a de antes")

    def test_mira_so_no_que_so_mostra(self):
        for f, m in (("Abre os pedidos.", "Abre os pedidos"), ("abre os pedidos, depois abre o pedido da Bia", "abre o pedido da Bia"), ("clica em enviar", ""), ("não abre os pedidos", ""), ("cadastra um cliente", ""), ("abre", ""), ("", ""), ("abre os pedidos, não, os clientes", "")): self.assertEqual(oracoes.mira(f), m, f)

    def test_a_ave_voa_enquanto_ela_diz_e_so_clica_depois(self):
        d = iter(["abre", "abre os", "abre os pedidos", "abre os pedidos", "abre os pedidos da"]); n = [0]
        def dizendo(): n[0] += 1; return next(d, "")
        t, ia = self.voar(*[[]] * 8, dizendo=dizendo); self.assertEqual((t.voou, t.feito, ia.ouviu), (["Pedidos"], [], []), "voou uma vez, não clicou e não chamou a IA")
        t, ia = self.voar(*[[]] * 3, dizendo=lambda: "abre o relatório de vendas"); self.assertEqual((t.voou, t.feito), (["Relatórios"], []))
        t, ia = self.voar(*[[]] * 3, dizendo=lambda: "cancela o pedido de Caio"); self.assertEqual((t.voou, t.feito), ([], []))

    def test_o_item_que_mora_numa_lista_do_menu(self):
        t, ia = self.voar([("abre o relatório de vendas", True)]); self.assertEqual((t.feito, ia.ouviu), (["Relatórios", "Vendas"], []))
        t, ia = self.voar([("abre o pedido da Bia", True)]); self.assertEqual((t.feito, ia.ouviu), (["Pedidos", "Abrir pedido de Bia"], []))
        t, ia = self.voar([("abre o relatório de vendas", False)], [], [("volta e abre o pedido da Bia", True)], ia=[[{"acao": "pronto", "diz": ""}]]); self.assertEqual(t.feito[:2], ["Relatórios", "Vendas"])

    def test_se_nao_esta_na_lista_a_ia_segue_de_la(self):
        t, ia = self.voar([("abre o relatório de compras", True)], ia=[[{"acao": "pronto", "diz": "Não há relatório de compras."}]]); self.assertEqual(t.feito, ["Relatórios"]); self.assertEqual(len(ia.ouviu), 1); self.assertIn("cliquei em «Relatórios»", ia.ouviu[0])
        t, ia = self.voar([("abre o pedido do Caio", True)], ia=[[{"acao": "pronto", "diz": ""}]]); self.assertEqual(t.feito, ["Pedidos"], "«Cancelar pedido de Caio» não é abrir o pedido dele")

    def test_quando_a_lista_nao_e_o_caminho(self):
        for f in ("abre a conta de luz", "apaga o pedido da Bia", "abre o envio de dinheiro", "cancela o pedido da Bia"):
            t, ia = self.voar([(f, True)], ia=[[{"acao": "pronto", "diz": ""}]]); self.assertEqual(t.feito, [], f)
        duas = {"/": {"Pedidos": "/p", "Ana Costa": "/a", "Ana Alencar": "/b"}, "/p": {}, "/a": {}, "/b": {}}
        t, ia = self.voar([("abre o pedido da Ana", True)], ia=[[{"acao": "pronto", "diz": ""}]], paginas=duas); self.assertEqual(t.feito, [], "o item já está à vista, e há duas: quem olha é a IA")

    def test_plurais(self):
        for a, b in (("relatorio", "relatorios"), ("configuracao", "configuracoes"), ("vendedor", "vendedores"), ("canal", "canais"), ("imagem", "imagens"), ("cliente", "clientes")): self.assertIn(b, reflexos.plurais(a))


class RevisaoDois(unittest.TestCase):
    """O que a segunda revisão de 20/12/2026 achou: cada uma falhava."""
    voar = MaisCedo.voar
    OK = [[{"acao": "pronto", "diz": "ok"}]] * 2

    def test_o_que_ela_aponta_e_o_que_nao_e_lista(self):
        menu = {n: "/x" for n in ("Pedidos", "Sites", "Páginas", "Programas", "Aplicativos", "Fotos")}
        for f in ("abre o pedido de cima", "abre o pedido do meio", "mostra a foto do lado", "abre o site da Leroy", "abre a página do Instagram", "abre o programa da Receita", "abre o aplicativo do banco", "abre o pedido da Bia se chegar", "abre o pedido da Bia, não, o da Ana"):
            t, ia = self.voar([(f, True)], ia=self.OK, paginas={"/": menu, "/x": {}}); self.assertEqual((t.feito, len(ia.ouviu)), ([], 1), f)

    def test_ja_nessa_lista_nao_aperta_o_menu_de_novo(self):
        tabela = {"/": {"Pedidos": "/p"}, "/p": {"Pedidos": "/p", "Abrir": "/x"}, "/x": {}}      # a linha da Bia é só texto: entre os botões, ninguém fala dela
        t, ia = self.voar([("abre os pedidos", True)], [], [("abre o pedido da Bia", True)], ia=self.OK, paginas=tabela); self.assertEqual((t.feito, len(ia.ouviu)), (["Pedidos"], 1), "apertar de novo recarrega a página e leva o filtro dela")
        era = Site.jan; Site.jan = "(3) Pedidos - Painel"
        try: t, ia = self.voar([("abre o pedido da Bia", True)], ia=self.OK, paginas=tabela)
        finally: Site.jan = era
        self.assertEqual((t.feito, len(ia.ouviu)), ([], 1), "o título já diz que é a lista")

    def test_na_lista_so_o_botao_que_abre(self):
        for b in ("Faturar pedido da Bia", "Baixar pedido da Bia", "Imprimir pedido da Bia", "Novo pedido da Bia"):
            t, ia = self.voar([("abre o pedido da Bia", True)], ia=self.OK, paginas={"/": {"Pedidos": "/p"}, "/p": {"Pedidos": "/p", b: "/x"}, "/x": {}}); self.assertEqual(t.feito, ["Pedidos"], b)
            t, ia = self.voar([("abre o pedido da Bia", True)], ia=self.OK, paginas={"/": {b: "/x"}, "/x": {}}); self.assertEqual(t.feito, [], b)
        for b in ("Ver pedido da Bia", "Pedido da Bia", "Detalhes do pedido da Bia"): self.assertEqual(self.voar([("abre o pedido da Bia", True)], paginas={"/": {"Pedidos": "/p"}, "/p": {"Pedidos": "/p", b: "/x"}, "/x": {}})[0].feito, ["Pedidos", b])
        self.assertEqual(self.voar([("clica em pedido da Bia", True)], paginas={"/": {"Baixar pedido da Bia": "/x"}, "/x": {}})[0].feito, ["Baixar pedido da Bia"], "mandou clicar: o nome é o do botão")

    def test_duas_ordens_na_mesma_frase(self):
        t, ia = self.voar([("abre o relatório de vendas e mostra a semana 1", True)]); self.assertEqual((t.feito, ia.ouviu), (["Relatórios", "Vendas", "Semana 1"], []))
        t, ia = self.voar([("abre o relatório de vendas e me fala o total", True)], ia=self.OK, paginas={**LOJA, "/": LOJA["/r"]}); self.assertEqual(t.feito, [], "«Vendas» já está à vista: não é para apertar «Relatórios»")

    def test_com_a_mao_no_mouse_so_a_ave_vai(self):
        pousou, f = [], [[]] * 3; t = Site(LOJA, .02); t.voou = []; t.adiantar = lambda x, y: t.voou.append((x, y)); t.apontar = lambda x, y: pousou.append(t.rotulo(x, y)["texto"]); t.quieto = lambda s=1.6: s <= 1; t.retomar = lambda: t.voou.append("retomou")
        f = list(f); v = Voo(t, Ia(), lambda: f.pop(0) if f else [], reflexo=lambda x, nav: reflexos.ler(x, Programas(), True, t.visivel), clique_em=reflexos.clique_em); v.dizendo = lambda: "abre os pedidos"; v.voar(lambda: not f); self.assertEqual((t.voou, pousou), ([], ["Pedidos"]), "usou o mouse há um segundo: o ponteiro fica com ela")

    def test_plurais_que_faltavam(self):
        for a, b in (("perfil", "perfis"), ("funil", "funis"), ("pais", "paises")): self.assertIn(b, reflexos.plurais(a))

    def test_um_erro_nao_deixa_a_ave_mirando_a_frase_velha(self):
        import contextlib, io
        from rasante import ouvidos as o
        antes = o.Fala.carregar, o.Fala.escrever; o.Fala.carregar = classmethod(lambda c: None); o.Fala.escrever = classmethod(lambda c, p: p if isinstance(p, str) else "")
        def ouviu(t, fim):
            if fim: raise ValueError
        try:
            x = o.Ouvido(type("F", (), {"iniciar": lambda s: None, "encerrar": lambda s: None, "ler": lambda s: time.sleep(.01)})(), adianta=lambda: True, ao_ouvir=ouviu); x._acertar = lambda t: t; x.corte.pausa = 0
            with contextlib.redirect_stderr(io.StringIO()):
                th = threading.Thread(target=x._vigiado, args=(x._escrever,), daemon=True); th.start(); x.pedidos.put(("parcial", "abre os pedidos", 0)); time.sleep(.05); self.assertEqual(x.dizendo(), "abre os pedidos"); x.pedidos.put(("fecha", "abre os pedidos", 0, 0)); time.sleep(.2)
            self.assertEqual(x.dizendo(), ""); x.encerrar.set(); th.join(1)
        finally: o.Fala.carregar, o.Fala.escrever = antes


class NucleosRapidos(unittest.TestCase):
    def test_pede_uma_vez_e_devolve_no_fim(self):
        from rasante import pressa
        p, era = [], pressa._pedir; pressa._pedir = lambda sim: p.append(sim)
        try:
            with pressa.Pressa():
                with pressa.Pressa(): self.assertEqual(p, [True])
                self.assertEqual(p, [True], "a transcrição acabou, e a sessão continua com pressa")
            self.assertEqual(p, [True, False])
            with self.assertRaises(ValueError):
                with pressa.Pressa(): raise ValueError
            self.assertEqual(p, [True, False] * 2, "erro no meio também devolve")
        finally: pressa._pedir = era

    @unittest.skipUnless(sys.platform == "win32", "só o Windows tem os dois tipos de ritmo")
    def test_o_windows_aceita(self):
        from rasante import pressa
        try: self.assertTrue(pressa._pedir(True))
        finally: self.assertTrue(pressa._pedir(False))


CAD = {"/": {"Clientes": "/c", "Pedidos": "/p"}, "/c": {"Novo cliente": "/n", "Clientes": "/c"}, "/n": {"Nome": "/n", "Salvar": "/ok", "Cadastrar": "/ok", "Excluir rascunho": "/x"}, "/ok": {}, "/p": {}, "/x": {}}
DITA = "Cadastra um cliente novo, nome João Silva, cidade Belo Horizonte, e salva"
cl = lambda n, i: {"acao": "clicar", "alvo": n, "x": 50, "y": 40 + 60 * i}


class Ditando(unittest.TestCase):
    """«Cadastra um cliente novo, nome João…»: a tela fica pronta enquanto ela dita, e nada se digita nem salva antes da frase inteira (20/12/2026)."""
    def voar(self, *falas, ia=(), lento=0.0):
        t, ia_ = Site(CAD, .01), Ia(*ia); f, dito = [list(x) for x in falas], []
        if lento:
            era = ia_.decidir
            def decidir(foto, texto, **k):
                fim = time.perf_counter() + lento
                while "AINDA ESTÁ DITANDO" in texto and time.perf_counter() < fim:
                    if k["largar"](): raise voo_.Cancelado
                    time.sleep(.004)
                return era(foto, texto, **k)
            ia_.decidir = decidir
        v = Voo(t, ia_, lambda: f.pop(0) if f else [], lambda q, d: dito.append((q, d)), reflexo=lambda x, nav: reflexos.ler(x, Programas(), True, t.visivel), clique_em=reflexos.clique_em); v.voar(lambda: not f); self.v, self.dito = v, dito; return t, ia_

    def test_o_que_e_ditado(self):
        for f, p in ((DITA, "Cadastra um cliente novo"), ("Rasante, adiciona um produto: caneta azul, dez unidades", ""), ("adiciona um produto: caneta azul, dez unidades", "adiciona um produto"), ("cria uma imagem, um gato de chapéu azul", ""), ("cadastra um cliente novo", ""), ("cadastra um cliente novo, nome", ""),
                     ("se ele pagar, cadastra o cliente novo", ""), ("cadastra um cliente, não, um fornecedor", ""), ("manda mensagem para a Ana, diz que eu vou", ""), ("apaga o cliente, o João Silva", ""), ("anota um recado, ligar para o João", "")): self.assertEqual(oracoes.preparo(f), p, f)

    def test_sai_uma_vez_e_o_resto_e_a_frase_inteira(self):
        s, r = falar(DITA); self.assertEqual([str(x) for _, x in s], ["Cadastra um cliente novo"]); self.assertIsInstance(s[0][1], oracoes.Preparo); self.assertEqual(r, DITA); self.assertIsInstance(r, oracoes.Emenda); self.assertNotIsInstance(r, oracoes.Preparo)
        self.assertEqual(falar(DITA, pode=False), ([], DITA))

    def test_abre_o_formulario_e_espera(self):
        P, T = oracoes.Preparo("Cadastra um cliente novo"), oracoes.Emenda(DITA)
        t, ia = self.voar([(P, False)], *[[]] * 60, [(T, True)], ia=[[cl("Clientes", 0), {"acao": "entrar", "alvo": "Novo cliente"}, {"acao": "ouvir"}], [{"acao": "digitar", "texto": "João Silva"}, {"acao": "pronto", "diz": ""}]])
        self.assertEqual(t.feito[0], "Clientes"); self.assertEqual(len(ia.ouviu), 2, ia.ouviu); self.assertIn("AINDA ESTÁ DITANDO", ia.ouviu[0]); self.assertNotIn("AINDA ESTÁ DITANDO", ia.ouviu[1]); self.assertIn(DITA, ia.ouviu[1]); self.assertEqual(ia.ouviu[1].count("Cadastra um cliente novo"), 1, "o começo não vai duas vezes"); self.assertIn("cliquei em «Clientes»", ia.ouviu[1])

    def test_nada_que_nao_se_desfaz_antes_da_hora(self):
        P, T = oracoes.Preparo("Cadastra um cliente novo"), oracoes.Emenda(DITA)
        for a in ({"acao": "digitar", "texto": "João"}, {"acao": "tecla", "tecla": "Enter"}, cl("Salvar", 1), cl("Cadastrar", 2), cl("Excluir rascunho", 3), {"acao": "entrar", "alvo": "Salvar"}, {"acao": "perguntar", "diz": "Qual o nome?"}, {"acao": "abrir", "o_que": "https://x.com"}, {"acao": "clicar", "x": 5, "y": 5}, {"acao": "pronto", "diz": "Feito."}, {"acao": "ignorar"}):
            t, ia = self.voar([(P, False)], *[[]] * 5, [(T, True)], ia=[[a], [{"acao": "pronto", "diz": ""}]]); self.assertEqual(t.feito, [], a); self.assertIn("DITANDO", ia.ouviu[0]); self.assertIn(DITA, ia.ouviu[1]); self.assertFalse([q for q, _ in self.dito if "pergunta" in q], a)
            self.assertEqual(self.v.preparando, "")

    def test_acabou_de_ditar_enquanto_a_ia_pensava(self):
        P, T = oracoes.Preparo("Cadastra um cliente novo"), oracoes.Emenda(DITA); t0 = time.perf_counter()
        t, ia = self.voar([(P, False)], *[[]] * 10, [(T, True)], ia=[[cl("Clientes", 0), {"acao": "pronto", "diz": ""}]], lento=3); self.assertLess(time.perf_counter() - t0, 2, "não espera a resposta que já não serve"); self.assertIn(DITA, ia.ouviu[0]); self.assertFalse([x for x in ia.ouviu if "DITANDO" in x])

    def test_desistiu_no_meio_a_proxima_fala_e_outro_pedido(self):
        P = oracoes.Preparo("Cadastra um cliente novo")
        t, ia = self.voar([(P, False)], *[[]] * 5, [("abre os pedidos", True)], ia=[[{"acao": "ouvir"}]]); self.assertEqual((t.feito, len(ia.ouviu)), (["Pedidos"], 1)); self.assertEqual(self.v.pedido, "")

    def test_a_aposta_leva_a_frase_inteira_uma_vez(self):
        t = Site(CAD); apostas = []; ia = Ia([{"acao": "ouvir"}]); ia.apostar = lambda foto, texto: apostas.append(texto); f = [[(oracoes.Preparo("Cadastra um cliente novo"), False)]] + [[]] * 10
        v = Voo(t, ia, lambda: f.pop(0) if f else [], lambda *a: None, respiro=lambda: (1.0, DITA) if len(f) < 5 else None, falando=lambda: bool(f)); v.voar(lambda: not f); self.assertEqual(len(apostas), 1); self.assertEqual(apostas[0].count("Cadastra um cliente novo"), 1); self.assertNotIn("DITANDO", apostas[0]); self.assertTrue(v.preparando)


class RevisaoTres(unittest.TestCase):
    """O que a terceira revisão de 20/12/2026 achou no ditado: cada uma falhava."""
    voar = Ditando.voar

    def pode(self, a, *itens):
        v = Voo.__new__(Voo); v.tela = type("T", (), {"_botoes": {i: (n, 0, 40 * i, 80, 20, *p) for i, (n, *p) in enumerate(itens, 1)}, "rotulo": lambda s, x, y: {"texto": "Salvar"}})(); return v._prepara({"acao": "clicar", **a})

    def test_o_numero_de_um_e_o_nome_do_salvar(self):
        self.assertFalse(self.pode({"n": 1, "alvo": "Salvar"}, ("Clientes",), ("Salvar",)), "o clique vai para o item do nome: é ele que conta"); self.assertFalse(self.pode({"n": 2, "alvo": "Clientes"}, ("Clientes",), ("Salvar",))); self.assertFalse(self.pode({"x": 5, "y": 5, "alvo": "campo Nome"}), "errou a mira, e ali está o Salvar"); self.assertTrue(self.pode({"n": 1, "alvo": "Clientes"}, ("Clientes",), ("Salvar",)))

    def test_o_que_grava_fecha_ou_limpa_espera_a_frase(self):
        for n in ("Salvar", "\U0001f4be Salvar", "save Salvar", "✓ Concluir", "Sim, salvar", "Cancelar", "× Fechar", "Sair", "Limpar", "Guardar", "+ Adicionar", "Registrar-se", "Atualizar", "Emitir nota", "OK"): self.assertFalse(self.pode({"n": 1, "alvo": n}, (n,)), n)
        for n in ("Novo cliente", "Cadastrar cliente", "Clientes", "Itens salvos", "Enviados", "Gravações", "Próximo", "Aplicativos"): self.assertTrue(self.pode({"n": 1, "alvo": n}, (n,)), n)
        self.assertFalse(self.pode({"n": 1, "alvo": "Cadastrar cliente"}, ("Cadastrar cliente", "Button"), ("Nome", "Edit"), ("E-mail", "Edit")), "com o formulário aberto, é o botão de gravar")

    def test_quem_cria_e_ele_ou_ela_esta_ensinando(self):
        for f in ("cria uma rotina chamada reunião, abre o Meet e abre a agenda", "cria uma lista de compras, arroz e feijão", "cria um resumo disso, bem curto", "cria um post para o Instagram, com a foto da obra"): self.assertEqual(oracoes.preparo(f), "", f)

    def test_a_frase_que_nunca_chega_nao_prende_o_resto(self):
        era = getattr(Voo, "NAO_VEIO", 0); Voo.NAO_VEIO = .05
        try: t, ia = self.voar([(oracoes.Preparo("Cadastra um cliente novo"), False)], *[[]] * 40, ia=[[{"acao": "ouvir"}]])
        finally: Voo.NAO_VEIO = era
        self.assertEqual((self.v.pedido, self.v.preparando, self.v.ja), ("", "", ""), "com um pedido preso, o de outro programa nunca era atendido"); self.assertIn("outra pessoa", ia.ouviu[0])

    def test_o_ouvido_de_verdade_da_o_dobro_so_a_quem_dita(self):
        """Com o som correndo: quem muda o limite é o `Ouvido`, e não a prova."""
        import numpy as np
        from rasante import ouvidos as o
        antes = o.Fala.carregar, o.Fala.escrever; o.Fala.carregar = lambda: None
        def ouvir(texto):
            g = np.random.default_rng(3); som = np.concatenate([g.normal(0, .0004, 8000), g.normal(0, .12, 16000 * 16), g.normal(0, .0004, 16000)]).astype(np.float32); fila = [som[i:i + 320] for i in range(0, len(som), 320)]
            class F:
                def iniciar(s): s.t = time.perf_counter()
                def encerrar(s): pass
                def ler(s): s.t += .02; time.sleep(max(0, s.t - time.perf_counter())); return fila.pop(0) if fila else np.zeros(320, np.float32)
            o.Fala.escrever = lambda pcm: texto; x = o.Ouvido(F()); x.iniciar(); saiu = []
            return x, fila, saiu
        try:
            l = [ouvir(f) for f in ("manda uma mensagem para a Ana dizendo que eu vou", "abre o Gmail e aí o cara chegou lá em casa")]; o.Fala.escrever = lambda pcm: "manda uma mensagem para a Ana dizendo que eu vou"; a, b = l
            b[0].certo = lambda t: "abre o Gmail e aí o cara chegou lá em casa"
            while a[1] or b[1]: time.sleep(.01); [s.extend(x.falas()) for x, _, s in l]
            time.sleep(1.9); [s.extend(x.falas()) for x, _, s in l]; [x.fechar() for x, *_ in l]      # quem dita só fecha a frase com 2,2 s calada (`ouvidos.DITADO_MS`)
        finally: o.Fala.carregar, o.Fala.escrever = antes
        self.assertEqual((len(a[2]), len(b[2])), (1, 2), "a ordem curta, com a televisão ligada, sai aos 14 s, como sempre")


class Ditado(unittest.TestCase):
    """Quem dita um texto pensa entre um item e outro: o ouvido espera o silêncio comprido. Disse que acabou («pronto», «por aí vai»), a frase fecha logo (20/12/2026, o lembrete do café da manhã)."""

    def test_quem_dita_e_quem_manda(self):
        for t in ("Cria um lembrete aí para mim", "Anota aí: comprar pão", "Escreve no chat o seguinte", "Coloca a seguinte mensagem", "Abre o bloco de notas e escreve que amanhã tem reunião", "Manda para a Ana que eu chego às 8", "Me lembra de tomar remédio às 8", "Cadastra um cliente novo: nome João"):
            self.assertTrue(oracoes.ditado(t), t)
        for t in ("Abre o bloco de notas.", "Pão de queijo.", "Faz sete mais oito na calculadora", "Vai em configurações e desativa o histórico", "Abre os pedidos, depois abre o da Bia", "Pede uma pizza", "Cria uma aba nova", "Coloca em tela cheia", "Marca a caixa de concordo", "Adiciona ao carrinho", "Diz que horas são", "Coloca a nota fiscal na pasta"):
            self.assertFalse(oracoes.ditado(t), t)

    def test_a_primeira_pausa_do_ditado_nao_fecha(self):
        """O que já se ouviu quando ela para para pensar pela primeira vez: o conteúdo ainda nem veio («me lembra amanhã às 8… de ligar pro contador»). Fechar ali parte o recado (revisão de 20/12/2026)."""
        for t in ("Me lembra amanhã às 8", "Me lembra do remédio às 8", "Me lembra daqui a uma hora", "Adiciona leite, ovos", "Adiciona arroz", "Coloca arroz, feijão", "Coloca na agenda dentista quinta às 3", "Coloca no chat", "Coloca aí", "Marca dentista quinta às 3", "Marca uma consulta",
                  "Cadastra um produto novo", "Cadastra a paciente Maria", "Registra uma despesa de 200 reais", "Lança 150 reais de mercado", "Preenche o nome João Silva", "Cria um usuário, nome João", "Cria uma planilha com nome, telefone", "Cria uma imagem de um gato", "Cria uma pasta chamada",
                  "Fala no grupo da família que amanhã não tem aula", "Fala que eu chego às 8", "Fala assim: oi, Luana", "Diz a ela que eu chego", "Falar pra Ana que eu chego às 8", "Fala pra Ana o que aconteceu",
                  "Faz uma lista de compras", "Faz um lembrete para amanhã", "Abre o bloco de notas e anota", "Abre o WhatsApp e avisa a Ana", "Abre a agenda e me lembra de pagar a luz"):
            self.assertTrue(oracoes.ditado(t), t)

    def test_ordem_curta_que_parece_ditado(self):
        """Fala de um texto que já está na tela, ou pergunta para ele responder: nada a ditar (revisão de 20/12/2026)."""
        for t in ("Marca a mensagem como lida", "Marca o e-mail como não lido", "Marca a tarefa como feita", "Coloca o texto em negrito", "Coloca os pedidos em ordem de data", "Coloca a música que eu gosto", "Marca a opção que diz sim", "Marca lembrar de mim", "Marca a segunda opção", "Marca a primeira, a terceira e a quinta", "Adiciona à lista de desejos",
                  "Adiciona ao carrinho, por favor", "Adiciona o João no grupo", "Cria uma nova pasta aqui", "Cria um documento novo", "Me diz para onde vai esse link", "Me fala para que serve esse botão", "Me diz com quem eu falei ontem", "Me diz ao certo quanto custa", "Fala o que está escrito", "Diz que música é essa", "Manda esse arquivo pra lixeira", "Faz um resumo do texto", "Abre o Gmail e agenda"):
            self.assertFalse(oracoes.ditado(t), t)

    def test_a_parcial_que_parecia_ditado_se_desfaz(self):
        """«Coloca a nota…» liga a espera; a frase inteira era «coloca a nota fiscal na pasta», e nada a desligava: 2,2 s calada em vez de 0,28. O pedaço que não tem ordem nenhuma continua não desligando (revisão de 20/12/2026)."""
        from rasante import ouvidos as o; antes = o.Fala.carregar, o.Fala.escrever; self.addCleanup(lambda: (setattr(o.Fala, "carregar", antes[0]), setattr(o.Fala, "escrever", antes[1]))); o.Fala.carregar = classmethod(lambda c: None); o.Fala.escrever = classmethod(lambda c, p: p if isinstance(p, str) else "")
        x = o.Ouvido(type("F", (), {"iniciar": lambda s: None, "encerrar": lambda s: None, "ler": lambda s: time.sleep(.01)})()); th = threading.Thread(target=x._escrever, daemon=True); th.start(); x.frase, x.corte.n = 1, 30
        try:
            for texto, quer in (("Coloca a nota", o.DITADO_MS / 20), ("Coloca a nota fiscal na pasta", x.corte.base), ("Cria um lembrete", o.DITADO_MS / 20), ("Pão de queijo. Bombom", o.DITADO_MS / 20), ("Cria uma", o.DITADO_MS / 20), ("Cria uma aba nova", x.corte.base)):
                x.pedidos.put(("respiro", texto, time.perf_counter(), 1)); time.sleep(.1); self.assertEqual(x.corte.pausa, quer, texto)
        finally: x.encerrar.set(); th.join(1)

    def test_acabou_de_ditar_so_quando_diz_sozinho(self):
        for t in ("Abacaxi. Por aí vai, entendeu?", "... e frutas. Pronto.", "Anota aí: comprar pão, é isso aí", "Manda para a Ana que eu chego às 8. Pode mandar.", "pronto", "Escreve oi. Obrigado.", "Cadastra um cliente novo: nome João Silva, cidade Belo Horizonte, e salva", "Manda para a Ana que eu chego às 8 e envia", "Abacaxi. Por aí vai. Entendeu?", "Frutas. Por aí vai, né?"):
            self.assertTrue(oracoes.fechou(t), t)
        for t in ("o orçamento da obra ficou pronto,", "o bolo ficou pronto", "a festa chegou ao fim", "Cria um lembrete com pão de queijo", "Escreve que o João manda lembranças", "Anota: salvar o arquivo"):
            self.assertFalse(oracoes.fechou(t), t)

    def test_mandar_enviar_sozinho_e_o_fim(self):
        """«Envia», «Manda aí», «… Envia.»: é o botão de enviar, não um recado. Esperar 2,2 s atrasava a ordem curta mais comum depois de escrever (revisão de 20/12/2026)."""
        for t in ("Envia", "Envia.", "Manda aí", "Enviar", "Envia agora", "Publica", "Escreve oi para a Ana. Envia.", "Escreve oi para a Ana. Manda pra ela."):
            self.assertTrue(oracoes.fechou(t), t)
        for t in ("Manda para a Ana que eu chego às 8", "Escreve pra Luana: amanhã cedo eu te mando", "Manda uma mensagem pra Luana", "Escreve que o João manda lembranças"):
            self.assertFalse(oracoes.fechou(t), t)

    def test_infinitivo_da_parcial_tambem_e_ditado(self):
        """A transcrição parcial sai «Mandar pra Luana…» antes de virar «Manda…»: já é ditado (revisão de 20/12/2026)."""
        for t in ("Mandar pra Luana que eu chego às 8", "Anotar comprar pão", "Lembrar de tomar remédio às 8"):
            self.assertTrue(oracoes.ditado(t), t)

    def test_espera_comprida_nao_passa_para_a_proxima_frase(self):
        """O «está ditando» que chega quando a frase já fechou (a transcrição corre em outra linha) não vale para a seguinte: «abre o bloco de notas» fecha em 0,28 s, como sempre (revisão de 20/12/2026)."""
        import numpy as np
        from rasante import ouvidos
        g = np.random.default_rng(3); som = lambda s, alto: g.normal(0, .12 if alto else .0004, int(16000 * s)).astype(np.float32); c = ouvidos.Corte()
        def dar(s, alto):
            x = som(s, alto)
            for i in range(0, len(x), 320):
                r = c.alimentar(x[i:i + 320])
                if r is not None and not isinstance(r, str): return i // 320 + 1
        dar(.5, 0); dar(.8, 1); c.ditando(True); self.assertEqual(dar(2.4, 0), 110, "o ditado fecha com 2,2 s calada")
        c.ditando(True)                                         # chegou atrasado: a frase de antes já fechou
        dar(.8, 1); self.assertEqual(dar(.5, 0), 14, "a frase seguinte, curta, fecha na pausa curta")

    def test_transcricao_atrasada_da_frase_de_antes_nao_liga_o_ditado(self):
        """A transcrição corre em outra linha e pode chegar quando a frase de antes já fechou e a seguinte começou: o ditado da de antes não faz a ordem curta de agora esperar 2,2 s (revisão de 20/12/2026)."""
        from rasante import ouvidos as o; antes = o.Fala.carregar, o.Fala.escrever; self.addCleanup(lambda: (setattr(o.Fala, "carregar", antes[0]), setattr(o.Fala, "escrever", antes[1]))); o.Fala.carregar = classmethod(lambda c: None); o.Fala.escrever = classmethod(lambda c, p: p if isinstance(p, str) else "")
        x = o.Ouvido(type("F", (), {"iniciar": lambda s: None, "encerrar": lambda s: None, "ler": lambda s: time.sleep(.01)})()); th = threading.Thread(target=x._escrever, daemon=True); th.start(); x.frase, x.corte.n = 2, 30
        try:
            x.pedidos.put(("respiro", "Cria um lembrete para amanhã com pão", time.perf_counter(), 1)); time.sleep(.1); self.assertEqual(x.corte.pausa, x.corte.base, "a transcrição da frase 1 chegou com a 2 aberta")
            x.pedidos.put(("respiro", "Cria um lembrete para amanhã com pão", time.perf_counter(), 2)); time.sleep(.1); self.assertEqual(x.corte.pausa, o.DITADO_MS / 20, "a da frase de agora liga")
            x.pedidos.put(("respiro", "Pão de queijo. Bombom", time.perf_counter(), 2)); time.sleep(.1); self.assertEqual(x.corte.pausa, o.DITADO_MS / 20, "um pedaço torto da mesma frase não desliga: só o fim dito por ela")
        finally: x.encerrar.set(); th.join(1)


class FraseComprida(unittest.TestCase):
    def ouvir(self, texto, segundos):
        """Uma frase só, de `segundos`, sem pausa. Quantas frases saem?"""
        import numpy as np
        from rasante import ouvidos
        g = np.random.default_rng(3); som = np.concatenate([g.normal(0, .0004, 8000), g.normal(0, .12, 16000 * segundos), g.normal(0, .0004, 16000)]).astype(np.float32); c = ouvidos.Corte(); saiu, visto = [], 0
        for i in range(0, len(som), 320):
            r = c.alimentar(som[i:i + 320])
            if c.n and len(c.buf) > 8 * 16000 and len(c.buf) // 16000 > visto and oracoes.e_ordem(texto): visto = len(c.buf) // 16000; c.maximo = 2 * ouvidos.MAXIMO_S
            if r is not None and not isinstance(r, str): saiu.append(len(r) / 16000)
        return saiu

    def test_a_ordem_comprida_nao_e_cortada_no_meio(self):
        self.assertEqual(len(self.ouvir("manda uma mensagem para a Ana dizendo", 20)), 1); self.assertEqual(len(self.ouvir("e aí o cara chegou lá", 20)), 2, "conversa dos outros continua sendo cortada"); self.assertLessEqual(max(self.ouvir("cadastra um cliente", 40)), 28.1)

    def test_e_ordem(self):
        for t, r in (("Rasante, manda para a Ana", True), ("cadastra um cliente", True), ("abre o WhatsApp, procura a Ana e manda uma mensagem dizendo", True), ("por favor abre o Gmail", False), ("abre o Gmail e aí o cara chegou lá em casa", False), ("o João chegou em casa", False), ("", False), ("bom dia", False)): self.assertEqual(oracoes.e_ordem(t), r, t)


ABAS = [(n, 10 * i, 5, 9, 9) for i, n in enumerate(("Caixa de entrada (35) - eu@gmail.com - Gmail", "Caixa de entrada (9) - dw@gmail.com - Gmail", "Models – Hugging Face", "Hacking with AI - PentAGI - YouTube", "Mini PC para IA GMKtec EVO-X2", "Home — Refuseless", "Operação MMA", "Operação MMF"))]


class Navegador(unittest.TestCase):
    """20/12/2026, no Opera do Castro: trocar de aba levava 1 a 1,8 s porque passava pela IA; e «muda para ontem e me fala…» perguntava com a página ainda carregando."""
    def test_a_aba_pelo_que_ela_diz(self):
        for dito, nome in (("refuseless", "Home — Refuseless"), ("refuse less", "Home — Refuseless"), ("hugging face", "Models – Hugging Face"), ("youtube", "Hacking with AI - PentAGI - YouTube"), ("mini pc", "Mini PC para IA GMKtec EVO-X2"), ("operacao mma", "Operação MMA"), ("gmail", None), ("operacao", None), ("banco", None), ("a", None)): a = reflexos.escolher_aba(dito, ABAS); self.assertEqual(a and a[0], nome, dito)

    def test_a_frase(self):
        v = lambda d: reflexos.escolher_aba(d[4:], ABAS) if d.startswith("aba ") else None
        for f, nome in (("vai na aba do Refuseless", "Home — Refuseless"), ("troca para a aba da Hugging Face", "Models – Hugging Face"), ("muda pra aba da operação MMA, por favor", "Operação MMA"), ("abre a aba do Mini PC", "Mini PC para IA GMKtec EVO-X2")): a, resto = reflexos.ler(f, Programas(), True, v); self.assertEqual((a and a[0].get("clicar", ("",))[0], resto), (nome, ""), f)
        for f in ("vai na aba do Gmail", "fecha a aba do YouTube", "vai na aba do banco"): a, _ = reflexos.ler(f, Programas(), True, v); self.assertFalse(a and "clicar" in a[0], f)

    def test_o_pedaco_de_duas_palavras_nao_e_a_aba(self):
        self.assertIsNone(reflexos.escolher_aba("teste", [("Latest EWS - Painel", 0, 0, 9, 9)]))

    def test_a_pagina_muda_com_a_resposta_ainda_chegando(self):
        """O primeiro clique da resposta troca a página, e o resto dela ainda vem vindo: largar ali perdia o pedido, calado (quinta revisão, 20/12/2026)."""
        t = Site(PAGINAS, .02); t.outra_tela = lambda: lambda: bool(t.feito); dito = []
        class Devagar(Ia):
            def decidir(s, foto, texto, largar=None, **k):
                s.ouviu.append(texto); foto(); time.sleep(.3)
                def linhas():
                    yield {"acao": "clicar", "alvo": "Pedidos", "x": 50, "y": 40}
                    fim = time.perf_counter() + .3
                    while time.perf_counter() < fim:
                        if largar(): raise voo_.Cancelado
                        time.sleep(.004)
                    yield {"acao": "entrar", "alvo": "Abrir pedido de Bia"}; yield {"acao": "pronto", "diz": "Abri o da Bia."}
                return linhas()
        ia = Devagar(); f = [[("mostra como está o da Bia", True)]]; v = Voo(t, ia, lambda: f.pop(0) if f else [], lambda q, d: dito.append((q, d))); v.t_acao = time.perf_counter(); v.voar(lambda: not f); self.assertEqual((t.feito, len(ia.ouviu)), (["Pedidos", "Abrir pedido de Bia"], 1)); self.assertIn(("diz", "Abri o da Bia."), dito)

    def test_a_pagina_carregou_enquanto_a_ia_pensava(self):
        for carrega, perguntas in ((True, 2), (False, 1)):
            t = Site(PAGINAS); ia = Ia([{"acao": "pronto", "diz": "259"}]); era = ia.decidir; n = [0]; dito = []
            t.outra_tela = lambda: lambda: carrega and n[0] < 99
            def decidir(foto, texto, **k):
                n[0] += 1; fim = time.perf_counter() + .6
                while time.perf_counter() < fim:
                    if k["largar"](): raise voo_.Cancelado
                    time.sleep(.004)
                return era(foto, texto, **k)
            ia.decidir = decidir; f = [[("me fala o faturamento", True)]]; v = Voo(t, ia, lambda: f.pop(0) if f else [], lambda q, d: dito.append((q, d))); v.t_acao = time.perf_counter(); v.voar(lambda: not f); self.assertEqual(n[0], perguntas); self.assertIn(("diz", "259"), dito, "o pedido não se perde"); self.assertIn("me fala o faturamento", ia.ouviu[-1])


if __name__ == "__main__":
    unittest.main()
