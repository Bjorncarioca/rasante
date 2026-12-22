"""Rota, música e Bluetooth sem IA: o que é ordem e o que não é. As frases são do uso real dele no celular, de 18 a 21/12/2026.   .venv/Scripts/python -X utf8 provas/test_direto.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante import direto as d

APPS = {"com.spotify.music", "com.google.android.apps.maps", "com.waze"}
ler = lambda f, apps=APPS: [(d.qual(a["abrir"]), d.dado(a["abrir"])) for a in d.ler(f, apps)]


class Frases(unittest.TestCase):
    def test_rota_mostra_o_caminho(self):
        for f, onde in (("uma rota para flipercar por favor", "flipercar"), ("aqui coloca uma rota para flipercar", "flipercar"), ("trace uma rota para flipercard", "flipercard"), ("Mostra a rota para a Praça da Liberdade", "Praça da Liberdade")): self.assertEqual(ler(f), [("rota", onde)], f)

    def test_navegar_ja_sai_andando(self):
        for f, onde in (("coloque para reserva Pampulha no Maps", "reserva Pampulha"), ("me leva para o Mineirão", "Mineirão"), ("Me leva até a Avenida Afonso Pena, 1500, Centro", "Avenida Afonso Pena, 1500, Centro"), ("coloca o Maps para a Rua Ramalho Ortigão, 330", "Rua Ramalho Ortigão, 330")): self.assertEqual(ler(f), [("navegar", onde)], f)
        self.assertEqual(ler("coloca o Waze para o Mineirão"), [("waze", "Mineirão")]); self.assertEqual(ler("coloca o Waze para o Mineirão", {"com.google.android.apps.maps"}), [("navegar", "Mineirão")], "sem o Waze, vai o Maps")

    def test_musica_e_bluetooth(self):
        for f in ("agora ligue uma música no spotify", "agora coloca uma música no spotify", "agora liga uma música do spotify também", "liga a música", "dá play na música"): self.assertEqual(ler(f), [("tocar", "com.spotify.music")], f)
        self.assertEqual(ler("liga a música", {"com.whatsapp"}), [], "sem tocador, a IA procura")
        for f, com in (("Ligue o Bluetooth para mim e conecte no Connect", "connect"), ("liga o Bluetooth para mim coloca no UK Connect", "uk connect"), ("agora liga o Bluetooth", "")): self.assertEqual(ler(f), [("bluetooth", com)], f)

    def test_varias_de_uma_vez_e_a_rota_fica_por_cima(self):
        for f in ("coloca o Maps para a Rua Ramalho Ortigão, 330 e depois liga o meu Bluetooth e ativa a música", "ativa a música, liga o Bluetooth e me leva para a Rua Ramalho Ortigão, 330"): self.assertEqual(ler(f), [("bluetooth", ""), ("tocar", "com.spotify.music"), ("navegar", "Rua Ramalho Ortigão, 330")], f)

    def test_o_que_depende_de_olhar_e_da_ia(self):
        for f in ("Coloque uma rota para esse endereço que está aparecendo na tela", "coloca para rotacionar para ele", "pega o endereço da Helen que a Larissa mandou no WhatsApp coloca no Maps", "me leva para casa", "coloca no spotify a música Dança Kuduro na Mix feliz", "abre o Maps para mim de novo", "dá play", "toca no botão de cima", "me leva para o Instagram", "vamos para a próxima foto",
                  "ir para o início", "me leva para o topo da página", "não coloque no Google Maps para reserva Pampulha", "coloca a música mais alta", "leva isso para a pasta", "não liga o Bluetooth", "desliga o Bluetooth", "liga o Bluetooth e manda mensagem para a Bia", "amplia a tela do Maps", "me leva para o Mineirão e avisa a Bia"): self.assertEqual(ler(f), [], f)

    def test_o_nome_do_aparelho_como_ele_saiu(self):
        for a, b in (("connect", "Uconnect"), ("uk connect", "Uconnect"), ("u connect", "Uconnect Conectado para chamadas e áudio"), ("jbl", "JBL Flip 5")): self.assertGreaterEqual(d.parecido(a, b), .75, (a, b))
        for a, b in (("connect", "Fone JBL"), ("connect", "Concluído"), ("meu carro", "Uconnect"), ("", "Uconnect")): self.assertLess(d.parecido(a, b), .75, (a, b))

    def test_so_sai_daqui(self):
        self.assertIsInstance(d.ler("liga a música", APPS)[0]["abrir"], d.Direto); self.assertNotIsInstance("rasante:tocar?app=x", d.Direto)


class OQueNaoE(unittest.TestCase):
    """Revisão da 1.3.2: a tela do aplicativo não vira rota, e o nome do aparelho não engole a outra ordem."""

    def test_tela_do_aplicativo_nao_e_rota(self):
        for f in ("me leva para as notificações", "me leva para as mensagens", "me leva para o carrinho", "me leva para os meus pedidos", "me leva para a caixa de entrada", "navega até notificações", "leva para o João o contrato",
                  "leva em consideração o orçamento", "coloca o mapa em modo escuro", "abre o mapa para ver o trânsito", "me leva para o Mineirão amanhã", "rota para o mais barato", "me leva para os favoritos", "navega até o histórico"):
            self.assertEqual(d.ler(f, {"com.spotify.music"}), [], f)

    def test_duas_ordens_com_o_bluetooth_na_frente(self):
        for f in ("liga o bluetooth no Uconnect e põe uma música", "liga o bluetooth no Uconnect, põe uma música", "conecta o bluetooth no Uconnect e toca a música", "liga o bluetooth e conecta no Uconnect e põe uma música"):
            self.assertEqual([(d.qual(a["abrir"]), d.dado(a["abrir"])) for a in d.ler(f, {"com.spotify.music"})], [("bluetooth", "uconnect"), ("tocar", "com.spotify.music")], f)
        self.assertEqual([d.qual(a["abrir"]) for a in d.ler("liga o bluetooth no carro e leva para o Mineirão")], ["bluetooth", "navegar"])
        self.assertEqual(d.ler("liga o bluetooth no carro e liga pra Ana", {"com.spotify.music"}), [], "não entendeu tudo: quem faz é a IA")


if __name__ == "__main__":
    unittest.main()
