"""Numa página de verdade, num navegador de prova: botões repetidos, links repetidos fora da tela, o nome de cada linha, e o «Pode» da camada clicado com o mouse. A IA é de mentira; mãos, olhos, acessibilidade, casca e camada são de verdade.
python -X utf8 provas/pagina_windows.py <saida.txt>"""
import ctypes, json, os, subprocess, sys, tempfile, threading, time, types
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R); sys.stdout = open(sys.argv[1], "w", encoding="utf-8", buffering=1)
from rasante import cerebro, microfone, motor as mt, ouvidos, telas_windows as tw
sys.path.insert(0, os.path.join(R, "provas")); import guarda; guarda.exigir()
falhas = 0


def ok(c, t, x=""):
    global falhas; falhas += not c; print(("ok    " if c else "FALHA ") + t, x)


PAG = """<!doctype html><meta charset=utf-8><title>prova 0</title><body style="font:22px Segoe UI;margin:40px"><h1>Clientes</h1>
<p>Ana <button onclick="c('ana')">Excluir</button> <button onclick="c('editar ana')">Editar Ana</button><p>Beto <button onclick="c('beto')">Excluir</button><p>Caio <button onclick="c('caio')">Excluir</button>
<p><button onclick="c('enviou')">Enviar</button> <input aria-label="Nome" id=n><div style="height:2600px"></div>
<p><a href="#lume" onclick="c('lume')">Lume Arquitetura</a> e de novo <a href="#lume" onclick="c('lume')">Lume Arquitetura</a><p><a href="#" onclick="c('r1')">Remover linha</a> <a href="#" onclick="c('r2')">Remover linha</a><p><a href="#x">Abrir pasta</a> <select size=3 id=s aria-label="Arquivos"><option>planta.dwg<option>foto.png</select><p><a href="#a" onclick="c('a')">Proposta</a> <a href="#b" onclick="c('b')">Proposta</a><script>let k=0;function c(x){document.title='prova '+(++k)+' '+x}</script>"""
d = os.path.join(tempfile.gettempdir(), f"rasante-navegador-{os.getpid()}"); os.makedirs(d); arq = os.path.join(d, "p.html"); open(arq, "w", encoding="utf-8").write(PAG)
CH = next(c for c in (os.path.expandvars(x) for x in (r"%ProgramFiles%\Google\Chrome\Application\chrome.exe", r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe", r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe")) if os.path.exists(c)); DELA = set(tw.janelas())
subprocess.Popen([CH, f"--user-data-dir={d}", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--force-renderer-accessibility", "--start-maximized", "--app=file:///" + arq.replace("\\", "/")]); fim = time.time() + 20
while time.time() < fim and not (n := [h for h, t in tw.janelas().items() if h not in DELA and "prova" in t]): time.sleep(.1)
NAV = n[0]; time.sleep(1); tw.para_frente(NAV); titulo = lambda: tw.janelas().get(NAV, ""); toque = tw._enviar


def so_na_prova(*e):
    if tw.u32.GetForegroundWindow() in DELA and any(x.type == 1 or x.u.mi.dwFlags & ~1 for x in e): raise PermissionError("janela da pessoa na frente")
    toque(*e)


tw._enviar = so_na_prova; t = tw.TelaWindows(); t.pessoa.ligar(); t.quadro(); t.antecipar(foto=False); time.sleep(1)
try:
    ok(len([x for x in t.nomes() if x[0] == "Excluir"]) == 3, "a janela mostra três «Excluir»"); ok(t.visivel("excluir") is None and t.trazer("excluir") is None, "três iguais: não escolhe nenhum"); v = t.visivel("editar ana"); ok(v and v[0] == "Editar Ana", "um só: acha", v)
    a, b = (next(x for i, x in enumerate([y for y in t.nomes() if y[0] == "Excluir"]) if i == k) for k in (0, 1)); ia, ib = (t.rotulos.em(round(x[1] + x[3] / 2), round(x[2] + x[4] / 2)) for x in (a, b)); ok(ia["texto"] == ib["texto"] == "Excluir" and ia["id"] != ib["id"], "o mesmo nome em linhas diferentes tem identidade diferente", (ia["id"], ib["id"]))
    t0 = time.perf_counter(); v = t.trazer("Proposta"); ok(v is None, "dois links com o mesmo nome e endereços diferentes: não escolhe", v); v = t.trazer("lume arquitetura"); ms = 1000 * (time.perf_counter() - t0); ok(v and v[0] == "Lume Arquitetura", "dois links para o mesmo endereço, fora da tela: rola até lá", f"{v} {ms:.0f} ms")
    if v:
        try: t.clicar(v[1] + v[3] / 2, v[2] + v[4] / 2)
        except Exception as e: print('PEGOU', e, getattr(t.pessoa, 'como', '?')); raise
        time.sleep(.4); ok("lume" in titulo(), "e o clique cai nele", titulo())
    ok(t.trazer("Remover linha") is None, "dois links «#», um por linha: não escolhe"); v = t.trazer("Abrir pasta")
    if v: t.clicar(v[1] + v[3] / 2, v[2] + v[4] / 2); time.sleep(.3)
    ok(v and t.campo_em_foco() is None, "foco num link não é campo de texto"); t.tecla("Tab"); time.sleep(.3); ok(t.campo_em_foco() is None, "nem numa linha de lista"); t.tecla("Shift+Tab"); time.sleep(.2); t.tecla("Ctrl+Home"); time.sleep(.4); t.antecipar(foto=False); time.sleep(.6); v = t.visivel("nome"); ok(v, "acha o campo «Nome»", v)
    if v: t.clicar(v[1] + v[3] / 2, v[2] + v[4] / 2); time.sleep(.3); ok(t.campo_em_foco() is not None, "e ele é campo de texto", t.campo_em_foco())
    t.fechar()

    # o motor inteiro com a casca; a pessoa clica em «Pode» com o mouse
    class Ia:
        roteiro = []
        def __init__(s, *a, **k): s.aposta = None
        def vivo(s): return True
        def fechar(s): pass
        def decidir(s, foto, texto, **k): foto(); return Ia.roteiro.pop(0) if Ia.roteiro else [{"acao": "pronto", "diz": "feito"}]

    class Surdo:
        aberta = respiro = lambda s: None
        def __init__(s, *a, **k): s.morto, s.calou = False, 0
        def iniciar(s): pass
        def falas(s): return []
        def fechar(s): pass
    cerebro.CerebroDuplo, ouvidos.Ouvido, microfone.Microfone = Ia, Surdo, lambda n: None
    dados = os.path.join(os.environ["TEMP"], "rasante-prova-camada"); porta = os.path.join(dados, "prova-porta.json")
    if os.path.exists(porta): os.remove(porta)
    casca = subprocess.Popen([os.path.join(R, "interface/camada/node_modules/electron/dist/electron.exe"), os.path.join(R, "interface/camada"), "--user-data-dir=" + dados, "--force-renderer-accessibility"], env={**os.environ, "RASANTE_PROVA": "camada"})
    fim = time.time() + 20
    while not os.path.exists(porta) and time.time() < fim: time.sleep(.1)
    print('casca de pé', os.path.exists(porta))
    j = json.load(open(porta)); m = mt.Motor(j["porta"], j["senha"]); ev = []; env = m.canal.enviar; rec = []; m.canal.ao_receber = lambda x: (rec.append(x.get('acao') or x.get('tipo')), m._recado(x)); m.canal.enviar = lambda tipo, **k: (ev.append((tipo, k)), env(tipo, **k)); threading.Thread(target=m.rodar, daemon=True).start(); fim = time.time() + 25
    while time.time() < fim and not (m.tela and m.voo): time.sleep(.1)
    print('motor de pé', bool(m.tela), bool(m.voo), [q for q, _ in ev][:6]); time.sleep(1.5); print('frente', tw.para_frente(NAV))
    enviar = next(x for x in tw.Rotulos().clicaveis(NAV) if x[0] == "Enviar"); m.tela.quadro(); k = m.tela.k; print('enviar', enviar); alvo = {"acao": "clicar", "x": round((enviar[1] + enviar[3] / 2) * k), "y": round((enviar[2] + enviar[4] / 2) * k), "alvo": "Enviar"}
    u = ctypes.windll.user32; CAMADA = u.FindWindowW(None, "Rasante"); r = tw.Rotulos()

    def apertar(nome):
        """A mão dela: anda até o botão da camada, em passos, e clica."""
        fim = time.time() + 6; b = None
        while not b and time.time() < fim: b = next((x for x in r.clicaveis(CAMADA) if x[0].startswith(nome)), None); time.sleep(.1)
        if not b: return None
        p = tw.w.POINT(); u.GetCursorPos(ctypes.byref(p)); x1, y1 = round(b[1] + b[3] / 2), round(b[2] + b[4] / 2)
        L, A = u.GetSystemMetrics(0) - 1, u.GetSystemMetrics(1) - 1
        for i in range(1, 16): u.mouse_event(0x8001, round((p.x + (x1 - p.x) * i / 15) * 65535 / L), round((p.y + (y1 - p.y) * i / 15) * 65535 / A), 0, 0); time.sleep(.015)      # pelo caminho de um mouse de verdade: SetCursorPos a camada não percebe
        time.sleep(.12); u.mouse_event(2, 0, 0, 0, 0); time.sleep(.04); u.mouse_event(4, 0, 0, 0, 0); tw._nosso_tique[0] = ctypes.windll.kernel32.GetTickCount(); return b
    pergunta = lambda n: len([1 for q, _ in ev if q == "perguntar"]) >= n

    def espera(f, s=8):
        fim = time.time() + s
        while time.time() < fim and not f(): time.sleep(.03)
        return f()
    antes = titulo(); Ia.roteiro = [[alvo]]; m.digitadas.put("escreve oi pro Marcelo"); ok(espera(lambda: pergunta(1)), "não pediu para enviar: pergunta"); time.sleep(.5); ok(titulo() == antes, "e não clica enquanto espera"); b = apertar("Não"); ok(b, "acha o «Não» na camada", b); time.sleep(1.5); ok(titulo() == antes, "«Não» com o mouse: não envia")
    Ia.roteiro = [[alvo]]; m.digitadas.put("escreve oi pro Marcelo"); espera(lambda: pergunta(2)); time.sleep(.5); t0 = time.perf_counter(); b = apertar("Pode"); ok(espera(lambda: "enviou" in titulo(), 4), "«Pode» com o mouse: envia", f"{titulo()} em {1000 * (time.perf_counter() - t0):.0f} ms, do começo do movimento"); ok(len([1 for q, _ in ev if q == "perguntar"]) == 2, "e não pergunta de novo")
    print("   recados", rec, "| eventos", [(q, k.get("estado") or k.get("texto")) for q, k in ev][-12:])
    ok(tw.u32.GetForegroundWindow() == NAV, "a janela dela continua na frente"); n0 = titulo(); Ia.roteiro = [[{"acao": "esperar", "segundos": 3}, alvo]]; m.digitadas.put("envia pro Marcelo"); time.sleep(.6); b = apertar("Parar") or apertar("Interromper"); time.sleep(3.2); ok(b and titulo() == n0, "o botão de parar, com o mouse: larga o pedido", b)
    m.sair.set(); m.aberto.clear(); time.sleep(1)
finally:
    if 'casca' in globals(): subprocess.run(["taskkill", "/F", "/T", "/PID", str(casca.pid)], capture_output=True)
    subprocess.run(["powershell", "-NoProfile", "-Command", f"Get-CimInstance Win32_Process -Filter \"Name='{os.path.basename(CH)}'\" | ? {{ $_.CommandLine -like '*{os.path.basename(d)}*' }} | % {{ Stop-Process -Id $_.ProcessId -Force }}"], capture_output=True)
print("TUDO OK" if not falhas else f"{falhas} FALHA(S)")
