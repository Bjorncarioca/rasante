"""Mão ligeira: o que não dá tempo de perguntar à IA. Uma bola cruza a tela em meio segundo, e a IA na nuvem leva de 1 a 2 s por resposta. Então ela joga de outro jeito:
1. o programa olha o jogo por uns instantes e conta o que viu: cada peça pela cor, o tamanho, por onde anda e a que velocidade (`Olheiro`);
2. a IA diz o que é cada peça e escreve a estratégia, uma função curta (`Estrategia`, que só sabe fazer conta e pedir um gesto);
3. o computador roda essa função dezenas de vezes por segundo, com o que vê na hora (`Mundo`);
4. a partida acabou? O resultado volta para a IA, e ela melhora a estratégia.
Tudo aqui é puro: recebe imagem e relógio, devolve gestos. Quem tira a foto e mexe no mouse é de fora (`olho_windows.py`)."""
import ast, math, time
from collections import deque

import numpy as np

_RGB = np.stack(np.meshgrid(*[np.arange(32, dtype=np.int16) * 8 + 4] * 3, indexing="ij"), -1).reshape(-1, 3)
_codigo = lambda q: (q[..., 0].astype(np.uint16) >> 3 << 10) | (q[..., 1].astype(np.uint16) >> 3 << 5) | (q[..., 2] >> 3)


# ── enxergar ──
def _trechos(v, junta=2):
    """Os pedaços seguidos de verdadeiro: [(começo, fim)]. Um buraco de até `junta` não separa."""
    i = np.flatnonzero(v)
    if not len(i):
        return []
    k = np.flatnonzero(np.diff(i) > junta); return list(zip(i[np.r_[0, k + 1]], i[np.r_[k, len(i) - 1]] + 1))


def manchas(d, minimo=6):
    """Os pedaços soltos de uma máscara, do maior para o menor: [(x, y, largura, altura)], o x e o y no meio. Junta por colunas, por linhas e por colunas de novo: em jogo, as peças quase não se encostam."""
    s = []
    for a, b in _trechos(d.any(0)):
        for c, e in _trechos(d[:, a:b].any(1)):
            f = d[c:e, a:b]
            if np.count_nonzero(f) < minimo:
                continue
            for a2, b2 in _trechos(f.any(0)):
                g = f[:, a2:b2]; n = int(np.count_nonzero(g)); l = np.flatnonzero(g.any(1))
                if n >= minimo:
                    s.append((n, a + (a2 + b2 - 1) / 2, c + (l[0] + l[-1]) / 2, int(b2 - a2), int(l[-1] - l[0] + 1)))
    return [tuple(float(v) for v in x[1:]) for x in sorted(s, reverse=True)]


def nome_da_cor(rgb):
    """«azul», «laranja», «branco»… de cada cor. '' = escura ou apagada demais para ser peça. É como a IA chama as peças antes de o jogo começar, quando ninguém ainda as viu."""
    c = np.asarray(rgb, float).reshape(-1, 3) / 255; mx, mn = c.max(1), c.min(1); d = mx - mn; s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0); r, g, b = c.T; k = np.maximum(d, 1e-6)
    h = np.where(mx == r, (g - b) / k % 6, np.where(mx == g, (b - r) / k + 2, (r - g) / k + 4)) * 60; n = np.full(len(c), "", dtype=object)
    viva = (d > .24) & (s > .3)
    for nome, de, ate in (("laranja", 16, 42), ("amarelo", 42, 70), ("verde", 70, 165), ("ciano", 165, 195), ("azul", 195, 252), ("roxo", 252, 290), ("rosa", 290, 342)):
        n[viva & (h >= de) & (h < ate)] = nome
    n[viva & ((h >= 342) | (h < 16))] = "vermelho"; n[viva & (h >= 8) & (h < 48) & (mx < .62)] = "marrom"; n[~viva & (mx > .78)] = "branco"; n[~viva & (mx > .4) & (mx <= .78)] = "cinza"; return list(n)


NOMES_DAS_CORES = ("vermelho", "laranja", "amarelo", "verde", "ciano", "azul", "roxo", "rosa", "marrom", "branco", "cinza", "outra", "todas")


