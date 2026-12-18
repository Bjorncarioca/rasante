"""Quem fala, o nome dele, o convívio com o Transcript, o caderno e a lente.   python -X utf8 provas/test_vozes.py"""
import ctypes, json, os, queue, sys, tempfile, threading, time, types, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image
from rasante import caderno as cd, chamado as ch, convivio, idioma, lente as ln, ouvidos, travas as t, vozes as vz
from rasante.ouvidos import Corte

RUIDO = np.random.default_rng(5); alto = lambda s: RUIDO.normal(0, .12, int(16000 * s)).astype(np.float32); baixo = lambda s: RUIDO.normal(0, .0004, int(16000 * s)).astype(np.float32)


def cortar(corte, som):
    saiu = []
    for i in range(0, len(som), 320):
        r = corte.alimentar(som[i:i + 320]); r is not None and saiu.append("frase" if not isinstance(r, str) else r)
    return saiu


class SoGente(unittest.TestCase):
    def test_barulho_alto_que_nao_e_gente_nao_abre_frase(self):
        som = np.concatenate([baixo(.4), alto(1), baixo(.6)]); self.assertIn("frase", cortar(Corte(), som)); self.assertEqual(cortar(Corte(gente=lambda b: .1), som), []); self.assertIn("frase", cortar(Corte(gente=lambda b: .9), som))

    def test_a_voz_no_meio_do_barulho_fecha_quando_a_pessoa_cala(self):
        n = [0]

        def gente(b): n[0] += 1; return .9 if 20 <= n[0] < 60 else .1
        s = cortar(Corte(gente=gente), np.concatenate([baixo(.4), alto(2.4)])); self.assertEqual(s.count("frase"), 1); self.assertEqual(s[0], "comecou")

    def test_uma_batida_por_cima_da_voz_nao_corta_a_frase(self):
        for some, quer in ((range(40, 47), 0), (range(40, 58), 0), (range(40, 80), 1)):      # 0,14 e 0,36 s encoberta; 0,8 s sem voz nenhuma
            n = [0]

            def gente(b): n[0] += 1; return .9 if 18 <= n[0] < 90 and n[0] not in some else .1
            s = cortar(Corte(gente=gente), np.concatenate([baixo(.3), alto(1.3)])); self.assertEqual(s.count("frase"), quer, some)

    def test_dentro_da_frase_basta_lembrar_voz(self):
        n = [0]

        def gente(b): n[0] += 1; return .6 if n[0] < 30 else .4
        self.assertNotIn("pausa", cortar(Corte(gente=gente), np.concatenate([baixo(.3), alto(1)]))); self.assertEqual(cortar(Corte(gente=lambda b: .4), np.concatenate([baixo(.3), alto(1)])), [])

    @unittest.skipUnless((vz.MODELOS / "silero/silero.onnx").exists(), "sem o modelo")
    def test_o_detector_de_verdade(self):
        g = vz.Gente(); g0 = [g(b) for b in np.split(np.concatenate([alto(1.6)]), 80)]; self.assertLess(max(g0), .5, "chiado não é gente")
        x = np.arange(16000) / 16000; batida = np.zeros(16000, np.float32); batida[::4000] = .9; g = vz.Gente(); self.assertLess(max(g(b) for b in np.split(batida, 50)), .5); g = vz.Gente(); self.assertLess(max(g(b) for b in np.split((.2 * np.sin(2 * np.pi * 120 * x)).astype(np.float32), 50)), .5, "zumbido")


