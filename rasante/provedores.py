"""Quem pensa pelo Rasante, e é ela quem escolhe: a assinatura que já tem no computador (Claude, Codex…), um agente de terminal que fala ACP, um endereço próprio (OpenRouter e compatíveis) ou uma IA que roda aqui mesmo (Ollama, LM Studio).
Aqui mora a lista, o que cada um tem, quanto do limite já foi, a prova de que ele enxerga a tela, a troca sozinha quando o limite acaba e a conta do uso. Login e senha são com o programa de cada um: o Rasante nunca lê nem guarda."""
import io, json, os, queue, random, re, shutil, socket, subprocess, threading, time
from pathlib import Path
from urllib.parse import urlsplit
from . import cerebro, conexoes
from .caderno import _gravar, _ler
from .cerebro import Foto, Limite, quando
from .conexoes import achar, janela
from .voo import Trocou

# tipo: «claude» e «codex» têm porta própria; «acp» é um agente de terminal; «http», um endereço compatível com a OpenAI. `onde`: assinatura, agente, chave ou aqui (roda neste computador)
LISTA = json.loads((Path(__file__).resolve().parent.parent / "interface/camada/provedores.json").read_text(encoding="utf-8"))      # a casca lê o mesmo arquivo: é dele que ela tira o site e o comando de entrar
NIVEIS = ["low", "medium", "high", "xhigh", "max"]
# um modelo, como o painel mostra: {id, nome, diz, grupo, gratis, preco, cego, esforcos, normal, rapido}. `esforcos`: os níveis que ELE aceita, do mais leve ao mais fundo; `normal`: o que o dono dele usa; `rapido`: o que dizer do modo rápido, se há um; `cego`: não recebe imagem, e então não serve
DO_CLAUDE = [{"id": "claude-sonnet-5-5", "nome": "Sonnet 5.5", "diz": "Equilibrado", "padrao": True, "esforcos": NIVEIS}, {"id": "claude-haiku-5-5", "nome": "Haiku 5.5", "diz": "O mais rápido", "esforcos": NIVEIS}, {"id": "claude-opus-5-5", "nome": "Opus 5.5", "diz": "Pensa melhor, demora mais", "esforcos": NIVEIS, "rapido": "Responde mais depressa. O Claude cobra à parte do plano."}]
DIZ_CLAUDE = (("opus", "Pensa melhor, demora mais"), ("fable", "Para o mais difícil; o mais demorado"), ("sonnet", "Equilibrado"), ("haiku", "O mais rápido"))
PENSA = re.compile(r"(?:^|/)(?:gpt-(?:[5-9]|oss)|o\d|gemini-(?:2\.5|[3-9])|qwen-?[3-9]|deepseek-(?:r|v[3-9])|grok-[3-9]|magistral|glm-[4-9])", re.I)      # quem não conta os níveis, mas se sabe que pensa antes de responder. Recusou o ajuste? O pedido vai de novo sem ele
# o OpenCode sem ferramenta nenhuma: nem terminal, nem arquivo, nem internet, nem as que ela ligou nele
TRAVA = {"opencode": {"OPENCODE_CONFIG_CONTENT": json.dumps({"permission": {"*": "deny"}, "tools": {"*": False}, "share": "disabled", "autoupdate": False})}}
NOME = re.compile(r"[a-z0-9][a-z0-9_-]{0,30}")
# o Antigravity solto cria arquivo na pasta dele sem pedir licença; como este agente, sem os componentes de fábrica, não lê, não cria, não abre e não navega (provado em 17/12/2026, provas/trava_agentes.py)
AGENTE = """---
name: rasante
description: Responde só com texto
mainAgent: true
excludeDefaultComponents: true
inheritMcp: false
---

# Papel

Você responde só com texto, do jeito que a primeira mensagem explicar.
"""


def pasta_do_gemini():
    """A pasta em que o Antigravity trabalha: só a definição do agente sem ferramentas."""
    p = Path(conexoes.pasta_vazia() + "-gemini"); a = p / ".agents/agents/rasante/agent.md"
    if not a.exists() or a.read_text(encoding="utf-8") != AGENTE:
        a.parent.mkdir(parents=True, exist_ok=True); a.write_text(AGENTE, encoding="utf-8")
    return str(p)


def todos(cfg):
    """A lista de fábrica e os que ela acrescentou (`cfg.provedores`: {id: {nome, url}}), que são sempre um endereço compatível com a OpenAI."""
    meus = [{"id": i, "nome": str(p.get("nome") or i)[:40], "tipo": "http", "onde": "chave", "url": str(p.get("url") or ""), "diz": "Seu provedor", "meu": True} for i, p in (cfg.get("provedores") or {}).items() if isinstance(p, dict) and NOME.fullmatch(str(i)) and not any(i == x["id"] for x in LISTA)]
    return [dict(p) for p in LISTA] + meus


def um(cfg, qual):
    return next((p for p in todos(cfg) if p["id"] == qual), None)


def modelo_de(cfg, p):
    """O modelo que ela escolheu para esse provedor."""
    return str((cfg.get("modelos") or {}).get(p["id"]) or (cfg.get("modelo") or "claude-sonnet-5-5" if p["id"] == "claude" else ""))


def esforco_de(cfg, p, modelo=None):
    """Quanto ela quer que esse modelo pense, ou '' se não escolheu. Cada modelo tem o seu."""
    v = (cfg.get("esforcos") or {}).get(f"{p['id']}|{modelo if modelo is not None else modelo_de(cfg, p)}"); return str(v) if v and re.fullmatch(r"[a-z]{2,12}", str(v)) else ""


