"""O que o programa confere, sem depender da IA. Regra do Castro: o que ELE pede vale na hora; o que ele não pediu, o Rasante pergunta."""
import re, unicodedata


def liso(t):
    return "".join(c for c in unicodedata.normalize("NFKD", str(t or "")) if not unicodedata.combining(c)).lower()


# ── quantas coisas ela pediu ──
MANDA = set("""abre abra abrir entra entre entrar vai va ir acessa acesse clica clique clicar aperta aperte toca toque mostra mostre mostrar fala fale diz diga conta conte le leia confere confira verifica verifique salva salve salvar grava grave desativa desative ativa ative liga ligue desliga desligue
apaga apague exclui exclua remove remova tira tire preenche preencha cadastra cadastre escreve escreva digita digite procura procure busca busque pesquisa pesquise baixa baixe manda mande envia envie responde responda fecha feche copia copie cola cole seleciona selecione escolhe escolha marca marque
desmarca desmarque coloca coloque bota bote poe ponha troca troque muda mude cria crie faz faca exporta exporte imprime imprima compra compre adiciona adicione inclui inclua volta volte rola role arrasta arraste renomeia renomeie move mova filtra filtre ordena ordene resume resuma
open go click show tell read save delete remove turn fill write type search find download send reply close copy paste select choose check uncheck put change create make export print buy add scroll""".split())
ENTRE = re.compile(r"[,;.]|\b(?:e|depois|entao|ai|and|then)\b"); ANTES_DA_ORDEM = re.compile(r"^(?:(?:agora|ja|tambem|logo|so|por favor|pode|voce|rasante|me|nele|nela|la|please|also|now)\s+)+")
QUER_OUVIR = re.compile(r"\bme\s+(?:fala|fale|diz|diga|conta|conte|le|leia|informa|informe)\b|\b(?:fala|fale|diz|diga|le|leia)\s+(?:qual|quais|quanto|quanta|quantos|quantas|quem|quando|onde|se|pra mim|para mim)\b|\btell me\b")


DITA = set("escreve escreva escrever digita digite manda mande envia envie responde responda write type send reply".split())      # dali em diante é o texto dela, ou o recado para outra pessoa
DITA_A = re.compile(r"(?:fala|fale|diz|diga) (?:(?:para|pra) (?!mim\b)|pro |ao |com )")
CORRIGE = re.compile(r"(?:nao|quer dizer|alias|(?:ou )?melhor|na verdade|digo|no|sorry|actually)(?: (?:nao|pera|espera|errei))*")      # «clica em salvar, não, clica em cancelar»: vale a última
A_TOA = re.compile(r"(?:vai|va) (?:la|ali|ai)|faz o seguinte|(?:mostra|mostre|show)(?: (?:pra|para) (?:mim|eu ver)| me| ai| aqui| la| isso)*")      # «vai lá e clica», «abre e me mostra»: um passo só


def so_ordens(fala):
    """A frase em pedaços, até onde começa o que é para escrever ou mandar: em «manda pro João: me fala o valor e fecha a porta», o resto é com ele, não conosco."""
    saida = []
    for t in ENTRE.split(liso(fala).replace(":", " ")):
        t = " ".join(t.split()); p = ANTES_DA_ORDEM.sub("", t + " ").split()
        if p and (p[0] in DITA or DITA_A.match(" ".join(p))):
            return [*saida, p[0]]
        saida.append(t)
    return saida


def passos(fala):
    """Quantas coisas ela pediu na mesma frase: «abre os pedidos e mostra o da Bia» são duas. Conta só o que começa com uma ordem: «João, Maria e José» é um pedido só."""
    l = []
    for t in so_ordens(fala):
        p = ANTES_DA_ORDEM.sub("", t + " ").split()
        if CORRIGE.fullmatch(t):
            l = l[:-1]
        elif p and p[0] in MANDA and not A_TOA.fullmatch(" ".join(p)) and p not in l:
            l.append(p)
    return len(l)


def quer_ouvir(fala):
    """Ela pediu que se diga a resposta a ela?"""
    return bool(QUER_OUVIR.search(", ".join(so_ordens(fala))))


ENTRADA = re.compile(r"mail|u|\d+|maps|home|feed|app|web|inbox|login|index(?:\.\w+)?|pt|br|pt-br|en|en-us|(?:hl|authuser|tab|pli)=.*", re.I)


def vai_alem(url):
    """O endereço já é de uma pesquisa ou de uma seção, e não só a porta de entrada do site (o Gmail abre sempre em /mail/u/0/#inbox)?"""
    m = re.match(r"https?://[^/?#]+(.*)", str(url or ""), re.I); return bool(m) and any(p and not ENTRADA.fullmatch(p) for p in re.split(r"[/?#&]", m[1]))


def nome(t, n=60):
    """Texto que veio da tela (nome de botão, título de janela) numa linha só e curto: não pode parecer fala da pessoa quando vai para a IA."""
    return " ".join(str(t or "").replace("«", "'").replace("»", "'").split())[:n]


