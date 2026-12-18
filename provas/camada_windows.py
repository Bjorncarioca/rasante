"""A camada de verdade por cima da tela de verdade, com a janela de prova embaixo: aparece bonita para a pessoa, some da foto da IA, o clique e o teclado passam por ela, e a ave chega onde o mouse chega.
Uso: python -X utf8 provas/camada_windows.py <saida.txt> <pasta das fotos>"""
import json, os, subprocess, sys, threading, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
sys.stdout = open(sys.argv[1], "w", encoding="utf-8", buffering=1); F = sys.argv[2]; os.makedirs(F, exist_ok=True)
from PIL import ImageChops, ImageGrab, ImageStat
from rasante.canal import Canal
from rasante.telas_windows import TelaWindows, u32
sys.path.insert(0, os.path.join(R, "provas")); import guarda; guarda.exigir()
falhas = 0


def ok(c, t, x=""):
    global falhas; falhas += not c; print(("ok    " if c else "FALHA ") + t, x)


def abrir(modo):
    dados = os.path.join(os.environ["TEMP"], "rasante-prova-" + modo); porta = os.path.join(dados, "prova-porta.json")
    if os.path.exists(porta): os.remove(porta)
    p = subprocess.Popen([os.path.join(R, "interface/camada/node_modules/electron/dist/electron.exe"), os.path.join(R, "interface/camada"), "--user-data-dir=" + dados], env={**os.environ, "RASANTE_PROVA": modo})
    fim = time.time() + 20
    while not os.path.exists(porta) and time.time() < fim: time.sleep(.1)
    d = json.load(open(porta)); rec = []; c = Canal(d["porta"], d["senha"], rec.append); time.sleep(1.2)
    return p, c, rec


def fechar(p, c):
    c.fechar(); p.terminate(); p.wait(8); subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True); time.sleep(.6)


def etiqueta(foto):
    """A etiqueta clara com o botão escuro está no alto, no meio?"""
    k = foto.crop((round(L * .4), round(A * .05), round(L * .6), round(A * .11))).convert("L"); r = limpa.crop((round(L * .4), round(A * .05), round(L * .6), round(A * .11))).convert("L"); return igual(k, r)


def igual(a, b): return ImageStat.Stat(ImageChops.difference(a.convert("L"), b.convert("L"))).mean[0]


limpa = ImageGrab.grab(); L, A = limpa.size
p, c, rec = abrir("visivel")
try:
    ok(any(m.get("tipo") == "config" for m in rec), "a casca aceita o motor com a senha")
    def voz(s, v=.8):
        for i in range(int(s * 40)):
            import math; c.enviar("voz", volume=v * (.55 + .45 * math.sin(i / 3)), graves=.6 * v, agudos=.5 * v * abs(math.sin(i / 2))); time.sleep(.025)
    c.enviar("estado", estado="ouvindo"); c.enviar("legenda", texto="cadastra a Marina, da Lume", fim=False); voz(1.6); ImageGrab.grab().save(F + "/1-ouvindo.png")
    d = igual(limpa, ImageGrab.grab()); ok(1 < d < 60, "a camada aparece, transparente, com a tela por baixo", round(d, 1))
    c.enviar("legenda", texto="cadastra a Marina, da Lume", fim=True); c.enviar("estado", estado="agindo", texto="Cadastrando a Marina"); t = TelaWindows(c.enviar)
    x, y = 640, round(t.alt * t.k * .55); threading.Timer(.16, lambda: ImageGrab.grab().save(F + "/2-voando.png")).start(); t.clicar(x, y); time.sleep(.12); ImageGrab.grab().save(F + "/3-clique.png"); time.sleep(.3)
    antes = (t.campo_em_foco() or ("", ""))[1]; t.digitar("oi marina"); time.sleep(.15); ImageGrab.grab().save(F + "/4-digitando.png"); time.sleep(.4); depois = (t.campo_em_foco() or ("", ""))[1]
    ok("oi marina" in depois and "oi marina" not in antes, "o clique e o teclado atravessam a camada e caem no programa de baixo", repr(depois[-20:])); ok("Prova do Rasante" in t.janela(), "a camada não rouba a frente", t.janela()[:40])
    c.enviar("anotar", forma="circulo", x=round(L * .5), y=round(A * .5), l=260, a=90, texto="aqui"); c.enviar("anotar", forma="seta", x=round(L * .5), y=round(A * .5), l=200, a=90); time.sleep(1.1); ImageGrab.grab().save(F + "/5-anotando.png"); c.enviar("limpar")
    c.enviar("estado", estado="perguntando"); c.enviar("perguntar", texto="Isso envia a mensagem. Posso?", segundos=20); time.sleep(1); ImageGrab.grab().save(F + "/6-perguntando.png")
    c.enviar("estado", estado="pausado", texto="Você está no controle"); time.sleep(1); ImageGrab.grab().save(F + "/7-pausado.png")
    for n in ("3-clique", "4-digitando", "5-anotando", "6-perguntando", "7-pausado"): v = etiqueta(__import__("PIL.Image").Image.open(f"{F}/{n}.png")); ok(v > 2, f"a camada continua na frente em «{n}»", round(v, 1))
    c.enviar("estado", estado="ouvindo"); time.sleep(.6); t.tecla("Ctrl+Z"); n = len(rec)
    t.fechar()
finally:
    fechar(p, c)
time.sleep(.8); limpa2 = ImageGrab.grab(); limpa2.save(F + "/8-antes.png"); p, c, rec = abrir("camada")
try:
    c.enviar("estado", estado="ouvindo"); c.enviar("voz", volume=1, graves=1, agudos=1); time.sleep(1); foto = ImageGrab.grab(); foto.save(F + "/8-o-que-a-ia-ve.png"); so = (0, 0, L, round(A * .94)); d = igual(limpa2.crop(so), foto.crop(so)); ok(d < .6, "a foto que a IA recebe não tem nada da camada", round(d, 2))
finally:
    fechar(p, c)
print("TUDO OK" if not falhas else f"{falhas} FALHA(S)")