def rapido_de(cfg, p, modelo=None):
    return (cfg.get("rapidos") or {}).get(f"{p['id']}|{modelo if modelo is not None else modelo_de(cfg, p)}") is True


# ── trocar falando: «usa o Opus», «esforço alto», «liga o modo rápido» ──
DITOS = {"nenhum": "none", "minimo": "minimal", "baixo": "low", "leve": "low", "medio": "medium", "normal": "", "alto": "high", "muito alto": "xhigh", "altissimo": "xhigh", "maximo": "max", "total": "max"}
DIZ = {"none": "sem pensar", "minimal": "mínimo", "low": "baixo", "medium": "médio", "high": "alto", "xhigh": "muito alto", "max": "máximo", "": "normal"}
_NIVEL = r"(muito alto|altissimo|alto|medio|baixo|leve|minimo|maximo|total|normal)"
USA = re.compile(r"(?:por favor |rasante |agora |entao |ai )*(?:usa|use|usar|muda|mude|mudar|troca|troque|trocar|passa|passe|coloca|bota|quero usar|quero)(?: (?:o|a|para|pra|pro|ao|com|no|na|modelo|ia|inteligencia))* ([a-z0-9. ]+?)(?:(?: com| no| em| e)?(?: o)? esforco " + _NIVEL + r")?( (?:no |em |com )?(?:o )?modo rapido)?(?: agora| por favor)?")
ESFORCO = re.compile(r"(?:por favor |rasante |agora |entao |ai )*(?:(?:usa|use|muda|mude|troca|coloca|bota|poe|deixa|quero|pensa)(?: (?:o|a|com|no|em|para|pra|pro))* )?esforco(?: (?:no|em|para|pra|pro|de))* " + _NIVEL)
MAIS_ESFORCO = re.compile(r"(?:por favor |rasante |agora |ai )*(aumenta|aumente|sobe|diminui|diminua|abaixa|baixa)(?: (?:o|a))? esforco")
RAPIDO = re.compile(r"(?:por favor |rasante |agora |entao |ai )*(?:(liga|ligue|ligar|ativa|ative|usa|use|coloca|bota|desliga|desligue|desligar|desativa|tira|sai)(?: (?:o|no|em|do|para|pra))* )?modo rapido(?: (ligado|desligado))?")
QUAL = re.compile(r"(?:rasante )?(?:qual|quem|que)(?: (?:e|o|a|modelo|ia|inteligencia))*(?: (?:que )?(?:voce|vc|ta|esta|estamos|esta|e|usando|pensando|agora|em|uso|esta usando))+")
APELIDOS = {"gpt": "codex", "chat gpt": "codex", "chatgpt": "codex", "open ai": "codex", "openai": "codex", "codex": "codex", "claude": "claude", "cloud": "claude", "claudio": "claude", "open router": "openrouter", "openrouter": "openrouter", "open code": "opencode", "opencode": "opencode", "ollama": "ollama", "gemini": "gemini", "lm studio": "lmstudio"}


# como quem transcreve escreve os nomes que não são português (medido em 17/12/2026: «Usa o apus»)
TORTO = [(re.compile(rf"\b(?:{rx})\b"), c) for rx, c in (("[ao]p[ou]s|hopus|o pus", "opus"), ("son[ei]t[eo]?|sonnets?|son et|sunet", "sonnet"), ("[hr]?ai ?[kc][uo]|raiku|haicai", "haiku"), ("f[ae]i?b[oeu]l|feibou?|fabio|fabula", "fable"), ("c[oó]decs?|kodex|codecs|codeks|code x", "codex"), ("[jg]emin[ei]|geminis?|gemeos?", "gemini"), ("clode|cloud|claud|claudio", "claude"))]


def a_parte(i):
    return ", cobrado à parte do plano" if i == "claude" else ""


