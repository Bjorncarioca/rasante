"""As tarefas compridas que têm nome: «bom dia», a ronda dos painéis, comparar preços. O nome vira um roteiro para a IA; os números são do programa: só vale o que estava escrito numa tela, e conta quem faz é ele."""
import re, time
from pathlib import Path
from .caderno import _gravar, _ler
from .travas import liso, nome as curto

BOM_DIA = """Monte o resumo do dia dela, SÓ LENDO: não abra conversa nem e-mail (abrir marca como lido), não responda, não apague nada. O «Texto da página» traz a lista inteira que está à vista: use-o.
1) «abrir Agenda»: os compromissos de hoje, com a hora. 2) «abrir WhatsApp»: na lista, as conversas não lidas: quem é e do que se trata, pelo trecho à vista; role uma tela ou duas. 3) «abrir Instagram» e toque nas mensagens diretas: quem escreveu e o que quer. 4) «abrir Gmail»: os não lidos que pedem algo a ela; de propaganda e aviso automático, só a quantidade.
Depois de cada aplicativo, «lembrar» com TUDO o que já achou (a nota nova substitui a velha) e o que falta. Não tem o aplicativo, ou ele pede para entrar? Pule e diga no fim.
No fim, «escrever», nesta ordem: «Precisa de você» (quem espera, o que pergunta, o prazo se estiver escrito), «Agenda», «Só para saber». Uma linha por assunto, sempre com o nome da pessoa, no máximo 14 linhas. Nada que você não leu. Depois, «pronto»."""

RONDA = """Faça a ronda dos painéis, SÓ LENDO. Os lugares, nesta ordem:
{lugares}
Em cada um: espere carregar, leia os números do dia (receita, gasto, lucro ou retorno, e o que o painel destacar), de hoje e de ontem quando houver, role para ver o resto, e veja a hora do dado.
Cada número importante vira uma linha «numero LUGAR | nome do número | valor», com o valor como está na tela. O programa confere, guarda e responde com a comparação com a ronda anterior: use as contas dele, nunca faça conta você.
Painel pediu para entrar, não abriu ou está sem dado? Diga isso daquele lugar e siga para o próximo.
No fim, «escrever» o texto pronto para o grupo: uma linha de título com a data, um parágrafo curto por lugar (os números de hoje, o que subiu e o que caiu em relação à ronda anterior) e «Atenção:» com o que pede alguém olhar, se houver. Depois, «perguntar» em qual grupo colocar{grupos}. Só com a resposta dela abra o WhatsApp e escreva lá."""

PRECO = """Compare preços SEM COMPRAR: pare antes de «Comprar», «Finalizar», «Fazer pedido», «Confirmar» ou «Solicitar». Isso só se ela mandar depois de ver o resultado.
Vá a cada aplicativo instalado que serve, ou aos que ela citou (produto: Mercado Livre, Amazon, Magalu, Shopee, Casas Bahia; corrida: Uber, 99, inDrive; comida: iFood, Rappi, 99Food). Com dois ou mais instalados, fique neles: site de loja, pelo navegador, só quando houver menos de dois ou ela pedir. Pesquise a mesma coisa em todos.
Em cada um, o preço final: «numero LOJA | total | 369,00 + 19,90», somando frete ou taxa de entrega (o programa faz a conta e responde com o total). Veja também o prazo.
Modelo, tamanho ou versão diferente não é o mesmo produto: diga.
No fim, «escrever»: uma linha por lugar, do mais barato ao mais caro já com frete, com o prazo, e em uma frase qual compensa e por quê. Depois, «pronto»."""

