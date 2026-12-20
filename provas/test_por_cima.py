"""Ela fala por cima, ele se cala; ele fala pouco; entende IDE e Antigravity; e pergunta só o que precisa (pedido do Castro, 18/12/2026).   python -X utf8 provas/test_por_cima.py"""
import base64, os, queue, sys, time, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from rasante import fala, microfone_limpo, reflexos, travas, vocabulario as voc
import test_base, test_ouvido


class Cru:
    """Um microfone comum, de mentira."""
    vivos = 0

    def __init__(self, q=""): self.q, self.fim = q, False
    def iniciar(self): Cru.vivos += 1
    def ler(self, espera=.1): return np.full(320, .5, np.float32)
    def encerrar(self): Cru.vivos -= not self.fim; self.fim = True


def som(v=1000): return {"tipo": "som", "b": base64.b64encode(np.full(320, v, "<i2").tobytes()).decode()}


class MicrofoneLimpo(unittest.TestCase):
    def novo(self):
        Cru.vivos = 0; self.env = []; m = microfone_limpo.Limpo(lambda t, **k: self.env.append((t, k)), "Fone", Cru); m.iniciar(); return m

    def test_comeca_no_cru_e_troca_quando_o_limpo_chega(self):
        m = self.novo(); self.assertEqual(self.env, [("mic", {"ligar": True, "qual": "Fone"})]); self.assertAlmostEqual(float(m.ler()[0]), .5); self.assertFalse(m.limpo)
        for _ in range(11): m.chegou(som())
        self.assertAlmostEqual(float(m.ler()[0]), .5, msg="onze pedaços ainda não bastam"); m.chegou(som()); self.assertAlmostEqual(float(m.ler()[0]), 1000 / 32768, 4); self.assertTrue(m.limpo); time.sleep(.05); self.assertEqual(Cru.vivos, 0, "o cru foi desligado"); self.assertLessEqual(m.fila.qsize(), 3, "não ouve duas vezes o mesmo trecho")

    def test_o_limpo_parou_volta_ao_cru(self):
        m = self.novo(); [m.chegou(som()) for _ in range(12)]; m.ler(); m.SUMIU = .05
        for _ in range(4): m.ler(.01)
        time.sleep(.07); m.ler(.01); self.assertFalse(m.limpo); self.assertAlmostEqual(float(m.ler()[0]), .5); self.assertEqual(Cru.vivos, 1); self.assertEqual([e[1]["ligar"] for e in self.env], [True, True], "pede de novo à casca")
        [m.chegou(som()) for _ in range(12)]; m.ler(); self.assertTrue(m.limpo, "e volta ao limpo quando ele volta")

    def test_desligar_avisa_a_casca_uma_vez(self):
        m = self.novo(); m.encerrar(); m.encerrar(); self.assertEqual([e[1]["ligar"] for e in self.env], [True, False]); self.assertEqual(Cru.vivos, 0); m.chegou(som()); self.assertTrue(m.fila.empty(), "depois de fechado, nada mais entra")

    def test_mensagem_torta_nao_derruba(self):
        m = self.novo(); [m.chegou(x) for x in ({"b": "%%%"}, {"b": "YQ=="}, {}, {"b": None}, {"modo": "tudo"})]; self.assertTrue(m.fila.empty()); self.assertEqual(m.modo, "tudo")


