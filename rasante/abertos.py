"""O que já está aberto: a janela do programa e a aba do site. Castro, 15/12/2026: «abre o meu Opera» é ir para o Opera que está aberto; outra janela ou outra aba, só quando ele diz «nova».
As contas são puras; quem olha o Windows são `janelas_de_programa` e `Abas`."""
import ctypes, os, re, struct, threading, time
from ctypes import wintypes as w
from .travas import liso

k32, u32 = (ctypes.windll.kernel32, ctypes.windll.user32) if os.name == "nt" else (None, None)      # no servidor do celular, só as contas com texto
if k32:
    k32.OpenProcess.restype = w.HANDLE; k32.OpenProcess.argtypes = (w.DWORD, w.BOOL, w.DWORD); k32.CloseHandle.argtypes = (w.HANDLE,)
    k32.QueryFullProcessImageNameW.argtypes = (w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD))

# «nova aba», «outra janela», «mais um bloco de notas», «abre de novo»: aí sim é para abrir outro. Escrever algo também pede documento em branco
NOVO = re.compile(r"\b(?:(?<!de )nov[oa]s?|outr[oa]s?|mais um[a]?|do zero|em branco|separad[oa])\b")
ESCREVE = re.compile(r"\b(?:escrev|anot|redij|rascunh|cri(?:a|ar|e)\b)")
# o programa do menu Iniciar que é só a porta de outro: a janela dele é achada pelo título
PELO_TITULO = {"calc.exe": "calculadora", "ms-settings:": "configuracoes", "mspaint.exe": "paint", "taskmgr.exe": "gerenciador de tarefas"}
PORTEIROS = ("launcher", "update", "start", "squirrel", "explorer")      # atalho que abre um programinha que abre o de verdade, na mesma pasta


def quer_novo(fala):
    """Ela pediu outro, e não o que já está aberto?"""
    return bool(NOVO.search(liso(fala)))


def alvo_do_atalho(dados):
    """(programa, argumentos) de dentro de um arquivo .lnk, ou None. Formato MS-SHLLINK, só o que interessa."""
    try:
        if struct.unpack_from("<I", dados)[0] != 0x4C:
            return None
        marcas, i = struct.unpack_from("<I", dados, 20)[0], 76
        if marcas & 1:                                         # a lista de pastas do Windows: pula
            i += 2 + struct.unpack_from("<H", dados, i)[0]
        alvo = ""
        if marcas & 2:                                         # onde o programa mora
            tam, cab, _, _, local, _, resto = struct.unpack_from("<7I", dados, i)
            if cab >= 0x24 and (u := struct.unpack_from("<I", dados, i + 28)[0]):
                f = dados.index(b"\0\0\0", i + u) + 1; alvo = dados[i + u:f + (f - i - u) % 2].decode("utf-16-le", "ignore").split("\0")[0]
            elif local:
                alvo = dados[i + local:dados.index(b"\0", i + local)].decode("mbcs", "ignore")
            i += tam
        textos = {}
        for bit in (4, 8, 16, 32, 64):                         # nome, caminho relativo, pasta, argumentos, ícone
            if marcas & bit:
                n = struct.unpack_from("<H", dados, i)[0]; i += 2
                larg = 2 if marcas & 128 else 1; textos[bit] = dados[i:i + n * larg].decode("utf-16-le" if larg == 2 else "mbcs", "ignore"); i += n * larg
        alvo = alvo or (textos.get(8, "") if textos.get(8, "").lower().endswith(".exe") else ""); return (alvo, textos.get(32, "")) if alvo else None
    except (struct.error, ValueError, IndexError):
        return None


def mesmo_programa(alvo, exe):
    """O programa da janela é o do atalho? O mesmo arquivo; ou a mesma pasta, quando o atalho aponta para um abridor («Opera GX/launcher.exe» abre «Opera GX/120.0/opera.exe»)."""
    a, e = (os.path.normcase(os.path.normpath(x)) for x in (alvo, exe))
    if a == e:
        return True
    pasta, nome = os.path.split(a)
    return os.path.basename(e) == nome and len(nome) > 4 and (e.startswith(pasta + os.sep) or os.path.dirname(os.path.dirname(e)) == os.path.dirname(pasta)) or any(p in nome for p in PORTEIROS) and nome != "explorer.exe" and e.startswith(pasta + os.sep)


def achar_janela(o_que, nome, atalho, janelas):
    """A janela que já é desse programa, ou None. `janelas` = [(janela, título, programa, classe)], da mais recente para a mais antiga; `atalho` = (programa, argumentos) de dentro do .lnk."""
    if t := PELO_TITULO.get(o_que.lower()):
        return next((h for h, titulo, _, _ in janelas if liso(titulo).startswith(t) or liso(titulo).endswith("- " + t)), None)
    if o_que.lower() == "explorer.exe":
        return next((h for h, _, _, c in janelas if c == "CabinetWClass"), None)
    alvo, args = atalho or (o_que, "")
    if os.path.basename(alvo).lower() in ("cmd.exe", "powershell.exe", "pwsh.exe", "python.exe", "pythonw.exe", "wscript.exe", "explorer.exe", "rundll32.exe", "control.exe", "mmc.exe", "java.exe", "javaw.exe"):      # o mesmo programa serve a muita coisa: só o nome no título diz qual
        pelo_nome = True
    else:
        pelo_nome = bool(re.search(r"--app|--profile|\.(?:js|py|bat|cmd|ps1|html?)\b|https?:", args, re.I))
    for h, titulo, exe, _ in janelas:
        if (mesmo_programa(alvo, exe) if os.path.dirname(alvo) else os.path.basename(exe).lower() == alvo.lower()) and (not pelo_nome or set(liso(nome).split()) <= set(re.findall(r"[a-z0-9]+", liso(titulo)))):
            return h
    return None