# botão sensível → o que a pessoa precisa ter MANDADO neste pedido para ele ser apertado sem pergunta (verbo em forma de ordem: «contrato» não é «contrata», «pagamentos» não é «paga»)
_APAGA = r"apag(?:a|ar|ue)|exclu(?:i|a|ir)|delet(?:a|ar|e)|remov(?:e|a|er)|esvazi(?:a|ar|e)|desinstal(?:a|ar|e)|limp(?:a|ar|e) (?:a |o |as |os |essa |esse )?(?:conversa|historico|tudo|dados|lista|lixeira)|(?:cancel|encerr)(?:a|ar|e) (?:a |minha |essa |esta )?(?:conta|assinatura|plano)|(?:joga|jogar|manda|mandar|move|mover|poe|coloca|bota|leva|clica|clique|aperta|aperte|toca) (?:\w+ ){0,5}(?:lixeira|lixo)"
DINHEIRO = re.compile(r"\b(?:pix|dinheiro|money|transferencias?|pagamentos?|payment|boleto|saque|withdraw|deposito|reembols\w*|estorn\w*|refund|valor|saldo|cartao|ted|doc|reais|fundos?|funds?|cripto\w*|crypto\w*|bitcoin|invest(?:ir|e|a|imento\w*)|sacar|depositar|resgat(?:ar|e|a)|parcela|fatura|card|amount|cvv|iban|brl|usd)\b|(?:r|us)?\$|€|£")
SENSIVEIS = [
    (re.compile(r"\b(apagar|excluir|deletar|delete|esvaziar|lixeira|trash|desinstalar|uninstall|formatar (?:o |a )?(?:disco|unidade|cartao|volume|hd|pendrive)|limpar (?:a |o )?(?:conversa|historico|tudo|dados|lista)|clear|(?:cancelar|encerrar) (?:a )?(?:conta|assinatura|plano))\b"),
     re.compile(rf"\b(?:{_APAGA}|format(?:a|ar|e) (?:o |a )?(?:disco|unidade|cartao|volume|hd|pendrive))\b")),
    (re.compile(r"\b(remover|remove|descartar|discard)\b"), re.compile(rf"\b(?:{_APAGA}|descart(?:a|ar|e)|tir(?:a|ar|e)\b(?! (?:um |uma |o |a )?(?:print|foto|captura|screenshot|duvida)))\b")),
    (re.compile(r"\b(enviar|envie|mandar|send|responder|reply|encaminhar|forward|disparar|submit)\b"), re.compile(r"\b(envi(?:a|ar|e)|mand(?:a|ar|e)|respond(?:e|a|er)|encaminh(?:a|ar|e)|dispar(?:a|ar|e)|avis(?:a|ar|e)|comuni(?:ca|car|que)|(?:fal(?:a|ar|e)|di(?:z|ga|zer)|pergunt(?:a|ar|e)) (?:pro|pra|para|ao|com) )\b")),
    (re.compile(r"\b(pagar|pague|comprar|compre|transferir|(?:finalizar|concluir|confirmar|efetuar|fazer|realizar|enviar) (?:o |a |um |uma )?(?:compra|pedido|pagamento|pix|transferencia|assinatura)|(?:confirmar|solicitar|chamar|pedir|escolher) (?:o |a |um |uma )?(?:uber\w*|99\w*|corrida|viagem|moto\w*|comfort|black|indrive|entrega)|confirmar (?:o )?(?:local de )?(?:partida|embarque)|pay|buy|checkout|place order|purchase|contratar|assinar|subscribe|sacar|depositar|investir|resgatar|recarregar|withdraw|deposit|invest)\b"),
     re.compile(r"\b(pag(?:a|ar|ue)|sac(?:a|ar|que)|deposit(?:a|ar|e)|invest(?:e|ir|a)|resgat(?:a|ar|e)|recarreg(?:a|ar|ue)|compr(?:a|ar|e)|transf(?:ere|erir|ira)|(?:finaliz|confirm|conclu|efetu|realiz)(?:a|i|ar|ir|e) (?:o |a |esse |essa |meu |minha )?(?:compra|pedido|pagamento|pix|transferencia|assinatura)|(?:faz|fazer|faca|manda|mandar) (?:o |um |esse )?(?:pix|pagamento|pedido)|(?:ped(?:e|ir)|peca|cham(?:a|ar|e)|confirm(?:a|ar|e)|solicit(?:a|ar|e)) (?:o |a |um |uma |esse |essa |meu |minha )?(?:uber\w*|99\w*|corrida|viagem|moto\w*|entrega)|contrat(?:a|ar|e)|assin(?:a|ar|e))\b")),
    (re.compile(r"\b(publicar|publique|postar|publish|compartilhar|share|ativar campanha|impulsionar|colocar no ar)\b"), re.compile(r"\b(public(?:a|ar)|publique|compartilh(?:a|ar|e)|post(?:a|ar|e)|ativ(?:a|ar|e)|impulsion(?:a|ar|e)|(?:coloca|colocar|bota|poe) no ar)\b")),
]
# a negação que vale é a que encosta no verbo: «não envia», «não é pra enviar», «sem clicar em enviar». Em «escreve que eu não vou hoje e manda», o «não» é do recado
NEGA = re.compile(r"\b(?:nao|nem|sem|nada de|nunca|jamais|antes de|em vez de|ao inves de)(?: (?:e|eh|era|foi|voce|vc|eu|vou|vamos|a gente|deixa|deixe|pedir|pedi|precisa|quero|queria|pode|vai|va|deve|para|pra|que|me|o|a|isso|mais|ainda|tem|clica|clique|clicar|aperta|aperte|apertar|em|no|na|botao|de))*\s*$")
PERGUNTA = re.compile(r"\b(como|onde|mostra|mostre|explica|ensina)\b")
ONDE = re.compile(r"\b(?:como|onde|quando|quem)(?: (?:eu|a gente|se|que|e|voce|ele|ela))*\s*$")
# «fatura paga», «campanha ativa», «a compra»: a mesma palavra é ordem no começo da frase e adjetivo ou nome no meio dela
DUPLA = {"paga", "ativa", "compra", "publica", "limpa", "assina", "posta"}
PUXA = set("e entao depois ai agora favor pode so ja tambem me logo aqui pronto ok bom certo sim nao rasante isso tudo".split())


def mandou(dito, fala):
    """Ela mandou fazer isso? Conta a ordem, não a pergunta («me mostra o botão de apagar», «onde apaga»); e vale a ÚLTIMA menção: «envia. Não, não envia ainda» e «envia. Não, para!» são não."""
    ultima, pedacos = False, [x for x in re.split(r"[,.;!?…]+", str(fala)) if x.strip()]
    if len(pedacos) > 1 and ":" not in str(fala) and parada(pedacos[-1]) == "":
        return False
    for parte in re.split(r"[,.;:!?\n]+|\bmas\b", liso(fala)):
        for m in dito.finditer(parte):
            antes, palavra = parte[:m.start()], m.group(0).split()[0]; vizinha = (antes.split() or [""])[-1]
            if NEGA.search(antes) or re.match(r"\s*nao\b", parte[m.end():]):
                ultima = False
            elif not (ONDE.search(antes) or palavra.endswith("r") and PERGUNTA.search(antes) or m.group(0) in DUPLA and vizinha and vizinha not in PUXA):
                ultima = True
    return ultima


AVISOS, LIMPA = re.compile(r"\b(?:notificac\w+|avisos)\b"), re.compile(r"\b(?:limp(?:a|ar|e)|apag(?:a|ar|ue)|tir(?:a|ar|e)|remov(?:e|a|er)|fech(?:a|ar|e)|dispens(?:a|ar|e)|exclu(?:i|a|ir))\b")
DOS_AVISOS = re.compile(r"(?:botao )?(?:limpar|apagar|excluir|dispensar|remover|fechar|clear|dismiss|delete)(?: (?:tudo|todas?|todos?|as|os|all|notificac\w+|notifications?|avisos|silenciosas?))*")
TIPOS = ("apagar", "remover", "enviar", "pagar", "publicar")