class DeQuemE(unittest.TestCase):
    def dono(self, *notas):
        """Um cadastro em que a assinatura de cada som é o que a prova mandar."""
        d = vz.Dono(); d.perfil = np.eye(1, 192, 0, np.float32)[0]; l = list(notas)
        d.assinatura = lambda pcm: (n := l.pop(0)) * np.eye(1, 192, 0, np.float32)[0] + np.sqrt(1 - n * n) * np.eye(1, 192, 1, np.float32)[0]; return d

    def test_so_barra_com_certeza(self):
        for nota, s, quer in ((.5, 2, False), (.38, 2.2, False), (.34, 2.2, True), (.32, 1.5, False), (.28, 1.5, True), (.26, 1, False), (.22, 1, True), (.0, .5, False)): self.assertEqual(self.dono(nota).outra(alto(s)), quer, (nota, s))
        d = vz.Dono(); self.assertFalse(d.outra(alto(2)), "sem cadastro, ouve todo mundo"); self.assertFalse(d.outra(alto(.4), True))

    def test_o_sim_se_confere_ate_curtinho(self):
        for nota, s, quer in ((.25, .7, False), (.15, .7, True), (.0, .3, False), (.15, .5, False), (.28, 1.5, True), (.32, 1.5, False)): self.assertEqual(self.dono(nota).outra(alto(s), True), quer, (nota, s))

    def test_a_assinatura_acompanha_devagar_e_so_quando_e_ela(self):
        d = self.dono(.8, .4, .1); p = d.perfil.copy(); d.outra(alto(2)); self.assertTrue(.99 < float(p @ d.perfil) < 1); self.assertTrue(d.mexeu); p = d.perfil.copy(); d.outra(alto(2)); d.outra(alto(2)); self.assertEqual(float(abs(p - d.perfil).max()), 0)

    def test_a_voz_dela_em_cada_microfone(self):
        """Uso real, 16/12/2026: cadastrada no microfone do PC, no do notebook a voz dela dava 0,37 e só 8 de cada 100 falas passavam."""
        e = lambda *c: (v := np.array([*c] + [0] * (192 - len(c)), np.float32)) / np.linalg.norm(v); la = e(.35, .9, .2); outra = e(.15, 0, 0, 1)
        with tempfile.TemporaryDirectory() as p:
            d = vz.Dono(os.path.join(p, "voz.json")); d.perfil, d.mic = e(1), "Notebook"; d.assinatura = lambda pcm: la; self.assertTrue(d.outra(alto(2))); self.assertLess(d.nota(alto(2)), .4); d.ensinar(alto(1.5)); self.assertGreater(d.nota(alto(2)), .6); self.assertFalse(d.outra(alto(2)))
            self.assertTrue(d.outra(alto(2), True), "para pagar ou enviar, uma amostra não basta"); [d.ensinar(alto(1.5)) for _ in range(3)]; self.assertFalse(d.outra(alto(2), True)); d.assinatura = lambda pcm: outra; self.assertTrue(d.outra(alto(2))); d.gravar()
            n = vz.Dono(d.arquivo); n.assinatura = lambda pcm: la; self.assertLess(n.nota(alto(2)), .4, "noutro microfone não vale"); n.mic = "Notebook"; self.assertGreater(n.nota(alto(2)), .6); self.assertIsNone(n.nota(alto(.5)), "curta demais"); self.assertIsNone(vz.Dono().nota(alto(2)))
            for _ in range(60): n.ensinar(alto(1.5))
            self.assertLess(float(np.linalg.norm(n.mics["Notebook"][1])), 14, "as velhas vão perdendo o peso"); self.assertIsNone(n.cadastrar([alto(2)] * 3)); self.assertEqual(n.mics, {}, "cadastrou de novo: começa do zero"); n.mic = ""; n.ensinar(alto(2)); self.assertEqual(n.mics, {})

    def test_recorta_so_o_pedaco_dela(self):
        d = vz.Dono(); x = np.arange(16000 * 4, dtype=np.float32); self.assertIs(d.recorte(x), x, "sem cadastro não mexe"); d.perfil = np.eye(1, 192, 0, np.float32)[0]
        d._em_lote = lambda l: np.array([.7 if 1.0 <= p[0] / 16000 <= 2.0 else .1 for p in l]); r = d.recorte(x) / 16000; self.assertTrue(.9 < r[0] < 1.3 and 2.5 < r[-1] < 3.0, (r[0], r[-1])); d._em_lote = lambda l: np.full(len(l), .2); self.assertIs(d.recorte(x), x, "ninguém parecido: fica como veio"); y = x[:16000]; self.assertIs(d.recorte(y), y)

    def test_cadastro(self):
        v = lambda *n: types.MethodType(lambda self, pcm, l=[np.array([a, b] + [0] * 190, np.float32) / np.hypot(a, b) for a, b in n]: l.pop(0), vz.Dono)
        with tempfile.TemporaryDirectory() as p:
            f = os.path.join(p, "a", "voz.json"); d = vz.Dono(f); d.assinatura = v((1, 0), (1, .2), (1, .1)); self.assertIsNone(d.cadastrar([alto(2)] * 3)); g = json.load(open(f)); self.assertEqual((list(g), len(g["voz"])), (["voz"], 192)); self.assertIsNotNone(vz.Dono(f).perfil)
            self.assertIn("pouco", vz.Dono(f).cadastrar([alto(.5)] * 3)); d = vz.Dono(); d.assinatura = v((1, 0), (0, 1), (-1, .2)); self.assertIn("diferentes", d.cadastrar([alto(2)] * 3)); self.assertIsNone(d.perfil); Path(f).write_text("estragado"); self.assertIsNone(vz.Dono(f).perfil)

    def test_o_silencio_das_pontas_nao_conta(self):
        self.assertLess(len(vz.aparar(np.concatenate([baixo(1), alto(1), baixo(1)]))), 1.3 * 16000)


