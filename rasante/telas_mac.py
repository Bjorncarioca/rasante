"""A tela de verdade do Mac: olhos (captura), mãos (mouse e teclado) e o nome do que está em cada ponto (Acessibilidade da Apple). O mesmo contrato de `telas_windows.TelaWindows`: o resto do Rasante não sabe em que computador está.
Aqui tudo se mede em pontos, com o zero no alto do monitor principal. O Mac pede três licenças à pessoa, uma vez: Microfone, Gravação de Tela e Acessibilidade. Sem a segunda, a foto sai sem as janelas; sem a terceira, o Mac não deixa clicar nem digitar."""
import io, os, re, subprocess, tempfile, threading, time
import ApplicationServices as AX
import Quartz as Q
from AppKit import NSRunningApplication
from PIL import Image
from . import abertos
from .cerebro import Foto
from .memoria import Baixados
from .reflexos import escolher
from .rota import desenho, resumo, rota
from .teclas_mac import combinacao
from .telas import LARGURA_IA, aguardar, assentada, mudou, trocou
from .travas import e_busca, liso, nome
from .voo import Cancelado, Encerrado, Pausa

NAVEGADORES = {"com.google.Chrome", "com.apple.Safari", "com.microsoft.edgemac", "com.operasoftware.Opera", "com.operasoftware.OperaGX", "com.brave.Browser", "company.thebrowser.Browser", "org.mozilla.firefox", "com.vivaldi.Vivaldi", "org.chromium.Chromium", "com.google.chrome.for.testing"}
CLICAVEIS = {"AXButton", "AXLink", "AXMenuItem", "AXMenuBarItem", "AXCheckBox", "AXRadioButton", "AXPopUpButton", "AXMenuButton", "AXTextField", "AXTextArea", "AXComboBox", "AXSearchField", "AXTab", "AXDisclosureTriangle", "AXSwitch", "AXSlider"}
CAMPOS, LINHAS, BOTOES = {"AXTextField", "AXTextArea", "AXComboBox", "AXSearchField"}, {"AXRow", "AXCell", "AXOutlineRow"}, ("AXButton", "AXLink", "AXMenuItem", "AXMenuButton", "AXPopUpButton")
HUMANO, MOVEU, TECLOU, ROLOU, APERTOS = 1, 5, 10, 22, (1, 3, 25)      # 1 = só o que vem de um aparelho de verdade: os nossos toques entram depois desse ponto, e por isso não contam como a pessoa
DADOS = ("AXRole", "AXSubrole", "AXTitle", "AXDescription", "AXValue", "AXPosition", "AXSize", "AXChildren", "AXHelp", "AXPlaceholderValue")


# ── acessibilidade ──
def _erro(x):
    """O lugar de um atributo que não existe vem com um valor de erro."""
    try:
        return x is None or AX.CFGetTypeID(x) == AX.AXValueGetTypeID() and AX.AXValueGetType(x) == 5
    except Exception:
        return False


def _ler(e, *quais):
    """Vários atributos de uma vez: ida e volta ao programa custa caro. O que não existe vem None."""
    erro, v = AX.AXUIElementCopyMultipleAttributeValues(e, list(quais), 0, None)
    return [None] * len(quais) if erro or v is None else [None if _erro(x) else x for x in v]


def _um(e, qual):
    erro, v = AX.AXUIElementCopyAttributeValue(e, qual, None); return None if erro else v


def _par(v, tipo):
    """Um ponto (1) ou um tamanho (2): (a, b), ou None."""
    try:
        ok, p = AX.AXValueGetValue(v, tipo, None); return None if not ok else (p.x, p.y) if tipo == 1 else (p.width, p.height)
    except Exception:
        return None


def _area(pos, tam):
    p, t = _par(pos, 1), _par(tam, 2); return (round(p[0]), round(p[1]), round(t[0]), round(t[1])) if p and t and t[0] > 0 and t[1] > 0 else None


def _pid(e):
    try:
        erro, p = AX.AXUIElementGetPid(e, None); return 0 if erro else int(p)
    except Exception:
        return 0


def _texto(*vs):
    return next((s for v in vs if isinstance(v, str) and (s := " ".join(v.split()))), "")