NOTA = """Leve o documento (nota fiscal, recibo, comprovante ou boleto) da conversa em que ele chegou para o grupo da obra, no WhatsApp:
1) Ache a conversa de quem mandou (a busca do aplicativo aceita o nome; ela não disse quem? procure o mais recente na lista). 2) Dentro dela, role até o arquivo ou a foto. Confira que é o certo: fornecedor, número ou valor que ela citou. Na dúvida entre dois, «perguntar». 3) «duplo» (tocar e segurar) em cima dele até ficar marcado, e toque em encaminhar. Não digite o conteúdo da nota nem mande foto da tela: é o próprio arquivo que vai. 4) Escolha o grupo pelo nome exato, confira, e envie. 5) No grupo, confira que o arquivo apareceu.
{grupos}No fim, «pronto» com o que foi e para qual grupo."""

REFERENCIA = """Junte referências para um projeto, guardando cada uma na pasta dele, sem publicar nada:
- Instagram: no post, segure («duplo») ou toque no marcador «Salvar» até aparecerem as coleções, e escolha a do projeto. Não existe? «Nova coleção» com o nome do projeto.
- Pinterest: abra o pin, «Salvar», e escolha a pasta do projeto. Não existe? Crie com o nome do projeto, marcada como secreta se houver a opção.
Ela não disse onde? Pinterest primeiro, depois Instagram. Não disse quantas? Seis boas. Pesquise com palavras do que ela quer (ambiente, estilo, material), olhe a FOTO antes de salvar, e só guarde a que combina com o pedido; propaganda não.
{projetos}A cada uma salva, «lembrar» com o que é e quantas faltam. No fim, «escrever» uma linha por referência (o que tem de bom para este projeto, e de que perfil é) e o nome da pasta. Depois, «pronto»."""

ASSISTENTE = """Leve este pedido dela ao {nome}, o assistente dela no computador: «abrir {endereco}», toque no campo de escrever, «digitar» o pedido com as palavras dela (sem «pede para o {nome}»), e toque em enviar. Ela já mandou enviar.
Depois espere a resposta aparecer («esperar», e olhe de novo, por até um minuto e meio) e «escrever» o que ele respondeu, sem mudar números nem nomes. Ele perguntou algo? «perguntar» a ela, e leve a resposta para lá. Pediu para entrar na conta? Diga isso a ela."""

LOJAS = ("mercadolivre.com.br", "amazon.com.br", "magazineluiza.com.br", "magazinevoce.com.br", "shopee.com.br", "casasbahia.com.br", "americanas.com.br", "kabum.com.br", "leroymerlin.com.br", "madeiramadeira.com.br", "buscape.com.br", "zoom.com.br", "ifood.com.br", "rappi.com.br")      # para comparar preço, pode abrir sem perguntar

_PEDE = r"(?:(?:rasante|por favor|me|agora|ei|oi) )*(?:(?:faz|faca|fazer|da|me da|roda|rodar|comeca|quero|manda|mostra|conta|ve|abre) )?(?:me )?(?:a |o |um |uma |meu |minha )*"
DIA = re.compile(_PEDE + r"(?:bom dia|resumo (?:do (?:meu )?dia|da manha|geral|de tudo))|(?:rasante )?(?:o que (?:e que )?(?:eu )?(?:tenho (?:para|pra) hoje|perdi|precisa de mim)|me (?:atualiza|situa)|quem (?:esta|ta) (?:me )?esperando (?:resposta|por mim))(?: hoje)?")
RONDAS = re.compile(_PEDE + r"ronda(?: (?:das? operac(?:ao|oes)|dos? paine(?:l|is)|geral|de hoje))?|(?:rasante )?como (?:estao|tao|andam) as operacoes(?: hoje)?")
NOTAS = re.compile(r"\b(?:nota(?: fiscal)?|notas(?: fiscais)?|nf|recibos?|comprovantes?|boletos?)\b.*\b(?:grupo|obra)\b|\b(?:grupo|obra)\b.*\b(?:nota(?: fiscal)?|notas fiscais|nf|recibo|comprovante|boleto)\b")
LEVA = re.compile(r"\b(?:mand|encaminh|envi|pass|lev|jog|coloc|poe|bot)\w*\b")
REFERENCIAS = re.compile(r"\b(?:salv|guard|junt|separ|procur|busc|acha|pega|pesquis|coloc|encontr)\w*\b.*\b(?:referencias?|inspiracao|inspiracoes|ideias)\b|\b(?:referencias?|inspiracao|inspiracoes) (?:para|pra|do|da|de)\b.*\b(?:projeto|cozinha|sala|quarto|banheiro|varanda|fachada|closet|lavabo|escritorio|p\d{1,3})\b")
PRECOS = re.compile(r"\bcompar\w+\b.*\b(?:precos?|valor(?:es)?|quanto|uber|99|ifood|lojas?|corrida|frete)\b|\b(?:onde|qual|quem)\b.*\bmais (?:barat[oa]|em conta)\b|\bmenor preco\b|\bquanto\b.*\b(?:uber|99)\b.*\b(?:uber|99)\b")


