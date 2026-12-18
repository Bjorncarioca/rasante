"""«Procura a multa de…»: um portal de mentira com menu, lista de quatro páginas e filtro, num navegador com perfil de prova; IA, motor e camada de verdade. O que ela quer está fora da parte visível, em outra página ou atrás do menu.
   python -X utf8 provas/procura_windows.py <saida.txt> [a b c d]"""
import http.server, json, os, subprocess, sys, tempfile, threading, time, types, urllib.parse
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "provas"))
sys.stdout = open(sys.argv[1], "w", encoding="utf-8", buffering=1)
import numpy as np
import guarda; guarda.exigir()
from rasante import cerebro as ce, memoria, microfone, motor as mt, reflexos, telas_windows as tw

RUAS = ["Avenida Amazonas", "Rua da Bahia", "Avenida do Contorno", "Rua Pouso Alegre", "Avenida Pedro II", "Rua Jacuí", "Avenida Silva Lobo", "Rua Platina"]
TIPOS = ["Avançar o sinal vermelho", "Parar sobre a faixa", "Dirigir usando o celular", "Conversão proibida", "Transitar na faixa do ônibus"]
LINHAS = [(f"{1 + i % 28:02d}/{1 + i // 28:02d}/2026", TIPOS[i % 5], RUAS[i % 8], f"R$ {88 + (i * 37) % 200},{(i * 7) % 90 + 10}") for i in range(60)]
LINHAS[13] = ("14/01/2026", "Estacionar em local proibido", "Rua Guajajaras, 940", "R$ 195,23"); LINHAS[37] = ("10/02/2026", "Excesso de velocidade até 20%", "Avenida Cristiano Machado, 3450", "R$ 130,16")
MENU = "<nav><a href='/'>Início</a><a href='/veiculos'>Veículos</a><a href='/autuacoes'>Autuações</a><a href='/recursos'>Recursos</a><a href='/ajuda'>Ajuda</a></nav>"
MAILS = ([("Gestor de tráfego", f"Tráfego Meta · {14 - i}/12 · {205 - 3 * i} seguidores · R$ {39 - i},26 hoje · manter tudo como está") if i % 4 == 0 else ("Boletim", f"Novidades da semana {i}: dicas e promoções") if i % 4 == 1 else ("Agenda", f"Lembrete: reunião de rotina {i}") if i % 4 == 2 else ("Loja", f"Seu pedido {1000 + i} foi entregue") for i in range(40)])
MAILS[9] = ("Hospedagem", "Último aviso: fatura de R$ 1.240,00 vence amanhã e o servidor será suspenso"); MAILS[27] = ("Banco de dados", "Alerta: disco em 98%, o sistema para de gravar hoje")
CARROS = ["TZB9F38", "TZB9D31", "QPA1J22", "RMB7K05", *(f"ABC{i}D{10 + i}" for i in range(10))][:int(os.environ.get("QUANTAS", 4))];      # com 14, a conversa com a IA enche e é trocada no meio da tarefa
BAIXAR = tempfile.mkdtemp(prefix="rasante-baixados-"); tw.Baixados = lambda: memoria.Baixados(BAIXAR)
visitas, vistos = [], []; SEM_BUSCA = bool(os.environ.get("SEM_BUSCA"))      # sem o campo de busca, o jeito é virar as páginas


