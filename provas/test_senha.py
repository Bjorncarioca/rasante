"""A senha: ela fala, o computador digita, e a IA, a legenda e o diário não veem. Também o captcha e o código, que são com ele (19/12/2026).   .venv/Scripts/python -X utf8 -m unittest provas/test_senha.py"""
import json, os, sys, tempfile, time, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rasante import cerebro as ce, cofre
import test_motor as tm


class Falada(unittest.TestCase):
    def test_como_se_dita(self):
        for f, e in (("M maiúsculo, a, t, e, u, s, arroba, 2026 e guarda", ("Mateus@2026", True)), ("Mateus arroba 2026.", ("mateus@2026", False)), ("maiúscula B, r, a, s, i, l, exclamação, um, dois, três", ("Brasil!123", False)), ("Minha casa azul 22", ("minhacasaazul22", False)),
                     ("erre, o, esse, a, quatro, cinco, ponto e vírgula", ("rosa45;", False)), ("cavalo traço branco traço 9, pode guardar", ("cavalo-branco-9", True)), ("xis, ípsilon, zê, jogo da velha, 77", ("xyz#77", False)), ("maiúscula cavalo sete", ("Cavalosete", False)),
                     ("Ouro Preto 1711 ponto de exclamação", ("ouropreto1711!", False)), ("e guarda", ("", True)), ("", ("", False)), ("P@ss0rd!x", ("p@ss0rd!x", False))):
            s, g = cofre.falada(f); self.assertEqual((s.lower() if "@ss" in f else s, g), e, f)
        self.assertEqual([cofre.desistiu(x) for x in ("Não.", "deixa que eu digito", "cancela", "para", "parada 7", "nao sei 22")], [True, True, True, True, False, False])

    def test_o_que_nao_e_a_senha(self):
        """Quem não usa as mãos só tem a voz para sair dali: nada disto pode ir parar no campo."""
        for f, q in (("não lembro", "desiste"), ("Esqueci a senha.", "desiste"), ("não sei qual é a senha", "desiste"), ("cancela isso", "desiste"), ("não quero agora", "desiste"), ("eu mesma digito", "desiste"), ("espera um pouco", "espera"), ("só um minutinho", "espera"), ("deixa eu lembrar", "espera"), ("errei", "de novo"), ("não, começa de novo", "de novo"),
                     ("nao sei 22", ""), ("parada 7", ""), ("espera 22", ""), ("esqueci meu guarda-chuva", ""), ("casa azul", ""), ("de novo em casa", "")): self.assertEqual(cofre.ordem(f), q, f)

    def test_a_digitada_vale_como_esta(self):
        for t, e in (("MinhaSenha2!", ("MinhaSenha2!", False)), ("Abc,12;", ("Abc,12;", False)), ("Çã.9? e guarda", ("Çã.9?", True)), ("erre, o, esse, a", ("rosa", False)), ("", ("", False))): self.assertEqual(cofre.escrita(t), e, t)
        self.assertEqual(cofre.falada("Mateus@2026."), ("mateus@2026", False), "a letra grande do transcritor não é dela")

    def test_pedido_comum_nao_mexe_no_cofre(self):
        for f in ("apaga a senha", "tira a senha do PDF", "apaga a senha do wi-fi", "remove a senha da planilha", "apaga a senha do app", "tira as senhas dessa lista", "esquece a senha e vamos por outro caminho", "coloca a senha"): r = cofre.sobre(f); self.assertTrue(r is None or r[0] == "de" and not r[2], (f, r))
        for f, e in (("esquece a senha", "qual"), ("esquece a senha do site", "qual"), ("esquece a senha do com", "qual"), ("apaga a senha guardada", "qual"), ("esquece todas as senhas", "todas"), ("apaga as senhas guardadas", "todas"), ("Quais senhas você guardou?", "lista")): self.assertEqual(cofre.sobre(f)[0], e, f)
        self.assertEqual((cofre.sobre("esquece a senha do Banco do Brasil"), cofre.sobre("apaga a senha do Gmail")), (("de", "bancodobrasil", True), ("de", "gmail", False)))

    def test_o_cofre_abre_so_no_lugar_certo(self):
        k = cofre.Cofre(tempfile.mkdtemp())
        if not k.tem: self.skipTest("sem cofre neste sistema")
        self.assertTrue(k.guardar("gmail.com", "Sé#nha ção")); self.assertNotIn("nha", k.f.read_text(encoding="utf-8").replace("senha", "")); self.assertEqual((k.abrir("gmail.com"), k.abrir("gmail.com.br"), k.abrir(""), k.lugares()), ("Sé#nha ção", None, None, ["gmail.com"]))
        self.assertFalse(k.guardar("", "x")); self.assertTrue(k.esquecer("gmail.com")); self.assertFalse(k.esquecer("gmail.com")); self.assertIsNone(k.abrir("gmail.com")); k.f.write_text("{torto"); self.assertEqual(k.lugares(), [])


