"""As palavras que o transcritor não conhece. Ele escreve o que soa parecido em português: «IDE» vira «ideia», «Antigravity» vira «antigraft» (uso real de 18/12/2026: cinco pedidos perdidos em um minuto).
Aqui a palavra certa volta antes de qualquer um ler a frase: os nomes de sempre, os programas instalados neste computador e o que ela mesma corrigiu («quando eu falo ideia, é IDE»)."""
import re
from difflib import SequenceMatcher
from .travas import liso

_I = re.IGNORECASE
# (o que o transcritor escreve, o certo). Só entra aqui som que não é palavra de uso comum, ou que só se troca no meio de uma ordem de computador
SEMPRE = [(re.compile(p, _I), c) for p, c in (
    (r"\bl?(?:anti|ante)[\s-]*(?:gra(?:ft|f|vt|vit[iy]|vity|vite|viti|v[íi]t[iy]|fite|fit|phic|fic|ve|v)|gr[aá]vit[iy]|gravi?dade|grafite)s?\b", "Antigravity"),
    (r"\bi[\s.-]*d[\s.-]*e[ck]?\b(?![\w-])", "IDE"), (r"\b(?:a[iy]|ai)[\s-]*di[\s-]*i\b", "IDE"), (r"\bi\s*d[eê]\s*[eé]\b", "IDE"),
    (r"\b(?:v[eê]?|vis+e?|vi[sz])[\s-]*(?:esse?|s|ese)?[\s-]*c[oó]de\b", "VS Code"),
    (r"\bcloud(?=\s+(?:code|c[oó]de)\b)", "Claude"), (r"\bc[oó]de?(?:x|cs|cks|quis)\b|\bcodecs\b", "Codex"),
    (r"\bch[aá]t[\s-]*(?:g[\s.-]*p[\s.-]*t|gep[eê]t[eê]|gpt)\b|\bch[aá] (?:g[\s.-]*p[\s.-]*t|gpt)\b", "ChatGPT"), (r"\bg[eê]m[ei]n[aá]i\b|\bg[eê]mini\b", "Gemini"),
    (r"\bgit[\s-]*(?:hub|r[uú]b|rabi)\b|\bguit[\s-]*(?:hub|rab[ei]?)\b", "GitHub"), (r"\bwhat'?s?[\s-]*(?:up|ap+)\b|\buats?[\s-]*ap+\b|\b[uw]atis[aá]p[ei]?\b", "WhatsApp"),
    (r"\b(?:sketch|esquete|sket|esquetch)[\s-]*(?:up|ap|[aá]pe?)\b", "SketchUp"), (r"\bauto[\s-]*(?:cad|c[aá]di|quede)\b", "AutoCAD"), (r"\bsupa[\s-]*(?:base|beise)\b", "Supabase"), (r"\b(?:n|ene)[\s-]*(?:8|oito)[\s-]*(?:n|ene)\b", "n8n"),
    (r"\bopen[\s-]+(?:bot|b[oó]te?)\b", "OpenBot"), (r"\bnot[ei][\s-]*book[\s-]*l[\s.-]*m\b", "NotebookLM"), (r"\bpower[\s-]*sh[eé]ll?\b", "PowerShell"),
    (r"\b(des)?mult(ou|a|ar|ei|e)\b(?=\s+(?:ele|ela|isso|o (?:v[íi]deo|som|[áa]udio|microfone)|a (?:m[úu]sica|aba))\b)", lambda m: f"{m[1] or ''}mut{m[2]}"))]