class ConversaEmVolta(unittest.TestCase):
    """Gente falando sem parar: a frase dela não acaba em silêncio (uso real, 16/12/2026: frases de 14 s, e nada do que ela disse valeu)."""
    def ouvir(self, ela, dura=9.0, outra=lambda pcm, estrito=False: len(pcm) > 20000, **k):
        """`ela` = (de, até) em segundos: quando é a voz dela. Devolve as frases e o tamanho do som de cada uma."""
        g = np.concatenate([baixo(.4), alto(dura)]); fila = [g[i:i + 320] for i in range(0, len(g), 320)]; total = len(fila); vez = []

        class Fonte:
            def iniciar(s): s.t = time.perf_counter()
            def encerrar(s): pass
            def ler(s): s.t += .01; time.sleep(max(0, s.t - time.perf_counter())); return fila.pop(0) if fila else np.zeros(320, np.float32)
        agora = lambda: (total - len(fila)) * .02
        antes = ouvidos.Fala.carregar, ouvidos.Fala.escrever; ouvidos.Fala.carregar, ouvidos.Fala.escrever = lambda: None, lambda pcm: vez.append(len(pcm) / 16000) or "abre o maps"; barrados = []
        nota = lambda pcm: .7 if ela and (f := min(agora(), ela[1]) - max(agora() - 1.6, ela[0])) > .7 else .05
        o = ouvidos.Ouvido(Fonte(), ao_barrar=barrados.append, outra=outra, nota=nota, **k); o.iniciar()
        try:
            while fila: time.sleep(.01)
            time.sleep(.6); return o.falas(), vez, barrados
        finally: o.fechar(); ouvidos.Fala.carregar, ouvidos.Fala.escrever = antes

    def test_a_frase_dela_sai_do_meio_da_conversa(self):
        cortes = []; f, vez, b = self.ouvir((3, 5), recorte=lambda pcm: cortes.append(len(pcm) / 16000) or pcm); self.assertEqual([x for x, _ in f], ["abre o maps"]); self.assertEqual(len(cortes), 1); self.assertTrue(1.8 < cortes[0] < 4.4, cortes); self.assertEqual(b, ["outra voz"], "o que veio depois é dos outros")

    def test_ela_comeca_e_os_outros_continuam(self):
        f, _, _ = self.ouvir((0, 2.4)); self.assertEqual([x for x, _ in f], ["abre o maps"])

    def test_so_os_outros_nao_vale_nada(self):
        f, _, b = self.ouvir(None, 5); self.assertEqual((f, b), ([], ["outra voz"]))

    def test_curtinha_e_de_quem_falava_agora_ha_pouco(self):
        for quem, quer in ((None, []), ((0, 9), ["abre o maps"])):
            o = ouvidos.Ouvido.__new__(ouvidos.Ouvido); o.nota, o.outra, o.decisivo, o.provas, o.suspeitas, o.encerrar = lambda p: 0, lambda p, e=False: False, lambda: False, queue.Queue(), {}, threading.Event(); o.ela, o.outros = (time.perf_counter(), 0) if quem else (0, time.perf_counter()); o.provas.put((1, alto(.5), 0)); th = threading.Thread(target=o._conhecer, daemon=True); th.start(); o.provas.join(); o.encerrar.set(); self.assertEqual(o.suspeitas, {1: not quem})

    def test_com_a_voz_dela_medida_o_resto_mais_baixo_e_silencio(self):
        c = Corte(); g = np.concatenate([baixo(.4), alto(1.5), alto(3) * .2]); s = []
        for i in range(0, len(g), 320):
            r = c.alimentar(g[i:i + 320]); s.append(r)
            if i == 320 * 70: c.nivel = c.altura(16000)
        f = [x for x in s if x is not None and not isinstance(x, str)]; self.assertEqual(len(f), 1); self.assertLess(len(f[0]) / 16000, 2.8); self.assertIsNone(c.nivel); c.buf, c.n = alto(3), 90; c.ficar(16000); self.assertEqual((len(c.buf), c.n), (16000, 50)); self.assertEqual(len(c.fechar(4000)), 12000); self.assertEqual((c.n, len(c.buf)), (0, 0))


