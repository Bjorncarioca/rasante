"""As senhas, sem passar pela IA: a que ela fala vira texto aqui mesmo, e a que ela quis guardar fica cifrada pelo próprio sistema (Windows: só a conta dela abre; Mac: o Chaves).
Quem não usa as mãos também precisa entrar no e-mail (Castro, 19/12/2026)."""
import base64, json, os, re, subprocess, sys
from pathlib import Path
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


class Cofre:
    """{lugar: senha}, cifrada pelo sistema. O lugar é o domínio do site ou o programa: senha de um nunca vai para outro."""

    def __init__(self, pasta):
        self.f = Path(pasta) / "senhas.json"; self.tem = sys.platform in ("win32", "darwin")

    def _ler(self):
        try:
            d = json.loads(self.f.read_text(encoding="utf-8")); return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def _gravar(self, d):
        self.f.parent.mkdir(parents=True, exist_ok=True); t = self.f.with_suffix(".tmp"); t.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8"); os.replace(t, self.f)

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

    def guardar(self, lugar, senha):
        if not (self.tem and lugar and senha):
            return False
        try:
            d = self._ler()
            if sys.platform == "win32":
                d[lugar] = base64.b64encode(self._dpapi(senha.encode("utf-8"), False)).decode()
            else:                                             # pela entrada do programa: na linha de comando, outro programa veria
                q = lambda t: '"' + t.replace("\\", "\\\\").replace('"', '\\"') + '"'
                if self._chaves("-i", entra=f"add-generic-password -U -s {q('Rasante ' + lugar)} -a rasante -w {q(senha)}\n").returncode:
                    return False
                d[lugar] = "chaves"
            self._gravar(d); return True
        except (OSError, ValueError, subprocess.SubprocessError):
            return False

    def abrir(self, lugar):
        c = self._ler().get(lugar) if self.tem and lugar else None
        if not c:
            return None
        try:
            if c == "chaves":
                r = self._chaves("find-generic-password", "-s", "Rasante " + lugar, "-a", "rasante", "-w"); return r.stdout.rstrip("\n") or None if not r.returncode else None
            return self._dpapi(base64.b64decode(c), True).decode("utf-8")
        except (OSError, ValueError, subprocess.SubprocessError):
            return None

    def esquecer(self, lugar):
        d = self._ler(); tinha = d.pop(lugar, None)
        if tinha is None:
            return False
        if tinha == "chaves":
            try:
                self._chaves("delete-generic-password", "-s", "Rasante " + lugar, "-a", "rasante")
            except (OSError, subprocess.SubprocessError):
                pass
        self._gravar(d); return True

    def lugares(self):
        return sorted(self._ler())
