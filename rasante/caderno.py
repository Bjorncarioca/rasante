"""O que o Rasante guarda NESTA máquina, e só nela: o diário de uso (o que foi pedido, o que foi feito e em quanto tempo; some em 14 dias) e os hábitos (os títulos das abas dos sites dela e os botões que ela costuma pedir).
Nunca guarda som, foto, o que outra pessoa falou, nem o que vem depois da palavra «senha»."""
import json, os, re, threading, time
from pathlib import Path
from .reflexos import enxuga
from .travas import liso

DIAS = 14
SEGREDO = re.compile(r"\b(senhas?|password|pin|token|cvv|codigo de seguranca|chave de acesso)\b", re.I)
# a frase aponta para algo que muda: o botão de hoje não é o de amanhã
MUDA = re.compile(r"\b(?:primeir|segund|terceir|quart|quint|ultim|proxim|anterior|ess[ea]|est[ea]|iss[o]|ist[o]|aquel|ali|aqui|ai|hoje|ontem|amanha|agora|nov[oa]|outr[oa]|mais|maior|menor|melhor|de cima|de baixo|do lado|\d)\w*\b")


NUMERO = re.compile(r"\d(?:[\s.,/()-]?\d){3,}")              # quatro algarismos ou mais, mesmo com ponto, traço ou espaço: CPF, cartão, código, conta, telefone, valor
EMAIL = re.compile(r"\S+@\S+|\b\S+ arroba \S+", re.I)


def sem_segredo(t):
    """O texto sem número comprido, sem e-mail, e só até a palavra «senha»: dali para a frente pode ser ela."""
    t = EMAIL.sub("•••", NUMERO.sub("•••", str(t or ""))); m = SEGREDO.search(liso(t)) if len(liso(t)) == len(t) else SEGREDO.search(t)
    return t[:m.end()] + " •••" if m and t[m.end():].strip(" .,;:!?»") else t


