"""O iPhone, sem tela: o servidor de verdade, um aparelho de mentira e uma IA de mentira.   python -X utf8 provas/test_iphone.py   (precisa do websockets)"""
import json, os, sys, tempfile, threading, time, types, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante import iphone as ip
try:
    from websockets.sync.client import connect
    from rasante import celular as c
except ImportError:
    print("iphone: pulei (falta o websockets)"); sys.exit(0)

SEGREDO = "segredo-do-admin-so-para-a-prova"


class Sessao:
    """A IA de mentira, do jeito que o motor a usa: um texto inteiro por pergunta."""
    roteiro, ouviu = [], []

    def pedir(s, foto, texto, *a):
        assert foto is None, "no iPhone não há foto"
        Sessao.ouviu.append(texto); r = types.SimpleNamespace(dito="", erro="", fim=threading.Event(), muda=lambda: False); t = Sessao.roteiro.pop(0) if Sessao.roteiro else "pronto"
        if isinstance(t, Exception): r.erro = str(t)
        elif t is not None: r.dito = t
        t is not None and r.fim.set(); return r


class Ler(unittest.TestCase):
    def test_so_as_linhas_da_lista(self):
        self.assertEqual(ip.ler("mensagem Larissa | chego em 10 min\\nbeijo\npronto"), [{"o_que": "mensagem", "x": "Larissa", "texto": "chego em 10 min\nbeijo"}, {"o_que": "pronto", "x": ""}])
        self.assertEqual(ip.ler("lembrete 2026-12-22 9:00 | ligar para o Júnior")[0]["quando"], "2026-12-22 09:00"); self.assertEqual(ip.ler("evento 2026-12-22 14:30 60 | Reunião")[0]["minutos"], 60)
        for t in ("abrir tel:190", "abrir http://site.com", "abrir javascript:alert(1)", "abrir whatsapp://send?text=oi", "clicar 10 10 Enviar", "digitar oi", "mensagem Larissa", "lembrete amanhã | x", "Claro! Vou abrir o mapa."): self.assertEqual(ip.ler(t), [], t)
        self.assertEqual([o["o_que"] for o in ip.ler("navegar Mineirão\nlinha estranha\nmensagem Bia | oi")], ["navegar"], "depois da que não se entende, nada vale"); self.assertEqual(len(ip.ler("pronto Feito.\nnavegar Mineirão")), 1, "nem depois do fim")


class Aparelho:
    def __init__(s, porta, senha, tem=(), erros=None):
        s.ws = connect(f"ws://127.0.0.1:{porta}/rasante/ws", additional_headers={"Authorization": "Bearer " + senha}, max_size=None); s.vistos, s.erros, s.diz = [], erros or {}, {}
        s.manda(tipo="ola", sistema="ios", versao="0.1.0", tem=list(tem)); threading.Thread(target=s._ouve, daemon=True).start(); s.ate(lambda m: m.get("estado") == "ouvindo")

    def manda(s, **m): s.ws.send(json.dumps(m))

    def _ouve(s):
        try:
            for t in s.ws:
                m = json.loads(t); s.vistos.append(m)
                if m["tipo"] == "fazer": s.manda(id=m["id"], **({"erro": s.erros[m["o_que"]]} if m["o_que"] in s.erros else {"diz": s.diz[m["o_que"]]} if m["o_que"] in s.diz else {}))
        except Exception: pass

    def ate(s, f, t=8):
        fim = time.time() + t
        while time.time() < fim:
            if r := next((m for m in list(s.vistos) if f(m)), None): return r
            time.sleep(.01)
        raise AssertionError(f"não chegou; vi {s.vistos[-8:]}")

    def pede(s, texto, tipo="fala", **k): n = len(s.vistos); s.manda(tipo=tipo, texto=texto, **k); s.ate(lambda m: m in s.vistos[n:] and m.get("estado") in ("pronto",) or m in s.vistos[n:] and m.get("estado") == "ouvindo"); time.sleep(.1); return s
    feitos = property(lambda s: [{k: v for k, v in m.items() if k not in ("tipo", "id")} for m in s.vistos if m["tipo"] == "fazer"])
    ditos = property(lambda s: [m["texto"] for m in s.vistos if m["tipo"] == "responder"])


