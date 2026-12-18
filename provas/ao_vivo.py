"""O programa inteiro, como a pessoa usa: casca, motor, escuta do nome, ajustes e diário, numa pasta de dados de prova. Só o microfone é de mentira.   python -X utf8 provas/ao_vivo.py <saida.txt> <pasta das falas> [som de conversa.wav]
Abre e fecha pela voz, obedece, interrompe, não ouve o ditado do Transcript, ignora conversa ao fundo, e fecha o que abriu."""
import ctypes, glob, json, os, shutil, subprocess, sys, tempfile, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "provas")); sys.stdout = open(sys.argv[1], "w", encoding="utf-8", buffering=1); F = sys.argv[2]
import guarda; guarda.exigir()
from rasante import telas_windows as tw
D = os.path.join(tempfile.gettempdir(), f"rasante-ao-vivo-{int(time.time())}"); M = os.path.join(D, "mic"); os.makedirs(M); ruins = []
json.dump({"atalho": "Control+Alt+Shift+F11", "passeio": 1, "gravar": False, "dormir_min": 30, "chamar": True, "diario": True, **json.loads(os.environ.get("AJUSTES", "{}"))}, open(os.path.join(D, "config.json"), "w"))
el = os.path.join(R, "interface/camada/node_modules/electron/dist/electron.exe")
casca = subprocess.Popen([el, os.path.join(R, "interface/camada"), "--user-data-dir=" + D], env={**os.environ, "RASANTE_MIC_FALSO": M, "PYTHONPATH": os.path.join(R, "provas/mic_falso")})
antes = set(tw.janelas()); u = tw.u32


def camada():
    """A janela transparente desta prova está na tela?"""
    achou = []

    def uma(h, _):
        pid = ctypes.c_ulong(); u.GetWindowThreadProcessId(h, ctypes.byref(pid)); b = ctypes.create_unicode_buffer(60); u.GetWindowTextW(h, b, 60)
        if pid.value == casca.pid and b.value == "Rasante": achou.append(bool(u.IsWindowVisible(h)))
        return True
    u.EnumWindows(tw._CADA(uma), 0); return any(achou)


def fala(n): a = glob.glob(f"{F}/{n}-*.wav")[0]; shutil.copy(a, os.path.join(M, "f.tmp")); os.replace(os.path.join(M, "f.tmp"), os.path.join(M, "fala.wav")); return time.perf_counter() + (os.path.getsize(a) - 44) / 32000


def ate(cond, s):
    fim = time.perf_counter() + s
    while time.perf_counter() < fim:
        if cond(): return True
        time.sleep(.03)
    return False


def diz(nome, certo, extra=""): print(("OK     " if certo else "FALHOU ") + nome + (f" · {extra}" if extra else "")); certo or ruins.append(nome)
def novas(): return [t for h, t in tw.janelas().items() if h not in antes and t != "Rasante"]
def diario(): return [json.loads(l) for a in glob.glob(D + "/diario/*.jsonl") for l in open(a, encoding="utf-8")]


try:
    time.sleep(14); diz("começa fechado", not camada())
    for k in range(6):                                          # o modelo de voz ainda pode estar abrindo
        c = fala("30"); 
        if ate(camada, 5): break
    diz("«Rasante, ativar» abre", camada(), f"{1000 * (time.perf_counter() - c):.0f} ms depois de calar, tentativa {k + 1}"); time.sleep(6)
    c = fala("26"); ok = ate(lambda: any("alculadora" in t for t in novas()), 6); diz("obedece: «Abre a calculadora»", ok, f"{1000 * (time.perf_counter() - c):.0f} ms"); time.sleep(2.5)
    k = ctypes.WinDLL("kernel32"); k.CreateEventW.restype = ctypes.c_void_p; k.SetEvent.argtypes = k.ResetEvent.argtypes = k.CloseHandle.argtypes = (ctypes.c_void_p,); h = k.CreateEventW(None, True, True, "Local\\GaldurTranscript.gravando"); k.SetEvent(h); time.sleep(.6)
    n = len(diario()); fala("29"); time.sleep(4); diz("não ouve o ditado do Transcript", camada()); k.ResetEvent(h); k.CloseHandle(h); time.sleep(1)
    fala("25"); ok = ate(lambda: not any("alculadora" in t for t in novas()), 6); diz("fecha o que abriu", ok); time.sleep(2)
    if len(sys.argv) > 3:
        shutil.copy(sys.argv[3], os.path.join(M, "fundo.wav")); n = len(diario()); time.sleep(40); os.remove(os.path.join(M, "fundo.wav")); time.sleep(6); diz("40 s de conversa ao fundo", True, f"{len(diario()) - n} pedido(s) entendido(s) dela: {[x['disse'][:50] for x in diario()[n:]]}")
    c = fala("29"); ok = ate(lambda: not camada(), 7); diz("«Rasante, parar» fecha", ok, f"{1000 * (time.perf_counter() - c):.0f} ms (com a despedida na tela)"); time.sleep(3)
    c = fala("30"); ok = ate(camada, 6); diz("abre de novo pela voz", ok, f"{1000 * (time.perf_counter() - c):.0f} ms"); time.sleep(3); fala("29"); ate(lambda: not camada(), 7); time.sleep(1.5)
    if len(sys.argv) > 3:
        shutil.copy(sys.argv[3], os.path.join(M, "fundo.wav")); abriu = ate(camada, 40); diz("conversa de 40 s não abre o Rasante", not abriu); os.path.exists(os.path.join(M, "fundo.wav")) and os.remove(os.path.join(M, "fundo.wav"))
    l = diario(); diz("o diário guardou", any("calculadora" in x["disse"].lower() and x.get("ms") for x in l), str([(x["disse"][:30], x["fez"][:1], x.get("ms")) for x in l[:4]]))
finally:
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(casca.pid)], capture_output=True); subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process CalculatorApp -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    e = os.path.join(D, "motor-erro.txt"); print(open(e, encoding="utf-8", errors="replace").read()[-900:] if os.path.exists(e) else "sem erro do motor")
    print("TUDO OK" if not ruins else f"FALHAS: {ruins}"); shutil.rmtree(D, ignore_errors=True)
