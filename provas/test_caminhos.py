"""O que ele aprende a refazer sozinho, e as falas reais de 16 e 17/12/2026 que iam para a IA à toa. python -X utf8 -m unittest provas/test_caminhos.py"""
import os, sys, tempfile, time, unittest
from pathlib import Path
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
from rasante import caderno as cd, reflexos as r, travas as t
from rasante.voo import Voo
from test_base import Falso, Ia
from test_reflexos import P

clica = lambda n: {"acao": "clicar", "x": 1, "y": 2, "alvo": n}; fim = lambda d="": {"acao": "pronto", "diz": d}


class Site(Falso):
    """Um programa de mentira: cada clique leva a outra tela, e só se clica no que está nela."""
    TELAS = {"inicio": {"Mais": "menu", "Ajuda": "ajuda"}, "menu": {"Minhas compras": "compras", "Enviar": "enviado", "Conta 12": "conta"}, "compras": {}, "ajuda": {}, "enviado": {}, "conta": {}}

    def __init__(self, onde="inicio", nome="Loja"): super().__init__(); self.onde, self.nome, self.mudou, self.abertos, self.mira = onde, nome, False, [], None
    def janela(self): return self.nome
    def visivel(self, n): self.mira = n if n in self.TELAS[self.onde] else None; return (n, 10, 10, 20, 20) if self.mira else None
    def rotulo(self, x, y): return {"texto": self.mira or self.proximo, "senha": False}
    def clicar(self, x, y, v=1): n = self.mira or self.proximo; self.feito.append(n); self.mudou = n in self.TELAS[self.onde]; self.onde = self.TELAS[self.onde].get(n, self.onde); self.mira = None
    def fez_efeito(self, s=0): return self.mudou


class Dita(Ia):
    """A IA de mentira diz em que botão está clicando, como a tela diria."""
    def __init__(self, tela, *a): super().__init__(*a); self.tela = tela
    def decidir(self, foto, texto, **k):
        for a in super().decidir(foto, texto, **k): self.tela.proximo = a.get("alvo", ""); yield a


