"""python -X utf8 -m unittest provas/test_reflexos.py"""
import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante import reflexos as r
d = Path(tempfile.mkdtemp())
for n in ("Google Chrome", "Microsoft Edge", "Excel", "Excel Ajuda", "AutoCAD 2026 - Português", "SketchUp 2026", "WhatsApp", "Uninstall Coisa", "Opera GX Browser", "Word"): (d / f"{n}.lnk").touch()
P = r.Programas([d]); P.pronto.wait(3)
M = "https://www.google.com/maps"


class Reflexos(unittest.TestCase):
    def certo(self, fala, acoes, resto="", nav=False):
        a, s = r.ler(fala, P, nav); self.assertEqual(([x.get("abrir") or x.get("tecla") for x in a], s.lower()), (acoes, resto), fala)

    def test_fechar_a_janela(self):
        for f in ("fecha a janela", "fecha esse programa", "Rasante, fecha o aplicativo"): self.assertEqual(r.ler(f, P, True)[0][0]["especial"], "fechar_janela", f)
        self.assertEqual(r.ler("fecha as janelas que você abriu", P, True)[0][0]["especial"], "fechar_meus"); self.assertEqual(r.ler("fecha a aba", P, True)[0][0]["tecla"], "Ctrl+W")

    def test_de_ponta_a_ponta_e_mais_um_pouco(self):
        """Uso real, 17/12/2026: «agora pra cima, tudo, tudo» foi pensar com a IA e rolou aos pedaços; cada «mais um pouco» custou um segundo."""
        for f, k in (("Agora pra cima, tudo, tudo.", "Ctrl+Home"), ("vai tudo pra baixo", "Ctrl+End"), ("sobe tudo", "Ctrl+Home"), ("desce até o fim, tudo", "Ctrl+End")): self.assertEqual(r.ler(f, P)[0][0]["tecla"], k, f)
        for f in ("apaga tudo", "fecha tudo", "tudo bem", "pra cima, pra cima", "joga tudo fora"): self.assertIsNone(r.de_ponta(f), f)
        for f, q in (("Mais um pouco.", ""), ("Rola mais um pouco.", "rola"), ("diminui mais um pouco", "diminui"), ("mais pra cima", "cima"), ("de novo", ""), ("continua", "")): self.assertEqual(r.quer_mais(f), q, f)
        for f in ("mais uma padaria", "abre mais uma aba", "manda mais um texto", "mais alto", "quero mais informações"): self.assertIsNone(r.quer_mais(f), f)

    def test_maps_torto(self):
        self.assertIn("maps", r.ler("Procura a padaria no MEPS.", P)[0][0]["abrir"])

    def test_so_a_mesma_pagina_em_outra_folha(self):
        A = "https://www.consulta.com.br/autuacoes?busca=x&p=1"
        for u, e in (("consulta.com.br/autuacoes?p=2&busca=x", True), ("https://consulta.com.br/autuacoes/", True), ("https://consulta.com.br/autuacoes?busca=Curitiba#fim", True), ("https://consulta.com.br/autuacoes?p=1&busca=x&confirmar=1", False), ("https://consulta.com.br/Autuacoes/excluir?p=2", False), ("https://consulta.com.br/?p=2", False), ("https://consulta.com.br.golpe.net/autuacoes?p=2", False), ("https://consulta.com.br/autuacoes?q=https://golpe.net", False), ("https://consulta.com.br/autuacoes?q=https%3A%2F%2Fgolpe.net", False), ("https://consulta.com.br/autuacoes?q=<script>", False), ("https://consulta.com.br/autuacoes?q=//golpe.net", False), ("https://consulta.com.br/autuacoes?busca=x&p=1#/conta/encerrar", False), ("http://consulta.com.br/autuacoes?p=2", False), ("https://consulta.com.br/autuacoes?busca=Rua da Bahia, 10", True)): self.assertEqual(r.so_mostra(u, A), e, u)
        self.assertFalse(r.so_mostra(A, "")); self.assertTrue(r.so_mostra("http://localhost:3000/a?p=2", "localhost:3000/a"))

    def test_quando_ela_quer_que_ele_leia_tudo(self):
        for f in ("me dá um resumo do meu e-mail", "faz um resumo dos meus e-mails", "o que é de mais urgência para mim?", "entra na minha caixa de entrada e me fala o que é mais urgente", "o que mais tem de importante aí?", "verifica as outras páginas aí pra mim", "confere todas as notificações", "me fala quais mensagens chegaram"): self.assertTrue(r.quer_ler(f), f)
        for f in ("abre o e-mail", "clica em responder", "aumenta o som", "coloca no máximo", "pausa"): self.assertFalse(r.quer_ler(f), f)

    def test_quando_ela_quer_que_ele_encontre(self):
        for f in ("Procura a multa de excesso de velocidade", "busca uma multa pra mim", "acha a nota fiscal de março", "cadê o contrato da obra?", "tem alguma conta vencida aqui?", "onde fica o botão de exportar?", "vê se tem mensagem do fornecedor", "me fala qual é o valor da parcela", "quanto foi o frete?", "localiza o pedido 1234", "encontra o boleto", "quando vence a fatura?"): self.assertTrue(r.quer_achar(f), f)
        for f in ("abre o YouTube", "clica em Rotas", "rola para baixo", "escreve que eu acho que não dá", "faz um resumo desta página", "fecha a aba", "manda oi pro Marcelo"): self.assertFalse(r.quer_achar(f), f)

    def test_sites_e_buscas(self):
        self.certo("Abre o Google Maps.", [M]); self.certo("abre o Google Maps e procura padaria na Savassi", [M + "/search/padaria+na+Savassi"]); self.certo("procura padaria em Belo Horizonte no Maps", [M + "/search/padaria+em+Belo+Horizonte"])
        self.certo("Entra no YouTube e pesquisa casa container", ["https://www.youtube.com/results?search_query=casa+container"]); self.certo("pesquisa no Google porcelanato acetinado", ["https://www.google.com/search?q=porcelanato+acetinado"])
        self.certo("abre o navegador", ["https://www.google.com"]); self.certo("abre o gmail", ["https://mail.google.com"]); self.certo("acessa decoraworld.com.br", ["https://decoraworld.com.br"]); self.certo("Por favor, abre o Pinterest", ["https://br.pinterest.com"])

    def test_rota(self):
        self.certo("como chegar em Ouro Preto", [M + "/dir//Ouro+Preto"]); self.certo("abre o maps e mostra a rota do Castelo até Ouro Preto", [M + "/dir/Castelo/Ouro+Preto"])

    def test_programas(self):
        for fala, n in (("abre o Excel", "Excel"), ("abre o Chrome", "Google Chrome"), ("abre o AutoCAD", "AutoCAD 2026 - Português"), ("abre o SketchUp", "SketchUp 2026"), ("abre o Opera", "Opera GX Browser"), ("abre o WhatsApp", "WhatsApp")):
            self.assertEqual(Path(r.ler(fala, P)[0][0]["abrir"]).stem, n, fala)
        self.certo("abre a calculadora", ["calc.exe"]); self.assertIsNone(P.achar("coisa")); self.assertIsNone(P.achar(""))

    def test_teclas_so_no_lugar_certo(self):
        self.certo("abre uma nova aba", ["Ctrl+T"], nav=True); self.certo("fecha a aba", [], "fecha a aba"); self.certo("rola para baixo", ["PageDown"]); self.certo("desce um pouco", ["PageDown"]); self.certo("volta", ["Alt+Left"], nav=True); self.certo("volta", [], "volta"); self.certo("maximiza a janela", ["Win+Up"])

    def test_o_que_e_da_tela_fica_para_a_ia(self):
        for f in ("vai nos cadastros e adiciona um cliente novo", "mostra os fornecedores", "mostra só a MMF", "clica em salvar", "abre a página de operações", "abre o cliente Marcelo", "procura o contrato da Jamila", "acha o botão de enviar", "manda oi pro Marcelo", "o mapa da obra ficou ruim", "não abre isso", "abre"):
            a, s = r.ler(f, P); self.assertEqual(a, [], f); self.assertTrue(s, f)

    def test_metade_reflexo_metade_ia(self):
        self.certo("abre o Excel e cria uma planilha de gastos", [str(d / "Excel.lnk")], "cria uma planilha de gastos"); self.certo("Abre o Google Maps, procura padaria na Savassi e clica na primeira", [M + "/search/padaria+na+Savassi"], "clica na primeira")

    def test_site_que_a_ia_quer_abrir(self):
        for u, fala, pode in (("https://www.google.com/maps/search/x", "", True), ("https://docs.google.com/spreadsheets", "", True), ("https://leroymerlin.com.br/piso", "procura piso na Leroy Merlin", True), ("https://mau.com/?cpf=1", "abre a loja", False), ("https://google.com.mau.com", "", False),
                              ("https://a@mau.com", "", False), ("file:///c:/x", "x", False), ("javascript:alert(1)", "", False), ("https://notgoogle.com", "", False)): self.assertEqual(r.site_livre(u, fala), pode, u)
        for u, fala, pode in (("https://leroymerlin.com.br.mau.com", "abre a Leroy Merlin", False), ("https://padaria.mau.com/?d=1", "procura padaria", False), ("https://olx.com.br", "abre o olx", True), ("https://www.uol.com.br/x", "abre uol.com.br", True), ("https://bb.com.br", "abre o site do BB", True), ("https://minha-casa.arq.br", "abre minha casa", True), (
                              "https://docs.google.com/forms/d/x/formResponse?entry=1", "abre aí", False), ("https://docs.google.com/document/u/0/", "", True), ("https://a.com", "abre a planilha", False), ("https://para.com", "para o Marcelo", False), ("https://ver.com", "quero ver.com", True), ("https://www.google.com/url?q=https://mau.com", "abre a planilha", False), ("https://www.google.com/url?q=https%3A%2F%2Fmau.com", "", False), ("https://www.gov.br/receitafederal", "abre a Receita", True), ("https://gov.br.mau.com", "", False), ("https://asa.com", "abre casa nova", False), ("https://cliente.xyz", "abre o cliente", False), ("https://cliente.xyz", "abre cliente.xyz", True), ("https://mau.com:8443/", "abre mau", False), ("http://localhost:3000", "abre localhost:3000", True)): self.assertEqual(r.site_livre(u, fala), pode, u)
        self.assertEqual(r.dominio("https://www.loja.com.br/x"), ("loja.com.br", "loja.com.br")); self.assertEqual(r.dominio("https://a.b.mau.com"), ("a.b.mau.com", "mau.com")); self.assertIsNone(r.dominio("https://google.com@mau.com")); self.assertEqual(r.dominio("http://mau.com:8080")[1], "mau.com:8080"); self.assertEqual(r.dominio("http://localhost:3000")[0], "localhost:3000")
        for ruim in ("cmd.bat", "C:/x.ps1", "notepad.exe /c", "shell:x"):
            with self.assertRaises(ValueError): r.abrir(ruim)

    N = [("Cadastros", 10, 10, 80, 20), ("Rotas", 5, 5, 40, 40), ("Fechar rotas", 60, 5, 20, 20), ("Salvar", 0, 0, 50, 20), ("Salvar e sair", 60, 0, 90, 20), ("Vídeos", 0, 40, 60, 20), ("Vídeos", 2, 42, 50, 16), ("Enviar", 0, 60, 60, 20), ("Enviar", 300, 60, 60, 20), ("Relatório de vendas de novembro", 0, 90, 200, 20)]

    def nome(self, fala):
        a, resto = r.ler(fala, P, True, lambda dito: r.escolher(dito, self.N)); return (a[0]["clicar"][0] if a and "clicar" in a[0] else None), resto

    def test_clica_pelo_nome_so_sem_duvida(self):
        for fala, quer in (("Clica em rotas.", "Rotas"), ("clica no botão salvar", "Salvar"), ("vai nos cadastros", "Cadastros"), ("clica em vídeos", "Vídeos"), ("abre o relatório de vendas", "Relatório de vendas de novembro"), ("fecha as rotas", "Fechar rotas"), ("por favor, clica em Salvar e sair", "Salvar e sair")): self.assertEqual(self.nome(fala)[0], quer, fala)
        for fala in ("clica em enviar", "clica na primeira padaria da lista", "clica em sal", "clica no relatório de clientes", "fecha os cadastros", "mostra as rotas", "clica em", "apaga cadastros"): self.assertIsNone(self.nome(fala)[0], fala)      # dois «Enviar» na tela: a IA olha
        self.assertEqual(r.escolher("vídeos", self.N)[1:3], (2, 42)); self.assertIsNone(r.escolher("", self.N)); self.assertIsNone(r.escolher("x", [("x", 0, 0, 9, 9)]))

    def test_depois_do_clique_o_resto_e_da_ia(self):
        self.assertEqual(self.nome("vai nos cadastros e clica em salvar"), ("Cadastros", "clica em salvar")); self.assertEqual(self.nome("vai nos cadastros e rola para baixo"), ("Cadastros", "rola para baixo")); a, resto = r.ler("rola para baixo e clica em rotas", P, True, lambda x: r.escolher(x, self.N)); self.assertEqual((len(a), resto), (1, "clica em rotas"))

    def test_tecla_e_texto_ao_pe_da_letra(self):
        self.certo("Aperta Enter.", ["Enter"]); self.certo("aperta a tecla esc", ["Esc"]); self.assertEqual(r.ler("Digita padaria Lourdes.", P)[0][0]["digitar"], "padaria Lourdes"); self.assertEqual(r.ler("digita São José e aperta Enter", P)[0][0]["digitar"], "São José e aperta Enter".split(" e ")[0])
        for f in ("digita o meu nome", "digita um texto bonito", "escreve padaria", "dá uma olhada"): self.assertEqual(r.ler(f, P)[0], [], f)
        self.assertEqual(r.ler("abre o Excel e digita gastos", P)[1], "digita gastos")      # a janela ainda nem abriu

    def test_o_nome_que_ela_mandou_clicar(self):
        self.assertEqual(r.clique_em("Clica em Oscar Niemeyer."), "Oscar Niemeyer"); self.assertEqual(r.clique_em("clica no link São José"), "São José"); self.assertIsNone(r.clique_em("fecha a conta")); self.assertIsNone(r.clique_em("clica em sair e abre o Excel")); self.assertIsNone(r.clique_em("bom dia"))


if __name__ == "__main__":
    unittest.main()
