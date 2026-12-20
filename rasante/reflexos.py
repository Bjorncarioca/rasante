"""O que não precisa de IA: abrir site ou programa, pesquisar, rota no mapa, abas, rolar, voltar. Roda em milésimos, só com as palavras da pessoa. O que não for óbvio fica para a IA."""
import os, re, subprocess, sys, threading
from pathlib import Path
from urllib.parse import parse_qsl, quote_plus
from .abertos import alvo_do_atalho
from .travas import COMUNS, SENSIVEIS, liso, conferir_clique, tipo

SITES = {"google maps": "https://www.google.com/maps", "maps": "https://www.google.com/maps", "mapa": "https://www.google.com/maps", "mapas": "https://www.google.com/maps", "google": "https://www.google.com", "gmail": "https://mail.google.com", "email": "https://mail.google.com",
         "youtube": "https://www.youtube.com", "google drive": "https://drive.google.com", "drive": "https://drive.google.com", "agenda": "https://calendar.google.com", "google agenda": "https://calendar.google.com", "calendario": "https://calendar.google.com",
         "google fotos": "https://photos.google.com", "planilhas google": "https://sheets.google.com", "whatsapp web": "https://web.whatsapp.com", "instagram": "https://www.instagram.com", "facebook": "https://www.facebook.com", "linkedin": "https://www.linkedin.com",
         "chatgpt": "https://chatgpt.com", "claude": "https://claude.ai", "gemini": "https://gemini.google.com", "github": "https://github.com", "canva": "https://www.canva.com", "pinterest": "https://br.pinterest.com", "netflix": "https://www.netflix.com",
         "mercado livre": "https://www.mercadolivre.com.br", "amazon": "https://www.amazon.com.br", "wikipedia": "https://pt.wikipedia.org", "google tradutor": "https://translate.google.com", "tradutor": "https://translate.google.com"}
BUSCAS = {"google": "https://www.google.com/search?q=", "maps": "https://www.google.com/maps/search/", "youtube": "https://www.youtube.com/results?search_query=", "mercado livre": "https://lista.mercadolivre.com.br/", "amazon": "https://www.amazon.com.br/s?k=",
          "gmail": "https://mail.google.com/mail/u/0/#search/", "drive": "https://drive.google.com/drive/search?q=", "wikipedia": "https://pt.wikipedia.org/w/index.php?search=", "pinterest": "https://br.pinterest.com/search/pins/?q="}
MESMO = {"google maps": "maps", "mapa": "maps", "mapas": "maps", "google drive": "drive", "email": "gmail", "e mail": "gmail", "internet": "google"}
NAVEGADORES = ("chrome", "edge", "opera", "firefox", "brave", "vivaldi")
# som do computador inteiro e o que estiver tocando: teclas do próprio Windows, que valem com qualquer janela na frente
_POUCO = r"(?: (?:um|uma|so|bem|pouco|pouquinho|mais|bastante|muito|dele|dela|disso|ai|do|da|desse|deste|esse|este|o|a|video|musica|youtube|computador|pc))*"
SOM = [(re.compile(r"(?:diminui|diminuir|diminua|abaixa|abaixar|abaixe|baixa|baixar)(?: (?:um|so|bem|pouco|pouquinho|mais|bastante))* (?:o |esse |este )?(?:volume|som)" + _POUCO), "VolumeDown", "Abaixando o volume"),
       (re.compile(r"(?:aumenta|aumentar|aumente|sobe|subir|levanta)(?: (?:um|so|bem|pouco|pouquinho|mais|bastante))* (?:o |esse |este )?(?:volume|som)" + _POUCO), "VolumeUp", "Aumentando o volume"),
       (re.compile(r"(?:(?:deixa|coloca|bota|poe|fica) (?:no )?mudo|(?:tira|corta|desliga) (?:todo )?o (?:som|volume)|muta(?: (?:o som|isso|o video))?|silencia(?: (?:o som|isso|o video))?)"), "VolumeMute", "Sem som")]
_ISSO = r"(?: (?:o|a|esse|essa|este|esta|isso|isto|ele|ela|ai|do|da|no|na|video|videos|musica|som|youtube|filme|audio|podcast|live|spotify|netflix))*"
MIDIA = [(re.compile(r"(?:pausa|pausar|pause|da pausa|da um pause|poe pausa|coloca pausa)" + _ISSO), "pausar", "Pausando"),
         (re.compile(r"(?:despausa|despausar|tira da pausa|tira do pause|tira a pausa|da play|da o play|solta o video|solta a musica|solta o som)" + _ISSO), "tocar", "Tocando")]
FAIXA = [(re.compile(r"(?:proxima|pula (?:a|essa|esta)|passa (?:a|essa|esta)|troca (?:a|essa|esta)|outra) (?:musica|faixa)" + _ISSO), "ProximaFaixa", "Próxima música"), (re.compile(r"(?:volta (?:a|para a|pra) )?(?:musica|faixa) anterior" + _ISSO), "FaixaAnterior", "Música anterior")]
TECLAS = [(r"(?:abre|abrir|abra)? ?(?:uma )?(?:nova aba|aba nova|outra aba)", "Ctrl+T", True), (r"(?:abre|abrir|abra)? ?(?:uma )?(?:nova janela|janela nova|outra janela)", "Ctrl+N", True), (r"(?:fecha|feche|fechar) (?:a |essa |esta )?aba", "Ctrl+W", True), (r"(?:vai (?:para|pra) (?:a )?)?proxima aba", "Ctrl+Tab", True), (r"(?:volta (?:para|pra) (?:a )?)?aba anterior", "Ctrl+Shift+Tab", True),
          (r"(?:atualiza|recarrega|recarregue)(?: a)?(?: pagina)?", "F5", True), (r"(?:volta|voltar|volte)(?: (?:a|para a|pra) pagina(?: anterior)?)?", "Alt+Left", True), (r"(?:avanca|avancar) (?:a )?pagina", "Alt+Right", True), (r"(?:aumenta|aumentar)(?: o)? zoom", "Ctrl+=", True), (r"(?:diminui|diminuir)(?: o)? zoom", "Ctrl+-", True),
          (r"(?:rola|rolar|desce|descer|role)(?: a pagina| a tela)?(?: (?:para|pra) baixo| um pouco)*", "PageDown", False), (r"(?:rola|rolar|sobe|subir|role)(?: a pagina| a tela)?(?: (?:para|pra) cima| um pouco)*", "PageUp", False), (r"(?:vai|volta|sobe) (?:para o |pro |ao )?(?:topo|comeco|inicio)(?: da pagina)?", "Ctrl+Home", False),
          (r"(?:vai|desce) (?:para o |pro |ate o )?(?:fim|final|rodape)(?: da pagina)?", "Ctrl+End", False), (r"maximiza(?:r)?(?: a janela)?", "Win+Up", False), (r"(?:mostra|vai para) (?:a )?area de trabalho", "Win+D", False), (r"desfaz(?:er)?(?: isso)?", "Ctrl+Z", False), (r"(?:coloca em |poe em )?tela cheia", "F11", False)]