class PorCima(test_ouvido.Escuta):
    """O ouvido inteiro, com a ave falando."""

    def test_a_fala_dela_cala_a_ave(self):
        calou, t0 = [], time.perf_counter(); frases, *_ = self.ouvir((.5, 0), (1.0, 1), (.5, 0), dele=lambda: not calou, calar=lambda: calou.append(time.perf_counter() - t0))
        self.assertEqual(len(calou), 1); self.assertLess(calou[0], .5 + .45, "menos de meio segundo depois de ela abrir a boca"); self.assertEqual(len(frases), 1); self.assertGreaterEqual(int(frases[0][0].split()[0]), 10, "a frase dela vale desde a primeira sílaba")

    def test_cada_frase_dela_cala_de_novo(self):
        calou = []; self.ouvir((.4, 0), (.6, 1), (.5, 0), (.6, 1), (.5, 0), dele=lambda: True, calar=lambda: calou.append(1)); self.assertEqual(len(calou), 2)

    def test_estalo_e_silencio_nao_calam(self):
        calou = []; self.ouvir((.5, 0), (.08, 1), (.6, 0), dele=lambda: True, calar=lambda: calou.append(1)); self.assertEqual(calou, [])
        self.ouvir((.4, 0), (.8, 1), (.5, 0), dele=lambda: False, calar=lambda: calou.append(1)); self.assertEqual(calou, [], "calado, não há o que calar")

    def test_o_que_ele_mesmo_disse_nao_vira_pedido(self):
        barrou = []; frases, *_ = self.ouvir((.4, 0), (.8, 1), (.5, 0), eco=lambda t: True, ao_barrar=barrou.append); self.assertEqual((frases, barrou), ([], ["eco"]))

    def test_a_palavra_certa_chega_ao_pedido_e_a_legenda(self):
        leg = []; frases, *_ = self.ouvir((.4, 0), (.8, 1), (.5, 0), certo=lambda t: "IDE", ao_ouvir=lambda t, fim: leg.append(t)); self.assertEqual(([f[0] for f in frases], set(leg)), (["IDE"], {"IDE"}))

    def test_o_pode_curtinho_e_de_quem_falou_por_ultimo(self):
        """0,3 s não dizem de quem é a voz: sem outra pessoa por perto, é dela."""
        frases, *_ = self.ouvir((.4, 0), (.3, 1), (.5, 0), outra=lambda pcm, estrito: False, nota=lambda pcm: None, decisivo=lambda: True); self.assertEqual(len(frases), 1)

    test_ouve_uma_frase_depois_da_outra = test_respiro_no_meio_nao_fecha_a_frase = test_barulho_que_virou_ingles_nao_chega_a_ninguem = test_um_erro_perde_a_frase_nao_o_ouvido = test_maquina_lenta_nao_enfileira = test_a_lingua_dela = None


class Sobressai(unittest.TestCase):
    """A palavra de uma sílaba que o cancelador de eco quase apagou."""
    def corta(self, dbs, chao=-60):
        from rasante.ouvidos import Sobressai as S
        s = S(); return next((i for i, d in enumerate(dbs) if s(d, chao)), None)

    def test_para_dito_por_cima(self):
        eco = [-57, -52, -60, -50, -58] * 20; self.assertIsNone(self.corta(eco), "a ave sozinha não se cala"); self.assertLess(self.corta(eco + [-38] * 10) - 100, 10)
        self.assertIsNone(self.corta(eco + [-30, -60, -60, -32, -60, -60] * 4), "teclado é estalo, não é fala")

    def test_sala_em_que_a_ave_vaza_mais(self):
        eco = [-45, -42, -50, -41, -46] * 60; i = self.corta(eco); self.assertTrue(i is None or i < 40, "aprende o vazamento desta sala"); from rasante.ouvidos import Sobressai as S; s = S(); [s(d, -60) for d in eco]; self.assertFalse(any(s(d, -60) for d in eco)); self.assertTrue(any(s(-28, -60) for _ in range(10)))


class FalaPouco(unittest.TestCase):
    def test_uma_frase_e_so(self):
        for t, quer in (("A multa vence dia 5. Há mais três abertas.", "A multa vence dia 5."), ("Abri o Opera. Qual é o próximo passo?", "Abri o Opera."), ("Quer que eu abra para você?", ""), ("- primeiro\n- segundo", "primeiro."), ("", "")): self.assertEqual(fala.curta(t), quer)
        longo = fala.curta("São quatro notificações abertas no sistema da prefeitura, duas de obra sem alvará, uma de passeio e outra de entulho na calçada da frente do imóvel"); self.assertLessEqual(len(longo), 101); self.assertTrue(longo.endswith("."))

    def test_conhece_as_proprias_palavras(self):
        b = fala.Boca(lambda *a, **k: None, lambda: {"voz_dele": "nada:x"}); b._trabalhar = lambda: None; b.dizer("Tem três abas abertas, e a da frente é a Operação MMA.")
        self.assertTrue(b.repete("três abas abertas e a da frente")); self.assertFalse(b.repete("abre a Operação MMA agora e procura o relatório")); self.assertFalse(b.repete("sim")); self.assertFalse(b.repete("abre a aba"))
        b.disse = [(time.time() - 60, b.disse[-1][1])]; self.assertFalse(b.repete("três abas abertas e a da frente"), "um minuto depois, é ela lendo em voz alta")


