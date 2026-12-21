"""Agir enquanto ela fala. «Abre os pedidos, depois abre o da Bia e mostra a nota»: assim que ela começa a segunda ordem, a primeira já pode ser feita. Esperar a frase inteira custava cinco segundos
numa frase de cinco segundos (medido contra o Skydive em 20/12/2026: ele clicava 1 a 2,4 s depois de ela COMEÇAR a falar).
Só segue antes da hora o que se desfaz com um «volta»: abrir, entrar, clicar, procurar. Enviar, pagar, apagar, texto ditado, condição («se», «quando») e correção («não, o outro») esperam ela acabar."""
import re
from .travas import A_TOA, DITA, DITA_A, MANDA, SENSIVEIS, liso

# só sai antes da hora o que COMEÇA com um destes: mostra ou muda de lugar. O resto («faz um pix…», «liga para a Ana», «lembra que eu prefiro…», «o João chegou em casa») espera a frase inteira: uma lista do que é proibido sempre esquece alguma coisa
SOLTA = re.compile(r"(?:abr(?:e|a|ir)|acess(?:a|e|ar)|entr(?:a|e|ar)|vai|va|vamos|clic(?:a|ar)|clique|apert(?:a|e|ar)|toca|toque|tocar|mostr(?:a|e|ar)|ve|ver|veja|procur(?:a|e|ar)|pesquis(?:a|e|ar)|busca|busque|buscar|ach(?:a|e|ar)|encontr(?:a|e|ar)|volt(?:a|e|ar)|sob(?:e|a)|desc(?:e|a)|rol(?:a|e|ar)|open|go|click|show|find|search|scroll)\b")
ENFEITE = set("rasante por favor agora entao ai oi ola ok okay ta bom beleza certo isso pronto legal show muito bem tudo olha so la e depois me pode voce vc eu quero queria que".split())      # «Rasante, abre…», «tá bom, abre…»: é uma ordem só, e não a ordem «tá bom»
NOME = set("conta marca compra troca volta baixa copia cola liga toca muda bota".split())      # também são nomes: «receita e conta corrente», «corta e cola do João»
DE_VERBO = set("o a os as um uma no na nos nas em para pra pro ao me tudo isso esse essa este esta ele ela ate".split())
# a ordem que não tem volta, ou que carrega um texto dela: dali em diante, tudo espera
SEGURA = re.compile(r"\b(?:aprov\w*|autoriz\w*|aceit\w*|finaliz\w*|conclu\w*|estorn\w*|contrat(?:a|e|ar)\b|fech(?:a|e|ar)\b|agend(?:e|ar)\b|reserv(?:e|ar)\b|segu(?:e|ir)\b|curt(?:e|a|ir)\b|inscrev\w*|pergunt\w*|ped(?:e|ir)\b|peca\b|combin\w*|lembr\w*|convid\w*|agradec\w*|inform(?:a|e|ar)\b|envi\w*|mand\w*|apag\w*|exclu\w*|delet\w*|remov\w*|tir[ae]\w*|limp\w*|pag(?:a|ue|ar|o)\b|compr\w*|public\w*|post(?:a|e|ar)\b|cancel\w*|confirm\w*|transfer\w*|assin\w*|bloque\w*|desinstal\w*|formata\w*|desativ\w*|deslig\w*|sai(?:r)?\b|encerr\w*"
                    r"|escrev\w*|digit\w*|respond\w*|anot\w*|coment\w*|fala(?:r)? (?:para|pra|com|que)|diz(?:er)? (?:para|pra|que)|diga|avis[ae]\w*|cri(?:a|e|ar)\b|ger(?:a|e|ar)\b|preench\w*|cadastr\w*|coloc\w*|troc\w*|mud(?:a|e|ar)\b|alter\w*|renome\w*|salv\w*|grav\w*)")
ESPERA = re.compile(r"\b(?:nao|nunca|mas|sem|apos|depois (?:de|que)|if|when|not|wait|sorry|actually|se|caso|quando|enquanto|antes|ate que|assim que|toda vez|sempre|amanha|mais tarde|daqui a|as \d|alias|quer dizer|ou melhor|desculpa|minto|errei|espera|calma)\b")
BUSCA = re.compile(r"(?:pesquis|procur|busc|toc|ach|encontr)\w*"); ABRE = re.compile(r"(?:abr|acess|entr|vai|vamos)\w*")
LIGA = re.compile(r"^[\W_]*(?:(?:e|depois|a[ií]|ent[aã]o|and|then)\b[\W_]*)+", re.I)
MIUDAS = set("a o as os um uma de da do das dos no na nos nas em e ai me depois entao".split())
_pal = lambda t: re.findall(r"\w+", liso(t))
_limpa = lambda t: re.sub(rf"^(?:(?:{'|'.join(ENFEITE)})\b\W*)+", "", liso(t))
_sem_volta = lambda t: bool(SEGURA.search(t) or any(r.search(t) for par in SENSIVEIS for r in par))