class OuvidoNovo(unittest.TestCase):
    def ouvir(self, texto="abre o maps", calado=lambda: False, segundos=(.4, 1.6, .7), **k):
        g = np.concatenate([baixo(s) if i % 2 == 0 else alto(s) for i, s in enumerate(segundos)]); fila = [g[i:i + 320] for i in range(0, len(g), 320)]

        class Fonte:
            def iniciar(s): s.t = time.perf_counter()
            def encerrar(s): pass
            def ler(s): s.t += .02; time.sleep(max(0, s.t - time.perf_counter())); return fila.pop(0) if fila else np.zeros(320, np.float32)
        antes = ouvidos.Fala.carregar, ouvidos.Fala.escrever; ouvidos.Fala.carregar, ouvidos.Fala.escrever = lambda: None, lambda pcm: texto; ditos, barrados = [], []
        o = ouvidos.Ouvido(Fonte(), ao_ouvir=lambda x, fim: ditos.append((x, fim)), ao_barrar=barrados.append, calado=calado, **k); o.iniciar()
        try:
            while fila: time.sleep(.01)
            time.sleep(.5); return [x for x, _ in o.falas()], ditos, barrados
        finally: o.fechar(); ouvidos.Fala.carregar, ouvidos.Fala.escrever = antes

    def test_a_voz_de_outra_pessoa_nao_vira_pedido_nem_aparece(self):
        vistas = []; f, ditos, b = self.ouvir(outra=lambda pcm, estrito=False: vistas.append(len(pcm)) or True); self.assertEqual((f, b), ([], ["outra voz"])); self.assertFalse([x for x, fim in ditos if fim]); self.assertGreaterEqual(len(vistas), 2)
        f, ditos, b = self.ouvir(outra=lambda pcm, estrito=False: False); self.assertEqual((f, b), (["abre o maps"], []))

    def test_mandar_parar_vale_de_qualquer_voz_e_em_qualquer_lingua(self):
        self.assertEqual(self.ouvir("para", outra=lambda pcm, estrito=False: True)[0], ["para"]); self.assertEqual(self.ouvir("Stop.", vale=lambda x: False)[0], ["Stop."])
        f, ditos, _ = self.ouvir("Para, apaga tudo", outra=lambda pcm, estrito=False: True); self.assertEqual(f, ["Para."], "de voz estranha, só o «para» vale"); self.assertFalse([x for x, _ in ditos if "apaga" in x and _]); self.assertEqual(self.ouvir("Para, abre o maps")[0], ["Para, abre o maps"])

    def test_com_uma_pergunta_na_tela_a_conferencia_e_dura(self):
        for dura in (True, False): vistas = []; self.ouvir("pode", outra=lambda pcm, estrito=False: vistas.append(estrito), decisivo=lambda: dura); self.assertEqual(set(vistas), {dura})

    def test_conferencia_que_demora_nao_segura_a_frase(self):
        t0 = time.perf_counter(); f, _, _ = self.ouvir(outra=lambda pcm, estrito=False: time.sleep(2) or True); self.assertEqual(f, ["abre o maps"]); self.assertLess(time.perf_counter() - t0, 4.5)

    def test_a_dica_nao_salva_o_que_nao_e_portugues(self):
        antes = ouvidos.Fala.comando; ouvidos.Fala.comando = lambda f: (None, "Desfaz.")
        try:
            self.assertEqual(self.ouvir("Fish your label", conhecidos=lambda x: ["Desfaz."], vale=idioma.portugues)[0], ["Fish your label (pelo som, lembra «Desfaz.»)"]); self.assertEqual(self.ouvir("Thank you", vale=idioma.portugues)[0], [])
            f, _, b = self.ouvir("Yeah.", conhecidos=lambda x: ["Desfaz."], vale=idioma.portugues); self.assertEqual((f, b), ([], ["língua"])); self.assertIn("lembra «Desfaz.»", self.ouvir("Desfais", conhecidos=lambda x: ["Desfaz."], vale=idioma.portugues)[0][0])
        finally: ouvidos.Fala.comando = antes

    def test_ditando_no_transcript_ele_nao_ouve(self):
        f, ditos, _ = self.ouvir(calado=lambda: True); self.assertEqual((f, ditos), ([], [])); t0 = time.perf_counter(); f, _, _ = self.ouvir(calado=lambda: time.perf_counter() - t0 < 1, segundos=(.4, .6, 1, .8, .7)); self.assertEqual(len(f), 1, "o que veio depois do ditado ele ouve")


class Lingua(unittest.TestCase):
    def test_o_que_o_barulho_vira(self):
        for f in ("That's it.", "It's okay", "I don't know", "Uh uh.", "Hmm", "You're welcome", "Yeah, that’s right"): self.assertFalse(idioma.portugues(f), f)
        for f in ("role", "role para baixo", "um", "é", "opa", "copo d'água"): self.assertTrue(idioma.portugues(f), f)


    def test_conversa_em_ingles_ao_fundo(self):
        for f in ("But this is ten times faster. You saw so", "Hey can you look at that second tab", "A little bit of green on the stem. Good.", "Try to listen to ChatGPT"): self.assertFalse(idioma.portugues(f), f)
        for f in ("clica em Sign in with Google", "escreve thank you very much", "abre google maps", "cria nova campanha Meta Ads", "procura the new york times"): self.assertTrue(idioma.portugues(f), f)

    def test_nenhum_comando_dela_e_barrado(self):
        """Frases em português que a revisão de 15/12/2026 juntou."""
        fr = [l for l in (Path(__file__).parent / "frases_dela.txt").read_text(encoding="utf-8").splitlines() if l]; self.assertGreater(len(fr), 440); self.assertEqual([f for f in fr if not idioma.portugues(f)], [])


class Nome(unittest.TestCase):
    def test_ativar(self):
        for f in ("Rasante, ativar.", "Hazante ativa", "Razante, ative por favor", "Ras ante ativar", "Ei, Rasante, ativar", "Há zante, ativar", "Rasante, acorda", "rasante abrir", "Rasanti ativo", "Rasantes, ativar"): self.assertEqual(t.mandou_ativar(f), "", f)
        self.assertEqual(t.mandou_ativar("Rasante, ativar, abre o Maps e procura padaria"), "abre o Maps e procura padaria")
        for f in ("pois é, e aí ela falou que ia. Rasante, ativar. Então tá", "Muito caro, razante ativa", "Rasante, ativar"): self.assertTrue(t.chamou_no_meio(f), f)
        for f in ("vamos ativar o rasante amanhã", "o voo foi rasante e ativo", "bastante gente ativa", "", "Rasante, abre o Maps"): self.assertFalse(t.chamou_no_meio(f), f)
        for f in ("bastante ativo", "elegante, ativar", "Restante ativar", "ativar", "Rasante", "Rasante, abre o Maps", "o voo foi rasante e ativo", "vamos ativar o rasante", "", "passando, ativa"): self.assertIsNone(t.mandou_ativar(f), f)

    def test_sair_e_parar_sao_coisas_diferentes(self):
        for f in ("Rasante, parar", "Hazante para", "Rasante, pode parar", "Razante, sair por favor", "Rasante desligar", "Rasante, tchau"): self.assertTrue(t.mandou_sair(f), f)
        for f in ("para", "parar", "Rasante para de clicar", "rasante fecha a aba", "Rasante", "para, Rasante", "Rasante, para o Marcelo", "sair"): self.assertFalse(t.mandou_sair(f), f)
        self.assertEqual(t.parada(t.com_nome("Hazante, para")), "")

    def test_o_nome_sai_escrito_certo(self):
        self.assertEqual(t.com_nome("Hazante, parar"), "Rasante, parar"); self.assertEqual(t.com_nome("Razante."), "Rasante."); self.assertEqual(t.com_nome("Abre o Maps, por favor"), "Abre o Maps, por favor")


