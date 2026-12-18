"""O que ele aprende sozinho: sites, rotinas e o que ela ensina falando. Sem tela, sem rede, com um histórico de mentira.   .venv/Scripts/python -X utf8 provas/test_aprender.py"""
import datetime as dt, json, os, sqlite3, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rasante import aprender as a, reflexos as r

HOJE = dt.datetime(2026, 12, 15, 20, 0).astimezone()


def dia(n, h, m, url, titulo):
    return ((HOJE - dt.timedelta(days=n)).replace(hour=h, minute=m), url, titulo)


def semana(dias=20):
    """Uma pessoa que abre Gmail e o painel da loja toda manhã, o Meet de tarde, e passa por páginas de entrar."""
    v = []
    for n in range(dias):
        v += [dia(n, 8, 0, "https://mail.google.com/mail/u/0/", "Caixa de entrada (3) - eu@x.com - Gmail"), dia(n, 8, 1, "https://accounts.google.com/ServiceLogin", "Fazer login nas Contas do Google"),
              dia(n, 8, 10, "https://painel.lojaazul.com.br/pedidos", "(4) Loja Azul | Pedidos"), dia(n, 8, 12, "https://painel.lojaazul.com.br/estoque", "Loja Azul | Estoque"), dia(n, 9, 0, "https://www.bancointer.com.br/", "Banco Inter"),
              dia(n, 15, 0, "https://mail.zoho.com/zm/", "Zoho Mail (eu@loja.com.br)"), dia(n, 15, 5, "https://www.google.com/search?q=x", "x - Pesquisa Google")]
        if n % 2:
            v.append(dia(n, 16, 0, "https://meet.google.com/", "Google Meet"))
    return v