def mira(texto):
    """A ordem que ela está dizendo agora, ainda sem fim, se é das que só mostram ou mudam de lugar: a ave já pode ir voando até o botão. Só voa; clicar espera a ordem acabar."""
    p = partes(texto); x = p[-1][2] if p else ""
    return x if len(_pal(x)) > 1 and SOLTA.match(_limpa(x)) and not _sem_volta(liso(x)) and not ESPERA.search(liso(texto)) else ""


class Emenda(str):
    """O que continua uma frase de que já se entregou uma parte: ela disse isto sem ver a tela nova, e não é resposta a pergunta nenhuma."""


class Preparo(Emenda):
    """O começo de uma ordem que ela ainda está ditando («cadastra um cliente novo», e os dados vêm vindo): só serve para deixar a tela pronta. A frase inteira chega depois, e é ela que vale."""


MONTA = re.compile(r"(?:cadastr(?:a|e|ar)|adicion(?:a|e|ar)|inclu(?:i|a|ir)|registr(?:a|e|ar)|preench(?:e|a|er)|lanc(?:a|e|ar)|cri(?:a|e|ar))\b")
OBRA = re.compile(r"\b(?:image\w*|fotos?|videos?|desenh\w*|figuras?|textos?|artes?|musicas?|poemas?|legendas?|piadas?|listas?|resumos?|roteiros?|posts?|carrosse(?:l|is)|banners?|logos?|slides?|frases?|nomes?|ideias?|rotinas?|comandos?|atalhos?|fluxos?)\b")      # «cria uma imagem de…», «cria uma lista de…»: quem cria é ele, não há formulário para abrir. «Cria a rotina reunião, abre…» é ela ensinando


LONGAS = DITA | set("anota anote fala fale diz diga avisa avise pergunta pergunte comenta comente publica publique posta poste coloca coloque poe ponha bota bote faz faca resume resuma agenda agende marca marque lembra lembre pede peca".split())


def e_ordem(texto):
    """Alguma ordem da frase leva um texto ou dados dela («manda para a Ana que…», «abre o WhatsApp e escreve…», «cadastra um cliente…»)? Só essas são compridas. «Abre o Gmail» com a televisão ligada não é: esperar o dobro atrasaria a ordem curta."""
    return any((p := _pal(_limpa(x))) and (p[0] in LONGAS or MONTA.match(p[0])) for *_, x in partes(texto))


CURTAS = set("faz faca resume resuma pede peca".split())      # «faz sete mais oito», «pede uma pizza»: levam texto, mas ninguém dita um parágrafo nelas
INFINITIVOS = set("mandar enviar escrever digitar responder anotar avisar perguntar comentar publicar postar".split())      # a transcrição parcial sai «Mandar pra Luana» antes de virar «Manda»
PURAS = DITA | INFINITIVOS | set("anota anote avisa avise pergunta pergunte comenta comente publica publique posta poste redige redija agenda agende lembra lembre lembrar".split())      # sempre levam um texto dela ou um recado: «me lembra amanhã às 8… de ligar pro contador» para para pensar antes do «de»
FICHA = re.compile(r"(?:cadastr|registr|preench|lanc)\w+")      # os dados vêm depois, um a um, seja de cliente, produto ou despesa
COMPOE = set("coloca coloque colocar poe ponha bota bote marca marque marcar".split())      # levam texto às vezes: «coloca a seguinte mensagem» sim, «coloca em tela cheia» não
CONTEUDO = re.compile(r":|\b(?:seguinte|lembretes?|listas?|notas?(?! fisca)|anotac\w+|mensage\w+|recados?|textos?|e-?mails?|eventos?|reunia\w*|reunio\w*|compromissos?|tarefas?|agenda|calendario|consultas?|horarios?|dizendo|escrevendo|falando|lembrando)\b|\b(?:um|uma|nov[oa]) (?:\w+ )?(?:clientes?|cadastros?|contatos?|pedidos?|lancamentos?)\b"
                      r"|\b(?:um|uma|o|a) (?:titulo|assunto|observac\w+|comentarios?|descricao)\b|^marc\w+ uma? (?!d[aeo]s?\b|opc|caix)|^\w+ (?:(?:ai|la) )?(?:no|na) (?:chat|grupo|conversa|assunto|comentarios?|legenda|titulo|descricao|corpo|campo)\b|^(?:coloca|coloque|poe|ponha|bota|bote)(?: ai)?$")
