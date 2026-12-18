"""A prova do 1 segundo: comandos FALADOS (som gravado no lugar do microfone, no ritmo da fala), casca, motor e IA de verdade, num navegador com perfil de prova. Mede em milésimos, a partir do instante em que a pessoa cala:
texto pronto · primeira ação · tela reagiu.   python -X utf8 provas/cronometro.py <saida.txt> <pasta das falas> <pasta das fotos> [01 02 …]"""
import ctypes, glob, json, os, statistics as st, subprocess, sys, tempfile, threading, time, wave
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
sys.stdout = open(sys.argv[1], "w", encoding="utf-8", buffering=1); FALAS, F = sys.argv[2], sys.argv[3]; os.makedirs(F, exist_ok=True)
import numpy as np
from PIL import Image, ImageChops, ImageGrab, ImageStat
from rasante import microfone, motor as mt, reflexos, telas_windows as tw

ESPERA = {"01": 5, "04": 5, "06": 5, "09": 4, "10": 4, "13": 4}          # depois da ação, quanto a página tem para assentar antes do próximo comando


class Tocador:
    """Microfone de mentira: silêncio de sala, e a fala quando mandam."""
    fila = []

    def __init__(self, *a): self.r, self.t, self.pos, self.som = np.random.default_rng(3), None, 0, None
    def iniciar(self): self.t = time.perf_counter()
    def encerrar(self): pass
    def tocar(self, arq): w = wave.open(arq); self.som, self.pos = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768, 0

    def ler(self, espera=.1):
        self.t += .02; f = self.t - time.perf_counter()
        if f > 0: time.sleep(f)
        b = self.r.normal(0, .0008, 320).astype(np.float32)
        if self.som is not None:
            p = self.som[self.pos:self.pos + 320]; self.pos += 320
            if len(p): b[:len(p)] += p
            else: self.som = None
        return b


from rasante import cerebro as ce, voo as vo
etapas = []; foto0, dec0 = vo.Voo._foto, ce.CerebroDuplo.decidir


def foto(self):
    t0 = time.perf_counter(); j = foto0(self); etapas.append(("foto", t0, time.perf_counter())); return j


def decidir(self, j, texto, ao_ponto=None, conferir=lambda a: False, largar=lambda: False, ao_texto=None):
    t0 = time.perf_counter(); certo = []; apostou = bool(self.aposta and self.aposta[0] == texto)

    def confere(a): t = time.perf_counter(); v = conferir(a); certo.append((v, round(1000 * (time.perf_counter() - t)))); return v
    r = dec0(self, j, texto, ao_ponto, confere, largar, ao_texto); etapas.append(("ia", t0, time.perf_counter(), self.quem, *self.ultimas, certo, apostou)); return r


def cronos(classe, nome):
    f0 = getattr(classe, nome)

    def f(self, *a, **k):
        t0 = time.perf_counter()
        try: return f0(self, *a, **k)
        finally:
            if time.perf_counter() - t0 > .03: etapas.append((nome, t0, time.perf_counter()))
    setattr(classe, nome, f)


for c_, n_ in ((tw.TelaWindows, "rotulo"), (tw.TelaWindows, "trazer"), (tw.TelaWindows, "clicar"), (tw.TelaWindows, "_mover"), (tw.TelaWindows, "fez_efeito"), (tw.TelaWindows, "digitar"), (tw.TelaWindows, "tecla"), (tw.TelaWindows, "abrir_na_frente"), (tw.TelaWindows, "ir_para_site"), (tw.TelaWindows, "ir_para_programa"), (tw.TelaWindows, "texto"), (tw.Rotulos, "links"), (tw.Rotulos, "guias"), (tw.Rotulos, "_rolar_ate"), (vo.Voo, "_atalhos"), (vo.Voo, "_janela")): cronos(c_, n_)
vo.Voo._foto, ce.CerebroDuplo.decidir = foto, decidir


class Carga(threading.Thread):
    """Quanto do processador está ocupado, e por quem, a cada décimo de segundo."""
    def __init__(self): super().__init__(daemon=True); self.pontos = []; self.start()

    def run(self):
        k = ctypes.windll.kernel32; a = [ctypes.c_ulonglong() for _ in range(3)]; ant = None
        while True:
            k.GetSystemTimes(*[ctypes.byref(x) for x in a]); v = [x.value for x in a]
            if ant and (tot := v[1] - ant[1] + v[2] - ant[2]): self.pontos.append((time.perf_counter(), 100 * (1 - (v[0] - ant[0]) / tot)))
            ant = v; time.sleep(.1)

    def entre(self, t0, t1): x = [c for t, c in self.pontos if t0 <= t <= t1]; return f"{st.mean(x):.0f}%" if x else "?"