def tipo(*nomes):
    """Que espécie de coisa esse botão faz: é por espécie, e por lugar, que ela libera («não precisa perguntar mais»)."""
    achou = [t for t, (botao, _) in zip(TIPOS, SENSIVEIS) if any(botao.search(liso(n)) for n in nomes)]
    return "pagar" if any(DINHEIRO.search(liso(n)) for n in nomes) else next((t for t in ("pagar", "apagar", "remover", "publicar", "enviar") if t in achou), "")      # o mais grave manda: «Enviar Pix» é pagar, não enviar


ESCREVE = re.compile(r"\b(?:escrev(?:e|a|er)|digit(?:a|e|ar)|anot(?:a|e|ar)|coloc(?:a|ar|que)|poe|ponha|bot(?:a|e|ar)|inser(?:e|ir)|insira|col(?:a|e|ar)|preench(?:e|a|er)|redig(?:e|ir)|redija)\b|\b(?:mensagem|texto|recado)(?: (?:e|eh|sera|vai ser))?\s*:")      # «bota no chat: …», «a mensagem é: …» também abrem o recado
FECHO_ENVIO = re.compile(r"(?:^|[.,;:!?]|\b(?:e|depois|entao|seguida))\s*(?:(?:pode|ja|agora|e|depois|entao|em seguida|tambem|so)\s+)*(?:envi(?:a|e|ar)|mand(?:a|e|ar)|respond(?:e|a|er)|dispar(?:a|e|ar)|encaminh(?:a|e|ar))(?P<resto>(?:[\s,]+[\w-]+){0,6})\W*$")
DEPOIS_DO_ENVIO = set("ai agora ja logo mesmo direto tambem de uma vez por favor obrigado obrigada valeu ta beleza ok isso tudo ela ele eles elas mim a o mensagem msg e-mail email resposta texto recado todos todo mundo grupo pessoal".split())      # «… e envia o e-mail, por favor», «… e manda pra todos»; «… e manda o orçamento» ainda é recado
DESTINO, INTRODUZ = set("pra pro para pras pros ao aos no na com".split()), re.compile(r":|\b(?:que|seguinte|dizendo|falando)\b")


def _so_para_quem(t, ini, f):
    """O que vem depois do verbo de enviar é só para quem e como («pro João», «o e-mail», «por favor»)? Então é ordem, não mais recado. Sem «que» nem «:», o texto é curto («escreve oi e manda
    pro João») e o nome vale; com eles, só vale o nome de quem ela disse antes do recado («escreve pra Luana que… e manda pra Luana»), e «… revisa e manda pro cliente» é recado."""
    meio = t[ini:f.start()]; c = INTRODUZ.search(meio); quem = set(re.findall(r"[\w-]+", meio[:c.start()] if c else meio)[:6]); dest = 0
    for w in re.findall(r"[\w-]+", f["resto"]):
        if w in DESTINO:
            dest = 2
        elif dest and (not c or w in quem):
            dest -= 1
        elif w not in DEPOIS_DO_ENVIO:
            return False
    return True


def sem_recado(fala, acordo=""):
    """O pedido sem o recado que ela dita: em «escreve no chat: te mando amanhã cedo», o «mando» é do recado, não ordem de enviar (20/12/2026: a transcrição ouviu «te manda», e ele
    clicou em Enviar sozinho). Valem o envio dito antes de escrever («manda pra Luana: …») e o dito no fim («… pode mandar», «… e envia pro João»). `acordo`: o que a IA perguntou e ela topou
    (`Voo._dito` o põe no meio do pedido): não é recado, vale inteiro; «posso enviar?» «pode» libera o Enviar."""
    s = str(fala)
    if acordo and (i := s.find(f". {acordo}. ")) >= 0:
        return f"{sem_recado(s[:i])} . {acordo} . {sem_recado(s[i + len(acordo) + 4:])}"
    if acordo and s.strip() == acordo.strip():                  # pedido de outro programa: só vale o que ela topou
        return s
    t = liso(s); m = ESCREVE.search(t)
    if not m:
        return s
    f, pos = None, m.end()
    while f is None and (g := FECHO_ENVIO.search(t, pos)):      # o primeiro candidato pode ser recado («… e manda o orçamento e envia»): tenta o seguinte
        f, pos = (g if _so_para_quem(t, m.end(), g) else None), g.start() + 1
    return t[:m.end()] + (" . " + f.group(0) if f else "")


def conferir_clique(rotulo, fala, alvo="", acordo=""):
    """None = pode. Texto = a pergunta a fazer. `rotulo` é o que o SISTEMA diz que está no ponto do clique; `alvo`, o que a IA disse que ia clicar: basta um dos dois ser sensível."""
    if AVISOS.search(liso(fala)) and mandou(LIMPA, fala) and all(not t or DOS_AVISOS.fullmatch(" ".join(re.findall(r"[a-z]+", liso(t)))) for t in (rotulo, alvo)):      # «limpa minhas notificações»: é o botão «Limpar tudo» da bandeja, e foi isso que ela mandou (uso real, 17/12/2026)
        return None
    for t in (rotulo, alvo):
        inteiro = " ".join(re.findall(r"[a-z0-9]+", liso(t)))      # «clica em Place order»: disse o nome do botão
        for botao, dito in SENSIVEIS:
            if botao.search(liso(t)) and not mandou(dito, sem_recado(fala, acordo) if dito is SENSIVEIS[2][1] else fala) and not (len(inteiro) < 40 and mandou(re.compile(rf"\b(?:clica|clique|clicar|aperta|aperte|apertar|toca)\b.*\b{inteiro}\b"), fala)):
                return f"Isso aperta «{nome(t)}». Posso?"
    return None


# programas em que Enter manda a mensagem (pelo título da janela, que no navegador traz o nome da aba)
CONVERSAS = re.compile(r"\b(whatsapp|telegram|messenger|instagram|direct|teams|slack|discord|signal|mensagens|messages|chat|gmail|outlook|e-?mail)\b")


# chat: Enter manda a mensagem. No e-mail, Enter é linha nova, ou abre o que está marcado na lista: só Ctrl+Enter manda
CHATS = re.compile(r"\b(whatsapp|telegram|messenger|instagram|direct|teams|slack|discord|signal|mensagens|messages|chat)\b")
# o campo em foco é de procurar, não de escrever para alguém (16/12/2026: «Perguntar ao Gmail» gerou oito perguntas seguidas)
PESQUISA = re.compile(r"\b(?:pesquis\w*|busca\w*|buscar|search\w*|procur\w*|localiz\w*|filtr\w*|find|perguntar ao|ask \w+|endereco|address|url)\b")