def por_voz(fala, cfg, fichas=None, limpo=None):
    """O que muda na configuração por causa desta frase, e o que dizer a ela; None = a frase não é sobre isso. `fichas`: {provedor: os modelos que ele contou}. Só o que existe: nome que não se conhece fica para a IA, que pode ser um programa ou um botão."""
    f = " ".join(re.sub(r"[^a-z0-9. ]", " ", (limpo or _liso)(fala)).strip(" .").split()); fichas = {"claude": DO_CLAUDE, **{k: v for k, v in (fichas or {}).items() if v}}; p = um(cfg, str(cfg.get("provedor") or "claude")) or um(cfg, "claude"); m = modelo_de(cfg, p)
    ficha = lambda i, q: next((x for x in fichas.get(i, ()) if x["id"] == q), {}); nome = lambda i, q: ficha(i, q).get("nome") or q or um(cfg, i)["nome"]

    def esforco(i, q, e, d):
        """Põe o nível, se esse modelo o aceita."""
        tem = ficha(i, q).get("esforcos")
        if e and tem is not None and e not in tem:
            return None, f"O {nome(i, q)} não tem esforço {DIZ[e]}" + (f". Tem: {', '.join(DIZ.get(x, x) for x in tem)}" if tem else "")
        novo = {k: v for k, v in (d.get("esforcos") or cfg.get("esforcos") or {}).items() if k != f"{i}|{q}"}; return {**d, "esforcos": {**novo, **({f"{i}|{q}": e} if e else {})}}, ""
    if x := ESFORCO.fullmatch(f):
        d, nao = esforco(p["id"], m, DITOS[x[1]], {}); return (d or {}, nao or f"Esforço {DIZ[DITOS[x[1]]]} no {nome(p['id'], m)}")
    if x := MAIS_ESFORCO.fullmatch(f):
        tem = ficha(p["id"], m).get("esforcos") or NIVEIS; agora = esforco_de(cfg, p, m) or "low"; k = (tem.index(agora) if agora in tem else 0) + (1 if x[1][0] in "as" and x[1][:2] in ("au", "so") else -1); e = tem[max(0, min(len(tem) - 1, k))]; d, _ = esforco(p["id"], m, e, {}); return d, f"Esforço {DIZ.get(e, e)} no {nome(p['id'], m)}"
    if (x := RAPIDO.fullmatch(f)) and (x[1] or x[2] or f.endswith("modo rapido")):
        sim = not ((x[1] or "").startswith(("desl", "desa", "tira", "sai")) or x[2] == "desligado")
        if sim and not ficha(p["id"], m).get("rapido") and fichas.get(p["id"]):
            return {}, f"O {nome(p['id'], m)} não tem modo rápido"
        resto = {k: v for k, v in (cfg.get("rapidos") or {}).items() if k != f"{p['id']}|{m}"}; return {"rapidos": {**resto, **({f"{p['id']}|{m}": True} if sim else {})}}, f"Modo rápido {'ligado' if sim else 'desligado'} no {nome(p['id'], m)}" + (a_parte(p["id"]) if sim else "")
    if QUAL.fullmatch(f) and re.search(r"modelo|\bia\b|inteligencia|pensando", f):
        return {}, f"{um(cfg, p['id'])['nome']}, {nome(p['id'], m)}, esforço {DIZ.get(esforco_de(cfg, p, m) or ('low' if p['id'] in ('claude', 'codex', 'gemini') else ''), '')}"
    if not (x := USA.fullmatch(f)):
        return None
    if x[1].strip() and not any(x[1].strip() == k for k in APELIDOS):
        g = x[1]
        for rx, c in TORTO:
            g = rx.sub(c, g)
        x = USA.fullmatch(f.replace(x[1], g, 1)) or x
    quer = x[1].strip(); pal = lambda t: re.findall(r"[a-z]+|\d+(?:\.\d+)?", (limpo or _liso)(t)); i, q = APELIDOS.get(quer), None
    if i and re.match(r"(?:(?:por favor|rasante|agora|entao|ai) )*(?:passa|passe|coloca|bota|quero (?!usar))", f):      # «coloca no Codex» costuma ser a janela dele, não quem pensa
        return None
    if i and not um(cfg, i):
        return None
    if not i:                                                  # um modelo pelo nome: «opus», «sonnet 5.5», «gpt 6 astra». Vale o primeiro da lista dele, que é o mais novo; modelo que não enxerga não serve
        d = pal(quer); ordem = [p["id"], *(k for k in fichas if k != p["id"])]
        i, q = next(((k, y["id"]) for exato in (True, False) for k in ordem for y in fichas.get(k, ()) if d and not y.get("cego") and (k in ("claude", "codex", "gemini") or k == p["id"] or len(d) > 1) and (set(d) == set(pal(y["nome"])) if exato else set(d) <= set(pal(y["nome"] + " " + y["id"].replace("-", " "))))), (None, None))
        if not i:
            return None
    q = q or (cfg.get("modelos") or {}).get(i) or (modelo_de(cfg, um(cfg, i)) if i == "claude" else next((y["id"] for y in fichas.get(i, ()) if re.search(r"luna|mini|spark|flash", y["id"])), "") if i == "codex" else next((y["id"] for y in fichas.get(i, ())), "") if i == "gemini" else "")
    if not q and i not in ("codex", "gemini"):
        return {}, f"Escolha um modelo do {um(cfg, i)['nome']} no painel primeiro"
    d = {"provedor": i, "modelos": {**(cfg.get("modelos") or {}), **({i: q} if q else {})}, "reservas": [r for r in cfg.get("reservas") or [] if r != i], **({"modelo": q} if i == "claude" else {})}; diz = f"Agora quem pensa é o {nome(i, q)}"
    if x[2]:
        d2, nao = esforco(i, q, DITOS[x[2]], d); d, diz = d2 or d, f"{diz}. {nao}" if nao else f"{diz}, esforço {DIZ[DITOS[x[2]]]}"
    if x[3]:
        if ficha(i, q).get("rapido"):
            d["rapidos"] = {**(cfg.get("rapidos") or {}), f"{i}|{q}": True}; diz += ", modo rápido" + a_parte(i)
        else:
            diz += ". Ele não tem modo rápido"
    return d, diz


def _liso(t):
    from .travas import liso
    return liso(t)


# ── abrir ──
def abrir(cfg, qual, sistema=cerebro.SISTEMA, conta=None, ao_limite=None):
    """A IA desse provedor, pronta para decidir. No Claude são duas (a rápida e a cuidadosa); nos outros, uma."""
    p = um(cfg, qual)
    if not p:
        raise RuntimeError("esse provedor não existe mais")

    def vestir(s):
        s.provedor, s.conta, s.ao_limite = p["id"], conta, (lambda j: ao_limite(p["id"], j)) if ao_limite else None; return s
    m = modelo_de(cfg, p)
    if p["tipo"] == "claude":
        e, r = esforco_de(cfg, p, m) or "low", rapido_de(cfg, p, m)      # a rápida, que só adianta o cursor, continua leve: quem pensa é a que ela escolheu
        return cerebro.CerebroDuplo(m, sistema=sistema, fabrica=lambda *a, pequena=False, **k: vestir(cerebro.CerebroClaude(*a, pequena=pequena, **k, **({} if pequena else {"esforco": e, "rapido": r}))))
    return cerebro.CerebroDuplo(m, None, sistema, lambda modelo, sistema, pequena=False: vestir(sessao(cfg, p, modelo, sistema)))