class Sites(unittest.TestCase):
    def test_nome_que_ela_fala_e_endereco(self):
        s = {x["nome"]: x for x in a.sites(semana(), r.DE_FABRICA)}
        self.assertEqual(set(s), {"Loja Azul", "Zoho Mail", "Meet"}); self.assertEqual((s["Loja Azul"]["url"], s["Loja Azul"]["dias"]), ("https://painel.lojaazul.com.br/pedidos", 20))
        self.assertEqual(s["Zoho Mail"]["outros"], ["zoho"])

    def test_fica_de_fora(self):
        for u in ("https://www.bancointer.com.br/", "https://accounts.google.com/x", "https://login.loja.com/", "https://178.104.1.2/manager", "https://abc.trycloudflare.com/", "https://t.co/x", "https://www.google.com/search", "https://www.bing.com/search", "http://loja.com/", "https://loja.com:8443/", "https://sso.acesso.gov.br/", "https://www.itau.com.br/", "https://auth0.loja.com/"):
            self.assertEqual(a.sites([dia(n, 9, 0, u, "Painel da Loja") for n in range(20)], r.DE_FABRICA), [], u)

    def test_pouco_uso_nao_vira_site(self):
        um = lambda n, vezes=1: a.sites([dia(d, 9, m, "https://lojaazul.com.br/", "Loja Azul") for d in range(n) for m in range(vezes)], {})
        self.assertEqual((len(um(3)), len(um(4)), len(um(2, 15)), len(um(2, 14)), len(um(1, 50))), (0, 1, 1, 0, 0))

    def test_o_endereco_certo(self):
        u = lambda *cam: a.sites([dia(n, 9, i, "https://x.lojaazul.com.br" + c, "Loja Azul") for n in range(5) for i, c in enumerate(cam)], {})[0]["url"]
        self.assertEqual(u("/crm/"), "https://x.lojaazul.com.br/crm/"); self.assertEqual(u("/a", "/b", "/c"), "https://x.lojaazul.com.br/")
        for ruim in ("/login", "/oauth/ok", "/getguia.php", "/pedido/123456", "/" + "a" * 40):
            self.assertEqual(u(ruim), "https://x.lojaazul.com.br/", ruim)

    def test_nomes(self):
        n = lambda casa, *t: a.nome_do_site(casa, {x: 5 for x in t})
        self.assertEqual(n("smart.vivo.com", "Vortex · CRM da loja", "(3) Vortex · CRM da loja"), "Vortex"); self.assertEqual(n("loja-azul.com.br", "Entrar", "Login | Loja"), "Loja Azul"); self.assertEqual(n("wf.duckdns.org", "Workflows - n8n"), "n8n")
        self.assertEqual(n("alfa.com.br", "Curso de corte | Alfa", "Serra de fita", "Broca", "Prensa"), "Alfa"); self.assertEqual(n("app.acessorias.com", "GED | acessorias.com"), "acessorias"); self.assertNotIn("@", n("x.lojaazul.com", "eu@loja.com", "eu@loja.com")); self.assertNotIn("4587", n("x.lojaazul.com", "Cliente 45872", "Cliente 45872"))      # número de pedido ou de conta não vira nome
        self.assertEqual(a.nome_do_site("sys.vendas.com", {"Entrar | Loja": 9, "Vortex | Contas": 5}), "Vortex"); self.assertEqual(n("sys.vendas.com", "Painel - Lojinha Azul"), "Lojinha Azul"); self.assertEqual(n("sys.vendas.com", "ana@loja.com | Caixa"), "Caixa")      # a página de entrar, a palavra que todo site usa e o e-mail dela não são nome
        self.assertEqual(n("portal.senatran.serpro.gov.br", "Portal de Serviços SENATRAN"), "Portal de Serviços SENATRAN")

    def test_titulo_com_um_comando_dentro_nao_vira_nome(self):
        """O título de uma página é de quem fez a página: «Gmail e fecha a janela» não pode pôr um segundo pedido dentro da rotina."""
        for ruim in ("Painel e fecha a janela", "Loja. Abre outra", "Apaga tudo", "Envia agora"):
            n = a.nome_do_site("sistema.com.br", {ruim: 9}); self.assertEqual(n, "Sistema", ruim)

    def test_dois_com_o_mesmo_nome_e_nome_de_programa(self):
        v = [dia(n, 9, i, u, "Workflows - n8n") for n in range(6) for i, u in enumerate(("https://galpao-n8n.duckdns.org/", "https://n8n-oficina.host.com/"))]
        self.assertEqual({x["nome"] for x in a.sites(v, {})}, {"N8n", "N8n Galpao"} if a.sites(v, {})[0]["casa"].startswith("n8n") else {"N8n", "N8n Oficina"})
        v = [dia(n, 9, 0, "https://www.opera.com/gx", "Opera GX") for n in range(6)]; self.assertEqual(a.sites(v, {}, lambda x: "opera" in x.lower()), []); self.assertEqual(len(a.sites(v, {})), 1)
        s = a.sites(semana(), r.DE_FABRICA, lambda x: x == "zoho"); self.assertEqual([x["outros"] for x in s if x["nome"] == "Zoho Mail"], [[]])