class Portal(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if u.path == "/visto": vistos[:] = [int(x) for x in q.get("l", [""])[0].split(",") if x]; self.send_response(204); self.end_headers(); return
        if u.path == "/favicon.ico": self.send_response(404); self.end_headers(); return
        visitas.append(self.path); corpo = {"/": "<h1>Portal do Condutor</h1><p>Bem-vindo. Use o menu para consultar os seus serviços.</p>" + "<p>Aviso: o atendimento presencial é só com hora marcada.</p>" * 12, "/veiculos": "<h1>Meus veículos</h1><p>Palio 2012, prata. Licenciamento em dia.</p>", "/recursos": "<h1>Recursos</h1><p>Nenhum recurso em andamento.</p>", "/ajuda": "<h1>Ajuda</h1><p>Dúvidas frequentes.</p>"}.get(u.path, "")
        if u.path == "/autuacoes":
            b = q.get("busca", [""])[0].lower(); l = [(i, x) for i, x in enumerate(LINHAS) if b in " ".join(x).lower()]; n = max(1, int(q.get("p", ["1"])[0])); fim = max(1, -(-len(l) // 15))
            corpo = f"<h1>Autuações</h1>" + ("" if SEM_BUSCA else f"<form><input name=busca placeholder='Buscar por rua, tipo ou data' value='{b}'><button>Buscar</button></form>") + "".join(f"<div class=c data-i={i}><b>{x[1]}</b><span>{x[0]}</span><span>{x[2]}</span><span>{x[3]}</span></div>" for i, x in l[(n - 1) * 15:n * 15]) + ("" if l else "<p>Nenhuma autuação encontrada.</p>")
            corpo += f"<p class=pg>Página {n} de {fim} " + (f"<a href='?p={n - 1}&busca={b}'>Anterior</a> " if n > 1 else "") + (f"<a href='?p={n + 1}&busca={b}'>Próxima</a>" if n < fim else "") + "</p>"
        if u.path == "/pdf":
            open(os.path.join(BAIXAR, f"notificacao_{q['c'][0]}.pdf"), "wb").write(b"%PDF-1.4 prova"); self.send_response(204); self.end_headers(); return      # o arquivo aparece na pasta e a tela não muda, como num download de verdade; sem passar pelo «Salvar como» do navegador
        if u.path == "/notificacoes": corpo = "<h1>Notificações de autuação</h1>" + "".join(f"<div class=c><b>Notificação {i + 1}</b><span>Placa {c}</span><span>Recebida em {10 + i}/12/2026</span><a href='/notificacao?c={c}'>Ver detalhes</a></div>" for i, c in enumerate(CARROS))
        if u.path == "/notificacao": corpo = f"<h1>Notificação da placa {q['c'][0]}</h1>" + "<p>Dados da autuação, do local e do enquadramento.</p>" * 14 + f"<p><a href='/pdf?c={q['c'][0]}'>Baixar notificação em PDF</a></p><p><a href='/notificacoes'>Voltar para a lista</a></p>"
        if u.path == "/mail":
            b = q.get("q", [""])[0].lower(); corpo = f"<form><input name=q aria-label='Perguntar ao Gmail' placeholder='Perguntar ao Gmail' value='{b}'></form><h2>Caixa de entrada</h2>" + "".join(f"<div class=c onclick=\"location='/mail?abre={i}'\"><b>{a}</b><span style='grid-column:span 3'>{t}</span></div>" for i, (a, t) in enumerate(MAILS) if all(x in (a + t).lower() for x in b.split()))
            if "abre" in q: a, t = MAILS[int(q["abre"][0])]; corpo = f"<p><a href='/mail'>Voltar</a></p><h2>{t}</h2><p>De: {a}</p><p>{t}.</p>"
            corpo += "<script>let k=0;setInterval(()=>{document.title=(k++%2)?'Caixa de entrada (3) - contato - Gmail':'Receba um resumo diário das notícias - Chat'},900)</script>"      # como o Gmail de verdade: o título fica piscando
        h = f"""<!doctype html><html lang=pt-BR><meta charset=utf-8><title>Portal do Condutor</title><style>body{{font:18px system-ui;margin:0 60px 60px}}nav{{display:flex;gap:28px;padding:20px 0;border-bottom:1px solid #ccc}}.c{{display:grid;grid-template-columns:2fr 1fr 2fr 1fr;padding:34px 0;border-bottom:1px solid #ddd}}.pg{{padding:30px 0}}.pg a{{margin-left:24px}}input{{font:inherit;width:340px;padding:8px}}button{{font:inherit;padding:8px 18px}}</style>{MENU}{corpo}
<script>let t;const v=()=>{{clearTimeout(t);t=setTimeout(()=>fetch('/visto?l='+[...document.querySelectorAll('.c')].filter(e=>{{const r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight}}).map(e=>e.dataset.i)),120)}};addEventListener('scroll',v);v()</script></html>""".encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(h)


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Portal); threading.Thread(target=srv.serve_forever, daemon=True).start(); CASA = f"http://localhost:{srv.server_address[1]}"
microfone.Microfone = lambda nome: types.SimpleNamespace(iniciar=lambda: None, encerrar=lambda: None, ler=lambda espera=.1: (time.sleep(.02), np.zeros(320, np.float32))[1])
perfil = os.path.join(tempfile.gettempdir(), f"rasante-navegador-{os.getpid()}-{int(time.time())}"); os.makedirs(os.path.join(perfil, "Default")); json.dump({"download": {"default_directory": BAIXAR, "prompt_for_download": False}}, open(os.path.join(perfil, "Default", "Preferences"), "w"))
CH = os.environ.get("NAVEGADOR") or next(c for c in (os.path.expandvars(x) for x in (r"%ProgramFiles%\Google\Chrome\Application\chrome.exe", r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe", r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe")) if os.path.exists(c))
chrome = lambda *a: subprocess.Popen([CH, f"--user-data-dir={perfil}", "--no-first-run", "--no-default-browser-check", "--lang=pt-BR", "--disable-sync", "--mute-audio", "--force-renderer-accessibility", "--start-maximized", *a])
abertos = []; reflexos.abrir = lambda o: (abertos.append(o), chrome(o) if o.startswith(CASA) else None)      # fora do portal, só anota: a prova não passeia pela internet
DELA = set(tw.janelas()); nossas = lambda: [h for h in tw.janelas() if h not in DELA]
todas0 = tw.TelaWindows.todas; tw.TelaWindows.todas = lambda self: [x for x in todas0(self) if x[0] not in DELA]
chrome(CASA + "/"); fim = time.time() + 15
while time.time() < fim and not nossas(): time.sleep(.1)
time.sleep(2.5); NAV = nossas()[0]; tw.para_frente(NAV); toque = tw._enviar


def so_nas_nossas(*e):                                         # TRAVA: a janela da pessoa nunca recebe toque
    if tw.u32.GetForegroundWindow() in DELA and any(x.type == 1 or x.u.mi.dwFlags & ~1 for x in e): raise PermissionError("a janela da frente é da pessoa, não da prova")
    toque(*e)


tw._enviar = so_nas_nossas
dados = os.path.join(os.environ["TEMP"], "rasante-prova-camada"); porta = os.path.join(dados, "prova-porta.json")
if os.path.exists(porta): os.remove(porta)
casca = subprocess.Popen([os.path.join(R, "interface/camada/node_modules/electron/dist/electron.exe"), os.path.join(R, "interface/camada"), "--user-data-dir=" + dados], env={**os.environ, "RASANTE_PROVA": "camada"})
while not os.path.exists(porta): time.sleep(.1)
d = json.load(open(porta)); m = mt.Motor(d["porta"], d["senha"]); enviar = m.canal.enviar; ev = []
m.canal.enviar = lambda tipo, **k: (tipo != "voz" and ev.append((time.perf_counter(), tipo, k)), enviar(tipo, **k))[1]
threading.Thread(target=m.rodar, daemon=True).start(); fim = time.time() + 60
while time.time() < fim and not (m.tela and m.cerebro and m.ouvido and getattr(m.cerebro, "c", None)): time.sleep(.1)
time.sleep(2.5)
dec0 = ce.CerebroDuplo.decidir; ce.CerebroDuplo.decidir = lambda self, foto, texto, **k: (passos.append(f"· IA recebe {len(texto)} letras" + (" com a página" if "<pagina>" in texto else "")), conversas.add(id(self.c)), dec0(self, foto, texto, **k))[2]
passos, conversas = [], set()
CASOS = {"a": ("/autuacoes", "Acha a multa da rua Guajajaras.", 13, "195,23", 0), "b": ("/autuacoes", "Procura a multa de excesso de velocidade.", 37, "130,16", 1), "c": ("/", "Busca a minha multa da avenida Cristiano Machado e me fala o valor.", 37, "130,16", 1), "d": ("/autuacoes", "Procura uma multa em Curitiba.", None, "", 1),
         "e": ("/mail", "Procura no meu e-mail aí alguma coisa relacionada ao tráfego da Galdur.", None, "seguidores", 0), "f": ("/mail", "O que é de mais urgência para mim?", None, "1.240", 0), "g": ("/notificacoes", "Entra em cada uma das notificações de autuação e baixa o PDF de todas, por favor.", None, "4|quatro" if len(CARROS) == 4 else str(len(CARROS)) + "|quatorze|catorze|tod", 0)}
falhas = 0
for n in sys.argv[2:] or CASOS:
    onde, pedido, linha, valor, saiu = CASOS[n]; tw.para_frente(NAV); time.sleep(.3); tw._enviar = toque; m.tela.pessoa.ligar(False)
    chrome(CASA + onde); time.sleep(2.5); tw._enviar = so_nas_nossas; visitas.clear(); ev.clear(); abertos.clear(); t0 = time.perf_counter(); passos.clear()
    avisar = m._avisar; m.voo.avisar = lambda q, d, a=avisar: (q in ("agiu", "pausado") and passos.append(str(d)[:90] + (f" [{getattr(m.tela.pessoa, 'como', '')}]" if q == "pausado" else "")), a(q, d))[1]
    m.digitadas.put(pedido); fim = t0 + (205 if n == "g" else 75); r = None
    while time.perf_counter() < fim and not r: time.sleep(.05); r = next(((t, k.get("texto") or "") for t, q, k in ev if q in ("responder", "perguntar") or q == "estado" and k.get("estado") == "pronto" and any(x[1] == "escrever" and x[2].get("fim") for x in ev)), None)
    time.sleep(.6); t, dito = r or (time.perf_counter(), "(não terminou)"); cartao = " ".join(k["texto"] for _, q, k in ev if q == "escrever" and k.get("fim")); tudo = f"{dito} {cartao}"; perguntas = [k["texto"] for _, q, k in ev if q == "perguntar"]
    certo = bool(r) and not perguntas and (linha in vistos and valor in tudo if linha is not None else len(visitas) >= 2 and any(x in tudo.lower() for x in ("não", "nenhum")) if n == "d" else any(x in tudo.lower() for x in valor.split("|"))) and (n != "g" or len(os.listdir(BAIXAR)) == len(CARROS))
    falhas += not certo; print(f"{'OK    ' if certo else 'FALHOU'} {n} «{pedido}» em {t - t0:.1f} s, {sum(not x.startswith('·') for x in passos)} passo(s), {len(perguntas)} pergunta(s), páginas {visitas}, abriu fora {abertos}\n       disse: {dito}\n       cartão: {cartao[:600]}\n       à vista: {vistos}" + (f"\n       baixados: {sorted(os.listdir(BAIXAR))}" if n == "g" else "") + "\n       " + "\n       ".join(passos))
    m.manda = None; time.sleep(1.5)
print(f"conversas com a IA: {len(conversas)}"); print("TUDO OK" if not falhas else f"{falhas} FALHAS")
m.sair.set(); m.aberto.clear(); time.sleep(1.5); casca.terminate(); subprocess.run(["taskkill", "/F", "/T", "/PID", str(casca.pid)], capture_output=True)
subprocess.run(["powershell", "-NoProfile", "-Command", f"Get-CimInstance Win32_Process -Filter \"Name='{os.path.basename(CH)}'\" | ? {{ $_.CommandLine -like '*{os.path.basename(perfil)}*' }} | % {{ Stop-Process -Id $_.ProcessId -Force }}"], capture_output=True)
import atexit; atexit._run_exitfuncs(); os._exit(0)      # carimba o nosso último toque, para a próxima prova não achar que era gente
