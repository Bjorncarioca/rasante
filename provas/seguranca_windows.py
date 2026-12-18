"""As seguranças na tela de verdade, na janela de prova: a pessoa pega o mouse, digita, aperta Esc duas vezes, a janela troca no meio da digitação, dois pilotos ao mesmo tempo, clique pelo nome.
python -X utf8 provas/seguranca_windows.py <saida.txt>      (com provas/janela_prova.ps1 aberta)"""
import os, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout = open(sys.argv[1], "w", encoding="utf-8", buffering=1)
from rasante import telas_windows as tw
from rasante.voo import Cancelado, Encerrado, Pausa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import guarda; guarda.exigir()
u32, falhas = tw.u32, 0


def ok(c, t, x=""):
    global falhas; falhas += not c; print(("ok    " if c else "FALHA ") + t, x)


def solto(f):
    try: f(); return None
    except (Encerrado, Pausa, Cancelado) as e: return f"{type(e).__name__}: {e}"


def letra(vk, marca=False): (tw._enviar(tw._ENT(1, tw._U(ki=tw._TEC(vk, 0, 0, 0, tw._marca()))), tw._ENT(1, tw._U(ki=tw._TEC(vk, 0, 2, 0, tw._marca())))) if marca else (u32.keybd_event(vk, 0, 0, 0), time.sleep(.04), u32.keybd_event(vk, 0, 2, 0)))


PROVA = next(h for h, n in tw.janelas().items() if "Prova do Rasante" in n); tw.para_frente(PROVA); time.sleep(.4)
t = tw.TelaWindows(); t.pessoa.ligar(); t.quadro(); meio = 640, round(t.alt * t.k / 2)
ok("Prova do Rasante" in t.janela(), "a janela de prova está na frente", t.janela()[:40])
t.clicar(*meio); time.sleep(.3); ok(not t.parou.is_set() and t.pessoa.quando is None, "o clique do próprio Rasante não conta como a pessoa")
t.digitar("oi\nrasante"); time.sleep(.3); c = t.campo_em_foco(); ok(c and c[1].replace("\r", "").endswith("oi\nrasante"), "digita com quebra de linha", repr(c and c[1][-12:])); ok(t.botao_em_foco() == "", "foco num campo não é botão", t.botao_em_foco())
ok(t.area[2] - t.area[0] == t.larg and t._ponto(0, 0) == (t.area[0], t.area[1]) and t._ponto(1e6, 1e6) == (t.area[2] - 1, t.area[3] - 1), "a foto e o clique usam o monitor da janela da frente", t.area)

# nomes
t.antecipar(foto=False); time.sleep(.8); n = [x[0] for x in t.nomes()]; ok("Novo documento" in n, "lê os nomes do que há na janela", f"{n[:5]} em {1000 * t.s_nomes:.0f} ms"); v = t.visivel("novo documento"); ok(v and abs(v[1] * 1 / t.k + t.area[0] - next(x for x in t.nomes() if x[0] == "Novo documento")[1]) < 3, "acha pelo nome, no lugar certo", v); ok(t.visivel("botão que não existe") is None, "nome que não existe: não inventa")

# dois pilotos
ruins = 0
for i in range(12):
    t.adiantar(100 + 80 * i, 200 + 20 * i); time.sleep(.02 * (i % 5)); threading.Thread(target=lambda: t.adiantar(1100 - 60 * i, 300)).start(); x, y = 400 + 30 * i, 420
    try: t.clicar(x, y)
    except Pausa as e: ruins += 1; t.retomar(); continue
    ruins += t._pos() != t._ponto(x, y); time.sleep(.05); ruins += t._pos() != t._ponto(x, y)
ok(ruins == 0, "palpite e clique ao mesmo tempo: o clique manda, e ele não se confunde com a pessoa", f"{ruins} erro(s) em 12")

