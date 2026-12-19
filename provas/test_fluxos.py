"""Os fluxos executados de verdade pelo motor, com a tela, o ouvido e a IA de mentira: a ordem, o que uma etapa passa à outra, os caminhos sim e não, a etapa que falha e o parar.   .venv/Scripts/python -X utf8 provas/test_fluxos.py"""
import os, sys, tempfile, threading, time, types, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_motor as tm
from rasante import fluxos as fx, reflexos
from pathlib import Path

N = lambda i, tipo, x=0, y=0, **k: {"id": i, "tipo": tipo, "x": x, "y": y, **k}
L = lambda de, para, saida="": {"de": de, "para": para, "saida": saida}


class Ordem(unittest.TestCase):
    def test_quem_vem_antes_primeiro(self):
        f = {"nos": [N("c", "falar", 400), N("a", "mandar"), N("b2", "abrir", 200, 90), N("b1", "abrir", 200, 0)], "ligas": [L("a", "b1"), L("a", "b2"), L("b1", "c"), L("b2", "c"), L("b2", "sumiu")]}; self.assertEqual([n["id"] for n in fx.ordem(f)[0]], ["a", "b1", "b2", "c"])
        f["ligas"].append(L("c", "b1")); self.assertRaises(fx.Falhou, fx.ordem, f)

    def test_endereco(self):
        for t, e in (("admin.x.com.br/a?b=1", "https://admin.x.com.br/a?b=1"), ("http://x.com", "http://x.com"), ("Gmail", None), ("bloco de notas", None), ("", None), ("3.5", None)): self.assertEqual(fx.endereco(t), e, t)