PEDE = r"(?:por favor |rasante |agora |entao |ai |depois |e |(?:eu )?(?:quero|queria|preciso)(?: so)? que (?:voce|vc|tu) |(?:voce )?(?:pode|consegue) |da pra (?:voce )?)*"
ABRIR = re.compile(PEDE + r"(?:abre|abra|abrir|acessa|acesse|acessar|entra|entre|entrar|vai|vamos|volta|volte|voltar|traz|traga|trazer|me leva|inicia|abre ai)(?: (?:no|na|nos|nas|em|pelo|pela|o|a|os|as|para o|para a|para|pro|pra|la no|la na|ai o|ai a|um|uma|meu|minha|outro|outra|mais um|mais uma|site do|site da|programa|aba do|aba da))* (.+)")
PARA_FRENTE = re.compile(r" (?:(?:de volta )?(?:para|pra) (?:a )?frente|de volta)$")      # «traz o Opera para a frente»
JA_ABERTO = re.compile(r" (?:que |q )?(?:ja |ainda )?(?:esta|ta|tava|estava|ficou|deixei)(?: (?:ja|ai))? abert[oa](?: ai)?$")      # «abre o YouTube que já está aberto» (17/12/2026): é o que ele já faz
EM_NOVA = re.compile(r" (?:(?:em|numa|num|em uma|em um) )?(?:nov[ao]|outr[ao]) (?:aba|janela|guia)$")      # «abre o YouTube em outra aba»
CONVERSA = {"claude": "https://claude.ai/new", "chatgpt": "https://chatgpt.com/", "gemini": "https://gemini.google.com/app"}
NOVA_CONVERSA = re.compile(PEDE + r"(?:abre|abra|abrir|inicia|comeca|cria)(?: (?:um|uma))? (?:nov[ao] |outr[ao] )(?:chat|conversa)(?: (?:no|na|do|com o) (claude|chatgpt|gemini))?")
# o que o programa faz sozinho, sem olhar a tela
ESPECIAIS = [(re.compile(PEDE + r"(?:fecha|feche|fechar)(?: (?:tudo|todas|todos|as|os|o|isso))*(?: (?:abas|janelas|coisas|programas))?(?: (?:que|q))(?: (?:voce|vc|tu|ele))? abriu(?: ai| agora| hoje)?"), "fechar_meus", "Fechando o que eu abri"),
             (re.compile(PEDE + r"(?:(?:mostra|mostre|abre|abra|ver)(?: (?:o|meu|teu|seu))? diario(?: de uso)?|o que (?:eu )?(?:pedi|te pedi|voce fez|voce ja fez)(?: (?:hoje|ontem))?)"), "diario", "Abrindo o diário"),
             (re.compile(PEDE + r"(?:(?:fecha|feche|fechar|tira|tire|some com|apaga|limpa)(?: (?:o|a|esse|essa|este|esta|teu|seu))? (?:cartao|papel|resumo|texto da tela|desenho|desenhos|rabisco|rabiscos)|limpa(?:r)? a tela)(?: da tela)?"), "limpar", "Limpando a tela"),
             (re.compile(PEDE + r"(?:tira|tire|tirar|faz|faca|bate)(?: (?:um|o))? (?:print|printscreen|print screen|foto da tela|captura)(?: (?:da tela|disso|daqui|desta tela|dessa tela|desta pagina|dessa pagina))?(?: (?:e )?(?:copia|copie))?"), "print", "Copiando a foto da tela"),
             (re.compile(PEDE + r"(?:fecha|feche|fechar|encerra|encerrar)(?: (?:a|o|essa|esse|esta|este))? (?:janela|programa|aplicativo|app)"), "fechar_janela", "Fechando a janela"),
             (re.compile(PEDE + r"(?:minimiza|minimize|minimizar|abaixa|esconde|esconder)(?: (?:a|essa|esta|isso))?(?: (?:janela|tela|programa))?"), "minimizar", "Minimizando"),
             (re.compile(PEDE + r"(?:(?:pode )?(?:fala|falar|fale|responde|responder|responda)(?: comigo| em voz alta| falando| com (?:a )?(?:sua |tua )?voz| alto)+|(?:liga|ligar|ativa|ativar|volta|usa|usar)(?: a| o| as)? (?:sua |tua )?(?:voz|fala|respostas? faladas?)|quero (?:ouvir|escutar) (?:a )?(?:sua|tua) voz)"), "voz_liga", "Ligando a minha voz"),
             (re.compile(PEDE + r"(?:(?:desliga|desligar|tira|tirar|sem)(?: a| o| as)? (?:sua |tua )?(?:voz|fala|respostas? faladas?)|nao fala(?: mais| nada)?|(?:so|somente) (?:escreve|na tela|por escrito)|responde (?:so )?(?:por escrito|na tela|escrevendo))"), "voz_desliga", "Só escrevendo"),
             (re.compile(PEDE + r"(?:(?:liga|ligar|ligue|ativa|ativar|ative|entra|entrar|entre|usa|usar|use|coloca|poe|bota|vai|volta)(?: (?:no|em|o|pro|para o|pra o))? )?modo (?:de )?(?:privado|privacidade|sigilo)(?: (?:ligado|ativado|por favor))?"), "privado_liga", "Modo privado"),
             (re.compile(PEDE + r"(?:desliga|desligar|desligue|desativa|desativar|desative|sai|sair|saia|tira|tirar|tire|para|chega|sem)(?: (?:do|o|de|da|com o))? modo (?:de )?(?:privado|privacidade|sigilo)"), "privado_desliga", "Saindo do modo privado"),
             (re.compile(PEDE + r"(?:(?:liga|ligar|ligue|ativa|ativar|ative|entra|entrar|entre|usa|usar|use|coloca|poe|bota|vai|volta)(?: (?:no|em|o|pro|para o|pra o))? )?modo (?:de )?(?:professor|professora|ensino|aula)(?: (?:ligado|ativado|por favor))?"), "professor_liga", "Modo professor"),
             (re.compile(PEDE + r"(?:desliga|desligar|desligue|desativa|desativar|desative|sai|sair|saia|tira|tirar|tire|para|chega|sem)(?: (?:do|o|de|da|com o))? modo (?:de )?(?:professor|professora|ensino|aula)"), "professor_desliga", "Saindo do modo professor"),
             (re.compile(PEDE + r"(?:abre|abra|abrir|mostra|mostre|ver)(?: as| minhas| suas| o)? (?:penas|saldo de penas)(?: do rasante)?"), "painel_penas", "Abrindo as Penas"),
             (re.compile(PEDE + r"(?:abre|abra|abrir|mostra|mostre)(?: as| a| suas| tuas)? (?:vozes|opcoes de voz|parte de voz|parte da voz)(?: do rasante| sua| dele)?"), "painel_voz", "Abrindo as vozes"),
             (re.compile(PEDE + r"(?:abre|abra|abrir|mostra|mostre) (?:as )?(?:minhas |suas )?senhas(?: guardadas| salvas)?(?: do rasante)?"), "painel_senhas", "Abrindo as senhas"),
             (re.compile(PEDE + r"(?:abre|abra|abrir|mostra|mostre)(?: os| as)? (?:seus |suas |teus |tuas )?(?:ajustes|configuracoes|configuracao)(?: do rasante)?"), "painel_ajustes", "Abrindo os ajustes"),
             (re.compile(PEDE + r"(?:abre|abra|abrir|mostra|mostre)(?: o| a)? (?:(?:seu|teu|proprio|seu proprio) (?:aplicativo|app|programa|painel)|(?:aplicativo|app|programa|painel) do rasante|rasante)"), "painel", "Abrindo o meu painel"),
             (re.compile(PEDE + r"(?:copia|copie|copiar)(?: (?:isso|isto|o texto|o resumo|o que voce escreveu|esse texto|esse resumo|para mim|pra mim))*"), "copiar", "Copiando")]
# o pedido fala da página inteira, não só do que está à vista: o texto dela vai junto para a IA
LER = re.compile(r"\b(?:resum\w*|me (?:fala|fale|diz|diga|conta|conte)|quais|explic\w*|traduz\w*|analis\w*|compar\w*|list[ae]\w*|extrai\w*|pontos? (?:principa\w+|importantes?)|do que (?:se )?(?:trata|fala)|o que (?:diz|fala|tem))\b")
PAGINA = re.compile(r"\b(?:d?n?est[ea]s?|d?n?ess[ea]s?|das?|dos?|as?|os?|nas?|nos?|quais|que|tod[oa]s) (?:(?:meu|minha|seu|sua|nosso|nossa)s? )?(?:paginas?|site|artigo|texto|materia|noticias?|documento|e-?mails?|caixa de entrada|inbox|mensagens|notificac\w+|conversa|contrato|proposta|planilha|relatorio|video|post|aba|pdf|lista|tabela)\b|\b(?:disso|disto|isso aqui|isto aqui)\b")