carga = Carga()
mic = Tocador(); microfone.Microfone = lambda nome: mic
perfil = os.path.join(tempfile.gettempdir(), f"rasante-navegador-{os.getpid()}-{int(time.time())}"); os.makedirs(perfil)          # mkdtemp fecharia a pasta para o navegador, que se abre sem privilégio de administrador
CH = next(c for c in (os.path.expandvars(x) for x in (r"%ProgramFiles%\Google\Chrome\Application\chrome.exe", r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe", r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe")) if os.path.exists(c))   # perfil de prova: nunca o da pessoa
chrome = lambda *a: subprocess.Popen([CH, f"--user-data-dir={perfil}", "--no-first-run", "--no-default-browser-check", "--lang=pt-BR", "--disable-sync", "--mute-audio", "--force-renderer-accessibility", "--start-maximized", *a])
original = reflexos.abrir
reflexos.abrir = lambda o: chrome(o) if o.startswith("http") else original(o)

# TRAVA: só as janelas que nasceram nesta prova recebem toque; as da pessoa, nunca
DELA = set(tw.janelas()); nossas = lambda: [h for h in tw.janelas() if h not in DELA]
todas0 = tw.TelaWindows.todas; tw.TelaWindows.todas = lambda self: [x for x in todas0(self) if x[0] not in DELA]      # «usar o que já está aberto» também só enxerga o que a prova abriu


sys.path.insert(0, os.path.join(R, "provas")); import guarda; guarda.exigir()
chrome("about:blank"); fim = time.time() + 15
while time.time() < fim and not nossas(): time.sleep(.1)
time.sleep(1.5); NAV = nossas()[0]; tw.para_frente(NAV); toque = tw._enviar


def so_nas_nossas(*e):
    h = tw.u32.GetForegroundWindow()
    if h in DELA and any(x.type == 1 or x.u.mi.dwFlags & ~1 for x in e): raise PermissionError("a janela da frente é da pessoa, não da prova")
    toque(*e)


tw._enviar = so_nas_nossas

FILME = os.environ.get("FILMAR", ""); filme = None
if FILME:                                                      # com a camada visível na captura, e um clarão para acertar o som depois
    filme = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "ddagrab=output_idx=0:framerate=30:draw_mouse=0,hwdownload,format=bgra", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p", FILME + ".mp4"], stdin=subprocess.PIPE, creationflags=0x08000000)
    time.sleep(2.5); import tkinter as tk
    j = tk.Tk(); j.attributes("-fullscreen", True, "-topmost", True); j.configure(bg="white"); j.update(); CLARAO = time.perf_counter(); time.sleep(.35); j.destroy(); time.sleep(.5); sons = []; tw.para_frente(NAV)
MODO = "visivel" if FILME else "camada"
dados = os.path.join(os.environ["TEMP"], "rasante-prova-" + MODO); porta = os.path.join(dados, "prova-porta.json")
if os.path.exists(porta): os.remove(porta)
casca = subprocess.Popen([os.path.join(R, "interface/camada/node_modules/electron/dist/electron.exe"), os.path.join(R, "interface/camada"), "--user-data-dir=" + dados], env={**os.environ, "RASANTE_PROVA": MODO})
while not os.path.exists(porta): time.sleep(.1)
d = json.load(open(porta)); m = mt.Motor(d["porta"], d["senha"]); enviar = m.canal.enviar; ev = []


def espia(tipo, **k):
    if tipo != "voz": ev.append((time.perf_counter(), tipo, k))
    enviar(tipo, **k)


