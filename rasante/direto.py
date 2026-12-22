"""Rota, música e Bluetooth no celular, sem IA: as palavras dela viram a ordem que o próprio Android já sabe cumprir. No uso dele (18 a 21/12/2026), ligar o Bluetooth no carro levava de 12 a 18 s; pôr música, de 10 a 14 s; a rota, de 3 a 8 s.
Só vale o que ela disse: a IA não consegue mandar um `Direto`. O que não for óbvio fica para a IA, como sempre."""
import re
from difflib import SequenceMatcher
from urllib.parse import quote, unquote
from . import oracoes
from .travas import liso


class Direto(str):
    """Uma ordem destas. O tipo é a prova de que saiu daqui, das palavras dela, e não de uma linha escrita pela IA."""


TOCADORES = {"spotify": "com.spotify.music", "youtube music": "com.google.android.apps.youtube.music", "deezer": "deezer.android.app", "amazon music": "com.amazon.mp3", "apple music": "com.apple.android.music", "tidal": "com.aspiro.tidal"}
_APP = "(" + "|".join(TOCADORES) + ")"
COMECO = re.compile(r"^(?:(?:e|ai|aqui|agora|depois|entao|ja|tambem|por favor|ok|otimo|otima|beleza|pode|me|rasante) )+")
FIM = re.compile(r"(?: (?:por favor|pra mim|para mim|tambem|ai|agora|de novo|ja|obrigado|obrigada))+$")
POE = r"(?:coloca|coloque|colocar|bota|bote|botar|poe|ponha|por|liga|ligue|ligar|ativa|ative|ativar|toca|toque|tocar|solta|solte|inicia|inicie|da play em|da play na|da um play na)"
MUSICA = re.compile(rf"{POE} (?:(?:uma|a|as|alguma|umas|minha|minhas) )?(?:musicas?|som|playlist)(?: (?:no|do|pelo|la no) {_APP})?|(?:da|dar|de) (?:um )?play (?:na musica|(?:no|do) {_APP})|{POE} (?:o )?{_APP}(?: (?:pra|para) tocar)|(?:continua|continue)(?: com)? a musica(?: (?:no|do) {_APP})?")
BLUETOOTH = re.compile(r"(?:(?:liga|ligue|ligar|ativa|ative|ativar) (?:o |meu |o meu )?bluetooth(?: (?:do celular|pra mim|para mim))?)(?:(?: e)?(?: (?:conecta|conecte|conectar|coloca|coloque|liga|ligue|poe))?(?: ele)? (?:no|na|em|com o|com a|ao) (.{2,30}))?|(?:conecta|conecte|conectar) (?:o )?bluetooth(?: (?:no|na|em|com o|com a|ao) (.{2,30}))")
IR = r"(?:leva|leve|navega|navegue|navegar|rotaciona|rotacione|rotacionar|roteiriza)"
MAPA = r"(?:maps|google maps|mapa|gps|waze)"
ALVO = r"(?:(?:ate|para|pra|pro) )(?:(?:o|a|os|as) )?(.{3,120})"
NAVEGA = (re.compile(rf"{IR} {ALVO}"), re.compile(rf"(?:coloca|coloque|colocar|bota|bote|poe|ponha|abre|abra|liga|ligue)(?: (?:o|no|meu|a))*(?: {MAPA})(?: (?:pra|para))? (?:rotacionar|navegar|ir) {ALVO}"),
          re.compile(rf"(?:coloca|coloque|colocar|bota|bote|poe|ponha|abre|abra)(?: (?:o|no|meu|a))* {MAPA} {ALVO}"), re.compile(rf"(?:coloca|coloque|colocar|bota|bote|poe|ponha)(?: (?:a )?navegacao| (?:pra|para) (?:rotacionar|navegar))? {ALVO} (?:no|pelo|com o) {MAPA}"),
          re.compile(rf"(?:coloca|coloque|bota|bote|poe|ponha) (?:(?:a )?navegacao|(?:pra|para) (?:rotacionar|navegar)) {ALVO}"))
ROTA = re.compile(rf"(?:(?:coloca|coloque|bota|bote|poe|ponha|traca|trace|tracar|faz|faca|fazer|mostra|mostre|ve|abre|quero|preciso de) )?(?:a |uma )?rota {ALVO}?(?: (?:no|pelo) {MAPA})?".replace("{3,120})?", "{3,120}?)"))      # só mostra o caminho: quem começa é ela
VAGO = re.compile(r"\b(?:ele|ela|eles|elas|esse|essa|este|esta|isso|isto|aquele|aquela|dele|dela|endereco|enderecos|casa|trabalho|servico|escritorio|la|aqui|ali|mim|tela|conversa|mensagem|whatsapp|mandou|mandaram|frente|tras|lado|inicio|comeco|topo|fim|final|pagina|aba|menu|perfil|configuracoes|ajustes|loja|site|aplicativo|app|foto|video|instagram|youtube|facebook|google|proxim[oa]|mais perto|perto|e (?:me )?(?:diz|fala|avisa|manda|liga|toca|coloca)"
                  r"|notificacao|notificacoes|mensagens|conversas|fotos|videos|comentarios?|pedidos?|carrinho|entrada|listas?|feed|stories|status|telas|abas|menus|paginas|apps|aplicativos|contatos?|arquivos?|documentos?|amanha|mais tarde|daqui a|mais barat\w*|mais caro|favoritos|pagamentos|historico|busca|pesquisa|faturas?)\b")      # «para ele», «esse endereço que ela mandou», «casa»: quem descobre onde é, é a IA
