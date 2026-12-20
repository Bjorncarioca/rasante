"""As senhas, sem passar pela IA: a que ela fala vira texto aqui mesmo, e a que ela quis guardar fica cifrada pelo próprio sistema (Windows: só a conta dela abre; Mac: o Chaves).
Quem não usa as mãos também precisa entrar no e-mail (Castro, 19/12/2026)."""
import base64, json, os, re, subprocess, sys, threading, time
from pathlib import Path
from . import reflexos
from .reflexos import dominio
from .travas import liso

SINAIS = {"arroba": "@", "ponto": ".", "virgula": ",", "traco": "-", "hifen": "-", "menos": "-", "underline": "_", "underscore": "_", "sublinhado": "_", "cerquilha": "#", "hashtag": "#", "jogo da velha": "#", "cifrao": "$", "exclamacao": "!", "interrogacao": "?",
          "asterisco": "*", "mais": "+", "igual": "=", "barra": "/", "barra invertida": "\\", "porcento": "%", "por cento": "%", "e comercial": "&", "dois pontos": ":", "ponto e virgula": ";", "abre parenteses": "(", "fecha parenteses": ")", "espaco": " ", "til": "~", "aspas": "\"",
          "ponto de exclamacao": "!", "ponto de interrogacao": "?", "sinal de mais": "+", "sinal de igual": "="}
NUMEROS = {"zero": "0", "um": "1", "uma": "1", "dois": "2", "duas": "2", "tres": "3", "quatro": "4", "cinco": "5", "seis": "6", "meia": "6", "sete": "7", "oito": "8", "nove": "9"}
LETRAS = {"be": "b", "ce": "c", "de": "d", "efe": "f", "fe": "f", "ge": "g", "gue": "g", "aga": "h", "jota": "j", "ji": "j", "ka": "k", "ca": "k", "ele": "l", "le": "l", "eme": "m", "me": "m", "ene": "n", "ne": "n", "pe": "p", "que": "q", "erre": "r", "re": "r", "esse": "s", "si": "s", "te": "t", "ve": "v",
          "dablio": "w", "dabliu": "w", "xis": "x", "ipsilon": "y", "ypsilon": "y", "ze": "z"}
GUARDA = re.compile(r"[\s,.;]*\b(?:e |pode |e pode )?(?:guarda|guarde|guardar|salva|salve|salvar)(?: (?:a |essa |esta )?senha| ela| isso)?\W*$", re.I)
# o que ela diz em vez da senha: sem isto, «não lembro» e «espera um pouco» eram digitados no campo
DESISTE = re.compile(r"(?:(?:nao|ah|ai|olha|rasante|entao) )*(?:cancela|cancelar|cancele|deixa|para|pare|parar|chega|esquece|esqueca|nao|agora nao|(?:deixa que )?eu (?:mesm[oa] )?digito(?: (?:a senha|eu mesm[oa]))?|(?:nao (?:sei|lembro|me lembro|quero|tenho)|esqueci|perdi)(?: (?:mais|agora|dela|qual (?:e|era)|(?:qual (?:e|era) )?(?:a|essa|esta|minha|a minha) senha))*)(?: (?:isso|isto|tudo|agora|pra la|para la|por favor|com isso|a senha))*")
ESPERE = re.compile(r"(?:(?:ai|ah|opa|olha|so) )*(?:espera|espere|pera|perai|calma|aguarda|(?:so )?(?:um|1) (?:momento|momentinho|minuto|minutinho|segundo|segundinho|instante|pouco|pouquinho)|deixa eu (?:ver|pensar|lembrar|pegar|procurar)|ja (?:vou|falo|digo)|como|o que|oi)(?: (?:ai|so|(?:um|1) (?:momento|momentinho|minuto|minutinho|segundo|segundinho|instante|pouco|pouquinho)|por favor))*")
DE_NOVO = re.compile(r"(?:(?:nao|ai|ah|opa|para) )*(?:errei|errado|(?:vou )?(?:comecar?|comeco|falar) de novo|de novo|recomeca|recomecar|apaga(?: (?:tudo|isso))?)")
GRANDE, PEQUENA = re.compile(r"(?:em |letra )?(?:maiuscul[ao]s?)"), re.compile(r"(?:em |letra )?(?:minuscul[ao]s?)")