QUANDO = re.compile(r"\b(?:amanha|hoje|terca|sabado|domingo)\b|(?<!\ba )\b(?:segunda|quarta|quinta|sexta)\b|\bas \d|\bdia \d")      # «marca dentista quinta às 3»; «marca a segunda opção» não
ITENS = re.compile(rf"(?!marc)\w+ [^,]+, ?(?!(?:{'|'.join(ENFEITE)})\b)\w|(?:adicion|inclu)\w+ (?!(?:o|a|os|as|um|uma|uns|umas|ess[ae]s?|est[ae]s?|isto|isso|aquel\w+|aos?|n[oa]s?|em|pr[ao]|para|mais|outr[oa]s?|tudo|tod[oa]s?|el[ea]s?|meu|minha|nov[oa]s?)\b)\w")      # «coloca arroz, feijão», «adiciona leite»; «adiciona o João», «adiciona ao carrinho, por favor» não
RELATIVA = re.compile(r"\w+ (?:o|a|os|as|ess[ae]s?|aquel\w+) \w+ que\b")      # «coloca a música que eu gosto»: o «que» é da música. «Coloca no grupo que amanhã…» é o recado
ACABADA = re.compile(r"\bcomo (?:nao )?(?:lid|feit|conclu|pag|importante|favorit|spam|entregue|resolvid|pront)\w*$|\bem (?:negrito|italico|maiuscul\w+|ordem(?: \w+){0,3})$|\blista de (?:desejos|favoritos|reproducao)$")      # fala de um texto que já está na tela, e acabou: «marca a mensagem como lida»
CRIA_JA = re.compile(r"cri(?:a|e|ar) (?:(?:o|a|um|uma|outr[oa]|mais|nov[oa]) )*(?:aba|janela|guia|pasta|conta|atalho|grupo|perfil|arquivo|linha|coluna|pagina|slide|camada|(?:documento|planilha|apresentacao)(?= (?:nov|em branco)))(?: (?:nov[oa]|em branco|vazi[oa]|anonim[oa]|aqui|ai|agora|por favor|n[oa] (?:area de trabalho|desktop|navegador|chrome)))*")      # inteira assim; «cria uma pasta chamada…» e «cria uma imagem de…» ainda vão continuar
MANDA_LA = re.compile(r"(?:mand|envi)\w+ (?:\w+ ){0,5}(?:lixeira|lixo|impressora|imprimir)")      # «manda esse arquivo pra lixeira»: não é recado
FAZ = re.compile(r"(?:faz|faca|fazer) (?:o |a |um |uma )?(?:nov[oa] )?(?:lembrete|lista|nota(?! fiscal)|anotac|mensage|recado|e mail|email)")      # «faz uma lista de compras…»
OUVE = re.compile(r"\w+ (?:(?:com|para|pra|de|em|a) )?(?:qual|quais|quant\w+|quem|quando|onde|como|o que|que (?:horas?|dias?|data|mes|ano|musica|filme|site|lugar|cor|tipo|numero|serve))\b")      # «diz que horas são», «diz para onde vai»: quem fala é ele
SEGUIDA = re.compile(r"(?:[,;.]|\b(?:e|depois|ai|entao)\b)\s*(?:(?:me|ja|depois|ai)\s+)*(?:anot[ae]|avis[ae]|pergunt[ae]|coment[ae]|lembr[ae]|redige|redija|agend[ae](?=\s+\w))\b")      # «abre o bloco de notas e anota…»: estes não partem a frase em `partes`