def andar(raiz, maximo=2600, prazo=1.4, entra=lambda papel: True):
    """Cada item da janela, na ordem da tela: (item, papel, subpapel, nome, valor, área). Para quando acaba o prazo: uma página enorme não pode segurar a fala."""
    fim, n, pilha = time.perf_counter() + prazo, 0, [(raiz, 0)]
    while pilha and n < maximo and time.perf_counter() < fim:
        e, f = pilha.pop(); n += 1; papel, sub, tit, desc, val, pos, tam, filhos, ajuda, dica = _ler(e, *DADOS); papel = str(papel or "")
        yield e, papel, str(sub or ""), _texto(tit, desc, dica, ajuda), val, _area(pos, tam)
        if f < 60 and filhos is not None and (entra(papel) or not f):
            pilha += [(x, f + 1) for x in reversed(list(filhos))]


def janelas(menos=0):
    """O que está na tela, da frente para trás: [(número, processo, dono, título, (x, y, l, a))]. Só janela de programa; `menos`: o nosso processo."""
    saiu = []
    for j in Q.CGWindowListCopyWindowInfo(Q.kCGWindowListOptionOnScreenOnly | Q.kCGWindowListExcludeDesktopElements, Q.kCGNullWindowID) or ():
        b = j.get("kCGWindowBounds") or {}; pid = int(j.get("kCGWindowOwnerPID", 0))
        if j.get("kCGWindowLayer", 1) == 0 and pid != menos and j.get("kCGWindowAlpha", 1) > 0 and b.get("Width", 0) > 60 and b.get("Height", 0) > 40:
            saiu.append((int(j["kCGWindowNumber"]), pid, str(j.get("kCGWindowOwnerName") or ""), str(j.get("kCGWindowName") or ""), tuple(round(b[k]) for k in ("X", "Y", "Width", "Height"))))
    return saiu


def _programa(pid):
    """(identidade, caminho) do programa dono do processo."""
    a = NSRunningApplication.runningApplicationWithProcessIdentifier_(pid); u = a.bundleURL() if a else None; return (str(a.bundleIdentifier() or "") if a else "", str(u.path()) if u else "")


def pid_da_frente():
    j = janelas(); return j[0][1] if j else 0


def programa_da_frente():
    j = janelas(); return os.path.splitext(os.path.basename(_programa(j[0][1])[1]))[0] if j else ""


def largado_ha():
    """Segundos desde o último toque da pessoa no teclado ou no mouse."""
    return min(Q.CGEventSourceSecondsSinceLastEventType(HUMANO, t) for t in (MOVEU, TECLOU, ROLOU, *APERTOS))


def na_bateria():
    try:
        return "Battery Power" in subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return False


def licencas():
    """O que a pessoa já deixou: {tela, controle}."""
    return {"tela": bool(Q.CGPreflightScreenCaptureAccess()), "controle": bool(AX.AXIsProcessTrusted())}


# ── a pessoa ──
class Pessoa:
    """Quando a PESSOA mexe no mouse ou digita. O Mac conta separado o que vem de um aparelho de verdade; nenhuma tecla é lida, só o horário."""
    funciona, como = True, ""

    def __init__(self, minha_janela=lambda: False):
        self.quando, self.motivo, self.minha, self.ligada, self._desde, self._de = None, "", minha_janela, False, 0.0, None

    def ligar(self, sim=True):
        self.quando, self.ligada, self._desde, self._de = None, sim, time.perf_counter(), None

    def encerrar(self):
        self.ligada = False

    def parada_ha(self):
        return float("inf") if self.quando is None else time.perf_counter() - self.quando

    def olhar(self, pos, voando, ha=lambda t: Q.CGEventSourceSecondsSinceLastEventType(HUMANO, t)):
        """`pos`: o cursor agora; `voando`: o cursor é nosso neste instante. Esbarrão de mouse (menos de 12 pontos) não conta."""
        if not self.ligada:
            return
        agora = time.perf_counter(); novo = lambda t: (i := ha(t)) < .15 and agora - i > self._desde
        if any(map(novo, APERTOS)):
            self._foi("clicou", agora)
        elif novo(ROLOU):
            self._foi("rolou a tela", agora)
        elif novo(TECLOU) and not self.minha() and not Q.CGEventSourceKeyState(HUMANO, 53):
            self._foi("voltou a digitar", agora)
        elif novo(MOVEU):
            self._de = self._de or (pos, agora)
            if abs(pos[0] - self._de[0][0]) + abs(pos[1] - self._de[0][1]) > 12 or voando and agora - self._de[1] > .12:
                self._foi("pegou o mouse", agora)
        elif ha(MOVEU) > .5:
            self._de = None

    def _foi(self, motivo, agora):
        self.quando, self.motivo = agora, motivo