def achar(fala, dele=None):
    """{nome, pedido, texto, lembra, enderecos} do roteiro que esta fala pede, ou None. `dele`: o que é desta pessoa (os painéis e os grupos), guardado no servidor, fora do código."""
    f = " ".join(re.findall(r"[a-z0-9]+", liso(fala))); dele = dele or {}
    if DIA.fullmatch(f):
        return {"nome": "bom dia", "pedido": "resumo do meu dia", "texto": BOM_DIA, "lembra": False, "enderecos": []}
    if RONDAS.fullmatch(f):
        l = [x for x in dele.get("ronda") or [] if isinstance(x, dict) and str(x.get("endereco", "")).startswith("https://") or str(x.get("endereco", "")).startswith("http://127.0.0.1")]
        if not l:
            return None
        g = [f"«{x['grupo']}» para {x['nome']}" for x in l if x.get("grupo")]
        return {"nome": "ronda", "pedido": "ronda das operações", "lembra": True, "enderecos": [x["endereco"] for x in l],
                "texto": RONDA.format(lugares="\n".join(f"- {curto(x['nome'])}: «abrir {x['endereco']}»" + (f" ({curto(x['como'], 300)})" if x.get("como") else "") for x in l), grupos=f" (os de costume: {'; '.join(g)})" if g else "")}
    a = dele.get("assistente") or {}
    if a.get("nome") and str(a.get("endereco", "")).startswith(("https://", "http://127.0.0.1")) and (x := re.search(rf"\b(?:ped[ei]|pec[ao]|fala|fale|diz|diga|mand[ae]|pergunt[ae]|ve|veja|avis[ae])\w*\b(?: isso| isto)? (?:para|pra|pro|com|ao|o|a)(?: o| a)? {re.escape(liso(a['nome']))}\b", f)):
        return {"nome": a["nome"], "pedido": str(fala), "texto": ASSISTENTE.format(nome=curto(a["nome"], 30), endereco=a["endereco"]), "lembra": False, "enderecos": [a["endereco"]]}
    lista = lambda k: [x for x in dele.get(k) or [] if x]
    if NOTAS.search(f) and LEVA.search(f) and "?" not in str(fala):
        o = [f"obra {curto(x['nome'])}: grupo «{curto(x['grupo'])}»" for x in lista("obras") if isinstance(x, dict) and x.get("grupo")]
        return {"nome": "nota da obra", "pedido": str(fala), "texto": NOTA.format(grupos=f"Os grupos das obras: {'; '.join(o)}." + (" Há uma obra só: é este." if len(o) == 1 else " Ela não disse qual obra? «perguntar».") + "\n" if o else ""), "lembra": False, "enderecos": []}
    if REFERENCIAS.search(f):
        return {"nome": "referências", "pedido": str(fala), "texto": REFERENCIA.format(projetos=f"Os projetos em andamento, para acertar o nome da pasta: {', '.join(curto(x) for x in lista('projetos')[:40])}.\n" if lista("projetos") else ""), "lembra": False, "enderecos": []}
    if PRECOS.search(f):
        return {"nome": "preços", "pedido": str(fala), "texto": PRECO, "lembra": False, "enderecos": [], "dominios": LOJAS}
    return None