def escritor(cfg, qual, sistema, conta=None, ao_limite=None):
    """Uma sessão só, para escrever com calma: a resposta é o texto inteiro (`Resposta.dito`), e não ações. No Claude é o Opus, leve (escreve em 8 a 16 s; no médio, 13 a 21), que nos jogos difíceis venceu onde o Sonnet perdia (20/12/2026), e são poucas perguntas por partida."""
    p = um(cfg, qual)
    if not p:
        raise RuntimeError("esse provedor não existe mais")
    m = modelo_de(cfg, p); m = "claude-opus-5-5" if p["tipo"] == "claude" and re.search("sonnet|haiku", m) else m; s = cerebro.CerebroClaude(m, e if (e := esforco_de(cfg, p, m)) in ("medium", "high", "xhigh", "max") else "low", sistema) if p["tipo"] == "claude" else sessao(cfg, p, m, sistema)
    s.provedor, s.conta, s.ao_limite = p["id"], conta, (lambda j: ao_limite(p["id"], j)) if ao_limite else None; return s


def sessao(cfg, p, modelo, sistema):
    e, depressa = esforco_de(cfg, p, modelo), rapido_de(cfg, p, modelo)
    if p["tipo"] == "codex":
        s = conexoes.SessaoCodex(modelo, sistema); s.esforco, s.rapido = e or s.esforco, depressa; return s
    if p["tipo"] == "acp":
        if p["id"] == "gemini":
            return conexoes.SessaoACP([p["programa"], *p["args"]], modelo, sistema, esforco=e or "low", pasta=pasta_do_gemini())
        if p["id"] not in TRAVA:
            raise RuntimeError("ainda falta travar as ferramentas desse agente")
        return conexoes.SessaoACP([p["programa"], *p["args"]], modelo, sistema, env=TRAVA[p["id"]], esforco=e)
    if p.get("subir"):
        subir(p)
    s = conexoes.SessaoHTTP(p["url"], modelo, chave_de(cfg, p), sistema); s.prazo = 150 if p["onde"] == "aqui" else 60 if e in ("high", "xhigh", "max") else s.prazo; s.esforco, s.rapido, s.ajustes = e, depressa, "openrouter" if p["id"] == "openrouter" else "openai"; return s      # modelo que roda aqui leva até dois minutos para entrar na memória


_no_ar = {}


def subir(p):
    """O Hermes empresta a conta dela por um endereço local (`hermes proxy`), sem ferramenta nenhuma no meio. Liga se ainda não estiver no ar; fecha junto com o Rasante."""
    u = urlsplit(p["url"])
    for vez in range(40):
        try:
            socket.create_connection((u.hostname, u.port), .25).close(); return
        except OSError:
            if not vez:
                c = achar(p["programa"])
                if not c:
                    raise RuntimeError("não achei esse programa neste computador") from None
                if (velho := _no_ar.get(p["id"])) is None or velho.poll() is not None:
                    _no_ar[p["id"]] = subprocess.Popen([c, *p["subir"]], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=conexoes.SEM_JANELA, cwd=conexoes.pasta_vazia()); conexoes.amarrar(_no_ar[p["id"]])
            time.sleep(.25)
    raise RuntimeError("esse programa não ligou a tempo")


def chave_de(cfg, p):
    """A chave que ela colou no painel. Só vai para o endereço daquele provedor."""
    return str((cfg.get("chaves") or {}).get(p["id"]) or "")


