"""O Rasante num Mac de verdade: licenças, foto, nomes dos botões, mouse, teclado, programas, navegador, voz.   python -X utf8 provas/prova_mac.py [pasta das fotos]
Mexe na tela: só numa máquina de prova."""
import os, subprocess, sys, tempfile, time, traceback, wave
from pathlib import Path
sys.path.insert(0, os.environ.get("RASANTE_RAIZ") or str(Path(__file__).resolve().parent.parent))
import numpy as np

SAIDA = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()); SAIDA.mkdir(parents=True, exist_ok=True); ruins = []


def prova(nome):
    def roda(f):
        t = time.time()
        try:
            r = f(); print(f"OK    {nome}" + (f": {r}" if r else "") + f" ({time.time() - t:.1f} s)", flush=True)
        except Exception as e:
            ruins.append(nome); print(f"FALHA {nome}: {type(e).__name__}: {str(e)[:300]}", flush=True); traceback.print_exc(limit=-3)
    return roda


def ate(f, s=6):
    fim = time.time() + s
    while time.time() < fim:
        if r := f():
            return r
        time.sleep(.15)
    return f()


from rasante import abertos, chamado, convivio, microfone, reflexos, teclas_mac, telas_windows as tm      # no Mac, «telas_windows» é a peça do Mac
print("peças:", Path(tm.__file__).name, Path(microfone.__file__).name, "licenças:", tm.licencas(), "microfones:", microfone.listar()); tela = None


@prova("teclas")
def _():
    c = teclas_mac.combinacao; assert c("Ctrl+S") == (1, 1 << 20) and c("Alt+F4") is None and c("Alt+F4", True) and c("Ctrl+Tab") == (48, 1 << 18) and c("batata") is None and c("Ctrl+Home") == (126, 1 << 20)


@prova("programas")
def _():
    p = reflexos.Programas(); assert p.pronto.wait(20); n = p.nomes
    for q in ("calculadora", "ajustes do sistema", "editor de texto", "safari", "finder", "notas"): assert p.achar(q), q
    assert reflexos.ler("abre a calculadora", p)[0][0]["abrir"].endswith("Calculator.app"); return f"{len(n)} nomes"


@prova("foto da tela")
def _():
    global tela
    tela = tm.TelaWindows(lambda q, **k: None); f, _ = tela.quadro(); (SAIDA / "1-tela.jpg").write_bytes(f.grande); return f"{tela.larg}x{tela.alt} pontos, {len(f.grande) // 1024} KB"


@prova("abrir e escrever")
def _():
    tela.pessoa.ligar(); reflexos.abrir("/System/Applications/TextEdit.app"); assert ate(lambda: tm.programa_da_frente() == "TextEdit", 12), tm.programa_da_frente(); time.sleep(1.5); tela.tecla("Ctrl+N"); time.sleep(1.5); c = ate(tela.campo_em_foco, 6); assert c, "não vejo o campo em foco"
    tela.digitar("Olá, ação! É o Rasante.\nsegunda linha"); time.sleep(.6); t = tela.campo_em_foco()[1]; (SAIDA / "2-texto.jpg").write_bytes(tela.quadro()[0].grande); assert t.lower() == "olá, ação! é o rasante.\nsegunda linha", repr(t); tela.tecla("Ctrl+A"); tela.tecla("Backspace"); time.sleep(.4); assert tela.campo_em_foco()[1].strip() == ""; return tela.janela()


@prova("o nosso toque não parece o da pessoa")
def _():
    tela.pessoa.ligar(); tela.clicar(tela.larg * tela.k / 2, tela.alt * tela.k / 2); tela.digitar("abc"); tela.rolar(500, 400, 3); time.sleep(.4); assert tela.pessoa.quando is None, tela.pessoa.motivo


@prova("calculadora pelo nome dos botões")
def _():
    reflexos.abrir("/System/Applications/Calculator.app"); assert ate(lambda: tm.programa_da_frente() == "Calculator", 12); tela.pessoa.ligar(); time.sleep(1); tela.antecipar(False); n = ate(tela.nomes, 6); (SAIDA / "3-calculadora.jpg").write_bytes(tela.quadro()[0].grande); assert n, "nenhum botão lido"
    feitos = 0; pelo_nome = {x[0]: x for x in n}
    for q in (("7",), ("Multiply", "multiplicar", "×"), ("8",), ("Equals", "igual", "=")):
        a = next((x for y in q if (x := tela.visivel(y) or pelo_nome.get(y) and tela._na_foto(pelo_nome[y]))), None)
        if a:
            r = tela.rotulo(a[1] + a[3] / 2, a[2] + a[4] / 2); tela.clicar(a[1] + a[3] / 2, a[2] + a[4] / 2); time.sleep(.3); feitos += 1
    tela.antecipar(False); time.sleep(1); t = tela.texto(); (SAIDA / "4-conta.jpg").write_bytes(tela.quadro()[0].grande); assert feitos == 4, (feitos, [x[0] for x in n][:40]); assert "56" in t, t[:200]; return f"{len(n)} botões, 7×8=56"


