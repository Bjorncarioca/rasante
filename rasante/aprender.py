"""O que ele aprende sozinho, NESTA máquina, para ela não precisar preencher nada: os sites que ela usa, com o nome que ela fala; as rotinas que ela já tem sem perceber; e o que ela ensina falando («lembra que…», «cria a rotina reunião…»).
Do navegador lê só endereço, título e hora, direto do arquivo, sem cópia. Banco, página de entrar em conta, link de passagem e o modo anônimo ficam de fora. Nada sai do computador."""
import base64, collections, datetime as dt, os, re, sqlite3, sys, threading, time
from pathlib import Path
from urllib.parse import quote, urlsplit
from .caderno import _gravar, _ler, sem_segredo
from . import reflexos
from .abertos import limpo
from .reflexos import dominio, partes as comandos_em
from .travas import SENSIVEIS, liso, sem_perguntar

DIAS = 45
ZERO = dt.datetime(1601, 1, 1, tzinfo=dt.timezone.utc)
# de onde ela veio parar na página: quadro dentro de outra página e aba que o navegador reabriu sozinho não são escolha dela
SOZINHO = (3, 4, 8)
PASSAGEM = re.compile(r"^(?:accounts?|auth\d*|login|logins?|sso|signin|id|clerk|oauth2?|secure|c|l|t|go|link|click|track\w*|redir\w*|faq|help|support|ajuda|explore|status|cdn|static)\.|^(?:fb\.me|c\.gle|t\.co|bit\.ly|goo\.gl|lnkd\.in|wa\.me|youtu\.be|t\.me)$|(?:trycloudflare\.com|ngrok(?:-free)?\.(?:io|app|dev)|\.local|localhost)$|^[\d.]+$|^$")
RESERVADO = re.compile(r"\b(?:banco\w*|\w*bank\w*|nubank|itau|bradesco|santander|caixa|bb|inter|sicoob|sicredi|c6|btg\w*|safra|picpay|mercadopago|pagseguro|pagbank|infinitepay|stone|paypal|wise|asaas|binance|bet\w*|\w*bet|cassino|casino|porn\w*|xvideos|xnxx|xhamster|redtube|sex\w*|onlyfans|tinder|badoo)\b")
ENTRAR = re.compile(r"\b(?:entrar|login|log in|sign in|signin|signing in|fazer login|acesse sua conta|logout|sair)\b")
# sites que muita gente usa e cujo nome não se tira do endereço
CONHECIDOS = {"mail.zoho.com": "Zoho Mail", "meet.google.com": "Meet", "docs.google.com": "Documentos Google", "search.google.com": ("Search Console", "https://search.google.com/search-console"), "business.facebook.com": "Gerenciador de Negócios", "adsmanager.facebook.com": "Gerenciador de Anúncios",
              "elevenlabs.io": "Eleven Labs", "openrouter.ai": "Open Router", "dash.cloudflare.com": "Cloudflare", "hpanel.hostinger.com": "Hostinger", "mail.hostinger.com": "E-mail da Hostinger", "outlook.live.com": "Outlook", "outlook.office.com": "Outlook", "teams.microsoft.com": "Teams", "web.telegram.org": "Telegram",
              "www.tiktok.com": "TikTok", "ads.tiktok.com": "TikTok Ads", "ads.google.com": "Google Ads", "analytics.google.com": "Google Analytics", "open.spotify.com": "Spotify", "www.notion.so": "Notion", "supabase.com": "Supabase", "vercel.com": "Vercel", "www.figma.com": "Figma", "trello.com": "Trello", "x.com": "X"}
# rotinas que se entendem pelo nome: o assunto → (como ela chama, o que entra nele)
ASSUNTOS = [("meus e-mails", re.compile(r"^(?:mail\.|webmail\.|outlook\.)")), ("meus anúncios", re.compile(r"^(?:adsmanager\.facebook|business\.facebook|ads\.(?:google|tiktok|x)|www\.facebook\.com/adsmanager)")), ("minhas redes", re.compile(r"^(?:www\.)?(?:instagram|facebook|tiktok|linkedin|x|threads|pinterest)\.(?:com|net)$")),
            ("minhas automações", re.compile(r"n8n|^(?:www\.)?(?:make|zapier)\.com")), ("minhas IAs", re.compile(r"^(?:www\.)?(?:claude\.ai|chatgpt\.com|gemini\.google\.com|elevenlabs\.io|openrouter\.ai|perplexity\.ai|notebooklm\.google\.com)$")), ("minha reunião", re.compile(r"^(?:meet\.google|calendar\.google|teams\.microsoft|\w*\.?zoom\.us)"))]