class ComSenha(tm.Tela):
    """Um site de e-mail com o campo de senha em foco."""
    frente, foco, escritas, teclas = "mail.exemplo.com", True, [], []
    def tecla(self, t, mandado=False): ComSenha.teclas.append((t, len(ComSenha.escritas)))
    def senha_em_foco(self): return ComSenha.foco
    def site_da_frente(self): return ComSenha.frente
    def digitar(self, t): ComSenha.escritas.append(t)


class NoMotor(tm.Motor):
    def setUp(self):
        super().setUp(); tm.telas_windows.TelaWindows = ComSenha; ComSenha.escritas, ComSenha.teclas, ComSenha.foco, ComSenha.frente = [], [], True, "mail.exemplo.com"; self.addCleanup(setattr, tm.mt.Motor, "RESPIRA", getattr(tm.mt.Motor, "RESPIRA", 0)); tm.mt.Motor.RESPIRA = .6; self.pasta = tempfile.mkdtemp(); self.ditos = []; antes = tm.Ia.decidir; self.addCleanup(setattr, tm.Ia, "decidir", antes)
        def decidir(s, foto, texto, **k): self.ditos.append(texto); return antes(s, foto, texto, **k)
        tm.Ia.decidir = decidir

    def entra(self, *depois, **k):
        tm.Ia.roteiro = [[{"acao": "senha"}], [{"acao": "pronto", "diz": "Entrei."}], *depois]; self.abre(pasta=self.pasta, diario=True, **k); self.manda(tipo="acao", acao="pedido:faz o login nessa página para mim")

    def fala(self, t): self.ate(lambda v: v["tipo"] == "responder" and "ela não vai para a IA" in v["texto"]); time.sleep(.1); self.manda(tipo="acao", acao="pedido:" + t)

    def voz(self, *falas, pausa=.25):
        self.ate(lambda v: v["tipo"] == "responder" and "ela não vai para a IA" in v["texto"]); time.sleep(.1)
        for t in falas: tm.Ouvido.ultimo.f.put(t); time.sleep(pausa)

    def vazou(self, *palavras):
        tudo = json.dumps(self.vistos, ensure_ascii=False) + " ".join(self.ditos) + "".join(p.read_text(encoding="utf-8", errors="replace") for p in Path(self.pasta).rglob("*") if p.is_file()); return [x for x in palavras if x in tudo]

    def test_soletrada_com_pausas_entra_inteira_e_nada_vaza(self):
        """O ouvido fecha a frase em 0,28 s de silêncio: o primeiro pedaço era digitado, e o resto virava pedido para a IA."""
        self.entra(); self.voz("M maiúsculo, a, t, e.", "u, s, arroba.", "7, 3, cinco."); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["Mateus@735"]); time.sleep(.3); self.assertEqual(self.vazou("maiúsculo", "arroba", "cinco"), []); self.assertEqual(len(self.ditos), 2)

    def test_a_dica_do_som_e_a_palavra_de_programa_nao_entram(self):
        self.entra(); self.voz("cavalo 9 (pelo som, lembra «Cancela»)"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["cavalo9"])
        self.m.segredo = True; self.assertEqual((self.m._certo("Cloud 9"), self.m._conhecidos("Mateus"), self.m._vale("Open the door")), ("Cloud 9", (), True)); self.m.segredo = False

    def test_sai_pela_voz(self):
        for f in ("não lembro", "cancela isso"):
            ComSenha.escritas = []; self.vistos.clear(); self.ditos.clear(); self.entra(); self.voz(f); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, [], f); self.assertIn("coloca a senha", self.ditos[1])
        ComSenha.escritas = []; self.vistos.clear(); self.entra(); self.voz("espera um pouco", "casa 9"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["casa9"])
        ComSenha.escritas = []; self.vistos.clear(); self.entra(); self.voz("Rasante, parar"); self.ate(lambda v: v["tipo"] == "fechar"); self.assertEqual(ComSenha.escritas, [])

    def test_a_rotina_da_agenda_nao_vira_senha(self):
        k = {"rotinas": "Resumo = lê os meus e-mails de hoje"}; self.entra(**k); self.voz(); self.manda(tipo="acao", acao="rotina:Resumo"); time.sleep(.9); self.assertEqual(ComSenha.escritas, []); self.voz("casa 9"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["casa9"])

    def test_a_mao_que_respondeu_nao_e_interrupcao(self):
        """No PC de verdade (19/12/2026): ela clicou no teclado da nossa caixa e digitou a senha. Isso contava como «pegou o controle», o campo ficava vazio e ele pedia a senha de novo."""
        class Viva(ComSenha):
            mexe_mais = 0
            def tecla(s, t, mandado=False):
                if s.mexeu is None and Viva.mexe_mais: Viva.mexe_mais -= 1; s.mexeu = time.perf_counter()      # mexeu bem na hora
                if s.mexeu is not None: raise tm.Pausa("pegou o mouse")
                super().tecla(t, mandado)
        tm.telas_windows.TelaWindows = Viva
        for n in (0, 1):
            ComSenha.escritas = []; self.vistos.clear(); Viva.mexe_mais = n; self.entra(); self.ate(lambda v: v["tipo"] == "responder" and "ela não vai para a IA" in v["texto"]); Viva.ultima.mexeu = time.perf_counter(); self.fala("MinhaSenha2!")
            self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["MinhaSenha2!"], n); self.assertEqual(sum(v["tipo"] == "responder" and "ela não vai para a IA" in v["texto"] for v in self.vistos), 1, n)

    def test_o_campo_demora_a_dizer_que_e_de_senha(self):
        """Logo depois do clique o navegador ainda responde com o campo de antes."""
        ComSenha.foco = False; self.entra(); time.sleep(.5); ComSenha.foco = True; self.fala("MinhaSenha2!"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["MinhaSenha2!"])

    def test_ele_espera_ela_acabar_de_digitar(self):
        """Ela abriu a caixa com ele trabalhando: um clique agora levaria o teclado dela, e o resto do pedido cairia no programa de trás."""
        class Viva(ComSenha):
            def clicar(s, x, y, v=1):
                if getattr(s.pessoa, "quando", None): raise tm.Pausa(s.pessoa.motivo)
                super().clicar(x, y, v)
            def retomar(s): s.pessoa.quando = None
        tm.telas_windows.TelaWindows = Viva; antes = tm.Ia.decidir
        def decidir(s, *a, **k): s is not None and not self.abriu and (self.manda(tipo="teclado", ligado=True), time.sleep(.2)); self.abriu = True; return antes(s, *a, **k)
        self.abriu = False; tm.Ia.decidir = decidir; tm.Ia.roteiro = [[{"acao": "clicar", "x": 30, "y": 40, "alvo": "Salvar"}], [{"acao": "clicar", "x": 30, "y": 40, "alvo": "Salvar"}], [{"acao": "pronto", "diz": "Fim."}]]; self.abre(pasta=self.pasta); self.manda(tipo="acao", acao="pedido:clica em salvar para mim")
        self.ate(lambda v: v["tipo"] == "estado" and v["estado"] == "pausado"); time.sleep(.8); self.assertEqual(Viva.ultima.feito, []); self.manda(tipo="teclado", ligado=False); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Fim."); self.assertEqual(len(Viva.ultima.feito), 1)

    def test_a_caixa_aberta_segura_a_espera_da_senha(self):
        """O tempo acabava com ela no meio da senha."""
        self.addCleanup(setattr, tm.mt.Motor, "ESPERA_SENHA", tm.mt.Motor.ESPERA_SENHA); tm.mt.Motor.ESPERA_SENHA = 1; self.entra(); self.ate(lambda v: v["tipo"] == "segredo" and v["sim"]); self.manda(tipo="teclado", ligado=True); time.sleep(1.8); self.assertEqual([v for v in self.vistos if v["tipo"] == "segredo" and not v["sim"]], []); tm.Ouvido.ultimo.f.put("esse maiúsculo"); time.sleep(1.4)
        self.assertEqual(([v for v in self.vistos if v["tipo"] == "segredo" and not v["sim"]], ComSenha.escritas), ([], []), "nem o tempo nem o que ela resmungou digitando fecham a senha"); self.manda(tipo="teclado", ligado=False); self.manda(tipo="acao", acao="pedido:MinhaSenha2!"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["MinhaSenha2!"])

    def test_a_senha_que_chega_atrasada_nao_vira_pedido(self):
        m = tm.mt.Motor; self.addCleanup(setattr, m, "ESPERA_SENHA", m.ESPERA_SENHA); self.addCleanup(setattr, m, "DIGITA_SENHA", m.DIGITA_SENHA); m.ESPERA_SENHA, m.DIGITA_SENHA = 1, (0, 0); self.entra([{"acao": "pronto", "diz": "O que é isso?"}]); self.ate(lambda v: v["tipo"] == "segredo" and v["sim"]); self.manda(tipo="teclado", ligado=True)
        self.ate(lambda v: v["tipo"] == "segredo" and not v["sim"]); self.manda(tipo="teclado", ligado=False); self.manda(tipo="acao", acao="pedido:Cavalo77"); self.ate(lambda v: v["tipo"] == "recado" and v["texto"] == "Acabou o tempo da senha"); time.sleep(1.5); self.assertEqual((self.vazou("Cavalo77"), ComSenha.escritas), ([], []))

    def test_a_nossa_caixa_tambem_e_campo_de_senha(self):
        """Num programa sem endereço para ler, o lugar dele e o da nossa janela são iguais: vazios."""
        ComSenha.frente = None; self.entra(); self.m.cfg["janela_pid"], self.m._minha_janela = 1, lambda: True; self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, []); self.assertIn("não há campo de senha", self.ditos[1])
        self.m._minha_janela = lambda: False; self.vistos.clear(); tm.Ia.roteiro = [[{"acao": "senha"}], [{"acao": "pronto", "diz": "De novo."}]]; self.manda(tipo="acao", acao="pedido:tenta entrar de novo nesse aí"); self.ate(lambda v: v["tipo"] == "responder" and "ela não vai para a IA" in v["texto"]); self.m._minha_janela = lambda: True
        tm.Ouvido.ultimo.f.put("casa 9"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "De novo.", 9); self.assertEqual(ComSenha.escritas, [])

    def test_mudou_de_ideia_na_hora_de_digitar(self):
        class Viva(ComSenha):
            foi = 0
            def tecla(s, t, mandado=False):
                if not Viva.foi: Viva.foi = 1; s.mexeu = time.perf_counter(); tm.Ouvido.ultimo.f.put("não é nessa conta, abre a outra primeiro"); raise tm.Pausa("pegou o mouse")
                super().tecla(t, mandado)
        tm.telas_windows.TelaWindows = Viva; self.entra(); self.fala("MinhaSenha2!"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei.", 9); self.assertEqual((ComSenha.escritas, Viva.foi), ([], 1)); self.assertIn("abre a outra primeiro", self.ditos[-1])

    def test_parado_com_a_caixa_aberta_nada_se_mexe(self):
        """Ela digita com ele parado, e alguém fala um pedido, outro programa manda um, ou a IA ia perguntar: tudo espera a caixa fechar."""
        tm.Ia.roteiro = [[{"acao": "clicar", "x": 9, "y": 40, "alvo": "Enviar"}], [{"acao": "clicar", "x": 9, "y": 40, "alvo": "Enviar"}], [{"acao": "pronto", "diz": "Fim."}]]; self.abre(pasta=self.pasta); self.manda(tipo="teclado", ligado=True); self.ate(lambda v: self.m.digitando); p = self.m.pedir_de_mcp("abre o relatório", "Teste"); time.sleep(.5); self.assertEqual(p.estado, "na fila")
        with self.m._fila_mcp: self.m.mandados.clear()
        tm.Ouvido.ultimo.f.put("vê essa conversa para mim"); self.ate(lambda v: v["tipo"] == "estado" and v["estado"] == "pausado"); time.sleep(.6); self.assertEqual(([v for v in self.vistos if v["tipo"] == "perguntar"], ComSenha.ultima.feito), ([], [])); self.manda(tipo="teclado", ligado=False); self.ate(lambda v: v["tipo"] == "perguntar")

    def test_entra_no_lugar_do_que_havia(self):
        """O navegador já preencheu, ou a errada ficou no campo: a nova não vai emendada."""
        self.entra(); self.fala("MinhaSenha2!"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual((ComSenha.escritas, ComSenha.teclas), (["MinhaSenha2!"], [("Ctrl+A", 0)]))

    def test_pedido_comum_com_senha_chega_a_ia(self):
        c = cofre.Cofre(self.pasta); tem = c.guardar("mail.exemplo.com", "x1"); self.abre(pasta=self.pasta); self.assertFalse(self.m._das_senhas("apaga a senha")); self.assertFalse(self.m._das_senhas("tira a senha do PDF")); self.assertTrue(self.m._das_senhas("esquece a senha")); self.assertEqual(c.lugares(), ["mail.exemplo.com"] if tem else [])

    def test_ela_fala_e_so_o_computador_sabe(self):
        self.entra(); self.fala("M maiúsculo, a, t, e, u, s, arroba, 2026"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["Mateus@2026"]); time.sleep(.2)
        tudo = json.dumps(self.vistos, ensure_ascii=False) + " ".join(self.ditos) + "".join(p.read_text(encoding="utf-8", errors="replace") for p in Path(self.pasta).rglob("*") if p.is_file())
        for x in ("Mateus@", "2026", "arroba", "maiúsculo"): self.assertNotIn(x, tudo.replace(time.strftime("%Y-"), ""), x)
        self.assertIn("preenchi o campo com a senha que ela disse", self.ditos[1])

    @unittest.skipUnless(sys.platform in ("win32", "darwin"), "sem cofre")
    def test_guardou_e_da_proxima_vez_nem_pergunta(self):
        self.entra([{"acao": "senha"}], [{"acao": "pronto", "diz": "De novo."}]); self.fala("cavalo 9 e guarda"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(cofre.Cofre(self.pasta).abrir("mail.exemplo.com"), "cavalo9"); n = len(self.vistos)
        self.manda(tipo="acao", acao="pedido:refaz o login aí para mim"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "De novo."); self.assertEqual(ComSenha.escritas, ["cavalo9", "cavalo9"]); self.assertFalse([v for v in self.vistos[n:] if v["tipo"] == "responder" and "Fale a senha" in v["texto"]])
        self.manda(tipo="acao", acao="pedido:quais senhas você guardou?"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Guardei senha de: mail.exemplo.com."); self.manda(tipo="acao", acao="pedido:esquece a senha do mail exemplo"); self.ate(lambda v: v["tipo"] == "responder" and "Esqueci" in v["texto"]); self.assertEqual(cofre.Cofre(self.pasta).lugares(), [])

    @unittest.skipUnless(sys.platform in ("win32", "darwin"), "sem cofre")
    def test_a_guardada_nao_serve_em_outro_site_nem_duas_vezes(self):
        cofre.Cofre(self.pasta).guardar("mail.exemplo.com", "certa1"); ComSenha.frente = "mail-exemplo.com"; self.entra([{"acao": "senha"}], [{"acao": "senha"}], [{"acao": "pronto", "diz": "Fim."}]); self.fala("nova 2"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["nova2"], "site de nome parecido: a guardada não vai")
        ComSenha.frente = "mail.exemplo.com"; self.vistos.clear(); self.manda(tipo="acao", acao="pedido:tenta no outro agora"); self.fala("outra 3"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Fim."); self.assertEqual(ComSenha.escritas, ["nova2", "certa1", "outra3"], "o campo voltou: a guardada não serviu, e ele pergunta")

    def test_desistiu_ou_a_janela_mudou(self):
        self.entra(); self.fala("deixa que eu digito"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, []); self.assertIn("ela não disse a senha", self.ditos[1]); self.assertFalse(self.m.segredo)
        ComSenha.foco = False; tm.Ia.roteiro = [[{"acao": "senha"}], [{"acao": "pronto", "diz": "Sem campo."}]]; self.manda(tipo="acao", acao="pedido:entra de novo nesse site aí"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Sem campo."); self.assertIn("não há campo de senha em foco", self.ditos[-1])

    def test_a_ia_que_tenta_digitar_a_senha_nao_digita(self):
        tm.Ia.roteiro = [[{"acao": "digitar", "texto": "123456"}], [{"acao": "pronto", "diz": "Entrei."}]]; self.abre(pasta=self.pasta); self.manda(tipo="acao", acao="pedido:faz o login nessa página para mim"); self.fala("certa 7"); self.ate(lambda v: v["tipo"] == "responder" and v["texto"] == "Entrei."); self.assertEqual(ComSenha.escritas, ["certa7"])


for n in [n for n in dir(tm.Motor) if n.startswith("test_")]:      # as provas do motor já rodam no arquivo delas
    setattr(NoMotor, n, None)


class Instrucoes(unittest.TestCase):
    def test_login_verificacao_e_codigo_sao_com_ele(self):
        from rasante import celular
        for s in (ce.SISTEMA, celular._instrucoes()):
            self.assertNotIn("Nunca digite senha", s); self.assertIn("não sou um robô", s); self.assertIn("Código de verificação", s); self.assertIn("\nsenha\n", s); self.assertIn("nunca para criar contas em série", s)
        self.assertEqual([ce.ler_linha(x) for x in ("senha", "senha ", "Senha 123")], [{"acao": "senha"}] * 3)


if __name__ == "__main__":
    unittest.main()