class Chamado(unittest.TestCase):
    def test_entender(self):
        e = lambda texto, falou=1.2, som=None: ch.entender(b"", falou, lambda p: texto, lambda f: (som, None)); self.assertEqual(e("Hazante, ativar"), ""); self.assertIsNone(e("Hazante, ativar", .2)); self.assertIsNone(e("Rasante, ativar", 9)); self.assertIsNone(e("bom dia"))
        self.assertEqual(e("Rasgam te ativa", som="Rasante, ativar."), ""); self.assertIsNone(e("Rasgam te ativa")); self.assertIsNone(e("vou ali comprar pão", som="Rasante, ativar.")); self.assertIsNone(ch.entender(b"", 9, lambda p: self.fail("conversa comprida não se transcreve")))

    def test_com_pausa_entre_o_nome_e_o_ativar(self):
        """0,35 s de pausa já partiam a frase em duas, e nenhuma servia (17/12/2026)."""
        ditos = lambda *l: (lambda p, l=list(l): l.pop(0) if l else ""); antes = ch.Fala.comando; ch.Fala.comando = lambda f: (None, None); self.addCleanup(setattr, ch.Fala, "comando", antes)
        g = lambda pausa: [baixo(.4), alto(.6), baixo(pausa), alto(.6), baixo(.8)]; self.assertEqual(self.escutar(ditos("Rasante.", "", "Rasante, ativar."), som=g(.6))[0], [""]); self.assertEqual(self.escutar(ditos("Rasante.", "", "Rasante, ativar."), espera=1.2, som=g(4))[0], [], "quatro segundos depois já é outra conversa"); self.assertEqual(self.escutar(ditos("Bom dia.", "", "Rasante, ativar."), espera=1, som=g(.6))[0], [], "só junta com o nome")

    def test_no_meio_de_uma_conversa_que_nao_para(self):
        """Uso real, 16/12/2026, 23h29: o nome dito no meio de uma frase de 9 s."""
        def vai(de, ate, texto="Rasante, ativar.", espera=2.5, **k):
            feito = [0]; escreveu = []; d = types.SimpleNamespace(recorte=lambda p: p, ensinar=lambda p: None); fonte = lambda: feito[0] * .02
            def ler(): feito[0] += 1; time.sleep(.0005); return alto(.02) if feito[0] > 20 else baixo(.02)
            d.nota = lambda p: .5 if min(fonte(), ate) - max(fonte() - 1.6, de) > .7 else .05
            f = types.SimpleNamespace(iniciar=lambda: None, encerrar=lambda: None, ler=ler); chamou, antes = [], ch.Fala.escrever; ch.Fala.escrever = lambda p: escreveu.append((fonte(), len(p) / 16000)) or texto; c = ch.Chamado(f, lambda p: chamou.append((p, fonte())), dono=d, largado=lambda: 0, **k)
            try: c.iniciar(); c.acabou.wait(espera); c.parar(); return chamou, escreveu
            finally: ch.Fala.escrever = antes
        (c,), e = vai(6, 7.6); self.assertEqual(c[0], ""); self.assertTrue(7 < c[1] < 10, c); self.assertLess(e[0][1], 4.1); self.assertEqual(vai(0, 0), ([], []), "a conversa dos outros nem se transcreve"); self.assertEqual(vai(6, 7.6, "vamos ver o jogo")[0], []); self.assertEqual(vai(6, 7.6, calado=lambda: True)[0], [], "ditado no Transcript")
        c, e = vai(0, 4, espera=4); self.assertTrue(c and c[0][1] > 4, "a frase que é só dela espera ela acabar, para trazer o pedido inteiro")

    def escutar(self, texto="Rasante, ativar", espera=3.0, vezes=1, som=None, **k):
        g = np.concatenate(som or [baixo(.4)] + [alto(1), baixo(.8)] * vezes); fila = [g[i:i + 320] for i in range(0, len(g), 320)]; fonte = types.SimpleNamespace(iniciar=lambda: None, fechou=0, ler=lambda: (time.sleep(.001), fila.pop(0) if fila else baixo(.02))[1]); fonte.encerrar = lambda: setattr(fonte, "fechou", 1)
        chamou = []; antes = ch.Fala.escrever; ch.Fala.escrever = texto if callable(texto) else lambda p: texto; c = ch.Chamado(fonte, chamou.append, largado=k.pop("largado", lambda: 0), **k)
        try: c.iniciar(); c.acabou.wait(espera); fim = c.acabou.is_set(); c.parar(); return chamou, fim, fonte.fechou
        finally: ch.Fala.escrever = antes

    def test_chama_uma_vez_e_solta_o_microfone(self):
        self.assertEqual(self.escutar(), ([""], True, 1)); self.assertEqual(self.escutar("Rasante, ativar, abre o Maps")[0], ["abre o Maps"]); self.assertEqual(self.escutar("bom dia", .8), ([], False, 1))

    def test_so_a_voz_dela_chama_e_ditado_nao(self):
        barrou, ensinou = [], []; d = lambda n: types.SimpleNamespace(nota=lambda p: n, ensinar=lambda p: ensinou.append(n), recorte=lambda p: p); self.assertEqual(self.escutar(espera=.8, dono=d(.05), ao_barrar=barrou.append)[0], []); self.assertEqual((barrou, ensinou), (["chamado"], []))
        self.assertEqual(self.escutar(dono=d(.2))[0], [""], "microfone novo derruba a nota: para abrir a janela basta não ser claramente de outra pessoa"); self.assertEqual(ensinou, [.2], "e aprende a voz dela nele"); self.assertEqual(self.escutar(dono=d(.05), vezes=2)[0], [""], "insistiu: abre"); self.assertEqual(self.escutar(dono=d(None))[0], [""]); self.assertEqual(self.escutar(espera=.8, calado=lambda: True)[0], [])
        vez = []; ate = lambda n: lambda: vez.append(1) or len(vez) <= n      # pergunta a cada 0,1 s: a frase vai de 0,4 a 1,4 s
        self.assertEqual(self.escutar(calado=ate(3))[0], [""], "o ditado acabou antes: o chamado vale"); vez.clear(); self.assertEqual(self.escutar(espera=.8, calado=ate(9))[0], [], "o ditado acabou no meio da frase: era ditado")

    def test_computador_largado_para_de_escutar(self):
        self.assertEqual(self.escutar("bom dia", largado=lambda: 700, dorme=lambda: 600), ([], True, 1)); self.assertEqual(self.escutar("bom dia", .8, largado=lambda: 700, dorme=lambda: 14400), ([], False, 1)); self.assertIn(ch.quanto_esperar(), (600, 14400))