class Diario:
    """Um arquivo por dia, uma linha por pedido: {"h": hora, "disse", "fez": [...], "ms": até a primeira ação, "fim"}. `pasta` vazia = diário desligado."""

    def __init__(self, pasta="", agora=time.time):
        self.pasta, self.agora, self.aberto, self.trava = Path(pasta) if pasta else None, agora, None, threading.Lock()
        if self.pasta:
            self.limpar()

    def _arquivo(self):
        return self.pasta / time.strftime("%Y-%m-%d.jsonl", time.localtime(self.agora()))

    def disse(self, texto):
        """Começa um pedido. O anterior vai para o disco."""
        self.fechar(); self.desde = time.perf_counter(); self.aberto = {"h": time.strftime("%H:%M:%S", time.localtime(self.agora())), "disse": sem_segredo(texto)[:400], "fez": [], "t": []}

    def fez(self, texto):
        if self.aberto and len(self.aberto["fez"]) < 30:
            t = str(texto); self.aberto["t"].append(round(1000 * (time.perf_counter() - self.desde))); self.aberto["fez"].append("digitei um texto" if t.startswith("digitei") else sem_segredo(t)[:160])      # o que foi escrito nunca entra

    def marcar(self, **k):
        """`ms`, `fim` («feito», «perguntou», «parou»…), `quem` (atalho ou IA), `ia` (o modelo que decidiu), `onde` (o site ou o programa, só o nome)."""
        if self.aberto:
            self.aberto.update(k)

    def barrou(self, porque):
        """Barulho ou voz de outra pessoa: só a conta do dia, nunca o que foi dito."""
        if self.pasta:
            with self.trava:
                f = self.pasta / "barrados.json"; d = _ler(f); dia = time.strftime("%Y-%m-%d", time.localtime(self.agora())); d.setdefault(dia, {}); d[dia][porque] = d[dia].get(porque, 0) + 1; _gravar(f, d)

    def fechar(self):
        p, self.aberto = self.aberto, None
        if p and self.pasta:
            p["dura"] = round(1000 * (time.perf_counter() - self.desde)) if p.get("fim") else None
            try:
                with self.trava:
                    self.pasta.mkdir(parents=True, exist_ok=True)
                    with open(self._arquivo(), "a", encoding="utf-8") as f:
                        f.write(json.dumps(p, ensure_ascii=False) + "\n")
                    self._somar(p)
            except OSError:                                    # disco cheio ou pasta trancada não pode derrubar o voo
                pass

    GUARDA = 400                                               # dias do resumo: a agenda do ano inteiro, mesmo depois de o texto sumir

    def _somar(self, p):
        """O resumo do dia, para a agenda: quantos pedidos, em que hora e onde. Sem uma palavra do que ela disse."""
        f = self.pasta / "resumo.json"; d = _ler(f)
        if not d and f.exists() and f.stat().st_size > 2:
            try:
                json.loads(f.read_text(encoding="utf-8")); return      # estava preso por um instante (antivírus, cópia): perder uma contagem é melhor que perder o ano
            except ValueError:                                 # estragado de verdade: guarda ao lado e recomeça, em vez de nunca mais contar
                f.replace(f.with_suffix(".estragado"))
        r = d.setdefault(time.strftime("%Y-%m-%d", time.localtime(self.agora())), {"n": 0, "h": {}, "onde": {}, "ia": 0}); r["n"] += 1; h = str(int(p["h"][:2])); r["h"][h] = r["h"].get(h, 0) + 1; r["ia"] += p.get("quem") == "IA"
        if o := p.get("onde"):
            r["onde"][o] = r["onde"].get(o, 0) + 1
        for k in sorted(d)[:-self.GUARDA]:
            d.pop(k)
        _gravar(f, d)

    def limpar(self, dias=DIAS):
        """Apaga os dias velhos."""
        corte = time.strftime("%Y-%m-%d", time.localtime(self.agora() - dias * 86400))
        for f in self.pasta.glob("????-??-??.jsonl") if self.pasta.exists() else ():
            if f.stem < corte:
                f.unlink(missing_ok=True)
        f = self.pasta / "barrados.json"; d = _ler(f)
        if any(k < corte for k in d):
            _gravar(f, {k: v for k, v in d.items() if k >= corte})

    def do_dia(self, dia):
        """Os pedidos de um dia («AAAA-MM-DD»), na ordem."""
        try:
            return [json.loads(l) for l in (self.pasta / f"{dia}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        except (OSError, ValueError, TypeError):
            return []


def _ler(f):
    try:
        d = json.loads(Path(f).read_text(encoding="utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar(f, d):
    try:
        f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8"); os.replace(t, f)
    except OSError:
        pass


class Habitos:
    """O que ele aprende com o uso. `titulos`: o nome do site → como a aba dele se chama. `botoes`: a frase dela, naquele lugar → o botão que a IA clicou e deu certo: da próxima vez vai direto, sem IA.
    `caminhos`: o mesmo para o que levou mais de um passo (abrir, clicar, apertar), na ordem."""

    def __init__(self, arquivo=""):
        self.arquivo = Path(arquivo) if arquivo else None; d = _ler(self.arquivo) if self.arquivo else {}
        self.titulos, self.botoes, self.caminhos = d.get("titulos", {}), d.get("botoes", {}), {k: v for k, v in (d.get("caminhos") or {}).items() if isinstance(v, list) and len(v) == 2 and isinstance(v[0], list) and all(isinstance(p, list) and len(p) > 1 for p in v[0])}

    def _gravar(self):
        if self.arquivo:
            _gravar(self.arquivo, {"titulos": self.titulos, "botoes": self.botoes, "caminhos": self.caminhos})

    def apagar(self):
        self.titulos, self.botoes, self.caminhos = {}, {}, {}; self._gravar()

    def titulo(self, site, titulo):
        l = self.titulos.setdefault(site, [])
        if titulo and titulo not in l and sem_segredo(titulo) == titulo:
            self.titulos[site] = [titulo, *l][:4]; self._gravar()

    @staticmethod
    def _chave(fala, lugar):
        f = " ".join(re.findall(r"[a-z0-9]+", re.sub(r"^(?:por favor|rasante|agora|entao|ai|e)\b", "", liso(enxuga(fala))).strip()))
        return None if not f or sem_segredo(fala) != str(fala) or len(f) > 80 or len(f.split()) < 2 or MUDA.search(f) else f"{lugar}|{f}"

    def aprender(self, fala, lugar, botao):
        """Só vale depois da segunda vez igual: uma só pode ter sido acaso."""
        c = self._chave(fala, lugar)
        if not c or not botao or len(botao) > 60:
            return
        v = self.botoes.pop(c, None); self.botoes[c] = [botao, v[1] + 1 if v and v[0] == botao else 1]
        while len(self.botoes) > 300:
            self.botoes.pop(next(iter(self.botoes)))
        self._gravar()

    def lembrar(self, fala, lugar):
        v = self.botoes.get(self._chave(fala, lugar)); return v[0] if v and v[1] >= 2 else None

    def esquecer(self, fala, lugar):
        if self.botoes.pop(self._chave(fala, lugar), None):
            self._gravar()

    def _casa(self, fala, lugar, passos):
        return self._chave(fala, "*" if passos and passos[0][0] == "abrir" else lugar)      # começa abrindo um site ou programa? Então vale de qualquer lugar

    def aprender_caminho(self, fala, lugar, passos):
        """Duas vezes a mesma frase, no mesmo lugar, com os MESMOS passos. Mudou um passo? Começa a contar de novo."""
        c = self._casa(fala, lugar, passos)
        if not c or not passos:
            return
        v = self.caminhos.pop(c, None); self.caminhos[c] = [passos, v[1] + 1 if v and v[0] == passos else 1]
        while len(self.caminhos) > 300:
            self.caminhos.pop(next(iter(self.caminhos)))
        self._gravar()

    def caminho(self, fala, lugar):
        for onde in (lugar, "*"):
            if (c := self._chave(fala, onde)) and (v := self.caminhos.get(c)) and v[1] >= 2:
                return v[0]
        return None

    def perder(self, fala, lugar):
        """O caminho não serviu mais (o site mudou): desaprende, e a IA resolve."""
        if [1 for onde in (lugar, "*") if self.caminhos.pop(self._chave(fala, onde), None)]:
            self._gravar()