# ── números ──
LIVRES = {"100", "1000", "2025", "2026", "2027", "2028"}


def _digitos(t):
    t = re.sub(r"[.,]00$", "", t); return re.sub(r"\D", "", t).lstrip("0")


MIL = re.compile(r"(\d+(?:[.,]\d+)?) ?mil\b")


def numeros(texto):
    """Os números que dá para conferir num texto: os de três algarismos ou mais, sem os centavos zerados. «14,5 mil» conta como 14500 também."""
    t = str(texto or ""); s = {_digitos(x) for x in re.findall(r"\d[\d.,:/hH]*\d|\d", t)} | {_milhar(a) for a in MIL.findall(t)}
    return {x for x in s if len(x) >= 3}


def _milhar(a):
    return str(round(float(a.replace(".", "").replace(",", ".")) * 1000))


# por extenso, só o que vira preço ou prazo numa frase; «um» fica de fora («um dia eu te conto»)
EXTENSO = {p: i for i, p in enumerate("zero um dois tres quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove vinte".split())} | {"duas": 2, "catorze": 14, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100, "cento": 100, "duzentos": 200, "trezentos": 300, "quatrocentos": 400, "quinhentos": 500, "seiscentos": 600, "setecentos": 700, "oitocentos": 800, "novecentos": 900}
EXTENSO = {k: v for k, v in EXTENSO.items() if v > 1}
_UNIDADE = r"(?:reais|mil|dias?|horas?|semanas?|mes(?:es)?|anos?|minutos?|por cento|parcelas?|vezes)"
PEQUENO = re.compile(r"r\$ ?(\d{1,2})(?![\d.,]*\d)|(?<![\d.,])(\d{1,2}) ?(?:" + _UNIDADE[3:-1] + r"|%|x\b)")
PALAVRA = re.compile(r"\b(" + "|".join(sorted(EXTENSO, key=len, reverse=True)) + r")(?: e \w+)?(?: mil)? (?=" + _UNIDADE + r"\b)|\b(" + "|".join(sorted(EXTENSO, key=len, reverse=True)) + r") mil\b")


def conhecidos(texto):
    """Tudo o que um texto dá por sabido: os números grandes e os pequenos, em algarismo ou por extenso."""
    t = liso(texto); return numeros(texto) | {x.lstrip("0") or "0" for x in re.findall(r"(?<![\d.,])\d{1,2}(?![\d.,]*\d)", t)} | {str(EXTENSO[p]) for p in re.findall(r"[a-z]+", t) if p in EXTENSO}


def sem_fonte(texto, sabe, rigor=False):
    """Os números do texto que não estão entre os que se sabe. «12 mil» passa se alguém escreveu «12 ou 14 mil». Preço pequeno se confere sempre; `rigor` (o que vai para outra pessoa): também prazo, parcela e número por extenso."""
    t = str(texto or ""); fora = {a for a in MIL.findall(t) if not {_milhar(a), _digitos(a)} & sabe}; fora |= numeros(MIL.sub(" ", t)) - sabe; l = liso(t)
    for reais, unidade in PEQUENO.findall(l):
        if (n := reais or rigor and unidade) and n.lstrip("0") not in sabe | {"", "1"}:
            fora.add(n)
    if rigor:
        fora |= {p for x in PALAVRA.findall(l) for p in x if p and str(EXTENSO[p]) not in sabe and str(EXTENSO[p] * 1000) not in sabe}
    return sorted(fora - datas()) if fora else []