@prova("navegador")
def _():
    f = Path(tempfile.gettempdir()) / "rasante-prova.html"; f.write_text("<title>Prova do Rasante</title><meta charset=utf-8><h1>Painel</h1><button onclick=\"document.title='Cliquei'\">Salvar tudo</button><p style='height:2600px'>meio</p><a href='#x'>Contrato da obra</a><p>O prazo vence em março.</p><input placeholder='Pesquisar'>", encoding="utf-8")
    subprocess.run(["open", "-a", "Safari", str(f)]); assert ate(lambda: tm.programa_da_frente() == "Safari", 20); time.sleep(3); tela.pessoa.ligar(); tela.antecipar(False); b = ate(lambda: tela.visivel("Salvar tudo"), 10); (SAIDA / "5-navegador.jpg").write_bytes(tela.quadro()[0].grande); assert b, [x[0] for x in tela.nomes()][:30]; r = tela.rotulo(b[1] + b[3] / 2, b[2] + b[4] / 2); assert "Salvar" in r["texto"], r
    tela.clicar(b[1] + b[3] / 2, b[2] + b[4] / 2); assert ate(lambda: "Cliquei" in tela.janela(), 5), tela.janela(); assert "março" in tela.texto(); l = tela.trazer("Contrato da obra"); (SAIDA / "6-rolou.jpg").write_bytes(tela.quadro()[0].grande); assert l and 0 <= l[2] <= tela.alt * tela.k, l; return tela.url_da_frente()


@prova("voz: transcreve e reconhece o chamado")
def _():
    from rasante import ouvidos, travas, vozes
    f = os.path.join(tempfile.gettempdir(), "fala.wav"); voz = next((v for v in ("Luciana", "Joana") if v in subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout), None); assert voz, "sem voz em português"; saiu = []
    for t in ("Rasante, ativar.", "Abre o calendário e procura a reunião de amanhã."):
        subprocess.run(["say", "-v", voz, "-o", f, "--data-format=LEI16@16000", t], check=True); w = wave.open(f); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768; a = time.perf_counter(); d = ouvidos.Fala.escrever(x); saiu.append((d, round(time.perf_counter() - a, 2)))
    assert travas.mandou_ativar(saiu[0][0]) == "", saiu; assert "calend" in saiu[1][0].lower(), saiu; assert len(vozes.Dono.assinatura(x)) == 192; return saiu


@prova("a voz dele: as do Mac, com som de verdade")
def _():
    import base64
    from rasante import fala, ouvidos
    saiu = []; b = fala.Boca(lambda t, **k: saiu.append((t, k)), dict); l = b.lista(); pt = [v for v in l["vozes"] if v["lingua"].startswith("pt")]; assert pt and l["padrao"].startswith("sistema:"), l["erros"]; t0 = time.perf_counter(); n_ = b.dizer("Abri o Safari para você. Qual é o próximo passo?"); assert ate(lambda: any(k.get("fim") for _, k in saiu), 15), saiu
    k = next(k for _, k in saiu if k.get("som")); x = np.frombuffer(base64.b64decode(k["som"]), "<i2").astype(np.float32) / 32768; y = np.interp(np.arange(0, len(x), k["taxa"] / 16000), np.arange(len(x)), x).astype(np.float32); d = ouvidos.Fala.escrever(y); assert "próximo passo" in d.lower() or "safari" in d.lower(), d; return f"{[v['nome'] for v in pt][:5]}, {time.perf_counter() - t0:.2f} s, ouvi «{d}»"


@prova("microfone")
def _():
    if not microfone.listar(): return "esta máquina não tem microfone"
    m = microfone.Microfone(); m.iniciar(); n = sum(len(b) for _ in range(40) if (b := m.ler(.2)) is not None); m.encerrar(); assert n > 8000, n; return f"{n} amostras"


@prova("as conferências do sistema")
def _():
    return f"parado há {chamado.largado_ha():.0f} s, espera {chamado.quanto_esperar()} s, tela cheia {convivio.tela_cheia()}, histórico {len(__import__('rasante.aprender', fromlist=['x']).historicos())}"


if tela:
    tela.fechar()
print("\n" + ("TUDO PASSOU" if not ruins else f"{len(ruins)} falha(s): {', '.join(ruins)}")); sys.exit(bool(ruins))