class Palavras(unittest.TestCase):
    """As frases são do uso real dele, 16 a 18/12/2026, do jeito que o transcritor escreveu."""
    NOMES = voc.nomes_bons({"antigravity": 1, "antigravity ide": 1, "lumion 2024": 1, "coleta de autuacoes": 1, "navegador opera gx": 1, "bloco de notas": 1, "adspower browser": 1})

    def test_o_que_ele_disse_de_verdade(self):
        for t, quer in (("Aqui, verifica minha ideia.", "Aqui, verifica minha IDE."), ("Rasante, verifica minha ideia.", "Rasante, verifica minha IDE."), ("Coloca no anti-gravity there.", "Coloca no Antigravity there."), ("Eu uso o anti-gravity.", "Eu uso o Antigravity."), ("Tem um outro Lantigraft já aberto.", "Tem um outro Antigravity já aberto."),
                        ("Esse antigraft é o errado, ele é o chat conversacional.", "Esse Antigravity é o errado, ele é o chat conversacional."), ("Não, não precisa abrir essa ideia, já tem uma ideia aberta.", "Não, não precisa abrir essa IDE, já tem uma IDE aberta."), ("I DEC já está aberto, é o que está na barra de tarefa.", "IDE já está aberto, é o que está na barra de tarefa."),
                        ("Siga os passos que o Cloud mandou.", "Siga os passos que o Claude mandou."), ("Tela do Anti Graphic E D.", "Tela do Antigravity IDE."), ("Você multou ele.", "Você mutou ele."), ("ideia", "IDE"), ("Volta para a ideia.", "Volta para a IDE."), ("Abre o antigraviti ideia.", "Abre o Antigravity IDE."), ("abre o chat gepetê", "abre o ChatGPT"), ("Entra na minha ID.", "Entra na minha IDE."), ("Rasante, verifique a minha ilha, por favor.", "Rasante, verifique a minha IDE, por favor."), ("Abre o antigraft e D.", "Abre o Antigravity IDE.")): self.assertEqual(voc.certo(t, self.NOMES), quer)

    def test_conversa_comum_fica_como_esta(self):
        for t in ("Tive uma ideia boa.", "Anota essa ideia.", "Qual a melhor ideia?", "Que ideia é essa?", "Me dá uma ideia de título.", "Abre a ideia de layout.", "Mostra as ideias do projeto.", "Quanto foi a multa?", "Procura a multa da rua Guajajaras.", "Abre o Google Cloud Storage.", "O código da porta é dois.", "Abre a Coleta de autuações.", "Fecha essa aba.", "Abre o bloco de notas.", "Coloca uma música tranquila.", "Sim.", "", "Entra no meu Opera.", "Copia o ID do cliente.", "Qual é o ID dessa campanha?", "Procura passagem para a ilha."): self.assertEqual(voc.certo(t, self.NOMES), t)

    def test_nome_de_programa_torto(self):
        for t, quer in (("Abre o lumiom.", "Abre o Lumion."), ("Fecha o antigraviti.", "Fecha o Antigravity."), ("Abre o ads pauer.", None)): r = voc.certo(t, {**self.NOMES, voc._som("lumion"): "lumion"}); self.assertEqual(r, quer or r)

    def test_ela_ensina_falando(self):
        for t, quer in (("Quando eu falo ideia, é IDE", ("ideia", "IDE")), ("Rasante, quando eu disser vortex quero dizer Vórtex Mídia", ("vortex", "Vórtex Mídia")), ("Não é Cloud, é Claude", ("Cloud", "Claude")), ("Eu não falei ideia, eu falei IDE", ("ideia", "IDE")), ("Não é isso, é o outro botão", None), ("Não é agora, é amanhã", None), ("Não é essa aba, é a outra", None), ("Quando eu falo com ele é complicado", None), ("abre o Opera", None)): self.assertEqual(voc.ensinou(t), quer, t)
        self.assertEqual(voc.certo("abre a vortex", {}, [("vortex", "Vórtex Mídia")]), "abre a Vórtex Mídia"); self.assertEqual(voc.certo("tive uma ideia", {}, [("ideia", "IDE")]), "tive uma ideia", "ensinar IDE não estraga a palavra ideia")

    def test_entra_no_programa_sem_ia(self):
        class P:
            def achar(self, d): return {"opera": ("opera gx", "o.lnk"), "ide": ("antigravity ide", "i.lnk")}.get(d)
        for t, quer in (("entra no meu ópera, por favor", "o.lnk"), ("eu quero que você entre na minha IDE", "i.lnk"), ("pode abrir o Opera?", "o.lnk"), ("Entra no Opera.", "o.lnk")): a, resto = reflexos.ler(t, P(), True); self.assertEqual(([x.get("abrir") for x in a], resto), ([quer], ""), t)
        a, _ = reflexos.ler("entra no Opera", P(), True, lambda d: ("Opera", 1, 2, 3, 4) if "opera" in d.lower() else None); self.assertNotEqual((a or [{}])[0].get("abrir"), "o.lnk", "há um link com esse nome na tela: é ele")


