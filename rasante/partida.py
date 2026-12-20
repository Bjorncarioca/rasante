"""Uma partida inteira, do «joga para mim» ao resultado. Jogo de reflexo: a estratégia fica pronta ANTES de começar, com a tela de entrada e as peças chamadas pela cor; aí ele mesmo aperta começar, joga em milésimos, e se ela não funciona, a IA a conserta
com a partida andando (antes, pensava com a partida correndo e perdia a primeira). Jogo de turno: começa, olha o tabuleiro e pensa com calma. No fim, aprende. Só no Windows, por enquanto (`olho_windows.py`)."""
import io, re, threading, time
from pathlib import Path

import numpy as np

from . import cercado, ligeiro
from .caderno import _gravar, _ler
from .cerebro import Foto
from .travas import liso

SISTEMA = "Você escreve estratégias curtas e certeiras para jogos em tempo real. Responda só no formato pedido."
ESTUDO_S, PARADO_S, MAXIMO_S, SUMIU_S = 2.6, 2.6, 600, 5                  # quanto olha antes de jogar; quanto tempo sem nada se mexer quer dizer que acabou; o máximo de uma partida; quanto tempo sem o campo na tela quer dizer que a página é outra


def ler(resposta):
    """({nome: número da cor, ou a cor pelo nome}, o código) do que a IA escreveu."""
    c = re.search(r"```(?:python)?\s*\n(.*?)(?:```|\Z)", resposta, re.S); feminino = {"branca": "branco", "vermelha": "vermelho", "amarela": "amarelo", "roxa": "roxo", "outro": "outra"}
    return {m[1].lower(): int(m[2]) if m[2].isdigit() else feminino.get(m[2].lower(), m[2].lower()) for m in re.finditer(r"^\W*pe[cç]a (\w+) *= *(?:cor +)?(\w+)", resposta, re.M | re.I)}, c[1] if c else ""


class Falou(Exception):
    """Ela falou outra coisa enquanto se estudava ou se pensava: larga, e quem decide é a conversa."""