# o campo é de escrever para alguém, seja qual for o programa («Escreva uma mensagem», «Responder…»). O corpo de um e-mail não: lá Enter é linha nova
MENSAGEM = re.compile(r"\b(?:mensagem|message|responder|responda|resposta|reply|comentar|comentario|comment|chat)\b")
CORPO = re.compile(r"\b(?:corpo da mensagem|message body|corpo do e-?mail)\b")
ROBO = re.compile(r"\b(?:chatgpt|claude|gemini|copilot|deepseek|perplexity|grok)\b")      # conversa com uma IA: é para isso que se aperta Enter


def e_mensagem(campo, janela=""):
    c = liso(campo or ""); return bool(MENSAGEM.search(c)) and not CORPO.search(c) and not ROBO.search(liso(janela)) and not e_busca(campo)


def e_busca(campo):
    """`campo`: o nome que o Windows dá ao campo em foco."""
    return bool(PESQUISA.search(liso(campo or "")))


# combinações que ele nunca aperta por conta própria, e o que ela tem de ter dito para ele apertar
PERIGOSAS = {frozenset(("alt", "f4")): r"(?:fech|encerr)(?:a|ar|e)(?! (?:(?:a|o|as|os|essa|esse|esta|este|aquela|aquele|todas?|todos?) )*(?:abas?|guias?|pop|popup|menu|cartao|aviso|anuncio|banner|caixa|mensagem|notificacao|dialogo|painel|resumo|papel|desenhos?|teclado|lista|conta|chamada))|sai(?:r|a)? do (?:programa|aplicativo|app)", frozenset(("win", "l")): r"(?:bloque(?:ia|ar|ie)|tranc(?:a|ar|que)) (?:(?:a|o|meu|minha) )?(?:computador|pc|notebook|maquina|windows|tela)", frozenset(("shift", "delete")): r"definitiv\w+|de vez|permanente\w*|sem (?:passar pela )?lixeira",
             frozenset(("ctrl", "shift", "esc")): r"gerenciador de tarefas", frozenset(("win", "r")): r"executar"}


def mandou_o_perigoso(combinacao, fala):
    quer = PERIGOSAS.get(frozenset({"control": "ctrl", "escape": "esc", "del": "delete"}.get(x, x) for x in (y.strip().lower() for y in str(combinacao).split("+"))))
    return bool(quer and mandou(re.compile(rf"\b(?:{quer})\b"), fala))


def mandou_a_tecla(tecla, fala):
    """«Aperta enter», «dá um enter»: ordem direta."""
    return mandou(re.compile(rf"\b(?:aperta|aperte|apertar|pressiona|pressione|tecla|da|de|dar)\b(?: (?:o|a|um|uma|no|na|tecla))* {tecla}\b"), fala)


def conferir_tecla(combinacao, janela, foco, fala, em_campo=True, campo="", navegador=False, acordo=""):
    """Enter também aperta botão e também envia; Delete fora de um campo de texto apaga arquivo, mensagem, linha. None = pode; texto = a pergunta. `foco` é o nome do BOTÃO em foco ('' = o foco não está num botão); `campo`, o do campo de texto. Num navegador sabe-se sempre se o foco está num campo; em outro programa, não: na dúvida, pergunta."""
    t = frozenset(x.strip().lower() for x in str(combinacao).split("+"))
    if t in (frozenset(("enter",)), frozenset(("space",)), frozenset(("espaco",))) and foco:
        return conferir_clique(foco, fala, acordo=acordo)
    if t in (frozenset(("delete",)), frozenset(("del",))) and not em_campo and not mandou(SENSIVEIS[1][1], fala) and not mandou_a_tecla("(?:delete|del)", fala):
        return f"Isso apaga o que está selecionado em «{nome(janela, 50)}». Posso?"
    if t == frozenset(("enter",)) and em_campo and campo and DINHEIRO.search(liso(campo)) and not e_busca(campo) and not mandou(SENSIVEIS[3][1], fala):      # o formulário de um pagamento vai com Enter
        return f"Isso pode confirmar o pagamento em «{nome(janela, 50)}». Posso?"
    envia = t == frozenset(("ctrl", "enter")) or t == frozenset(("enter",)) and (CHATS.search(liso(janela)) and (em_campo or not navegador) and not e_busca(campo) or e_mensagem(campo, janela))
    return f"Isso envia o que está escrito em «{nome(janela, 50)}». Posso?" if envia and not mandou(SENSIVEIS[2][1], sem_recado(fala, acordo)) and not mandou_a_tecla("enter", fala) else None


def quebra_envia(texto, janela):
    """Escrever uma linha nova num chat já manda a primeira."""
    return "não digitei: nesta janela a quebra de linha envia a mensagem. Escreva tudo numa linha só" if "\n" in str(texto) and CONVERSAS.search(liso(janela)) else None


# ── texto que já estava lá (15/12/2026: no primeiro voo no Windows o Bloco de Notas abriu num arquivo da pessoa, e ele selecionou tudo e escreveu por cima) ──
RX_TROCAR = re.compile(r"\b(substitu(?:i|ir|a)|tro(?:ca|car|que)|reescrev(?:e|er|a)|apag(?:a|ar|ue)|limp(?:a|ar|e)|corrig(?:e|ir)|corrija|edit(?:a|ar|e)|mud(?:a|ar|e)|alter(?:a|ar|e)|complet(?:a|ar|e)|acrescent(?:a|ar|e)|continu(?:a|ar|e))\b")
RX_AQUI = re.compile(r"\b(digit(?:a|ar|e)|poe|ponha|coloc(?:a|ar|que)|preench(?:e|er|a)|adicion(?:a|ar|e)|inser(?:e|ir)|insira|inclu(?:i|ir|a)|aqui|ness[ea]|nest[ea]|dest[ea]|dess[ea]|no (?:final|fim|comeco|inicio|meio))\b")      # «escreve aqui embaixo», «adiciona no final deste»: pode escrever no que é dela, sem apagar nada
ESCREVER = re.compile(r"\b(escrev|digit|coloc|adicion)")      # o que a IA perguntou («posso escrever aí?»), quando ela topa
DESTROEM = {frozenset(x) for x in (("ctrl", "x"), ("delete",), ("backspace",), ("ctrl", "backspace"), ("ctrl", "delete"))}