BUSCADOR = re.compile(r"^(?:www\.)?(?:google\.[\w.]+|bing\.com|duckduckgo\.com|search\.yahoo\.com|ecosia\.org|search\.brave\.com)$")
GENERICO = set("workflows workflow home inicio inbox dashboard painel pesquisa pesquisar perfil configuracoes settings overview feed app site blog e-book ebook loja menu welcome bem-vindo".split())
BONITO = {"gmail": "Gmail", "youtube": "YouTube", "chatgpt": "ChatGPT", "github": "GitHub", "linkedin": "LinkedIn", "whatsapp web": "WhatsApp Web"}
PASSO_RUIM = re.compile(r"log ?in|log ?out|sign|oauth|auth|callback|redirect|consent|\.\w{2,5}$|\d{5}|[^/]{32}", re.I)


# ── o que o navegador sabe ──
def historicos(casa=os.environ):
    """Os arquivos de histórico dos navegadores desta pessoa (os de motor Chromium), um por perfil."""
    a, l = Path(casa.get("APPDATA", "C:/x")), Path(casa.get("LOCALAPPDATA", "C:/x")); m = Path(casa.get("HOME", "/x")) / "Library/Application Support"
    c = Path(casa.get("XDG_CONFIG_HOME") or Path(casa.get("HOME", "/x")) / ".config")      # Linux
    raiz = [m / x for x in ("Google/Chrome", "Microsoft Edge", "BraveSoftware/Brave-Browser", "Vivaldi", "com.operasoftware.OperaGX", "com.operasoftware.Opera", "Arc/User Data")] if sys.platform == "darwin" else [c / x for x in ("google-chrome", "chromium", "BraveSoftware/Brave-Browser", "microsoft-edge", "vivaldi", "opera")] if sys.platform.startswith("linux") else [a / "Opera Software/Opera GX Stable", a / "Opera Software/Opera Stable", l / "Google/Chrome/User Data", l / "Microsoft/Edge/User Data", l / "BraveSoftware/Brave-Browser/User Data", l / "Vivaldi/User Data"]
    return [p for r in raiz if r.exists() for p in [r / "History", *sorted(r.glob("Default/History")), *sorted(r.glob("Profile */History"))] if p.is_file()]


def visitas(arquivo, agora=None, dias=DIAS):
    """[(quando, endereço, título)] das páginas que ela abriu. O navegador aberto segura o arquivo: lê por cima, sem travar e sem copiar; pego no meio de uma gravação, fica para a próxima vez."""
    agora = agora or dt.datetime.now(dt.timezone.utc); desde = int((agora - dt.timedelta(days=dias) - ZERO).total_seconds() * 1e6)
    try:
        b = sqlite3.connect("file:" + quote(Path(arquivo).as_posix()) + "?mode=ro&immutable=1", uri=True)
        try:
            return [((ZERO + dt.timedelta(microseconds=q)).astimezone(), u, t or "") for q, u, t in b.execute(
                f"select v.visit_time,u.url,u.title from visits v join urls u on u.id=v.url where v.visit_time>? and (v.transition&255) not in {SOZINHO} and u.url like 'https://%' order by 1", (desde,))]
        finally:
            b.close()
    except sqlite3.Error:
        return []