# «Cloud» é quase sempre o Claude: menos quando é mesmo a nuvem de alguém
NUVEM = re.compile(r"\b(?<!google )(?<!oracle )(?<!sound )(?<!i)(?<!da )cloud\b(?!flare|\s+(?:storage|run|sql|functions|computing|console|platform))", _I)
# «ideia» só vira IDE quando a frase mexe com ela como se mexe num programa. «Tive uma ideia», «anota essa ideia», «a ideia de layout» ficam como estão
MEXE = r"(?:abr[aeio]\w*|entr[aeio]\w*|fech[ae]\w*|fecho\w*|vai|v[áa]|vamos|volt[ae]\w*|verifi[cq]\w*|minimiz\w+|maximiz\w+|clic\w+|cliqu\w+|mostr[ae]\w*|traz\w*|traga|acess\w+|us[ao]|usar|roda\w*|olh[ae]\w*|reinici\w+|confer\w+)"
ARTIGO = r"(?:(?:l[áa]|a[íi]|ali|de novo|pra|para|em|com|n[ao]|d[ao]|o|a|as|minhas?|meu|sua|ess[ae]s?|est[ae]s?|aquel[ae]|outr[ao]s?|janelas?|tela|aba|conversa|do lado)\s+){0,5}"
IDEIA = [re.compile(p, _I) for p in (
    rf"(\b{MEXE}\s+{ARTIGO})ideias?\b(?!\s+(?:de|do|da|para|pra|que|sobre|com|boa|genial|do projeto)\b)",
    r"(\b(?:n[ao]|dentro d[ao]|janela d[ao]|tela d[ao]|abas? d[ao])\s+(?:minha\s+|outra\s+)?)ideia\b(?!\s+(?:de|do|da|para|pra|que|sobre)\b)",
    r"(\b(?:uma|a|minha|outra|essa|duas)\s+(?:outra\s+)?)ideias?\b(?=\s+(?:(?:que\s+)?(?:j[áa]\s+)?(?:est[áa]|t[áa]|estava|tava)\s+abert|j[áa]\s+abert|abert|do (?:antigravity|cursor|vs ?code|c[óo]digo)))")]
# outras que o transcritor põe no lugar: só no feminino, que «o ID» é outra coisa
IDEIA += [re.compile(p, _I) for p in (r"(\b(?:n?a|d?a|pela|minha|essa|outra)\s+(?:minha\s+|outra\s+)?)ID\b(?!\s*\d|\w)", rf"(\b{MEXE}\s+{ARTIGO}minha\s+)ilha\b")]
SO_ISSO = re.compile(r"\W*(?:a |o |minha |na minha )?ideia\W*", _I)


def _som(t):
    """Como a palavra soa em português, para comparar com um nome em inglês escrito de ouvido."""
    t = re.sub(r"[^a-z0-9]", "", liso(t))
    for a, b in ((r"ph", "f"), (r"th", "t"), (r"ck|qu|k|c(?![eih])", "k"), (r"c(?=[ei])|z|ss", "s"), (r"sh|ch|x", "x"), (r"w", "u"), (r"m(?=$)", "n"), (r"y|e(?=$)|ee|ea", "i"), (r"h", ""), (r"(.)\1+", r"\1")):
        t = re.sub(a, b, t)
    return t


COMUNS = set("para pela pelo como esse essa este esta isso aqui agora depois antes tela janela pagina programa arquivo pasta texto video musica email mensagem conversa outro outra minha minhas meus nosso aberto aberta fecha fechar abre abrir entra entrar volta voltar clica clicar procura busca mostra coloca escreve manda responde pausa verifica "
             "computador celular notas bloco calculadora terminal camera fotos mapas relogio tempo loja jogos paint word excel outlook teams ajuda inicio configuracoes ferramentas painel controle windows microsoft google chrome edge navegador sistema".split())


def nomes_bons(programas):
    """Dos programas instalados, os nomes que valem a pena reconhecer de ouvido: próprios, compridos, e que não sejam palavra de todo dia."""
    r = {}
    for n in programas:
        p = [x for x in liso(n).split() if len(x) > 2]
        for c in (n, *(x for x in p if len(x) >= 6)):
            c = " ".join(liso(c).split())
            if 6 <= len(c.replace(" ", "")) <= 24 and not set(c.split()) & COMUNS and re.fullmatch(r"[a-z][a-z0-9 ]+", c):
                r.setdefault(_som(c), c)
    return r