# ela quer que ele ENCONTRE algo: a foto é só um pedaço, e o que falta pode estar no resto da página, na próxima ou atrás de um menu
PROCURA = re.compile(r"\b(?:procur\w+|busc\w+|ach(?:a|e|ar|em)|encontr\w+|localiz\w+|cade|descobr\w+|onde (?:esta|estao|fica|ficam|tem|aparece\w*)|(?:tem|ha|existe) algum\w*|(?:ve|ver|veja|verifica\w*|confere|confira|olha|olhe) se (?:tem|ha|existe|esta|foi|ja)|qual (?:e|foi|era) [oa]|quanto (?:e|foi|custa|deu|esta)|quando (?:e|foi|vence))\b")


# perguntas que só se respondem lendo tudo
PESA = re.compile(r"\b(?:urgen\w+|importan\w+|prioridades?|relevantes?|(?:verifica\w*|confere|confira|olha|olhe|analisa|ve|passa por) (?:tod[oa]s )?(?:as|os|essas|esses|estas|estes) (?:outr[ao]s )?(?:paginas|e-?mails|itens|linhas|notificac\w+|multas|mensagens))\b")


def rotinas_de(texto):
    """{nome: pedido} do que a pessoa escreveu nos ajustes, uma por linha: «bom dia = abre o admin; abre o gmail; abre a agenda».
    O nome de uma rotina pode ser dito na TV: passo que envia, paga, publica ou apaga fica de fora."""
    d = {}
    for l in str(texto or "").splitlines()[:40]:
        nome, _, faz = l.partition("="); n = " ".join(re.findall(r"[a-z0-9]+", liso(nome))); p = [x.strip(" .,") for x in re.split(r"[;,]", faz) if x.strip(" .,") and not any(dito.search(liso(x)) for _, dito in SENSIVEIS)]
        if n and p:
            d[n] = " e ".join(p)
    return d


POSSE = re.compile(r"(?:(?:faz|faca|roda|rode|rodar|comeca|comece|inicia|inicie|executa|abre|abra|abrir) )?(?:(?:a|o|as|os) )?((?:(?:minha|meu|minhas|meus) )?(?:rotina (?:(?:de|do|da) )?)?)(.+)")


def rotina(fala, rotinas):
    """O pedido de uma rotina, se a frase é só o nome dela («Bom dia», «Rasante, bom dia», «abre meus e-mails», «faz a rotina bom dia»); senão, a frase como veio. «Abre anúncios», sem «meus» nem «rotina», pode ser um botão da tela: não é a rotina."""
    if not rotinas:
        return fala
    f = " ".join(re.findall(r"[a-z0-9]+", re.sub("^" + PEDE, "", " ".join(re.findall(r"[a-z0-9]+", liso(fala))) + " ")))
    if f in rotinas:
        return rotinas[f]
    m = POSSE.fullmatch(f); sem = lambda n: POSSE.fullmatch(n)[2] if POSSE.fullmatch(n) else n
    return next((p for n, p in rotinas.items() if m and m[1].strip() and sem(n) == m[2]), fala)


def quer_ler(fala):
    """Ela quer algo feito com o conteúdo da página («faz um resumo desta página», «o que é mais urgente aí?», «verifica as páginas»)?"""
    f = liso(fala); return bool(LER.search(f) and PAGINA.search(f) or PESA.search(f))


def quer_achar(fala):
    """Ela pediu para encontrar algo («procura a multa de março», «cadê o contrato?», «tem alguma conta vencida?»)?"""
    return bool(PROCURA.search(liso(fala)))


def site_de(url):
    """(o nome do site, se é uma pesquisa dentro dele) de um endereço que o Rasante conhece; ('', False) se não conhece."""
    if n := next((k for k, u in SITES.items() if u.rstrip("/") == str(url).rstrip("/")), ""):
        return n, False
    return next(((k, True) for k, u in [*BUSCAS.items(), ("maps", "https://www.google.com/maps/dir/")] if str(url).startswith(u)), ("", False))
BUSCAR = re.compile(PEDE + r"(?:pesquisa|pesquise|pesquisar|procura|procure|procurar|busca|busque|buscar|acha|ache|encontra|mostra|mostre)(?: (?:por|ai|para mim|pra mim))*(?: (no|na) (google maps|google|maps|mapa|youtube|mercado livre|amazon|gmail|e ?mail|drive|wikipedia|pinterest|internet)(?: por)?)? (.+?)(?: (?:no|na) (google maps|google|maps|mapa|youtube|mercado livre|amazon|gmail|e ?mail|drive|wikipedia|pinterest|internet))?")
ROTA = re.compile(PEDE + r"(?:(?:me )?(?:mostra|faz|traca|ve|abre)?(?: a| uma)? ?rota|como (?:eu )?(?:chego|chegar|vou|faco para chegar))(?: (?:de|do|da) (.+?))? (?:ate|para|pra|em|no|na)(?: (?:o|a|os|as))? (.+)")


CLICAR = re.compile(PEDE + r"(clica|clique|clicar|clicou|aperta|aperte|apertar|toca|toque|seleciona|selecione|marca|marque|abre|abra|abrir|entra|entre|vai|fecha|feche)(?: (?:em cima (?:de|do|da)|em|no|na|nos|nas|o|a|os|as|para o|para a|pro|pra|botao|link|aba|menu|campo|icone|opcao|item|de|do|da))* (.+?)(?: (?:por favor|ai|agora|para mim|pra mim))?")
ABA = re.compile(PEDE + r"(?:vai|va|ir|volta|volte|voltar|muda|mude|mudar|troca|troque|trocar|passa|passe|passar|abre|abra|abrir|entra|entre|entrar|mostra|mostre|clica|clique|me leva)(?: (?:la|de|agora|para|pra|na|no|em|a|essa|nessa))* aba(?: (?:do|da|de|dos|das|que esta|que ta|com|o|a|no|na))* (.+?)(?: (?:por favor|ai|agora|para mim|pra mim))*")


def escolher_aba(dito, abas):
    """«a aba do Refuseless» é a «Home — Refuseless», e «Hugging Face» é a «Models – Hugging Face»: basta que o que ela disse esteja no título, e numa aba só. `abas` = [(nome, …)]."""
    d = [w for w in re.findall(r"[a-z0-9]+", liso(dito)) if w not in VAZIAS]; junto = "".join(d)
    if len(junto) < 2:
        return None
    c = [a for a in abas if (p := re.findall(r"[a-z0-9]+", liso(a[0]))) and (all(any(x == w or len(w) > 3 and x.startswith(w) for x in p) for w in d) or len(junto) > 4 and any("".join(p[i:]).startswith(junto) for i in range(len(p))))]
    return c[0] if len(c) == 1 else None


TECLA = re.compile(PEDE + r"(?:aperta|aperte|apertar|pressiona|tecla|da|de)(?: (?:o|a|um|uma|tecla))* (enter|tab|esc|escape|espaco)")
DIGITAR = re.compile(PEDE + r"(?:digita|digite|digitar) (.+)")


VAZIAS = set("a o as os da de do das dos dela dele delas deles no na nos nas em um uma ao e".split())
ABRE_O_QUE_DIZ = set("abrir ver ir mostrar acessar entrar visualizar exibir detalhes".split())