def datas():
    """As datas de perto de hoje, escritas de todo jeito: ninguém as inventa."""
    s = set()
    for d in range(-8, 9):
        x = time.localtime(time.time() + 86400 * d); s |= {_digitos(time.strftime(f, x)) for f in ("%d%m", "%d%m%Y", "%d%m%y", "%Y%m%d")}
    return s


def valor(texto):
    """«R$ 1.234,56», «369,00 + 19,90» → (a conta, [as parcelas como estavam]); None se não é número."""
    _n = r"\s*(?:R\$|US\$|\$|€)?\s*(\d[\d.,]*\d|\d)"; m = re.search(r"([+-]?)" + _n + r"((?:\s*[+-]" + _n + r"(?![:/hH\d]))*)", str(texto).replace("−", "-")); v = 0.0      # o primeiro número, e os que vêm somados a ele: «R$ 3.412,80 até 13:20» é um só
    p = [(m[1], m[2]), *re.findall(r"([+-])" + _n, m[3])] if m else []
    for sinal, n in p:
        x = re.sub(r"[.,](?=\d{3}(?:\D|$))", "", n).replace(",", "."); v += (-1 if sinal == "-" else 1) * float(x) if x.count(".") <= 1 else 0
    return (round(v, 2), [n for _, n in p]) if p else None


def escrito(v):
    """1234.5 → «1.234,50»."""
    return f"{v:,.2f}".replace(",", "x").replace(".", ",").replace("x", ".").removesuffix(",00")


class Tabela:
    """Os números de uma tarefa, e os da última vez."""

    def __init__(self, arquivo=None, nome=""):
        self.arquivo, self.nome, self.agora, self.contas = Path(arquivo) if arquivo else None, nome, {}, set(); hoje = time.strftime("%Y-%m-%d")
        l = (_ler(self.arquivo).get(nome) or []) if self.arquivo else []; outros = [x for x in l if x.get("quando") and not x["quando"].startswith(hoje)]; minuto = lambda h: int(h[-5:-3]) * 60 + int(h[-2:]); agora = minuto(time.strftime("%H:%M"))
        self.antes = min((x for x in outros if x["quando"][:10] == outros[-1]["quando"][:10]), key=lambda x: abs(minuto(x["quando"]) - agora)) if outros else l[-1] if l else None      # a do último dia, na hora mais parecida com a de agora; não há? a última de hoje
        self.longe = bool(self.antes) and abs(minuto(self.antes["quando"]) - agora) > 90

    def anotar(self, lugar, qual, v, parcelas):
        """Guarda e devolve o que contar à IA, com a comparação já feita."""
        self.agora.setdefault(lugar, {})[qual] = v; diz = f"anotei {lugar}, {qual}: {escrito(v)}" + (" (soma feita)" if len(parcelas) > 1 else ""); self.contas.add(_digitos(escrito(v)))
        a = ((self.antes or {}).get("numeros", {}).get(lugar) or {}).get(qual)
        if a is not None:
            d = v - a; p = f" ({abs(d) / abs(a) * 100:.1f}%)".replace(".", ",") if a else ""; diz += f"; na ronda de {self.quando()} era {escrito(a)}: " + ("igual" if not d else f"{'subiu' if d > 0 else 'caiu'} {escrito(abs(d))}{p}"); self.contas |= numeros(diz)
            if self.longe and "hoje" in qual:
                diz += ". Era outra hora do dia: diga as duas horas ao comparar"
        return diz

    def quando(self):
        return time.strftime("%d/%m às %Hh%M", time.strptime(self.antes["quando"], "%Y-%m-%d %H:%M")) if self.antes else ""

    def guardar(self, texto):
        if self.arquivo and self.agora:
            d = _ler(self.arquivo); d[self.nome] = [*(d.get(self.nome) or []), {"quando": time.strftime("%Y-%m-%d %H:%M"), "numeros": self.agora, "texto": str(texto)[:3000]}][-60:]; _gravar(self.arquivo, d)