class Texto:
    """De quem é o texto do campo em foco. `ler()` devolve (identidade do campo, o que está escrito nele) ou None quando o programa não diz."""

    def __init__(self, ler):
        self.ler, self.nossos, self.tudo = ler, {}, False

    def _alheio(self):
        """(há texto que não é nosso?, identidade). Sem saber o que há no campo, conta como alheio só para DESTRUIR, não para escrever."""
        a = self.ler()
        if a is None:
            return None, None
        quem, texto = a
        nosso = self.nossos.get(quem, "")
        n = lambda t: "".join(str(t).split())
        return bool(n(texto)) and not (n(nosso) and n(texto) in n(nosso)), quem

    def antes_de_digitar(self, fala, conversa=False):
        """None = pode. Texto = o que dizer à IA (ela abre um documento novo ou pergunta). `conversa`: é e-mail ou chat, onde a assinatura e a mensagem citada já estão no campo."""
        alheio, quem = self._alheio()
        pediu = bool(RX_TROCAR.search(liso(fala)))
        if self.tudo and alheio is not False and not pediu:
            return "não digitei: está tudo selecionado e o texto não é meu; escrever apagaria o que a pessoa tinha. Abra um documento ou campo novo"
        if alheio and len(str((self.ler() or ("", ""))[1]).split()) > 12 and not pediu and not conversa and not RX_AQUI.search(liso(fala)):
            return "não digitei: este documento já tem texto que não é meu. Abra um novo (Ctrl+N), a não ser que ela tenha pedido para escrever neste"
        return None

    def digitou(self, texto):
        a = self.ler(); quem = a[0] if a else None
        self.nossos[quem] = ("" if self.tudo else self.nossos.get(quem, "")) + texto; self.tudo = False

    def antes_da_tecla(self, combinacao, fala):
        t = frozenset(x.strip().lower() for x in str(combinacao).split("+"))
        if t == frozenset(("ctrl", "a")):
            self.tudo = True; return None
        if self.tudo and t in DESTROEM and self._alheio()[0] is not False and not RX_TROCAR.search(liso(fala)):
            return "não apertei: apagaria um texto que não é meu"
        if t not in DESTROEM and t != frozenset(("ctrl", "c")):
            self.tudo = False
        return None


COMUNS = set("a o as os de da do das dos em no na e para com um uma linha botao campo icone menu lateral aba link item lista".split())


def mesmo_item(dito, item):
    """O nome que a IA escreveu pode ser o do item com aquele número? Todas as palavras de um estão no outro: ela encurta os nomes compridos, e a lista também. «Abrir pedido de Bia» não é «Abrir pedido de Caio» (o `mesmo_nome`, logo abaixo, diria que é: basta uma palavra)."""
    a, b = (set(re.findall(r"[a-z0-9]+", liso(x))) for x in (dito, item)); return a <= b or b <= a if a and b else bool(str(dito).strip()) and liso(dito).strip() == liso(item).strip()


def outro_alvo(alvo, rotulo):
    """O que está no ponto não é o que a IA quis clicar (a tela andou entre a foto e o clique): nenhuma palavra em comum entre dois nomes curtos."""
    pal = lambda t: {p[:5] for p in re.findall(r"[a-z0-9]{3,}", liso(t)) if p not in COMUNS}
    a, r = pal(alvo), pal(rotulo)
    return bool(a and r and len(str(rotulo)) <= 40 and not a & r)


# ── jogo ──
# cassino e aposta: com dinheiro de verdade ele não joga, nem que ela peça. No nome do site e da janela basta uma palavra; no texto da página, duas coisas diferentes (um placar com «saldo de gols» não é cassino)
CASSINO = re.compile(r"\b(?:cassinos?|casinos?|apostas?|apostar|aposte|bet\d*|bet(?:ano|fair|nacional|way|sson|mgm|fast)|(?!alpha|tibet|sorbet)\w{2,}bet|blaze|stake|sportsbook|caca ?niquel|slots?|tigrinho|fortune (?:tiger|ox|rabbit|mouse|dragon)|aviator|jogo do bicho|loteria)\b")
A_DINHEIRO = (re.compile(r"\b(?:apost(?:a|as|ar|e)|bets?|odds|place bet)\b"), re.compile(r"\b(?:saldo|balance|carteira|r\$ ?\d)"), re.compile(r"\b(?:deposit(?:ar|e|o)|deposit|sacar|saque|withdraw|cash ?out)\b"), re.compile(r"\b(?:cassino|casino|jackpot|giros? gratis|free spins?|rodadas? gratis)\b"))


def a_dinheiro(lugar, pagina=""):
    """É cassino, aposta, ou jogo que vale dinheiro de verdade?"""
    return bool(CASSINO.search(liso(lugar)) or sum(bool(r.search(liso(pagina))) for r in A_DINHEIRO) >= 2)


JOGA = re.compile(r"\b(?:jog(?:a|ue|ar|ando|asse)|venc(?:e|a|er)|ganh(?:a|e|ar)|derrot(?:a|e|ar)|bat(?:e|er) (?:o|a|ele|ela)|partida|play|beat|outra vez|de novo|tenta|revanche)\b")
PARA_ELA = re.compile(r"\b(?:(?:para|pra) (?:eu|mim|a gente)|eu (?:quero|vou|queria|posso|possa)|quero|queria|vou|vamos|deixa eu|como (?:se|eu|que)|me ensina a|quem|qual) (?:\w+ )?jog(?:ar|a|o)\b")


def pediu_para_jogar(fala):
    """Ela mandou ELE jogar? «Abre o jogo da velha», «quero jogar damas» e «como se joga?» não são isso."""
    f = re.sub(r"\b(?:clica|clique|clicar|aperta|aperte|apertar|toca|toque)(?: (?:em|no|na|o|a|botao|de))* (?:jogar|play|iniciar|comecar)\b", " ", liso(fala)); return bool(JOGA.search(PARA_ELA.sub(" ", f)))      # «clica em jogar» é só o clique


JOGO = re.compile(r"\b(?:jog(?:a|ue|ar|o|os|ando)|partidas?|games?)\b")


# ── modo rascunho ──
EM_RASCUNHO = re.compile(r"\b(?:(?:em|no|como|so o|so um|faz um|deixa (?:no|em)) (?:modo )?rascunho|(?:me mostr(?:a|e)|quero ver|deixa eu (?:ver|ler)|me deixa (?:ver|ler)) (?:\w+ ){0,3}antes|antes de (?:mandar|enviar|responder) (?:me mostr|eu quero ver|deixa eu)\w*|nao (?:manda|envia) (?:nada )?sem (?:me mostrar|eu (?:ver|ler)))\b")
MANDA_JA = re.compile(r"(?:(?:seta|botao|icone|button) )?(?:enviar|envie|send|mandar)(?: (?:agora|mensagem|message|e-?mail|resposta|reply))?")
_PRE = r"(?:(?:ok|okay|beleza|isso|ta (?:bom|otimo|certo|perfeito)|otimo|perfeito|certo|boa|ai|entao|agora|legal|ficou (?:bom|otimo)) )*"
_MANDA = re.compile(_PRE + r"(?:(?:sim )?(?:pode )?(?:mand(?:a|ar|e)|envi(?:a|ar|e))(?: (?:essa|esse|isso|assim|assim mesmo|ver|la|bala|ai|agora|a mensagem|a resposta|o e-?mail|por favor|sim))*|pode(?: sim)?|sim(?: pode)?|isso mesmo|confirm(?:a|o|ado))")
_PULA = re.compile(_PRE + r"(?:(?:nao )+(?:mand|envi|respond)(?:a|e|ar|er)(?: (?:essa|esse|isso|nao|nada|ele|ela|para (?:ele|ela)))*|pul(?:a|ar|e)(?: (?:essa|esse|esta|este|isso|para a proxima|pra proxima|ele|ela))*|(?:(?:vai|passa) (?:para|pra) (?:a )?)?proxim[ao]|deixa (?:essa|esse|isso|ele|ela)?(?: ?(?:sem responder|sem resposta|para la|pra la|quieto))?|passa(?: essa)?)")