def icones(lugares):
    """{lugar: desenho} dos sites dados, do que o navegador dela já guardou para as abas. Nada sai para a internet, e só se procura o que ela mesma pôs no cofre."""
    falta, achou = [x for x in dict.fromkeys(lugares) if re.fullmatch(r"[a-z0-9.:-]+", x)], {}
    try:
        arquivos = [f.with_name("Favicons") for f in historicos()]
    except OSError:                                           # sem desenho, a conta aparece com a inicial
        arquivos = []
    for f in arquivos:
        if not falta or not f.is_file():
            continue
        try:
            b = sqlite3.connect("file:" + quote(f.as_posix()) + "?mode=ro&immutable=1", uri=True)
            try:
                for x in list(falta):
                    for casa in (x, "www." + x, "accounts." + x, "login." + x, "app." + x):      # a faixa usa o índice: varrer o arquivo inteiro com «like» demora
                        r = b.execute("select b.image_data from icon_mapping m join favicon_bitmaps b on b.icon_id=m.icon_id where m.page_url>=? and m.page_url<? and length(b.image_data) between 60 and 60000 order by abs(b.width-64) limit 1", (f"https://{casa}/", f"https://{casa}0")).fetchone()
                        if r and (t := "png" if r[0][:4] == b"\x89PNG" else "jpeg" if r[0][:2] == b"\xff\xd8" else ""):
                            achou[x] = f"data:image/{t};base64," + base64.b64encode(r[0]).decode(); falta.remove(x); break
            finally:
                b.close()
        except sqlite3.Error:
            continue
    return achou


def _serve(casa):
    return not PASSAGEM.search(casa) and not RESERVADO.search(re.sub(r"[.-]", " ", casa))


def _pal(t):
    return " ".join(re.findall(r"[a-z0-9]+", liso(t)))


def nome_do_site(casa, titulos):
    """Como ela chama este site: o pedaço do título que se repete («(34) Vortex · CRM da loja» → «Vortex»), de preferência o que lembra o endereço; sem título que sirva, o nome do endereço."""
    partes = casa.removeprefix("www.").split("."); fixo = ("com", "org", "net", "gov", "app", "web", "admin", "painel", "mail", "dash", "portal", "console")
    base = max(partes[:-1] or partes, key=lambda p: (p not in fixo, partes.index(p) == 0 and len(partes) <= 3, len(p)))
    conta, total = collections.Counter(), 0
    for t, n in titulos.items():
        if ENTRAR.search(liso(t)):
            continue
        total += n
        for s in {re.sub(r"\.(?:com|net|org|io|app)(?:\.br)?$", "", re.sub(r"^\(\d+\+?\)\s*", "", p).strip(" ·|")) for p in re.split(r"\s[|·—–-]\s|:\s", t)}:
            if 2 <= len(s) <= 34 and len([p for p in s.split() if len(p) > 2]) <= 3 and re.search(r"[a-zA-ZÀ-ÿ]", s) and liso(s) not in GENERICO and "@" not in s and "•" not in sem_segredo(s) and len(comandos_em("abre " + s)) == 1 and passo_bom(s):
                conta[s] += n
    junto = lambda s: _pal(s).replace(" ", ""); pedacos = [x.replace("-", "") for x in partes[:-1] if len(x) > 2]
    lembra = lambda s: any(p in junto(s) or len(junto(s)) > 2 and junto(s) in p for p in pedacos)
    bons = [(n * (3 if lembra(s) else 1), -len(s), s) for s, n in conta.items() if n >= (.4 if lembra(s) else .6) * total]
    return max(bons)[2] if bons else base.replace("-", " ").title()


