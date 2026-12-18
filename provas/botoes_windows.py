"""Botões por número na tela de verdade, numa página que a própria prova abre num navegador de prova: a lista que a IA recebe, o item relido antes do clique, o número velho que não se clica
depois que a página mudou, o botão, o link, a caixa e o campo apertados sem mexer no mouse, a foto do modo privado só com a janela da frente, e o modo professor, que aponta e não aperta. A IA é de mentira; mãos, olhos e acessibilidade são de verdade.   python -X utf8 provas/botoes_windows.py <saida.txt>"""
import os, subprocess, sys, tempfile, time, types
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R); sys.stdout = open(sys.argv[1], "w", encoding="utf-8", buffering=1)
from rasante import telas_windows as tw
from rasante.voo import Voo
sys.path.insert(0, os.path.join(R, "provas")); import guarda; guarda.exigir()
falhas = 0


def ok(c, t, x=""):
    global falhas; falhas += not c; print(("ok    " if c else "FALHA ") + t, x)


PAG = """<!doctype html><meta charset=utf-8><title>botoes 0</title><body style="font:22px Segoe UI;margin:40px;background:#f4efe6"><h1>Botões</h1>
<p><button onclick="c('rotas');document.getElementById('s').style.marginTop='240px'">Rotas</button><p id=s><button onclick="c('salvou')">Salvar</button>
<p><a href="#ajuda" onclick="c('ajuda')">Ajuda</a><p><input aria-label="Cidade" oninput="c('cidade='+this.value)"><p><label><input type=checkbox onchange="c('marcou='+this.checked)"> Aceito</label>
<script>let k=0;function c(x){document.title='botoes '+(++k)+' '+x}</script>"""
d = os.path.join(tempfile.gettempdir(), f"rasante-botoes-{os.getpid()}"); os.makedirs(d); arq = os.path.join(d, "p.html"); open(arq, "w", encoding="utf-8").write(PAG)
CH = next(c for c in (os.path.expandvars(x) for x in (r"%ProgramFiles%\Google\Chrome\Application\chrome.exe", r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe", r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe")) if os.path.exists(c)); DELA = set(tw.janelas())
nav = subprocess.Popen([CH, f"--user-data-dir={d}", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--force-renderer-accessibility", "--window-position=120,90", "--window-size=900,640", "--app=file:///" + arq.replace("\\", "/")]); fim = time.time() + 20
while time.time() < fim and not (n := [h for h, t in tw.janelas().items() if h not in DELA and "botoes" in t]): time.sleep(.1)
NAV = n[0]; time.sleep(1.2); tw.para_frente(NAV); titulo = lambda: tw.janelas().get(NAV, ""); toque = tw._enviar


enviados = []                                                 # o que saiu pelo mouse e pelo teclado de verdade (o movimento de zero pixel, que traz a janela para a frente, não conta)


def so_na_prova(*e):
    if tw.u32.GetForegroundWindow() != NAV and any(x.type == 1 or x.u.mi.dwFlags & ~1 for x in e): raise PermissionError("janela da pessoa na frente")
    enviados.extend("tecla" if x.type == 1 else "mouse" for x in e if x.type == 1 or x.u.mi.dwFlags & ~1); toque(*e)


class Ia:
    def __init__(s, *a): s.a, s.ouviu = list(a), []
    def decidir(s, foto, texto, **k): s.ouviu.append(texto); foto(); x = s.a.pop(0) if s.a else {"acao": "pronto", "diz": "fim"}; return x if isinstance(x, list) else [x]


def voar(t, ia, fala):
    f = [[(fala, True)]]; Voo(t, ia, lambda: f.pop(0) if f else [], parar=lambda: not f and time.time() > fim2 or t.parou.is_set()).voar(lambda: not f)


def numero(lista, papel, nome):
    return next((int(l.split()[0][1:]) for l in lista.splitlines() if f"{papel} «{nome}»" in l), None)


tw._enviar = so_na_prova; t = tw.TelaWindows(); t.pessoa.ligar(); t.quadro(); t.antecipar(foto=False); time.sleep(1.2)
try:
    t0 = time.perf_counter(); lista = t.numerar(time.perf_counter()); ms = 1000 * (time.perf_counter() - t0)
    ok(all(numero(lista, p, n) for p, n in (("botão", "Rotas"), ("botão", "Salvar"), ("link", "Ajuda"), ("campo", "Cidade"), ("caixa", "Aceito"))), "a lista tem os botões, o link, o campo e a caixa, cada um com o seu papel", lista.replace("\n", " | ")[:300])
    ok(ms < 800, "ler a janela de novo, na hora, custa pouco", f"{ms:.0f} ms"); s = numero(lista, "botão", "Salvar"); v = t.conferir_numero(s); ok(v and v[0] == "Salvar", "o número relido na tela é o mesmo item", v)
    r = numero(lista, "botão", "Rotas"); a = t.conferir_numero(r); t.clicar(a[1] + a[3] // 2, a[2] + a[4] // 2); time.sleep(.5); ok("rotas" in titulo(), "o clique no meio do item cai nele", titulo())
    ok(t.conferir_numero(s) is None, "o «Salvar» desceu na página: o número velho não confere mais")
    ia = Ia({"acao": "clicar", "n": s}, {"acao": "pronto", "diz": "ok"}); antes = titulo(); fim2 = time.time() + 8; voar(t, ia, "salva o trajeto"); ok(titulo() == antes and "não cliquei: o #" in ia.ouviu[1], "pela IA, o número velho não vira clique: ela olha de novo", ia.ouviu[1][-160:] if len(ia.ouviu) > 1 else ia.ouviu)
    t.antecipar(foto=False); time.sleep(.8); lista = t.numerar(time.perf_counter()); s = numero(lista, "botão", "Salvar"); ok(t.conferir_numero(s), "relido logo depois da lista nova, com a página sendo lida por trás, confere")
    ia = Ia({"acao": "clicar", "n": s}, {"acao": "pronto", "diz": "ok"}); fim2 = time.time() + 8; voar(t, ia, "salva o trajeto"); time.sleep(.4)
    ok("salvou" in titulo(), "com a lista nova, «clicar #N» clica no item certo", titulo()); ok("Botões desta janela" in ia.ouviu[0] and f"#{s} botão «Salvar»" in ia.ouviu[0], "a lista vai junto com o pedido para a IA")

    # trabalhar sem tirar o mouse dela (18/12/2026)
    lista, p0 = t.numerar(time.perf_counter()), t._pos()
    for papel, nome, quer in (("botão", "Salvar", "salvou"), ("link", "Ajuda", "ajuda"), ("caixa", "Aceito", "marcou=true")):
        enviados.clear(); antes = titulo(); ia = Ia({"acao": "clicar", "n": numero(lista, papel, nome)}, {"acao": "pronto", "diz": "ok"}); fim2 = time.time() + 8; voar(t, ia, "preciso disso agora"); time.sleep(.4)
        ok(titulo() != antes and quer in titulo() and t._pos() == p0 and enviados == [], f"{papel} «{nome}»: apertado pelo próprio programa, e o ponteiro dela não saiu do lugar", (titulo(), t._pos(), p0, enviados))
    enviados.clear(); ia = Ia([{"acao": "clicar", "n": numero(lista, "campo", "Cidade")}, {"acao": "digitar", "texto": "Belo Horizonte"}], {"acao": "pronto", "diz": "ok"}); fim2 = time.time() + 8; voar(t, ia, "preenche a cidade"); time.sleep(.4)
    ok("cidade=Belo Horizonte" in titulo() and enviados == [] and t._pos() == p0, "o campo vazio recebe o texto pelo programa, sem teclado nem mouse, e a página fica sabendo", (titulo(), enviados))
    enviados.clear(); t.sem_mouse = False; ia = Ia({"acao": "clicar", "n": numero(lista, "botão", "Salvar")}, {"acao": "pronto", "diz": "ok"}); fim2 = time.time() + 8; voar(t, ia, "preciso disso agora"); time.sleep(.4)
    ok("salvou" in titulo() and "mouse" in enviados and t._pos() != p0, "com a opção desligada, vai com o mouse, como sempre", (titulo(), enviados[:4]))

    # modo privado (18/12/2026): a foto da IA só com a janela da frente
    import io
    from PIL import Image
    x1, y1, x2, y2 = tw.caixa(NAV); t.privado = True; im = Image.open(io.BytesIO(t.quadro()[0].grande)).convert("L"); na = lambda x, y: im.getpixel((min(im.width - 1, round((x - t.area[0]) * t.k)), min(im.height - 1, round((y - t.area[1]) * t.k))))
    fora = [(x, y) for x, y in ((x2 + 60, (y1 + y2) // 2), ((x1 + x2) // 2, y2 + 60), (t.area[2] - 30, t.area[3] - 30)) if t.area[0] <= x < t.area[2] and t.area[1] <= y < t.area[3]]
    ok(t._da_frente()[0] == (x1, y1, x2, y2) and na((x1 + x2) // 2, (y1 + y2) // 2) > 120 and fora and all(na(x, y) < 12 for x, y in fora), "modo privado: a página aparece, e o resto da tela vai preto", [na(x, y) for x, y in fora])
    t.privado = False

    # modo professor (18/12/2026): pela fala, aponta e não faz
    from rasante import reflexos
    vistos, av, fila, livre = [], [], [["modo professor"], ["como eu salvo o trajeto?"]], [True]; t.mostrar = lambda tipo, **k: vistos.append((tipo, k.get("x"), k.get("y"))); enviados.clear(); p0, antes = t._pos(), titulo(); s = numero(t.numerar(time.perf_counter()), "botão", "Salvar")

    def falas():
        if not fila or not livre[0]: return []
        livre[0] = False; return [(x, True) for x in fila.pop(0)]
    ia = Ia([{"acao": "clicar", "n": s}, {"acao": "pronto", "diz": ""}]); fim2 = time.time() + 10
    v = Voo(t, ia, falas, lambda q, d: av.append((q, d)) or livre.__setitem__(0, livre[0] or q in ("diz", "pergunta")), parar=lambda: time.time() > fim2 or t.parou.is_set(), reflexo=lambda f, nav: reflexos.ler(f, types.SimpleNamespace(achar=lambda d: None), nav, t.visivel)); v.voar(lambda: not fila and livre[0]); time.sleep(.4)
    b = t._botoes[s]; ok(titulo() == antes and enviados == [] and t._pos() == p0, "modo professor: o «Salvar» não foi apertado, e nem mouse nem teclado se mexeram", (titulo(), enviados))
    ok(any(q == "pousar" and b[1] <= x <= b[1] + b[3] and b[2] <= y <= b[2] + b[4] for q, x, y in vistos) and any(q == "anotar" for q, _ in av) and ("diz", "Clique em «Salvar».") in av, "a ave foi até o «Salvar», circulou e escreveu o que fazer", [x for x in av if x[0] in ("diz", "anotar", "modos")])
    ok(("modos", {"professor": True}) in av and t.so_mostra and "Modo professor" in ia.ouviu[0], "a fala «modo professor» ligou o modo, e a IA ficou sabendo"); t.so_mostra = False
finally:
    t.fechar(); nav.terminate(); subprocess.run(["taskkill", "/F", "/T", "/PID", str(nav.pid)], capture_output=True)
print("TUDO OK" if not falhas else f"{falhas} FALHA(S)")