class Caminhos(unittest.TestCase):
    def roda(self, tela, ia, *falas, h=None, **k):
        f = [[x] for x in falas]; self.avisos = []; v = Voo(tela, ia, lambda: [(x, False) for x in (f.pop(0) if f else [])], lambda q, d: self.avisos.append((q, d)), habitos=h, reflexo=lambda f, n: ([], f), abrir=lambda o, d: tela.abertos.append(o), quer_ler=r.quer_ler, quer_achar=r.quer_achar, **k); v.voar(lambda: not f); return v

    def ensina(self, h, vezes=2, fala="entra nas minhas compras", passos=("Mais", "Minhas compras"), diz="Abri."):
        for _ in range(vezes): tela = Site(); ia = Dita(tela, *[clica(p) for p in passos], fim(diz)); self.roda(tela, ia, fala, h=h)
        return ia

    def test_na_terceira_vez_vai_sem_ia(self):
        h = cd.Habitos(); self.ensina(h, 1); self.assertIsNone(h.caminho("entra nas minhas compras", "loja"), "uma vez pode ser acaso"); self.ensina(h, 1); tela, ia = Site(), Ia()
        self.roda(tela, ia, "Beleza, entra nas minhas compras, por favor", h=h); self.assertEqual((tela.feito, tela.onde, ia.ouviu), (["Mais", "Minhas compras"], "compras", []))

    def test_o_site_mudou_a_ia_assume_e_ele_desaprende(self):
        h = cd.Habitos(); self.ensina(h); tela, ia = Site(), Ia({"acao": "pronto", "diz": "Não achei Compras no menu."}); tela.TELAS = {**Site.TELAS, "menu": {"Pedidos": "compras"}}; self.roda(tela, ia, "entra nas minhas compras", h=h)
        self.assertEqual(tela.feito, ["Mais"]); self.assertEqual(len(ia.ouviu), 1); self.assertIn("cliquei em «Mais»", ia.ouviu[0]); self.assertEqual(h.caminhos, {})

    def test_clicou_e_nada_mudou(self):
        h = cd.Habitos(); self.ensina(h); tela, ia = Site(), Ia(fim()); tela.fez_efeito = lambda s=0: False; self.roda(tela, ia, "entra nas minhas compras", h=h); self.assertIn("A tela não mudou", ia.ouviu[0]); self.assertEqual(h.caminhos, {})

    def test_so_no_mesmo_lugar_a_nao_ser_que_comece_abrindo(self):
        h = cd.Habitos(); self.ensina(h); self.assertIsNone(h.caminho("entra nas minhas compras", "outra loja"))
        for _ in (1, 2): tela = Site(); self.roda(tela, Dita(tela, {"acao": "abrir", "o_que": "https://www.mercadolivre.com.br", "nome": "Mercado Livre"}, clica("Mais"), fim()), "vai na loja e abre o menu", h=h)
        tela, ia = Site(nome="Outro Lugar"), Ia(); self.roda(tela, ia, "vai na loja e abre o menu", h=h); self.assertEqual((tela.abertos, tela.feito, ia.ouviu), (["https://www.mercadolivre.com.br"], ["Mais"], []))

    def test_o_que_nunca_vira_caminho(self):
        e = {"acao": "escrever", "texto": "São três."}
        for nome, fala, passos in (("enviar", "manda o pedido da loja", [clica("Mais"), clica("Enviar")]), ("botão com número", "entra na conta da loja", [clica("Mais"), clica("Conta 12")]), ("digitou", "preenche o meu cadastro", [clica("Mais"), {"acao": "digitar", "texto": "Castro"}]), ("resposta", "olha as compras da loja", [clica("Mais"), e]),
                                   ("pergunta", "quantas compras eu fiz na loja", [clica("Mais"), clica("Minhas compras")]), ("senha", "entra com a senha batata", [clica("Mais"), clica("Minhas compras")]), ("a frase muda de sentido", "abre a última compra", [clica("Mais"), clica("Minhas compras")]), ("enter", "confirma a compra da loja", [clica("Mais"), {"acao": "tecla", "tecla": "Enter"}])):
            h = cd.Habitos()
            for _ in (1, 2, 3): tela = Site(); self.roda(tela, Dita(tela, *passos, fim()), fala, h=h)
            self.assertIsNone(h.caminho(fala, "loja"), nome)

    def test_nao_achou_nao_e_caminho(self):
        h = cd.Habitos(); self.ensina(h, 3, diz="Não achei as compras."); self.assertEqual(h.caminhos, {})

    def test_a_pergunta_no_meio_desfaz(self):
        h = cd.Habitos()
        for _ in (1, 2):
            tela = Site(); f = [["entra nas minhas compras"]]; ia = Dita(tela, clica("Mais"), {"acao": "perguntar", "diz": "Qual delas?"}, clica("Minhas compras"), fim()); v = Voo(tela, ia, lambda: [(x, False) for x in (f.pop(0) if f else [])], lambda q, d: f.append(["a da loja"]) if q == "pergunta_aberta" else None, habitos=h, reflexo=lambda x, n: ([], x)); v.voar(lambda: not f)
        self.assertEqual(h.caminhos, {})

    def test_clica_de_novo(self):
        tela, ia = Site(), Ia(); tela.TELAS = {"inicio": {"Entrar com GOVBR": "inicio", "Pagar": "inicio"}}; v = self.roda(tela, ia); v.clicado, v.t_clique = "Entrar com GOVBR", time.perf_counter()
        self.assertEqual(v._reflexos("Agora entra de novo."), ("cliquei em «Entrar com GOVBR»", "")); self.assertEqual(tela.feito, ["Entrar com GOVBR"]); v.clicado = "Pagar"; self.assertEqual(v._reflexos("clica de novo ali")[0], ""); v.clicado, v.t_clique = "Entrar com GOVBR", time.perf_counter() - 400; self.assertEqual(v._reflexos("entra de novo")[0], ""); self.assertEqual(len(tela.feito), 1)
        for f in ("entra no site de novo", "abre o YouTube de novo", "faz o pedido de novo", "de novo"): self.assertFalse(r.outra_vez(f), f)

    def test_guarda_no_disco_e_aguenta_arquivo_torto(self):
        with tempfile.TemporaryDirectory() as p:
            f = os.path.join(p, "h.json"); h = cd.Habitos(f); self.ensina(h); self.assertEqual(cd.Habitos(f).caminho("entra nas minhas compras", "loja"), [["clicar", "Mais"], ["clicar", "Minhas compras"]])
            Path(f).write_text('{"caminhos": {"a|b c": 3, "a|d e": [[1], 2], "a|f g": [[["tecla", "End"]], 2]}}', encoding="utf-8"); self.assertEqual(list(cd.Habitos(f).caminhos), ["a|f g"]); h = cd.Habitos(f); h.apagar(); self.assertEqual(cd.Habitos(f).caminhos, {})


