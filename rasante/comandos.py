"""Frase curta sai torta do transcritor («fecha a aba» virou «fecha o Araba», uma vez até em inglês). Aqui o MESMO modelo de voz responde outra pergunta: quanto este som combina com cada comando que existe?
Só entra quando o que foi transcrito não é um comando; e só troca quando o som combina de verdade e nenhum outro comando chega perto."""
import re
from difflib import SequenceMatcher
import numpy as np
from .travas import SENSIVEIS, liso

FIXOS = ["Abre uma nova aba.", "Fecha a aba.", "Próxima aba.", "Aba anterior.", "Volta a página.", "Atualiza a página.", "Rola para baixo.", "Rola para cima.", "Vai para o topo.", "Vai para o final da página.", "Maximiza a janela.", "Tela cheia.", "Aumenta o zoom.", "Diminui o zoom.", "Desfaz.",
         "Para.", "Cancela.", "Aperta Esc.", "Abre a calculadora.", "Abre o bloco de notas.", "Mostra a área de trabalho.", "Rasante, parar."]
# «sim», «pode», «não» e «aperta Enter» nunca entram nesta lista: resposta não se adivinha, e Enter envia («aperta Entrar» soa igual)
PERTO, FOLGA, DICA = -12.5, 5.0, -18.0                           # calibrado em 15/12/2026 com 90 comandos e 90 frases parecidas que não são comando (provas/comandos_voz.py)


def ossos(t):
    """O esqueleto do som: as consoantes, com as que soam igual juntas. «Fish a book» e «fecha a aba» têm quase os mesmos ossos."""
    t = liso(t); t = re.sub(r"sh|ch|x", "x", t); t = re.sub(r"ph", "f", t); t = re.sub(r"[ck]|qu", "k", t); t = re.sub(r"[sz]|ç", "s", t); t = re.sub(r"h|[^a-z]", "", t)
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[aeiouyw]", "", t)) or t


def candidatos(texto, visiveis=(), sites=(), programas=(), limite=6):
    """As frases que valem a pena pontuar, das mais parecidas para as menos. Nome na tela que manda, paga ou apaga nunca entra: esse tem de sair dito com todas as letras."""
    p = liso(texto).split(); verbo = str(texto).split()[0].capitalize() if p else ""; frases = list(FIXOS)
    if p and len(p) > 1 and re.match(r"(abr|entr|inici|acess)", p[0]):
        frases += [f"Abre {p[1] if p[1] in ('o', 'a') else 'a' if n.split()[0].endswith('a') else 'o'} {n.title()}." for n in (*sites, *programas) if len(n) <= 30]
    if p and len(p) > 1 and re.match(r"(cl[ia]|apert|toc|selec|abr|entr)", p[0]):
        frases += [f"{verbo if p[0].startswith(('cli', 'apert', 'toc', 'selec')) else 'Clica'} em {n}." for n in dict.fromkeys(v[0].strip() for v in visiveis) if 2 < len(n) <= 30 and not any(b.search(liso(n)) for b, _ in SENSIVEIS)]
    o = ossos(texto); nota = {f: SequenceMatcher(None, o, ossos(f)).ratio() + .5 * SequenceMatcher(None, liso(texto), liso(f)).ratio() for f in dict.fromkeys(frases)}
    tam = len(re.sub(r"[^a-z]", "", liso(texto)))             # «para de falar» não é «para»: comando bem mais curto que a fala não concorre
    return [f for f in sorted(nota, key=nota.get, reverse=True) if nota[f] >= .6 and len(re.sub(r"[^a-z]", "", liso(f))) >= .6 * tam][:limite]


class Pontos:
    """Pontua uma frase contra um som já ouvido. `asr` é o modelo de dentro do onnx-asr (0.12.0)."""

    def __init__(self, asr):
        self.m, self.voc, self.ids, self.vazio, self.n = asr, asr._vocab, {t: i for i, t in asr._vocab.items()}, asr._blank_idx, asr._vocab_size
        self.zero = asr._create_state()

    def pecas(self, texto):
        """A frase nas peças do modelo: junta sempre o par vizinho que virou peça primeiro (número menor no vocabulário)."""
        p = [c for c in " " + texto if c in self.ids]
        while len(p) > 1:
            r, i = min((self.ids.get(p[i] + p[i + 1], 1 << 30), i) for i in range(len(p) - 1))
            if r == 1 << 30:
                break
            p[i:i + 2] = [p[i] + p[i + 1]]
        return [self.ids[x] for x in p]

    def nota(self, som, pecas):
        """O log da chance do melhor alinhamento entre o som e a frase."""
        T, U = len(som), len(pecas)
        o = self.m._decoder_joint.run(["outputs"], {"encoder_outputs": som.T[None], "targets": np.array([[self.vazio, *pecas]], np.int32), "target_length": np.array([U + 1], np.int32), "input_states_1": self.zero[0], "input_states_2": self.zero[1]})[0][0]
        tk, du = _log(o[..., :self.n]), _log(o[..., self.n:]); D = du.shape[-1]; branco = tk[..., self.vazio]; letra = np.stack([tk[:, u, y] for u, y in enumerate(pecas)], 1) if U else np.zeros((T, 0))
        M = np.full((T + D, U + 1), -1e9); M[0, 0] = 0
        for t in range(T):
            for u in range(U):                                 # sem andar no tempo: duas peças no mesmo instante
                M[t, u + 1] = max(M[t, u + 1], M[t, u] + letra[t, u] + du[t, u, 0])
            for d in range(1, D):
                np.maximum(M[t + d], M[t] + branco[t] + du[t, :, d], out=M[t + d]); np.maximum(M[t + d, 1:], M[t, :-1] + letra[t] + du[t, :-1, d], out=M[t + d, 1:])
        return float(M[T:, U].max())

    def escolher(self, som, livre, frases):
        """(a frase que o som é, ou None; a que ele lembra, ou None). `livre` = as peças que o modelo ouviu sozinho."""
        if not frases or not len(som):
            return None, None
        base = self.nota(som, livre); n = sorted(((self.nota(som, self.pecas(f)) - base, f) for f in frases), reverse=True); folga = n[0][0] - (n[1][0] if len(n) > 1 else -99)
        self.ultima = [(round(a, 1), f) for a, f in n[:3]]
        return (n[0][1], None) if n[0][0] >= PERTO and folga >= FOLGA else (None, n[0][1] if n[0][0] >= DICA else None)


def _log(x):
    x = x - x.max(-1, keepdims=True)
    return x - np.log(np.exp(x).sum(-1, keepdims=True))