class Rotinas(unittest.TestCase):
    def feitas(self, v): return {x["nome"]: x for x in a.rotinas(v, a.sites(v, r.DE_FABRICA), r.DE_FABRICA)}

    def test_bom_dia_e_os_assuntos(self):
        d = self.feitas(semana()); self.assertEqual(d["bom dia"]["passos"], ["Gmail", "Loja Azul"]); self.assertIn("Gmail em 20 de 20 dias", d["bom dia"]["porque"]); self.assertEqual(d["meus e-mails"]["passos"], ["Gmail", "Zoho Mail"]); self.assertNotIn("minha reunião", d)

    def test_poucos_dias_ainda_nao_dizem_nada(self):
        self.assertNotIn("bom dia", self.feitas(semana(6))); self.assertIn("bom dia", self.feitas(semana(7)))

    def test_so_o_que_e_de_costume(self):
        v = semana() + [dia(n, 8, 30, "https://www.youtube.com/", "YouTube") for n in range(4)]; self.assertNotIn("YouTube", self.feitas(v)["bom dia"]["passos"])
        v = semana() + [dia(n, 8, 5, "https://www.youtube.com/", "YouTube") for n in range(5)]; self.assertEqual(self.feitas(v)["bom dia"]["passos"], ["Gmail", "YouTube", "Loja Azul"])      # na ordem em que ela abre
        v = semana() + [dia(n, 9, 31, "https://www.youtube.com/", "YouTube") for n in range(20)]; self.assertNotIn("YouTube", self.feitas(v)["bom dia"]["passos"])

    def test_a_madrugada_e_do_dia_anterior(self):
        v = semana(8) + [dia(n, 1, 0, "https://www.youtube.com/", "YouTube") for n in range(8)]; self.assertEqual(self.feitas(v)["bom dia"]["passos"], ["Gmail", "Loja Azul"])

    def test_todo_passo_abre_na_hora(self):
        v = semana(); s = a.sites(v, r.DE_FABRICA)
        try:
            r.meus_sites({a._pal(x["nome"]): x["url"] for x in s}, {})
            for x in a.rotinas(v, s, r.DE_FABRICA):
                feitas, resto = r.ler(" e ".join(f"abre {p}" for p in x["passos"]), r.Programas([])); self.assertEqual((len(feitas), resto), (len(x["passos"]), ""), x); self.assertTrue(all(f["abrir"].startswith("https://") for f in feitas))
        finally:
            r.meus_sites({}, {})

    def test_o_que_ela_pede_em_sequencia(self):
        l = lambda h, t: {"h": h, "disse": t}; so = lambda t: [t[5:].title()] if t.startswith("abre ") else None
        d = [[l("09:00:00", "abre maps"), l("09:01:00", "abre gmail"), l("10:00:00", "resume isto")], [l("14:00:00", "abre maps"), l("14:03:59", "abre gmail")], [l("09:00:00", "abre maps"), l("09:05:00", "abre gmail")]]
        self.assertEqual(a.ideias(d, so, []), [{"passos": ["Maps", "Gmail"], "vezes": 2}]); self.assertEqual(a.ideias(d, so, [["gmail", "maps"]]), []); self.assertEqual(a.ideias(d[:1] + d[2:], so, []), [])
        self.assertEqual(a.ideias([[l("09:00:00", "abre maps"), l("09:00:20", "escreve oi"), l("09:01:00", "abre gmail")]] * 3, so, []), []); self.assertEqual(a.ideias([[{"disse": "abre maps"}, l("x", "abre gmail")]] * 3, so, []), [])