FAZ_OUTRA = re.compile(r"cancel(?:a|ar|e)?|exclu(?:i|ir|a)|apag(?:a|ar|ue)|delet(?:a|ar|e)|remov(?:e|er|a)|arquiv(?:ar|e)|archive|bloque(?:ar|ia|ie)|block|desativ(?:a|ar|e)|disable|duplicar?|encerr(?:a|ar|e)|estorn(?:a|ar|e)|refund|recus(?:a|ar|e)|rejeit(?:a|ar|e)|reject|decline|reprov(?:a|ar|e)|edit(?:ar|e)?|denunci(?:ar|e)|report|ocultar?|hide")
INFINITIVO = re.compile(r"\w{2,}[aei]r")


def _faz_outra(d, p):
    """O botão começa com um verbo que ela não disse («Cancelar pedido 123» para «abre o pedido 123»)?"""
    return p[0] not in d and bool(FAZ_OUTRA.fullmatch(p[0]))


def _so_abre(nome, dito):
    """Ela mandou abrir, e o botão abre? «Faturar pedido da Bia», «Baixar pedido da Bia» e «Novo pedido da Bia» têm as palavras dela e fazem outra coisa."""
    p, d = (re.findall(r"[a-z0-9]+", liso(x)) for x in (nome, dito)); return bool(p) and (p[0] in d or p[0] in ABRE_O_QUE_DIZ or not (INFINITIVO.fullmatch(p[0]) or FAZ_OUTRA.fullmatch(p[0]) or p[0] in ("novo", "nova", "new")))


def _cabe(d, p):
    """«o pedido da Bia» é o «Abrir pedido de Bia»: as palavras que dizem algo estão todas lá, na mesma ordem («Cliente sem nota» não é «a nota do cliente»). «Baixar pedido de Bia», não: o botão faz uma coisa que ela não disse."""
    c, resto = [w for w in d if w not in VAZIAS], iter(p)
    return len(c) > 1 and all(w in resto for w in c) and not _faz_outra(d, p) and (p[0] in d or p[0] in ABRE_O_QUE_DIZ or not INFINITIVO.fullmatch(p[0]))


def escolher(dito, nomes):
    """O que ela chamou pelo nome, entre o que está na tela. `nomes` = [(nome, x, y, largura, altura)]. Só quando não há dúvida: um nome igual, ou um só que tenha todas as palavras ditas."""
    pal = lambda t: re.findall(r"[a-z0-9]+", liso(t)); d = pal(dito)
    if not d or len("".join(d)) < 2:
        return None
    igual = [n for n in nomes if pal(n[0]) == d]
    cabe = igual or [n for n in nomes if len(n[0]) <= 60 and (p := pal(n[0])) and (p[:len(d)] == d or len(d) > 1 and set(d) <= set(p) and not _faz_outra(d, p))]
    solto = not cabe; cabe = cabe or [n for n in nomes if len(n[0]) <= 60 and (p := pal(n[0])) and _cabe(d, p)]
    fora = []                                                  # um dentro do outro (o texto dentro do botão) é o mesmo alvo: vale o menor
    for n in sorted(cabe, key=lambda n: n[3] * n[4]):
        if not any(n[1] <= m[1] and n[2] <= m[2] and n[1] + n[3] >= m[1] + m[3] and n[2] + n[4] >= m[2] + m[4] for m in fora):
            fora.append(n)
    if solto and len(fora) == 1 and any(INFINITIVO.fullmatch(w) and w not in d for w in pal(fora[0][0])[1:]):      # «Pedido de Bia · Cancelar», ou o sobrenome de alguém («Bia Alencar»): conta como dúvida, e não some da conta. Sumindo, «o pedido da Ana» abria o da outra Ana
        return None
    return fora[0] if len(fora) == 1 else None


# os aplicativos do Mac têm nome em inglês no disco; ela diz o que vê na tela
NO_MAC = {"calculadora": "Calculator", "notas": "Notes", "calendario": "Calendar", "lembretes": "Reminders", "mensagens": "Messages", "contatos": "Contacts", "fotos": "Photos", "musica": "Music", "livros": "Books", "mapas": "Maps", "previa": "Preview", "pre visualizacao": "Preview", "editor de texto": "TextEdit", "bloco de notas": "TextEdit", "ajustes": "System Settings", "ajustes do sistema": "System Settings",
          "configuracoes": "System Settings", "preferencias do sistema": "System Settings", "loja": "App Store", "gravador": "Voice Memos", "gravador de voz": "Voice Memos", "relogio": "Clock", "tempo": "Weather", "bolsa": "Stocks", "casa": "Home", "atalhos": "Shortcuts", "monitor de atividade": "Activity Monitor", "gerenciador de tarefas": "Activity Monitor", "captura de tela": "Screenshot", "terminal": "Terminal", "e mail": "Mail", "dicionario": "Dictionary"}


def do_mac(pastas=("/Applications", "/Applications/Utilities", "/System/Applications", "/System/Applications/Utilities", "~/Applications")):
    """{nome: caminho} dos aplicativos do Mac, com os nomes em português dos que vêm com ele."""
    n = {}
    for p in pastas:
        for f in sorted(Path(os.path.expanduser(p)).glob("*.app")) + sorted(Path(os.path.expanduser(p)).glob("*/*.app")):
            if f.suffix == ".app" and (nome := " ".join(re.findall(r"[a-z0-9]+", liso(f.stem)))) and not re.search(r"\b(uninstall|uninstaller|desinstalar)\b", nome):
                n.setdefault(nome, str(f))
    if Path("/System/Library/CoreServices/Finder.app").exists():
        n["finder"] = n["explorador de arquivos"] = "/System/Library/CoreServices/Finder.app"
    por = {Path(v).stem: v for v in n.values()}; return {**n, **{k: por[v] for k, v in NO_MAC.items() if v in por}}


LINUX = ("/usr/share/applications", "/usr/local/share/applications", "~/.local/share/applications", "/var/lib/flatpak/exports/share/applications", "~/.local/share/flatpak/exports/share/applications", "/var/lib/snapd/desktop/applications")


def do_linux(pastas=LINUX, lingua=("pt_BR", "pt")):
    """{nome: arquivo .desktop} dos programas do Linux: o nome em português, se o programa tem, e o de sempre. Os escondidos («NoDisplay») ficam de fora."""
    n = {}
    for p in pastas:
        for f in sorted(Path(os.path.expanduser(p)).glob("*.desktop")):
            try:
                t = f.read_text(encoding="utf-8", errors="replace").split("\n[", 1)[0]
            except OSError:
                continue
            if re.search(r"^(?:NoDisplay|Hidden)\s*=\s*true", t, re.M | re.I) or not re.search(r"^Type\s*=\s*Application", t, re.M):
                continue
            for c in [*(f"Name[{x}]" for x in lingua), "Name"]:
                if (m := re.search(rf"^{re.escape(c)}\s*=\s*(.+)$", t, re.M)) and (nome := " ".join(re.findall(r"[a-z0-9]+", liso(m[1])))) and not re.search(r"\b(uninstall|desinstalar)\b", nome):
                    n.setdefault(nome, str(f))
    return n