class Cores:
    """Uma tabela diz, para cada cor possível, de que peça ela é: a imagem inteira se classifica de uma vez, em menos de 3 ms (cor por cor, eram 65)."""

    def __init__(self, cores, fundo, perto=90):
        self.nomes, self.dizem = list(cores), {n: c for n, c in cores.items() if isinstance(c, str)}
        if any(isinstance(c, str) for c in cores.values()):    # pelo nome da cor: a estratégia foi escrita antes de o jogo começar
            ditas = {c for c in cores.values() if isinstance(c, str)}; nc = np.array(nome_da_cor(_RGB), dtype=object); longe = np.abs(_RGB - np.asarray(fundo, float)).sum(1) > 110; self.tab = np.zeros(32768, np.uint8)
            self.cada = [x for x in NOMES_DAS_CORES[:11]] if "todas" in ditas else []; self.todas = np.zeros(32768, np.uint8)
            for i, x in enumerate(self.cada, 1):
                self.todas[longe & (nc == x)] = i
            for i, n in enumerate(self.nomes, 1):
                c = cores[n]
                if c == "todas":
                    continue
                self.tab[(longe & ((nc == c) if c != "outra" else np.array([bool(x) and x not in ditas and x not in ("branco", "cinza") for x in nc]))) if isinstance(c, str) else np.abs(_RGB - c).sum(1) < perto] = i
            return
        alvos = np.array([cores[n] for n in self.nomes] + [fundo], float); d = np.abs(_RGB[:, None, :] - alvos[None]).sum(2); q = d.argmin(1)
        self.tab = np.where((d.min(1) < perto) & (q < len(self.nomes)), q + 1, 0).astype(np.uint8)

    cada, dizem = (), {}

    def ler(self, q):
        """{nome: [(x, y, largura, altura)]}; em «todas», cada uma leva também o nome da cor."""
        k = _codigo(q); r = {n: [] for n in self.nomes}
        for tab, nomes in ((self.tab, self.nomes), (self.todas, self.cada)) if self.cada else ((self.tab, self.nomes),):      # só as cores que estão na tela, e só o retângulo em que há alguma: a mais de 2 ms, perde-se um quadro inteiro (eram 7, e de 58 olhadas por segundo caía para 30)
            m = tab[k]; li = np.flatnonzero(m.any(1))
            if not len(li):
                continue
            y0 = li[0]; m = m[y0:li[-1] + 1]; n = np.bincount(m.ravel(), minlength=len(nomes) + 1); achou = {x: [(p[0], p[1] + y0, p[2], p[3]) for p in manchas(m == i)] for i, x in enumerate(nomes, 1) if n[i] >= 6}
            if nomes is self.nomes:
                r.update(achou)
            else:
                v = sorted((p + (x,) for x, ps in achou.items() for p in ps), key=lambda p: -p[2] * p[3]); r.update({n: v for n in self.nomes if self.dizem.get(n) == "todas"})
        return r


# ── acompanhar ──
class Peca:
    """Uma coisa na tela, acompanhada de um quadro para o outro: onde está, o tamanho e a velocidade, em pontos por segundo."""
    __slots__ = ("x", "y", "l", "a", "vx", "vy", "idade", "cor", "_p", "_t", "_pouso")

    def __init__(self, t, x, y, l, a, cor=""):
        self.cor, self._pouso = cor, None                      # `_pouso`: onde ela já ficou parada
        self.x, self.y, self.l, self.a, self.vx, self.vy, self.idade, self._p, self._t = x, y, l, a, 0.0, 0.0, 0.0, deque([(t, x, y)]), t

    def andou(self, t, x, y, l, a):
        p = self._p; u = p[-1]; self.idade += t - self._t; self._t = t; self.l, self.a = l, a
        if (x, y) == u[1:] and t - u[0] < .03:                 # o mesmo quadro outra vez: não é peça parada, é foto repetida
            return
        if len(p) > 1 and ((x - u[1]) * self.vx < -2 * abs(self.vx) * .01 and abs(self.vx) > 60 or (y - u[2]) * self.vy < -2 * abs(self.vy) * .01 and abs(self.vy) > 60):      # bateu e mudou de rumo: a velocidade de antes não vale
            p.clear(); p.append(u)
        p.append((t, x, y)); self.x, self.y = x, y
        while len(p) > 3 and t - p[0][0] > .11:
            p.popleft()
        n = len(p); mt = sum(k[0] for k in p) / n; s = sum((k[0] - mt) ** 2 for k in p)
        self.vx, self.vy = (sum((k[0] - mt) * k[1] for k in p) / s, sum((k[0] - mt) * k[2] for k in p) / s) if s > 1e-9 else (0.0, 0.0)
        if self.idade > .1 and abs(self.vx) < 15 and abs(self.vy) < 15:
            self._pouso = x, y