class Convivio(unittest.TestCase):
    def test_o_mesmo_nome_nos_dois_programas(self):
        de_la = next((x for x in (Path("E:/Projetos/ditado-local/ditado/aviso_gravando.py"),) if x.exists()), None); self.assertEqual(convivio.AVISO, "Local\\GaldurTranscript.gravando")
        if de_la: self.assertIn('NOME = r"' + convivio.AVISO + '"', de_la.read_text(encoding="utf-8"))

    def test_o_aviso_do_transcript(self):
        n = f"Local\\prova.{os.getpid()}"; self.assertFalse(convivio.ditando(n)); k = ctypes.WinDLL("kernel32"); k.CreateEventW.restype = ctypes.c_void_p; k.SetEvent.argtypes = k.ResetEvent.argtypes = k.CloseHandle.argtypes = (ctypes.c_void_p,); h = k.CreateEventW(None, True, False, n)
        self.assertFalse(convivio.ditando(n)); k.SetEvent(h); self.assertTrue(convivio.ditando(n)); self.assertTrue(convivio.ditando(n), "olhar não apaga"); k.ResetEvent(h); self.assertFalse(convivio.ditando(n)); k.CloseHandle(h)


class Caderno(unittest.TestCase):
    def test_diario(self):
        with tempfile.TemporaryDirectory() as p:
            h = [1765800000.0]; d = cd.Diario(os.path.join(p, "d"), lambda: h[0]); d.disse("abre o maps"); d.marcar(ms=420); d.fez("abri maps"); d.disse("minha senha é batata 123"); d.fez("digitei «batata 123»"); d.fez("apertei Enter"); d.fechar(); d.fechar(); dia = time.strftime("%Y-%m-%d", time.localtime(h[0])); l = d.do_dia(dia)
            self.assertEqual([(x["disse"], x["fez"]) for x in l], [("abre o maps", ["abri maps"]), ("minha senha •••", ["digitei um texto", "apertei Enter"])]); self.assertEqual(l[0]["ms"], 420); self.assertNotIn("batata", open(os.path.join(p, "d", dia + ".jsonl"), encoding="utf-8").read())
            d.barrou("língua"); d.barrou("língua"); d.barrou("outra voz"); self.assertEqual(json.load(open(os.path.join(p, "d", "barrados.json"), encoding="utf-8")), {dia: {"língua": 2, "outra voz": 1}})
            h[0] += 13 * 86400; cd.Diario(d.pasta, lambda: h[0]); self.assertTrue(d.do_dia(dia)); h[0] += 2 * 86400; cd.Diario(d.pasta, lambda: h[0]); self.assertEqual(d.do_dia(dia), []); self.assertEqual(json.load(open(os.path.join(p, "d", "barrados.json"), encoding="utf-8")), {})
        for x, fora in (("meu cpf é 123.456.789-00", "123"), ("manda para fulano@exemplo.com", "fulano"), ("o cartão é 4111 1111 1111 1111", "4111"), ("o número é 99876", "99876")): self.assertNotIn(fora, cd.sem_segredo(x), x)
        self.assertEqual(cd.sem_segredo("abre a aba 3 às 10"), "abre a aba 3 às 10")
        d = cd.Diario(""); d.disse("x"); d.fez("y"); d.barrou("z"); d.fechar()

    def test_contagem_estragada_recomeca(self):
        with tempfile.TemporaryDirectory() as p:
            f = Path(p) / "resumo.json"; f.write_text('{"2026-01-01": {"n": 5', encoding="utf-8"); d = cd.Diario(p); d.disse("abre o maps"); d.fez("abri"); d.fechar()
            self.assertEqual(sum(x["n"] for x in json.loads(f.read_text(encoding="utf-8")).values()), 1); self.assertTrue((Path(p) / "resumo.estragado").exists()); (l,) = d.do_dia(next(iter(json.loads(f.read_text(encoding="utf-8"))))); self.assertEqual((len(l["t"]), len(l["fez"])), (1, 1))      # cada passo com o seu tempo

    def test_habitos(self):
        with tempfile.TemporaryDirectory() as p:
            f = os.path.join(p, "h.json"); h = cd.Habitos(f); h.aprender("vai nos cadastros", "painel", "Cadastros"); self.assertIsNone(h.lembrar("vai nos cadastros", "painel"), "uma vez pode ser acaso"); h.aprender("Vai nos cadastros!", "painel", "Cadastros"); self.assertEqual(cd.Habitos(f).lembrar("vai nos cadastros", "painel"), "Cadastros")
            self.assertIsNone(h.lembrar("vai nos cadastros", "outro site")); self.assertIsNone(h._chave("entra com a senha batata doce", "x")); self.assertIsNone(h._chave("manda para ana@x.com agora mesmo", "x")); h.aprender("vai nos cadastros", "painel", "Clientes"); self.assertIsNone(h.lembrar("vai nos cadastros", "painel"), "mudou: começa de novo"); h.esquecer("vai nos cadastros", "painel"); self.assertEqual(cd.Habitos(f).botoes, {}); h.aprender("vai nos cadastros", "painel", "B"); h.titulo("admin", "x"); h.apagar(); g = cd.Habitos(f); self.assertEqual((h.botoes, h.titulos, g.botoes, g.titulos), ({}, {}, {}, {}))
            for x in ("clica na primeira padaria", "abre esse aqui", "clica no último", "abre o de hoje", "clica", "abre o segundo"): [h.aprender(x, "painel", "B") for _ in (1, 2)]; self.assertIsNone(h.lembrar(x, "painel"), x)
            h.titulo("admin", "painel galdur"); h.titulo("admin", "painel galdur"); self.assertEqual(cd.Habitos(f).titulos, {"admin": ["painel galdur"]}); [h.titulo("admin", str(i)) for i in range(9)]; self.assertEqual(len(h.titulos["admin"]), 4)