def ordem(fala):
    """O que ela disse não é a senha? «desiste», «espera», «de novo», ou "" (é a senha)."""
    f = " ".join(re.findall(r"[a-z0-9]+", liso(fala))); return next((q for q, rx in (("desiste", DESISTE), ("espera", ESPERE), ("de novo", DE_NOVO)) if rx.fullmatch(f)), "")


def desistiu(fala):
    return ordem(fala) == "desiste"


def escrita(texto):
    """(a senha, guardar?) digitada na nossa caixa: vale como está, maiúscula e pontuação inclusive; só o « e guarda» do fim sai. Com espaços no meio, é um ditado."""
    t = str(texto or "").strip(); m = re.search(r"\s+e guarda$", t, re.I); s = t[:m.start()] if m else t
    return falada(t) if re.search(r"\s", s) else (s, bool(m))


LISTA = re.compile(r"(?:quais|que|me diz (?:quais|as)|mostra (?:as|quais)) (?:as )?senhas? (?:voce |eu )?(?:tem |estao )?(?:guard\w+|salv\w+)(?: ai)?")
ESQUECE = re.compile(r"(esquece|esqueca|apaga|apague|tira|remove) ((?:a |as |todas |minha |minhas )*)(senhas?)( guardadas?| salvas?| que voce (?:guardou|salvou|tem))?(?: (?:d[aeo]|no|na) (?:(?:site|aplicativo|app|programa) )?(?:d[aeo] )?(?:o |a )?(.+))?")
VAGO = frozenset("site sites aplicativo app programa pagina conta login com br org net www android senha isso ai aqui".split())      # «a senha do site» não diz qual, e «com» está em todos


def sobre(fala):
    """Ela fala das senhas guardadas? ("lista", "", True), ("todas", "", True), ("qual", "", True), ("de", onde, com certeza?), ou None.
    «Apaga a senha» é limpar o campo, e «tira a senha do PDF» é um pedido: nenhum dos dois mexe no cofre."""
    f = " ".join(re.findall(r"[a-z0-9.]+", liso(fala))).rstrip(". ")
    if LISTA.fullmatch(f):
        return "lista", "", True
    if not (m := ESQUECE.fullmatch(f)):
        return None
    certo = m[1].startswith("esque") or bool(m[4]); onde = re.sub(r"[^a-z0-9]", "", m[5] or ""); onde = "" if onde in VAGO or len(onde) < 3 else onde
    if onde:
        return "de", onde, certo
    return None if not certo else ("todas" if not m[5] and (m[3] == "senhas" or "todas" in m[2]) else "qual", "", True)


