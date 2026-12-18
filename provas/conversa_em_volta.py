"""Gente falando sem parar em volta: «Rasante, ativar» com ele fechado e comandos com ele aberto, com vozes do Windows, sem microfone.   python -X utf8 provas/conversa_em_volta.py [pasta dos sons]
Medido em 17/12/2026 (antes → depois): o chamado, 2 → 20 de 22; os comandos no meio da conversa, 0 → 11 de 12. O uso real do dia 16 tinha frases de 14 s e a voz dele, cadastrada em outro microfone, com nota 0,37."""
import os, subprocess, sys, tempfile, threading, time, types, wave
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from rasante import chamado as ch, idioma, microfone, ouvidos as ov, vozes as vz

T, G, V = 16000, np.random.default_rng(3), -24
PASTA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(tempfile.gettempdir(), "rasante-conversa")
FALAS = """c1|Daniel|Hoje eu vou conferir as planilhas da obra e depois responder os recados que ficaram para trás.
c2|Daniel|O cliente pediu para trocar o revestimento do banheiro e quer ver duas opções até sexta-feira.
c3|Daniel|Quando eu terminar aqui, a gente passa na loja, olha os preços e decide com calma.
n1|Daniel|Rasante, ativar.
n3|Daniel|Ei, Rasante, ativar.
n4|Daniel|Rasante.
n5|Daniel|Ativar.
n6|Daniel|Abre o calendário.
n7|Daniel|Procura padaria perto daqui no Maps.
n8|Daniel|Rasante, ativar. Abre o Maps e procura padaria.
m1|Maria|Então, ontem eu fui no mercado e estava tudo muito caro, o tomate, a batata, o arroz, até o café subiu de novo. Aí eu encontrei a Fernanda, que não via há uns dois anos, e ela me contou que mudou de emprego e está morando perto da praça. Ela disse que o menino dela já está na escola, que gosta de futebol e que não quer saber de estudar matemática de jeito nenhum.
m2|Maria|Você viu o jogo de domingo? Foi uma coisa de louco, o time virou no último minuto e todo mundo gritou no prédio. Meu pai quase caiu da cadeira. Depois a gente pediu uma pizza, ficou conversando até tarde e acabou esquecendo de lavar a louça. Amanhã preciso acordar cedo porque tem reunião na escola e ainda tenho que passar no banco antes do almoço.
m3|Maria|A viagem foi ótima, choveu só no primeiro dia. A pousada era simples, mas o café da manhã compensava tudo, tinha bolo de milho, queijo, pão de queijo quentinho. No segundo dia a gente fez uma trilha de quatro horas e chegou numa cachoeira linda. Eu tirei um monte de fotos, depois eu mostro para você com calma."""
PS = r"""
$dir = $env:RASANTE_SONS; Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType=WindowsRuntime]
$m = [System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | select -First 1
$s = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer; $todas = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices
foreach ($l in Get-Content "$dir\falas.txt" -Encoding UTF8) { $n, $v, $t = $l.Split('|', 3); $s.Voice = $todas | ? { $_.DisplayName -match $v } | select -First 1; $k = $m.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]).Invoke($null, @($s.SynthesizeTextToStreamAsync($t))); $k.Wait(); $f = [IO.File]::Create("$dir\$n.wav"); [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($k.Result).CopyTo($f); $f.Close() }
"""


def som(n):
    with wave.open(os.path.join(PASTA, n + ".wav")) as w: return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768


miolo = lambda n, f=800: vz.aparar(som(n), f); tom = lambda x, k: np.interp(np.arange(0, len(x) - 1, k), np.arange(len(x)), x).astype(np.float32); nivel = lambda x, db: x * (10 ** (db / 20) / np.sqrt(np.mean(x * x))); sala = lambda s: G.normal(0, .0006, int(s * T)).astype(np.float32)