def _de_ouvido(t, nomes):
    """«abre o lumiom» → «abre o Lumion»: pedaço de uma a três palavras que soa quase igual ao nome de um programa daqui. Só depois de um verbo de abrir, entrar, fechar: fora disso, é conversa."""
    if not nomes or not (m := re.match(rf"(\W*(?:rasante\W+|por favor\W+|agora\W+)*{MEXE}\s+{ARTIGO})(.+)", t, _I | re.S)):
        return t
    resto = re.match(r"([\w-]+(?:\s+[\w-]+){0,2})", m[2])
    if not resto:
        return t
    p = resto[1].split()
    for n in range(len(p), 0, -1):
        dito = " ".join(p[:n]); s = _som(dito)
        if nomes.get(s) == " ".join(liso(dito).split()):       # já está certo
            return t
        if len(s) < 5 or set(liso(dito).split()) & COMUNS:
            continue
        nota, certo = (1, nomes[s]) if s in nomes else max((SequenceMatcher(None, s, k).ratio(), c) for k, c in nomes.items())
        if nota >= .84:
            return m[1] + certo.title() + m[2][re.match(r"\s*".join(map(re.escape, p[:n])), m[2]).end():]
    return t


def certo(texto, nomes=None, dela=()):
    """A frase com as palavras no lugar. `nomes` = `nomes_bons(programas)`; `dela` = [(ouvido, certo)] do que ela ensinou, que vale por cima de tudo."""
    t = str(texto or "")
    if not t.strip():
        return t
    for ouvido, vale in dela:
        if ouvido.strip() and liso(ouvido) != "ideia":        # «ideia» tem as regras de baixo: trocada em tudo, «tive uma ideia» sairia errado
            t = re.sub(rf"(?<!\w){re.escape(ouvido.strip())}(?!\w)", lambda m: vale, t, flags=_I)
    for rx, c in SEMPRE:
        t = rx.sub(c, t)
    t = re.sub(r"\b(Antigravity)[\s,-]+(?:[ei]\s*d\s*[ei]?|id[eé]ia|idea|id|aid[ei])\b(?=\W|$)", r"\1 IDE", NUVEM.sub("Claude", t), flags=_I)
    if SO_ISSO.fullmatch(t):
        return re.sub(r"ideia", "IDE", t, flags=_I)
    for rx in IDEIA:
        t = rx.sub(lambda m: m[1] + "IDE", t)
    if "IDE" in t:                                             # já se sabe que a conversa é sobre ela: «não precisa abrir essa IDE, já tem uma ideia aberta»
        t = re.sub(r"\b(uma|outra|essa|minha|a)(\s+)ideia\b(?!\s+(?:de|do|da|para|que|sobre)\b)", r"\1\2IDE", t, flags=_I)
    return re.sub(r"\bAntigravity(?:\s+(?:Antigravity))+\b", "Antigravity", _de_ouvido(t, nomes))


_E, _P = r"[\s,.:;!«»\"“”']+", r"[«\"“']?([\w][\w .+-]{0,30}?)[»\"”']?"
ENSINO = [re.compile(p, _I) for p in (
    rf"(?:rasante{_E})?quando eu (?:falo|falar|digo|disser|falei|disse)(?: a palavra)?{_E}{_P}{_E}(?:[eé]|quero dizer|quer dizer|significa|voc[eê] (?:entende|escreve)|entenda|entende|escreve|escreva)(?: a| o)?{_E}{_P}\W*",
    rf"(?:rasante{_E})?(?:n[aã]o [eé]|eu n[aã]o (?:falei|disse)){_E}{_P}{_E}(?:[eé]|eu (?:falei|disse)){_E}{_P}\W*")]


def ensinou(fala):
    """«Quando eu falo ideia, é IDE», «não é Cloud, é Claude» → (ouvido, certo), ou None. Uma ou duas palavras de cada lado: «não é isso, é o outro botão» é conversa."""
    for rx in ENSINO:
        if m := rx.fullmatch(" ".join(str(fala or "").split())):
            a, b = (re.sub(r"^(?:a|o|as|os|uma?) ", "", x.strip(" .,"), flags=_I) for x in m.groups()); fracas = set("isso esse essa este esta aquele aquela aqui ali la ele ela outro outra assim agora hoje sim nao a o um uma isto aquilo botao janela tela pagina aba site programa primeiro segundo".split())
            if a and b and len(a.split()) <= 3 and len(b.split()) <= 3 and len(a) > 2 and liso(a) != liso(b) and not set(liso(a).split()) & fracas and not set(liso(b).split()) & fracas:
                return a, b
    return None