def fundo_de(q):
    """A cor que mais aparece: o fundo do jogo."""
    return _RGB[np.bincount(_codigo(q).ravel(), minlength=32768).argmax()].astype(float)


class Mundo:
    """As peças de cada nome, de um quadro para o outro. `atraso`: quanto a imagem já está velha quando o gesto chega ao jogo; a posição entregue já é a de daqui a esse tempo."""

    def __init__(self, cores, fundo, escala=1.0, atraso=.05):
        self.cores, self.escala, self.atraso, self.v = Cores(cores, fundo), escala, atraso, {n: [] for n in cores}

    def ver(self, q, t):
        z = self.escala; visto = {}
        for n, m in self.cores.ler(q).items():
            velhas, novas = list(self.v[n]), []
            for x, y, l, a, *cor in ((k[0] * z, k[1] * z, k[2] * z, k[3] * z, *k[4:]) for k in m[:60]):
                alc = lambda p: math.hypot(p.x + p.vx * (t - p._t) - x, p.y + p.vy * (t - p._t) - y)
                c = min((k for k in velhas if not cor or k.cor == cor[0]), key=alc, default=None)
                if c is not None and alc(c) <= 24 + 2 * max(l, a) + 1200 * (t - c._t):
                    velhas.remove(c); c.andou(t, x, y, l, a)
                else:
                    c = Peca(t, x, y, l, a, *cor)
                novas.append(c)
            self.v[n] = novas; visto[n] = [_daqui(p, 0 if str(n).startswith("eu") else self.atraso) for p in novas]      # a peça dela não se adianta: na queda do pulo, ia parar debaixo do chão, e a estratégia achava que ela nunca pousava (corrida, 20/12/2026)
        return visto


def _daqui(p, s):
    x, y = p.x + p.vx * s, p.y + p.vy * s
    if p._pouso and s:                                         # volta para onde já esteve parada (o chão): não passa dali. Adiantada na queda, ia parar debaixo do chão
        (cx, cy) = p._pouso; y = cy if (cy - p.y) * p.vy >= 0 and (y - cy) * p.vy > 0 and abs(p.vx) < 60 else y
    q = Peca(p._t, x, y, p.l, p.a, p.cor); q.vx, q.vy, q.idade = p.vx, p.vy, p.idade; return q