def sites(vis, conhecidos=None, ocupado=lambda n: False):
    """Os sites que ela usa de verdade, do mais ao menos usado: [{nome, outros, url, casa, dias}]. `conhecidos`: {nome: endereço} dos que já abrem sem isto; `ocupado(nome)`: é o nome de um programa («abre o Opera» é o programa, não o site do Opera)."""
    dias, quantas, tit, cam = collections.defaultdict(set), collections.Counter(), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    ja = {(urlsplit(u).hostname or "") for u in (conhecidos or {}).values()}
    for q, u, t in vis:
        e = urlsplit(u); casa = (e.hostname or "").lower()
        if e.scheme != "https" or e.port or casa in ja or BUSCADOR.search(casa) or not _serve(casa):
            continue
        dias[casa].add((q - dt.timedelta(hours=5)).date()); quantas[casa] += 1; tit[casa][t[:90]] += 1; cam[casa][e.path or "/"] += 1
    r, usados = [], {_pal(j) for j in conhecidos or {}}
    for casa in sorted(dias, key=lambda c: (-len(dias[c]), -quantas[c])):
        n = len(dias[casa])
        if n < 4 and not (n >= 2 and quantas[casa] >= 30):
            continue
        c = CONHECIDOS.get(casa); nome, url = c if isinstance(c, tuple) else (c, f"https://{casa}/") if c else (nome_do_site(casa, tit[casa]), "")
        if not url:                                            # a entrada do site; se ela nunca passa por lá e vai sempre ao mesmo canto, esse canto
            p, k = cam[casa].most_common(1)[0]; url = f"https://{casa}" + (p if k >= .5 * quantas[casa] and not PASSO_RUIM.search(p) and len(p) <= 60 else "/")
        chave = _pal(nome)
        if chave in usados:                                    # dois com o mesmo nome («n8n» de dois lugares): o segundo leva um pedaço do endereço
            mais = next((p for x in casa.split(".")[:-1] for p in x.split("-") if len(p) > 3 and p not in chave and p not in usados), ""); nome, chave = f"{nome} {mais.title()}", f"{chave} {mais}"
        if not chave.strip() or chave in usados or chave.endswith(" ") or RESERVADO.search(chave) or ocupado(nome):
            continue
        usados.add(chave); r.append({"nome": nome[:1].upper() + nome[1:], "outros": [], "url": url, "casa": casa, "dias": n})
    vezes = collections.Counter(p for s in r for p in set(_pal(s["nome"]).split()))
    for s in r:                                                # «abre o admin» em vez de «abre o admin galdur», quando só há um com essa palavra
        p = _pal(s["nome"]).split(); rotulos = s["casa"].split(".")[:-1]
        if len(p) > 1 and (o := next((x for x in p if len(x) >= 4 and x not in usados and vezes[x] == 1 and x in rotulos and not (s["casa"] in CONHECIDOS and x == rotulos[0]) and not ocupado(x)), "")):
            s["outros"] = [o]; usados.add(o)
    return r[:40]