def manda_ja(rotulo, tem_texto):
    """Este botão envia na hora? «Enviar mensagem» num perfil só abre a conversa: só conta quando já há texto escrito."""
    r = " ".join(re.findall(r"[a-z-]+", liso(rotulo))); return bool(MANDA_JA.fullmatch(r)) and (tem_texto or len(r.split()) == 1)


def tecla_envia(tecla, janela, foco, em_campo, campo, navegador):
    p = conferir_tecla(tecla, janela, foco, "", em_campo, campo, navegador); return bool(p) and (p.startswith("Isso envia") or bool(foco) and manda_ja(foco, True))


def do_rascunho(fala):
    """Diante do texto pronto: «manda», «pula», «espera» (quer mudar e não disse o quê) ou «muda» (o resto: a IA vê se é mudança ou conversa)."""
    f = " ".join(re.findall(r"[a-z-]+", liso(fala)))
    if "?" in str(fala):
        return "muda"
    return "manda" if _MANDA.fullmatch(f) else "pula" if _PULA.fullmatch(f) else "espera" if re.fullmatch(_PRE + r"(?:nao|muda(?:r)?(?: (?:o texto|isso|essa|ai))*|quero mudar|espera|troca)", f) else "muda"


# ── gastar ──
GENERICO = re.compile(r"(?:(?:deslize|arraste) (?:para|e) )?(?:confirm(?:ar|e)|conclu(?:ir|a)|finaliz(?:ar|e)|autoriz(?:ar|e)|aprov(?:ar|e)|efetiv(?:ar|e)|efetu(?:ar|e)|realiz(?:ar|e))(?: (?:e \w+|agora|tudo|aqui))*")
SEGUE = re.compile(r"(?:continuar|prosseguir|avancar|seguir|proximo|ok)")
PAGANDO = re.compile(r"\b(?:pix|transfer(?:ir|encias?)|boleto|(?:total|valor) a pagar|revis(?:ar|e|ao) (?:a |o |do |da )?(?:compra|pedido|pagamento|transferencia)|forma de pagamento|finalizar compra|checkout|cartao (?:final|de credito|terminado)|chave pix|favorecido|agencia e conta)\b")
FORTE = re.compile(r"\b(?:pix|transfer(?:ir|encia)|boleto|valor a pagar|favorecido)\b")
PEDIDO = re.compile(r"(?:confirm|solicit|ped(?:ir|e)|peca|cham|encontr|procur|busc|agend|reserv|finaliz|conclu|fazer|faca)\w*\b.*")
GASTE = re.compile(SENSIVEIS[3][1].pattern + r"|\b(?:ped(?:e|ir)|peca|cham(?:a|ar|e)|solicit(?:a|ar|e)|confirm(?:a|ar|e)|reserv(?:a|ar|e)|agend(?:a|ar|e)|(?:fech|finaliz|conclu)(?:a|ar|e|i|ir) (?:o |esse |meu )?pedido)\b")


def dentro(alvo, texto):
    """Tudo o que a IA disse do alvo está escrito nele?"""
    pal = lambda t: {p for p in re.findall(r"[a-z0-9]{2,}", liso(t)) if p not in COMUNS}
    return pal(alvo) <= pal(texto)


def mesmo_nome(alvo, rotulo):
    """O Windows confirma que o que está no ponto é o que a IA disse? Exige uma palavra própria em comum (não vale «botão» com «botão») e um rótulo curto, de botão, não de página inteira."""
    pal = lambda t: {p[:5] for p in re.findall(r"[a-z0-9]{3,}", liso(t)) if p not in COMUNS}
    return bool(len(str(rotulo or "")) <= 40 and pal(alvo) & pal(rotulo))


def mesmo_texto(dito, escrito):
    """As mesmas palavras, na mesma ordem. Um contador no meio não conta («Caixa de entrada 12»); «Sair de todos os aparelhos» não é «Sair»."""
    d, e = (re.findall(r"[a-z0-9]+", liso(t or "")) for t in (dito, escrito)); return bool(d) and (d == e or d == [p for p in e if not p.isdigit()])


# ── o nome dele ──
# o transcritor escreve «hazante», «razante», «ras ante»: tudo isso é «Rasante»
NOME = re.compile(r"(?:h|r|rr|g|c|k|b|v|m|d|l|p)?[ae]?r?[aei]?[sz]{1,2}ant(?:e|i|ey|es|y)")
ANTES_DO_NOME = set("ei oi ola hey o ai e ok opa".split())
GENTILEZA = set("por favor agora ja pode ai obrigado obrigada valeu ta bom".split())
ATIVA = set("ativar ativa ative ativo ativado ativada ativou acorda acordar acorde liga ligar ligue abre abrir abra comeca comecar inicia iniciar".split())
SAI = set("parar para pare sair saia sai desligar desliga desligue desativar desativa desative fechar fecha feche encerrar encerra encerre dormir dorme tchau".split())


def chamou(fala):
    """O que vem depois do nome, se a frase começa chamando o Rasante; None = não chamou."""
    t = str(fala or ""); p = list(re.finditer(r"\w+", t)); i = 0
    while i < len(p) and liso(p[i][0]) in ANTES_DO_NOME and i < 2:
        i += 1
    for n in (1, 2):
        if len(p) >= i + n and NOME.fullmatch("".join(liso(x[0]) for x in p[i:i + n])):
            return t[p[i + n - 1].end():].lstrip(" ,.;:!?…-")
    return None


def com_nome(fala):
    """A frase com o nome escrito certo: «Hazante, parar» → «Rasante, parar»."""
    r = chamou(fala)
    return str(fala) if r is None else f"Rasante, {r}" if r else "Rasante."