class Fluxos(unittest.TestCase):
    setUp, tearDown, _ler, manda, ate = tm.Motor.setUp, tm.Motor.tearDown, tm.Motor._ler, tm.Motor.manda, tm.Motor.ate

    def roda(self, nos, ligas, config=None, abre=True, s=12, nome="Teste"):
        """Manda o fluxo e, como a casca, abre o Rasante quando ele pede."""
        self.manda(tipo="config", modelo="claude-sonnet-5-5", velocidade=1, instrucoes="", dormir_min=5, **(config or {})); n = len(self.vistos); self.manda(tipo="fluxo", corrida=7, fluxo={"id": "f1", "nome": nome, "nos": nos, "ligas": ligas})
        if abre: self.ate(lambda v: v == {"tipo": "abrir"}); self.manda(tipo="abrir")
        self.de = n; return lambda: self.ate(lambda v: v["tipo"] == "fluxo" and "fim" in v, s)

    def passos(self): return [(v["no"], v["estado"]) for v in self.vistos if v["tipo"] == "fluxo" and "no" in v]

    def test_abre_le_e_resume_com_o_que_leu(self):
        vi = []; tm.Ia.roteiro = [[{"acao": "escrever", "texto": "RESUMO: subiu 3%"}, {"acao": "pronto", "diz": ""}]]; d0 = tm.Ia.decidir; self.addCleanup(setattr, tm.Ia, "decidir", d0); tm.Ia.decidir = lambda s, foto, texto, **k: (vi.append(texto), d0(s, foto, texto, **k))[1]; tm.Tela.texto = lambda s: "O dólar subiu 3% hoje. " * 12; tm.Tela.copiar = lambda s, t: setattr(tm.Tela, "copiado", t); self.addCleanup(lambda: (delattr(tm.Tela, "texto"), delattr(tm.Tela, "copiar")))
        fim = self.roda([N("g", "mandar"), N("1", "ler", 200, o_que="valor.globo.com"), N("2", "pedir", 400, texto="resume em uma linha", usar=True), N("3", "copiar", 600), N("4", "mostrar", 800, texto="Hoje: {resultado}")], [L("g", "1"), L("1", "2"), L("2", "3"), L("3", "4")])(); self.assertEqual((fim["fim"], fim["texto"], fim["corrida"]), ("feito", "Hoje: RESUMO: subiu 3%", 7)); self.assertEqual(self.abertos, ["https://valor.globo.com"])
        self.assertEqual(self.passos(), [(i, e) for i in "1234" for e in ("fazendo", "feito")]); self.assertIn("<material>", vi[0]); self.assertIn("[valor.globo.com]", vi[0]); self.assertIn("dólar subiu", vi[0]); self.assertIn("resume em uma linha", vi[0]); self.assertEqual(tm.Tela.copiado, "RESUMO: subiu 3%"); self.assertTrue(any(v["tipo"] == "estado" and v.get("texto") == "Lendo (1 de 4)" for v in self.vistos)); self.assertTrue(any(v["tipo"] == "escrever" and v["texto"] == "Hoje: RESUMO: subiu 3%" for v in self.vistos))

    def test_pergunta_escolhe_o_caminho(self):
        nos = [N("g", "mandar"), N("p", "perguntar", 200, texto="Abro o YouTube?"), N("s", "abrir", 400, 0, o_que="youtube"), N("n", "abrir", 400, 100, o_que="gmail"), N("z", "esperar", 600, segundos=0)]; ligas = [L("g", "p"), L("p", "s", "sim"), L("p", "n", "nao"), L("s", "z"), L("n", "z")]
        fim = self.roda(nos, ligas); self.ate(lambda v: v["tipo"] == "perguntar" and v["texto"] == "Abro o YouTube?"); tm.Ouvido.ultimo.f.put("não, hoje não"); self.assertEqual(fim()["fim"], "feito"); self.assertEqual(self.abertos, [reflexos.SITES["gmail"]]); self.assertEqual([p for p in self.passos() if p[1] in ("feito", "pulou")], [("p", "feito"), ("s", "pulou"), ("n", "feito"), ("z", "feito")]); self.assertEqual(tm.Ia.ultima.pedidos, 0)
        self.vistos.clear(); self.abertos.clear(); fim = self.roda(nos, ligas, abre=False); self.ate(lambda v: v["tipo"] == "perguntar"); self.manda(tipo="acao", acao="pode"); fim(); self.assertEqual(self.abertos, [reflexos.SITES["youtube"]], "o botão Pode vale como sim")

    def test_a_pergunta_espera_a_caixa_fechar(self):
        """A pergunta tirava a caixa dela no meio da palavra, e o pedido que ela digitava virava a resposta."""
        self.manda(tipo="teclado", ligado=True); fim = self.roda([N("g", "mandar"), N("p", "perguntar", 200, texto="Abro o YouTube?"), N("s", "abrir", 400, 0, o_que="youtube")], [L("g", "p"), L("p", "s", "sim")]); self.ate(lambda v: v["tipo"] == "estado" and v["estado"] == "ouvindo"); time.sleep(1.2)
        self.assertEqual([v for v in self.vistos if v["tipo"] == "perguntar"], []); self.manda(tipo="teclado", ligado=False); self.ate(lambda v: v["tipo"] == "perguntar"); self.manda(tipo="acao", acao="pode"); self.assertEqual((fim()["fim"], self.abertos), ("feito", [reflexos.SITES["youtube"]]))

    def test_ia_que_escreve_e_nao_diz_pronto(self):
        tm.Ia.roteiro = [[{"acao": "escrever", "texto": "14"}], [{"acao": "ouvir"}]]; fim = self.roda([N("g", "mandar"), N("1", "pedir", 100, texto="quantas janelas faltam"), N("2", "mostrar", 200, texto="Faltam {resultado}")], [L("g", "1"), L("1", "2")], s=6)(); self.assertEqual((fim["fim"], fim["texto"]), ("feito", "Faltam 14")); self.assertEqual(tm.Ia.ultima.pedidos, 1, "não pergunta de novo o que já tem resposta")

    def test_condicao_no_resultado(self):
        tm.Ia.roteiro = [[{"acao": "pronto", "diz": "Há 2 contas vencidas na lista."}]]; fim = self.roda([N("g", "mandar"), N("1", "pedir", 100, texto="vê as contas"), N("2", "se", 200, tem="atrasada, vencidas"), N("s", "abrir", 300, 0, o_que="drive"), N("n", "abrir", 300, 90, o_que="agenda")], [L("g", "1"), L("1", "2"), L("2", "s", "sim"), L("2", "n", "nao")])(); self.assertEqual(fim["fim"], "feito"); self.assertEqual(self.abertos, [reflexos.SITES["drive"]]); self.assertIn(("2", "feito"), self.passos()); self.assertTrue(any(v.get("no") == "2" and v.get("texto") == "Sim" for v in self.vistos))

    def test_etapa_que_falha_diz_onde_e_para_ali(self):
        tm.Tela.texto = lambda s: ""; self.addCleanup(lambda: delattr(tm.Tela, "texto")); velho = fx.Corrida.CARREGA; fx.Corrida.CARREGA = 1; self.addCleanup(setattr, fx.Corrida, "CARREGA", velho); fim = self.roda([N("g", "mandar"), N("1", "ler", 100, o_que="x.com"), N("2", "abrir", 200, o_que="youtube")], [L("g", "1"), L("1", "2")])(); self.assertEqual(fim["fim"], "falhou"); self.assertIn("não consegui ler", fim["texto"]); self.assertEqual(self.passos(), [("1", "fazendo"), ("1", "falhou")]); self.assertNotIn(reflexos.SITES["youtube"], self.abertos); self.ate(lambda v: v["tipo"] == "responder" and "O fluxo «Teste» parou" in v["texto"])

    def test_a_ia_caiu(self):
        def cai(*a, **k): raise RuntimeError("sem rede")
        d0 = tm.Ia.decidir; self.addCleanup(setattr, tm.Ia, "decidir", d0); tm.Ia.decidir = cai; fim = self.roda([N("1", "pedir", texto="resume")], [])(); self.assertEqual((fim["fim"], fim["texto"]), ("falhou", "a inteligência não respondeu"))

    def test_ela_pega_o_mouse_no_meio_da_etapa(self):
        vez = []; velho = tm.Tela.abrir_na_frente; self.addCleanup(setattr, tm.Tela, "abrir_na_frente", velho)

        def abre(s, f, site=False):
            vez.append(1)
            if len(vez) == 1: s.mexeu = time.perf_counter(); raise tm.Pausa("pegou o mouse")
            f()
        tm.Tela.abrir_na_frente = abre; fim = self.roda([N("g", "mandar"), N("1", "abrir", 100, o_que="x.com")], [L("g", "1")])(); self.assertEqual((fim["fim"], len(vez), self.abertos), ("feito", 2, ["https://x.com"]), "espera ela largar e continua"); self.assertTrue(any(v.get("estado") == "pausado" for v in self.vistos))

    def test_parar_no_meio(self):
        fim = self.roda([N("g", "mandar"), N("1", "esperar", 100, segundos=60), N("2", "abrir", 200, o_que="youtube")], [L("g", "1"), L("1", "2")], abre=False); self.ate(lambda v: v.get("no") == "1"); self.manda(tipo="fluxo", corrida=8, fluxo={"id": "f2", "nos": [N("1", "esperar")]}); self.ate(lambda v: v.get("fim") == "ocupado" and v["corrida"] == 8); self.manda(tipo="parar-fluxo"); self.ate(lambda v: v["tipo"] == "fluxo" and v.get("fim") == "parado"); self.assertEqual((self.abertos, self.m.corrida), ([], None))

    def test_fechar_o_rasante_para_o_fluxo(self):
        fim = self.roda([N("g", "mandar"), N("0", "abrir", 50, o_que="gmail"), N("1", "esperar", 100, segundos=60)], [L("g", "0"), L("0", "1")]); self.ate(lambda v: v.get("no") == "1"); self.manda(tipo="fechar"); self.assertEqual(fim()["fim"], "parado")

    def test_nome_do_fluxo_falado(self):
        self.manda(tipo="config", modelo="x", velocidade=1, instrucoes="", dormir_min=5, fluxos=[{"id": "f9", "frase": "Resumo da manhã"}], rotinas="obra = abre o youtube"); self.manda(tipo="abrir"); self.ate(lambda v: v == {"tipo": "estado", "estado": "ouvindo"}); f = tm.Ouvido.ultimo.f.put; f("Rasante, resumo da manhã."); self.assertEqual(self.ate(lambda v: v["tipo"] == "quer-fluxo")["id"], "f9"); self.assertEqual(tm.Ia.ultima.pedidos, 0); f("Obra."); fim = time.time() + 4
        while not self.abertos and time.time() < fim: time.sleep(.02)
        self.assertEqual(self.abertos, [reflexos.SITES["youtube"]], "a rotina continua valendo"); f("me mostra o resumo da manhã de ontem"); self.ate(lambda v: v["tipo"] == "responder"); self.assertEqual(sum(v["tipo"] == "quer-fluxo" for v in self.vistos), 1, "frase parecida é pedido, não é o nome")

    def test_guardar_falar_e_fluxo_dentro_do_outro(self):
        casa = tempfile.mkdtemp(); os.makedirs(os.path.join(casa, "Documents")); h = Path.home; self.addCleanup(setattr, Path, "home", h); Path.home = classmethod(lambda c: Path(casa)); ditas = []; self.m.boca.dizer = lambda t, *a, **k: ditas.append(t) or 1; self.m.boca.espere = lambda *a: True; tm.Ia.roteiro = [[{"acao": "pronto", "diz": "Tudo em dia."}]]
        dentro = {"id": "d", "nome": "Dentro", "nos": [N("1", "pedir", texto="confere")], "ligas": []}; fim = self.roda([N("g", "ligar"), N("1", "fluxo", 100, fluxo_dentro=dentro), N("2", "falar", 200, texto="Olha: {resultado}"), N("3", "guardar", 300, nome="Re/la:tório")], [L("g", "1"), L("1", "2"), L("2", "3")])(); self.assertEqual(fim["fim"], "feito"); self.assertIn("Olha: Tudo em dia.", ditas); a = os.listdir(os.path.join(casa, "Documents", "Rasante")); self.assertEqual(len(a), 1); self.assertTrue(a[0].startswith("Re la tório")); self.assertEqual(open(os.path.join(casa, "Documents", "Rasante", a[0]), encoding="utf-8").read(), "Tudo em dia."); self.assertEqual([p for p in self.passos() if p[1] == "feito"], [("1", "feito"), ("2", "feito"), ("3", "feito")], "as etapas de dentro não se misturam com as de fora")

    def test_o_que_nao_fecha(self):
        for nos, ligas, diz in (([N("g", "mandar")], [], "nenhuma etapa"), ([N("g", "mandar"), N("1", "abrir", o_que="x")], [], "nenhuma etapa está ligada"), ([N("1", "abrir")], [], "falta dizer o que abrir"), ([N("1", "pedir", texto=" ")], [], "falta escrever"), ([N("1", "voar")], [], "não conheço"), ([N("1", "se", tem="")], [], "falta dizer"), ([N("1", "fluxo")], [], "não achei")):
            self.vistos.clear(); f = self.roda(nos, ligas, abre=False)(); self.assertEqual(f["fim"], "falhou"); self.assertIn(diz, f["texto"])


if __name__ == "__main__":
    unittest.main()