def rotinas(vis, meus, conhecidos, agora=None):
    """As rotinas que ela já tem: o começo do dia (o que ela abre na primeira hora e meia, em boa parte das manhãs) e os assuntos com dois sites ou mais. `conhecidos`: {nome: endereço} dos que já vêm de fábrica."""
    de = {}                                                    # o endereço → o nome falado
    for n, u in conhecidos.items():
        de.setdefault((urlsplit(u).hostname or "") + ("" if urlsplit(u).path in ("", "/") else urlsplit(u).path), BONITO.get(n, n.title()))
    nome = {c: n for c, n in de.items() if "/" not in c and not BUSCADOR.search(c)}; nome.update({s["casa"]: s["nome"] for s in meus})
    dia_de = lambda q: (q - dt.timedelta(hours=5)).date()      # quem trabalha até as duas da manhã ainda está no mesmo dia
    inicio, manha, ordem, uso = {}, collections.defaultdict(set), collections.defaultdict(list), collections.defaultdict(set)
    for q, u, _ in sorted(vis, key=lambda v: v[0]):
        casa, d = (urlsplit(u).hostname or "").lower(), dia_de(q); inicio.setdefault(d, q)
        if casa not in nome:                                   # a busca é caminho, não destino
            continue
        uso[casa].add(d)
        if q - inicio[d] <= dt.timedelta(minutes=90):
            if d not in manha[casa]:
                ordem[casa].append((q - inicio[d]).total_seconds())
            manha[casa].add(d)
    r, n = [], len(inicio)
    if n >= 7:
        cedo = [c for c in manha if len(manha[c]) >= max(3, .25 * n)]; cedo = sorted(sorted(cedo, key=lambda c: -len(manha[c]))[:5], key=lambda c: sorted(ordem[c])[len(ordem[c]) // 2])
        if len(cedo) > 1:
            r.append({"nome": "bom dia", "passos": [nome[c] for c in cedo], "porque": "nas suas manhãs: " + ", ".join(f"{nome[c]} em {len(manha[c])} de {n} dias" for c in sorted(cedo, key=lambda c: -len(manha[c]))[:2])})
    for como, rx in ASSUNTOS:
        c = sorted((c for c in uso if rx.search(c) and len(uso[c]) >= 3), key=lambda c: -len(uso[c]))[:4]
        if len(c) > 1:
            r.append({"nome": como, "passos": [nome[x] for x in c], "porque": f"usados em {len(set().union(*(uso[x] for x in c)))} dos últimos {n} dias"})
    return r


def ideias(dias, so_abre, ja):
    """O que ela pede em sequência em dias diferentes («abre o Maps», logo depois «abre o Gmail»), e ainda não é rotina: [{passos, vezes}]. `dias`: as linhas do diário de cada dia; `so_abre(fala)`: os nomes do que a fala abre, ou None."""
    conta = collections.Counter()
    for linhas in dias:
        seq, antes, hoje = [], None, set()
        for l in [*linhas, {}]:
            try:
                h, m, s = map(int, str(l.get("h", "")).split(":")); t = h * 3600 + m * 60 + s
            except ValueError:
                t = None
            nomes = so_abre(l.get("disse", "")) if t is not None else None
            if nomes and (antes is None or 0 <= t - antes <= 240):
                seq += [x for x in nomes if x not in seq]; antes = t; continue
            if len(seq) > 1:
                hoje.add(tuple(seq[:6]))
            seq, antes = list(nomes or []), t if nomes else None
        conta.update(hoje)
    feitas = [set(map(_pal, p)) for p in ja]
    return [{"passos": list(p), "vezes": n} for p, n in conta.most_common() if n >= 2 and set(map(_pal, p)) not in feitas][:3]


# ── o que ela ensina falando ──
_E = r"[\s,:]+"
_QUE = rf"(?:(?:ai|sempre|bem|disso|isso|para mim|pra mim|por favor){_E})*"
LEMBRA = re.compile(rf"(?:rasante{_E}|por favor{_E})*(?:lembr[ae]|guard[ae]|memoriz[ae]|aprend[ae]|nao (?:se )?esquec[ae]){_E}{_QUE}(?:de )?que{_E}(.+)", re.S)
REGRA = re.compile(rf"(?:rasante{_E}|por favor{_E}|entao{_E})*((?:a partir de agora|de agora em diante|daqui (?:para|pra) (?:a )?frente){_E}(?!(?:(?:pode|vai|voce|entao){_E})*(?:abr|fech|clic|entr|acess|procur|pesquis|rol|digit|escrev|vai|va|volt)\w*\b).+)", re.S)
TAREFA = re.compile(r"(?:eu )?(?:preciso|tenho (?:que|de)|devo|vou|ia|quero|queria|falei|disse|pedi|te pedi|voce)\b")      # «lembra que eu preciso pagar a luz» é um lembrete, não um jeito de trabalhar
CRIA = re.compile(rf"(?:rasante{_E}|por favor{_E})*(?:cri[ae]r?|salv[ae]r?|mont[ae]r?|fa(?:z|ca)|grav[ae]r?){_E}(?:(?:para mim|pra mim|ai|uma|a|minha|nova){_E})*rotina{_E}(?:(?:nova|chamada|com o nome(?: de)?|de nome|do|da|de){_E})*(.+)", re.S)
ISSO = re.compile(rf"(?:rasante{_E}|por favor{_E})*(?:salv|guard|transform|grav|faz)\w*{_E}(?:tudo )?(?:isso|isto|o que (?:eu )?(?:fiz|pedi|abri)(?: (?:agora|ate agora|hoje))?|essa sequencia|disso){_E}(?:(?:como|em|numa|na|de|uma|a|minha){_E})*rotina{_E}(?:(?:chamada|com o nome(?: de)?|de nome|do|da|de){_E})*(.+)", re.S)
PASSOS = re.compile(rf"(?:{_E}(?:com|que|para|pra|e|ai|onde|voce)\b)*{_E}(?=(?:abr(?:e|a|ir|indo)|acess\w+|entr\w+)\b)")
SITE = re.compile(rf"(?:rasante{_E}|por favor{_E})*(?:(?:cham[ae]|salv[ae]|guard[ae]|grav[ae])r?{_E}(?:est[ea]|ess[ea]){_E}(?:site|pagina|aba|sistema|painel){_E}(?:(?:de|como|por|com o nome(?: de)?){_E})+|(?:est[ea]|ess[ea]){_E}(?:site|pagina|sistema|painel){_E}(?:se chama|chama){_E})(.+)", re.S)
# nota por programa (18/12/2026): «no Gmail, sempre assina Abraço, Matheus» vale só no Gmail. Sem «sempre», «nunca» ou «a partir de agora», «no Gmail, procura…» é um pedido, não uma nota
_LUGAR, _REGRA = r"(?:no|na|nos|nas|em|pro|pra|para o|para a|dentro do|dentro da)", r"(?:sempre|nunca|jamais|toda vez|todas as vezes|a partir de agora|de agora em diante|daqui (?:para|pra) (?:a )?frente)\b"
NOTA = re.compile(rf"(?:rasante{_E}|por favor{_E})*(?:quando (?:eu )?(?:estiver|tiver|for|abrir|usar|entrar){_E})?{_LUGAR} ([^,:]{{2,40}}?){_E}({_REGRA}.+)", re.S)
NOTA_ANTES = re.compile(rf"(?:rasante{_E}|por favor{_E})*(?:(?:sempre|toda vez) que (?:eu )?(?:estiver|tiver|for|abrir|usar|entrar)|a partir de agora|de agora em diante|daqui (?:para|pra) (?:a )?frente){_E}{_LUGAR} ([^,:]{{2,40}})\s*[,:]\s*(.+)", re.S)      # aqui o lugar acaba na vírgula: sem ela, não se sabe onde acaba
ESQUECE_NOTA = re.compile(rf"(?:rasante{_E}|por favor{_E})*(?:esquec[ae]|apag[ae]|tir[ae]|remov[ae]){_E}(?:(?:a|as|essa|minha|minhas|aquela){_E})?notas?{_E}(?:(?:do|da|de|dos|das|no|na|para o|para a|pro|pra){_E})+(.+)", re.S)
ESQUECE = re.compile(rf"(?:rasante{_E}|por favor{_E})*(?:esquec[ae]|apag[ae]|tir[ae]|remov[ae]){_E}(?:(?:a|essa|minha){_E})?rotina{_E}(?:(?:do|da|de|chamada){_E})*(.+)", re.S)


def ensinou(fala):
    """Ela está ensinando, e não pedindo? {"que": recado|rotina|isso|site|esquecer, "nome" ou "texto", "passos"}; senão, None. Vale o que ELA disse, com as palavras dela: nada do que está na tela entra aqui."""
    t = " ".join(str(fala or "").split()); l = liso(t)
    if len(l) != len(t) or "?" in t or sem_perguntar(t):
        return None
    fim = lambda s: s.strip(" .,;:!")
    if m := NOTA_ANTES.fullmatch(l) or NOTA.fullmatch(l):
        lugar, x = fim(t[m.start(1):m.end(1)]), fim(t[m.start(2):])
        return {"que": "nota", "lugar": lugar, "texto": x[:1].upper() + x[1:300]} if _nome_bom(lugar) and len(x.split()) > 1 and sem_segredo(x) == x else None
    if m := ESQUECE_NOTA.fullmatch(l):
        return {"que": "esquecer_nota", "lugar": fim(t[m.start(1):])}
    if m := ISSO.fullmatch(l):
        n = fim(t[m.start(1):]); return {"que": "isso", "nome": n} if _nome_bom(n) else None
    if m := CRIA.fullmatch(l):
        resto, rl = t[m.start(1):], l[m.start(1):]; dois = resto.find(":"); c = PASSOS.search(rl)
        a, b = (dois, dois + 1) if 0 < dois and (not c or dois <= c.end()) else (c.start(), c.end()) if c else (0, 0)
        n, p = fim(resto[:a]), [fim(x) for x in re.split(r"[;,]|\s+e\s+(?=(?:abr|acess|entr)\w*\b)|\s+depois\s+", resto[b:], flags=re.I) if fim(x)]
        return {"que": "rotina", "nome": n, "passos": p[:12]} if _nome_bom(n) and p else None
    if m := SITE.fullmatch(l):
        n = re.sub(r"^(?:o|a|de|do|da) ", "", fim(t[m.start(1):]), flags=re.I); return {"que": "site", "nome": n} if _nome_bom(n) else None
    if m := ESQUECE.fullmatch(l):
        return {"que": "esquecer", "nome": fim(t[m.start(1):])}
    if m := LEMBRA.fullmatch(l) or REGRA.fullmatch(l):
        x = fim(t[m.start(1):])
        if TAREFA.match(liso(x)):
            return None
        return {"que": "recado", "texto": x[:1].upper() + x[1:300]} if len(x.split()) > 1 and sem_segredo(x) == x else None
    return None


def notas(texto):
    """[(programa ou site, nota)] do que está guardado: uma por linha, «Gmail = Assine Abraço, Matheus»."""
    return [(a.strip(), b.strip()) for a, _, b in (x.partition("=") for x in str(texto or "").splitlines()[:60]) if a.strip() and b.strip()]


def com_nota(texto, lugar, nota):
    """O texto das notas com mais esta. A mesma nota para o mesmo lugar não se repete."""
    l = [x for x in notas(texto) if (_pal(x[0]), _pal(x[1])) != (_pal(lugar), _pal(nota))]; return "\n".join(f"{a} = {b}" for a, b in [*l, (lugar.replace("=", " ").strip(), nota.strip())])


def sem_nota(texto, lugar):
    """(o texto sem as notas desse lugar, quantas saíram)."""
    l = notas(texto); f = [x for x in l if _pal(x[0]) != _pal(lugar)]; return "\n".join(f"{a} = {b}" for a, b in f), len(l) - len(f)


def notas_daqui(texto, janela, site=""):
    """As notas que valem na janela da frente: [(lugar, nota)]. O lugar casa com palavras inteiras do título (sem o nome do navegador: senão «Google» valeria em qualquer aba do Chrome),
    ou com o domínio na barra: o lugar escrito como endereço, ou o nome de um site conhecido («Gmail» é mail.google.com)."""
    t, s = f" {_pal(limpo(janela))} ", str(site or "").lower().removeprefix("www.")
    def casa(lugar):
        p = _pal(lugar); d = dominio(reflexos.SITES.get(p, "") or ("https://" + lugar.strip().lower() if re.fullmatch(r"[\w-]+(?:\.[\w-]+)+", lugar.strip()) else ""))
        return bool(p) and f" {p} " in t or bool(d and s) and s == d[0]      # o endereço inteiro: «Google» não vale no Gmail, que é mail.google.com
    return [(a, b) for a, b in notas(texto) if casa(a)][:8]


def _nome_bom(n):
    p = _pal(n).split(); return 0 < len(p) <= 5 and len("".join(p)) >= 2 and sem_segredo(n) == n


def passo_bom(p):
    """Rotina só abre e mostra: o nome dela pode ser dito na TV. O que envia, paga, publica ou apaga fica de fora."""
    return bool(_pal(p)) and not any(dito.search(liso(p)) for _, dito in SENSIVEIS)


def _n(v):
    """Um número de um arquivo que pode ter sido mexido à mão."""
    return int(v) if isinstance(v, (int, float)) else 0


class Saber:
    """O que foi aprendido, em aprendido.json. `uso` é refeito a cada olhada; o que ela ensinou falando fica até ela mandar esquecer. `fora` (o que ela tirou): {«rotina:bom dia»: quando}; ensinar de novo depois disso traz de volta."""
    TIPOS = ("sites", "rotinas", "recados", "palavras")

    def __init__(self, pasta="", agora=time.time):
        self.arquivo, self.agora = Path(pasta) / "aprendido.json" if pasta else None, agora; d = _ler(self.arquivo) if self.arquivo else {}
        self.d = {t: [x for x in d.get(t, []) if isinstance(x, dict)] if isinstance(d.get(t), list) else [] for t in (*self.TIPOS, "ideias")}; self.d["fora"] = d.get("fora") if isinstance(d.get("fora"), dict) else {}; self.d["quando"] = _n(d.get("quando")); self.trava = threading.RLock()

    def gravar(self):
        if self.arquivo:
            with self.trava:                                   # quem ensina falando e quem olha o uso são linhas diferentes
                _gravar(self.arquivo, self.d)

    def enterrar(self, fora):
        """O que ela tirou há mais de um dia some do arquivo também: até lá, dava para desfazer."""
        corte = self.agora() - 86400; velho = lambda t, x: x.get("de") == "voz" and max((_n(o.get(self.chave(t, x))) for o in (self.d["fora"], fora or {}) if isinstance(o, dict)), default=0) > _n(x.get("desde")) and max(_n(o.get(self.chave(t, x))) for o in (self.d["fora"], fora or {}) if isinstance(o, dict)) < corte
        for t in self.TIPOS:
            self.d[t] = [x for x in self.d[t] if not velho(t, x)]

    @staticmethod
    def chave(tipo, x):
        return f"{tipo[:-1]}:{_pal(x.get('nome') or x.get('texto'))}"

    def _por(self, tipo, item):
        c = self.chave(tipo, item); self.d["fora"].pop(c, None); self.d["recados"] = self.d["recados"][-39:]; self.d[tipo] = [x for x in self.d[tipo] if self.chave(tipo, x) != c] + [{**item, "de": "voz", "desde": int(self.agora())}]; self.gravar()

    def palavra(self, ouvido, certo):
        """O transcritor escreve `ouvido` quando ela diz `certo`."""
        self._por("palavras", {"nome": ouvido, "certo": certo})

    def recado(self, texto):
        self._por("recados", {"texto": texto})

    def rotina(self, nome, passos):
        """False = não sobrou passo que possa entrar numa rotina."""
        p = [x for x in passos if passo_bom(x)]; return bool(p) and (self._por("rotinas", {"nome": nome, "passos": p}) or True)

    def site(self, nome, url):
        self._por("sites", {"nome": nome, "outros": [], "url": url})

    def esquecer(self, nome):
        """Tira a rotina com esse nome. False = não há."""
        c = self.chave("rotinas", {"nome": nome}); tem = [x for x in self.d["rotinas"] if self.chave("rotinas", x) == c]
        if tem:
            self.d["fora"][c] = int(self.agora()); self.d["rotinas"] = [x for x in self.d["rotinas"] if x not in tem or x.get("de") != "voz"]; self.gravar()
        return bool(tem)

    def olhar(self, vis, conhecidos, dias=(), so_abre=lambda f: None, ja=(), ocupado=lambda n: False):
        """Refaz o que se aprende com o uso. Sem visita nenhuma (navegador fechando, histórico limpo agora), o que já se sabia fica."""
        if vis:
            s = sites(vis, conhecidos, ocupado); r = rotinas(vis, s, conhecidos)
            for tipo, novos in (("sites", s), ("rotinas", r)):
                antes = {self.chave(tipo, x): x for x in self.d[tipo]}; voz = [x for x in self.d[tipo] if x.get("de") == "voz"]; ditos = {self.chave(tipo, x) for x in voz}
                self.d[tipo] = [{**x, "de": "uso", "desde": antes.get(self.chave(tipo, x), {}).get("desde") or int(self.agora())} for x in novos if self.chave(tipo, x) not in ditos] + voz
        self.d["ideias"] = ideias(dias, so_abre, [x["passos"] for x in self.d["rotinas"]] + list(ja)); self.d["quando"] = int(self.agora()); self.gravar()

    def vale(self, tipo, fora=None):
        """O que está valendo: sem o que ela tirou, falando ou no painel (`fora`)."""
        f = lambda c: max(_n((o if isinstance(o, dict) else {}).get(c)) for o in (self.d["fora"], fora)); return [x for x in self.d[tipo] if _n(x.get("desde")) > f(self.chave(tipo, x)) or not f(self.chave(tipo, x))]

    def apagar_uso(self):
        """Ela desligou: some o que veio do navegador e do diário. O que ela ensinou falando fica."""
        for t in self.TIPOS:
            self.d[t] = [x for x in self.d[t] if x.get("de") == "voz"]
        self.d["ideias"], self.d["quando"] = [], 0; self.gravar()