OBJETO = re.compile(r"(?<!rua) (?:o|a|os|as|um|uma) [a-z]{3,}|^(?:ver|saber|olhar|conferir|buscar|procurar|achar)\b")      # «leva para o João o contrato», «abre o mapa para ver o trânsito»: não é nome de lugar
OUTRA_NO_NOME = re.compile(r"\b(?:coloca|coloque|colocar|bota|bote|botar|poe|ponha|liga|ligue|ativa|ative|toca|toque|tocar|solta|solte|inicia|inicie|leva|leve|navega|navegue|abre|abra|conecta|conecte|rota|me)\b")      # «no Uconnect e põe uma música»: isso não é o nome do aparelho


def _limpa(fala):
    f = " ".join(re.sub(r"[^\w\s]", " ", liso(fala)).split())
    while (g := FIM.sub("", COMECO.sub("", f + " ").strip())) != f:
        f = g
    return f


def _do_jeito_dela(fala, trecho):
    """O nome do lugar com os acentos, as vírgulas e o número como ela disse."""
    pal = [(m.start(), m.end(), liso(m[0])) for m in re.finditer(r"\w+", str(fala))]; quer = trecho.split()
    for i in range(len(pal) - len(quer), -1, -1):
        if [w for *_, w in pal[i:i + len(quer)]] == quer:
            return str(fala)[pal[i][0]:pal[i + len(quer) - 1][1]]
    return trecho


def um(parte, apps=()):
    """Uma ordem só → {"abrir": Direto, "nome": o que a etiqueta mostra}, ou None. `apps`: os pacotes instalados."""
    f = _limpa(parte)
    if (m := ROTA.fullmatch(f)) and not (VAGO.search(m[1]) or OBJETO.search(m[1])):
        onde = _do_jeito_dela(parte, m[1]); return {"abrir": Direto("rasante:rota?q=" + quote(onde)), "nome": f"a rota até {onde}"[:40]}
    if m := BLUETOOTH.fullmatch(f):
        com = FIM.sub("", (m[1] or m[2] or "").strip())
        if OUTRA_NO_NOME.search(com):
            return None
        return {"abrir": Direto("rasante:bluetooth?com=" + quote(com)), "nome": f"Bluetooth em {com}" if com else "Bluetooth"}
    if m := MUSICA.fullmatch(f):
        app = next((g for g in m.groups() if g), ""); pacote = TOCADORES.get(app, "") or next((p for p in TOCADORES.values() if p in apps), "")
        return {"abrir": Direto("rasante:tocar?app=" + quote(pacote)), "nome": "a música"} if pacote and (not app or pacote in apps) else None
    for rx in NAVEGA:
        if (m := rx.fullmatch(f)) and not (VAGO.search(m[1]) or OBJETO.search(m[1])):
            onde = _do_jeito_dela(parte, m[1]); waze = "waze" in f and "com.waze" in apps
            return {"abrir": Direto(("rasante:waze?q=" if waze else "rasante:navegar?q=") + quote(onde)), "nome": f"o caminho até {onde}"[:40]}
    return None


OUTRA = re.compile(r"(?:\s*,|\s+e|\s+depois)+\s+(?=(?:me\s+)?(?:lev[ae]|navegu?[ae])\b)", re.I)      # «…e me leva para o Mineirão»: começa outra ordem
ORDEM = ("bluetooth", "tocar", "rota", "waze", "navegar")            # o Bluetooth abre uma tela, e a rota tem de ficar por cima no fim


def ler(fala, apps=()):
    """A frase inteira, com uma ou várias ordens destas: «coloca o Maps para a Rua Tal, liga o Bluetooth no Uconnect e põe uma música». Se uma parte não é daqui, nenhuma é: a IA faz tudo, na ordem dela."""
    ps = [x for *_, t in oracoes.partes(str(fala)) for x in OUTRA.split(t) if x.strip()] or [str(fala)]; inteira = um(fala, apps)
    if inteira and (len(ps) < 2 or qual(inteira["abrir"]) in ("bluetooth", "tocar")):      # «rota para a Rua Tal e depois liga o Bluetooth» não é o nome de uma rua
        return [inteira]
    feitas = [um(p, apps) for p in ps]
    if len(ps) < 2 or not all(feitas) or len({qual(a["abrir"]) for a in feitas}) < len(feitas):
        return []
    return sorted(feitas, key=lambda a: ORDEM.index(qual(a["abrir"])))


def qual(d):
    return str(d).partition(":")[2].partition("?")[0]


def dado(d):
    return unquote(str(d).partition("=")[2])


def parecido(dito, nome):
    """«Connect», «UK Connect» → «Uconnect»: o nome do aparelho como o transcritor o ouviu. O texto do item pode trazer mais coisa depois do nome («Uconnect Conectado para áudio»)."""
    a, p = "".join(re.findall(r"[a-z0-9]+", liso(dito))), re.findall(r"[a-z0-9]+", liso(nome))[:5]; return max((SequenceMatcher(None, a, "".join(p[:k])).ratio() for k in range(1, len(p) + 1)), default=0.0) if len(a) > 2 else 0.0
