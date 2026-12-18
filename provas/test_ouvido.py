"""O ouvido: onde a frase começa, respira e acaba, e a segunda pergunta pelo som.   python -X utf8 provas/test_ouvido.py"""
import os, sys, time, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante import comandos, ouvidos


class Escuta(unittest.TestCase):
    """O ouvido inteiro com um modelo de mentira: o que sai quando ela fala, respira e cala."""

    def ouvir(self, *trechos, custo=.0, aberta=True, **k):
        """trechos: (segundos, com voz?). Devolve (ouvido, respiros vistos, vezes que pediu a foto)."""
        import numpy as np
        from rasante import ouvidos
        g = np.random.default_rng(2); som = np.concatenate([g.normal(0, .12 if voz else .0004, int(16000 * s)).astype(np.float32) for s, voz in trechos]); fila = [som[i:i + 320] for i in range(0, len(som), 320)]; vistos, fotos = [], []

        class Fonte:
            def iniciar(s): s.t = time.perf_counter()
            def encerrar(s): pass
            def ler(s):
                s.t += .02; time.sleep(max(0, s.t - time.perf_counter())); return fila.pop(0) if fila else np.zeros(320, np.float32)
        antes = ouvidos.Fala.carregar, ouvidos.Fala.escrever; ouvidos.Fala.carregar, ouvidos.Fala.escrever = lambda: None, lambda pcm: time.sleep(custo) or f"{len(pcm) // 1600} décimos"
        o = ouvidos.Ouvido(Fonte(), ao_respirar=lambda: fotos.append(1), **k); o.iniciar(); self.o = o; frases, self.ordem = [], [None]
        try:
            while fila:
                time.sleep(.005); r = o.respiro(); frases += o.falas()
                if r and r not in vistos: vistos.append(r)
                if r != self.ordem[-1]: self.ordem.append(r)
            time.sleep(.45 + custo); frases += o.falas()
            if aberta: self.assertFalse(o.aberta()); self.assertIsNone(o.respiro(), 'a frase já fechou')
        finally: o.fechar(); ouvidos.Fala.carregar, ouvidos.Fala.escrever = antes
        return frases, vistos, len(fotos)

    def test_ouve_uma_frase_depois_da_outra(self):
        frases, vistos, fotos = self.ouvir((.4, 0), (.8, 1), (.5, 0), (.8, 1), (.5, 0), (.6, 1), (.5, 0)); self.assertEqual(len(frases), 3, frases); self.assertEqual((len(vistos), fotos), (3, 3))

    def test_respiro_no_meio_nao_fecha_a_frase(self):
        frases, vistos, fotos = self.ouvir((.4, 0), (.8, 1), (.16, 0), (.8, 1), (.5, 0)); self.assertEqual((len(frases), len(vistos), fotos), (1, 2, 2)); self.assertEqual([x is None for x in self.ordem[:4]], [True, False, True, False], 'falando de novo, o respiro de antes não vale mais')

    def test_barulho_que_virou_ingles_nao_chega_a_ninguem(self):
        ditos = []; frases, vistos, _ = self.ouvir((.4, 0), (.8, 1), (.5, 0), (.8, 1), (.5, 0), ao_ouvir=lambda t, fim: ditos.append(t), vale=lambda t: False); self.assertEqual((frases, [v for v in vistos if v], ditos), ([], [], []))
        frases, vistos, _ = self.ouvir((.4, 0), (.8, 1), (.5, 0), ao_ouvir=lambda t, fim: ditos.append(t), vale=lambda t: True); self.assertEqual((len(frases), bool(ditos)), (1, True))

    def test_a_lingua_dela(self):
        from rasante.idioma import portugues as p
        self.assertEqual([t for t in ("Yeah.", "What", "Habría too.", "Thank you.", "I don't know.", "What do you", "Gracias", "Oh my God") if p(t)], [])
        self.assertEqual([t for t in ("abre o drive", "abre word", "para", "volta", "vai lá", "não", "é", "ok", "Marcelo", "clica em Sign in with Google", "escreve thank you", "") if not p(t)], [])

    def test_um_erro_perde_a_frase_nao_o_ouvido(self):
        import contextlib, io
        from rasante import ouvidos
        n = [0]

        def quebra(*a): n[0] += 1; return 1 / 0 if n[0] <= quantas else ()
        for quantas, quer in ((1, 2), (9, None)):
            n[0] = 0
            with contextlib.redirect_stderr(io.StringIO()): frases, *_ = self.ouvir((.4, 0), (.6, 1), (.5, 0), (.6, 1), (.5, 0), (.6, 1), (.5, 0), conhecidos=quebra, aberta=quantas == 1)
            self.assertEqual(self.o.morto, quantas > 1); quer and self.assertGreaterEqual(len(frases), quer)

    def test_maquina_lenta_nao_enfileira(self):
        t0 = time.perf_counter(); frases, _, _ = self.ouvir((.4, 0), (1.6, 1), (.5, 0), custo=.2); self.assertEqual(len(frases), 1); self.assertLess(time.perf_counter() - t0, 3.6)

    def test_frase_torta_vira_o_comando_que_o_som_diz(self):
        antes = ouvidos.Fala.comando; vistas = []
        try:
            for devolve, quer in ((("Fecha a aba.", None), "Fecha a aba."), ((None, "Fecha a aba."), "décimos (pelo som, lembra «Fecha a aba.»)"), ((None, "Clica em Apagar."), "décimos"), ((None, None), "décimos")):
                ouvidos.Fala.comando = lambda f: vistas.append(f) or devolve; legendas = []
                frases, _, _ = self.ouvir((.4, 0), (.6, 1), (.5, 0), conhecidos=lambda x: ["Fecha a aba."], ao_ouvir=lambda x, fim: fim and legendas.append(x)); self.assertTrue(frases[0][0].endswith(quer), frases); self.assertNotIn("lembra", legendas[0])
            n = len(vistas); self.ouvir((.4, 0), (.6, 1), (.5, 0), conhecidos=lambda x: ()); self.assertEqual(len(vistas), n)      # já se entende: não pergunta
        finally: ouvidos.Fala.comando = antes