def falada(fala):
    """(a senha, ela pediu para guardar?). «M maiúsculo, a, t, e, u, s, arroba, 2026 e guarda» → ("Mateus@2026", True). Palavra inteira entra como se escreve, minúscula e sem acento; soletrando, «erre» é r."""
    fala = str(fala or "").strip(); m = GUARDA.search(fala); guarda = bool(m); fala = fala[:m.start()] if m else fala
    cru = [p for p in re.split(r"[\s,;]+", fala) if p]; ps = [re.sub(r"^[\"'«»“”]+|[.?!:\"'«»“”]+$", "", p) or p for p in cru]; ls = [liso(p) for p in ps]
    juntos, k = [], 0
    while k < len(ls):                                        # «jogo da velha» é um sinal só
        n = next((n for n in (3, 2) if k + n <= len(ls) and " ".join(ls[k:k + n]) in SINAIS), 1); juntos.append(" ".join(ls[k:k + n])); k += n
    soltas = sum(len(l) == 1 or l in LETRAS or l in NUMEROS or l.isdigit() or l in SINAIS or bool(GRANDE.fullmatch(l) or PEQUENA.fullmatch(l)) for l in juntos); soletra = len(juntos) > 2 and soltas >= .7 * len(juntos)
    saiu, modo, i = [], None, 0
    while i < len(ls):
        for n in (3, 2, 1):                                   # o sinal de nome mais comprido primeiro: «ponto e vírgula» não é «ponto»
            if (s := SINAIS.get(" ".join(ls[i:i + n]))) is not None and i + n <= len(ls):
                saiu.append(s); i += n; break
        else:
            l, p = ls[i], ps[i]; i += 1
            if g := GRANDE.fullmatch(l) or PEQUENA.fullmatch(l):
                muda = str.upper if GRANDE.fullmatch(l) else str.lower
                if saiu and modo is None and saiu[-1].isalpha():      # «M maiúsculo»: é a de trás
                    saiu[-1] = muda(saiu[-1][:1]) + saiu[-1][1:]
                else:                                         # «maiúscula M»: é a da frente
                    modo = muda
                continue
            if l in ("em", "letra") and i < len(ls) and (GRANDE.fullmatch(ls[i]) or PEQUENA.fullmatch(ls[i])):
                continue
            t = NUMEROS.get(l) if soletra or l in ("zero",) else None; t = t or (LETRAS.get(l) if soletra else None) or "".join(c for c in l if c.isprintable())      # «Mateus@2026», que o transcritor escreve com letra grande por conta própria: grande, só com «maiúscula»
            if modo:
                t, modo = modo(t[:1]) + t[1:], None
            saiu.append(t)
    return "".join(saiu), guarda


# casas em que cada endereço de dentro é de outra pessoa: quem guarda «github.io» não guarda para o site de um desconhecido
DE_TODOS = frozenset("github.io gitlab.io vercel.app netlify.app pages.dev workers.dev web.app firebaseapp.com onrender.com herokuapp.com fly.dev railway.app surge.sh glitch.me replit.app replit.dev repl.co lovable.app bubbleapps.io streamlit.app hf.space framer.app framer.website webflow.io carrd.co notion.site softr.app canva.site "
                     "wixsite.com weebly.com wordpress.com blogspot.com tumblr.com substack.com myshopify.com lojaintegrada.com.br lojavirtualnuvem.com.br hostingersite.com 000webhostapp.com appspot.com run.app cloudfront.net amazonaws.com azurewebsites.net azurestaticapps.net windows.net sharepoint.com atlassian.net zendesk.com "
                     "ngrok.io ngrok.app ngrok-free.app trycloudflare.com duckdns.org ddns.net no-ip.org".split())
# onde estas duas pedem a senha. Só ali: em sites.google.com e script.google.com qualquer pessoa publica uma página
ENTRADA = {"google.com": ("google.com", "accounts.google.com"), "live.com": ("live.com", "login.live.com", "account.live.com", "login.microsoftonline.com", "login.microsoft.com")}
GOOGLE, MICROSOFT = ("google.com", "gmail.com", "googlemail.com", "youtube.com"), ("live.com", "outlook.com", "hotmail.com", "office.com", "microsoft.com", "microsoftonline.com")      # o site tem um nome, e a página que pede a senha, outro: accounts.google.com, login.live.com