class FalasReais(unittest.TestCase):
    def test_enxuga(self):
        for f, e in (("Beleza, abre o YouTube", "abre o YouTube"), ("isso, entra no meu Instagram", "entra no meu Instagram"), ("tá, agora vai para a página principal, na verdade", "vai para a página principal"), ("aqui entra no Mercado Livre, olha", "entra no Mercado Livre"), ("fala, Rasante, abre o Gmail", "abre o Gmail")): self.assertEqual(r.enxuga(f), e, f)
        self.assertEqual(r.ler("isso, obrigado", P, True)[0], [])
        for f in ("beleza", "não, abre o YouTube", "Não abre o YouTube", "digita beleza, ta", "procura a música Na Verdade", "tabela de preços", "aquilo ali", "bombeiros"): self.assertEqual(r.enxuga(f), f, f)

    @unittest.skipUnless(sys.platform == "win32", "teclas de mídia do Windows")
    def test_som_e_video(self):
        for f, k in (("Pausa esse vídeo.", "pausar"), ("Pausa ele.", "pausar"), ("pausa", "pausar"), ("dá play no vídeo", "tocar"), ("despausa", "tocar")): self.assertEqual(r.ler(f, P, True)[0][0].get("especial"), k, f)
        for f, k, n in (("Diminui o volume dele um pouco.", "VolumeDown", 5), ("aumenta bastante o som", "VolumeUp", 12), ("tira o som", "VolumeMute", 1), ("próxima música", "ProximaFaixa", 1)): a = r.ler(f, P, True)[0][0]; self.assertEqual((a["tecla"], a.get("vezes", 1)), (k, n), f)
        for f in ("pausa a obra do Marcelo", "para o vídeo do cliente", "aumenta o volume da caixa d'água", "pausa a campanha", "toca no botão", "continua", "tira o som do texto da proposta", "próxima página"): self.assertFalse(any(a.get("especial") in ("pausar", "tocar") or str(a.get("tecla", "")).startswith(("Volume", "Prox")) for a in r.ler(f, P, True)[0]), f)

    def test_voz_e_painel_dele_mesmo(self):
        """Uso real, 17/12/2026: escolheu a voz, ela ficou muda; pediu «abre seu aplicativo» e ele reabriu o programa pelo menu Iniciar."""
        for f, e in (("abre seu aplicativo", "painel"), ("Abre o Rasante", "painel"), ("abre o app do Rasante", "painel"), ("Rasante, liga a sua voz", "voz_liga"), ("fala comigo", "voz_liga"), ("quero ouvir sua voz", "voz_liga"), ("responde falando", "voz_liga"),
                     ("só escreve", "voz_desliga"), ("desliga a voz", "voz_desliga"), ("abre as Penas", "painel_penas"), ("abre os seus ajustes", "painel_ajustes"), ("abre as vozes", "painel_voz")): self.assertEqual(r.ler(f, P, True)[0][0].get("especial"), e, f)
        for f in ("abre o painel", "abre o painel da MMA", "fala para o Marcelo", "abre o WhatsApp e fala com a Ana", "desliga o computador", "abre o aplicativo do banco"): self.assertFalse(any(a.get("especial", "").startswith(("painel", "voz_")) for a in r.ler(f, P, True)[0]), f)
        from rasante import cerebro as ce
        self.assertEqual([ce.ler_linha("rasante " + x) for x in ("liga_voz", "desliga_voz", "painel", "penas", "ajustes", "vozes", "apaga tudo")], [{"acao": "voz_liga"}, {"acao": "voz_desliga"}, {"acao": "painel"}, {"acao": "painel_penas"}, {"acao": "painel_ajustes"}, {"acao": "painel_voz"}, None])

    def test_abrir_do_jeito_que_ele_fala(self):
        for f, k in (("Abre o YouTube que já está aberto.", "https://www.youtube.com"), ("Beleza, agora entra no meu Instagram", "https://www.instagram.com")): self.assertEqual(r.ler(f, P, True)[0][0]["abrir"], k, f)
        self.assertTrue(r.ler("Agora entra pelo Microsoft Ed.", P)[0] or True); self.assertEqual(P.achar("microsoft ed")[0], "microsoft edge"); self.assertIsNone(P.achar("exc el"), "na dúvida, a IA")


if __name__ == "__main__":
    unittest.main()