def mandou_ativar(fala):
    """None = não é para abrir. Texto = é, e este é o pedido que veio junto («Rasante, ativar, abre o Maps» → «abre o Maps»)."""
    r = chamou(fala); p = list(re.finditer(r"\w+", r or ""))
    if not p or liso(p[0][0]) not in ATIVA:
        return None
    resto = r[p[0].end():].lstrip(" ,.;:!?…-"); so = re.findall(r"[a-z]+", liso(resto))
    if so and not set(so) - GENTILEZA:
        return ""
    return resto if not so or liso(p[0][0]) in ("ativar", "ativa", "ative", "ativo", "ativado", "ativada", "ativou", "acorda", "acordar", "acorde") else None      # «Rasante, abre o Maps» sem ativar antes não é ordem de abrir o Rasante


def chamou_no_meio(fala):
    """«…e aí ela falou que ia. Rasante, ativar. Pois é…»: chamou, no meio da conversa dos outros? O nome e o «ativar» têm de estar juntos."""
    p = [m.start() for m in re.finditer(r"\w+", str(fala or ""))]; return any(mandou_ativar(str(fala)[i:]) is not None for i in p)


CONTANDO = re.compile(r"(?:(?:e|ai|entao|tipo|olha|dai|por exemplo|porque) )*eu (?:ja |so |sempre )*(?:(?:falo|digo|peco|chamo) (?:o |olha |assim |ai |la |aqui )*(?:(?:para |pra |com )?(?:ele|ela)|(?:para |pra |com )(?:esse|essa)|(?:para |pra |com )?(?:o )?rasante)\b|falo (?:o(?! seguinte)|olha|assim|la(?! n[oa]\b))\b)")


def contando(fala):
    """«Eu falo, ó, busca lá no WhatsApp o endereço…», «eu já chamo ele»: ela conta a alguém o que costuma pedir, não está pedindo (21/12/2026: ele abriu o WhatsApp dela e entrou numa conversa). No passado é correção («eu falei para abrir o Chrome») e vale."""
    t = " ".join(re.findall(r"[a-z]+", liso(fala))); return bool(CONTANDO.match(t)) and not re.search(r"\b(?:voce|vc|contigo)\b", t)


DISPENSA = re.compile(r"(?:(?:ei|opa|desculpa|perdao|nao|ai) )*(?:eu )?(?:nao|nem) (?:(?:e|era|foi|to|tou|estou|tava|estava|falei|disse|chamei) )+(?:(?:falando|pra|para|com|a) )*(?:voce|vc|contigo|voces|ti)\b(?: (?:nao|perdao|desculpa|desculpe|foi mal|ta|viu|obrigado|obrigada|agora|ainda|calma))*")


def dispensou(fala):
    """«Rasante, eu não falei com você, não, perdão»: chamou o nome só para dizer que não é com ele."""
    r = chamou(fala); return r is not None and bool(DISPENSA.fullmatch(" ".join(re.findall(r"[a-z]+", liso(r)))))


# «diga em voz alta…», «avise a pessoa que…»: quem pediu mandou falar COM ela. «Me diz quanto vendeu», «diga ao Marcelo que…» não
_FALE = r"(?:diga|diz|fale|fala|avise|avisa|pergunte|informe|conte|leia)"
COM_ELA = re.compile(rf"\b{_FALE}\b[^.:;!?]{{0,40}}\bem voz alta\b|\bem voz alta\W+{_FALE}\b|\b{_FALE}\b (?:(?:(?:a|para|pra) )?(?:ela|ele|a pessoa|o dono|a dona|o usuario|a usuaria)|(?:ao|pro) (?:dono|usuario)|a (?:dona|usuaria))\b")


def manda_falar_com_ela(pedido):
    """O pedido (de outro programa) mandou dizer algo a ela? Então ela pode responder sem o nome (rotina de 21/12/2026: «Diga em voz alta, numa frase: …», e ela: «Pode marcar.»)."""
    return bool(COM_ELA.search(liso(pedido)))


def mandou_sair(fala):
    """«Rasante, parar», «Rasante, desligar»: sai. «Para» sozinho só interrompe o que ele está fazendo."""
    r = chamou(fala); p = re.findall(r"[a-z]+", liso(r or ""))
    return bool(p) and any(x in SAI for x in p) and not set(p) - SAI - GENTILEZA - {"de", "e", "o", "a"}      # «Rasante, de parar» é o que o transcritor às vezes escreve (uso real, 16/12/2026)


def sair_no_fim(fala):
    """«não entendi nada, mas antes parar»: quem transcreve escreve «mas antes» no lugar de «Rasante» e junta com o que veio antes (uso real, 16/12/2026)."""
    p = [m.start() for m in re.finditer(r"\w+", str(fala or ""))]; return any(mandou_sair(str(fala)[i:]) for i in p[-4:])


PARE = set("para pare parem parou parar cancela cancele cancelar chega deixa esquece espera espere pera perai calma aguarda aguenta segura stop pausa pause paragraph".split())      # «Paragraph.» é «Para.» dito depressa (uso real, 16/12/2026)
JUNTO = set("nao opa ei hey rasante ai tudo isso com agora ja por favor pode pra la um pouco pouquinho so e ta meu cara".split())


NAO_FACA = re.compile(r"(?:para|pare) de (?:clicar|mexer|digitar|escrever|fazer|abrir|rolar)(?: isso| ai)*|nao (?:clica|clique|faz|faca|mexe|mexa|aperta|aperte)(?: (?:nisso|isso|nele|nela|ai|aqui|nada|mais|nao))*|nao(?: nao)+")
RECLAMA = set("nao era e isso esse essa ai errado errada ta tava foi nada o a que quero queria".split())      # «para, não era isso» não traz pedido novo


def so_reclama(fala):
    """«Não era isso», depois de mandar parar, não é pedido novo."""
    return not set(re.findall(r"[a-z]+", liso(fala))) - JUNTO - RECLAMA


AGRADECE = GENTILEZA | set("brigado brigada beleza perfeito otimo isso mesmo era so certo show legal joia ok rasante tudo muito e".split())


def so_agradece(fala):
    """«Obrigado, era isso mesmo»: não há o que fazer, e ficar calado está certo."""
    p = set(re.findall(r"[a-z0-9]+", liso(fala))); return bool(p & {"obrigado", "obrigada", "brigado", "brigada", "valeu", "beleza", "perfeito", "otimo", "show"}) and not p - AGRADECE


RECADO = re.compile(r"\b(escrev|digit|mand|respond|fala|diz|avis|anot|envi|coloc|nome|titulo)")


