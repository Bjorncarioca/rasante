"""O ouvido nos comandos curtos: quantos acerta sozinho, quantos com a segunda pergunta, e quantas frases que NÃO são comando ele transforma em comando.   python provas/comandos_voz.py <pasta certos> <pasta parecidos>"""
import glob, os, re, sys, time, wave
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from rasante import comandos as c, reflexos
from rasante.ouvidos import Fala
from rasante.travas import liso
asr = Fala.carregar().asr; P = c.Pontos(asr); L = lambda t: re.sub(r"[^a-z0-9 ]", "", liso(t)).strip()
VIS = [(n, 0, 0, 9, 9) for n in ("Salvar", "Cadastros", "Vídeos", "Sair", "Pagar", "Rotas", "Início", "Fechar", "Novo cliente", "Relatórios")]
PROG = ["word", "excel", "calculadora", "canva", "whatsapp", "sketchup", "autocad", "opera gx"]


def ouvir(a):
    w = wave.open(a); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768; e, n = asr._encode(*asr._preprocessor(x[None], np.array([len(x)], np.int64))); e = e[0][:n[0]]; ids = list(next(asr._decoding(e[None], np.array([len(e)])))[0])
    return e, ids, asr._decode_tokens(ids, None, None).text


for nome, pasta in (("COMANDOS", sys.argv[1]), ("NÃO SÃO COMANDO", sys.argv[2])):
    frases = open(pasta + "/frases.txt", encoding="utf-8").read().split("\n"); so, com, linhas, ms = 0, 0, [], []
    for a in sorted(glob.glob(pasta + "/*.wav")):
        f = frases[int(os.path.basename(a)[:2])]; e, ids, t = ouvir(a); t0 = time.perf_counter(); cs = c.candidatos(t, VIS, reflexos.SITES, PROG); certo, dica = P.escolher(e, ids, cs); ms.append(1000 * (time.perf_counter() - t0)); fim = certo or t
        so += L(t) == L(f); com += L(fim) == L(f)
        if L(fim) != L(f) or certo and L(t) != L(f) and "-v" in sys.argv: linhas.append(f"   {f:26} ouviu «{t}» → {'«' + certo + '»' if certo else '—'} {'(lembra ' + dica + ')' if dica else ''} {P.ultima if cs else ''}")
    print(f"{nome}: sozinho {so}/{len(glob.glob(pasta + '/*.wav'))}, com a segunda pergunta {com}; {np.mean(ms):.0f} ms (pior {max(ms):.0f})"); print("\n".join(linhas))
