"""Ir para outro endereço na mesma aba, na tela de verdade: o endereço cai na barra, nunca na caixa de busca do alto da página nem no que ela estava escrevendo; «o que ele abriu» é só a aba dele.
   python -X utf8 provas/navegar_windows.py <saida.txt>"""
import http.server, json, os, subprocess, sys, tempfile, threading, time, urllib.parse
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "provas"))
sys.stdout = open(sys.argv[1], "w", encoding="utf-8", buffering=1)
import guarda; guarda.exigir()
from rasante import reflexos, telas_windows as tw
falhas, visitas, campos = 0, [], {}


def ok(c, t, x=""):
    global falhas; falhas += not c; print(("ok    " if c else "FALHA ") + t, x)


class Casa(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query); self.send_response(200 if u.path != "/campos" else 204); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
        if u.path == "/campos": campos.update({k: v[0] for k, v in q.items()}); return
        if u.path == "/favicon.ico": return
        visitas.append(self.path); foco = q.get("foco", ["b"])[0]
        self.wfile.write(f"""<!doctype html><html lang=pt-BR><meta charset=utf-8><title>Casa {u.path}</title><body style='margin:0;font:20px system-ui'><input id=b aria-label='Pesquisar no site' style='font:inherit;width:900px;padding:6px'><h1>Folha {q.get('p', ['1'])[0]}</h1>
<textarea id=t aria-label='Observações' rows=6 cols=60></textarea><script>const b=document.getElementById('b'),t=document.getElementById('t');if('{foco}'==='t')t.value='Prezado cliente, segue';({foco}).focus();setInterval(()=>fetch('/campos?b='+encodeURIComponent(b.value)+'&t='+encodeURIComponent(t.value)),150)</script></html>""".encode())


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Casa); threading.Thread(target=srv.serve_forever, daemon=True).start(); C = f"http://localhost:{srv.server_address[1]}"
pf = os.path.join(tempfile.gettempdir(), f"rasante-navegador-{os.getpid()}"); CH = os.environ.get("NAVEGADOR") or next(c for c in (os.path.expandvars(x) for x in (r"%ProgramFiles%\Google\Chrome\Application\chrome.exe", r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe")) if os.path.exists(c))
nav = lambda u: subprocess.Popen([CH, f"--user-data-dir={pf}", "--no-first-run", "--no-default-browser-check", "--force-renderer-accessibility", "--start-maximized", u]); DELA = set(tw.janelas())
todas0 = tw.TelaWindows.todas; tw.TelaWindows.todas = lambda self: [x for x in todas0(self) if x[0] not in DELA]; toque = tw._enviar


def so_nas_nossas(*e):
    if tw.u32.GetForegroundWindow() in DELA and any(x.type == 1 or x.u.mi.dwFlags & ~1 for x in e): raise PermissionError("a janela da frente é da pessoa")
    toque(*e)


try:
    nav(C + "/lista?p=1"); fim = time.time() + 15
    while time.time() < fim and not [h for h in tw.janelas() if h not in DELA]: time.sleep(.1)
    time.sleep(3); h = [x for x in tw.janelas() if x not in DELA][0]; tw.para_frente(h); tw._enviar = so_nas_nossas; t = tw.TelaWindows(lambda *a, **k: None, gravando=lambda: 0); time.sleep(3)

    def volta():                                               # perfil novo do Opera abre a «GX Corner» sozinho, por cima
        t.abas.quando = 0; a = next((a for a in t.abas.ler() if "Casa" in a[1]), None); a and t.rotulos.ir_para_aba(a[2]); time.sleep(.6)
    volta()
    ok(reflexos.so_mostra(C + "/lista?p=2", t.url_da_frente()), "lê o endereço inteiro na barra", t.url_da_frente()); visitas.clear(); t0 = time.perf_counter(); foi = t.navegar_aqui(C + "/lista?p=2"); gastou = time.perf_counter() - t0; f = t.rotulos.E.FocusedElement.Current; foi or print("      foco:", str(f.ControlType.ProgrammaticName), str(f.ClassName), repr(str(f.Name))[:40], t.rotulos.foco_area(), "na página:", t.rotulos.foco_na_pagina(), "frente é ela:", tw.u32.GetForegroundWindow() == h, "campo:", t.campo_em_foco(), repr(t.nome_do_campo())[:80], "título:", t._titulo(h)); time.sleep(1.5)
    ok(foi and any("p=2" in v for v in visitas), "com o foco na caixa de busca do alto, o endereço foi para a barra", (visitas, f"{gastou:.2f} s")); ok(campos.get("b", "") == "", "e a caixa de busca ficou vazia", repr(campos.get("b")))
    volta(); t.navegar_aqui(C + "/lista?p=3&foco=t"); time.sleep(1.8); visitas.clear(); foi = t.navegar_aqui(C + "/lista?p=4"); time.sleep(1.2); ok(not foi and not visitas, "ela escrevia nesta página: não troca", (foi, visitas)); ok(campos.get("t") == "Prezado cliente, segue", "e o texto dela está inteiro", repr(campos.get("t")))
    t._olhar_abas; time.sleep(.5); t.abas.quando = 0; antes = len(t.abas.ler()); t.meus = []; t.abrir_na_frente(lambda: nav(C + "/outra"), site=True); time.sleep(5.5); ok(len(t.meus) == 1 and t.meus[0][0] == "aba", "a aba que ele abriu é dele, e só ela", [(m[0], t.rotulos.nome_de(m[-1])[:30]) for m in t.meus if m[0] == "aba"])
    n = t.fechar_meus(); time.sleep(1.2); t.abas.quando = 0; nomes = [a[1] for a in t.abas.ler()]; ok(n == 1 and len(nomes) == antes and any("lista" in x for x in nomes), "fechou a dele e deixou a outra", nomes); t.fechar()
finally:
    subprocess.run(["powershell", "-NoProfile", "-Command", f"Get-CimInstance Win32_Process -Filter \"Name='{os.path.basename(CH)}'\" | ? {{ $_.CommandLine -like '*{os.path.basename(pf)}*' }} | % {{ Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }}"], capture_output=True)
    print("TUDO OK" if not falhas else f"{falhas} FALHAS"); import atexit; atexit._run_exitfuncs(); sys.stdout.flush()
os._exit(0)