FECHOU = re.compile(r"(?:(?:^|[.,;:!?]\s*)(?:e\s+)?(?:pronto|e isso(?: ai)?|so isso|por ai vai|terminei|acabei|fim|pode (?:escrever|colocar|mandar|enviar|anotar|salvar|digitar|por|botar)|obrigad[oa])(?:[\s,.;!?]+(?:entendeu|ta bom|ta|beleza|ok|certo|viu|tchau|ne))?|(?:^|[\s,])e (?:salva|salve|envia|envie|manda|mande|publica|publique|posta|poste|confirma|confirme)"
                    r"|(?:^|[.,;:!?]\s*)(?:(?:pode|ja|agora)\s+)?(?:envia|envie|enviar|manda|mande|mandar|publica|publique|publicar|posta|poste|postar)(?:\s+(?:ai|agora|ja|logo|isso|tudo|a mensagem|o e-?mail|pra (?:mim|ela|ele)))?)\W*$")      # sozinho, como frase: «…ficou pronto, te mando» é o recado, não o fim dele; «…cidade Belo Horizonte, e salva» é a última ordem. «Envia», «Manda aí», «… Envia.»: é o botão de enviar, que espera 0,28 s e não 2,2


def ditado(texto):
    """Ela está ditando um texto dela («cria um lembrete…», «anota aí…», «escreve no chat…»)? Entre um item e outro ela pensa, e o silêncio passa de um segundo e meio: a frase só fecha
    quando ela acaba de verdade. Fechar na primeira pausa partia o lembrete em seis ordens soltas (20/12/2026: «pão de queijo» virou texto, «abacaxi» virou Ctrl+A)."""
    return bool(SEGUIDA.search(liso(texto))) or any(_dita(x) for *_, x in partes(texto))


def _dita(x):
    """Esta parte da frase leva um texto dela, ou ainda vai levar? Errar para «sim» custa 2 s; errar para «não» parte o recado, e cada pedaço vira uma ordem."""
    p = _pal(_limpa(x)); v = {"falar": "fala", "dizer": "diz"}.get(p[0], p[0]) if p else ""; f = " ".join([v, *p[1:]]); t = _limpa(x).strip()
    if v in PURAS or FICHA.fullmatch(v):
        return not MANDA_LA.fullmatch(f)
    if v in ("fala", "fale", "diz", "diga"):                    # a alguém («fala pra Ana…»), ou as palavras dela («fala no grupo que…», «fala assim: …»). «Me diz para onde vai», «diz que horas são» e «fala o que está escrito»: quem fala é ele
        return "me" not in _pal(x)[:-len(p)] and not OUVE.match(f) and bool(DITA_A.match(f + " ") or re.search(r":|\bassim\b|(?<!\bo )\bque\b", t))
    if MONTA.match(v) and v.startswith("cri"):
        return not CRIA_JA.fullmatch(f)
    if v in COMPOE or MONTA.match(v):
        return not ACABADA.search(f) and bool(CONTEUDO.search(t) or ITENS.match(t) or re.search(r"\bque\b", t) and not RELATIVA.match(f) or v.startswith("marc") and QUANDO.search(f))
    return bool(FAZ.match(f))


def fechou(texto):
    """Ela disse que acabou de ditar («…e por aí vai», «pronto», «pode escrever»)? Então não precisa esperar o silêncio comprido."""
    return bool(FECHOU.search(liso(texto)))


def preparo(texto):
    """«Cadastra um cliente novo, nome João Silva, e-mail…» → «Cadastra um cliente novo», assim que ela começa a ditar os dados. '' se não é ditado de formulário."""
    m = re.match(r"[^,:;.]+", texto); x = m[0].strip() if m else ""
    return x if 2 <= len(_pal(x)) <= 8 and len(_pal(texto[m.end():])) >= 2 and MONTA.match(_limpa(x)) and not OBRA.search(liso(x)) and not ESPERA.search(liso(texto)) else ""


def _igual(a, b):
    """É a mesma ordem? Um «s» a mais não muda nada; «Bia» e «Lia», «15» e «50», sim: a transcrição final acertou, e o que se abriu antes era outro."""
    a, b = ([w for w in _pal(x) if w not in MIUDAS] for x in (a, b))
    return len(a) == len(b) and all(x.rstrip("s") == y.rstrip("s") or not i and x[:3] == y[:3] for i, (x, y) in enumerate(zip(a, b)))