class Programas:
    """Os programas do menu Iniciar, pelo nome. Lidos uma vez, em segundo plano."""

    def __init__(self, pastas=None):
        self.nomes, self.pronto = {}, threading.Event()
        self.pastas = pastas if pastas is not None else [Path(os.environ.get(v, "C:/x")) / "Microsoft/Windows/Start Menu/Programs" for v in ("ProgramData", "APPDATA")]
        threading.Thread(target=self._ler, daemon=True).start()

    def _ler(self):
        if sys.platform == "darwin" and all(p.suffix != ".lnk" and "Start Menu" in str(p) for p in self.pastas):
            self.nomes = do_mac(); self.pronto.set(); return
        if sys.platform.startswith("linux") and all("Start Menu" in str(p) for p in self.pastas):
            self.nomes = do_linux(); self.pronto.set(); return
        n = {}
        for p in self.pastas:
            for f in p.rglob("*.lnk") if p.exists() else ():
                nome = liso(f.stem)
                if re.search(r"[a-z0-9]", nome) and not re.search(r"\b(uninstall|desinstalar|remove|readme|help|ajuda|manual|license|setup|website)\b", nome):
                    n.setdefault(" ".join(re.findall(r"[a-z0-9]+", nome)), str(f))
        self.nomes = {**n, **{k: v for k, v in (("bloco de notas", "notepad.exe"), ("calculadora", "calc.exe"), ("paint", "mspaint.exe"), ("explorador de arquivos", "explorer.exe"), ("gerenciador de tarefas", "taskmgr.exe"), ("configuracoes", "ms-settings:"), ("configuracoes do windows", "ms-settings:"))}}
        self.pronto.set()

    def atalho(self, o_que):
        """(programa, argumentos) para onde o atalho aponta, ou None."""
        try:
            a = alvo_do_atalho(Path(o_que).read_bytes()) if str(o_que).endswith(".lnk") else None
            return (os.path.normpath(os.path.join(os.path.dirname(o_que), a[0])), a[1]) if a and not os.path.isabs(a[0]) else a      # alguns atalhos (o da Antigravity IDE) só dizem o caminho a partir da pasta deles
        except OSError:
            return None

    def achar(self, dito):
        """O programa com esse nome: igual, ou o único que tem todas as palavras ditas. Dúvida = None (a IA olha)."""
        d = " ".join(re.findall(r"[a-z0-9]+", liso(dito)))
        if not d:
            return None
        if d in self.nomes:
            return d, self.nomes[d]
        pal = set(d.split()); c = sorted((k for k in self.nomes if pal <= set(k.split())), key=len)
        if not c and len(p := d.split()) > 1 and len(p[-1]) >= 2:      # a última palavra saiu cortada: «Microsoft Ed» (17/12/2026). Só se sobrar um programa
            c = [k for k in self.nomes if set(p[:-1]) <= set(k.split()) and any(x.startswith(p[-1]) for x in k.split() if x not in p[:-1])]; return (c[0], self.nomes[c[0]]) if len(c) == 1 else None
        return (c[0], self.nomes[c[0]]) if c and (len(c) == 1 or len(c[0].split()) < len(c[1].split())) else None


def partes(fala):
    """«abre o Maps e procura padaria» → ['abre o maps', 'procura padaria']. Só corta onde começa outro verbo de comando."""
    f = " ".join(re.sub(r"[^\w\s.,@%+&/-]", " ", str(fala)).split())
    return [p.strip(" ,.") for p in re.split(r"(?:[,.]|\s+e|\s+depois|\s+ai)\s+(?=(?:e |depois |ai |entao )*(?:abr|acess|entr|vai|vamos|pesquis|procur|busc|ach|encontr|mostr|clic|apert|pression|escrev|digit|cri|sobe|desce|rol|fech|volt|maxim|tra[cç]|me )\w*\b)", f, flags=re.I) if p.strip(" ,.") and not re.fullmatch(PEDE, liso(p).strip(" ,.") + " ")]


def _limpa(q):
    return re.sub(r"^(?:por|pelo|pela|o|a|os|as|um|uma)\s+|\s+(?:por favor|para mim|pra mim|ai)$", "", q.strip(" .,"), flags=re.I).strip()


def _original(parte, achado):
    """As palavras como ela falou (com acento), a partir do trecho já sem acento."""
    p = parte.split(); lisos = [liso(x).strip(".,") for x in p]; a = achado.split()
    for i in range(len(p) - len(a) + 1):
        if lisos[i:i + len(a)] == [x.strip(".,") for x in a]:
            return " ".join(p[i:i + len(a)]).strip(" .,")
    return achado


def um(parte, programas, contexto="", navegador=False, visivel=lambda dito: None):
    """(ação, contexto novo) ou None. Ação: {"abrir": url ou caminho}, {"tecla": ...}, {"digitar": ...} ou {"clicar": o alvo}, sempre com "nome". `contexto` é o site aberto antes nesta mesma fala;
    `navegador`: a janela da frente é um navegador; `visivel(dito)`: o alvo com esse nome na tela, ou None."""
    f = " ".join(liso(re.sub(r"[^\w\s./-]", " ", parte)).replace("e-mail", "email").split()).strip(" .")
    sem = re.sub("^" + PEDE, "", f + " ").strip()
    for rx, faz, diz in ESPECIAIS:
        if rx.fullmatch(f):
            return {"especial": faz, "nome": diz}, contexto
    if (c := criar(parte)):
        return {"criar": c, "nome": "Criando o vídeo" if c["tipo"] == "video" else "Criando a imagem"}, contexto
    if sys.platform == "win32":
        for rx, faz, diz in MIDIA:
            if rx.fullmatch(sem):
                return {"especial": faz, "nome": diz}, contexto
        for rx, tecla, diz in SOM + FAIXA:
            if rx.fullmatch(sem):
                return {"tecla": tecla, "nome": diz, **({"vezes": 12 if re.search(r"\b(?:bastante|muito|bem)\b", sem) else 5} if tecla in ("VolumeUp", "VolumeDown") else {})}, contexto
    if (m := NOVA_CONVERSA.fullmatch(f)) and (m.group(1) or contexto in CONVERSA):
        quem = m.group(1) or contexto; return {"abrir": CONVERSA[quem], "nome": f"conversa nova no {quem.title()}"}, quem
    for rx, tecla, so_nav in TECLAS:
        if re.fullmatch(rx, re.sub(r" (?:por favor|ai|agora)$", "", sem)) and (navegador or not so_nav):
            return {"tecla": tecla, "nome": sem}, contexto
    if (m := ROTA.fullmatch(f)) and (contexto == "maps" or "rota" in f or "como" in f):
        de, para = (_limpa(_original(parte, x)) if x else "" for x in m.groups())
        return {"abrir": f"https://www.google.com/maps/dir/{quote_plus(de)}/{quote_plus(para)}", "nome": f"rota até {para}"}, "maps"
    if m := BUSCAR.fullmatch(f):
        onde = m.group(2) or m.group(4) or contexto; onde = MESMO.get(onde, onde); q = _limpa(_original(parte, m.group(3)))
        mostra = re.match(PEDE + r"(?:mostra|mostre|acha|ache|encontra)", f)      # «mostra os clientes» é da tela, não da internet
        if q and onde in BUSCAS and not (mostra and not (m.group(2) or m.group(4) or contexto == "maps")):
            return {"abrir": BUSCAS[onde] + quote_plus(q), "nome": f"{q} no {onde.title()}"}, onde
        return ({"clicar": a, "nome": a[0]}, "") if mostra and (a := _pelo_verbo(sem, visivel)) else None
    if (m := ABA.fullmatch(f)) and (a := visivel("aba " + m.group(1))):      # trocar de aba não precisa de IA: o nome está no alto da janela
        return {"clicar": a, "nome": a[0]}, ""
    if m := ABRIR.fullmatch(f):
        alvo = PARA_FRENTE.sub("", EM_NOVA.sub("", JA_ABERTO.sub("", re.sub(r" (?:por favor|para mim|pra mim|agora|ai|de novo)$", "", m.group(1)).strip())).strip())
        if alvo in ("navegador", "internet", "browser"):
            return {"abrir": "https://www.google.com", "nome": "navegador"}, "google"
        if re.fullmatch(r"(?:https?://)?(?:[a-z0-9-]+\.)+(?:com|br|net|org|io|app|ai|dev|gov|edu)(?:\.[a-z]{2})?(?:/\S*)?", alvo.replace(" ponto ", ".")):
            u = alvo.replace(" ponto ", "."); return {"abrir": u if u.startswith("http") else "https://" + u, "nome": u}, u
        if alvo in SITES:
            return {"abrir": SITES[alvo], "nome": alvo}, MESMO.get(alvo, alvo)
        if re.match(r"(?:abre|abra|abrir|inicia|volta|volte|voltar|traz|traga|trazer|vai|vamos)\b", re.sub("^" + PEDE, "", f)) and (p := programas.achar(alvo)):
            return {"abrir": p[1], "nome": p[0]}, ""
        if re.match(r"(?:entra|entre|entrar|acessa|acesse|acessar)\b", re.sub("^" + PEDE, "", f)) and (p := programas.achar(alvo)) and not visivel(alvo):      # «entra no meu Opera» (18/12/2026): sem nada com esse nome na tela, é o programa
            return {"abrir": p[1], "nome": p[0]}, ""
    if m := TECLA.fullmatch(f):
        return {"tecla": {"espaco": "Space"}.get(m.group(1), m.group(1).title()), "nome": m.group(1)}, contexto
    if (m := DIGITAR.fullmatch(f)) and not re.match(r"(?:(?:o|a|um|uma|meu|minha|seu|sua|isso|isto|ai|no|na|em)\b)", m.group(1)):      # «digita padaria lourdes» é ao pé da letra; «digita o meu nome» é da IA
        return {"digitar": _original(parte, m.group(1)), "nome": "Digitando"}, contexto
    if m := CLICAR.fullmatch(f):
        fecha = m.group(1).startswith("fech")                  # «fecha as rotas» é o botão «Fechar rotas», nunca o «Rotas»
        if (a := visivel(("fechar " if fecha else "") + m.group(2))) and (not re.match(r"abr|entr|vai", m.group(1)) or _so_abre(a[0], m.group(2))):
            return {"clicar": a, "nome": a[0]}, ""
    if a := _pelo_verbo(sem, visivel):
        return {"clicar": a, "nome": a[0]}, ""
    return None


