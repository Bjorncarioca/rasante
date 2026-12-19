"""Um fluxo: etapas ligadas umas às outras, montadas por ela no painel. Aqui ele se executa, etapa por etapa, com as mesmas mãos, a mesma IA e as mesmas conferências de um pedido falado. Cada etapa conta como foi, e o que uma leu a seguinte pode usar.
{id, nome, nos: [{id, tipo, x, y, …}], ligas: [{de, saida, para}]}. Os gatilhos (mandar, hora, ligar) não fazem nada aqui: só dizem por onde começar."""
import os, re, threading, time
from pathlib import Path
from . import reflexos, travas

GATILHOS, CABE = {"mandar", "hora", "ligar"}, 24000           # letras do que foi lido que cabem num pedido à IA
NOMES = {"abrir": "Abrindo", "ler": "Lendo", "pedir": "Pensando", "falar": "Falando", "mostrar": "Mostrando", "copiar": "Copiando", "guardar": "Guardando", "tecla": "Teclando", "esperar": "Esperando", "perguntar": "Perguntando", "se": "Conferindo", "fluxo": "Outro fluxo"}
SIM = re.compile(r"^(?:rasante )?(?:sim|pode|pode sim|claro|quero|isso|ok|beleza|manda|vai|faz|faca|pode fazer|com certeza|positivo)\b")


class Parou(Exception):
    """Ela mandou parar, ou fechou o Rasante."""


class Falhou(Exception):
    """A etapa não deu certo: o texto é o que dizer a ela."""


def ordem(fluxo):
    """As etapas na ordem de fazer: quem vem antes primeiro; empatou, a que está mais acima e mais à esquerda. Erro em português se ele não fecha."""
    nos = {str(n["id"]): n for n in fluxo.get("nos") or () if n.get("id") is not None}; ligas = [(str(l["de"]), str(l.get("saida") or ""), str(l["para"])) for l in fluxo.get("ligas") or () if str(l.get("de")) in nos and str(l.get("para")) in nos]
    falta = {i: sum(p == i for _, _, p in ligas) for i in nos}; pronta = sorted((i for i, n in falta.items() if not n), key=lambda i: (nos[i].get("y") or 0, nos[i].get("x") or 0)); r = []
    while pronta:
        i = pronta.pop(0); r.append(i)
        for d, _, p in ligas:
            if d == i:
                falta[p] -= 1
                if not falta[p]:
                    pronta.append(p)
        pronta.sort(key=lambda i: (nos[i].get("y") or 0, nos[i].get("x") or 0))
    if len(r) < len(nos):
        raise Falhou("o fluxo dá voltas: uma etapa leva a outra que volta para ela")
    return [nos[i] for i in r], ligas