class Inteiro(unittest.TestCase):
    def setUp(self):
        Sessao.roteiro, Sessao.ouviu = [], []; self.pasta = tempfile.mkdtemp(); velho = ip.MotorIphone._ia; ip.MotorIphone._ia = lambda s: types.SimpleNamespace(c=Sessao(), fechar=lambda: None); self.addCleanup(setattr, ip.MotorIphone, "_ia", velho)
        self.s = c.servir(os.path.join(self.pasta, "dados"), 0, segredo=SEGREDO); self.porta = self.s.socket.getsockname()[1]; threading.Thread(target=self.s.serve_forever, daemon=True).start(); self.addCleanup(self.s.shutdown)

    def liga(self, **k):
        cod = c.Porteiro(os.path.join(self.pasta, "dados")).codigo()
        with connect(f"ws://127.0.0.1:{self.porta}/rasante/ws", additional_headers={"Authorization": "Codigo " + cod, "X-Aparelho": "iPhone 16"}) as w: self.senha = json.loads(w.recv())["senha"]
        a = Aparelho(self.porta, self.senha, **k); self.addCleanup(a.ws.close); return a

    def test_rota_sem_ia_e_a_ia_so_para_o_resto(self):
        a = self.liga().pede("Rasante, me leva para o Mineirão"); self.assertEqual(a.feitos, [{"o_que": "navegar", "x": "Mineirão"}]); self.assertEqual((Sessao.ouviu, a.ditos), ([], []))
        Sessao.roteiro = ["mensagem Larissa | chego em 10 min\npronto"]; a.pede("avisa a Larissa que eu chego em 10 minutos", agora="2026-12-21 23:50"); self.assertEqual(a.feitos[1], {"o_que": "mensagem", "x": "Larissa", "texto": "chego em 10 min"})
        self.assertIn("Agora: segunda, 2026-12-21 23:50", Sessao.ouviu[0], "a hora é a do iPhone"); self.assertIn("«me leva para o Mineirão» → navegar Mineirão", Sessao.ouviu[0], "a IA sabe o que já aconteceu")

    def test_musica_no_waze_e_bluetooth(self):
        a = self.liga(tem=["waze", "spotify"]); a.pede("coloca uma música no spotify").pede("liga o Bluetooth").pede("coloca o Waze para o Mineirão"); self.assertEqual(a.feitos, [{"o_que": "musica", "x": ""}, {"o_que": "bluetooth", "x": ""}, {"o_que": "navegar", "x": "Mineirão", "com": "waze"}])

    def test_o_aparelho_diz_por_que_nao_deu(self):
        Sessao.roteiro = ["mensagem Fulano | oi\nnavegar Mineirão\npronto"]; a = self.liga(erros={"mensagem": "Não achei Fulano nos seus contatos."}).pede("manda oi pro Fulano e me leva pro Mineirão"); self.assertEqual(a.ditos, ["Não achei Fulano nos seus contatos."]); self.assertEqual(len(a.feitos), 1, "parou ali"); self.assertEqual([m["ordens"] for m in a.vistos if m["tipo"] == "depois"][-1], [], "e o que esperava também")

    def test_o_que_abre_por_cima_espera_ela_voltar(self):
        Sessao.roteiro = ["lembrete 2026-12-22 09:00 | remédio\nnavegar Mineirão\nabrir https://www.google.com\npronto"]; a = self.liga().pede("faz tudo isso"); self.assertEqual([f["o_que"] for f in a.feitos], ["lembrete", "navegar"], "com o mapa na frente, o iPhone não deixa abrir mais nada")
        d = [i for i, m in enumerate(a.vistos) if m["tipo"] == "depois"]; self.assertEqual([o["o_que"] for o in a.vistos[d[0]]["ordens"]], ["abrir"]); self.assertLess(d[0], next(i for i, m in enumerate(a.vistos) if m.get("o_que") == "navegar"), "vai antes: depois do mapa, o aplicativo já parou")

    def test_pergunta_resposta_e_conversa_com_outra_pessoa(self):
        Sessao.roteiro = ["pronto A capital da Austrália é Camberra.", "perguntar Para quem?", "ignorar", "escrever Lista:\\n- pão\npronto"]; a = self.liga(); a.pede("qual a capital da Austrália?"); self.assertEqual(a.ditos, ["A capital da Austrália é Camberra."]); a.pede("manda uma mensagem"); a.ate(lambda m: m["tipo"] == "perguntar" and m["texto"] == "Para quem?")
        n = len(a.vistos); a.pede("depois a gente vê isso, amor"); self.assertFalse([m for m in a.vistos[n:] if m["tipo"] in ("responder", "fazer")]); a.pede("faz uma lista"); a.ate(lambda m: m["tipo"] == "escrever" and m["texto"] == "Lista:\n- pão")

    def test_ia_que_falha_tenta_de_novo_uma_vez_e_conta(self):
        Sessao.roteiro = [RuntimeError("caiu"), "pronto Oi."]; a = self.liga().pede("diz oi"); self.assertEqual(a.ditos, ["Oi."]); Sessao.roteiro = [RuntimeError("caiu")] * 2; a.pede("diz oi"); self.assertIn("A IA não respondeu", a.ditos[-1]); self.assertEqual(len(Sessao.ouviu), 4)

    def test_parar_larga_a_espera(self):
        Sessao.roteiro = [None]; a = self.liga(); a.manda(tipo="fala", texto="pensa bastante"); a.ate(lambda m: m.get("estado") == "pensando"); t = time.time(); a.manda(tipo="fala", texto="para"); a.ate(lambda m: m["tipo"] == "calar"); time.sleep(.3); self.assertLess(time.time() - t, 2); a.pede("me leva para o Mineirão"); self.assertEqual(len(a.feitos), 1)

    def test_mandou_parar_o_que_esperava_ela_voltar_cai_junto(self):
        for dito in ("para", "Rasante, parar"):
            Sessao.roteiro = ["navegar Mineirão\nmensagem Bia | chegando\npronto"]; a = self.liga(); a.pede("faz tudo isso"); a.ate(lambda m: m["tipo"] == "depois" and m["ordens"]); a.manda(tipo="fala", texto=dito); a.ate(lambda m: m["tipo"] == "depois" and not m["ordens"])

    def test_o_assistente_do_computador_nao_manda_no_iphone(self):
        self.liga(); import base64, urllib.request, urllib.error
        r = urllib.request.Request(f"http://127.0.0.1:{self.porta}/rasante/gestao/pedir/Corvo/" + base64.urlsafe_b64encode("abre o mapa".encode()).decode(), headers={"Authorization": "Admin " + SEGREDO})
        with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(r)
        self.assertEqual(e.exception.code, 404, "nenhum celular que ele possa comandar"); e.exception.close()

    def test_o_mesmo_iphone_volta_com_o_motor_certo(self):
        a = self.liga(); a.ws.close(); time.sleep(.3); a = Aparelho(self.porta, self.senha); self.addCleanup(a.ws.close); a.pede("me leva para o Mineirão"); self.assertEqual(len(a.feitos), 1); self.assertEqual([x.get("sistema") for x in c.Porteiro(os.path.join(self.pasta, "dados")).aparelhos()], ["ios"])


if __name__ == "__main__":
    unittest.main()