def lugar_de(texto):
    """O que ela escreveu no painel → (o lugar, vale nos endereços de dentro dele?). «gmail», «https://mail.google.com/x» → ("google.com", True); «admin.loja.com.br» → só ele; «WhatsApp» → ("programa whatsapp", False)."""
    cru = str(texto or "").strip(); t = re.sub(r"\.exe$", "", cru.removeprefix("programa "), flags=re.I)
    if re.fullmatch(r"(?:https?://)?(?:www\.)?gov\.br/?", t, re.I):      # a conta gov.br entra em sso.acesso.gov.br; todo o resto de gov.br são outras repartições
        return "acesso.gov.br", True
    u = t if cru.startswith("programa ") else reflexos.SITES.get(" ".join(re.findall(r"[a-z0-9]+", liso(t)))) or t; d = dominio(u if re.match(r"https?://", u, re.I) else "https://" + u) if "." in u or "localhost" in u else None
    if d:
        casa, dono = d; p = dono.split(":")[0].split(".")
        if len(p) == 2 and casa == dono and len(p[1]) == 2 and p[0] in (reflexos.FINAL if p[1] == "br" else ("com", "net", "org", "gov", "edu", "co", "ac")):      # «com.br» não é site de ninguém; «dev.to» é
            return "", False
        if casa in DE_TODOS:
            return casa, False
        dono = "google.com" if dono in GOOGLE else "live.com" if dono in MICROSOFT else dono; return (dono, True) if casa == d[1] or dono != d[1] or dono in ("google.com", "live.com") else (casa, False)
    p = liso(t).strip(); return (f"programa {p}" if re.search(r"[a-z0-9]", p) else "", False)


def _igual(a, b):
    """É o mesmo login? Sem ligar para maiúscula; CPF e telefone, com ou sem pontuação; e «ana» vale para «ana@x.com»."""
    a, b = str(a or "").strip().lower(), str(b or "").strip().lower(); x, y = re.sub(r"\D", "", a), re.sub(r"\D", "", b)
    return bool(a and b) and (a == b or len(x) >= 8 and x == y and not re.search(r"[a-z]", a + b) or ("@" in a) != ("@" in b) and a.split("@")[0] == b.split("@")[0])