class Autonomia(unittest.TestCase):
    """Pergunta de rodeio volta para a IA resolver; o que é caro errar, ela pergunta."""
    P = {"acao": "pronto", "diz": ""}

    def voar(self, ia, falas, rodeio=True, livre=False, tela=None):
        f, avisos, n = [list(x) for x in falas], [], [0]; t = tela or test_base.Falso()

        def ouve(): n[0] += 1; return [(x, True) for x in f.pop(0)] if f and n[0] % 5 == 1 else []
        v = test_base.Voo(t, ia, ouve, lambda q, d: avisos.append((q, d)), falando=lambda: False, parar=lambda: n[0] > 40); v.sem_rodeio, v.livre = rodeio, livre; v.voar(lambda: False); return [q for q, _ in avisos], t, v

    def test_rodeio_volta_uma_vez_e_ele_faz(self):
        ia = test_base.Ia({"acao": "perguntar", "diz": "Qual das duas janelas?"}, [{"acao": "tecla", "tecla": "Tab"}, self.P]); q, t, _ = self.voar(ia, [["vai para a outra janela"]]); self.assertNotIn("pergunta_aberta", q); self.assertIn("Não pergunte", ia.ouviu[1]); self.assertEqual(len(t.feito), 1)

    def test_pronto_calado_depois_do_sim_ou_do_nao_dela_esta_certo(self):
        """A cobrança dizia «a última ação não deu certo: faça o pedido agora» depois de um pagamento que tinha dado certo."""
        X = {"acao": "clicar", "x": 1, "y": 1, "alvo": "Pagar agora"}
        for resposta, feito in (("pode", ["clique"]), ("não", [])):
            ia = test_base.Ia(X, self.P, X, self.P); q, t, _ = self.voar(ia, [["resolve essa conta"], [resposta]], tela=test_base.Falso("Pagar agora")); self.assertEqual((t.feito, len(ia.ouviu)), (feito, 2), resposta); self.assertNotIn("faça o pedido agora", " ".join(ia.ouviu))
        ia = test_base.Ia(self.P); self.voar(ia, [["obrigado, era isso mesmo"]]); self.assertEqual(len(ia.ouviu), 1, "agradeceu: não há o que cobrar")
        ia = test_base.Ia(self.P, {"acao": "pronto", "diz": "Não dá."}); self.voar(ia, [["cria uma imagem"]]); self.assertEqual(len(ia.ouviu), 2); self.assertIn("não fez nada", ia.ouviu[1])

    def test_nao_clica_em_mostrar_senha(self):
        X = {"acao": "clicar", "x": 1, "y": 1, "alvo": "Mostrar senha"}; antes = test_base.Voo.senha; test_base.Voo.senha = lambda s: ("", True); self.addCleanup(setattr, test_base.Voo, "senha", antes)
        for fala, feito in (("entra no site", []), ("mostra a senha", ["clique"])): _, t, _ = self.voar(test_base.Ia(X, {"acao": "pronto", "diz": "Fim."}), [[fala]], tela=test_base.Falso("Mostrar senha")); self.assertEqual(t.feito, feito, fala)
        C = {"acao": "clicar", "x": 1, "y": 1, "alvo": "Copiar a senha de Google, ana@x.com"}      # o botão da nossa aba «Senhas»: sem PIN no Windows, copiar não pergunta nada, e um Ctrl+V levava a senha para a página
        for fala, feito in (("entra no site", []), ("copia a senha do Google", ["clique"])): _, t, _ = self.voar(test_base.Ia(C, {"acao": "pronto", "diz": "Fim."}), [[fala]], tela=test_base.Falso(C["alvo"])); self.assertEqual(t.feito, feito, fala)
        for tecla, foco, feito in (("Enter", C["alvo"], False), ("Space", "Mostrar a senha de Google", False), ("Enter", "Entrar", True)):      # e pelo teclado, com o foco no botão
            f = test_base.Falso("x"); f.botao_em_foco = lambda foco=foco: foco; _, t, _ = self.voar(test_base.Ia({"acao": "tecla", "tecla": tecla}, {"acao": "pronto", "diz": "Fim."}), [["entra no site"]], tela=f); self.assertEqual(bool(t.feito), feito, (tecla, foco))

    def test_insistiu_pergunta(self):
        ia = test_base.Ia({"acao": "perguntar", "diz": "Qual das duas?"}, {"acao": "perguntar", "diz": "Qual das duas?"}); q, *_ = self.voar(ia, [["abre a janela"]]); self.assertEqual(q.count("pergunta_aberta"), 1); self.assertEqual(len(ia.ouviu), 2)

    def test_o_que_e_caro_errar_pergunta_de_primeira(self):
        for d in ("Para quem eu envio?", "Qual valor do Pix?", "Posso apagar os três?", "Qual a senha do site?", "Publico no Instagram agora?"): ia = test_base.Ia({"acao": "perguntar", "diz": d}); q, *_ = self.voar(ia, [["faz aquilo"]]); self.assertIn("pergunta_aberta", q, d); self.assertEqual(len(ia.ouviu), 1, d)

    def test_cada_pedido_tem_a_sua_vez(self):
        P = {"acao": "pronto", "diz": "Não há outra aberta."}; ia = test_base.Ia({"acao": "perguntar", "diz": "Qual?"}, P, {"acao": "perguntar", "diz": "Qual?"}, P); q, *_ = self.voar(ia, [["abre a janela"], ["fecha a outra"]]); self.assertNotIn("pergunta_aberta", q); self.assertEqual(len(ia.ouviu), 4)

    def test_autonomia_so_confirma_dinheiro(self):
        X = {"acao": "clicar", "x": 1, "y": 1, "alvo": "Excluir cliente"}; q, t, _ = self.voar(test_base.Ia(X, self.P), [["arruma os cadastros"]], livre=True, tela=test_base.Falso("Excluir cliente")); self.assertNotIn("pergunta", q); self.assertEqual(t.feito, ["clique"])
        q, t, _ = self.voar(test_base.Ia(X, self.P), [["arruma os cadastros"]], livre=False, tela=test_base.Falso("Excluir cliente")); self.assertIn("pergunta", q); self.assertEqual(t.feito, [], "quem não ligou a autonomia continua sendo perguntado")
        Y = {"acao": "clicar", "x": 1, "y": 1, "alvo": "Pagar agora"}; q, t, _ = self.voar(test_base.Ia(Y, self.P), [["arruma os cadastros"]], livre=True, tela=test_base.Falso("Pagar agora")); self.assertIn("pergunta", q); self.assertEqual(t.feito, [], "pagar, sem ela ter mandado, sempre pergunta")


if __name__ == "__main__":
    unittest.main()