class Olheiro:
    """Olha o jogo por uns instantes e conta o que há: as cores que não são o fundo, e o que cada uma faz."""

    def __init__(self):
        self.quadros = []

    def ver(self, q, t):
        self.quadros.append((t, q))

    def recortar(self):
        """A IA aponta a área no olho: o campo de verdade é onde o fundo do jogo enche a linha e a coluna. Recorta e devolve (x, y, x, y)."""
        q = self.quadros[len(self.quadros) // 2][1]; h, l = q.shape[:2]; c = _codigo(q); m = c == np.bincount(c[h // 5:4 * h // 5, l // 5:4 * l // 5].ravel(), minlength=32768).argmax(); li, co = np.flatnonzero(m.mean(1) > .3), np.flatnonzero(m.mean(0) > .3)
        x0, y0, x1, y1 = (int(co[0]), int(li[0]), int(co[-1]) + 1, int(li[-1]) + 1) if len(li) and len(co) else (0, 0, l, h)
        if (x1 - x0) * (y1 - y0) < .45 * l * h:
            x0, y0, x1, y1 = 0, 0, l, h
        self.quadros = [(t, k[y0:y1, x0:x1]) for t, k in self.quadros]; return x0, y0, x1, y1

    def contar(self, escala=1.0, limite=16, ja=None, fundo=None):
        """(a cor do fundo, {número: cor}, o texto para a IA). `ja`: as cores que já têm número; as que só apareceram depois (as peças de um tabuleiro que começou vazio) ganham os seguintes."""
        n = np.zeros(32768, np.int64)
        for _, q in self.quadros:
            n += np.bincount(_codigo(q).ravel(), minlength=32768)
        fundo = _RGB[n.argmax()].astype(float) if fundo is None else fundo; grupos = list((ja or {}).values()); nums = list(ja or {})
        for c in np.argsort(-n)[:400]:
            if n[c] < 12 * max(1, len(self.quadros) / 8) or np.abs(_RGB[c] - fundo).sum() < 75:
                continue
            if not any(np.abs(_RGB[c] - g).sum() < 75 for g in grupos):
                grupos.append(_RGB[c].astype(float))
        nums += range(max(nums, default=0) + 1, max(nums, default=0) + 25); cores = dict(zip(nums, grupos[:24 + len(ja or {})])); m = Mundo(cores, fundo, escala, 0.0); reg = {i: [] for i in cores}
        for t, q in self.quadros:
            for i, ps in m.ver(q, t).items():
                reg[i].append([(p.x, p.y, p.l, p.a, p.vx, p.vy) for p in ps])
        linhas, ficam = [], dict(ja or {})
        for i, r in reg.items():
            tudo = np.array([p for f in r for p in f])
            if not len(tudo) or np.median(np.minimum(tudo[:, 2], tudo[:, 3])) < 3 * escala:      # a beirada suavizada de outra peça
                continue
            q = [len(f) for f in r]; v = np.hypot(tudo[:, 4], tudo[:, 5]); ficam[i] = cores[i]; anda = np.percentile(v, 80)
            linhas.append(f"cor {i} #{''.join(f'{int(c):02x}' for c in cores[i])}: {min(q)} a {max(q)} na tela, tamanho {np.median(tudo[:, 2]):.0f}x{np.median(tudo[:, 3]):.0f}, x de {tudo[:, 0].min():.0f} a {tudo[:, 0].max():.0f}, y de {tudo[:, 1].min():.0f} a {tudo[:, 1].max():.0f}, "
                          + (f"anda a uns {anda:.0f} pontos por segundo (vx de {np.percentile(tudo[:, 4], 5):.0f} a {np.percentile(tudo[:, 4], 95):.0f}, vy de {np.percentile(tudo[:, 5], 5):.0f} a {np.percentile(tudo[:, 5], 95):.0f})" if anda > 25 else "parada"))
        return fundo, ficam, "\n".join(linhas[:limite])


# ── a estratégia que a IA escreve ──
class Proibido(ValueError):
    pass


def chegada(p, x, cima=0.0, baixo=None, H=600.0):
    """Onde a peça cruza a linha vertical `x`, contando as batidas em cima e embaixo: (daqui a quantos segundos, y). (None, None) = não vai para lá."""
    baixo = H if baixo is None else baixo; r = min(p.l, p.a) / 2; c, b = cima + r, baixo - r
    if not p.vx or (x - p.x) / p.vx <= 0 or b <= c:
        return None, None
    t = (x - p.x) / p.vx; h = b - c; k = (p.y + p.vy * t - c) % (2 * h); return t, c + (k if k <= h else 2 * h - k)


class Demorou(RuntimeError):
    pass


class _Relogio(ast.NodeTransformer):
    """Põe um `_passa()` em cada função, repetição e lista: é por ele que uma conta comprida demais é cortada, e o computador dela nunca trava."""
    _c = lambda self: ast.Call(ast.Name("_passa", ast.Load()), [], [])

    def _corpo(self, n):
        self.generic_visit(n); n.body.insert(0, ast.Expr(self._c())); return n
    visit_FunctionDef = visit_For = _corpo

    def visit_Lambda(self, n):
        self.generic_visit(n); n.body = ast.IfExp(self._c(), n.body, ast.Constant(None)); return n

    def visit_comprehension(self, n):
        self.generic_visit(n); n.ifs.insert(0, self._c()); return n


class Estrategia:
    """O código da IA, com rédea curta: só contas, listas e os gestos. Sem importar, sem abrir nada, sem `while`, sem nome com «_», e nenhuma vez leva mais que `PRAZO` segundos."""
    PRAZO = 2.5                                               # jogo de turno pode pensar; no de reflexo, o que passa de uns milésimos já atrasa a próxima olhada
    PODE = (ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Assign, ast.AugAssign, ast.If, ast.For, ast.Expr, ast.Pass, ast.Break, ast.Continue, ast.BoolOp, ast.And, ast.Or, ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.UnaryOp, ast.USub, ast.UAdd, ast.Not,
            ast.IfExp, ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Is, ast.IsNot, ast.In, ast.NotIn, ast.Call, ast.keyword, ast.Constant, ast.Name, ast.Load, ast.Store, ast.Attribute, ast.Subscript, ast.Slice, ast.List, ast.Tuple, ast.Dict, ast.Set, ast.ListComp, ast.GeneratorExp, ast.DictComp, ast.comprehension, ast.Lambda, ast.Starred)
    CAMPOS = {"x", "y", "l", "a", "vx", "vy", "idade", "cor", "append", "pop", "get", "sort", "clear", "extend", "items", "keys", "values", "setdefault", "insert", "remove", "index", "count"}
    BASE = {"abs": abs, "min": min, "max": max, "sum": sum, "len": len, "sorted": sorted, "round": round, "int": int, "float": float, "bool": bool, "any": any, "all": all, "enumerate": enumerate, "zip": zip, "list": list, "tuple": tuple, "dict": dict, "set": set, "reversed": reversed,
            "range": lambda *a: range(*a) if len(range(*a)) <= 2000 else range(0), "sqrt": lambda v: math.sqrt(max(0, v)), "hypot": math.hypot, "sin": math.sin, "cos": math.cos, "atan2": math.atan2, "pi": math.pi}

    @classmethod
    def conferir(self, codigo):
        """Só lê, sem rodar nada: a árvore do código, ou `Proibido`. É o que se faz com o que vem do disco; rodar, até o corpo do módulo, é só dentro do cercado."""
        try:
            arvore = ast.parse(codigo)
        except SyntaxError as e:
            raise Proibido(f"erro de escrita na linha {e.lineno}: {e.msg}") from None
        for n in ast.walk(arvore):
            if not isinstance(n, self.PODE):
                raise Proibido(f"linha {getattr(n, 'lineno', '?')}: {type(n).__name__} não é permitido")
            if isinstance(n, ast.Attribute) and n.attr not in self.CAMPOS or isinstance(n, ast.Name) and n.id.startswith("_") and n.id != "_" or isinstance(n, (ast.FunctionDef, ast.arg)) and (getattr(n, "name", "") or getattr(n, "arg", "")).startswith("_"):
                raise Proibido(f"linha {n.lineno}: «{getattr(n, 'attr', '') or getattr(n, 'id', '')}» não existe aqui")
            if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow) and not (isinstance(n.right, ast.Constant) and isinstance(n.right.value, (int, float)) and abs(n.right.value) <= 20) or isinstance(n, ast.FunctionDef) and n.decorator_list or isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and abs(n.value) > 1e15:
                raise Proibido(f"linha {n.lineno}: conta grande demais")
        if not any(isinstance(n, ast.FunctionDef) and n.name == "jogar" for n in arvore.body):
            raise Proibido("faltou a função jogar(p, m, t)")
        return arvore

    def __init__(self, codigo, largura, altura):
        arvore = self.conferir(codigo); self.gestos, self.m, self.W, self.H = [], {}, float(largura), float(altura); g = self.gestos
        amb = {"__builtins__": {}, **self.BASE, "W": self.W, "H": self.H, "pensar": pensar, "dist": lambda p, q: math.hypot(p.x - q.x, p.y - q.y), "chegada": lambda p, x, cima=0.0, baixo=None: chegada(p, x, cima, baixo, self.H),
               "ir": lambda x, y: g.append(("ir", float(x), float(y))), "clicar": lambda x, y: g.append(("clicar", float(x), float(y))), "tecla": lambda n: g.append(("tecla", str(n)[:12])), "segurar": lambda n: g.append(("segurar", str(n)[:12])), "soltar": lambda n: g.append(("soltar", str(n)[:12]))}
        self.ate, self._n = time.perf_counter() + self.PRAZO, 0; amb["_passa"] = self._passa
        exec(compile(ast.fix_missing_locations(_Relogio().visit(arvore)), "<estratégia>", "exec"), amb); self.f = amb.get("jogar")
        if not callable(self.f):
            raise Proibido("faltou a função jogar(p, m, t)")

    def _passa(self):
        self._n += 1
        if not self._n & 127 and time.perf_counter() > self.ate:
            raise Demorou(f"a função levou mais de {self.PRAZO} segundos: pense em menos jogadas")
        return True

    def passo(self, pecas, t):
        """Os gestos deste instante: [("ir", x, y), ("clicar", x, y), ("tecla", nome)…], até 4."""
        self.gestos.clear(); self.ate = time.perf_counter() + self.PRAZO; self.f(pecas, self.m, t); return [g for g in self.gestos if g[0] not in ("ir", "clicar") or math.isfinite(g[1]) and math.isfinite(g[2])][:4]