class Lente(unittest.TestCase):
    AREA = (0, 0, 64, 40); BOA = Image.new("RGB", (64, 40), "blue")

    def lente(self, *fotos, abre=True, demora=0):
        s, l = self, list(fotos); vida = s.vida = []           # cada lente escreve na sua lista

        class V:
            def __init__(v):
                vida.append("abriu")
                if not abre: raise OSError
            def atender(v): pass
            def foto(v, area, fora): time.sleep(demora); x = l.pop(0) if l else None; vida.append(fora); return x
            def fechar(v): vida.append("fechou")
        return ln.Lente(V)

    def test_uma_foto_ruim_nao_mata_a_lente(self):
        x = self.lente(None, self.BOA, None, None, self.BOA, None, None, None, self.BOA); v = [x.foto(self.AREA, [4]) is not None for _ in range(8)]; self.assertEqual(v, [False, True, False, False, True, False, False, False]); self.assertTrue(x.morta); self.assertIsNone(x.foto(self.AREA, [4])); self.assertEqual(self.vida.count("abriu"), 1); x.fechar()

    def test_lenta_demais_devolve_nada_e_segue(self):
        x = self.lente(self.BOA, self.BOA, demora=.15); self.assertIsNone(x.foto(self.AREA, [4], espera=.05)); self.assertFalse(x.morta); self.assertIsNotNone(x.foto(self.AREA, [4])); x.fechar()

    def test_preta_nao_serve_mas_nao_e_defeito(self):
        x = self.lente(*[Image.new("RGB", (64, 40))] * 5, self.BOA); self.assertEqual([x.foto(self.AREA, [4]) for _ in range(5)], [None] * 5); self.assertFalse(x.morta); self.assertIsNotNone(x.foto(self.AREA, [4])); x.fechar()

    def test_fechar_solta_quem_espera_e_desmonta(self):
        x = self.lente(self.BOA, self.BOA, demora=.2); r = []; th = threading.Thread(target=lambda: r.append(x.foto(self.AREA, [4]))); th.start(); time.sleep(.05); x.fechar(); th.join(1); self.assertEqual(r, [None]); self.assertFalse(x.morta, "fechar não é defeito"); x.linha.join(1); self.assertEqual(self.vida[-1], "fechou"); self.assertIsNone(x.foto(self.AREA, [4]))

    def test_mudou_o_tamanho_da_tela_troca_o_vidro(self):
        g = Image.new("RGB", (80, 50), "red"); x = self.lente(self.BOA, self.BOA, g, self.BOA); [x.foto(a, [4]) for a in (self.AREA, (64, 0, 128, 40), (0, 0, 80, 50), self.AREA)]; x.fechar(); x.linha.join(1); self.assertEqual(self.vida, ["abriu", [4], [4], "fechou", "abriu", [4], "fechou", "abriu", [4], "fechou"])

    def test_uma_lente_por_vez(self):
        a = self.lente(self.BOA); a.foto(self.AREA, [4]); v = self.vida; b = self.lente(self.BOA); r = []; th = threading.Thread(target=lambda: r.append(b.foto(self.AREA, [4]))); th.start(); time.sleep(.2); self.assertEqual(self.vida, [], "espera a primeira acabar"); a.fechar(); th.join(2); self.assertIsNotNone(r[0]); self.assertEqual(v[-1], "fechou"); b.fechar(); b.linha.join(1)

    def test_vidro_que_nao_abre(self):
        x = self.lente(abre=False); t0 = time.perf_counter(); self.assertIsNone(x.foto(self.AREA, [4])); x.linha.join(1); self.assertTrue(x.morta); self.assertLess(time.perf_counter() - t0, 1)