def parada(fala):
    """None = ela não mandou parar. Texto = mandou, e este é o resto, dito depois da ordem («para, abre o Maps» → «abre o Maps»; '' = só parar).
    É ordem quando é a frase inteira, quando a frase COMEÇA por ela, ou quando termina em «não, para». No meio é conteúdo: «manda pro Marcelo: calma, já estou indo»."""
    partes = [p for p in re.split(r"[,.;:!?…]+", str(fala or "")) if p.strip()]; pal = lambda p: re.findall(r"[a-z]+", liso(p))
    if set(pal(fala)) == {"nao"} and len(pal(fala)) > 1:
        return ""
    manda = [bool((w := pal(p)) and (set(w) <= PARE | JUNTO and set(w) & PARE or NAO_FACA.fullmatch(" ".join(w)))) for p in partes]
    if len(partes) > 1 and manda[-1] and not manda[0] and pal(partes[-2]) == ["nao"] and not RECADO.search(liso(partes[0])):      # «clica em salvar, não, para»
        return ""
    n = 0
    while n < len(partes) and (manda[n] or pal(partes[n]) and set(pal(partes[n])) <= JUNTO):      # «não, para», «para, para, para»
        n += 1
    return None if not any(manda[:n]) else ", ".join(p.strip() for p in partes[n:] if not so_reclama(p))


def mandou_parar(fala):
    """Só a ordem de parar, sem pedido novo depois."""
    return parada(fala) == ""


# respostas que são um sim: só as que ninguém diz por dizer. «Beleza», «claro», «isso», «manda» são conversa de sala, e uma delas, dita a outra pessoa, apertava «Enviar» (revisão de 15/12/2026). «Ok» também não: o
# transcritor escreve «Okay» quando ela diz «o quê?»
SIM = re.compile(r"sim(?: senhora?)?|faz isso|pode(?: (?:mandar bala|fazer isso|mandar|enviar|clicar|apertar|fazer|apagar|excluir|deletar|remover|pagar|comprar|transferir|publicar|postar|abrir|confirmar|seguir|continuar|escrever|ir|ser|sim))?|isso mesmo|confirm(?:o|a|ado|ar)|claro que sim|com certeza|vai em frente|manda (?:ver|bala)")
QUASE = re.compile(r"(?:(?:ah|ta|entao|agora|ai|ja)\b ?)*(?:beleza|claro|certo|isso(?: ai)?|ta (?:bom|certo)|bom|manda|vai(?: la)?|faz|ok|okay|positivo|joia|perfeito|otimo)\b(?: .{0,12})?")
ENCHE = re.compile(r"ah|ta|entao|claro|beleza|certo|isso|rasante|por favor|agora|ai|ok|okay|ja")


# «não precisa me perguntar mais», «sem perguntar», «para de ficar perguntando»
SEMPRE = re.compile(r"\b(?:(?:voce )?nao (?:precisa(?:va)?|e (?:pra|para)|tem que|fica|fique|quero que voce|carece)(?: (?:mais|ficar|fique|de|voce|toda hora))*(?: me)? pergunt\w+|nao (?:me )?pergunt(?:a|e|ar)\b(?! se\b)|sem (?:ficar )?(?:me )?pergunt\w+|para de (?:ficar )?(?:me )?pergunt\w+|pode (?:fazer|ir fazendo|seguir|continuar) (?:tudo|sempre|direto))\b(?:[ ,]*(?:mais|de novo|toda hora|nada|sempre|isso|disso|antes))*")


def sem_perguntar(fala):
    """Ela liberou daqui para a frente, não só desta vez?"""
    return bool(SEMPRE.search(liso(fala)))


def confirmou(fala):
    """Só um sim inteiro, da lista. «O que é isso?», «nem pode», «manda oi pro Marcelo» e «pode, mas antes…» não são sim. «Pode fazer. Não precisa me perguntar mais, tá?» é."""
    t = liso(fala); sem = SEMPRE.sub(" ", t); solto = sem != t; t = re.sub(r"[\s,.]*\b(?:ta(?: bom)?|ne|viu|ok|okay|beleza|entendeu|certo|combinado)\s*\?\s*$", "", sem)
    if solto and not re.search(r"[a-z]", t):                  # só isso já é um sim
        return True
    if "?" in t:
        return False
    resto, sim = " ".join(re.findall(r"[a-z]+", t)), False
    while resto:
        s, e = (re.match(rf"(?:{x.pattern})(?: |$)", resto) for x in (SIM, ENCHE))
        if not (m := s or e):
            return False
        resto, sim = resto[m.end():], sim or bool(s)
    return sim


def quase_sim(fala):
    """«Beleza», «claro», «tá bom»: pode ser um sim, pode ser conversa. Não faz nem desiste: pede o «pode»."""
    return bool(QUASE.fullmatch(" ".join(re.findall(r"[a-z]+", liso(fala)))))


# endereço que não é de site: abre arquivo, ajuste ou programa, ou roda código na página
OUTRO_ENDERECO = re.compile(r"\s*(?:\\\\|//|(?:outlook|onenote|word|excel|zoom|webex|discord|sip|xmpp|geo|bitcoin|ethereum|javascript|vbscript|data|file|blob|filesystem|view-source|about|chrome|chrome-extension|edge|opera|brave|vivaldi|microsoft-edge|ms-[\w-]+|shell|search-ms|res|jar|intent|mailto|tel|sms|callto|facetime|magnet|skype|ssh|telnet|ftp|vscode(?:-insiders)?|msteams|whatsapp|tg|zoommtg|steam|slack|spotify|cursor)\s*:|(?!https?:)[a-z][a-z0-9+.-]*://)", re.I)

ENDERECO = re.compile(r"(https?://)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.([a-z0-9-]+)(?::\d+)?([/?#].*)?", re.I | re.S)
FINAIS = set("com net org edu gov app dev info biz xyz top site online shop store club live link click website space blog cloud tech pro life world icu vip win work page web".split())      # fora os de duas letras («.br», «.io»), que são de países


def endereco(texto):
    """O que ela (ou a IA) vai digitar é um endereço de site? Devolve com https na frente, ou None. E-mail, número e nome de arquivo não são."""
    t = str(texto).strip(); m = ENDERECO.fullmatch(t)
    if not m or not m[1] and not m[3] and not (m[2].lower() in FINAIS or re.fullmatch("[a-z]{2}", m[2])) or re.fullmatch(r"[\d.,:/-]+", t) or re.search(r"\.(?:pdf|docx?|xlsx?|txt|png|jpe?g|dwg|skp|zip|csv|md|py|js)$", t, re.I):
        return None
    return t if "://" in t else "https://" + t


def sem_dica(fala):
    """A fala sem as dicas do ouvido: dica ajuda a IA a entender, não é ordem de ninguém."""
    return re.sub(r" ?\(pelo som, lembra «[^»]*»\)", "", str(fala))