def programa_da(janela):
    """O caminho do programa dono da janela, ou ''."""
    pid = w.DWORD(); u32.GetWindowThreadProcessId(janela, ctypes.byref(pid)); p = k32.OpenProcess(0x1000, False, pid.value)      # só o nome: funciona também com programa de administrador
    if not p:
        return ""
    try:
        b, n = ctypes.create_unicode_buffer(1024), w.DWORD(1024)
        return b.value if k32.QueryFullProcessImageNameW(p, 0, b, ctypes.byref(n)) else ""
    finally:
        k32.CloseHandle(p)


# ── abas ──
NAVEGADORES = {"chrome.exe", "msedge.exe", "opera.exe", "brave.exe", "vivaldi.exe", "firefox.exe", "chromium.exe", "arc.exe"}
TITULOS = {"maps": "google maps", "google maps": "google maps", "mapa": "google maps", "mapas": "google maps", "google": "google", "gmail": "gmail", "email": "gmail", "youtube": "youtube", "drive": "google drive", "google drive": "google drive", "agenda": "google agenda|google calendar|agenda",
           "google agenda": "google agenda|google calendar|agenda", "calendario": "google agenda|google calendar|agenda", "google fotos": "google fotos|google photos", "planilhas google": "planilhas google|google sheets", "whatsapp web": "whatsapp", "wikipedia": "wikipedia", "google tradutor": "google tradutor|google translate",
           "tradutor": "google tradutor|google translate", "claude": "claude", "chatgpt": "chatgpt", "mercado livre": "mercado livre", "amazon": "amazon.com.br|amazon"}


def limpo(titulo):
    """O título da aba sem o que o navegador pendura nele: «(3) YouTube - Uso da memória - 210 MB»."""
    t = liso(titulo); t = re.sub(r" ?[-–—] ?(?:uso (?:da|de) memoria|memory usage|parte do grupo|part of group|audio|reproduzindo|playing|inativ|hibern|sem som|muted)\b.*$", "", t)
    t = re.sub(r" ?[-–—] ?(?:opera|google chrome|mozilla firefox|brave|vivaldi|(?:[^-–—]+[-–—] ?)?microsoft\W*edge)$", "", t)
    return " ".join(re.sub(r"^\(\d+\+?\) ?", "", t).split())


def achar_aba(nome, aprendido, abas):
    """A aba do site, entre [(janela, título, guia)], ou None. Vale o título ser o nome do site, ou acabar nele («Clipe - YouTube»), ou ser um que ele já teve (`aprendido`)."""
    nomes = [n for n in TITULOS.get(liso(nome), liso(nome)).split("|") if n]; melhor = None
    for a in abas:
        t = limpo(a[1]); nota = 3 if t in nomes or t in aprendido else 2 if any(re.search(rf"(?:^|[-–—|:·] ?){re.escape(n)}$", t) or re.match(rf"{re.escape(n)} ?[-–—|:·]", t) for n in nomes) else 0
        if nota and (melhor is None or nota > melhor[0]):
            melhor = nota, a
    return melhor and melhor[1]


class Abas:
    """As abas dos navegadores abertos, lidas por trás (a leitura leva de 50 a 300 ms por janela) e guardadas por alguns segundos."""

    def __init__(self, rotulos, janelas):
        """`janelas()` = [(janela, título, programa, classe)]."""
        self.rotulos, self.janelas, self.lista, self.quando, self._pede, self._trava = rotulos, janelas, [], 0.0, threading.Event(), threading.Lock()

    def ler(self, velha=2.5):
        """Lê de novo, se a última leitura já passou de `velha` segundos."""
        with self._trava:
            if time.perf_counter() - self.quando > velha and self.rotulos.ok:
                lista = []
                for h, titulo, exe, c in self.janelas():
                    if c in ("Chrome_WidgetWin_1", "MozillaWindowClass") and os.path.basename(exe).lower() in NAVEGADORES:      # muito programa é feito com o miolo do Chrome e não tem aba nenhuma
                        try:
                            g = [(h, t, g) for t, g in self.rotulos.guias(h)]
                        except Exception:                      # navegador que fechou no meio
                            g = []
                        lista += g or [(h, titulo, None)]      # sem ver as abas, ao menos a da frente dá para saber: é o título da janela
                self.lista, self.quando = lista, time.perf_counter()
        return self.lista

    def achar(self, nome, aprendido=()):
        """Vale a leitura feita enquanto ela falava: na hora de agir não se lê de novo, a não ser que seja velha demais."""
        return achar_aba(nome, aprendido, self.ler(12))