def endereco(t):
    """«admin.exemplo.com.br/x» → com https; nome de site ou de programa → None."""
    t = str(t or "").strip(); return t if re.match(r"https?://", t) else "https://" + t if re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}(?:[/?#]\S*)?", t, re.I) else None


class Corrida:
    """Uma execução. `m` é o motor; `avisar(no, estado, texto, ms)` conta cada etapa; `fim(estado, texto)`, o resultado."""
    ABRE, PEDE, RESPONDE, CARREGA = 25, 420, 180, 14          # segundos: para o Rasante abrir, para um pedido à IA, para ela responder, para uma página aparecer

    def __init__(self, m, fluxo, quem="", de_fora=None):
        self.m, self.f, self.quem = m, fluxo, quem; self.para, self.veio, self.resposta = threading.Event(), [], []; self.novo = threading.Condition(); self.resultado, self.lidos, self.esperando, self.abriu, self.fundo = "", [], False, False, de_fora or 0; self.mostrou = ""

    # ── o que o motor conta ──
    FIM = {"diz", "ia_caiu", "sem_tela", "tropecou", "parou", "cancelou", "ignorou", "ordem"}

    def ouviu(self, q, d):
        if q in self.FIM or q in ("pergunta", "pergunta_aberta", "agiu"):
            with self.novo:
                self.veio.append((q, d)); self.novo.notify_all()

    def respondeu(self, texto):
        """O que ela disse enquanto uma pergunta do fluxo está na tela."""
        with self.novo:
            self.resposta.append(texto); self.novo.notify_all()

    def _ate(self, olha, s):
        """Espera `olha()` dar algo, ela mandar parar ou o tempo acabar (None)."""
        fim = time.time() + s
        with self.novo:
            while True:
                if self.para.is_set() or self.m.sair.is_set() or self.abriu and not self.m.aberto.is_set():
                    raise Parou
                if (r := olha()) is not None:
                    return r
                if time.time() > fim:
                    return None
                self.novo.wait(.1)

    def _aberto(self):
        """As mãos só trabalham com o Rasante aberto: é quando ela vê, e quando o Esc vale."""
        if not self.abriu:
            if not self.m.aberto.is_set():
                self.m.canal.enviar("abrir")
            if self._ate(lambda: self.m.voo if self.m.aberto.is_set() and self.m.voo else None, self.ABRE) is None:
                raise Falhou("o Rasante não abriu a tempo")
            self.abriu = True; time.sleep(.3); self.m._passo_do_fluxo(self.rotulo, True)

    def _ordem(self, f):
        """Roda `f(voo)` entre um pedido e outro, na linha das mãos. Devolve o que ela devolver."""
        self._aberto(); self.veio.clear(); self.m.voo.ordem = f; r = self._ate(lambda: next((x for x in self.veio if x[0] in self.FIM), None), 60)
        if r is None and self.m.voo:                           # passou do tempo: a etapa que ninguém espera mais não se faz depois, sozinha
            self.m.voo.ordem = None
        if r is None or r[0] != "ordem":
            self._reclama(r)
        if isinstance(r[1], Exception):
            raise Falhou(str(r[1]) or type(r[1]).__name__)
        return r[1]

    def _reclama(self, r):
        if r is None:
            raise Falhou("passou do tempo")
        if r[0] in ("cancelou", "parou"):
            raise Parou
        raise Falhou({"ia_caiu": "a inteligência não respondeu", "sem_tela": "uma janela protegida estava na frente", "ignorou": "a inteligência não entendeu como um pedido"}.get(r[0], "me atrapalhei nesta etapa"))

    def _pedir(self, texto, material=""):
        """Um pedido como os falados. O resultado é a resposta, ou o cartão que ele escreveu."""
        self._aberto(); self.veio.clear(); self.m.cartao_fluxo = ""; self.m.voo.material, self.m.voo.no_fluxo = material[-CABE:], True; self.m.digitadas.put(Escrito(texto)); r = self._ate(lambda: next((x for x in self.veio if x[0] in self.FIM and x[0] != "ordem"), None), self.PEDE)
        if self.m.voo:
            self.m.voo.material, self.m.voo.no_fluxo = "", False
        if r is None or r[0] != "diz":
            self._reclama(r)
        if not r[1] and not self.m.cartao_fluxo and not any(q == "agiu" for q, _ in self.veio):
            raise Falhou("nada aconteceu")
        return self.m.cartao_fluxo or r[1] or ""

    # ── as etapas ──
    def _troca(self, t):
        """«{resultado}»: o da etapa anterior. «{tudo}»: tudo o que foi lido."""
        t = str(t or ""); return t.replace("{resultado}", self.resultado).replace("{tudo}", self._lido())

    def _lido(self):
        cada = CABE // max(1, len(self.lidos)); return "\n\n".join(f"[{n}]\n{x[:cada]}" for n, x in self.lidos)

    def _abrir(self, n):
        o = str(n.get("o_que") or "").strip()
        if not o:
            raise Falhou("falta dizer o que abrir")
        if u := endereco(o):
            def vai(voo):
                if nao := self.m._abrir(u, "abre " + u, True):
                    raise Falhou(nao.lstrip("?"))
                voo.ultimo = "abriu"; return u
            self._ordem(vai)
        else:
            self._pedir("abre " + re.sub(r"^(?:abr[aei]r?|o|a)\s+", "", o, flags=re.I))
        return ""

    def _ler(self, n):
        o = str(n.get("o_que") or "").strip()
        if o:
            self._abrir(n)

        def le(voo):
            velho, fim = None, time.time() + (self.CARREGA if o else 3); time.sleep(1.2 if o else 0)
            while time.time() < fim and not self.para.is_set():
                t = (getattr(voo.tela, "texto", lambda: "")() or "").strip()
                if len(t) > 120 and t == velho:                # parou de mudar: carregou
                    break
                velho = t; time.sleep(.6)
            return velho or ""
        t = self._ordem(le)
        if len(t) < 20:
            raise Falhou("não consegui ler o texto da página")
        self.lidos.append((o or "página aberta", t)); return t[:CABE]

    def _perguntar(self, n):
        self._aberto(); self._ate(lambda: None if getattr(self.m, "digitando", False) else True, 60)      # a pergunta tiraria a caixa dela no meio da palavra, e o que ela já digitava viraria a resposta
        self.resposta.clear(); self.esperando = True; t = self._troca(n.get("texto")) or "Posso continuar?"
        try:
            self.m._estado("perguntando"); self.m.canal.enviar("perguntar", texto=t, segundos=self.RESPONDE); self.m._dizer(t + " Diga sim, ou não."); r = self._ate(lambda: self.resposta[-1] if self.resposta else None, self.RESPONDE)
        finally:
            self.esperando = False; self.m.canal.enviar("limpar", so="legenda"); self.m._estado("agindo", "")
        return "sim" if r and SIM.match(travas.liso(r)) else "nao"

    def _guardar(self, n):
        t = self._troca(n.get("texto")) or self.resultado or self._lido()
        if not t.strip():
            raise Falhou("não há nada para guardar ainda")
        nome = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", str(n.get("nome") or self.f.get("nome") or "Rasante")).strip(" .")[:60] or "Rasante"; p = Path.home() / "Documents"; p = (p if p.exists() else Path.home()) / "Rasante"; p.mkdir(exist_ok=True); arq = p / f"{nome} {time.strftime('%Y-%m-%d %Hh%M')}.txt"; arq.write_text(t, encoding="utf-8"); return f"Guardei em Documentos, Rasante: {arq.name}"

    def _fazer(self, n):
        """(o resultado, a saída por onde seguir)."""
        t = n.get("tipo"); fica = self.resultado
        if t == "abrir":
            self._abrir(n); return fica, ""
        if t == "ler":
            return self._ler(n), ""
        if t == "pedir":
            p = self._troca(n.get("texto")).strip()
            if not p:
                raise Falhou("falta escrever o pedido")
            return self._pedir(p, self._lido() or self.resultado if n.get("usar") else "") or fica, ""
        if t == "falar":
            x = self._troca(n.get("texto")) or self.resultado
            if not x.strip():
                raise Falhou("falta o que falar")
            k = self.m.boca.dizer(x); self._ate(lambda: True if self.m.boca.espere(k, 0) else None, 240); return fica, ""
        if t == "mostrar":
            x = self._troca(n.get("texto")) or self.resultado or self._lido(); self._aberto(); self.mostrou = x; self.m.canal.enviar("escrever", texto=x[:20000], fim=True); return fica, ""
        if t == "copiar":
            x = self._troca(n.get("texto")) or self.resultado or self._lido(); self._ordem(lambda voo: voo.tela.copiar(x) or "copiei"); return fica, ""
        if t == "guardar":
            self.mostrou = self.mostrou or self._guardar(n); return fica, ""
        if t == "tecla":
            self._pedir(f"aperta a tecla {str(n.get('tecla') or 'Enter')[:30]}"); return fica, ""
        if t == "esperar":
            self._ate(lambda: None, max(0, min(3600, float(n.get("segundos") or 1)))); return fica, ""
        if t == "perguntar":
            return fica, self._perguntar(n)
        if t == "se":
            quer = [" ".join(re.findall(r"[a-z0-9]+", travas.liso(x))) for x in re.split(r"[,;]| ou ", str(n.get("tem") or "")) if x.strip()]; aqui = f" {' '.join(re.findall(r'[a-z0-9]+', travas.liso(self.resultado or self._lido())))} "
            if not quer:
                raise Falhou("falta dizer o que procurar no resultado")
            return fica, "sim" if any(f" {q} " in aqui for q in quer if q) else "nao"
        if t == "fluxo":
            outro = next((x for x in n.get("dentro") or () if x), None) or n.get("fluxo_dentro")
            if not outro or self.fundo > 2:
                raise Falhou("não achei o outro fluxo" if not outro else "um fluxo dentro do outro vezes demais")
            c = Corrida(self.m, outro, "dentro", self.fundo + 1); c.para, c.abriu, c.lidos, c.resultado = self.para, self.abriu, self.lidos, self.resultado; self.dentro = c
            try:
                fim, texto = c.rodar(lambda *a: None)
            finally:
                self.dentro, self.abriu = None, c.abriu
            if fim != "feito":
                raise Parou if fim == "parado" else Falhou(texto)
            return c.resultado, ""
        raise Falhou("não conheço esta etapa")

    dentro, rotulo = None, ""

    def rodar(self, avisar):
        """Do começo ao fim. Devolve («feito» | «falhou» | «parado», o que dizer)."""
        try:
            nos, ligas = ordem(self.f)
        except Falhou as e:
            return "falhou", str(e)
        viva, fez, n_total, i = {str(n["id"]) for n in nos if n.get("tipo") in GATILHOS}, 0, sum(n.get("tipo") not in GATILHOS for n in nos), 0; tem_gatilho = bool(viva); saiu = {i: {""} for i in viva}; entra = {}
        for d, s, p in ligas:
            entra.setdefault(p, []).append((d, s))
        if not n_total:
            return "falhou", "o fluxo ainda não tem nenhuma etapa"
        for n in nos:
            k, t = str(n["id"]), n.get("tipo")
            if t in GATILHOS:
                continue
            if entra.get(k) and not any(s in saiu.get(d, ()) for d, s in entra[k]) or not entra.get(k) and tem_gatilho:      # o caminho não passou por aqui, ou ela ficou solta no quadro
                avisar(k, "pulou", "", 0); continue
            i += 1; t0 = time.time(); avisar(k, "fazendo", "", 0); self.rotulo = f"{NOMES.get(t, 'Etapa')} ({i} de {n_total})"; self.m._passo_do_fluxo(self.rotulo, self.abriu)
            try:
                self.resultado, por = self._fazer(n); saiu[k] = {por} if por else {""}; fez += 1; avisar(k, "feito", {"sim": "Sim", "nao": "Não"}.get(por, self.resultado[:400] if t in ("ler", "pedir") else ""), round(1000 * (time.time() - t0)))
            except Parou:
                avisar(k, "parado", "Você mandou parar", round(1000 * (time.time() - t0))); return "parado", "parei no meio"
            except (Falhou, OSError, ValueError, RuntimeError) as e:
                avisar(k, "falhou", str(e)[:300] or type(e).__name__, round(1000 * (time.time() - t0))); return "falhou", str(e)[:300]
        return ("feito", self.mostrou or self.resultado) if fez else ("falhou", "nenhuma etapa está ligada ao começo")


class Escrito(str):
    """Um pedido que veio do fluxo: não ensina nada e não é nome de rotina."""