def partes(texto):
    """A frase partida onde começa outra ordem: «abre os pedidos, depois abre o da Bia» são duas. Devolve [(onde começa, onde acaba, o texto)], com as palavras e a pontuação dela."""
    pal = [(m.start(), m.end(), liso(m[0]) if m[0].lower() != "é" else "é") for m in re.finditer(r"\w+", texto)]; cortes = [0] if pal else []
    for i in range(1, len(pal)):
        if pal[i][2] in MANDA and not (pal[i][2] in NOME and (i + 1 == len(pal) or pal[i + 1][2] not in DE_VERBO)):
            j = i
            while j > 0 and pal[j - 1][2] in ("e", "depois", "ai", "entao", "and", "then", "me"):
                j -= 1
            if j > cortes[-1] and (j < i or re.search(r"[,.;]", texto[pal[j - 1][1]:pal[j][0]])):      # só corta numa ligação ou numa vírgula: «quero abrir» e «botão salvar» não são duas ordens
                antes = [w for *_, w in pal[cortes[-1]:j]]
                if not (all(w in ENFEITE for w in antes) or A_TOA.fullmatch(" ".join(antes))):      # «vai lá e clica»: um passo só
                    cortes.append(j)
    return [(pal[c][0], f, LIGA.sub("", texto[pal[c][0]:f]).strip(" ,.;")) for c, f in zip(cortes, [pal[c - 1][1] for c in cortes[1:]] + [len(texto)])]


def adiantaveis(texto):
    """As ordens que ela já acabou de dizer nesta frase ainda aberta, na ordem, até a primeira que tem de esperar: [(quantas partes, a ordem)]. A última parte nunca entra: ela pode não ter acabado."""
    if re.match(r"\W*(?:se|quando|caso|antes|assim que)\b", liso(texto)):
        return []
    p, l, i = [x for *_, x in partes(texto)], [], 0
    while i < len(p) - 1:
        n = 2 if ABRE.match(_limpa(p[i])) and BUSCA.match(liso(p[i + 1])) else 1      # «abre o YouTube e procura gatos» é um endereço só: as duas vão juntas
        if i + n >= len(p) or ESPERA.search(liso(p[i + n])) or any(not SOLTA.match(_limpa(x)) or _sem_volta(liso(x)) or ESPERA.search(liso(x)) or len(_pal(x)) < 2 or ":" in x for x in p[i:i + n]):      # a próxima já diz «não, os clientes», «mas antes salva»? Também espera
            break
        i += n; l.append((i, " e ".join(p[i - n:i])))
    return l


class Oracoes:
    """O que desta frase já foi entregue. Um por ouvido; vale para uma frase de cada vez."""

    def __init__(self):
        self.nova()

    def nova(self):
        self.dadas, self.vistas, self.lidas, self.preparou = [], [], set(), ""

    def parcial(self, texto, pode=True):
        """O texto cresceu: as ordens novas que já podem ser feitas. Cada uma só sai quando a transcrição a repete igual, ou quando ela já disse mais duas palavras da próxima: a última palavra ainda muda."""
        if pode and not self.dadas and not self.preparou and (x := preparo(texto)):
            self.preparou = x; return [Preparo(x)]
        l = adiantaveis(texto) if pode else []; antes, self.vistas = self.vistas, [_pal(x) for _, x in l]; novas = []; lidas, p = set(self.lidas), partes(texto) if l else []; self.lidas.add(tuple(_pal(texto)))
        if self.dadas and self._ate(texto)[1] < self.dadas[-1][0]:
            return []
        seguinte = len(_pal(partes(texto)[-1][2])) if l else 0
        for i in range(len(self.dadas), len(l)):
            if not (i < len(antes) and antes[i] == self.vistas[i] or i < len(l) - 1 or seguinte > 2 or seguinte > 1 and tuple(_pal(texto[:p[l[i][0] - 1][1]])) in lidas):      # «Abre os pedidos.» já foi lido assim, inteiro, um instante atrás: é a segunda vez
                break
            self.dadas.append(l[i]); novas.append(Emenda(l[i][1]) if i else l[i][1])
        return novas

    def _ate(self, texto):
        """(as partes da frase, até qual delas é o que já se entregou)."""
        p, ini = partes(texto), 0
        for n, dita in self.dadas:
            if len(p) < n or not _igual(" ".join(x for *_, x in p[ini:n]), dita):
                break
            ini = n
        return p, ini

    def resto(self, texto):
        """O que falta entregar da frase, com as palavras e a pontuação dela. Se a transcrição final mudou uma ordem já entregue, vai dela em diante: abrir de novo não faz mal, e ficar no pedido da Bia quando ela disse Lia faz."""
        p, ini = self._ate(texto)
        return (Emenda(texto) if self.preparou else texto) if not self.dadas else Emenda(texto if not ini else LIGA.sub("", texto[p[ini][0]:]).strip() if ini < len(p) else "")