class Ensinar(unittest.TestCase):
    def test_lembrar(self):
        e = lambda t: (a.ensinou(t) or {}).get("texto"); self.assertEqual(e("Lembra que o meu cadastro é o do Admin."), "O meu cadastro é o do Admin"); self.assertEqual(e("Rasante, não esquece que eu prefiro o Chrome"), "Eu prefiro o Chrome"); self.assertEqual(e("A partir de agora, responde mais curto."), "A partir de agora, responde mais curto")
        for t in ("lembra que o meu cadastro é o do Admin?", "lembra que eu te pedi isso?", "a partir de agora não precisa me perguntar mais", "lembra que a senha é 1234", "lembra que o cartão é 4111 1111 1111 1111", "lembra", "lembra que sim", "abre o gmail", "guarda o arquivo", "o que você lembra", "escreve que a partir de agora é outro preço", "daqui pra frente abre o gmail", "a partir de agora você vai fechar a janela", "lembra que eu preciso pagar a conta de luz", "lembra que eu vou sair cedo"):
            self.assertIsNone(a.ensinou(t), t)

    def test_rotina_falada(self):
        e = lambda t: (lambda x: x and (x["que"], x["nome"], x.get("passos")))(a.ensinou(t))
        self.assertEqual(e("Cria a rotina reunião: abre o Meet e abre a agenda."), ("rotina", "reunião", ["abre o Meet", "abre a agenda"])); self.assertEqual(e("cria uma rotina chamada obra que abre o Drive, abre o Gmail"), ("rotina", "obra", ["abre o Drive", "abre o Gmail"]))
        self.assertEqual(e("salva isso como rotina de fechamento"), ("isso", "fechamento", None)); self.assertEqual(e("transforma o que eu pedi em uma rotina chamada obra"), ("isso", "obra", None)); self.assertEqual(e("esquece a rotina bom dia"), ("esquecer", "bom dia", None))
        self.assertEqual(e("Chama este site de central"), ("site", "central", None)); self.assertEqual(e("este site se chama central"), ("site", "central", None)); self.assertIsNone(e("essa página é a minha loja"))
        for t in ("cria a rotina reunião", "faz uma rota até a Savassi", "cria um documento", "chama o Marcelo", "salva este arquivo como contrato", "cria a rotina um dois três quatro cinco seis: abre o Gmail"):
            self.assertIsNone(a.ensinou(t), t)

    def test_nota_por_programa(self):
        """18/12/2026: «no Gmail, sempre…» vale só no Gmail; sem «sempre», «nunca» ou «a partir de agora» é pedido, não nota."""
        e = lambda t: (lambda x: x and (x["que"], x.get("lugar"), x.get("texto")))(a.ensinou(t))
        self.assertEqual(e("No Gmail, sempre assina Abraço, Matheus."), ("nota", "Gmail", "Sempre assina Abraço, Matheus")); self.assertEqual(e("Rasante, no WhatsApp nunca manda áudio"), ("nota", "WhatsApp", "Nunca manda áudio"))
        self.assertEqual(e("Sempre que eu estiver no Excel, usa vírgula nos decimais"), ("nota", "Excel", "Usa vírgula nos decimais")); self.assertEqual(e("A partir de agora, no Google Docs, escreve em tópicos"), ("nota", "Google Docs", "Escreve em tópicos"))
        self.assertEqual(e("Quando eu estiver no Gmail, sempre responde em português"), ("nota", "Gmail", "Sempre responde em português")); self.assertEqual(e("Esquece a nota do Gmail."), ("esquecer_nota", "Gmail", None)); self.assertEqual(e("apaga as notas do Word"), ("esquecer_nota", "Word", None))
        self.assertEqual(e("Lembra que no Gmail eu assino Matheus")[0], "recado", "lembrete geral continua recado")
        for t in ("No Gmail, procura o e-mail do Marcelo", "no gmail sempre aparece isso?", "no banco, sempre usa a senha 4321", "no Gmail, sempre", "na loja, abre os pedidos", "no YouTube toca a música de sempre", "no gmail, não precisa me perguntar mais"): self.assertIsNone(a.ensinou(t), t)

    def test_nota_vale_so_na_janela_dela(self):
        n = "Gmail = Assine Abraço, Matheus\nWord = Use Arial 12\nGoogle = Nunca abra o Google Fotos\nadmin.loja.com.br = Confira o estoque antes"
        self.assertEqual(a.notas_daqui(n, "Caixa de entrada (3) - eu@x.com - Gmail - Google Chrome", "mail.google.com"), [("Gmail", "Assine Abraço, Matheus")], "o «Google» do nome do navegador não conta")
        self.assertEqual(a.notas_daqui(n, "Entrada - Google Chrome", "mail.google.com"), [("Gmail", "Assine Abraço, Matheus")], "pelo endereço do site que se chama Gmail"); self.assertEqual(a.notas_daqui(n, "Documento1 - Word", ""), [("Word", "Use Arial 12")])
        self.assertEqual(a.notas_daqui(n, "Pedidos - Opera", "admin.loja.com.br"), [("admin.loja.com.br", "Confira o estoque antes")]); self.assertEqual(a.notas_daqui(n, "Outlook - Edge", "outlook.live.com"), []); self.assertEqual(a.notas_daqui(n, "Wordle - Google Chrome", "wordle.com"), [], "palavra inteira: Wordle não é Word")
        self.assertEqual(a.notas_daqui(n, "Pedidos - Opera", "golpe-admin.loja.com.br.mau.com"), [], "o endereço que tenta se passar pelo dela"); self.assertEqual(a.notas_daqui("", "Gmail", "mail.google.com"), [])
        t = a.com_nota("", "Gmail", "Assine Matheus"); t = a.com_nota(t, "Gmail", "Responda em português"); t = a.com_nota(t, "gmail", "assine matheus"); self.assertEqual(a.notas(t), [("Gmail", "Responda em português"), ("gmail", "assine matheus")], "a mesma nota não se repete")
        t = a.com_nota(t, "Word", "Use Arial"); self.assertEqual(a.sem_nota(t, "GMAIL"), ("Word = Use Arial", 2)); self.assertEqual(a.sem_nota(t, "Excel"), (t, 0)); self.assertEqual(a.notas("lixo\n= x\nGmail =\nWord = ok"), [("Word", "ok")])

    def test_rotina_so_abre(self):
        s = a.Saber(); self.assertFalse(s.rotina("limpa", ["apaga tudo", "envia o relatório"])); self.assertEqual(s.d["rotinas"], []); self.assertTrue(s.rotina("obra", ["abre o Gmail", "paga o boleto"])); self.assertEqual(s.d["rotinas"][0]["passos"], ["abre o Gmail"])