class Comandos(unittest.TestCase):
    V = [("Salvar", 0, 0, 9, 9), ("Apagar cliente", 0, 0, 9, 9), ("Relatórios", 0, 0, 9, 9), ("Um nome bem comprido que ninguém falaria inteiro assim", 0, 0, 9, 9)]

    def test_candidatos_parecidos_no_som(self):
        self.assertIn("Fecha a aba.", comandos.candidatos("Fish your label")); self.assertIn("Abre uma nova aba.", comandos.candidatos("Abre uma nova rebas.")); self.assertIn("Rola para baixo.", comandos.candidatos("Cola para baixo."))
        c = comandos.candidatos("Clica em salva", self.V); self.assertIn("Clica em Salvar.", c); self.assertLessEqual(len(c), 6)

    def test_o_que_apaga_ou_manda_nunca_e_adivinhado(self):
        self.assertFalse([c for c in comandos.candidatos("Clica em apaga cliente", self.V) if "Apagar" in c])

    def test_comando_bem_mais_curto_que_a_fala_nao_concorre(self):
        self.assertNotIn("Para.", comandos.candidatos("Para de falar.")); self.assertIn("Para.", comandos.candidatos("Parem."))

    def test_artigo_dela(self):
        self.assertIn("Abre a Agenda.", comandos.candidatos("Abre as agendas.", sites=["agenda"])); self.assertIn("Abre o Canva.", comandos.candidatos("Abre o canvas.", programas=["canva"]))

    def escolhe(self, notas):
        p = comandos.Pontos.__new__(comandos.Pontos); p.pecas = lambda f: f; p.nota = lambda som, x: 0 if x == "livre" else notas[x]; return p.escolher([1], "livre", list(notas))

    def test_so_troca_com_o_som_batendo_e_sem_rival(self):
        self.assertEqual(self.escolhe({"a": -4, "b": -20}), ("a", None)); self.assertEqual(self.escolhe({"a": -4, "b": -7}), (None, "a")); self.assertEqual(self.escolhe({"a": -15, "b": -40}), (None, "a")); self.assertEqual(self.escolhe({"a": -25}), (None, None)); self.assertEqual(comandos.Pontos.escolher(None, [1], [], []), (None, None))


if __name__ == "__main__":
    unittest.main()