# a pessoa manda
x, y = t._pos(); t0 = time.perf_counter(); u32.SetCursorPos(x + 60, y + 40)      # como a mão dela faria, num touchpad que não se identifica
while t.pessoa.quando is None and time.perf_counter() - t0 < 1: time.sleep(.002)
ok(t.pessoa.quando is not None and time.perf_counter() - t0 < .1, "pegou o mouse: solta", f"em {1000 * (time.perf_counter() - t0):.0f} ms"); ok("Pausa" in (solto(lambda: t.clicar(*meio)) or "") and "Pausa" in (solto(lambda: t.digitar("x")) or "") and "Pausa" in (solto(lambda: t.tecla("Tab")) or ""), "e nenhum clique, letra ou tecla sai depois disso")
ok(not t.quieto(1.0), "ainda não devolveu o controle"); time.sleep(1.1); ok(t.quieto(1.0), "parou de mexer: pode retomar"); t.retomar(); ok(solto(lambda: t.clicar(*meio)) is None, "retomou e voltou a clicar")
conta = len((t.campo_em_foco() or ("", ""))[1]); e = []
th = threading.Thread(target=lambda: e.append(solto(lambda: t.digitar("palavra " * 400)))); th.start(); time.sleep(.25); u32.SetCursorPos(x + 300, y + 200); th.join(6); time.sleep(.2); foi = len((t.campo_em_foco() or ("", ""))[1]) - conta
ok(e and "Pausa" in (e[0] or "") and 0 < foi < 3200, "pegou o mouse no meio da digitação: para ali", f"{foi} de 3200 letras"); t.retomar(); t.tecla("Ctrl+Z")

# Esc
for i in range(2): letra(0x1B, marca=True) if False else t.tecla("Esc"); time.sleep(.08)
time.sleep(.3); ok(not t.parou.is_set(), "o Esc do próprio Rasante não encerra")
letra(0x1B); time.sleep(1.1); letra(0x1B); time.sleep(.2); ok(not t.parou.is_set(), "dois Esc separados por mais de 0,8 s não encerram"); time.sleep(1); letra(0x1B); time.sleep(.15); letra(0x1B); time.sleep(.2); ok(t.parou.is_set() and "Encerrado" in (solto(lambda: t.clicar(*meio)) or ""), "Esc duas vezes encerra", t.motivo)

# «para» no meio do texto e do voo
t3 = tw.TelaWindows(); t3.pessoa.ligar(); t3.quadro(); t3.clicar(*meio); e = []; th = threading.Thread(target=lambda: e.append(solto(lambda: t3.digitar("palavra " * 400)))); th.start(); time.sleep(.2); t0 = time.perf_counter(); t3.cancelar.set(); th.join(3); ok(e and "Cancelado" in (e[0] or "") and time.perf_counter() - t0 < .15, "«para» no meio do texto: solta", f"em {1000 * (time.perf_counter() - t0):.0f} ms")
t3.cancelar.clear(); t3.tecla("Ctrl+Z"); ok(t3.pessoa.funciona, "o Windows entrega os toques da pessoa a este programa"); ident = t3.rotulos.em(*t3._ponto(*meio))["id"]; ok(ident and ident == t3.rotulos.em(*t3._ponto(*meio))["id"] and ident != t3.rotulos.em(t3.area[0] + 900, t3.area[1] + 45)["id"], "cada alvo tem a sua identidade", ident); t3.fechar()

# teclas que só a pessoa aperta
t2 = tw.TelaWindows(); t2.pessoa.ligar()
for k in ("Alt+F4", "Win+L", "Win+R", "Shift+Delete", "Ctrl+Shift+Esc", "Tecla+Inventada"):
    try: t2.tecla(k); ok(False, f"{k} recusada")
    except ValueError: ok(True, f"{k} recusada")

# a janela troca no meio
import tkinter as tk
tw.para_frente(PROVA); time.sleep(.3); t2.quadro(); t2.clicar(*meio); r = []; th = threading.Thread(target=lambda: r.append(solto(lambda: t2.digitar("letra " * 500)))); th.start(); time.sleep(.2)
j = tk.Tk(); j.title("Outra janela"); j.geometry("500x200+200+200"); c = tk.Entry(j); c.pack(); j.update(); h = next(h for h, n in tw.janelas().items() if n == "Outra janela"); tw.para_frente(h); c.focus_force(); fim = time.time() + 2
while time.time() < fim and th.is_alive(): j.update(); time.sleep(.01)
j.update(); ok(r and "a janela mudou" in (r[0] or ""), "outra janela apareceu no meio: para de digitar", r); ok(len(c.get()) <= 12, "e quase nada cai na janela errada", f"{len(c.get())} letras"); j.destroy(); t2.fechar()
print("TUDO OK" if not falhas else f"{falhas} FALHA(S)")