class Dll:
    """user32 e Magnification de mentira. `falha` = a chamada que o Windows recusa."""
    def __init__(s, falha="", tam=None): s.falha, s.tam, s.log, s.mudo = falha, tam, [], False

    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)

        def f(*a):
            s.log.append((n, a))
            if n == "MagSetImageScalingCallback": s.cb = a[1]
            if n == "MagSetWindowFilterList": s.fora = (a[1], [a[3][i] for i in range(a[2])])
            if n == "MagSetWindowSource" and s.falha != n and not s.mudo:
                r = a[1]; l, h = s.tam or (r.right - r.left, r.bottom - r.top); b = ctypes.create_string_buffer(b"\xff\x00\x00\xff" * (l * h)); c = ln._Cabecalho(l, h, (ctypes.c_byte * 16)(), l * 4, 0, len(b)); s.cb(1, ctypes.addressof(b), c, None, c, ln.w.RECT(), ln.w.RECT(), None)
            return 0 if s.falha == n else 7
        f.argtypes = None; s.__dict__[n] = f; return f


class Vidro(unittest.TestCase):
    def test_foto_sem_a_nossa_janela(self):
        d = Dll(); v = ln.Vidro((d, d)); im = v.foto((-100, 20, -36, 60), [4242]); self.assertEqual((im.size, im.getpixel((3, 3))), ((64, 40), (0, 0, 255))); self.assertEqual(d.fora, (0, [4242]), "0 = deixa de fora"); self.assertEqual([a[1].left for n, a in d.log if n == "MagSetWindowSource"], [-100]); v.fechar(); self.assertEqual([n for n, _ in d.log][-2:], ["DestroyWindow", "MagUninitialize"])

    def test_se_o_windows_recusa_nao_ha_foto(self):
        for falha in ("MagSetWindowFilterList", "MagSetWindowSource", "IsWindow"): d = Dll(falha); v = ln.Vidro((d, d)); self.assertIsNone(v.foto((0, 0, 64, 40), [4])); v.fechar()
        d = Dll(); v = ln.Vidro((d, d)); self.assertIsNotNone(v.foto((0, 0, 64, 40), [4])); d.falha = "MagSetWindowSource"; self.assertIsNone(v.foto((0, 0, 64, 40), [4]), "a foto velha não serve"); d.falha, d.mudo = "", True; self.assertIsNone(v.foto((0, 0, 64, 40), [4]), "o Windows disse que sim e não mandou foto nova"); d = Dll(tam=(32, 20)); self.assertIsNone(ln.Vidro((d, d)).foto((0, 0, 64, 40), [4]))

    def test_o_que_abriu_pela_metade_e_desmontado(self):
        for falha, fim in (("MagInitialize", []), ("CreateWindowExW", ["MagUninitialize"]), ("MagSetImageScalingCallback", ["DestroyWindow", "MagUninitialize"])):
            d = Dll(falha); self.assertRaises(OSError, ln.Vidro, (d, d)); self.assertEqual([n for n, _ in d.log if n in ("DestroyWindow", "MagUninitialize")], fim, falha)


if __name__ == "__main__":
    unittest.main()