class Revezamento:
    """A mesma forma do `CerebroDuplo`, com os reservas atrás: o limite de um acabou, o próximo assume e ela nem precisa repetir o pedido. `fila`: os provedores, na ordem; `abrir(id)`; `ao_trocar(de, para)`; `renova(id)`: quando o limite daquele volta, ou 0 se não se sabe."""
    ESPERA = 600                                              # sem saber quando volta (limite por minuto, por exemplo), tenta de novo em dez minutos; se ainda não deu, em vinte, quarenta… até quase três horas
    pronto, seguidas, fechado = None, 0, False                # o preferido já aberto, esperando a vez; quantas vezes seguidas ele voltou sem limite; este revezamento acabou

    def __init__(self, fila, abrir, ao_trocar=lambda de, para: None, renova=lambda i: 0):
        self.fila, self.abrir, self.ao_trocar, self.renova, self.i, self.atual, self.volta = list(fila), abrir, ao_trocar, renova, 0, None, 0.0; self._por(0)

    def _por(self, i):
        """O primeiro que abre, daqui para a frente."""
        erro = None
        for k in range(i, len(self.fila)):
            try:
                novo = self.abrir(self.fila[k])
            except (RuntimeError, OSError) as e:
                erro = erro or e; continue
            velho, self.atual, self.i = self.atual, novo, k
            if velho:
                threading.Thread(target=velho.fechar, daemon=True).start()
            return
        raise erro or RuntimeError("nenhuma IA está ligada: abra o Rasante e escolha uma em «Inteligência»")

    c = property(lambda s: getattr(s.atual, "c", s.atual))
    quem = property(lambda s: getattr(s.atual, "quem", ""))
    provedor = property(lambda s: s.fila[s.i])

    def vivo(self):
        return self.atual.vivo()

    def apostar(self, foto, texto):
        getattr(self.atual, "apostar", lambda *a: None)(foto, texto)

    def renovar(self, *a):
        if self.i and not any(a):                             # só entre um pedido e outro: no meio da tarefa, quem começou termina. A troca é feita aqui, por quem pergunta, e nunca por trás: assim não corta resposta nenhuma
            if novo := self.pronto:
                self.pronto = None
                if novo.vivo():
                    velho, self.atual, self.i = self.atual, novo, 0; threading.Thread(target=velho.fechar, daemon=True).start()
            elif time.time() >= self.volta:
                self.volta = time.time() + self.ESPERA; threading.Thread(target=self._voltar, daemon=True).start()
        getattr(self.atual, "renovar", lambda *a: None)(*a)

    def _voltar(self):
        """O preferido dela abre por trás e fica esperando a vez; não abriu, fica quem está."""
        try:
            novo = self.abrir(self.fila[0])
        except (RuntimeError, OSError):
            return
        self.pronto = novo
        if self.fechado:                                      # fecharam enquanto ele abria
            novo.fechar()

    def fechar(self):
        self.fechado = True; self.atual.fechar()
        if self.pronto:
            self.pronto.fechar()

    def decidir(self, *a, **k):
        try:
            i = iter(self.atual.decidir(*a, **k)); primeira = next(i, None)
        except Limite as e:
            de = self.provedor
            if self.i + 1 >= len(self.fila):
                raise
            foi, agora = self.i, time.time(); self._por(foi + 1); self.seguidas += not foi; quando_volta = self.renova(de)
            self.volta = max(agora + 60, quando_volta) if quando_volta > agora else agora + self.ESPERA * 2 ** max(0, min(self.seguidas, 5) - 1)
            if foi or self.seguidas == 1:                     # voltou cedo demais e o limite continua: ela já sabe, não se repete o recado
                self.ao_trocar(de, self.provedor)
            raise Trocou(str(e)) from None      # a pergunta é refeita inteira: a IA nova não viu nada do que veio antes
        if not self.i:
            self.seguidas = 0
        if primeira is not None:
            yield primeira; yield from i