m.canal.enviar = espia; threading.Thread(target=m.rodar, daemon=True).start()
fim = time.time() + 60
while time.time() < fim and not (m.tela and m.cerebro and m.ouvido and getattr(m.cerebro, "c", None)): time.sleep(.1)
time.sleep(2.5); linhas = []; mini = lambda: ImageGrab.grab().convert("L").resize((320, 200))
for arq in sorted(glob.glob(FALAS + "/*.wav")):
    n = os.path.basename(arq)[:-4]
    if sys.argv[4:] and n[:2] not in sys.argv[4:]: continue
    if tw.u32.GetForegroundWindow() in DELA and not tw.para_frente(NAV): print(f"{n}: não consegui pôr o navegador de prova na frente; pulei"); continue
    time.sleep(.3); ev.clear(); etapas.clear(); base = mini(); calou0 = m.ouvido.calou; mic.tocar(arq); ult = time.perf_counter(); FILME and sons.append((round(ult - CLARAO, 3), os.path.basename(arq))); mudou = None; fim = ult + 45; calou = None; pronto = None
    while time.perf_counter() < fim:
        if calou is None and m.ouvido.calou != calou0: calou = m.ouvido.calou
        if calou and mudou is None and time.perf_counter() > calou:
            x = mini()
            if ImageStat.Stat(ImageChops.difference(base, x)).mean[0] > .9: mudou = time.perf_counter()
        else: time.sleep(.01)
        pronto = next((t for t, q, k in ev if q == "estado" and k.get("estado") == "pronto" or q in ("responder", "perguntar")), None)
        if pronto and (mudou or time.perf_counter() > pronto + 2): break
    cartao = next((k["texto"] for t, q, k in reversed(ev) if q == "escrever"), None); t_cartao = next((t for t, q, k in ev if q == "escrever"), None); print(f"      {n}: {len(nossas())} janela(s), {sum(len(m.tela.rotulos.guias(h)) for h in nossas() if tw.classe(h) == 'Chrome_WidgetWin_1') if m.tela else 0} aba(s)" + (f" · cartão começou em {1000 * (t_cartao - calou):.0f} ms: «{cartao[:700]}»" if cartao and calou else ""))
    texto = next((k["texto"] for t, q, k in ev if q == "legenda" and k.get("fim")), "?"); t_texto = next((t for t, q, k in ev if q == "legenda" and k.get("fim")), None); t1 = next((k["ms"] for t, q, k in ev if q == "tempo"), None); resp = next((k["texto"] for t, q, k in ev if q in ("responder", "perguntar")), "")
    ms = lambda t: f"{1000 * (t - calou):5.0f}" if t and calou else "    —"; voos = next((t for t, q, k in ev if q == "voar"), None)
    time.sleep(ESPERA.get(n[:2], 2)); ImageGrab.grab().save(f"{F}/{n}.png")
    print(f"{n:12} texto {ms(t_texto)} · cursor voa {ms(voos)} · 1ª ação {t1 if t1 is not None else '—':>5} · tela mudou {ms(mudou)} · acabou {ms(pronto)} ms | {getattr(m.cerebro, 'quem', ''):9} | «{texto}» {('→ ' + resp) if resp else ''}")
    print(f"      processador: antes {carga.entre(ult - 1.2, ult)}, falando {carga.entre(ult, calou or ult)}, depois {carga.entre(calou or ult, pronto or fim)} · transcrever {1000 * m.ouvido.custo:.0f} ms · ler os nomes {1000 * m.tela.s_nomes:.0f} ms ({len((m.tela._nomes or (0, 0, []))[2])})")
    for e in sorted(etapas, key=lambda e: e[1])[:40]:
        if e[0] != "ia": print(f"      {e[0]:10} {ms(e[1])} → {ms(e[2])}")
        else: f, c = e[4], e[5]; print(f"      ia   {ms(e[1])} → {ms(e[2])} {e[3]}{' (já pensava)' if e[7] else ''} | rápida {1000 * (f.s or 0):.0f} «{f.dito[:170]}» confere {e[6]} | cuidadosa {1000 * (c.s or 0):.0f} «{c.dito[:170]}»".replace("\n", " / "))
    linhas.append((n, t1, 1000 * (mudou - calou) if mudou and calou else None))
a = [x[1] for x in linhas if x[1] is not None]; b = [x[2] for x in linhas if x[2]]
if a: print(f"\n1ª ação: mediana {st.median(a):.0f} ms, pior {max(a):.0f} ms, até 1 s em {sum(x <= 1000 for x in a)}/{len(a)} · tela mudou: mediana {st.median(b):.0f} ms" if b else a)
if os.environ.get("BANCADA"):                                  # a mesma IA e o mesmo pedido, tirando uma peça de cada vez do caminho
    f = m.tela.assentar(0, .5); d = ce.CerebroDuplo(); d._perguntar(f, "Ela disse até agora: oi", None)[1].fim.wait(20)

    def lote(nome):
        x, t0 = [], time.perf_counter()
        for _ in range(8): r, c = d._perguntar(f, "Ela disse até agora: clica em rotas", None); r.fim.wait(20); c.fim.wait(20); x.append((1000 * (r.s or 9), 1000 * (c.s or 9)))
        print(f"{nome:22} rápida {st.median(a for a, _ in x):5.0f} {[round(a) for a, _ in x]} cuidadosa {st.median(b for _, b in x):5.0f} {[round(b) for _, b in x]} processador {carga.entre(t0, time.perf_counter())}")
    nav = f"Get-CimInstance Win32_Process -Filter \"Name='{os.path.basename(CH)}'\" | ? {{ $_.CommandLine -like '*{os.path.basename(perfil)}*' }} | % {{ Stop-Process -Id $_.ProcessId -Force }}"
    lote("tudo aberto"); m.aberto.clear(); time.sleep(2); lote("ouvido e mãos parados"); subprocess.run(["powershell", "-NoProfile", "-Command", nav], capture_output=True); time.sleep(1); lote("sem o navegador"); subprocess.run(["taskkill", "/F", "/T", "/PID", str(casca.pid)], capture_output=True); time.sleep(1); lote("sem a camada"); d.fechar()
if filme: filme.communicate(b"q", 15); json.dump(sons, open(FILME + ".json", "w"))
m.sair.set(); m.aberto.clear(); time.sleep(1.5); casca.terminate()
for p in (casca.pid,): subprocess.run(["taskkill", "/F", "/T", "/PID", str(p)], capture_output=True)
subprocess.run(["powershell", "-NoProfile", "-Command", f"Get-CimInstance Win32_Process -Filter \"Name='{os.path.basename(CH)}'\" | ? {{ $_.CommandLine -like '*{os.path.basename(perfil)}*' }} | % {{ Stop-Process -Id $_.ProcessId -Force }}; Get-Process CalculatorApp -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