MOSTRA = re.compile(r"(?:mostra|mostre|mostrar|ve|veja|ver|quero ver|me mostra) (.+)")


def _pelo_verbo(sem, visivel):
    """O botão que é a própria ordem. O que não tem volta (excluir, enviar, pagar) fica com a IA, que olha a tela antes."""
    a = _botao_da_ordem(sem, visivel); ve = a and re.match(r"(?:ver|abrir|mostrar)\b", liso(a[0]))
    return a if a and not conferir_clique(a[0], "") and (ve or MOSTRA.fullmatch(sem) or not tipo(a[0]) and not SEM_VOLTA.match(liso(a[0]))) else None


SEM_VOLTA = re.compile(r"(?:cancel|estorn|aprov|autoriz|encerr|reset|redefin|recus|rejeit|reprov|aceit|confirm|lig)ar\b")      # nota cancelada, venda estornada, ligação feita: também é com a IA


def _botao_da_ordem(sem, visivel):
    """A ordem é o próprio botão: «desativa o histórico» é o «Desativar histórico», «mostra a nota fiscal dela» é o «Ver nota fiscal». Só com o verbo no nome do botão, e as conferências do clique valem como sempre."""
    p = re.sub(r" (?:por favor|para mim|pra mim|agora|ai)$", "", sem).split()
    if len(p) < 2 or len(p) > 7:                              # uma palavra solta («entra», «fecha», «conta») pode ser com outra pessoa, e «Fechar» é também o X da janela
        return None
    for v in dict.fromkeys(("ver", "abrir", "mostrar") if MOSTRA.fullmatch(" ".join(p)) else (p[0] + "r", *(p[0][:-1] + f for f in ("ar", "er", "ir"))) if re.fullmatch(r"\w{3,}[aei]", p[0]) else ()):
        resto = p[2:] if p[:2] == ["quero", "ver"] or p[:2] == ["me", "mostra"] else p[1:]; c = [w for w in resto if w not in VAZIAS]
        if not c:
            return None
        if (a := visivel(" ".join([v, *c]))) and (q := re.findall(r"[a-z0-9]+", liso(a[0]))) and q[0] == v and len(q) <= len(c) + 4 and (len(c) > 1 or [w for w in q[1:] if w not in VAZIAS] == c):      # uma palavra só tem de ser o botão todo: «mostra a Bia» não é o «Abrir pedido de Bia»
            return a
        if v == "ver" and len(c) > 1 and (a := visivel(" ".join(c))) and [w for w in re.findall(r"[a-z0-9]+", liso(a[0])) if w not in VAZIAS] == c:      # «mostra os clientes novos» é o «Clientes novos»; com uma palavra só («mostra as rotas»), pode ser outra coisa: é da IA
            return a
    return None


_item = lambda t: [w for w in re.findall(r"[a-z0-9]+", liso(t)) if w not in VAZIAS]
GERAIS = set("site pagina programa aplicativo janela guia navegador computador celular tela menu botao link item lugar".split())      # não são nome de lista: «abre o site da Leroy» não é o menu «Sites»
APONTA = set("cima baixo lado meio topo fim final comeco inicio canto esquerda direita frente tras dentro outro outra primeiro primeira segundo segunda terceiro terceira ultimo ultima proximo proxima anterior seguinte".split())      # «o pedido de cima» está na tela dela: sair dali é perder o que ela aponta
DA_LISTA = re.compile(PEDE + r"(?:abre|abra|abrir|mostra|mostre|mostrar|entra|entre|entrar|vai|acessa|acesse|acessar|ver|veja)(?: (?:em|no|na|o|a|para o|para a|pro|pra|me|um|uma))* ([a-z]{4,}) (?:de|do|da|dos|das) (.+?)(?: (?:por favor|ai|agora|para mim|pra mim))*")


def plurais(p):
    return {p[:-2] + "oes", p + "s"} if p.endswith("ao") else {p + "es"} if p[-1] in "rz" else {p[:-1] + "is"} if re.search(r"[aeou]l$", p) else {p[:-1] + "s"} if p.endswith("il") else {p + "es"} if p.endswith("s") else {p[:-1] + "ns"} if p.endswith("m") else {p + "s"}


def da_lista(fala, visivel, nomes=()):
    """«abre o relatório de vendas», sem ele na tela mas com o menu «Relatórios»: é lá que ele está. Devolve o botão da lista, ou None. Só o plural da palavra dela («Conta» não é onde fica a conta de luz), e só se nada na tela já fala do item."""
    f = " ".join(re.findall(r"[a-z0-9]+", liso(fala))); m = DA_LISTA.fullmatch(f); item = _item(m[2]) if m else []
    if not item or len(item) > 4 or m[1] in GERAIS or APONTA & set(item) or any(dito.search(f) for _, dito in SENSIVEIS) or any(set(item) <= set(_item(n[0])) for n in nomes):
        return None
    for p in sorted(plurais(m[1])):
        if (a := visivel(p)) and re.fullmatch(p + r"(?: \d+)?", " ".join(re.findall(r"[a-z0-9]+", liso(a[0])))):      # «Pedidos 3»: o contador não muda o nome
            return a
    return None


def na_lista(fala, visivel):
    """Na lista que acabou de abrir, o item que ela pediu: o nome inteiro («Abrir pedido de Bia») ou só o item, igual («Vendas»)."""
    m = DA_LISTA.fullmatch(" ".join(re.findall(r"[a-z0-9]+", liso(fala))))
    if not m:
        return None
    a = visivel(f"{m[1]} {m[2]}") or (v if (v := visivel(m[2])) and _item(v[0]) == _item(m[2]) else None)
    return a if a and _so_abre(a[0], f"{m[1]} {m[2]}") and not conferir_clique(a[0], "") and not tipo(a[0]) else None


def clique_em(fala):
    """O nome que ela mandou clicar, com as palavras dela, quando a fala é só isso."""
    p = partes(fala); m = len(p) == 1 and CLICAR.fullmatch(" ".join(liso(re.sub(r"[^\w\s./-]", " ", p[0])).split()).strip(" ."))
    return _original(p[0], m.group(2)) if m and not m.group(1).startswith("fech") else None