class TelaMac:
    iguais, calma, escrito = 1, False, 0

    def __init__(self, mostrar=lambda tipo, **k: None, velocidade=1.0, minha_janela=lambda: False, camada=lambda: None, gravando=lambda: 0):
        self.mostrar, self.velocidade, self.camada, self.gravando = mostrar, velocidade, camada, gravando; self.escondida = threading.Event(); self._baixados, self.pessoa = Baixados(), Pessoa(minha_janela)
        self.antes, self._filme, self._lista, self._onde, self._voo, self._vez, self._clicando, self._voando, self.motivo, self.meus, self.s_nomes = None, None, None, None, None, 0, False, False, "", [], 0.0
        self.parou, self.cancelar, self._pede, self._pede_nomes, self._leme, self._trava = threading.Event(), threading.Event(), threading.Event(), threading.Event(), threading.Lock(), threading.Lock()
        self._fonte = Q.CGEventSourceCreate(Q.kCGEventSourceStateCombinedSessionState); self._sistema = AX.AXUIElementCreateSystemWide(); AX.AXUIElementSetMessagingTimeout(self._sistema, .6); self._acordados = set()
        self.quadro()
        for f in (self._vigiar, self._fotografar, self._nomear):
            threading.Thread(target=f, daemon=True).start()

    # ── a pessoa manda ──
    def _pos(self):
        p = Q.CGEventGetLocation(Q.CGEventCreate(None)); return round(p.x), round(p.y)

    def _vigiar(self):
        esc, antes = [], False
        while not self.parou.is_set():
            agora = bool(Q.CGEventSourceKeyState(HUMANO, 53))
            if agora and not antes:
                esc = [t for t in esc if time.perf_counter() - t < .8] + [time.perf_counter()]
                if len(esc) >= 2:
                    self.motivo = "Esc duas vezes"; self.parou.set()
            antes = agora; self.pessoa.olhar(self._pos(), self._voando); time.sleep(.02)

    def _checar(self):
        if self.parou.is_set():
            raise Encerrado(self.motivo)
        if self.cancelar.is_set():
            raise Cancelado
        if self.pessoa.quando is not None:
            raise Pausa(self.pessoa.motivo)

    def quieto(self, s=1.6):
        return self.pessoa.parada_ha() >= s and largado_ha() >= min(s, .6) and not any(Q.CGEventSourceButtonState(HUMANO, b) for b in (0, 1))

    def retomar(self):
        self._onde = None; self.pessoa.ligar()

    # ── o que já está aberto ──
    def _frente(self):
        """(número, processo, dono, título, área) da janela da frente que não é nossa, ou None."""
        j = janelas(self.camada() or 0); return j[0] if j else None

    def _app(self, pid):
        """O programa, para a acessibilidade. Navegador e programa feito em Chromium só contam o que há na página depois de pedirem."""
        a = AX.AXUIElementCreateApplication(pid); AX.AXUIElementSetMessagingTimeout(a, .6)
        if pid not in self._acordados:
            self._acordados.add(pid); AX.AXUIElementSetAttributeValue(a, "AXManualAccessibility", True)
            if _programa(pid)[0] in NAVEGADORES - {"com.apple.Safari"}:
                AX.AXUIElementSetAttributeValue(a, "AXEnhancedUserInterface", True)
        return a

    def _janela_ax(self):
        j = self._frente()
        if not j:
            return None
        a = self._app(j[1]); w = _um(a, "AXFocusedWindow"); w = w if w is not None else _um(a, "AXMainWindow"); return w if w is not None else next(iter(_um(a, "AXWindows") or ()), None)

    def _trazer_pid(self, pid, janela=None):
        a = self._app(pid)
        if janela is not None:
            AX.AXUIElementSetAttributeValue(janela, "AXMinimized", False); AX.AXUIElementPerformAction(janela, "AXRaise")
        AX.AXUIElementSetAttributeValue(a, "AXFrontmost", True); r = NSRunningApplication.runningApplicationWithProcessIdentifier_(pid); r and r.activateWithOptions_(3); fim = time.perf_counter() + .9
        while time.perf_counter() < fim:
            if (j := self._frente()) and j[1] == pid:
                return True
            time.sleep(.03)
        return False

    def ir_para_programa(self, o_que, nome, atalho=None):
        """Traz para a frente a janela que esse programa já tem. False = não está aberto."""
        self._checar(); pid = next((j[1] for j in janelas(self.camada() or 0) if _programa(j[1])[1] == o_que), None); return bool(pid) and self._trazer_pid(pid)

    def _guias(self):
        """As abas dos navegadores abertos: [(processo, janela, título, guia)]."""
        saiu = []
        for pid in dict.fromkeys(j[1] for j in janelas(self.camada() or 0)):
            if _programa(pid)[0] in NAVEGADORES:
                for w in _um(self._app(pid), "AXWindows") or ():
                    saiu += [(pid, w, tit, e) for e, papel, sub, tit, val, area in andar(w, 500, .5, lambda p: p != "AXWebArea") if tit and (papel == "AXTab" or papel == "AXRadioButton" and sub in ("AXTabButton", ""))]
        return saiu

    def ir_para_site(self, nome, titulos=(), url="", site=""):
        """Vai para a aba desse site, se há uma, e confere o endereço. False = não há, ou não deu."""
        self._checar()
        if site and not url and mesmo_site(self.site_da_frente(), site):
            return True
        g = self._guias(); a = abertos.achar_aba(nome, titulos, [((pid, w), t, e) for pid, w, t, e in g]) if g else None
        if not a:
            return False
        (pid, w), _, guia = a; AX.AXUIElementPerformAction(guia, "AXPress")
        if not self._trazer_pid(pid, w):
            return False
        fim = time.perf_counter() + .8
        while site and time.perf_counter() < fim and not mesmo_site(self.site_da_frente(), site):
            time.sleep(.05)
        if site and not mesmo_site(self.site_da_frente(), site):
            return False
        return self._navegar(url) if url else True

    def _pagina(self):
        """A página do navegador da frente, para a acessibilidade, ou None."""
        j = self._frente(); w = self._janela_ax() if j and _programa(j[1])[0] in NAVEGADORES else None
        return next((e for e, papel, *_ in andar(w, 400, .5, lambda p: p != "AXWebArea") if papel == "AXWebArea"), None) if w is not None else None

    def url_da_frente(self):
        p = self._pagina(); u = _um(p, "AXURL") if p is not None else None; return str(u.absoluteString() if hasattr(u, "absoluteString") else u or "")

    def site_da_frente(self):
        m = re.match(r"https?://(?:www\.)?([^/?#]+)", self.url_da_frente(), re.I); return m[1].lower() if m else None

    def navegar_aqui(self, url):
        c = self.campo_em_foco()
        if c and str(c[1]).strip() and not e_busca(self.nome_do_campo()):
            return False
        return self._navegar(url)

    def _navegar(self, url):
        """Escreve o endereço na barra do navegador. Só escreve se o foco foi mesmo para ela."""
        j = self._frente(); self.tecla("Ctrl+L"); fim = time.perf_counter() + .8
        while time.perf_counter() < fim:
            a = self._foco_area()
            if j and a and a[1] < j[4][1] + 170 and a[3] < 90 and self.campo_em_foco():
                self._checar(); self.digitar(url); self.tecla("Delete"); self.tecla("Enter"); return True
            time.sleep(.03)
        return False

    def titulo_do_meu(self):
        return _texto(*_ler(self.meus[-1][2], "AXTitle", "AXDescription")) if self.meus and self.meus[-1][0] == "aba" else ""

    def abrir_na_frente(self, abrir, site=False, maximo=5.0):
        """Abre, e o que nasceu do pedido é dele. O Mac já traz para a frente o que se abre."""
        self._checar(); antes = {j[0] for j in janelas()}; tinha = {AX.CFHash(g[3]) for g in self._guias()} if site else set(); abrir()

        def guardar():
            self.parou.wait(2.2)
            if self.parou.is_set() or self.pessoa.quando is not None:
                return
            if site:
                novas = [g for g in self._guias() if AX.CFHash(g[3]) not in tinha]; len(novas) == 1 and self.meus.append(("aba", novas[0][0], novas[0][3]))
            elif (j := self._frente()) and j[0] not in antes:
                self.meus.append(("janela", j[1], self._janela_ax()))
        threading.Thread(target=guardar, daemon=True).start()

    def fechar_janela(self):
        self._checar(); w = self._janela_ax(); b = _um(w, "AXCloseButton") if w is not None else None
        if b is not None:
            AX.AXUIElementPerformAction(b, "AXPress")

    def minimizar(self):
        self._checar(); w = self._janela_ax()
        if w is not None:
            AX.AXUIElementSetAttributeValue(w, "AXMinimized", True)

    def fechar_meus(self):
        n, meus, self.meus = 0, self.meus, []
        for q, pid, e in reversed(meus):
            self._checar()
            if q == "janela" and e is not None and (b := _um(e, "AXCloseButton")) is not None:
                AX.AXUIElementPerformAction(b, "AXPress"); n += 1
            elif q == "aba" and AX.AXUIElementPerformAction(e, "AXPress") == 0 and self._trazer_pid(pid):
                time.sleep(.15)
                if _um(e, "AXValue"):                          # é mesmo ela que está na frente
                    self.tecla("Ctrl+W"); n += 1; time.sleep(.15)
        return n

    # ── olhos ──
    def _monitor(self):
        """O monitor da janela que está na frente: (esquerda, alto, direita, baixo), em pontos."""
        j = self._frente(); qual = Q.CGMainDisplayID()
        if j:
            erro, ds, n = Q.CGGetDisplaysWithPoint((j[4][0] + j[4][2] / 2, j[4][1] + j[4][3] / 2), 1, None, None)
            qual = ds[0] if not erro and n else qual
        b = Q.CGDisplayBounds(qual); return round(b.origin.x), round(b.origin.y), round(b.origin.x + b.size.width), round(b.origin.y + b.size.height)

    def _camada_num(self):
        """A nossa janela transparente, que fica por cima de tudo: a foto sai do que está embaixo dela."""
        meu = self.camada() or 0
        if not meu:
            return 0
        l = [(int(j.get("kCGWindowLayer", 0)), int(j["kCGWindowNumber"])) for j in Q.CGWindowListCopyWindowInfo(Q.kCGWindowListOptionOnScreenOnly, Q.kCGNullWindowID) or () if int(j.get("kCGWindowOwnerPID", 0)) == meu and j.get("kCGWindowLayer", 0) > 100]; return max(l)[1] if l else 0

    def _imagem(self, area):
        im = None
        try:
            n = self._camada_num(); c = Q.CGWindowListCreateImage(Q.CGRectMake(area[0], area[1], area[2] - area[0], area[3] - area[1]), Q.kCGWindowListOptionOnScreenBelowWindow if n else Q.kCGWindowListOptionOnScreenOnly, n or Q.kCGNullWindowID, Q.kCGWindowImageNominalResolution)
            if c is not None and Q.CGImageGetWidth(c) > 1:
                l, a = Q.CGImageGetWidth(c), Q.CGImageGetHeight(c); im = Image.frombuffer("RGBA", (l, a), bytes(Q.CGDataProviderCopyData(Q.CGImageGetDataProvider(c))), "raw", "BGRA", Q.CGImageGetBytesPerRow(c), 1).convert("RGB")
        except (AttributeError, TypeError, ValueError):
            pass
        return im or self._pela_ferramenta(area)               # Mac que já não tem o jeito antigo: a ferramenta do próprio sistema

    @staticmethod
    def _pela_ferramenta(area):
        f = os.path.join(tempfile.gettempdir(), f"rasante-{os.getpid()}-{threading.get_ident()}.jpg")
        try:
            subprocess.run(["/usr/sbin/screencapture", "-x", "-t", "jpg", "-R", f"{area[0]},{area[1]},{area[2] - area[0]},{area[3] - area[1]}", f], timeout=5, capture_output=True)
            with Image.open(f) as i:
                return i.convert("RGB")
        except (OSError, subprocess.SubprocessError) as e:
            raise OSError("o Mac não deixou fotografar a tela") from e
        finally:
            if os.path.exists(f):
                os.unlink(f)

    def _tirar(self):
        t0, area = time.perf_counter(), self._monitor(); im = self._imagem(area); p = im.resize((LARGURA_IA, round(im.height * LARGURA_IA / im.width)), Image.BILINEAR); q = p.resize((1024, round(p.height * 1024 / LARGURA_IA)), Image.BILINEAR); g, h = io.BytesIO(), io.BytesIO()
        p.save(g, "JPEG", quality=60); q.save(h, "JPEG", quality=60); return t0, Foto(g.getvalue(), h.getvalue(), LARGURA_IA / 1024), q.convert("L").resize((160, 100)), area

    def antecipar(self, foto=True):
        self._pede_nomes.set()
        if foto:
            self._pede.set()

    def _ler_janela(self):
        """Tudo o que há na janela da frente, com nome e lugar: ((janela, título), quando, [(nome, x, y, l, a, papel, item)], [(texto, área, item)])."""
        with self._trava:
            j, w, t0 = self._frente(), self._janela_ax(), time.perf_counter(); itens, textos = [], []
            if j is None or w is None:
                return None
            for e, papel, sub, tit, val, area in andar(w):
                if papel == "AXStaticText" and (t := _texto(val, tit)):
                    textos.append((t, area, e))
                elif papel in CLICAVEIS and area:
                    n = tit or (_texto(val) if papel != "AXCheckBox" else "") or " ".join(_texto(v, t2) for _, p2, _, t2, v, _ in andar(e, 12, .05) if p2 in ("AXStaticText", "AXImage") and _texto(v, t2))[:120]
                    if n:
                        itens.append((n[:200], *area, papel, e))
            self._lista = (j[0], j[3]), time.perf_counter(), itens, textos; self.s_nomes = time.perf_counter() - t0; return self._lista

    def _nomear(self):
        vista = None
        while not self.parou.is_set():
            pediu = self._pede_nomes.wait(.25); self._pede_nomes.clear()
            try:
                j = self._frente(); chave = j and (j[0], j[3])
                if chave and (pediu or chave != vista):
                    vista = chave; self._ler_janela()
            except Exception:                                  # janela que fechou no meio
                pass

    def nomes(self):
        l, j = self._lista, self._frente(); return [x[:5] for x in l[2]] if l and j and l[0][0] == j[0] and time.perf_counter() - l[1] < 12 else []

    def reler(self, desde=0.0):
        """Lê agora os nomes da janela da frente, para o passo que a IA mandou sem ver a tela: o que `_nomear` leu pode ser da página de antes, com o mesmo título."""
        try:
            return self._ler_janela() is not None
        except Exception:                                      # janela que fechou no meio
            return False

    def visivel(self, dito, adotar=True):
        n = self.nomes()
        if not n:
            return None
        m = self._monitor(); achado = escolher(dito, [x for x in n if m[0] <= x[1] + x[3] / 2 < m[2] and m[1] <= x[2] + x[4] / 2 < m[3]])
        if not adotar:
            return achado
        self._adotar(m); return self._na_foto(achado)

    def _ate(self, e):
        """Rola até o item aparecer; devolve onde ele ficou."""
        AX.AXUIElementPerformAction(e, "AXScrollToVisible"); time.sleep(.25); return _area(*_ler(e, "AXPosition", "AXSize"))

    def trazer(self, dito):
        self._checar(); r = None
        try:
            l = self._lista if self._lista and time.perf_counter() - self._lista[1] < 4 else self._ler_janela(); itens = l[2] if l else []; a = escolher(dito, [x[:5] for x in itens]); x = next((x for x in itens if x[:5] == a), None) if a else None
            if x and (onde := self._ate(x[6])):
                r = x[0], *onde
        except Exception:                                      # janela que fechou, programa que não fala com a acessibilidade
            pass
        self._adotar(self._monitor()); return self._na_foto(r)

    def achar(self, texto):
        self._checar(); p, r = re.sub(r"\W+", "", liso(texto)), None
        try:
            l = self._ler_janela(); todos = [(t, e) for t, _, e in l[3] if p and p in re.sub(r"\W+", "", liso(t))] if l else []; self.iguais = len(todos) or 1
            if todos and (onde := self._ate(todos[0][1])):
                r = todos[0][0][:200], *onde
        except Exception:
            pass
        self._adotar(self._monitor()); return self._na_foto(r)

    def na_pagina(self, dito):
        d, l = " ".join(str(dito).split()).lower(), self._lista; return bool(l and any(x[0].lower() == d for x in l[2]))

    def _na_foto(self, achado):
        ax, ay = self.area[:2]; return achado and (achado[0], *(round(v) for v in ((achado[1] - ax) * self.k, (achado[2] - ay) * self.k, achado[3] * self.k, achado[4] * self.k)))

    def _fotografar(self):
        while not self.parou.is_set():
            if self._pede.wait(.2):
                self._pede.clear()
                try:
                    self._filme = self._tirar()
                except OSError:
                    pass

    def quadro(self, idade=0.0):
        f = self._filme
        if not (f and idade and time.perf_counter() - f[0] < idade):
            f = self._tirar()
        self._adotar(f[3]); return f[1], f[2]

    def _adotar(self, area):
        self.area = area; self.larg, self.alt = area[2] - area[0], area[3] - area[1]; self.k = LARGURA_IA / self.larg

    def assentar(self, espera_mudar=0.0, maximo=2.5, passo=.06):
        j, self.antes = assentada(self.quadro, self.antes if espera_mudar else None, espera_mudar, maximo, passo, 0 if maximo else .5, largar=self.cancelar.is_set); return j

    def aguardar(self, minimo=1.0, largar=lambda: False):
        return aguardar(self.quadro, self.antes, minimo, largar)

    def trocou(self, espera=.3):
        return trocou(self.quadro, self.antes, espera)

    def fez_efeito(self, espera=1.2):
        t0 = time.perf_counter()
        while not (foi := mudou(self.antes, self.quadro()[1], .35, fino=True)) and time.perf_counter() - t0 <= espera:
            time.sleep(.04)
        return foi

    def janela(self):
        j = self._frente(); return nome(f"{j[3]} - {j[2]}" if j and j[3] else j[2] if j else "", 200)

    # ── o que está em foco ──
    def _foco(self):
        return _um(self._sistema, "AXFocusedUIElement")

    def _foco_area(self):
        e = self._foco(); return _area(*_ler(e, "AXPosition", "AXSize")) if e is not None else None

    def campo_em_foco(self):
        e = self._foco()
        if e is None:
            return None
        papel, v = _ler(e, "AXRole", "AXValue"); ok = papel in CAMPOS
        if not ok and isinstance(v, str):
            erro, pode = AX.AXUIElementIsAttributeSettable(e, "AXValue", None); ok = not erro and bool(pode)
        return (str(AX.CFHash(e)), str(v or "")[:4000]) if ok else None

    def nome_do_campo(self):
        e = self._foco(); return " ".join(_texto(x) for x in _ler(e, "AXTitle", "AXDescription", "AXPlaceholderValue", "AXRoleDescription", "AXHelp", "AXIdentifier"))[:200].strip() if e is not None else ""

    def botao_em_foco(self):
        e = self._foco()
        if e is None:
            return ""
        papel, t, d = _ler(e, "AXRole", "AXTitle", "AXDescription"); return _texto(t, d)[:120] if papel in BOTOES else ""

    def senha_em_foco(self):
        e = self._foco(); return e is not None and _um(e, "AXSubrole") == "AXSecureTextField"

    def marca(self):
        j, c = self._frente(), self.campo_em_foco(); return (j[0] if j else 0), c[0] if c else self.site_da_frente() or (j[3] if j else "")

    def baixados(self):
        return self._baixados.novos()

    def texto(self):
        try:
            l = self._ler_janela(); return "\n".join(dict.fromkeys(t for t, _, _ in l[3]))[:24000] if l else ""
        except Exception:
            return ""

    # ── mãos ──
    def _ponto(self, x, y):
        return self.area[0] + max(0, min(self.larg - 1, round(x / self.k))), self.area[1] + max(0, min(self.alt - 1, round(y / self.k)))

    def rotulo(self, x, y):
        """O que o Mac diz que está ali: o item de dentro, e o botão, link ou linha de lista em volta dele."""
        saida = {"texto": "", "senha": False, "id": "", "pid": 0}; px, py = self._ponto(x, y); meu = self.camada()
        for _ in range(6):
            erro, e = AX.AXUIElementCopyElementAtPosition(self._sistema, px, py, None)
            if erro or e is None:
                return saida
            if not meu or _pid(e) != meu:
                break
            self.mostrar("mirar"); time.sleep(.04)
        saida["pid"] = _pid(e); saida["id"] = str(AX.CFHash(e))
        for _ in range(5):
            papel, sub, tit, desc, val, pai = _ler(e, "AXRole", "AXSubrole", "AXTitle", "AXDescription", "AXValue", "AXParent"); t = _texto(tit, desc, val if papel == "AXStaticText" else None); saida["senha"] |= sub == "AXSecureTextField"
            if papel in ("AXWebArea", "AXWindow", "AXScrollArea", "AXApplication"):
                break
            saida["texto"] = saida["texto"] or nome(t, 120)
            if papel in CLICAVEIS:
                saida["texto"] = nome(t, 120) or saida["texto"]; saida["id"] = str(AX.CFHash(e)); break
            if papel in LINHAS:
                saida["conteudo"] = True; break
            if pai is None:
                break
            e = pai
        return saida

    def _mandar(self, ev):
        Q.CGEventPost(Q.kCGSessionEventTap, ev)                # depois do ponto em que o Mac conta os aparelhos: assim o nosso toque não parece o da pessoa

    def _mover(self, x, y, palpite=False):
        self._checar(); px, py = self._ponto(x, y)
        with self._leme:
            if palpite and self._clicando:
                return
            self._vez += 1; meu = self._vez; ox, oy = self._pos()
        caminho = rota(ox, oy, px, py, self.velocidade, calma=self.calma); t0 = time.perf_counter(); self.mostrar("voar", x=px, y=py, de=[ox, oy], ms=round(1000 * caminho[-1][0]), pts=resumo(caminho, ox, oy), calma=self.calma); self._voando = True
        try:
            for t, cx, cy in caminho:
                while (falta := t - (time.perf_counter() - t0)) > 0:
                    time.sleep(min(falta, .004))
                self._checar()
                with self._leme:
                    if self._vez != meu:
                        return
                    self._mandar(Q.CGEventCreateMouseEvent(self._fonte, Q.kCGEventMouseMoved, (cx, cy), 0)); self._onde = round(cx), round(cy)
        finally:
            self._voando = False

    def adiantar(self, x, y):
        def ir():
            try:
                self._mover(x, y, palpite=True)
            except (Pausa, Encerrado, Cancelado):
                pass
        t = threading.Thread(target=ir, daemon=True); self._voo = t, (x, y); t.start()

    def clicar(self, x, y, vezes=1):
        with self._leme:
            self._clicando = True
        try:
            if (v := self._voo) and v[1] == (x, y):
                v[0].join(1)
            self._voo = None; alvo = self._ponto(x, y)
            if self._pos() != alvo:
                self._mover(x, y)
            time.sleep(.02); self._checar(); self.mostrar("clicar", x=alvo[0], y=alvo[1], duplo=vezes == 2)
            for i in range(1, vezes + 1):
                for q in (Q.kCGEventLeftMouseDown, Q.kCGEventLeftMouseUp):
                    ev = Q.CGEventCreateMouseEvent(self._fonte, q, alvo, 0); Q.CGEventSetIntegerValueField(ev, Q.kCGMouseEventClickState, i); self._mandar(ev); time.sleep(.012)
            self._onde = alvo
        finally:
            self._clicando = False

    def _bater(self, codigo, marcas=0, letras=None):
        for baixo in (True, False):
            ev = Q.CGEventCreateKeyboardEvent(self._fonte, codigo, baixo); Q.CGEventSetFlags(ev, marcas)
            if letras:
                Q.CGEventKeyboardSetUnicodeString(ev, len(letras.encode("utf-16-le")) // 2, letras)
            self._mandar(ev); time.sleep(.004)

    def digitar(self, t):
        j = self._frente(); alvo = j[0] if j else 0; self.escrito = 0; self.mostrar("digitar", **self._campo()); t = t.replace("\r", "")
        for i in range(0, len(t), 12):
            self._checar(); j = self._frente()
            if (j[0] if j else 0) != alvo:
                raise Pausa("a janela mudou enquanto eu digitava")
            self.escrito = i + 12
            for pedaco in re.findall(r"\n|[^\n]+", t[i:i + 12]):
                self._bater(36) if pedaco == "\n" else self._bater(0, 0, pedaco)
            time.sleep(.012)

    def tecla(self, t, mandado=False):
        c = combinacao(t, mandado)
        if not c:
            raise ValueError(f"tecla «{t}» não é minha")
        self._checar(); self._bater(*c)

    def rolar(self, x, y, linhas):
        self._mover(x, y); o = self._onde or (0, 0); self.mostrar("rolar", x=o[0], y=o[1], linhas=linhas); falta = int(linhas)
        while falta:
            p = max(-10, min(10, falta)); falta -= p; self._mandar(Q.CGEventCreateScrollWheelEvent(self._fonte, Q.kCGScrollEventUnitLine, 1, -p)); time.sleep(.01)

    def _campo(self):
        r = self._foco_area(); x, y = self._pos(); return dict(zip(("x", "y", "l", "a"), r if r and r[2] <= 1200 and r[3] <= 160 else (x, y, 0, 0)))

    def na_tela(self, forma, x, y, l=0, a=0):
        return desenho(forma, *self._ponto(x, y), l / self.k, a / self.k, self.area)

    def copiar(self, t):
        subprocess.run(["pbcopy"], input=str(t).encode(), env={**os.environ, "LC_CTYPE": "UTF-8"}, timeout=5)

    def print(self):
        from AppKit import NSImage, NSPasteboard
        f = os.path.join(tempfile.gettempdir(), f"rasante-print-{os.getpid()}.png"); self._imagem(self.area).save(f); p = NSPasteboard.generalPasteboard(); p.clearContents(); p.writeObjects_([NSImage.alloc().initWithContentsOfFile_(f)]); os.unlink(f)

    def fechar(self):
        self.parou.set(); self.pessoa.encerrar()


TelaWindows = TelaMac                                         # é com este nome que o motor a procura (`__init__.py`)


def mesmo_site(d, site):
    return bool(d) and (d == site or d.endswith("." + site) or "br." + d == site or (site, d) == ("sheets.google.com", "docs.google.com") or site == "google.com" and bool(re.fullmatch(r"google\.com?\.[a-z]{2}", d)))