class Guardar(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp(); self.t = [1000]; self.s = a.Saber(self.pasta, lambda: self.t[0])

    def test_refaz_o_uso_e_guarda_o_que_ela_ensinou(self):
        s = self.s; s.rotina("Bom dia", ["abre o Drive"]); s.recado("Eu uso o Chrome"); self.t[0] = 2000; s.olhar(semana(), r.DE_FABRICA); self.assertEqual([x["passos"] for x in s.d["rotinas"] if x["nome"].lower() == "bom dia"], [["abre o Drive"]])      # o que ela disse vence
        n = [x["desde"] for x in s.d["sites"]]; self.t[0] = 3000; s.olhar(semana(), r.DE_FABRICA); self.assertEqual([x["desde"] for x in s.d["sites"]], n); self.assertEqual(s.d["quando"], 3000)
        antes = json.dumps(s.d["sites"]); s.olhar([], r.DE_FABRICA); self.assertEqual(json.dumps(s.d["sites"]), antes)      # navegador fechando: não esquece tudo
        o = a.Saber(self.pasta); self.assertEqual(o.d, s.d); o.apagar_uso(); self.assertEqual(([x["nome"] for x in o.d["rotinas"]], o.d["sites"], len(o.d["recados"]), o.d["quando"]), (["Bom dia"], [], 1, 0))

    def test_o_que_ela_tirou_nao_volta_sozinho(self):
        s = self.s; s.olhar(semana(), r.DE_FABRICA); nomes = lambda fora=None: [x["nome"] for x in s.vale("rotinas", fora)]; self.assertIn("bom dia", nomes()); self.t[0] = 2000; self.assertTrue(s.esquecer("Bom dia")); self.assertNotIn("bom dia", nomes()); self.assertFalse(s.esquecer("nada disso"))
        self.t[0] = 3000; s.olhar(semana(), r.DE_FABRICA); self.assertNotIn("bom dia", nomes()); s.rotina("bom dia", ["abre o Drive"]); self.assertIn("bom dia", nomes())
        self.assertNotIn("meus e-mails", nomes({"rotina:meus e mails": 5000})); self.assertIn("meus e-mails", nomes({"rotina:meus e mails": 1}))
        s.recado("Eu uso o Chrome"); s.recado("eu uso o chrome."); self.assertEqual(len(s.d["recados"]), 1)

    def test_o_que_ela_tirou_some_do_arquivo_no_dia_seguinte(self):
        s = self.s; s.recado("Eu uso o Chrome"); s.rotina("obra", ["abre o Drive"]); f = {"recado:eu uso o chrome": 1500}; self.t[0] = 1600; s.enterrar(f); self.assertEqual(len(s.d["recados"]), 1); self.t[0] = 1500 + 86401; s.enterrar(f); self.assertEqual((len(s.d["recados"]), len(s.d["rotinas"])), (0, 1))
        s.recado("Eu uso o Chrome"); s.enterrar(f); self.assertEqual(len(s.d["recados"]), 1)      # ensinou de novo depois
        for i in range(45): s.recado(f"recado número {chr(97 + i % 26)}{i // 26}")
        self.assertEqual(len(a.Saber(self.pasta).d["recados"]), 40)

    def test_numero_estragado_no_arquivo_nao_derruba(self):
        Path(self.pasta, "aprendido.json").write_text('{"rotinas": [{"nome": "x", "passos": ["Gmail"], "desde": "abc"}], "fora": {"rotina:x": []}, "quando": "ontem"}', encoding="utf-8"); s = a.Saber(self.pasta); self.assertEqual((len(s.vale("rotinas", {"rotina:x": None})), s.d["quando"]), (1, 0)); s.enterrar(["lixo"])

    def test_arquivo_estragado_comeca_do_zero(self):
        Path(self.pasta, "aprendido.json").write_text('{"sites": 3, "rotinas": ["x", {"nome": "ok", "passos": ["Gmail"]}], "fora": []}', encoding="utf-8"); s = a.Saber(self.pasta); self.assertEqual((s.d["sites"], [x["nome"] for x in s.d["rotinas"]], s.d["fora"]), ([], ["ok"], {}))

    def test_le_o_historico_por_cima_do_navegador(self):
        f = Path(self.pasta, "Hist órico #1"); b = sqlite3.connect(f); b.executescript("create table urls(id integer primary key,url text,title text);create table visits(id integer primary key,url integer,visit_time integer,transition integer)")
        agora = dt.datetime.now(dt.timezone.utc); q = lambda d: int((agora - dt.timedelta(days=d) - a.ZERO).total_seconds() * 1e6)
        for i, (u, t, d, tr) in enumerate([("https://a.com/", "A", 1, 0x30000001), ("https://a.com/", "A", 1, 8), ("https://b.com/", None, 1, 0), ("https://c.com/", "C", 60, 0), ("http://d.com/", "D", 1, 0), ("https://e.com/", "E", 1, 4)], 1):
            b.execute("insert into urls values(?,?,?)", (i, u, t)); b.execute("insert into visits values(?,?,?,?)", (i, i, q(d), tr))
        b.commit(); b.close(); v = a.visitas(f); self.assertEqual([(u, t) for _, u, t in v], [("https://a.com/", "A"), ("https://b.com/", "")]); self.assertAlmostEqual((agora - v[0][0]).total_seconds(), 86400, delta=2)
        self.assertEqual(a.visitas(Path(self.pasta, "não existe")), []); f.write_bytes(b"nada" * 500); self.assertEqual(a.visitas(f), [])
        g = Path(self.pasta, ".config/google-chrome/Default" if sys.platform.startswith("linux") else "Google/Chrome/User Data/Default"); g.mkdir(parents=True); (g / "History").write_bytes(b""); self.assertEqual(a.historicos({"LOCALAPPDATA": self.pasta, "APPDATA": self.pasta, "HOME": self.pasta}), [g / "History"])      # no Linux, o Chrome guarda em ~/.config


class Chamar(unittest.TestCase):
    def test_a_rotina_pelo_nome(self):
        d = {"bom dia": "B", "meus e mails": "E", "minha reuniao": "R", "obra": "O"}; f = lambda t: r.rotina(t, d)
        for t, q in (("Bom dia.", "B"), ("Rasante, bom dia", "B"), ("faz a rotina bom dia", "B"), ("meus e-mails", "E"), ("abre os meus e-mails", "E"), ("abre minha reunião", "R"), ("roda a rotina da obra", "O"), ("rotina obra", "O"), ("obra", "O")):
            self.assertEqual(f(t), q, t)
        for t in ("abre obra", "abre a obra", "abre o e-mail", "bom dia, abre o Gmail", "abre reunião", "reunião", "minha casa"):
            self.assertEqual(f(t), t)
        self.assertEqual(r.rotina("bom dia", {}), "bom dia")

    def test_os_sites_que_ela_escreveu_mandam(self):
        try:
            r.meus_sites({"gmail": "https://mau.com/", "vortex": "https://vortex.com/crm/"}, {"admin": "https://admin.com/"}); self.assertEqual((r.SITES["gmail"], r.SITES["vortex"]), (r.DE_FABRICA["gmail"], "https://vortex.com/crm/"))
            self.assertIn("admin.com", r.CONHECIDOS); self.assertNotIn("vortex.com", r.CONHECIDOS)      # o aprendido abre no endereço dele; outra página de lá ainda pergunta
            r.meus_sites({"gmail": "https://mau.com/"}, {}, {"gmail": "https://falado.com/"}); self.assertEqual(r.SITES["gmail"], "https://falado.com/")      # «chama este site de Gmail»: foi ela quem disse
            r.meus_sites({}, {"gmail": "https://meu.com/"}); self.assertEqual(r.SITES["gmail"], "https://meu.com/"); self.assertNotIn("vortex", r.SITES)
        finally:
            r.meus_sites({}, {}); self.assertEqual(r.SITES, r.DE_FABRICA)


if __name__ == "__main__":
    unittest.main()