DE_PONTA = set("agora ai la entao vai vamos volta volte voltar rola role rolar sobe subir suba desce descer desca puxa leva joga a o na no pagina tela lista feed para pra pro ate ao tudo todo toda topo comeco inicio fim final rodape cima baixo mesmo por favor rasante".split())


def de_ponta(fala):
    """«Agora pra cima, tudo, tudo»: o topo de uma vez, sem IA. (a tecla, o nome) ou None."""
    p = re.findall(r"[a-z0-9]+", liso(fala)); s = set(p)
    if not p or len(p) > 12 or s - DE_PONTA or not s & {"tudo", "todo", "toda"}:
        return None
    sobe, desce = bool(s & {"cima", "sobe", "subir", "suba", "topo", "comeco", "inicio"}), bool(s & {"baixo", "desce", "descer", "desca", "fim", "final", "rodape"})
    return None if sobe == desce else ("Ctrl+Home", "Topo") if sobe else ("Ctrl+End", "Fim")


MAIS = re.compile(PEDE + r"(?:so )?(?:(rola|role|rolar|desce|descer|sobe|subir|vai|passa|diminui|diminuir|aumenta|aumentar|abaixa|abaixar) )?(?:(?:a|o) (?:tela|pagina|volume|som) )?(?:so )?mais(?: (?:um|uma|pouco|pouquinho|bocado|vez|ainda|ai|so|para|pra|baixo|cima))*|" + PEDE + r"(?:de novo|outra vez|mais uma vez|continua(?: (?:rolando|descendo|subindo|passando))?)")
CONTRA = {"desce": "cima", "descer": "cima", "sobe": "baixo", "subir": "baixo"}


OUTRA_VEZ = re.compile(r"(?:(?:entra|entre|entrar|clica|clique|clicar|tenta|tente|tentar|aperta|aperte|toca|toque|abre|vai|faz)(?: (?:ali|ai|la|nele|nela|nisso|isso|nesse|nessa|no mesmo|lugar|botao|pra mim|para mim))* )(?:de novo|outra vez|novamente|mais uma vez)(?: (?:ali|ai|la|nele|nela|nisso|no mesmo|lugar|botao|por favor))*")


CRIAR = re.compile(PEDE + r"(?:me )?(?:cria|crie|criar|gera|gere|gerar|faz|faca|fazer|desenha|desenhe|desenhar|monta|monte|inventa|produz|produza)(?: (?:pra mim|para mim|ai))? (?:um|uma|o|a)? ?(imagem|foto|figura|ilustracao|desenho|arte|video|animacao|clipe)(?: (vertical|horizontal|quadrad[ao]|(?:para|pra|pro) (?:o )?(?:story|stories|reels?|celular|feed|instagram)))?(?: (?:de|do|da|dos|das|com|mostrando|sobre|em que|onde|que mostre))? (.{3,})")
FORMATO = {"vertical": "9:16", "story": "9:16", "stories": "9:16", "reels": "9:16", "reel": "9:16", "celular": "9:16", "quadrada": "1:1", "quadrado": "1:1", "feed": "1:1", "instagram": "1:1", "horizontal": "16:9"}


SO_O_QUE_E = re.compile(r"(?:(?:uma?|a|o|minha|meu|essa|esse|para|pra|pro|para o|para a) )?(?:thumb\w*|tambi\w*|capa|logo\w*|banner|post|posts|postagem|story|stories|convite|cartaz|flyer|panfleto|perfil|fundo|papel de parede|exemplo|stand)(?: (?:e meio|aqui|ai|(?:para|pra|pro) .*))?")


def criar(fala):
    """«Cria uma imagem de uma ave sobre a cidade» → {"tipo", "texto" com as palavras dela, "formato"}, ou None. «Faz uma foto da tela» é print, não arte."""
    fala = enxuga(fala); f = " ".join(re.findall(r"[a-z0-9]+", liso(fala))); m = CRIAR.fullmatch(f)
    if not m or re.match(r"(?:d[aeo]s?t?[ae]? |dess[ae] )?(?:tela|pagina|janela|isso|disso|daqui)\b", m[3]):
        return None
    if SO_O_QUE_E.fullmatch(m[3]):                                # «cria uma imagem de thumbnail»: diz para que serve, não o que mostra. Quem acha o assunto (na conversa, na tela) é a IA
        return None
    tipo = "video" if m[1] in ("video", "animacao", "clipe") else "imagem"; forma = next((v for k, v in FORMATO.items() if m[2] and k in m[2].split()), "16:9")
    return {"tipo": tipo, "texto": _original(str(fala), m[3]), "formato": forma}


def outra_vez(fala):
    """«Agora entra de novo», «clica ali de novo»: o mesmo botão de agora há pouco (quatro vezes em dez minutos no uso real de 17/12/2026, cada uma com uma volta da IA)."""
    return bool(OUTRA_VEZ.fullmatch(" ".join(re.findall(r"[a-z0-9]+", liso(enxuga(fala))))))


def quer_mais(fala):
    """«Mais um pouco», «rola mais», «de novo»: repetir o último movimento. Devolve o que ela disse de rumo (verbo, «cima» ou «baixo», '' se nada), ou None."""
    f = " ".join(re.findall(r"[a-z0-9]+", liso(fala))); m = MAIS.fullmatch(f)
    return None if not m else "cima" if f.endswith("cima") else "baixo" if f.endswith("baixo") else m[1] or ""


# o que se diz antes e depois de mandar: «beleza, agora…», «isso, entra no…», «…, olha», «…na verdade». «Não» fica: muda o sentido
ANTES = re.compile(r"^\W*(?:(?:muito bem|ta bom|tudo bem|por favor|fala\W+rasante|beleza|isso|ta|aqui|otimo|perfeito|pronto|ok|okay|certo|bom|legal|show|boa|tranquilo|agora|entao|ai|dai|e|rasante|vamos la)\b\W*)+")
DEPOIS = re.compile(r"(?:\W+(?:olha|ne|na verdade|viu|entendeu|obrigad[oa]|por favor|por gentileza|beleza|ta bom|ta))+\W*$")
AO_PE_DA_LETRA = re.compile(r"\b(?:digit|escrev|pesquis|procur|busc|ach|encontr|mand|diz|fala que)\w*")      # o que vem depois é texto dela: não se apara


def enxuga(fala):
    """A ordem sem o que se fala em volta. Só encurta pelas pontas, com as palavras dela intactas; se não sobra nada («beleza», «isso, obrigado»), volta como veio."""
    t = str(fala); l = liso(t)
    if len(l) != len(t):
        return t
    i = m.end() if (m := ANTES.match(l)) else 0; resto = l[i:]
    j = len(l) if AO_PE_DA_LETRA.search(resto) or not (m := DEPOIS.search(resto)) else i + m.start()
    return t[i:j].strip() if len(re.findall(r"\w+", t[i:j])) and t[i:j].strip() else t


def ler(fala, programas, navegador=False, visivel=lambda dito: None):
    """([ações], resto da fala que é da IA). Um site aberto e logo pesquisado vira um endereço só."""
    if (curta := enxuga(fala)) != str(fala):                   # sem o enfeite, é uma ordem inteira? Senão, a IA recebe a fala como veio
        a, resto = ler(curta, programas, navegador, visivel)
        return (a, resto) if a and not resto else _ler(fala, programas, navegador, visivel)
    return _ler(fala, programas, navegador, visivel)


