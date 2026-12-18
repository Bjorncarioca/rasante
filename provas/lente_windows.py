"""Modo de gravação, na tela de verdade: o gravador vê o Rasante, e a foto que vai para a IA continua sem ele.   python -X utf8 provas/lente_windows.py <saida.txt> <pasta das fotos>"""
import ctypes, json, os, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "provas"))
sys.stdout = open(sys.argv[1], "w", encoding="utf-8", buffering=1); F = sys.argv[2]; os.makedirs(F, exist_ok=True)
import guarda; guarda.exigir()
from PIL import Image, ImageChops, ImageStat
import casca
from rasante.telas_windows import TelaWindows
falhas = 0


def ok(c, t, x=""):
    global falhas; falhas += not c; print(("ok    " if c else "FALHA ") + t, x)


def dif(a, b):
    """Só o meio da janela de prova: a barra do Windows tem relógio."""
    k = lambda i: i.convert("L").resize((960, 600)).crop((0, 20, 960, 540)); return round(ImageStat.Stat(ImageChops.difference(k(a), k(b))).mean[0], 2)


def gravador(nome):
    """O que um gravador de tela enxerga (Desktop Duplication, a mesma fonte do OBS e da Ferramenta de Captura)."""
    p = f"{F}/{nome}.png"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "ddagrab=framerate=10,hwdownload,format=bgra", "-frames:v", "1", "-update", "1", p], creationflags=0x08000000, timeout=20); return Image.open(p)


dados = os.path.join(os.environ["TEMP"], "rasante-prova-camada"); os.makedirs(dados, exist_ok=True); json.dump({"gravar": True}, open(dados + "/config.json", "w"))
limpa = gravador("grava-0-limpa"); chao = dif(limpa, gravador("grava-0b-limpa")); p, c, rec = casca.abrir("camada"); cfg = lambda: [m for m in rec if m.get("tipo") == "config"][-1]
t = TelaWindows(c.enviar, gravando=lambda: cfg()["janela"] if cfg()["gravar"] else 0)
try:
    foto = lambda: Image.open(__import__("io").BytesIO(t.quadro()[0].grande))
    ok(chao < 1.2, "duas capturas sem nada por cima são iguais: o que passar disto é a camada", chao)
    a = time.perf_counter(); t._tirar(); fria = (time.perf_counter() - a) * 1000; ok(fria < 900 and not t.lente.morta, "a primeira foto, com a lente ainda fechada (ms)", round(fria))
    c.enviar("estado", estado="ouvindo"); c.enviar("legenda", texto="abre o maps e procura padaria", fim=False); time.sleep(1.5); v = gravador("grava-1-ligado"); f = foto(); f.save(F + "/grava-1-foto.png")
    ok(dif(limpa, v) > 3, "ligado: o gravador vê o Rasante", dif(limpa, v)); ok(dif(limpa, f) < 1.2, "ligado: a foto da IA não vê", dif(limpa, f)); d = []
    for _ in range(40): a = time.perf_counter(); t._tirar(); d.append((time.perf_counter() - a) * 1000)
    ok(sorted(d)[20] < 120, "a foto continua rápida (ms)", (round(sorted(d)[20]), round(max(d)))); ok(not t.lente.morta, "a lente segue viva")
    # foto nova é nova: uma janela colorida aparece entre uma e outra
    import tkinter as tk
    j = tk.Tk(); j.overrideredirect(True); j.attributes("-topmost", True); j.geometry("700x400+300+250"); j.configure(bg="#c01818"); j.update(); time.sleep(.4); f2 = foto(); ok(dif(f, f2) > 3, "a tela mudou, a foto mudou", dif(f, f2)); j.configure(bg="#1840c0"); j.update(); time.sleep(.3); f3 = foto(); cor = f3.resize(v.size).getpixel((650, 450)); ok(cor[2] > 120 > cor[0], "e é a cor de agora", cor); j.destroy(); time.sleep(.3)
    # foto que falha: a camada sai só daquela, com confirmação, e volta
    x = t.lente; t.lente = type("X", (), {"morta": False, "foto": lambda *a: None, "fechar": lambda s: None})(); n = len(rec); a = time.perf_counter(); f = foto(); ok(any(m.get("tipo") == "escondida" for m in rec[n:]), "a casca confirmou que sumiu antes da foto", round((time.perf_counter() - a) * 1000)); ok(dif(limpa, f) < 1.2, "a foto comum saiu sem a camada", dif(limpa, f)); t.lente = x; time.sleep(2)
    ok(cfg()["gravar"] is True and dif(limpa, gravador("grava-3-voltou")) > 3, "uma falha solta não muda a escolha dela, e a camada volta ao vídeo")
    # a lente morreu: some até fechar, e a escolha continua gravada
    c.enviar("esconder", de_vez=True); time.sleep(2); v = gravador("grava-2-morta"); ok(dif(limpa, v) < 1.2, "lente morta: o gravador não vê", dif(limpa, v)); ok(json.load(open(dados + "/config.json")).get("gravar") is True, "e a opção dela segue ligada para a próxima vez")
    # abrir e fechar 30 vezes não deixa janela nem alça para trás
    from rasante.lente import Lente
    k = ctypes.WinDLL("kernel32"); k.GetCurrentProcess.restype = ctypes.c_void_p; alcas = ctypes.c_ulong(); conta = lambda: (k.GetProcessHandleCount(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.byref(alcas)), alcas.value)[1]
    def ciclo(): l = Lente(); im = l.foto((0, 0, 800, 600), [cfg()["janela"]]); l.fechar(); l.linha.join(2); return im is not None and not l.linha.is_alive()
    x = t.lente; x.fechar(); x.linha.join(2); [ciclo() for _ in range(3)]; h0 = conta(); boas = sum(ciclo() for _ in range(30)); ok(boas == 30, "30 lentes abertas e fechadas", boas); l = Lente(); ok(l.foto((0, 0, 800, 600), [1]) is None, "janela que não existe: o Windows recusa, e não há foto com a camada"); l.fechar(); na_hora, fim = conta() - h0, time.time() + 15
    while conta() - h0 >= 40 and time.time() < fim: time.sleep(.5); __import__("gc").collect()      # o Windows e o .NET recolhem as linhas mortas aos poucos
    ok(conta() - h0 < 40, "sem deixar alça para trás (na hora, depois)", (na_hora, conta() - h0)); l = Lente(); tam = [(im := l.foto(a, [cfg()["janela"]])) and im.size for a in ((0, 0, 800, 600), (0, 0, *v.size), (0, 0, 640, 400), (0, 0, *v.size))]; ok(tam == [(800, 600), v.size, (640, 400), v.size], "muda de tamanho sem derrubar o programa", tam); l.fechar()
finally:
    t.fechar(); casca.fechar(p, c); os.remove(dados + "/config.json")
print("TUDO OK" if not falhas else f"{falhas} FALHAS")