def pensar(estado, jogadas, aplicar, nota, segundos=1.4):
    """A melhor jogada de um jogo de turno: simula as minhas e as dele, cada vez mais fundo, até acabar o tempo. `jogadas(estado, vez)` → lista; `aplicar(estado, jogada, vez)` → estado NOVO; `nota(estado)` → quanto a posição é boa para mim
    (±1000 ou mais = acabou). `vez`: 1 sou eu, 2 é ele. None = não há o que jogar."""
    fim = time.perf_counter() + min(2.0, segundos); ordem = list(jogadas(estado, 1)); melhor = ordem[0] if ordem else None

    class Acabou(Exception):
        pass

    def ver(e, fundo, a, b, vez):
        if time.perf_counter() > fim:
            raise Acabou
        n = nota(e)
        if abs(n) >= 1000 or not fundo:
            return n + (fundo if n >= 1000 else -fundo if n <= -1000 else 0)      # vencer logo é melhor que vencer depois
        js = jogadas(e, vez)
        if not js:
            return n
        if vez == 1:
            for j in js:
                a = max(a, ver(aplicar(e, j, 1), fundo - 1, a, b, 2))
                if a >= b:
                    break
            return a
        for j in js:
            b = min(b, ver(aplicar(e, j, 2), fundo - 1, a, b, 1))
            if a >= b:
                break
        return b
    for fundo in range(1, 30):
        try:
            v = []; a = -1e9
            for j in ordem:
                x = ver(aplicar(estado, j, 1), fundo - 1, a, 1e9, 2); v.append((x, j)); a = max(a, x)
        except Acabou:
            break
        if not v:
            break
        k = max(range(len(v)), key=lambda i: v[i][0]); melhor = v[k][1]; ordem = [melhor] + [j for i, (_, j) in enumerate(v) if i != k]
        if abs(v[k][0]) >= 1000:
            break
    return melhor