# ── o que cada um tem, sem gastar nada ──
def entrou_no_claude(prazo=9):
    """O Claude Code conta o plano e o limite sem receber pergunta nenhuma (medido em 16/12/2026). Versão que não conhece essa consulta (2.1.332, no notebook) diz pelo menos se há conta: o limite aparece junto com a primeira resposta. {plano, janelas} ou RuntimeError."""
    try:
        r = _uso_do_claude(prazo)
        if r["plano"] or r["janelas"]:
            return r
    except RuntimeError:
        pass
    try:
        s = json.loads(subprocess.run([*cerebro.achar_claude(), "auth", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, creationflags=conexoes.SEM_JANELA, stdin=subprocess.DEVNULL, cwd=conexoes.pasta_vazia()).stdout or "{}")
    except (subprocess.SubprocessError, OSError, ValueError):
        raise RuntimeError("o Claude Code não respondeu") from None
    return {"plano": str(s.get("subscriptionType") or ("ligado" if s.get("loggedIn") else "")), "janelas": []}


def _uso_do_claude(prazo):
    s = cerebro.CerebroClaude("claude-haiku-5-5", sistema="."); q = queue.Queue(); s.ao_controle = q.put; modelos = []
    try:
        s.p.stdin.write('{"type":"control_request","request_id":"quem","request":{"subtype":"initialize"}}\n{"type":"control_request","request_id":"uso","request":{"subtype":"get_usage"}}\n'); s.p.stdin.flush(); r, fim = {}, time.time() + prazo
        while not ("rate_limits" in r or "subscription_type" in r):      # as duas respostas chegam pela mesma porta, na ordem em que ficam prontas
            r = q.get(timeout=max(.1, fim - time.time())); modelos = modelos_do_claude(r.get("models")) or modelos
    except (queue.Empty, OSError):
        raise RuntimeError("o Claude Code não respondeu") from None
    finally:
        s.fechar()
    l = r.get("rate_limits") or {}
    return {"plano": str(r.get("subscription_type") or ""), "modelos": modelos, "janelas": [janela(m, j["utilization"], quando(j.get("resets_at"))) for n, m in (("five_hour", 300), ("seven_day", 10080)) if isinstance(j := l.get(n), dict) and j.get("utilization") is not None]}


def modelos_do_claude(l):
    """Os modelos que o Claude Code oferece a esta conta, com os níveis de esforço e o modo rápido de cada um. O que ele chama de «overflow» são os anteriores."""
    saiu, vistos = [], set()
    for m in l if isinstance(l, list) else []:
        i = str(m.get("resolvedModel") or "") if isinstance(m, dict) else ""
        if not i.startswith("claude-") or i in vistos or m.get("value") == "default":      # «default» é um dos outros, com outro nome
            continue
        vistos.add(i); saiu.append({"id": i, "nome": str(m.get("displayName") or i), "diz": next((d for k, d in DIZ_CLAUDE if k in i), ""), "grupo": "Anteriores" if m.get("overflow") else "", "padrao": i == "claude-sonnet-5-5", "esforcos": [str(e) for e in m.get("supportedEffortLevels") or []], "normal": "", **({"rapido": DO_CLAUDE[2]["rapido"]} if m.get("supportsFastMode") else {})})
    return saiu


_opencode = [0.0, []]


def modelos_do_opencode():
    """O que o OpenCode tem ligado, com o que cada um aceita: imagem, níveis de esforço e preço. Não gasta nada, mas leva até vinte segundos: vale por meia hora."""
    if time.time() - _opencode[0] < 1800 and _opencode[1]:
        return _opencode[1]
    c = achar("opencode"); t = subprocess.run([c, "models", "--verbose"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45, creationflags=conexoes.SEM_JANELA, stdin=subprocess.DEVNULL, cwd=conexoes.pasta_vazia()).stdout or ""; saiu, le, i = [], json.JSONDecoder(), 0
    while (m := re.compile(r"^([\w.-]+/\S+)\s*\n(?=\{)", re.M).search(t, i)):
        try:
            d, i = le.raw_decode(t, m.end())
        except ValueError:
            break
        custo = d.get("cost") or {}; vem = ((d.get("capabilities") or {}).get("input")) or {}; gratis = not (custo.get("input") or custo.get("output")); nome = str(d.get("name") or m[1])
        saiu.append({"id": m[1], "nome": re.sub(r"\s+Free$", "", nome) if gratis else nome, "grupo": str(d.get("providerID") or m[1].split("/")[0]), "gratis": gratis, "preco": "" if gratis else preco(custo.get("input"), custo.get("output")), "cego": not vem.get("image"), "esforcos": [e for e in d.get("variants") or {}]})
    saiu.sort(key=lambda m: (m["cego"], not m["gratis"], m["grupo"], m["nome"].lower())); _opencode[:] = time.time(), saiu; return saiu


def do_gemini():
    """Modelos, limite e se há conta, perguntando ao Antigravity. Não gasta nada."""
    c = conexoes.achar_novo("antigravity"); roda = lambda *a: subprocess.run([c, *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, creationflags=conexoes.SEM_JANELA, stdin=subprocess.DEVNULL, cwd=pasta_do_gemini())
    r = roda("models"); juntos = {}
    for m in re.finditer(r"^(\S+?)(?:-(none|low|medium|high|xhigh|max))?\t(.+?)(?: \([^()]*\))?\s*$", r.stdout or "", re.M):
        juntos.setdefault(m[1], {"id": m[1], "nome": m[3], "esforcos": []})["esforcos"] += [m[2]] if m[2] else []
    if not juntos:
        raise RuntimeError("auth required" if re.search(r"log ?in|sign|auth", r.stdout + r.stderr, re.I) else "o Antigravity não contou os modelos")
    ordem = ["none", *NIVEIS]; ms = [{**m, "esforcos": sorted(m["esforcos"], key=ordem.index)} for m in juntos.values()]; ms[0]["padrao"] = True; janelas = []
    try:
        for g in json.loads(roda("usage", "--output-format", "json").stdout)["command"]["data"]["groups"]:
            for b in g.get("buckets") or []:
                janelas.append(janela({"weekly": 10080, "five_hour": 300, "daily": 1440}.get(b.get("window"), 0), 100 * (1 - float(b["remaining_fraction"])), quando(b.get("reset_time"))))
    except (subprocess.SubprocessError, OSError, ValueError, KeyError, TypeError):
        pass
    return {"modelos": ms, "janelas": janelas}


def preco(entra, sai):
    """Por milhão de tokens, entrada e saída: «US$ 0,15 e 0,60»."""
    n = lambda v: f"{float(v or 0):.2f}".replace(".", ","); return f"US$ {n(entra)} e {n(sai)}"


def do_openrouter(chave):
    """Quanto a chave já gastou e quanto resta, se ela pôs um teto."""
    d = conexoes.ler_http("https://openrouter.ai/api/v1", "/key", chave).get("data") or {}; teto, resta = d.get("limit"), d.get("limit_remaining")
    return {"plano": "grátis" if d.get("is_free_tier") else "", "janelas": [{**janela(0, 100 * (1 - resta / teto), 0), "nome": "teto da chave"}] if teto and resta is not None else [], "gasto": {"mes": d.get("usage_monthly"), "dia": d.get("usage_daily")}}


def modelos_http(p, chave):
    """Os modelos desse endereço. Só o OpenRouter conta quais enxergam imagem, e só esses servem; nos outros, quem diz é a prova."""
    d = conexoes.ler_http(p["url"], "/models", chave, 2 if p["onde"] == "aqui" else 8); l = d.get("data") if isinstance(d, dict) else d
    l = [m for m in (l if isinstance(l, list) else []) if isinstance(m, dict) and m.get("id")]
    if p["id"] == "openrouter":
        l = [m for m in l if "image" in ((m.get("architecture") or {}).get("input_modalities") or ())]
    l = [m for m in l if not re.search(r"embed|whisper|tts|rerank|moderation|guard|lyria|image-preview", str(m["id"]), re.I)][:600]
    if p["id"] != "openrouter":
        return [{"id": i, "nome": str(m.get("name") or i).removeprefix("models/"), "esforcos": ["low", "medium", "high"] if PENSA.search(i) else []} for m in l if (i := str(m["id"]).removeprefix("models/"))]
    saiu = []
    for m in l:
        dono, _, nome = str(m.get("name") or m["id"]).partition(": "); custa = m.get("pricing") or {}; pensa = m.get("reasoning") or {}; v = lambda k: 1e6 * float(custa.get(k) or 0)
        niveis = [e for e in reversed(pensa.get("supported_efforts") or (["high", "medium", "low"] if "reasoning_effort" in (m.get("supported_parameters") or ()) else [])) if e != "none" or not pensa.get("mandatory")]
        try:
            gratis = not (v("prompt") or v("completion"))
        except (TypeError, ValueError):
            gratis = False
        saiu.append({"id": str(m["id"]).removeprefix("models/"), "nome": re.sub(r"\s*\(free\)$", "", nome or dono), "grupo": dono if nome else "Outros", "gratis": gratis, "preco": "" if gratis else "muda conforme o modelo" if v("prompt") < 0 else preco(v("prompt"), v("completion")), "esforcos": niveis, "normal": str(pensa.get("default_effort") or ""), "rapido": "Escolhe quem responde mais depressa. Pode custar mais."})
    return sorted(saiu, key=lambda m: (not m["gratis"], m["grupo"].lower()))


FRASES = [(r"auth\w* required|not logged|unauthori[sz]ed|log ?in (?:required|first)|sign ?in|no auth", "falta entrar na conta dele"), (r"no longer supported|deprecated|migrate to", "esse programa deixou de aceitar a sua conta"), (r"free usage limit|usage limit|rate.?limit|quota", "o limite desse provedor acabou por agora"),
          (r"insufficient|credit|billing|payment", "falta crédito na conta desse provedor"), (r"model.{0,30}(?:not (?:found|supported|exist)|does not exist|invalid)", "esse modelo não está disponível na sua conta"), (r"image.{0,30}(?:not supported|unsupported)|does not support.{0,20}image", "esse modelo não enxerga imagem")]


def que_se_entende(erro):
    """O erro do provedor em português de gente. O que não se conhece vai como veio, dizendo quem falou."""
    e = " ".join(str(erro).split())[:240]
    if re.search(r"[ãõçáéíóú]|\bnão\b", e):                  # já é frase nossa
        return e
    return next((f for rx, f in FRASES if re.search(rx, e, re.I)), f"o provedor respondeu: «{e}»" if e else "não funcionou")


def olhar(cfg, p):
    """Como esse provedor está agora: {estado, porque, plano, janelas, modelos, gasto}. `estado`: pronto, instalar, entrar, chave, desligado, erro ou provar (instalado, mas só a prova diz se funciona)."""
    r = {"id": p["id"], "estado": "pronto", "porque": "", "plano": "", "janelas": [], "modelos": []}
    if p.get("preparo"):
        return {**r, "estado": "preparo"}
    try:
        if p.get("programa") and p["onde"] != "aqui" and not (conexoes.achar_novo if p["id"] in ("codex", "gemini") else achar)(p["programa"]):
            return {**r, "estado": "instalar"}
        if p["id"] == "gemini":
            return {**r, **do_gemini()}
        if p["tipo"] == "claude":
            e = entrou_no_claude(); return {**r, **e, "modelos": e.get("modelos") or DO_CLAUDE, "estado": "pronto" if e["plano"] or e["janelas"] else "entrar"}
        if p["tipo"] == "codex":
            c = conexoes.abrir_codex()
            try:
                conta = c.pedir("account/read", {"refreshToken": False}).get("account")
                if not conta:
                    return {**r, "estado": "entrar"}
                r.update(plano=str(conta.get("planType") or ("chave de API" if conta.get("type") == "apiKey" else "")), modelos=conexoes.modelos_do_codex(c), janelas=conexoes.janelas_do_codex(c.pedir("account/rateLimits/read")) if conta.get("type") == "chatgpt" else []); return r
            finally:
                c.fechar()
        if p["tipo"] == "acp":
            return {**r, "estado": "provar", **({"modelos": modelos_do_opencode()} if p["id"] == "opencode" else {})}
        if p.get("subir"):
            s = subprocess.run([achar(p["programa"]) or p["programa"], "proxy", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25, creationflags=conexoes.SEM_JANELA, stdin=subprocess.DEVNULL).stdout
            if not re.search(rf"\[{p['subir'][-1]}\s*\](?!.*not logged).*", s):
                return {**r, "estado": "entrar", "porque": "No Hermes, o Rasante usa a conta do Nous Portal."}
            subir(p)
        chave = chave_de(cfg, p)
        if p["onde"] == "chave" and not chave and not p.get("meu"):
            if p["id"] == "openrouter":                        # a lista dele é aberta: dá para olhar e escolher antes de ter a chave
                try:
                    r["modelos"] = modelos_http(p, "")
                except (RuntimeError, OSError, ValueError):
                    pass
            return {**r, "estado": "chave"}
        r["modelos"] = modelos_http(p, chave)
        if p["id"] == "openrouter":
            r.update(do_openrouter(chave))
        return r
    except (RuntimeError, OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as e:
        e = chave_de(cfg, p) and str(e).replace(chave_de(cfg, p), "•••") or str(e)      # há provedor que devolve a chave na mensagem de erro
        if p["onde"] == "aqui":
            return {**r, "estado": "desligado" if not p.get("programa") or achar(p["programa"]) else "instalar"}
        return {**r, "estado": "entrar" if re.search(r"auth|log ?in|sign|unauthor", e, re.I) and p["tipo"] != "http" else "erro", "porque": que_se_entende(e)}


def olhar_todos(cfg, avisar, quais=None):
    """Olha cada um por conta própria e conta assim que sabe: o que demora não segura o que já respondeu."""
    ps = [p for p in todos(cfg) if quais is None or p["id"] in quais]; ts = [threading.Thread(target=lambda p=p: avisar(olhar(cfg, p)), daemon=True) for p in ps]
    for t in ts:
        t.start()
    for t in ts:
        t.join(60)


# ── a prova: ele enxerga mesmo a tela, e em quanto tempo? ──
PALAVRAS = ("Salvar", "Cancelar", "Voltar", "Abrir", "Editar", "Buscar")


def tela_de_prova(sorte=random):
    """Uma tela inventada, com seis botões espalhados. (foto, o nome do botão pedido, onde ele está)."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1280, 720), "#f4f4f7"); d = ImageDraw.Draw(im); lugares = [(x, y) for x in (90, 520, 950) for y in (130, 460)]; sorte.shuffle(lugares)
    try:
        letra = ImageFont.truetype("segoeui.ttf", 26)
    except OSError:
        letra = ImageFont.load_default(26)
    onde = {}
    for nome, (x, y) in zip(PALAVRAS, lugares):
        d.rounded_rectangle((x, y, x + 240, y + 70), 12, fill="#ffffff", outline="#8a8aa0", width=2); d.text((x + 120, y + 35), nome, fill="#1d1033", font=letra, anchor="mm"); onde[nome] = (x, y, x + 240, y + 70)
    b = io.BytesIO(); im.save(b, "JPEG", quality=82); quer = sorte.choice(PALAVRAS); return Foto(b.getvalue(), b.getvalue(), 1.0), quer, onde[quer]


def provar(cfg, qual, conta=None, abrir=abrir, ao_limite=None):
    """Pede dois cliques em telas inventadas, uma diferente da outra. {id, ok, s, porque, modelo}: `ok` é ter acertado os botões."""
    c = None; r = {"id": qual, "ok": False, "s": None, "porque": "", "modelo": ""}
    try:
        c = abrir(cfg, qual, conta=conta, ao_limite=ao_limite); limite = time.perf_counter() + (200 if (um(cfg, qual) or {}).get("onde") == "aqui" else 75)
        if (pronta := getattr(c.c, "pronta", None)) and not pronta.wait(45):      # ligar o programa é uma vez só; o que interessa é quanto ele demora para responder
            raise RuntimeError("não abriu a tempo")
        if (ms := getattr(c.c, "modelos", None)) and qual not in TRAVA:      # agente de terminal que só conta os modelos depois de aberto
            r["modelos"] = ms
        certas = erradas = vez = 0
        while certas < 2 and erradas < 2:                      # duas certas em até três: um tropeço não condena uma IA boa. Vale o tempo da última, porque a primeira resposta sempre demora mais
            foto, quer, (x1, y1, x2, y2) = tela_de_prova(); t0 = time.perf_counter()      # a tela muda sempre: na mesma, a IA responderia que já clicou
            a = next(iter(c.decidir(lambda: foto, ("Pedido novo, tela nova. " if vez else "") + f"Ela disse até agora: clica em {quer}", largar=lambda: time.perf_counter() > limite)), {}); vez += 1; r["s"] = round(time.perf_counter() - t0, 2); r["modelo"] = c.c.quem
            if a.get("acao") in ("clicar", "duplo") and x1 <= a["x"] <= x2 and y1 <= a["y"] <= y2:
                certas += 1
            else:
                erradas += 1
        r["ok"] = certas == 2
        if not r["ok"]:
            r["porque"] = "respondeu, mas não acertou o botão na tela de prova: com esse modelo ele vai errar os cliques"
    except (cerebro.Cancelado, RuntimeError, OSError) as e:
        r["porque"] = que_se_entende(e) if str(e) else "não respondeu a tempo"
        if qual == "opencode" and "tempo" in r["porque"]:      # ele fica mudo quando o limite acaba, em vez de dizer
            r["porque"] = "não respondeu: o limite grátis do OpenCode pode ter acabado por hoje"
    finally:
        if c:
            c.fechar()
    return r


# ── a conta do uso ──
class Uso:
    """Quantas perguntas, letras e segundos, por dia e por modelo, em uso.json. Só números: nada do que foi dito."""

    def __init__(self, arquivo="", agora=time.time):
        self.arquivo, self.agora, self.trava = arquivo, agora, threading.Lock(); self.d = _ler(arquivo) if arquivo else {}
        if arquivo and not self.d and os.path.exists(arquivo) and os.path.getsize(arquivo) > 2:      # não deu para ler: guarda o velho antes de começar outro
            shutil.copy(arquivo, arquivo + ".antes")

    def contar(self, g):
        with self.trava:
            h = self.d.setdefault(time.strftime("%Y-%m-%d", time.localtime(self.agora())), {}).setdefault(f"{g.get('provedor') or 'claude'}|{g.get('modelo') or ''}", {"n": 0, "entra": 0, "sai": 0, "guardado": 0, "ms": 0, "erros": 0})
            h["n"] += 1; h["erros"] += bool(g.get("erro"))
            if g.get("apoio"):                                 # a rápida do Claude responde à mesma pergunta que a cuidadosa: conta o gasto, não conta como outra pergunta
                h["apoio"] = 1
            for k in ("entra", "sai", "guardado", "ms"):
                h[k] += int(g.get(k) or 0)
            if len(self.d) > 400:
                self.d.pop(min(self.d))
            if self.arquivo:
                _gravar(Path(self.arquivo), self.d)

    def apagar(self):
        with self.trava:
            self.d = {}
            if self.arquivo and os.path.exists(self.arquivo):
                os.unlink(self.arquivo)