class Jogador:
    """Um por conversa. Guarda a estratégia de cada jogo: a segunda partida já começa sabendo. `escritor()`: a sessão de IA que escreve; `avisar(texto)`: o que a pessoa vê; `checar()`: levanta se ela mandou parar ou pegou o mouse;
    `largar()`: ela falou outra coisa?"""

    def __init__(self, escritor, olho, maos, avisar=lambda t: None, checar=lambda: None, largar=lambda: False, janela=lambda: "", relogio=time.perf_counter, frente=lambda: None, guardar=""):
        self.escritor, self.Olho, self.Maos, self.avisar, self.checar, self.largar, self.janela, self.relogio, self.frente = escritor, olho, maos, avisar, checar, largar, janela, relogio, frente; self.jogos, self.s, self.arquivo = {}, None, guardar; self._lembrar(); self.comecar = lambda inicio: inicio == "ja"      # `comecar("Jogar" | "tecla space" | "clique" | "ja")`: aperta o que começa a partida; devolve se deu

    def jogar(self, area, regra, inicio="ja", turno=False):
        """(o que contar à IA, deu certo?). `inicio`: o que começa a partida; `turno`: é jogo de tabuleiro, que espera a vez."""
        try:
            return self._jogar(area, regra, inicio, turno)
        except Falou:
            return "parei de preparar o jogo porque ela falou", True

    def _atento(self, n):
        """Estudar leva segundos, e pensar, até dois minutos: ela pode mandar parar, pegar o mouse ou falar outra coisa a qualquer momento."""
        self.checar()
        if n % 10 == 0 and self.largar():
            raise Falou

    def _mesmo(self, onde, area):
        """O jogo já estudado neste lugar: o mesmo site ou programa, o mesmo nome («Corrida» e «Corrida impossível») e a mesma área. A IA aponta a área no olho, e erra uns pontos de uma vez para a outra. O título da página não serve: muda com o placar."""
        s, n = onde.rsplit("#", 1); n = set(n.split())
        for (o, a), j in reversed(self.jogos.items()):
            s2, n2 = o.rsplit("#", 1) if "#" in o else (o, ""); n2 = set(n2.split())
            if s == s2 and (n <= n2 or n2 <= n) and (n and n2 or n == n2) and all(abs(x - y) <= 60 for x, y in zip(a, area)):
                return j

    lugar = None                                              # `lugar()`: o site da página, ou o programa

    def _onde(self, regra):
        n = re.match(r"\W*([^:«»]{2,40}):", regra or ""); return (self.lugar() if self.lugar else self.janela().split(" - ")[-1]).lower().strip()[:60].replace("#", " ") + "#" + " ".join(re.findall(r"[a-z0-9]+", liso(n[1]) if n else ""))

    def _lembrar(self):
        """As estratégias de outros dias: o jogo que ele já conhece começa na hora."""
        for onde, j in (_ler(self.arquivo) if self.arquivo else {}).items():
            try:
                k = {**j, "cores": {int(n): np.array(c, float).reshape(3) for n, c in j["cores"].items()}, "fundo": np.array(j["fundo"], float).reshape(3), "foto": None, "melhor": tuple(j["melhor"]), "area": [int(v) for v in j["area"]], "H": int(j["H"])}; onde, _, apontada = onde.rpartition("|"); apontada = tuple(int(v) for v in apontada.split(","))
                if len(k["area"]) != 4 or len(apontada) != 4 or min(k["area"][2:]) < 60 or not 50 <= k["H"] <= 20000 or len(k["melhor"]) != 3:
                    continue
                self._valem(k["nomes"], k); ligeiro.Estrategia.conferir(k["est"]); self.jogos[onde, apontada] = k      # a área que a IA aponta, e não a recortada: é por ela que se reconhece o jogo. O código só se lê: rodar é no cercado
            except Exception:                                  # arquivo mexido, ou de uma versão que escrevia diferente
                pass

    def _guardar(self):
        if self.arquivo:
            _gravar(Path(self.arquivo), {f"{o}|{','.join(map(str, a))}": {n: j[n] for n in ("area", "regra", "pecas", "H", "vezes", "est", "nomes", "melhor")} | {"fundo": [float(v) for v in j["fundo"]], "cores": {n: [float(v) for v in c] for n, c in j["cores"].items()}} for (o, a), j in list(self.jogos.items())[-40:] if j.get("melhor") and j["fundo"] is not None})

    AFINA = 2                                                 # quantas vezes a IA socorre, com a partida andando, uma estratégia que quebrou ou não faz nada, na primeira vez de um jogo

    def _jogar(self, area, regra, inicio, turno):
        nao = f"não achei o botão «{inicio}» para começar: comece você a partida e mande «jogar» de novo logo depois, com «já começou»", False
        onde = self._onde(regra); chave = onde, tuple(area); j = self._mesmo(onde, area)
        if j is None:                                          # a regra vem com outras palavras a cada vez: é o mesmo jogo, e o que se aprendeu vale
            texto = f"O que se sabe do jogo: {regra}" if regra else ""
            if inicio == "ja" or turno:                        # já está correndo, ou espera a vez: olha primeiro
                if not self.comecar(inicio):
                    return nao
                self.avisar("Estudando o jogo"); j = self._estudar(area, regra)
                if isinstance(j, str):
                    return j, False
                pedido = ligeiro.PEDIDO.format(W=1000, H=j["H"], pecas=j["pecas"], texto=texto)
            else:
                self.avisar("Entendendo o jogo"); j = self._capa(area, regra); pedido = ligeiro.ANTES.format(W=1000, H=j["H"], texto=texto)
            self.avisar("Pensando na estratégia")
            if erro := self._escrever(j, pedido):
                return erro, False
            self.jogos[chave] = j; novo, falta = True, j["fundo"] is None
        else:
            novo, falta = False, True
        est = cercado.Cercado(j["est"], 1000, j["H"], self.checar)      # o cercado abre ANTES de a partida começar: leva de 0,2 a 1 s, e na corrida o primeiro obstáculo chega em 1,8
        try:
            if falta and not self.comecar(inicio):
                est.fechar(); return nao
        except BaseException:
            est.fechar(); raise
        self.avisar("Jogando"); r = self._rodar(j, 0 if turno or j["vezes"] else self.AFINA, est); j["vezes"] += 1; self.ultima = {k: r[k] for k in ("porque", "s", "fps", "erro", "gestos", "primeiro")}
        if r["porque"] == "parado" and r["s"] < PARADO_S + 4 and r["erro"]:      # não jogou porque a estratégia quebra ou pensa demais: conserta já, senão ele recomeça a partida para sempre
            self.avisar("Corrigindo a estratégia"); erro = self._escrever(j, f"A estratégia não jogou: {r['erro']}. Escreva de novo, inteira, no mesmo formato, corrigindo isso (se demora, pense menos jogadas à frente).\nA que falhou:\n{j['est']}")
            if erro and j.get("melhor"):
                j["est"], j["nomes"] = j["melhor"][1:]
            return "a estratégia tinha um erro e já corrigi: mande «jogar» de novo com a mesma área", True
        if r["porque"] == "parado" and r["s"] < PARADO_S + 1.2:
            return ("estudei o jogo e já tenho a estratégia, mas a partida não está andando (pode ter acabado enquanto eu pensava): comece uma partida e mande «jogar» de novo, com a mesma área e a mesma regra" if novo else "a partida não está andando: comece outra e mande «jogar» de novo"), novo
        if r["porque"] == "parado":
            self.avisar("Vendo como foi"); j["regra"] = regra or j["regra"]; self._aprender(j, r)
        return f"joguei {r['s']:.0f} segundos em tempo real, olhando o jogo {r['fps']:.0f} vezes por segundo" + {"parado": "; a partida parou: veja o resultado na tela. Se perdi e ela quer que eu tente de novo, mande «jogar» com a mesma área, que eu mesmo começo outra, com a estratégia melhorada", "falou": "; parei porque ela falou", "janela": "; parei porque outra janela veio para a frente", "sumiu": "; parei porque o jogo saiu da tela (a página ou a aba é outra)", "tempo": "; parei porque já fazia dez minutos"}[r["porque"]], True

    def _capa(self, area, regra):
        """A tela de entrada, antes de começar: só o tamanho do campo e a foto. As peças ainda não existem."""
        o = self.Olho(area); ol = ligeiro.Olheiro()
        try:
            ol.ver(*o.ver())
        finally:
            o.fechar()
        q = ol.quadros[0][1]; h, l = q.shape[:2]; x0, y0, x1, y1 = ol.recortar(); e = o.escala
        if x1 - x0 < .88 * l or y1 - y0 < .88 * h:             # na tela de entrada, um título de outra cor não é margem: cortado fora, levava um pedaço do campo
            x0, y0, x1, y1, ol.quadros = 0, 0, l, h, [(0, q)]
        area = [area[0] + round(x0 * e), area[1] + round(y0 * e), round((x1 - x0) * e), round((y1 - y0) * e)]
        return {"area": area, "regra": regra, "fundo": None, "cores": {}, "pecas": "", "H": round((y1 - y0) * 1000 / (x1 - x0)), "foto": _jpg(ol.quadros[0][1]), "vezes": 0, "est": None, "nomes": {}}

    def _estudar(self, area, regra):
        o = self.Olho(area); ol = ligeiro.Olheiro(); t0 = self.relogio(); n = 0
        try:
            while self.relogio() - t0 < ESTUDO_S:
                n += 1; self._atento(n); q, t = o.ver(); ol.ver(q, t); time.sleep(.03)
        finally:
            o.fechar()
        x0, y0, x1, y1 = ol.recortar(); e = o.escala; area = [area[0] + round(x0 * e), area[1] + round(y0 * e), round((x1 - x0) * e), round((y1 - y0) * e)]
        esc = 1000 / (x1 - x0); fundo, cores, pecas = ol.contar(esc)
        if not cores:
            return "não vi nenhuma peça nessa área: confira se o jogo já começou e se a área está certa"
        return {"area": area, "regra": regra, "fundo": fundo, "cores": cores, "pecas": pecas, "H": round((y1 - y0) * esc), "foto": _jpg(ol.quadros[len(ol.quadros) // 2][1]), "vezes": 0, "est": None, "nomes": {}}

    def _pensar(self, texto, foto, atento=None):
        atento = atento or self._atento
        if self.s is None or not self.s.vivo():
            self.s = self.escritor(SISTEMA)
        r = self.s.pedir(Foto(foto, foto, 1.0), texto, None); t = self.relogio(); n = 0
        try:
            while not r.fim.is_set() and self.relogio() - t < 120:
                n += 1; atento(n); time.sleep(.02)
        finally:
            if not r.fim.is_set():                             # parou no meio, ou passou do tempo: a IA não fica escrevendo (e gastando) o que ninguém vai ler
                getattr(self.s, "interromper", lambda: None)()
        if r.erro or not r.dito or not r.fim.is_set():         # meia função às vezes ainda se lê, e joga errado
            raise RuntimeError(r.erro or "a IA não respondeu a tempo")
        return r.dito

    def _escrever(self, j, texto):
        """Pede a estratégia até ela servir. Devolve o erro, ou ''."""
        for _ in range(3):
            nomes, cod = ler(self._pensar(texto, j["foto"]))
            try:
                self._valem(nomes, j); self._serve(cod, nomes, j["H"]); j.update(est=cod, nomes=nomes); return ""
            except (ValueError, RuntimeError) as x:            # `Pausa` e «para» não são erro do código: passam
                texto = f"A estratégia não serve: {type(x).__name__}: {x}. Escreva de novo, inteira, no mesmo formato."
        return "não consegui montar uma estratégia para este jogo"

    @staticmethod
    def _valem(nomes, j):
        if not nomes or not all(v in j["cores"] if isinstance(v, int) else v in ligeiro.NOMES_DAS_CORES for v in nomes.values()):
            raise ligeiro.Proibido(("as peças têm de ser números da lista (" + ", ".join(map(str, j["cores"])) + ") ou " if j["cores"] else "as peças têm de ser ") + "cores pelo nome: " + ", ".join(ligeiro.NOMES_DAS_CORES))

    def _ensaio(self, j, nomes, quadros):
        """Uns instantes já vistos, com as peças de verdade: a estratégia nova tem de passar por eles antes de tomar o lugar da que joga."""
        if not quadros or j["fundo"] is None:
            return []
        m = self._mundo(nomes, j, 1000 / quadros[0][1].shape[1]); return [(m.ver(q, t), t - quadros[0][0]) for t, q in quadros[-12:]]

    def _serve(self, cod, nomes, H, checar=None, ensaio=()):
        """Uma volta sem peças, e as do ensaio: o código se lê e não quebra? Levanta se não."""
        est = cercado.Cercado(cod, 1000, H, checar or self.checar)
        try:
            est.passo({n: [] for n in nomes}, 0.0)
            for p, t in ensaio:
                est.passo(p, t)
        finally:
            est.fechar()

    ultima = None                                             # como foi a última partida: por que parou, quanto durou, quantas olhadas por segundo, o erro, quantos gestos e em quanto tempo saiu o primeiro

    def _rodar(self, j, afina=0, est=None):
        """Joga até a partida parar, ela falar ou pegar o mouse. `est`: o cercado, já aberto."""
        a = {"est": est or cercado.Cercado(j["est"], 1000, j["H"], self.checar), "nova": None, "fim": threading.Event(), "linha": None}
        try:
            return self._partida(j, a, afina)
        finally:
            a["fim"].set(); a["est"].fechar()
            if a["linha"]:
                a["linha"].join(4)
            if a["nova"]:
                a["nova"][0].fechar()

    def _mundo(self, nomes, j, escala):
        return ligeiro.Mundo({n: j["cores"][i] if isinstance(i, int) else i for n, i in nomes.items()}, j["fundo"], escala)

    def _afinar(self, j, a, visto, reg, foto, erro):
        """Com a partida andando, numa linha à parte: a IA vê o que se mediu e escreve melhor. Quem troca, entre um quadro e outro, é a partida."""
        def atento(n):
            if a["fim"].is_set():
                raise Falou
        try:
            o = ligeiro.Olheiro(); o.quadros = visto; _, cores, pecas = o.contar(1000 / visto[0][1].shape[1], ja=j["cores"], fundo=j["fundo"]); k = {**j, "cores": cores}; am = reg[-150:]; am = am[::max(1, len(am) // 30)]
            d = self._pensar(f"A partida está ANDANDO agora com a sua estratégia; a imagem é deste instante. As peças que o programa mediu, pela cor:\n{pecas}\nA estratégia em uso dá a cada nome: {j['nomes']}. O que ela viu (segundo, peças como x, y, vx, vy):\n" + "\n".join(f"{x} {y}" for x, y in am) + (f"\nO código deu erro: {erro}." if erro else "")
                             + "\nEla quebrou, ou ainda não fez gesto nenhum: descubra por quê (a peça trocada? uma condição que nunca acontece?). Está certa, e só não chegou a hora de agir? Responda só «mantem». Senão, escreva a estratégia de novo, inteira, no mesmo formato, agora com os tamanhos e as velocidades de verdade (as peças podem ser o número da cor). Seja breve: a partida está correndo.", foto, atento)
            nomes, cod = ler(d)
            if not cod:
                return
            self._valem(nomes, k); self._serve(cod, nomes, j["H"], lambda: atento(0), self._ensaio(k, nomes, visto)); e = cercado.Cercado(cod, 1000, j["H"], lambda: atento(0)); e.checar = self.checar
            if a["fim"].is_set():                              # acabou enquanto o cercado abria: ninguém mais o fecharia
                e.fechar(); return
            a["nova"] = e, nomes, cod, cores, pecas
        except (Falou, ValueError, RuntimeError, OSError):     # não deu tempo, ou a nova não presta: segue a que está jogando
            pass

    def _partida(self, j, a, afina):
        mao = self.Maos(j["area"], j["area"][2] / 1000, j["area"][2] / 1000); jan, dona = self.janela(), self.frente(); o = self.Olho(j["area"]); cor_de = lambda: ligeiro._codigo(np.array(j["fundo"], np.uint8))
        t0 = mexeu = self.relogio(); visto = ligeiro.Olheiro(); fez, primeiro, ruins = 0, None, 0; n, erro, reg, antes, porque, q = 0, "", [], None, "tempo", None
        try:
            e = 1000 / o.l; aprende = 3 if j["fundo"] is None else 0      # segundos em que ainda se descobre o fundo: logo depois do clique, o que se vê é a tela de entrada, e o jogo pode ser de outra cor
            j["fundo"] = ligeiro.fundo_de(o.ver()[0]) if aprende else j["fundo"]; m = self._mundo(j["nomes"], j, e); proxima = 1.5; cor = cor_de(); campo, sumiu = 0.0, 0.0
            while (agora := self.relogio()) - t0 < MAXIMO_S:
                self.checar(); q, t = o.ver()
                if agora - t0 < aprende and not np.array_equal(f := ligeiro.fundo_de(q), j["fundo"]):
                    j["fundo"] = f; m = self._mundo(j["nomes"], j, e); cor = cor_de(); campo = 0.0
                p = m.ver(q, t); c = ligeiro._codigo(q[::3, ::3])
                if antes is None:
                    antes, muda, vistas = c, np.zeros(c.shape, bool), {hash(c.tobytes())}
                muda |= c != antes; b = hash(c.tobytes())                  # só a digital: com a tela inteira, eram 130 MB
                if np.count_nonzero(muda) > max(40, c.size // 250) and b not in vistas:      # mudou de lugar, e a tela é uma que ainda não se viu. O que pisca no mesmo canto («aperte START», a nossa pílula) não é jogo andando: a partida tinha acabado, e ele seguia «jogando» até os dez minutos
                    mexeu, antes = agora, c; muda[:] = False; vistas.add(b)
                    if len(vistas) > 4000:
                        vistas = {b}
                elif agora - mexeu > PARADO_S:
                    porque = "parado"; break
                tem = float((c == cor).mean()); campo = max(campo, tem) if agora - t0 < max(1, aprende) else campo      # quanto da imagem é o fundo do jogo. Sumiu? A aba é outra, ou um aviso tomou a tela: ali não se aperta nada
                if agora - t0 > max(1, aprende) and campo > .15 and tem < .4 * campo:
                    mao.soltar(); sumiu = sumiu or agora
                    if agora - sumiu > SUMIU_S:
                        porque = "sumiu"; break
                    gestos = []
                else:
                    sumiu = 0.0
                    try:
                        gestos = a["est"].passo(p, t - t0); ruins = 0; mexeu += max(0.0, self.relogio() - agora - .1)      # o tempo em que ele pensa na jogada não é jogo parado
                    except (ValueError, RuntimeError) as x:    # um erro de conta num instante raro não para o jogo: vai contado para a IA
                        ruins += 1; erro, gestos = erro or (str(x) if isinstance(x, cercado.Quebrou) else f"{type(x).__name__}: {x}"), []
                if gestos:
                    self.checar()                              # a jogada pode ter levado dois segundos de conta: nesse meio ela pode ter mandado parar, ou a janela pode ser outra
                    if self.frente() != dona:
                        porque = "janela"; break
                for g in gestos:
                    mao.fazer(g, t)
                fez += len(gestos); primeiro = round(self.relogio() - t0, 2) if primeiro is None and gestos else primeiro
                n += 1
                if a["nova"]:                                  # a estratégia afinada chegou: entra já, no meio da partida
                    a["est"].fechar(); (a["est"], nomes, cod, j["cores"], j["pecas"]), a["nova"] = a["nova"], None; j["antes"] = j["est"], j["nomes"]; j.update(est=cod, nomes=nomes); m = self._mundo(nomes, j, e); erro = ""; proxima = agora - t0 + 12
                if afina and agora - t0 > proxima and (ruins > 20 or not fez) and not (a["linha"] and a["linha"].is_alive()) and len(visto.quadros) > 5:      # socorro: só se a estratégia está quebrando, ou não fez nem um gesto. Um erro num instante raro não conta. Quem ia bem perdia na troca (na corrida, bem no meio de um pulo)
                    afina -= 1; proxima = 1e9 if not afina else agora - t0 + 25; a["linha"] = threading.Thread(target=self._afinar, args=(j, a, visto.quadros[::max(1, len(visto.quadros) // 30)], list(reg), _jpg(q), erro), daemon=True); a["linha"].start()
                if n % 5 == 0:
                    reg.append((round(t - t0, 2), {k: [tuple(round(v) for v in (i.x, i.y, i.vx, i.vy)) for i in v[:3]] for k, v in p.items()}))
                if (n % 24 == 0 or agora - t0 < 3 and n % 4 == 0) :
                    visto.ver(q, t)
                    if len(visto.quadros) > 160:               # uma partida comprida guardava 170 MB de fotos: fica uma sim, uma não
                        visto.quadros = visto.quadros[::2]
                if n % 15 == 0:
                    if self.largar():
                        porque = "falou"; break
                    if self.janela().split(" - ")[-1] != jan.split(" - ")[-1]:
                        porque = "janela"; break
        finally:
            try:
                mao.soltar()
            finally:
                o.fechar()
        s = self.relogio() - t0; return {"porque": porque, "s": s, "fps": n / max(s, .01), "erro": erro, "gestos": fez, "primeiro": primeiro, "reg": reg, "visto": visto, "fim": _jpg(q) if q is not None else j["foto"]}

    def _aprender(self, j, r):
        """A foto do fim e amostras da partida voltam para quem escreveu, que dá uma nota. Fica sempre a melhor versão: a «melhorada» às vezes sai pior (no hóquei, 2 a 5 virou 1 a 5 e 0 a 5)."""
        if r["visto"].quadros:                                 # o que só apareceu durante a partida também ganha número e entra na lista
            k = r["visto"].quadros; r["visto"].quadros = k[::max(1, len(k) // 40)] + k[-1:]; antes = set(j["cores"]); _, j["cores"], j["pecas"] = r["visto"].contar(1000 / r["visto"].quadros[0][1].shape[1], ja=j["cores"], fundo=j["fundo"]); novas = sorted(set(j["cores"]) - antes)
        else:
            novas = []
        am = r["reg"][-240:]; am = am[::max(1, len(am) // 50)]; melhor = j.get("melhor")
        try:
            d = self._pensar(f"As peças que o programa viu durante a partida, pela cor:\n{j['pecas']}\n" + (f"As cores {', '.join(map(str, novas))} são NOVAS: só apareceram com o jogo andando. Se importam, dê nome a elas (linhas «peca NOME = número»).\n" if novas else "") + f"A partida parou depois de {r['s']:.0f} segundos; a imagem é como ficou a tela." + (f" O código deu erro no meio: {r['erro']}." if r["erro"] else "") + f" Rodou {r['fps']:.0f} vezes por segundo. O que se viu no fim (segundo, peças como x, y, vx, vy):\n" + "\n".join(f"{a} {b}" for a, b in am)
                             + (f"\nA melhor versão até aqui (nota {melhor[0]}) é esta:\n{melhor[1]}" if melhor and melhor[1] != j["est"] else "")
                             + "\nNa primeira linha, «nota N»: de 0 (um desastre) a 100 (venci com folga), pelo placar que se vê na imagem. Venci com folga e sem erro? Só a nota. Senão, pense no que o adversário faz e no que custou cada ponto, e escreva a estratégia de novo, inteira, melhor, no mesmo formato, partindo da melhor versão.", r["fim"])
        except RuntimeError:
            return
        nota = int(m[1]) if (m := re.search(r"nota\W{0,3}(\d{1,3})", d, re.I)) else 0
        if melhor is None or nota >= melhor[0]:
            j["melhor"] = nota, j["est"], j["nomes"]
        nomes, cod = ler(d)
        if cod:
            try:
                self._valem(nomes, j); self._serve(cod, nomes, j["H"], None, self._ensaio(j, nomes, r["visto"].quadros)); j.update(est=cod, nomes=nomes); self._guardar()
                return
            except (ValueError, RuntimeError):                 # a versão nova não presta: fica a melhor que já jogou
                pass
        j["est"], j["nomes"] = j["melhor"][1:]; self._guardar()

    def esquecer(self):
        """Ela mandou apagar o que ficou guardado do uso: os jogos, com o nome dos sites, também."""
        self.jogos = {}; self.arquivo and Path(self.arquivo).unlink(missing_ok=True)

    def fechar(self):
        self.s and self.s.fechar(); self.s = None


def _jpg(q):
    from PIL import Image
    b = io.BytesIO(); i = Image.fromarray(q); i.resize((1000, round(1000 * i.height / i.width))).save(b, "JPEG", quality=86); return b.getvalue()