def _ler(fala, programas, navegador, visivel):
    fala = re.sub(r"\b[Mm](?:[Ee][Pp][Ss]?|apes)\b", "Maps", str(fala))      # «Procura a padaria no MEPS» (17/12/2026)
    if p := de_ponta(fala):
        return [{"tecla": p[0], "nome": p[1]}], ""
    feitas, contexto = [], ""; lista = partes(fala)
    for i, p in enumerate(lista):
        r = um(p, programas, contexto, navegador or bool(feitas and str(feitas[-1].get("abrir", "")).startswith("http")), (lambda dito: None) if feitas else visivel)      # o que está na tela só vale para a primeira ação
        if r is None or feitas and "clicar" in feitas[-1] or feitas and "abrir" in feitas[-1] and "abrir" not in r[0]:      # depois de um clique, ou de abrir algo, é preciso ver a tela nova
            return feitas, " e ".join(lista[i:])
        a, novo = r
        if feitas and contexto and novo == contexto and str(a.get("abrir", "")).startswith("http") and feitas[-1].get("abrir") in SITES.values():
            feitas[-1] = a
        else:
            feitas.append(a)
        contexto = novo
    return feitas, ""


def abrir(o_que):
    """Site: no navegador padrão. Programa: o atalho do menu Iniciar. Nunca com argumento vindo de fora."""
    if sys.platform.startswith("linux"):                       # o site, pelo navegador padrão; o programa, pelo arquivo .desktop dele, sem argumento nenhum
        if re.match(r"https?://", o_que):
            subprocess.Popen(["xdg-open", o_que], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); return
        if not (o_que.endswith(".desktop") and os.path.isabs(o_que) and os.path.isfile(o_que)):
            raise ValueError("não abro isso")
        import shutil                                          # aqui, e não no topo: o celular importa este arquivo fingindo não ser Windows, e o shutil não aguenta
        id_ = os.path.basename(o_que)[:-8]
        subprocess.Popen(["gio", "launch", o_que] if shutil.which("gio") else ["gtk-launch", id_], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); return
    if sys.platform == "darwin":
        if not re.match(r"https?://", o_que) and not (o_que.endswith(".app") and os.path.isabs(o_que)):
            raise ValueError("não abro isso")
        subprocess.Popen(["/usr/bin/open", o_que]); return
    if re.match(r"https?://", o_que) or o_que.endswith((".lnk", ".exe")) or o_que == "ms-settings:":
        os.startfile(o_que) if not o_que.endswith(".exe") else subprocess.Popen([o_que])
    else:
        raise ValueError("não abro isso")


CONHECIDOS = {re.sub(r"^https?://(?:www\.)?", "", u).split("/")[0] for u in [*SITES.values(), *BUSCAS.values()]}
DE_FABRICA, CONFIAVEIS = dict(SITES), frozenset(CONHECIDOS)


def meus_sites(aprendidos, escritos, ditos=None):
    """Os nomes que abrem site: os de fábrica, os que ele aprendeu e, por cima, os que ela ensinou falando e os que ela escreveu. Só o site que ELA escreveu abre qualquer página sem perguntar; o aprendido, só o endereço dele."""
    global SITES, CONHECIDOS
    SITES, CONHECIDOS = {**aprendidos, **DE_FABRICA, **(ditos or {}), **escritos}, set(CONFIAVEIS) | {dominio(u)[0] for u in escritos.values()}


GOOGLE = {f"{x}.google.com" for x in ("docs", "sheets", "slides", "meet", "keep", "contacts", "maps", "news", "play", "photos", "drive", "mail", "calendar", "translate", "gemini")}
# o segundo nome que faz parte do final do endereço (casa.com.br, casa.arq.br, casa.co.uk)
FINAL = set("com net org gov edu co ac adv app arq art blog dev eco eng esp etc far fot imb ind inf jor jus leg log med mil mus nom not ntr odo ppg pro psc psi rec seg srv tec tur tv vet wiki".split())


def dominio(url):
    """(endereço inteiro, o domínio que alguém registrou) ou None, se o endereço tenta enganar (nome de usuário na frente). «leroymerlin.com.br.mau.com» é de quem tem mau.com."""
    m = re.fullmatch(r"https?://([a-z0-9-]+(?:\.[a-z0-9-]+)*)(:\d{1,5})?(?:[/?#]\S*)?", str(url), re.I)
    if not m:
        return None
    casa = m.group(1).lower().removeprefix("www."); p = casa.split("."); n = 3 if len(p) >= 3 and len(p[-1]) == 2 and p[-2] in FINAL else 2; porta = "" if m.group(2) in (None, ":443", ":80") else m.group(2)
    n = len(p) if len(p) == 4 and all(x.isdigit() for x in p) else n      # endereço por número é inteiro: 192.168.0.1 e 10.0.0.1 não são o mesmo «0.1»
    return casa + porta, ".".join(p[-n:]) + porta


# o que muda no endereço quando só se troca de página, de busca ou de filtro
VE = set("p pg page pagina q query busca search s offset start limit ordem order sort filtro filter ano mes year month tab aba per_page tamanho".split())


def so_mostra(url, atual):
    """É a MESMA página que já está aberta, só em outra folha, busca ou filtro («/autuacoes?p=2»)? Qualquer outro endereço do site pode fazer alguma coisa só de abrir («/conta/encerrar»): para lá se vai pelos links, que se conferem pelo nome."""
    limpo = lambda u: re.sub(r"^(?:https?://)?(?:www\.)?", "", str(u).strip(), flags=re.I); casa = lambda u: limpo(u).split("#")[0].split("?")[0].rstrip("/").lower()
    if not atual or casa(url) != casa(atual):
        return False
    q = lambda u: dict(parse_qsl(limpo(u).split("#")[0].partition("?")[2], keep_blank_values=True)); de, para = q(atual), q(url)
    mudou = {k for k in de.keys() | para.keys() if de.get(k) != para.get(k)}; rota = lambda u: limpo(u).partition("#")[2] if limpo(u).partition("#")[2].startswith(("/", "!")) else ""
    return {k.lower() for k in mudou} <= VE and all(re.fullmatch(r"[\w .,@+%-]{0,80}", para.get(k, "")) for k in mudou) and rota(atual) == rota(url) and not (str(atual).lower().startswith("https:") and str(url).lower().startswith("http:"))


# finais de endereço em que o nome falado basta («abre a Leroy Merlin»). Nos outros, ela diz o endereço ou responde à pergunta: «cliente.xyz» não é o cliente dela
COMUM = re.compile(r"\.(?:com|net|org|io|app|ai|dev|co|me|tv)(?:\.br)?|\.(?:gov|edu|jus|leg|mil|adv|arq|eng|blog|art|ind|med)\.br|\.br")


def site_livre(url, fala):
    """O endereço que a IA quer abrir: pode sem perguntar se é site conhecido, ou se a pessoa disse o nome dele (o registrado, não uma parte qualquer). O resto, pergunta: um texto na tela podia estar pedindo."""
    d = dominio(url)
    if not d:
        return False
    casa, reg = d
    if re.search(r"[?&#=][^?&#]*https?(?::|%3a)", str(url), re.I) and not re.search(r"https?(?::|%3a)", str(fala), re.I):      # um site conhecido que leva a outro («google.com/url?q=…»): quem manda é o outro
        return False
    if casa == "gov.br" or casa.endswith(".gov.br"):           # só o governo registra
        return True
    if casa in CONHECIDOS or casa in GOOGLE:
        return not re.search(r"/forms?/|formresponse", str(url), re.I) or "formulario" in liso(fala)      # um formulário de alguém já vem preenchido e envia sozinho
    if reg in liso(fala).replace(" ponto ", ".").replace(" ", "\n").split("\n"):
        return True
    nome, p = reg.split(".")[0].replace("-", ""), re.findall(r"[a-z0-9]+", liso(fala))
    if nome in COMUNS or nome in "e em um uma isso este esta ai la ver site pagina abre abrir pode sim".split():      # «a», «para», «ver»: só se ela disse o endereço
        return False
    return ":" not in reg and COMUM.fullmatch(reg[reg.index("."):] if "." in reg else "") is not None and any("".join(p[i:j]) == nome for i in range(len(p)) for j in range(i + 1, min(len(p), i + 5) + 1))