class Cofre:
    """As contas dela: o lugar (o domínio do site, ou o programa), o login e a senha, cifrada pelo sistema. Senha de um lugar nunca vai para outro. `amplo`: ela escreveu o domínio no painel, e vale nos endereços de dentro dele."""

    def __init__(self, pasta):
        self.f = Path(pasta) / "senhas.json"; self.tem = sys.platform in ("win32", "darwin"); self._vez = threading.RLock()

    def _ler(self, para_mudar=False):
        """`para_mudar`: quem vai gravar por cima. Aí, arquivo que não abriu é erro, não é cofre vazio: gravar apagaria todas as outras."""
        with self._vez:                                       # no Windows, ler no meio da troca do arquivo nega as duas coisas
            try:
                d = json.loads(self.f.read_text(encoding="utf-8"))
            except FileNotFoundError:
                return []
            except OSError:
                if para_mudar:
                    raise
                return []
            except ValueError:                                # estragado: fica uma cópia ao lado antes de começar outro
                if para_mudar:
                    self.f.with_name(f"senhas-estragado-{int(time.time())}.json").write_bytes(self.f.read_bytes())
                return []
        if not isinstance(d, dict):
            return []
        novas = d["contas"] if isinstance(d.get("contas"), list) else []; l = [*novas, *({"lugar": k, "senha": v} for k, v in d.items() if isinstance(v, str))]      # até 19/12/2026: {lugar: senha}. As duas juntas: a versão antiga escreveu no arquivo novo
        return [{"lugar": c["lugar"], "login": self._claro(c.get("login")), "cru": c.get("login"), "senha": c["senha"], "desde": int(c.get("desde") or 0), "usada": int(c.get("usada") or 0), "amplo": c.get("amplo") is True} for c in l if isinstance(c, dict) and isinstance(c.get("lugar"), str) and isinstance(c.get("senha"), str)]

    def _gravar(self, l):
        self.f.parent.mkdir(parents=True, exist_ok=True); t = self.f.with_suffix(".tmp"); cifrado = lambda c: c["cru"] if str(c.get("cru") or "").startswith("c:") else self._cifra(c["login"])      # o login que o Windows não abriu hoje volta como estava: ele pode abrir amanhã
        with open(t, "w", encoding="utf-8") as a:             # no disco antes da troca: sem isto, queda de luz deixa o arquivo novo vazio
            json.dump({"contas": [{**{k: v for k, v in c.items() if k != "cru"}, "login": cifrado(c)} for c in l]}, a, ensure_ascii=False); a.flush(); os.fsync(a.fileno())
        for vez in range(6):
            try:
                os.replace(t, self.f); return
            except PermissionError:                           # o antivírus está olhando o arquivo
                if vez == 5:
                    raise
                time.sleep(.05)

    def _cifra(self, t):
        return "c:" + base64.b64encode(self._dpapi(t.encode("utf-8"), False)).decode() if t and sys.platform == "win32" else t      # no Mac o login fica à vista no arquivo dela, como no próprio Chaves

    def _claro(self, t):
        t = t if isinstance(t, str) else ""
        try:
            return self._dpapi(base64.b64decode(t[2:]), True).decode("utf-8") if t.startswith("c:") and sys.platform == "win32" else t
        except (OSError, ValueError):
            return ""

    @staticmethod
    def _dpapi(b, abrir):
        import ctypes
        from ctypes import wintypes

        class Bloco(ctypes.Structure):
            _fields_ = [("n", wintypes.DWORD), ("p", ctypes.POINTER(ctypes.c_char))]
        junto = ctypes.create_string_buffer(b, len(b)); sal = ctypes.create_string_buffer(b"rasante-senhas", 14); e, s, o = Bloco(len(b), junto), Bloco(14, sal), Bloco(); c = ctypes.windll.crypt32
        f = c.CryptUnprotectData if abrir else c.CryptProtectData
        if not f(ctypes.byref(e), None, ctypes.byref(s), None, None, 1, ctypes.byref(o)):
            raise OSError("o Windows não abriu")
        try:
            return ctypes.string_at(o.p, o.n)
        finally:
            ctypes.windll.kernel32.LocalFree(o.p)

    def _chaves(self, *a, entra=None):
        return subprocess.run(["/usr/bin/security", *a], input=entra, capture_output=True, text=True, timeout=15)

    @staticmethod
    def _vale(c, lugar):
        return c["lugar"] == lugar or c["amplo"] and (lugar in ENTRADA[c["lugar"]] if c["lugar"] in ENTRADA else c["lugar"] not in DE_TODOS and lugar.endswith("." + c["lugar"]))

    def deste(self, lugar):
        """As contas que valem neste lugar, a usada por último primeiro. O mesmo login guardado duas vezes (falando, em accounts.google.com; no painel, em google.com) é uma conta só: vale a senha mais nova."""
        if not (self.tem and lugar):
            return []
        uma = {c["login"].lower(): c for c in sorted((c for c in self._ler() if self._vale(c, lugar)), key=lambda c: (c["desde"], c["lugar"] == lugar))}; return sorted(uma.values(), key=lambda c: -c["usada"])

    def escolher(self, lugar, login=""):
        """(a conta, []), ou (None, [os logins]) quando há mais de uma e não se sabe qual, ou (None, []) sem nenhuma que sirva. A senha de uma conta não vai para outra: o login dito e não achado é conta nova."""
        l = self.deste(lugar)
        if login:
            achou = [c for c in l if c["login"].lower() == login.strip().lower()] or [c for c in l if _igual(c["login"], login)]
            return (achou[0], []) if len(achou) == 1 else (None, [c["login"] for c in achou]) if achou else (l[0], []) if len(l) == 1 and not l[0]["login"] else (None, [])
        return (l[0], []) if len(l) == 1 else (None, [c["login"] or "sem login" for c in l])

    def guardar(self, lugar, senha, login="", amplo=False, no_lugar_de=None):
        """`no_lugar_de`: o login da conta que esta substitui (ela mudou no painel, ou a guardada não serviu). Sem isso, login diferente é outra conta."""
        lugar, login = str(lugar or ""), str(login or "").strip()[:120]
        if not (self.tem and lugar and senha):
            return False
        with self._vez:
            try:
                l = self._ler(True); velha = next((c for c in l if c["lugar"] == lugar and c["login"].lower() == login.lower()), None); sai = next((c for c in l if c["lugar"] == lugar and no_lugar_de is not None and c["login"] == no_lugar_de), None); velha = sai or velha
                if sys.platform == "win32":
                    cifrada = base64.b64encode(self._dpapi(senha.encode("utf-8"), False)).decode()
                else:                                         # pela entrada do programa: na linha de comando, outro programa veria
                    na_fila = senha if re.fullmatch(r"[ -~]+", senha) and not senha.startswith("b64:") else "b64:" + base64.b64encode(senha.encode("utf-8")).decode()      # senha com «ç» o Chaves devolve em código, letra por letra
                    q = lambda t: '"' + t.replace("\\", "\\\\").replace('"', '\\"') + '"'
                    if any(c < " " for c in lugar + login + senha) or self._chaves("-i", entra=f"add-generic-password -U -s {q('Rasante ' + lugar)} -a {q(login or 'rasante')} -w {q(na_fila)}\n").returncode:
                        return False
                    cifrada = "chaves"
                nova = {"lugar": lugar, "login": login, "senha": cifrada, "desde": int(time.time()), "usada": velha["usada"] if velha else 0, "amplo": amplo or bool(velha and velha["amplo"])}
                self._gravar([c for c in l if c is not velha and not (c["lugar"] == lugar and c["login"].lower() == login.lower())] + [nova])
                if cifrada == "chaves" and velha and velha["login"] != login:      # só depois de gravado: se a gravação falhar, a de antes continua lá
                    self._chaves("delete-generic-password", "-s", "Rasante " + lugar, "-a", velha["login"] or "rasante")
                return True
            except (OSError, ValueError, subprocess.SubprocessError):
                return False

    def _achar(self, l, lugar, login):
        return next((c for c in l if c["lugar"] == lugar and (login is None or c["login"] == login)), None)

    def abrir(self, lugar, login=None):
        """A senha desta conta, pelo lugar exato em que ela foi guardada."""
        c = self._achar(self._ler(), lugar, login) if self.tem and lugar else None
        if not c:
            return None
        try:
            if c["senha"] == "chaves":
                r = self._chaves("find-generic-password", "-s", "Rasante " + lugar, "-a", c["login"] or "rasante", "-w"); v = "" if r.returncode else r.stdout.rstrip("\n"); return (base64.b64decode(v[4:]).decode("utf-8") if v.startswith("b64:") else v) or None
            return self._dpapi(base64.b64decode(c["senha"]), True).decode("utf-8")
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

    def usou(self, lugar, login):
        with self._vez:
            try:
                l = self._ler(True)
                if c := self._achar(l, lugar, login):
                    c["usada"] = int(time.time()); self._gravar(l)
            except OSError:
                pass

    def esquecer(self, lugar, login=None):
        """Sem dizer o login, esquece todas as contas do lugar."""
        with self._vez:
            l = self._ler(); fora = [c for c in l if c["lugar"] == lugar and (login is None or c["login"] == login)]
            for c in fora:
                if c["senha"] == "chaves":
                    try:
                        self._chaves("delete-generic-password", "-s", "Rasante " + lugar, "-a", c["login"] or "rasante")
                    except (OSError, subprocess.SubprocessError):
                        pass
            if fora:
                self._gravar([c for c in l if c not in fora])
            return bool(fora)

    def contas(self):
        """O que pode aparecer na tela e ir para a IA: tudo, menos a senha."""
        return sorted(({k: c[k] for k in ("lugar", "login", "desde", "usada", "amplo")} for c in self._ler()), key=lambda c: (c["lugar"].removeprefix("programa "), c["login"]))

    def lugares(self):
        return sorted({c["lugar"] for c in self._ler()})