def outros(seg, db, ini=0):
    """Três vozes em rodízio, de quatro em quatro segundos, com um pouco de uma por cima da outra."""
    a = [miolo("m1"), tom(miolo("m2"), .84), tom(miolo("m3"), 1.17)]; x = np.concatenate([p[i * 4 * T:(i + 1) * 4 * T] for i in range(7) for p in a]); y = nivel(x, db) + .25 * nivel(np.roll(x, 9 * T), db); i = int(ini * T); return np.tile(y, 1 + int((i + seg * T) / len(y)))[i:i + int(seg * T)]


def poe(base, x, em):
    y = base.copy(); i = int(em * T); y[i:i + len(x)] += x[:len(y) - i]; return y


def chama(x, d):
    """Os pedidos com que ele abriu. Roda na velocidade da máquina."""
    feito, b, fim = [], [x[i:i + 320] for i in range(0, len(x) - 319, 320)], threading.Event()

    def ler():
        if b: return b.pop(0)
        fim.set(); time.sleep(.002)
    c = ch.Chamado(types.SimpleNamespace(iniciar=lambda: None, encerrar=lambda: None, ler=ler), feito.append, vz.Gente, d, largado=lambda: 0); c.iniciar()
    while not c.acabou.is_set() and not fim.is_set(): time.sleep(.005)
    time.sleep(.8); c.parar(); return feito


def ouve(x, d):
    f, ditos = microfone.Arquivo(x), []; o = ov.Ouvido(f, ao_ouvir=lambda t, fim: fim and ditos.append((time.perf_counter() - f.t0, t)), gente=vz.Gente, outra=d.outra, nota=d.nota, recorte=d.recorte, vale=idioma.portugues); o.iniciar(); time.sleep(len(x) / T + 1.2); o.fechar(); return ditos


if __name__ == "__main__":
    if not os.path.exists(os.path.join(PASTA, "m3.wav")):
        os.makedirs(PASTA, exist_ok=True); open(os.path.join(PASTA, "falas.txt"), "w", encoding="utf-8").write(FALAS); subprocess.run(["powershell", "-NoProfile", "-Command", PS], env={**os.environ, "RASANTE_SONS": PASTA}, check=True)
    ov.Fala.carregar(); d = vz.Dono(); assert d.cadastrar([miolo("c1"), miolo("c2"), miolo("c3")]) is None; p0 = d.perfil.copy(); L = lambda n: len(miolo(n, 0)) / T
    casos = {"quieto": poe(sala(6), nivel(miolo("n1"), V), 1.5), "com pedido": poe(sala(9), nivel(miolo("n8"), V), 1.5), **{f"pausa de {p} s": poe(poe(sala(8), nivel(miolo("n4", 0), V), 1.5), nivel(miolo("n5", 0), V), 1.5 + L("n4") + p) for p in (.35, .6, 1.0, 1.6)},
             **{f"conversa {db:+} dB, {n} {k}": poe(outros(24, V + db, 7 * k + 3), nivel(miolo(n), V), 11 + k * .7) for db in (-18, -12, -8, -5) for k, n in enumerate(("n1", "n3", "n1", "n8"))}}
    r = {n: chama(x, d) for n, x in casos.items()}; print(f"chamado: {sum(map(bool, r.values()))} de {len(r)}; não abriu: {[n for n, v in r.items() if not v]}", flush=True); falsos = chama(outros(150, V), d); print("150 s só de conversa dos outros: abriu", len(falsos), "vez(es)", flush=True)
    certos, ruins = 0, []
    for db in (-18, -12, -8, -5):
        for k, (n, quer) in enumerate((("n6", "calend"), ("n7", "padaria"), ("n7", "padaria"))):
            d.perfil = p0.copy(); q = 6 + k * .7; s = ouve(poe(outros(16, V + db, 7 * k + 3), nivel(miolo(n), V), q), d); ok = [t for t, x in s if quer in x.lower()]; certos += bool(ok); ruins += [] if ok else [(db, n, k, [x for _, x in s])]; ok and print(f"  {db:+} dB {n} {k}: {ok[0] - q - L(n):.1f} s depois que ela calou", flush=True)
    print(f"comandos no meio da conversa: {certos} de 12; errou {ruins}"); sys.exit(sum(map(bool, r.values())) < 20 or bool(falsos) or certos < 8)