_ANTES = """Você vai jogar um jogo em tempo real pela pessoa. Você não joga clique a clique: escreve uma estratégia, e o computador a executa umas 60 vezes por segundo, com as posições lidas na hora.
O jogo AINDA NÃO COMEÇOU: a imagem é a tela de entrada. Escreva a estratégia já, para jogar certo desde o primeiro segundo. Assim que ela ficar pronta, o programa começa a partida. A área do jogo mede {W} de largura por {H} de altura (x para a direita, y para BAIXO; o canto de cima à esquerda é 0,0).
{texto}
Você ainda não viu as peças: chame cada uma pela COR, e não chute tamanhos nem distâncias: use .l e .a das peças, W e H, e as velocidades lidas na hora. A tela não diz a cor de uma peça? NÃO ADIVINHE: «peca tudo = todas» traz todas as peças coloridas, cada uma com .cor (o nome da cor), e a função descobre quem é quem nos primeiros instantes, pelo lugar e pelo movimento (a que está parada onde você ficaria é você; a que vem na sua direção é o perigo ou a bola; a que fica do outro lado é o adversário) e guarda em m a cor de cada uma. Peça parada e sem função (moldura, chão, enfeite) não conta.
Pense em como esse tipo de jogo funciona (onde cada peça costuma ficar, o que se mexe e o que não) e distinga peças da mesma cor pelo lugar e pelo tamanho.
Esta partida já vale: não gaste o começo experimentando. Decida por TEMPO, e não por distância, porque a velocidade você lê na hora: tempo até encostar = espaço entre as beiradas / velocidade.
- Pular obstáculo: o pulo costuma levar uns 0,1 s para subir e 0,5 s no total. Pule quando faltar de 0,15 a 0,2 s para o obstáculo encostar em você (nunca mais de 0,25), uma vez por obstáculo, e só com os pés no chão; meça em m quanto o seu pulo dura e vá acertando.
- Desviar de tiro: para cada tiro que vem, veja onde e em quanto tempo ele cruza a sua linha; fique no lugar seguro mais perto e só mire daí. Viver vale mais que atirar.
- Bola que volta: vá para onde ela vai CHEGAR, e bata com a ponta para longe do adversário.
Responda SÓ neste formato:
peca NOME = cor   (vermelho, laranja, amarelo, verde, ciano, azul, roxo, rosa, marrom, branco, cinza, ou «outra»: qualquer peça colorida que não seja das cores que você já usou; uma linha por peça que importa; nomes curtos, sem acento: eu, rival, bola, tiro...)
""" + "{como}"
_PEDIDO = """Você vai jogar um jogo em tempo real pela pessoa. Você não joga clique a clique: escreve uma estratégia, e o computador a executa umas 60 vezes por segundo, com as posições lidas na hora.
A imagem é o jogo agora. A área do jogo mede {W} de largura por {H} de altura (x para a direita, y para BAIXO; o canto de cima à esquerda é 0,0). O programa olhou por alguns segundos e viu estas peças, pela cor:
{pecas}
{texto}
Responda SÓ neste formato:
peca NOME = número da cor   (uma linha por peça que importa; nomes curtos, sem acento: eu, rival, bola, tiro...; a peça ainda não apareceu? diga a cor pelo nome: azul, laranja, vermelho, verde, amarelo, roxo, rosa, branco... ou «outra»: qualquer colorida que não seja das que você já usou)
""" + "{como}"
_COMO = """```python
def jogar(p, m, t):
    ...
```
A função recebe p["NOME"]: a lista de peças daquele nome, da maior para a menor (pode vir VAZIA: confira sempre), cada uma com .x .y (o meio) .l .a (largura, altura) .vx .vy (pontos por segundo) .idade (segundos na tela) .cor (só em «todas»); m: um dicionário seu, que dura a partida toda; t: o relógio em segundos.
Gestos (chame dentro da função): ir(x, y) leva o mouse; clicar(x, y) vai e clica; tecla("space") aperta e solta; segurar("left") e soltar("left") para andar com tecla. Teclas: left, right, up, down, space, enter e letras.
Já existem: W, H, dist(a, b), chegada(peca, x) → (segundos, y) de onde ela cruza a linha vertical x, contando as batidas em cima e embaixo, ou (None, None); e abs min max sum len sorted round range sqrt hypot sin cos atan2 pi any all.
Não há import, while, print, classes nem try. As posições já vêm corrigidas do atraso da tela (menos a de «eu», que é a que se viu).
Jogue para VENCER, não só para não perder: use a velocidade das peças para prever onde vão estar, mire para longe do adversário, e desvie do que faz mal antes de atacar. Não clique nem aperte tecla em todo instante: guarde em m a hora do último.
É jogo de TURNO (tabuleiro, peças que caem, marcar casas)? Então vence quem pensa: monte o tabuleiro pela posição das peças, veja de quem é a vez (conte as peças), espere o tabuleiro ficar parado uns 0,4 s, e use pensar(estado, jogadas, aplicar, nota): já existe, e simula as suas jogadas e as dele cada vez mais fundo até dar 1,4 segundo. Você só escreve as três funções, rápidas: jogadas(e, vez) → lista, das do meio para fora; aplicar(e, j, vez) → um estado NOVO (uma tupla serve); nota(e) → quanto é bom para mim, com +1000 se venci, -1000 se ele venceu, e contando as linhas ainda abertas (vez 1 = eu, 2 = ele). Guarde em m o tabuleiro já pensado e jogue uma vez só por posição. Cada chamada tem no máximo 2 segundos. Confira as contas das casas: de qual x e y é cada coluna e cada linha, pelo tamanho das peças e do tabuleiro."""
PEDIDO, ANTES = _PEDIDO.replace("{como}", _COMO), _ANTES.replace("{como}", _COMO)
