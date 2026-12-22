"""A tela de verdade do Windows: olhos (captura), mãos (mouse e teclado) e o nome do que está em cada ponto (acessibilidade do Windows).
A pessoa manda sempre: mexeu no mouse ou digitou, ele pausa e devolve; parou de mexer, ele olha de novo e continua. Esc duas vezes, o voo acaba. Nada é gravado em disco."""
import atexit, ctypes, io, re, threading, time
from ctypes import wintypes as w
from PIL import Image, ImageGrab
from . import abertos
from .cerebro import Foto
from .lente import Lente
from .memoria import Baixados
from .pessoa import Pessoa
from .reflexos import escolher, escolher_aba
from .rota import desenho, resumo, rota
from .telas import LARGURA_IA, aguardar, assentada, mudou, trocou
from .travas import SENSIVEIS, e_busca, liso, nome
from .voo import Cancelado, Encerrado, Pausa

u32 = ctypes.windll.user32
PUL = ctypes.POINTER(ctypes.c_ulong)
NOSSA = 0x0D17AD1                                             # carimbo das nossas teclas e cliques


class _TEC(ctypes.Structure):
    _fields_ = [("wVk", w.WORD), ("wScan", w.WORD), ("dwFlags", w.DWORD), ("time", w.DWORD), ("dwExtraInfo", PUL)]


class _MOU(ctypes.Structure):
    _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("mouseData", w.DWORD), ("dwFlags", w.DWORD), ("time", w.DWORD), ("dwExtraInfo", PUL)]


class _U(ctypes.Union):
    _fields_ = [("ki", _TEC), ("mi", _MOU)]


class _ENT(ctypes.Structure):
    _fields_ = [("type", w.DWORD), ("u", _U)]


class _FIO(ctypes.Structure):
    _fields_ = [("cbSize", w.DWORD), ("flags", w.DWORD), ("hwndActive", w.HWND), ("hwndFocus", w.HWND), ("hwndCapture", w.HWND), ("hwndMenuOwner", w.HWND), ("hwndMoveSize", w.HWND), ("hwndCaret", w.HWND), ("rcCaret", w.RECT)]


class _MONITOR(ctypes.Structure):
    _fields_ = [("cbSize", w.DWORD), ("rcMonitor", w.RECT), ("rcWork", w.RECT), ("dwFlags", w.DWORD)]


u32.MonitorFromWindow.restype, u32.MonitorFromWindow.argtypes = ctypes.c_void_p, (w.HWND, w.DWORD)
u32.GetMonitorInfoW.argtypes = (ctypes.c_void_p, ctypes.POINTER(_MONITOR))
_CADA = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
u32.GetForegroundWindow.restype = u32.GetWindow.restype = w.HWND


def _marca():
    return ctypes.cast(ctypes.c_void_p(NOSSA), PUL)


_nosso_tique = [0]                                            # quando foi o último toque que NÓS mandamos, no relógio do Windows


class _ULTIMO(ctypes.Structure):
    _fields_ = [("s", w.UINT), ("t", w.DWORD)]


def _enviar(*e):
    a = (_ENT * len(e))(*e); _nosso_tique[0] = ctypes.windll.kernel32.GetTickCount()
    if u32.SendInput(len(e), a, ctypes.sizeof(_ENT)) != len(e):
        raise PermissionError("o Windows não aceitou o toque (janela de administrador?)")


def _transferir(formato, dados, mais=None):
    """Põe na área de transferência. 13 = texto, 8 = imagem. `mais`: {nome do formato: bytes} que vão junto."""
    k = ctypes.WinDLL("kernel32"); u = ctypes.WinDLL("user32"); k.GlobalAlloc.restype = k.GlobalLock.restype = ctypes.c_void_p; k.GlobalAlloc.argtypes = (w.UINT, ctypes.c_size_t); k.GlobalLock.argtypes = k.GlobalUnlock.argtypes = k.GlobalFree.argtypes = (ctypes.c_void_p,); u.SetClipboardData.argtypes = (w.UINT, ctypes.c_void_p); u.SetClipboardData.restype = ctypes.c_void_p
    for _ in range(20):                                        # outro programa pode estar com ela aberta por um instante
        if u.OpenClipboard(None):
            break
        time.sleep(.02)
    else:
        raise OSError("a área de transferência está ocupada")
    try:
        u.EmptyClipboard()
        for f, d in ((formato, dados), *((u.RegisterClipboardFormatW(q), v) for q, v in (mais or {}).items())):
            h = k.GlobalAlloc(2, len(d)); ctypes.memmove(k.GlobalLock(h), d, len(d)); k.GlobalUnlock(h)
            if not u.SetClipboardData(f, h):
                k.GlobalFree(h); raise OSError("o Windows não aceitou a cópia")
    finally:
        u.CloseClipboard()


def copiar_segredo(t, some=45):
    """Copia uma senha que ela pediu: fora do histórico (Win+V) e da nuvem da área de transferência, e some sozinha em `some` segundos, se ainda for ela que está lá."""
    _transferir(13, (t + "\0").encode("utf-16-le"), {"ExcludeClipboardContentFromMonitorProcessing": b"\0\0\0\0", "CanIncludeInClipboardHistory": b"\0\0\0\0", "CanUploadToCloudClipboard": b"\0\0\0\0"}); vez = u32.GetClipboardSequenceNumber()

    def limpar():
        atexit.unregister(limpar)
        for _ in range(20):                                   # outro programa com a área de transferência na mão: insiste
            if u32.GetClipboardSequenceNumber() != vez:
                return
            if u32.OpenClipboard(None):
                u32.EmptyClipboard(); u32.CloseClipboard(); return
            time.sleep(.05)
    atexit.register(limpar)                                   # fechou o Rasante antes: ela também não fica lá
    c = threading.Timer(some, limpar); c.daemon = True; c.start()


def janelas():
    """{janela: título} das que aparecem na barra de tarefas."""
    d = {}

    def uma(h, _):
        if u32.IsWindowVisible(h) and not u32.GetWindowLongW(h, -20) & 0x80:      # 0x80 = janela de ferramenta
            b = ctypes.create_unicode_buffer(300); u32.GetWindowTextW(h, b, 300)
            if b.value:
                d[h] = b.value
        return True
    u32.EnumWindows(_CADA(uma), 0)
    return d


NAVEGADORES = ("Chrome_WidgetWin_1", "MozillaWindowClass", "ApplicationFrameWindow")
PAGINA = "Chrome_RenderWidgetHostHWND"                        # a página, dentro de um navegador da família do Chrome


def paginas(h):
    """As páginas visíveis dentro da janela. No Opera GX é o único caminho até os links: pela janela o Windows mostra 11 itens, pela página 291 (medido em 15/12/2026)."""
    d = []

    def uma(x, _):
        if u32.IsWindowVisible(x) and classe(x) == PAGINA:
            d.append(x)
        return True
    u32.EnumChildWindows(h, _CADA(uma), 0)
    return d


def classe(h):
    b = ctypes.create_unicode_buffer(80); u32.GetClassNameW(h, b, 80)
    return b.value


def qual_abriu(antes, agora, frente, site, classe):
    """A janela que nasceu com o nosso pedido. Num site, também a do navegador que trocou de título (ganhou a aba); outro programa que muda o título sozinho (um relógio, um vídeo) não é."""
    novas = [h for h in agora if h not in antes and (not site or classe(h) in NAVEGADORES)]
    return novas[0] if novas else next((h for h, t in agora.items() if site and h != frente and h in antes and antes[h] != t and classe(h) in NAVEGADORES), None)


BARRA = re.compile(r"\b(?:barra de endereco|campo de endereco|address (?:and search )?(?:bar|field)|endereco e pesquisa)")


def junto(t):
    """Só as letras e os números, sem acento: a mesma frase, venha ela partida em quantos pedaços vier."""
    return re.sub(r"\W+", "", liso(str(t or "")))


def pedacos(lidos):
    """Os pedaços de texto de uma página, na ordem, sem o eco: um link costuma vir duas vezes, como link e como o texto dentro dele. `lidos` = (letras, é texto puro?, item)."""
    eco = None
    for letras, puro, item in lidos:
        if letras and not (puro and letras == eco):
            yield letras, puro, item
        eco = None if puro else letras


def saiu_do_caminho(p, caminho, folga=12):
    """O cursor está fora do trecho que ele mesmo acabou de percorrer? Então alguém o moveu."""
    def dist(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]; n = dx * dx + dy * dy; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n)) if n else 0
        return abs(p[0] - a[0] - t * dx) + abs(p[1] - a[1] - t * dy)
    return min(dist(a, b) for a, b in zip(caminho, caminho[1:] or caminho)) > folga


def dominio_escrito(t):
    """«https://mail.google.com/mail/u/0» e «mail.google.com/mail» → «mail.google.com». O que não é endereço de site → None."""
    m = re.match(r"(?:https?://)?(?:www\.)?((?:[a-z0-9-]+(?:\.[a-z0-9-]+)+|localhost)(?::\d+)?)(?:[/?#]|$)", str(t).strip(), re.I)
    return m[1].lower() if m else None


def mesmo_site(d, site):
    """`d`, o domínio da barra, é o `site`? Vale uma casa dele (m.youtube.com) e o Google de cada país; «youtube.com.golpe.net» não."""
    return bool(d) and (d == site or d.endswith("." + site) or "br." + d == site or (site, d) == ("sheets.google.com", "docs.google.com") or site == "google.com" and bool(re.fullmatch(r"google\.com?\.[a-z]{2}", d)))


def escondida(h):
    """Janela que o Windows guarda viva mas não mostra (programa da loja suspenso, outra área de trabalho)."""
    v = w.DWORD(); ctypes.windll.dwmapi.DwmGetWindowAttribute(w.HWND(h), 14, ctypes.byref(v), 4)
    return bool(v.value)


def caixa(h):
    """(x1, y1, x2, y2) da janela na tela, sem a borda invisível que o Windows 10 e 11 põem em volta dela."""
    r = w.RECT()
    if ctypes.windll.dwmapi.DwmGetWindowAttribute(w.HWND(h), 9, ctypes.byref(r), ctypes.sizeof(r)):      # 9 = a moldura que se vê
        u32.GetWindowRect(h, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def so_isso(im, area, caixas):
    """A foto toda preta, menos as `caixas` (em pixels da tela; `area` é o pedaço da tela que a foto mostra)."""
    fundo = Image.new("RGB", im.size)
    for x1, y1, x2, y2 in caixas:
        c = (max(x1, area[0]) - area[0], max(y1, area[1]) - area[1], min(x2, area[2]) - area[0], min(y2, area[3]) - area[1])
        if c[2] > c[0] and c[3] > c[1]:
            fundo.paste(im.crop(c), c[:2])
    return fundo


def para_frente(h):
    """O Windows só deixa trazer uma janela para a frente a quem mandou o último toque: um movimento de mouse de zero pixel resolve."""
    _enviar(_ENT(0, _U(mi=_MOU(0, 0, 0, 0x0001, 0, _marca()))))
    if u32.IsIconic(h):
        u32.ShowWindow(h, 9)
    u32.SetForegroundWindow(h)
    return u32.GetForegroundWindow() == h


def devolver_foco(camada, dela=None):
    """Fechou a nossa caixa de digitar, e o Windows entrega o teclado a quem estiver logo abaixo: a barra de tarefas, um painel flutuante. Ele volta para a janela em que a pessoa estava, a de cima entre as comuns. Se já está numa delas, nada muda. `dela`: a janela em que ela estava; só serve se é das que ela fixou por cima das outras, que a ordem da tela não conta."""
    def serve(h, fixada=0):      # nem a camada (o painel pode ser a janela em que ela estava), nem escondida pelo Windows (14: outra área de trabalho, aplicativo suspenso), nem das que não recebem teclado
        coberta = w.DWORD(); ctypes.windll.dwmapi.DwmGetWindowAttribute(w.HWND(h), 14, ctypes.byref(coberta), 4)
        return h != camada and not coberta.value and not u32.IsIconic(h) and u32.GetWindowLongW(h, -20) & 0x08000008 == fixada and classe(h) != "Progman"
    todas = janelas(); l = [h for h in todas if serve(h)]; agora = u32.GetForegroundWindow()      # na ordem da tela, de cima para baixo
    if dela in todas and serve(dela, 8):
        return agora != dela and para_frente(dela)
    return bool(l) and agora not in l and para_frente(l[0])


TECLAS = {"enter": 0x0D, "esc": 0x1B, "escape": 0x1B, "tab": 0x09, "backspace": 0x08, "delete": 0x2E, "del": 0x2E, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
          "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27, "space": 0x20, "espaco": 0x20, "win": 0x5B, "ctrl": 0x11, "control": 0x11, "alt": 0x12, "shift": 0x10,
          "volumeup": 0xAF, "volumedown": 0xAE, "volumemute": 0xAD, "proximafaixa": 0xB0, "faixaanterior": 0xB1, "tocarpausar": 0xB3,
          "=": 0xBB, "mais": 0xBB, "-": 0xBD, "menos": 0xBD, **{f"f{i}": 0x6F + i for i in range(1, 13)}}
JEITOS = {"Button": ("invocar", "alternar", "expandir"), "SplitButton": ("invocar", "expandir"), "Hyperlink": ("invocar",), "MenuItem": ("invocar", "expandir"), "CheckBox": ("alternar",), "RadioButton": ("selecionar",), "TabItem": ("selecionar",), "ComboBox": ("expandir",), "Edit": ("focar",)}      # o que vale por um clique, sem mexer no mouse. Linha de lista, arquivo e item de árvore ficam com o mouse: o «Invoke» deles abre, e o clique só escolhe
PAPEIS = {"Button": "botão", "SplitButton": "botão", "Hyperlink": "link", "MenuItem": "menu", "TabItem": "aba", "ListItem": "item", "TreeItem": "item", "DataItem": "linha", "CheckBox": "caixa", "RadioButton": "opção", "Edit": "campo", "ComboBox": "lista"}      # como o papel de cada item vai para a IA
# fecham a janela, a sessão ou apagam sem lixeira: só a pessoa
PROIBIDAS = {frozenset(x) for x in (("alt", "f4"), ("win", "l"), ("ctrl", "alt", "delete"), ("ctrl", "shift", "esc"), ("shift", "delete"), ("win", "r"))}


def combinacao(texto, mandado=False):
    """«Ctrl+S» → [0x11, 0x53]. Tecla que não conheço ou combinação proibida: None, e nada é apertado."""
    p = [x.strip().lower() for x in str(texto).replace("Control", "ctrl").replace("++", "+mais").split("+") if x.strip()]
    p = [{"control": "ctrl", "escape": "esc", "del": "delete"}.get(x, x) for x in p]
    if not p or frozenset(p) in PROIBIDAS and not mandado:
        return None
    vk = [TECLAS.get(x) or (ord(x.upper()) if len(x) == 1 and x.isalnum() and x.isascii() else None) for x in p]
    return None if None in vk else vk


def unico(achados, endereco):
    """O alvo, se não há dúvida: um só, ou vários links para o mesmo endereço (aí tanto faz qual). «#» e «javascript:» não são endereço: em painel antigo, é assim que cada linha tem o seu «Excluir»."""
    if len(achados) <= 1:
        return achados[0] if achados else None
    e = {endereco(x) for x in achados}; um = next(iter(e))
    return achados[0] if len(e) == 1 and um and not um.endswith(("#", "#!")) and "javascript:" not in um.lower() and not um.lower().startswith("about:") else None


def e_campo(tipo, tem_texto, so_leitura):
    """Dá para escrever ali? Ícone, linha de lista e link também têm «valor», mas Delete neles apaga a coisa, não uma letra. `so_leitura` None = o programa não diz."""
    if tipo in ("Edit", "Document"):
        return so_leitura is not True                          # a página de um navegador é um documento só de leitura
    return tipo in ("ComboBox", "Custom", "Pane", "Group", "Text") and so_leitura is False or tipo in ("Custom", "Pane") and tem_texto and so_leitura is None


class Rotulos:
    """O nome que o Windows dá ao que está no ponto (UIA). Programa que não fala com a acessibilidade devolve vazio, e vale o que a IA viu."""

    def __init__(self):
        self.ok = False
        try:
            import clr
            for n in ("UIAutomationClient", "UIAutomationTypes"):
                clr.AddReference(f"{n}, Version=4.0.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35")
            clr.AddReference("WindowsBase, Version=4.0.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35")
            from System.Windows import Point
            from System.Windows.Automation import AutomationElement
            self.P, self.E, self.ok = Point, AutomationElement, True
        except Exception as e:
            self.motivo = type(e).__name__

    def em(self, x, y):
        if not self.ok:
            return {"texto": "", "senha": False, "id": "", "pid": 0}
        saida = {"texto": "", "senha": False, "id": "", "pid": 0}

        def ler():                                            # a acessibilidade de um programa travado não pode travar o voo
            try:
                el = self.E.FromPoint(self.P(float(x), float(y))); c = el.Current
                inteira = str(c.ControlType.ProgrammaticName).split(".")[-1] in ("Document", "Window", "Pane")      # respondeu a página inteira, não o botão: o título dela não é o nome do que está ali
                saida.update(texto="" if inteira else nome(c.Name, 120), senha=bool(c.IsPassword), pid=int(c.ProcessId)); saida["id"] = ".".join(str(i) for i in el.GetRuntimeId())      # o mesmo nome em outra linha da lista tem outro número
            except Exception:
                pass
        t = threading.Thread(target=ler, daemon=True); t.start(); t.join(.35)
        return dict(saida)

    def elemento(self, e, dito, papel, caixa, folga=6):
        """O item da lista relido agora, no próprio item (não no ponto): o mesmo nome, o mesmo papel, no mesmo lugar (`caixa`, com `folga` pixels), à mostra e ativo. None = mudou, sumiu ou não respondeu.
        Pelo ponto não dá: logo depois de a página mudar, o Chrome responde «a página inteira» onde está o botão (medido em 18/12/2026)."""
        saida = [None]

        def ler():
            try:
                c = e.Current; r = c.BoundingRectangle
                if nome(c.Name, 120) == dito and str(c.ControlType.ProgrammaticName).split(".")[-1] == papel and max(abs(r.X - caixa[0]), abs(r.Y - caixa[1]), abs(r.Width - caixa[2]), abs(r.Height - caixa[3])) <= folga and c.IsEnabled and not c.IsOffscreen:
                    saida[0] = e
            except Exception:                                  # o item morreu (a página trocou): mudou
                pass
        t = threading.Thread(target=ler, daemon=True); t.start(); t.join(.9)      # com a leitura dos links da página correndo ao lado, o Windows demora mais a responder: esperar é mais barato que perguntar à IA de novo
        return saida[0]

    def _jeitos(self):
        from System.Windows import Automation as A
        return {"invocar": (A.InvokePattern.Pattern, lambda p: p.Invoke()), "alternar": (A.TogglePattern.Pattern, lambda p: p.Toggle()), "selecionar": (A.SelectionItemPattern.Pattern, lambda p: p.Select()),
                "expandir": (A.ExpandCollapsePattern.Pattern, lambda p: p.Collapse() if str(p.Current.ExpandCollapseState) == "Expanded" else p.Expand()),
                "valor": (A.ValuePattern.Pattern, None)}

    def acionar(self, e, papel, espera=1.5):
        """Aperta o item pelo jeito que o próprio programa oferece, sem mexer no mouse. False = não há jeito próprio (quem chama usa o mouse). Um campo só recebe o foco se estiver vazio: no que já tem texto,
        o foco por fora não diz onde fica o cursor, e o clique diz. Se o jeito próprio falha no meio, OSError: o mouse não entra depois, às cegas, numa tela que pode já ser outra."""
        j, erro = self._jeitos(), []
        for q in JEITOS.get(papel, ()):
            try:
                if q == "focar":
                    ok, v = e.TryGetCurrentPattern(j["valor"][0], None)
                    if not ok or v.Current.IsReadOnly or str(v.Current.Value or "") or e.Current.IsPassword:
                        return False
                    e.SetFocus(); return True
                ok, p = e.TryGetCurrentPattern(j[q][0], None)
            except Exception:
                return False
            if not ok:
                continue

            def fazer():
                try:
                    j[q][1](p)
                except Exception as x:
                    erro.append(x)
            t = threading.Thread(target=fazer, daemon=True); t.start(); t.join(espera)      # o «Invoke» de um botão que abre uma janela que trava a de trás só volta quando ela fecha: o aperto já aconteceu
            if erro:
                raise OSError(f"o programa não aceitou o aperto ({type(erro[0]).__name__})")
            return True
        return False

    def escrever(self, e, texto, nosso="", espera=.8):
        """Escreve no campo pelo próprio programa (Value), sem teclado nem mouse. Só num campo que está vazio ou só com o que nós escrevemos (`nosso`), que não é senha nem só de leitura.
        False = nada foi feito: digita como sempre. Depois de escrito, confere lendo de volta; o Chrome demora a mostrar o valor novo (18/12/2026: lido na hora, vinha vazio, e o texto saía duas vezes).
        Não apareceu? OSError: digitar de novo por cima seria escrever duas vezes."""
        try:
            ok, v = e.TryGetCurrentPattern(self._jeitos()["valor"][0], None)
            if not ok or v.Current.IsReadOnly or e.Current.IsPassword or str(v.Current.Value or "") != nosso:
                return False
        except Exception:
            return False
        try:
            v.SetValue(nosso + texto); fim = time.perf_counter() + espera
            while str(v.Current.Value or "") != nosso + texto:
                if time.perf_counter() > fim:
                    raise OSError("o campo não mostrou o texto escrito: olhe a tela antes de escrever de novo")
                time.sleep(.03)
            return True
        except OSError:
            raise
        except Exception as x:
            raise OSError(f"o programa não aceitou o texto ({type(x).__name__}): olhe a tela antes de escrever de novo") from None

    def campo(self):
        """(identidade, texto) do campo de texto em foco, ou None: o foco é outra coisa, ou o programa não diz. Lê até 4.000 letras: só interessa saber se há texto e se ele é nosso."""
        saida = [None]

        def ler():
            try:
                from System.Windows.Automation import TextPattern, ValuePattern
                e = self.E.FocusedElement; quem = ".".join(str(i) for i in e.GetRuntimeId()); tipo = str(e.Current.ControlType.ProgrammaticName).split(".")[-1]
                tem_v, v = e.TryGetCurrentPattern(ValuePattern.Pattern, None); tem_t, p = e.TryGetCurrentPattern(TextPattern.Pattern, None)
                if not e_campo(tipo, tem_t, bool(v.Current.IsReadOnly) if tem_v else None):
                    return
                saida[0] = (quem, str(p.DocumentRange.GetText(4000)) if tem_t else str(v.Current.Value or ""))
            except Exception:
                pass
        t = threading.Thread(target=ler, daemon=True); t.start(); t.join(.5)
        return saida[0]

    def campo_nome(self):
        """Como o programa chama o campo em foco («Pesquisar e-mail», «caixa de pesquisa»), ou ''."""
        saida = [""]

        def ler():
            try:
                c = self.E.FocusedElement.Current; saida[0] = " ".join(str(x or "") for x in (c.Name, c.LocalizedControlType, c.AutomationId, c.HelpText))[:200]
            except Exception:
                pass
        t = threading.Thread(target=ler, daemon=True); t.start(); t.join(.35)
        return saida[0]

    def foco_botao(self):
        """O nome do botão (ou link, ou item de menu) em foco, ou '' quando o foco é outra coisa."""
        saida = [""]

        def ler():
            try:
                c = self.E.FocusedElement.Current
                if str(c.ControlType.ProgrammaticName).split(".")[-1] in ("Button", "Hyperlink", "MenuItem", "SplitButton"):
                    saida[0] = str(c.Name or "")[:120]
            except Exception:
                pass
        t = threading.Thread(target=ler, daemon=True); t.start(); t.join(.35)
        return saida[0]

    @staticmethod
    def area(e):
        """(x, y, largura, altura) de um item na tela, ou None."""
        try:
            r = e.Current.BoundingRectangle; return (round(r.X), round(r.Y), round(r.Width), round(r.Height)) if r.Width > 0 else None
        except Exception:
            return None

    @staticmethod
    def numero(e):
        """A identidade de um item, para saber depois se é o mesmo."""
        try:
            return ".".join(str(i) for i in e.GetRuntimeId()) if e is not None else ""
        except Exception:
            return ""

    def na_frente(self, aba):
        """Esta é a aba escolhida da janela dela?"""
        from System.Windows import Automation as A
        try:
            ok, p = aba.TryGetCurrentPattern(A.SelectionItemPattern.Pattern, None); return bool(ok and p.Current.IsSelected)
        except Exception:
            return False

    def documentos(self, janela):
        """Os documentos da janela que deixam ler o texto, do maior na tela para o menor (o painel do lado também é um documento). No Chrome a página às vezes só aparece pela janela; no Opera GX, só pela página."""
        from System.Windows import Automation as A
        d, cond = [], A.PropertyCondition(self.E.ControlTypeProperty, A.ControlType.Document)
        for h in (*paginas(janela), janela):
            try:
                raiz = self.E.FromHandle(self._alca(h))
                for e in (raiz, *raiz.FindAll(A.TreeScope.Descendants, cond)):
                    ok, t = e.TryGetCurrentPattern(A.TextPattern.Pattern, None)
                    if ok and not e.Current.IsOffscreen:
                        r = e.Current.BoundingRectangle; d.append((r.Width * r.Height if r.Width > 0 else 0, t))
            except Exception:                                  # um deles trocou no meio: os outros valem
                continue
            if d:
                break
        return [t for _, t in sorted(d, key=lambda x: -x[0])]

    def texto(self, janela, maximo=24000, espera=1.5):
        """O texto inteiro do documento da janela. Num navegador, o da página; num editor, o do arquivo; '' quando o programa não diz."""
        saida = [""]

        def ler():
            try:
                for t in self.documentos(janela):
                    bruto = " ".join(str(t.DocumentRange.GetText(maximo * 2)).replace("\ufffc", " ").replace("\r", "\n").split(" "))
                    if limpo := "\n".join(l for l in (" ".join(x.split()) for x in bruto.split("\n")) if l):
                        saida[0] = limpo[:maximo]; return
            except Exception:                                  # página que trocou no meio, ou programa que não fala com a acessibilidade
                pass
        t = threading.Thread(target=ler, daemon=True); t.start(); t.join(espera)
        return saida[0]

    def achar(self, janela, texto):
        """Rola o documento até esse trecho: (o que achou, x, y, largura, altura) em pixels da tela, ou None. `iguais` diz quantos trechos assim a página tem; vale o primeiro."""
        from System.Windows import Automation as A
        self._preparar(); p = texto.split(); tenta = [(junto(" ".join(x)), " ".join(x)) for x in (p, p[:8], p[:5], p[:3])]      # o trecho inteiro não bate? Vale o começo dele
        for h in (*paginas(janela), janela):
            itens, tudo = [], ""
            for a, b, e in pedacos((junto(x.Cached.Name), x.Cached.ControlType == A.ControlType.Text, x) for x in self._achar(h, self._textos, self._inteiro, 6000)):
                itens.append((len(tudo), len(tudo) + len(a), e)); tudo += a
            for k, dito in tenta:
                i = tudo.find(k) if len(k) > 1 else -1
                if i < 0:
                    continue
                dele = [e for de, ate, e in itens if de < i + len(k) and ate > i][:12]; r = self._rolar_ate(dele[0])
                if not r:
                    continue
                self.iguais = tudo.count(k); c = [q for q in (e.Current.BoundingRectangle for e in dele) if q.Width > 1 and abs(q.Y - r[2]) < 300]
                x1, y1 = min((q.X for q in c), default=r[1]), min((q.Y for q in c), default=r[2]); return nome(dito, 120), x1, y1, max((q.X + q.Width for q in c), default=r[1] + r[3]) - x1, max((q.Y + q.Height for q in c), default=r[2] + r[4]) - y1
        return None if paginas(janela) else self._achar_no_texto(janela, p)

    def _achar_no_texto(self, janela, p):
        """Num editor, o texto é um bloco só: procura dentro dele. (No navegador não: o Chrome devolve o trecho deslocado algumas letras, medido em 15/12/2026.)"""
        for t in self.documentos(janela):
            for dito in (" ".join(p), " ".join(p[:5])):
                f = t.DocumentRange.FindText(dito, False, True) if len(dito) > 1 else None
                if f is None:
                    continue
                f.ScrollIntoView(False); time.sleep(.15); r = [q for q in f.GetBoundingRectangles() if q.Width > 1 and q.Height > 1]
                if r:
                    self.iguais = 1; x1, y1 = min(q.X for q in r), min(q.Y for q in r); return nome(dito, 120), x1, y1, max(q.X + q.Width for q in r) - x1, max(q.Y + q.Height for q in r) - y1
        return None

    @staticmethod
    def nome_de(e):
        try:
            return str(e.Current.Name or "")
        except Exception:
            return ""

    def foco_na_pagina(self):
        """O foco está dentro da página, e não na moldura do navegador? (Uma caixa de busca no alto da página parece a barra de endereço.)"""
        from System.Windows import Automation as A
        try:
            e, sobe = self.E.FocusedElement, A.TreeWalker.RawViewWalker
            for _ in range(60):
                if e is None:
                    return False
                if e.Current.ControlType == A.ControlType.Document:
                    return True
                e = sobe.GetParent(e)
        except Exception:
            pass
        return False

    def endereco(self, janela):
        """O domínio que está escrito na barra de endereço da janela («mail.google.com»), ou None: aba em branco, ou barra que não dá para ler."""
        return dominio_escrito(self.escrito_na_barra(janela))

    def escrito_na_barra(self, janela):
        """O texto da barra de endereço, ou ''. Procurar a barra custa até meio segundo: achada ou não, fica lembrada."""
        from System.Windows import Automation as A
        mapa = self.__dict__.setdefault("_omni", {}); e, quando = mapa.get(janela, (None, 0.0))
        if e is None and time.perf_counter() - quando < 4:
            return ""
        for _ in (0, 1):
            try:
                if e is None:
                    e = self._achar_barra(janela)
                mapa[janela] = e, time.perf_counter()
                if e is None:
                    return ""
                ok, v = e.TryGetCurrentPattern(A.ValuePattern.Pattern, None)
                return str(v.Current.Value or "") if ok else ""
            except Exception:                                  # a barra guardada morreu com a janela: procura de novo
                e = None
        return ""

    def focar_barra(self, janela):
        self.escrito_na_barra(janela); e = getattr(self, "_omni", {}).get(janela, (None,))[0]
        try:
            return e is not None and (e.SetFocus() or True)
        except Exception:
            return False

    def _achar_barra(self, janela):
        """O campo da barra de endereço: o primeiro campo de texto da moldura, sem entrar na página. No Opera GX a árvore quebra antes dele: um ponto da barra leva até lá."""
        from System.Windows import Automation as A
        anda, fila, fim = A.TreeWalker.ControlViewWalker, [(self.E.FromHandle(self._alca(janela)), 0)], time.perf_counter() + .5
        while fila and time.perf_counter() < fim:
            e, fundo = fila.pop(0)
            try:
                f = anda.GetFirstChild(e)
                while f is not None:
                    t = f.Current.ControlType
                    if t in (A.ControlType.Edit, A.ControlType.ComboBox) and (BARRA.search(liso(f.Current.Name or "")) or dominio_escrito(str(f.GetCurrentPropertyValue(A.ValuePattern.ValueProperty) or ""))):
                        de_dentro = f.FindFirst(A.TreeScope.Descendants, A.PropertyCondition(self.E.ControlTypeProperty, A.ControlType.Edit)); return f if de_dentro is None else de_dentro      # pelo nome, serve até com a aba em branco. No Opera GX «Barra de endereços» é a caixa de fora; o texto está no campo dentro dela
                    if t != A.ControlType.Document and fundo < 14:
                        fila.append((f, fundo + 1))
                    f = anda.GetNextSibling(f)
            except Exception:
                pass
        if u32.GetForegroundWindow() == janela:
            r = w.RECT(); u32.GetWindowRect(janela, ctypes.byref(r)); sobe = A.TreeWalker.RawViewWalker
            for dy in (58, 66, 50, 74, 42):
                for fx in (.3, .45, .2, .6):
                    e = self.E.FromPoint(self.P(float(r.left + (r.right - r.left) * fx), float(max(r.top, 0) + dy)))
                    for _ in range(4):
                        if e is None or e.Current.ControlType == A.ControlType.Document:
                            break
                        if dominio_escrito(str(e.GetCurrentPropertyValue(A.ValuePattern.ValueProperty) or "")):
                            return e
                        e = sobe.GetParent(e)
        return None

    def foco_campo(self):
        """O foco está num campo de uma linha, como a barra de endereço?"""
        try:
            return str(self.E.FocusedElement.Current.ControlType.ProgrammaticName).split(".")[-1] in ("Edit", "ComboBox")
        except Exception:
            return False

    def foco_area(self):
        saida = [None]

        def ler():
            try:
                r = self.E.FocusedElement.Current.BoundingRectangle
                if r.Width > 0 and r.Width < 4000:
                    saida[0] = (round(r.X), round(r.Y), round(r.Width), round(r.Height))
            except Exception:
                pass
        t = threading.Thread(target=ler, daemon=True); t.start(); t.join(.2)
        return saida[0]

    def _preparar(self):
        """Os filtros e o que se lê de cada item: montados uma vez."""
        from System import Array
        from System.Windows import Automation as A
        if not hasattr(self, "_todos"):
            E, T = self.E, A.ControlType; igual = A.PropertyCondition
            tipos = [igual(E.ControlTypeProperty, t) for t in (T.Button, T.Hyperlink, T.MenuItem, T.TabItem, T.ListItem, T.CheckBox, T.RadioButton, T.Edit, T.ComboBox, T.SplitButton, T.TreeItem, T.DataItem)]
            self._tipos = A.OrCondition(Array[A.Condition](tipos)); self._filtro = A.AndCondition(Array[A.Condition]([self._tipos, igual(E.IsOffscreenProperty, False), igual(E.IsEnabledProperty, True)]))
            self._pedido = A.CacheRequest(); self._pedido.Add(E.NameProperty); self._pedido.Add(E.BoundingRectangleProperty); self._pedido.Add(E.ControlTypeProperty)      # cada item fica vivo: o número da lista se relê no próprio item
            self._inteiro = A.CacheRequest(); self._inteiro.Add(E.NameProperty); self._inteiro.Add(A.ValuePattern.ValueProperty); self._inteiro.Add(E.ControlTypeProperty)
            self._textos = A.OrCondition(Array[A.Condition]([igual(E.ControlTypeProperty, t) for t in (T.Text, T.Hyperlink, T.Button)]))
            self._todos = A.AndCondition(Array[A.Condition]([self._tipos, igual(E.IsEnabledProperty, True)]))

    def _achar(self, janela, filtro, pedido, maximo=1500):
        from System.Windows import Automation as A
        raiz = self.E.FromHandle(self._alca(janela)); ativo = pedido.Activate()      # a raiz antes: dentro do pedido ela viria sem alça
        try:
            achados = raiz.FindAll(A.TreeScope.Descendants, filtro)
            return [achados[i] for i in range(min(achados.Count, maximo))]
        finally:
            ativo.Dispose()

    def clicaveis(self, janela):
        """[(nome, x, y, largura, altura, papel, item)] dos botões, links, abas, itens e campos que aparecem na janela, em pixels da tela. `papel` é o tipo do Windows («Button», «Edit»); `item`, o próprio, vivo. Uma leitura só, de uma vez (é a parte cara)."""
        self._preparar(); saida, dentro = [], paginas(janela)

        def ler(h):
            for x in self._achar(h, self._filtro, self._pedido):
                c = x.Cached; r = c.BoundingRectangle
                if c.Name and 4 < r.Width < 4000 and 4 < r.Height < 2000:
                    saida.append((nome(c.Name, 120), r.X, r.Y, r.Width, r.Height, str(c.ControlType.ProgrammaticName).split(".")[-1], x))
        ler(janela)
        for p in dentro if dentro and not self._alcanca(janela) else ():
            ler(p)
        d = {}
        for x in saida:                                        # o mesmo item visto pela janela e pela página conta uma vez
            d.setdefault(x[:6], x)
        return list(d.values())

    def _alcanca(self, janela):
        """Pela janela dá para chegar à página? No Opera GX, não."""
        from System.Windows import Automation as A
        return self.E.FromHandle(self._alca(janela)).FindFirst(A.TreeScope.Descendants, A.PropertyCondition(self.E.ControlTypeProperty, A.ControlType.Document)) is not None

    def links(self, janela):
        """{nome em minúsculas: [(item, endereço ou None)]} de tudo que se clica na página inteira, também fora da parte visível. Cada item guarda a sua alça: na hora do pedido é só rolar até ele."""
        from System.Windows import Automation as A
        self._preparar(); d = {}
        for h in paginas(janela) or [janela]:
            for x in self._achar(h, self._todos, self._inteiro):
                if t := " ".join(str(x.Cached.Name or "").split()).lower():
                    link = x.Cached.ControlType == A.ControlType.Hyperlink; v = x.GetCachedPropertyValue(A.ValuePattern.ValueProperty) if link else None
                    d.setdefault(t, []).append((x, str(v or "") if link else None))
        return d

    def _barra(self, janela):
        """A barra de abas do Opera GX: a árvore dele quebra antes dela, mas um ponto da barra leva até lá. Só dá para achar com a janela na frente; achada, a alça continua valendo."""
        from System.Windows import Automation as A
        guardada = getattr(self, "_barras", {}).get(janela)
        if guardada or u32.GetForegroundWindow() != janela:
            return guardada
        r = w.RECT(); u32.GetWindowRect(janela, ctypes.byref(r)); sobe = A.TreeWalker.RawViewWalker
        for fx in (.2, .35, .5, .1):
            e = self.E.FromPoint(self.P(float(r.left + (r.right - r.left) * fx), float(max(r.top, 0) + 26)))
            for _ in range(9):
                if e is None or str(e.Current.ClassName).startswith(("TabBar", "TabStrip")):
                    break
                e = sobe.GetParent(e)
            else:
                continue
            if e is not None:
                self._barras = {**getattr(self, "_barras", {}), janela: e}; return e
        return None

    def guias(self, janela):
        """[(título, a aba)] de uma janela de navegador. Anda só pela moldura: nunca entra na página, que é grande e pode ter abas dela mesma."""
        from System.Windows import Automation as A
        anda, saida, fila, fim = A.TreeWalker.ControlViewWalker, [], [(self.E.FromHandle(self._alca(janela)), 0)], time.perf_counter() + .8
        if b := self._barra(janela):
            fila = [(b, 0)]
        while fila and time.perf_counter() < fim:
            e, fundo = fila.pop(0)
            try:
                f = anda.GetFirstChild(e)
                while f is not None:
                    t = f.Current.ControlType
                    if t == A.ControlType.TabItem:
                        saida.append((str(f.Current.Name or ""), f))
                    elif t != A.ControlType.Document and fundo < 12:
                        fila.append((f, fundo + 1))
                    f = anda.GetNextSibling(f)
            except Exception:                                  # galho que o navegador não deixa percorrer, ou a barra guardada que morreu com a janela
                if b is not None and e is b:
                    self._barras.pop(janela, None)
        return saida

    @staticmethod
    def _alca(janela):
        from System import IntPtr
        return IntPtr(janela)

    def ir_para_aba(self, aba):
        from System.Windows import Automation as A
        ok, p = aba.TryGetCurrentPattern(A.SelectionItemPattern.Pattern, None)
        if ok:
            p.Select()
        return ok

    def trazer(self, janela, dito, lidos=None, reler=True):
        """O link ou botão com exatamente esse nome que está fora da parte visível: rola até ele e devolve (nome, x, y, largura, altura) em pixels da tela, ou None. Dois com o mesmo nome só valem se forem links para o
        MESMO endereço; três «Excluir» numa lista são três perguntas diferentes, e quem olha é a IA. `lidos`: o que `links` já leu desta página; `reler`: se não estiver lá, vale a pena ler de novo?"""
        chave = " ".join(dito.split()).lower(); sensivel = any(b.search(liso(dito)) for b, _ in SENSIVEIS)
        for d in (lidos, None):                                # o que foi lido por trás pode ter envelhecido: aí lê de novo, uma vez
            if d is None and lidos is not None and not (reler or chave in lidos):
                break
            achados = (self.links(janela) if d is None else d).get(chave, [])
            e = unico(achados, lambda x: x[1]) if len(achados) <= (1 if sensivel else 12) else None
            try:
                if e is not None and e[0].Current.IsEnabled and (r := self._rolar_ate(e[0])):
                    return r                                   # não rolou: a alça é da página de antes, com um botão do mesmo nome
            except Exception:                                  # o item saiu da página
                pass
        return None

    def _rolar_ate(self, e):
        from System.Windows import Automation as A
        ok, p = e.TryGetCurrentPattern(A.ScrollItemPattern.Pattern, None)
        if not ok:
            return None
        p.ScrollIntoView(); fim, antes = time.perf_counter() + .6, None
        while time.perf_counter() < fim:                       # espera a rolagem parar
            r = e.Current.BoundingRectangle; agora = (r.X, r.Y)
            if agora == antes and not e.Current.IsOffscreen and r.Width > 4:
                return nome(e.Current.Name, 120), r.X, r.Y, r.Width, r.Height
            antes = agora; time.sleep(.03)
        return None

    def foco_e_senha(self):
        """O foco está num campo de senha? Programa que não responde a tempo: pergunta mais uma vez; calado de novo, conta como não."""
        for _ in (0, 1):
            saida = []

            def ler():
                try:
                    saida.append(bool(self.E.FocusedElement.Current.IsPassword))
                except Exception:
                    pass
            t = threading.Thread(target=ler, daemon=True); t.start(); t.join(.35)
            if saida or not self.ok:
                break
        return bool(saida and saida[0])


class TelaWindows:
    _baixados = None
    _passou = 0.0                                             # quando foi o último passo
    _passei = ()                                              # os últimos pontos por onde o voo passou
    dela, _frente = None, (None, 0.0)                         # a janela de outro programa em que ela está; a que foi para a frente por último, e quando
    def __init__(self, mostrar=lambda tipo, **k: None, velocidade=1.0, minha_janela=lambda: False, camada=lambda: None, gravando=lambda: 0):
        """`mostrar(tipo, ...)` conta à camada visual o que o cursor está fazendo, em pixels de verdade da tela."""
        self.mostrar, self.velocidade, self.camada = mostrar, velocidade, camada      # `camada()`: o número do processo da nossa janela transparente
        self.escondida = threading.Event()                     # a camada avisou que sumiu da captura
        self.gravando, self.lente = gravando, Lente()         # `gravando()`: a nossa janela, quando ela está visível para quem grava a tela; 0 = escondida de toda captura
        self._baixados = Baixados(); self.pessoa = Pessoa(minha_janela)
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except OSError:
            pass
        self.antes, self.rotulos, self._filme, self._nomes, self._pede, self._pede_nomes, self.s_nomes = None, Rotulos(), None, None, threading.Event(), threading.Event(), 0.0
        self.parou, self.motivo, self._onde = threading.Event(), "", None
        self._leme, self._vez, self._clicando, self._voo, self.cancelar, self._tique = threading.Lock(), 0, False, None, threading.Event(), 0
        self._links, self._pede_links, self._pede_abas, self.abas, self.meus = None, threading.Event(), threading.Event(), abertos.Abas(self.rotulos, self.todas), []      # `meus`: as abas e janelas que ele abriu, para «fecha o que você abriu»
        self._pede_abas.set(); self.quadro()
        for f in (self._vigiar, self._fotografar, self._nomear, self._folhear, self._olhar_abas):
            threading.Thread(target=f, daemon=True).start()

    # ── a pessoa manda ──
    def _pos(self):
        p = w.POINT(); u32.GetCursorPos(ctypes.byref(p)); return p.x, p.y

    def _lembrar(self, t):
        """A janela em que ela está: a que ficou na frente por um quinto de segundo. A que só passou (o Windows escolhe uma quando a nossa caixa fecha) não conta."""
        h = u32.GetForegroundWindow()
        if h != self._frente[0]:
            self._frente = h, t
        elif h and h != self.dela and t - self._frente[1] > .2:
            pid = w.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if pid.value != self.camada():
                self.dela = h

    def _vigiar(self):
        esc, antes, longe = [], False, 0
        while not self.parou.is_set():
            self._lembrar(time.perf_counter()); agora = bool(u32.GetAsyncKeyState(0x1B) & 0x8000)
            if agora and not antes and time.perf_counter() - getattr(self, "_nosso_esc", 0) > .3:
                esc = [t for t in esc if time.perf_counter() - t < .8] + [time.perf_counter()]
                if len(esc) >= 2 and not self.parou.is_set():
                    self.motivo = "Esc duas vezes"; self.parou.set()
            antes = agora
            with self._leme:
                if onde := self._onde:
                    x, y = self._pos(); longe = longe + 1 if saiu_do_caminho((x, y), (*self._passei, onde) if time.perf_counter() - self._passou < 1 else (onde,)) else 0
                    if longe >= 3:                             # o touchpad nem sempre diz de que aparelho veio: a posição denuncia. Três leituras seguidas (45 ms): no meio do voo o Windows às vezes responde onde o cursor estava um instante atrás
                        longe, self._onde = 0, None; self.pessoa.quando, self.pessoa.motivo, self.pessoa.como = time.perf_counter(), "pegou o mouse", f"posição {x},{y} em vez de {onde[0]},{onde[1]}"
            if not getattr(self.pessoa, "funciona", True):     # o aviso direto do teclado e do mouse não ligou nesta máquina: vale o relógio do último toque, descontado o nosso
                p = _ULTIMO(8, 0); u32.GetLastInputInfo(ctypes.byref(p))
                if self.pessoa.ligada and p.t - max(self._tique, _nosso_tique[0]) > 60 and p.t != self._tique:
                    self._tique = p.t; self.pessoa.quando, self.pessoa.motivo = time.perf_counter(), "voltou a usar o computador"
            time.sleep(.015)

    so_mostra = False                                         # modo professor (18/12/2026): nada se clica, digita nem aperta; só a ave aponta

    def _mao(self):
        """A trava de baixo do modo professor: nenhuma mão se mexe, venha o pedido de onde vier."""
        if self.so_mostra:
            raise ValueError("no modo professor eu não faço: só mostro")

    def apontar(self, x, y):
        """Só a ave voa até lá (na escala da foto); o ponteiro dela fica onde está."""
        px, py = self._ponto(x, y); self.mostrar("pousar", x=px, y=py)

    def _checar(self):
        if self.parou.is_set():
            raise Encerrado(self.motivo)
        if self.cancelar.is_set():
            raise Cancelado
        if self.pessoa.quando is not None:
            raise Pausa(self.pessoa.motivo)

    def quieto(self, s=1.6):
        """A pessoa largou o mouse e o teclado há `s` segundos?"""
        return self.pessoa.parada_ha() >= s and not any(u32.GetAsyncKeyState(b) & 0x8000 for b in (1, 2))      # mão parada com o botão apertado está arrastando

    def retomar(self):
        with self._leme:
            self._onde = None
        self._tique = ctypes.windll.kernel32.GetTickCount(); self.pessoa.ligar()

    # ── o que já está aberto ──
    def todas(self):
        """[(janela, título, programa, classe)] do que a pessoa tem aberto, da mais recente para a mais antiga."""
        return [(h, t, p, classe(h)) for h, t in janelas().items() if not escondida(h) and (p := abertos.programa_da(h)) and t != "Rasante"]

    def _olhar_abas(self):
        while not self.parou.is_set():
            if self._pede_abas.wait(.2):
                self._pede_abas.clear(); self.abas.ler()

    def ir_para_programa(self, o_que, nome, atalho=None):
        """Traz para a frente a janela que esse programa já tem. False = não está aberto."""
        h = abertos.achar_janela(o_que, nome, atalho, self.todas())
        if not h:
            return False
        self._checar(); return para_frente(h)

    def ir_para_site(self, nome, titulos=(), url="", site=""):
        """Vai para a aba desse site, se há uma. `site` = o domínio que ela tem de mostrar na barra. Com `url` (uma pesquisa, um vídeo), usa a mesma aba para ir até lá. False = não há aba, ou não deu."""
        self._checar(); a = self.abas.achar(nome, titulos)
        if not a:
            return False
        h, _, guia = a
        if not para_frente(h) or guia is not None and not self.rotulos.ir_para_aba(guia):
            return False
        if a := guia is not None and self.rotulos.area(guia):
            self.mostrar("pousar", x=a[0] + a[2] // 2, y=a[1] + a[3] // 2)
        self._pede_links.set()
        if site and not self._e_o_site(h, site):               # o título é a página que escolhe: «Promoção - Gmail» pode ser de qualquer um
            return False
        return self._navegar(h, url) if url else True

    def site_da_frente(self):
        """O domínio escrito na barra do navegador que está na frente, ou None."""
        h = u32.GetForegroundWindow(); return self.rotulos.endereco(h) if self.rotulos.ok and classe(h or 0) in NAVEGADORES else None

    def programa_da_frente(self):
        """O programa da janela da frente («outlook»), ou '' se é um navegador: nele, quem diz o lugar é o site."""
        h = u32.GetForegroundWindow()
        if not h or classe(h) in NAVEGADORES:
            return ""
        pid = ctypes.c_ulong(); u32.GetWindowThreadProcessId(h, ctypes.byref(pid)); k = ctypes.windll.kernel32; k.OpenProcess.restype = ctypes.c_void_p; p = k.OpenProcess(0x1000, False, pid.value)
        if not p:
            return ""
        try:
            b, n = ctypes.create_unicode_buffer(1024), ctypes.c_ulong(1024); return os.path.splitext(os.path.basename(b.value))[0].lower() if k.QueryFullProcessImageNameW(ctypes.c_void_p(p), 0, b, ctypes.byref(n)) else ""
        finally:
            k.CloseHandle(ctypes.c_void_p(p))

    def url_da_frente(self):
        """O que está escrito na barra de endereço do navegador da frente, ou ''."""
        h = u32.GetForegroundWindow(); return self.rotulos.escrito_na_barra(h) if self.rotulos.ok and classe(h or 0) in NAVEGADORES else ""

    def navegar_aqui(self, url):
        """Leva a aba da frente para esse endereço. False = não deu, ou ela estava escrevendo algo nesta página: abra do jeito comum, em outra aba."""
        c = self.campo_em_foco()
        if c and str(c[1]).strip() and not e_busca(self.nome_do_campo()):
            return False
        return self._navegar(u32.GetForegroundWindow(), url)

    def _e_o_site(self, h, site):
        """O endereço na barra é mesmo desse site? Barra que o Windows não deixa ler: não confia, e abre pelo endereço certo."""
        fim = time.perf_counter() + .35
        while time.perf_counter() < fim:
            if mesmo_site(self.rotulos.endereco(h), site):
                return True
            time.sleep(.03)
        return False

    def _navegar(self, h, url):
        """Escreve o endereço na barra da aba da frente. Só escreve se o foco foi mesmo para a barra: senão o endereço cairia dentro da página."""
        self._mao(); r = w.RECT(); u32.GetWindowRect(h, ctypes.byref(r))

        def na_barra(espera):
            fim = time.perf_counter() + espera
            while time.perf_counter() < fim:
                a = self.rotulos.foco_area()
                if a and a[1] + a[3] / 2 < max(r.top, 0) + 170 and a[3] < 90 and self.rotulos.foco_campo() and not self.rotulos.foco_na_pagina():
                    return True
                time.sleep(.02)
            return False
        self.tecla("Ctrl+L")
        if not na_barra(.35):                                  # o Opera às vezes ignora o Ctrl+L de uma página que acabou de abrir: põe o foco na barra direto
            if not self.rotulos.focar_barra(h) or not na_barra(.35):
                return False
            self.tecla("Ctrl+A")
        self._checar(); self.digitar(url)
        for t in ("Delete", "Enter"):                          # Delete: tira o que o navegador completou sozinho depois do que foi escrito
            self.tecla(t)
        return True

    def guardar_meu(self, antes, nova):
        """Depois de abrir: o que nasceu do pedido é dele. `antes` = (janelas, números das abas) de antes; `nova` = a janela que o pedido abriu, ou None. Num navegador guarda-se a aba, nunca a janela: ela pode encher a janela de
        abas dela depois. Mais de uma aba nova ao mesmo tempo: alguma é dela, e não se sabe qual; nenhuma vira dele."""
        if nova and nova not in antes[0] and classe(nova) not in NAVEGADORES[:2]:
            self.meus.append(("janela", nova)); return
        self.abas.quando = 0.0; novas = [a for a in self.abas.ler() if a[2] is not None and self.rotulos.numero(a[2]) not in antes[1]]
        if len(novas) == 1:
            self.meus.append(("aba", novas[0][0], novas[0][2]))

    def titulo_do_meu(self):
        """O título da última aba que ele abriu, ou ''."""
        return self.rotulos.nome_de(self.meus[-1][2]) if self.meus and self.meus[-1][0] == "aba" else ""

    def fechar_janela(self):
        """Fecha o programa da frente do jeito dele: quem tem algo sem salvar pergunta, como sempre."""
        self._mao(); self._checar(); h = u32.GetForegroundWindow()
        if h and classe(h) not in ("Progman", "WorkerW", "Shell_TrayWnd"):      # na área de trabalho, «fechar» é desligar o computador
            u32.PostMessageW(h, 0x0010, 0, 0)

    def minimizar(self):
        self._mao(); self._checar(); u32.ShowWindow(u32.GetForegroundWindow(), 6)

    def fechar_meus(self):
        """Fecha as abas e janelas que ele abriu, e só elas. Quem tem algo sem salvar pergunta, como sempre. Devolve quantas."""
        self._mao(); n, meus, self.meus = 0, self.meus, []
        for q, h, *g in reversed(meus):
            self._checar()
            if not u32.IsWindow(h):
                continue
            if q == "janela":
                u32.PostMessageW(h, 0x0010, 0, 0); n += 1
            elif para_frente(h) and self.rotulos.ir_para_aba(g[0]) and self.rotulos.na_frente(g[0]):
                self.tecla("Ctrl+W"); n += 1; time.sleep(.08)
        return n

    def abrir_na_frente(self, abrir, site=False, maximo=4.0):
        """Abre e garante que a janela nova (ou, num site, a do navegador que ganhou a aba) apareça na frente, e não piscando na barra de tarefas. Se a pessoa pegar o mouse ou digitar, não rouba a tela dela."""
        self._mao(); self._checar(); antes, frente = janelas(), u32.GetForegroundWindow(); abas = {self.rotulos.numero(a[2]) for a in self.abas.lista}
        try:
            _enviar(_ENT(0, _U(mi=_MOU(0, 0, 0, 0x0001, 0, _marca())))); u32.AllowSetForegroundWindow(0xFFFFFFFF)
        except PermissionError:
            pass
        abrir()

        def trazer():
            fim, nasceu = time.perf_counter() + maximo, None
            while time.perf_counter() < fim and not self.parou.is_set() and not self.cancelar.is_set() and self.pessoa.quando is None:
                if site and janelas().get(frente) != antes.get(frente):      # o navegador que já estava na frente ganhou a aba
                    break
                if u32.GetForegroundWindow() not in (frente, None):
                    nasceu = u32.GetForegroundWindow(); break
                if nova := qual_abriu(antes, janelas(), frente, site, classe):
                    nasceu = nova
                    try:
                        if para_frente(nova):
                            break
                    except PermissionError:
                        break
                time.sleep(.02)
            self.parou.wait(1.2)
            if not self.parou.is_set() and self.pessoa.quando is None:      # ela mexeu enquanto abria: o que apareceu pode ser dela
                self.guardar_meu((antes, abas), None if site else nasceu)      # num site, o que nasce é uma aba
        threading.Thread(target=trazer, daemon=True).start()

    # ── olhos ──
    def _monitor(self):
        """O monitor da janela que está na frente: é nele que a pessoa está trabalhando."""
        m = _MONITOR(); m.cbSize = ctypes.sizeof(_MONITOR)
        if u32.GetMonitorInfoW(u32.MonitorFromWindow(u32.GetForegroundWindow(), 1), ctypes.byref(m)):      # 1 = na falta de janela, o principal
            return m.rcMonitor.left, m.rcMonitor.top, m.rcMonitor.right, m.rcMonitor.bottom
        return 0, 0, u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)

    def _tirar(self):
        """(quando, Foto, miniatura para comparar, área do monitor)."""
        t0, area = time.perf_counter(), self._monitor(); h = self.gravando(); im = self.lente.foto(area, [h]) if h else None
        if h and not im and not self.parou.is_set():           # sem a lente, a IA veria o nosso desenho por cima da tela: ele se esconde para esta foto (ou de vez, se a lente morreu), e só se fotografa depois de ele confirmar
            self.escondida.clear(); self.mostrar("esconder", de_vez=self.lente.morta); self.escondida.wait(.4)
        im = im or ImageGrab.grab(area, all_screens=True).convert("RGB")
        if self.privado:                                       # modo privado: a IA vê só a janela da frente
            im = so_isso(im, area, self._da_frente())
        p = im.resize((LARGURA_IA, round(im.height * LARGURA_IA / im.width)), Image.BILINEAR); q = p.resize((1024, round(p.height * 1024 / LARGURA_IA)), Image.BILINEAR); g, h = io.BytesIO(), io.BytesIO()
        p.save(g, "JPEG", quality=60); q.save(h, "JPEG", quality=60)
        return t0, Foto(g.getvalue(), h.getvalue(), LARGURA_IA / 1024), q.convert("L").resize((160, 100)), area

    privado = False                                           # modo privado (18/12/2026): voz ou painel

    def _da_frente(self):
        """O que a IA pode ver no modo privado: a janela da frente e o que é dela por cima (menu, lista que se abre). Área de trabalho e barra de tarefas não são de nenhum programa: tudo preto."""
        h = u32.GetForegroundWindow()
        if not h or classe(h) in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
            return []
        caixas = [caixa(h)]

        def uma(x, _):
            if x != h and u32.IsWindowVisible(x) and (u32.GetWindow(x, 4) == h or classe(x) == "#32768"):      # 4 = quem é o dono; #32768 = menu
                caixas.append(caixa(x))
            return True
        u32.EnumWindows(_CADA(uma), 0)
        return caixas

    def antecipar(self, foto=True):
        """Ela começou a falar: lê os nomes do que há na janela. Ela respirou: tira a foto. Tudo por trás: quando a frase fechar, já está pronto."""
        self._pede_nomes.set(); self._pede_abas.set(); self._pede_links.set()
        if foto:
            self._pede.set()

    def _nomear(self):
        while not self.parou.is_set():
            if self.rotulos.ok and self._pede_nomes.wait(.2):
                self._pede_nomes.clear(); self._ler_botoes()
            elif not self.rotulos.ok:
                return

    def nomes(self):
        """O que há na janela da frente, pela última leitura: [(nome, x, y, largura, altura)]."""
        n = self._nomes
        return n[2] if n and n[0] == u32.GetForegroundWindow() and time.perf_counter() - n[1] < 12 else []

    def _folhear(self):
        """Lê por trás os links da página inteira, também os que estão fora da parte visível: quando ela troca (e de novo enquanto carrega), e quando a pessoa começa a falar."""
        vista, reler = None, []
        while not self.parou.is_set():
            pediu = self._pede_links.wait(.15); self._pede_links.clear()
            if not self.rotulos.ok:
                return
            h, agora = u32.GetForegroundWindow(), time.perf_counter(); chave = h, self._titulo(h)
            if classe(h or 0) not in NAVEGADORES:
                continue
            if chave != vista:
                vista, reler = chave, [agora + .35, agora + 1.8]      # a leitura de uma página grande ocupa meio segundo de um notebook: duas vezes bastam, e a fala pede outra se esta envelheceu
            if reler and agora >= reler[0]:
                reler.pop(0)
            elif not (pediu and (not self._links or self._links[0] != chave or agora - self._links[1] > 2.5)):
                continue
            try:
                self.rotulos.endereco(h)                       # acha a barra de endereço já: na hora de ir para uma aba, é só ler
                self._links = chave, time.perf_counter(), self.rotulos.links(h)
            except Exception:                                  # a página trocou no meio da leitura
                pass

    def visivel(self, dito, adotar=True):
        """O que ela chamou pelo nome, se está na janela da frente e não há dúvida: (nome, x, y, largura, altura) na escala da foto. None = a IA olha."""
        n = self.nomes()
        if not n:
            return None
        m = self._monitor(); n = [x for x in n if m[0] <= x[1] + x[3] / 2 < m[2] and m[1] <= x[2] + x[4] / 2 < m[3]]
        achado = (lambda a: a and a[:5])(escolher_aba(dito[4:], [x for x in n if len(x) > 5 and x[5] == "TabItem"])) if str(dito).startswith("aba ") else None; achado = achado or escolher(dito, n)
        if not adotar:                                         # o ouvido só quer saber se a frase faz sentido: o monitor da vez é assunto de quem age
            return achado
        self._adotar(m)
        return self._na_foto(achado)

    # ── botões por número (18/12/2026): a IA escolhe «#12» da lista, e o programa confere o item antes de agir ──
    MAX_BOTOES = 100                                          # a lista vai em toda pergunta: cem itens são umas 4 mil letras
    _botoes, _botoes_de = {}, None                            # {número: (nome, x, y, largura, altura, papel, item)} em pixels da tela, e de que janela

    def reler(self, desde=0.0):
        """O que se clica na janela da frente, lido depois de `desde`; senão lê de novo, aqui, até 0,8 s. Falso = não deu: o que se sabe é da tela de antes, e por ele não se clica."""
        h, serve = u32.GetForegroundWindow(), lambda: bool((n := self._nomes) and n[0] == h and n[1] >= desde and time.perf_counter() - n[1] < 12)
        if not serve() and self.rotulos.ok:
            if not (self._lendo and self._lendo[0] >= desde and self._lendo[1].is_alive()):      # a que já está em andamento serve: começar outra seria esperar de novo do zero
                self._comecar_a_ler()
            self._lendo[1].join(.8); desde = min(desde, self._lendo[0])      # acabou de ser lida: é a de agora
        return serve()

    def numerar(self, desde=0.0, manter=False):
        """A lista numerada do que se clica na janela da frente, para a IA: «#12 botão «Rotas» 1180 40 80 30», com o retângulo na escala da foto. A leitura tem de ser de depois de `desde`
        (a última ação); senão lê de novo, aqui, até 0,8 s. Guarda cada número com o lugar dele na tela, para conferir antes de clicar. '' = não há o que numerar.
        `manter`: quem já tinha número fica com ele, e só o que é novo ganha outro; é o que deixa mandar à IA só o que mudou."""
        if not self.reler(desde):
            self._botoes = {}; return ""
        n = self._nomes
        m = self._monitor(); self._adotar(m)
        itens = sorted((x for x in n[2] if m[0] <= x[1] + x[3] / 2 < m[2] and m[1] <= x[2] + x[4] / 2 < m[3]), key=lambda x: (round(x[2] / 8), x[1]))[:self.MAX_BOTOES]
        self._itens = itens; self._botoes, self._botoes_de = self._mesmos_numeros(itens) if manter and self._botoes else dict(enumerate(itens, 1)), n[0]
        return self._lista_escrita()

    _itens = ()

    def renumerar(self):
        """A mesma leitura, contada do 1 outra vez: a lista vai inteira."""
        self._botoes = dict(enumerate(self._itens, 1)); return self._lista_escrita()

    def _mesmos_numeros(self, itens):
        """O item com o mesmo nome e papel, o mais perto de onde estava, fica com o número que tinha."""
        papel, eram, com, novos = lambda b: b[5] if len(b) > 5 else "", {}, {}, []
        for i, b in self._botoes.items():
            eram.setdefault((b[0], papel(b)), []).append((i, b))
        for x in itens:
            if c := eram.get((x[0], papel(x))):
                perto = min(c, key=lambda e: abs(e[1][1] - x[1]) + abs(e[1][2] - x[2])); c.remove(perto); com[perto[0]] = x
            else:
                novos.append(x)
        return dict(sorted({**com, **dict(enumerate(novos, max(self._botoes) + 1))}.items()))

    def _lista_escrita(self):
        return "\n".join(f"#{i} {PAPEIS.get(x[5] if len(x) > 5 else '', 'item')} «{nome(x[0], 60)}» " + " ".join(map(str, self._na_foto(x[:5])[1:])) for i, x in self._botoes.items())

    sem_mouse = True                                          # «Trabalhar sem mexer no meu mouse» (painel, ligado de fábrica)
    _acionado = None                                          # (o item do campo que ele acabou de apertar pelo número, o que ele já escreveu nele)

    def acionar(self, n):
        """Aperta o #n sem mexer no mouse dela (18/12/2026): pelo jeito do próprio programa (Invoke, Toggle, SelectionItem, ExpandCollapse; num campo vazio, o foco). A ave vai até lá do mesmo jeito.
        False = não dá (opção desligada, item mudou, sem jeito próprio): quem chama usa o mouse. Mexeu no mouse, para, como sempre."""
        self._mao()
        if not self.sem_mouse or self._botoes.get(n) is None:
            return False
        self._checar(); b = self._botoes[n]; e = self._item(n)
        if e is None or not self.rotulos.acionar(e, b[5]):
            return False
        x, y = round(b[1] + b[3] / 2), round(b[2] + b[4] / 2); self._acionado = (e, "") if b[5] == "Edit" else None
        self.mostrar("pousar", x=x, y=y); self.mostrar("clicar", x=x, y=y, l=round(b[3]), a=round(b[4]))
        return True

    def escrever(self, texto):
        """Escreve no campo que ele acabou de apertar pelo número, sem teclado (Value). Uma linha só. False = digita como sempre."""
        self._mao(); a = self._acionado
        if not (self.sem_mouse and a and texto and "\n" not in texto and len(texto) <= 2000):
            return False
        self._checar()
        try:
            if not self.rotulos.escrever(a[0], texto, a[1]):
                self._acionado = None; return False
        except OSError:
            self._acionado = None; raise
        self._acionado = a[0], a[1] + texto; f = self._campo(); self.mostrar("digitar", **f); return True

    def adiantar_numero(self, n):
        """O cursor já sai para o #n. Se ele vai ser apertado sem o mouse, só a ave vai: o ponteiro dela fica onde está."""
        b = self._botoes.get(n)
        if b is None:
            return
        if self.sem_mouse and b[5] in JEITOS:
            self.mostrar("pousar", x=round(b[1] + b[3] / 2), y=round(b[2] + b[4] / 2)); return
        self.adiantar(*self.ponto_do_numero(n))

    def ponto_do_numero(self, n):
        """O meio do #n na escala da foto, sem reler: só para o cursor já sair voando."""
        b = self._botoes.get(n); f = b and self._na_foto(b[:5])
        return f and (round(f[1] + f[3] / 2), round(f[2] + f[4] / 2))

    def conferir_numero(self, n):
        """O #n relido agora: (nome, x, y, largura, altura, papel) na escala da foto, se ali ainda está o mesmo item; None se mudou, sumiu ou a janela é outra. Número velho não se clica às cegas."""
        b = self._botoes.get(n)
        return (*self._na_foto(b[:5]), b[5] if len(b) > 5 else "") if self._item(n) is not None else None

    def _item(self, n):
        """O item vivo do #n, relido (`Rotulos.elemento`), ou None."""
        b = self._botoes.get(n)
        if not b or len(b) < 7 or not self.rotulos.ok or u32.GetForegroundWindow() != self._botoes_de:
            return None
        return self.rotulos.elemento(b[6], b[0], b[5], b[1:5])

    def trazer(self, dito):
        """O mesmo, para o que está na página mas fora da parte visível: rola até lá. Mexe na tela: só com o pedido fechado."""
        saida = [None]

        def ir():
            try:
                h, l = u32.GetForegroundWindow(), self._links; vale = l and l[0] == (h, self._titulo(h))
                saida[0] = self.rotulos.trazer(h, dito, l[2] if vale else None, reler=not vale or time.perf_counter() - l[1] > 4)
            except Exception:                                 # janela que fechou, programa que não fala com a acessibilidade
                pass
        if not self.rotulos.ok:
            return None
        self._checar(); t = threading.Thread(target=ir, daemon=True); t.start(); t.join(1.2); self._adotar(self._monitor())
        return self._na_foto(saida[0])

    def achar(self, texto):
        """Rola a página até esse trecho do texto dela: (trecho, x, y, largura, altura) na escala da foto, ou None."""
        saida = [None]

        def ir():
            try:
                saida[0] = self.rotulos.achar(u32.GetForegroundWindow(), texto)
            except Exception:                                 # página que trocou, programa que não fala com a acessibilidade
                pass
        if not self.rotulos.ok:
            return None
        self._checar(); t = threading.Thread(target=ir, daemon=True); t.start(); t.join(2.5); self._adotar(self._monitor()); self.iguais = getattr(self.rotulos, "iguais", 1)
        return self._na_foto(saida[0])

    def na_pagina(self, dito):
        """Há na página, mesmo fora da parte visível, um link ou botão com exatamente esse nome? (Só olha o que já foi lido.)"""
        l = self._links; return bool(l and l[0][0] == u32.GetForegroundWindow() and " ".join(str(dito).split()).lower() in l[2])

    def _na_foto(self, achado):
        ax, ay = self.area[:2]
        return achado and (achado[0], *(round(v) for v in ((achado[1] - ax) * self.k, (achado[2] - ay) * self.k, achado[3] * self.k, achado[4] * self.k)))

    def _fotografar(self):
        while not self.parou.is_set():
            if self._pede.wait(.2):
                self._pede.clear()
                try:
                    self._filme = self._tirar()
                except OSError:                               # tela bloqueada ou trocando de resolução
                    pass

    def quadro(self, idade=0.0):
        """(Foto, miniatura). Vale a que já estava tirada se for de menos de `idade` segundos. O clique usa sempre o monitor da ÚLTIMA foto entregue, que é a que a IA viu."""
        f = self._filme
        if not (f and idade and time.perf_counter() - f[0] < idade):
            f = self._tirar()
        self._adotar(f[3])
        return f[1], f[2]

    def _adotar(self, area):
        self.area = area; self.larg, self.alt = area[2] - area[0], area[3] - area[1]; self.k = LARGURA_IA / self.larg

    def assentar(self, espera_mudar=0.0, maximo=2.5, passo=.06):
        """A foto para a IA. `espera_mudar`: até quanto esperar a ação anterior aparecer; `maximo`: até quanto esperar a tela parar de se mexer (0 = já está parada)."""
        self._mexendo = True; j, self.antes = assentada(self.quadro, self.antes if espera_mudar else None, espera_mudar, maximo, passo, 0 if maximo else .5, self._ler_ja, self.cancelar.is_set)      # até ela parar, conta como mexendo: um vídeo não para nunca, e uma lista lida no meio não é a desta foto
        self.parada_desde = time.perf_counter() if self._mexendo else self.parada_desde; return j

    parada_desde, _mexendo, _lendo = 0.0, False, None                          # desde quando a tela está como na última foto; (quando começou, a linha que lê os botões)

    def _ler_ja(self, quando):
        """A tela acabou de parar: os botões se leem agora, enquanto se confirma que ela parou mesmo. Voltou a mexer? Esta leitura não serve, e vem outra."""
        self._mexendo = quando is None
        if self._mexendo:
            return
        self.parada_desde = quando
        if not (self._lendo and self._lendo[1].is_alive()):      # uma de cada vez: com uma figura piscando, a tela «para» a cada instante, e cinco leituras da janela inteira corriam juntas
            self._comecar_a_ler()

    def _comecar_a_ler(self):
        t = threading.Thread(target=self._ler_botoes, daemon=True); self._lendo = time.perf_counter(), t; t.start()

    def _ler_botoes(self):
        h, t0 = u32.GetForegroundWindow(), time.perf_counter()
        try:
            n = h, t0, self.rotulos.clicaveis(h); self.s_nomes = time.perf_counter() - t0
            if not self._nomes or self._nomes[1] < t0:        # a que começou antes e acabou depois não passa por cima da mais nova
                self._nomes = n
        except Exception:                                     # janela que fechou no meio, programa que não fala com a acessibilidade
            pass

    def aguardar(self, minimo=1.0, largar=lambda: False):
        return aguardar(self.quadro, self.antes, minimo, largar)

    def trocou(self, espera=.3):
        return trocou(self.quadro, self.antes, espera)

    def outra_tela(self):
        """Uma função para chamar enquanto a IA pensa: a página que ela está olhando já é outra, e parou de mudar? (Acabou de carregar.) Olha umas oito vezes por segundo."""
        base, ant, vez = self.antes, None, 0.0

        def viu():
            nonlocal ant, vez
            if time.perf_counter() - vez < .12:
                return False
            vez = time.perf_counter(); m = self.quadro()[1]; antes, ant = ant, m
            return antes is not None and mudou(base, m, .6, fino=True) and not mudou(antes, m, .35, fino=True)
        return viu

    def fez_efeito(self, espera=1.2):
        """A tela mudou desde a última foto que a IA viu?"""
        t0 = time.perf_counter()
        while True:
            if mudou(self.antes, self.quadro()[1], .35, fino=True):
                return True
            if time.perf_counter() - t0 > espera:
                return False
            time.sleep(.04)

    @staticmethod
    def _titulo(h):
        b = ctypes.create_unicode_buffer(300); u32.GetWindowTextW(h, b, 300); return b.value

    def janela(self):
        return nome(self._titulo(u32.GetForegroundWindow()), 200)

    def botao_em_foco(self):
        return self.rotulos.foco_botao() if self.rotulos.ok else ""

    # ── mãos ──
    def _ponto(self, x, y):
        return self.area[0] + max(0, min(self.larg - 1, round(x / self.k))), self.area[1] + max(0, min(self.alt - 1, round(y / self.k)))

    def rotulo(self, x, y):
        """O que o Windows diz que está ali. Se quem responde é a nossa própria camada (a mão da pessoa está num botão dela), pede licença e olha de novo."""
        for _ in range(6):
            r = self.rotulos.em(*self._ponto(x, y))
            if not r.get("pid") or r["pid"] != self.camada():
                break
            self.mostrar("mirar"); time.sleep(.04)
        return r

    def campo_em_foco(self):
        return self.rotulos.campo() if self.rotulos.ok else None

    def nome_do_campo(self):
        return self.rotulos.campo_nome() if self.rotulos.ok else ""

    def marca(self):
        """A janela e o campo em foco: o que tem de ser o mesmo entre a pergunta e o sim. Sem campo, o site (ou o título, fora do navegador)."""
        h = u32.GetForegroundWindow(); c = self.campo_em_foco()
        return h, c[0] if c else self.site_da_frente() or (self._titulo(h) if classe(h or 0) not in NAVEGADORES else "")

    def baixados(self):
        """O que chegou em Downloads desde a última vez que se perguntou."""
        return self._baixados.novos() if self._baixados else []

    def senha_em_foco(self):
        return self.rotulos.foco_e_senha()

    def _mover(self, x, y, palpite=False):
        """Voa até lá em curva, com o cursor de verdade embaixo da ave: a tela reage a quem passa por cima, e a pessoa vê para onde vai. Um piloto por vez: voo novo derruba o anterior, e palpite não derruba clique."""
        self._mao(); self._checar(); px, py = self._ponto(x, y)
        with self._leme:
            if palpite and self._clicando:
                return
            self._vez += 1; meu = self._vez; ox, oy = self._pos(); self._passei = ()
        calma = getattr(self, "calma", False); caminho = rota(ox, oy, px, py, self.velocidade, calma=calma); t0 = time.perf_counter(); self.mostrar("voar", x=px, y=py, de=[ox, oy], ms=round(1000 * caminho[-1][0]), pts=resumo(caminho, ox, oy), calma=calma)
        for t, cx, cy in caminho:
            while (falta := t - (time.perf_counter() - t0)) > 0:
                time.sleep(min(falta, .004))
            self._checar()
            with self._leme:
                if self._vez != meu:
                    return
                u32.SetCursorPos(round(cx), round(cy)); self._passei = (*self._passei[-5:], (round(cx), round(cy))); self._onde, self._passou = self._passei[-1], time.perf_counter()

    def adiantar(self, x, y):
        """A IA já disse para onde, mas ainda não acabou de falar: o cursor sai voando. Só anda; quem clica é `clicar`, depois de tudo conferido."""
        if self.so_mostra:
            return
        def ir():
            try:
                self._mover(x, y, palpite=True)
            except (Pausa, Encerrado, Cancelado):                  # quem clica percebe de novo
                pass
        t = threading.Thread(target=ir, daemon=True); self._voo = t, (x, y); t.start()

    def ponteiro(self, x, y):
        """O ponteiro vai num salto, em pontos da tela: é a mão ligeira jogando (`partida.py`). O vigia fica sabendo que fomos nós, e a ave acompanha umas dez vezes por segundo."""
        self._mao(); agora = time.perf_counter()
        with self._leme:
            if self._onde and agora - self._passou < .5:       # com um salto a cada 17 ms, o vigia (três leituras seguidas) nunca via a mão dela num touchpad: aqui se vê o que ela puxou entre um salto e outro
                px, py = self._pos(); d = min(abs(px - a) + abs(py - b) for a, b in (*self._passei[-3:], self._onde)); self._puxou = [(q, v) for q, v in self._puxou if agora - q < .5] + ([(agora, d)] if d > 3 else [])
                if len(self._puxou) > 3 and sum(v for _, v in self._puxou) > 40:
                    self._puxou, self._onde = [], None; self.pessoa.quando, self.pessoa.motivo, self.pessoa.como = agora, "pegou o mouse", f"puxou o ponteiro para {px},{py} durante o jogo"; return
            u32.SetCursorPos(x, y); self._passei = (*self._passei[-9:], (x, y)); self._onde, self._passou = (x, y), agora
        if agora - self._mostrei > .1:
            self._mostrei = agora; self.mostrar("pousar", x=x, y=y)

    _mostrei, _puxou = 0.0, ()                                # quando a ave foi mostrada; o que o ponteiro andou sem ser por nós

    def tocamos(self):
        """Um toque do jogo: onde o aviso direto do mouse não liga, é pelo relógio que se sabe que não foi ela."""
        self._mao(); _nosso_tique[0] = ctypes.windll.kernel32.GetTickCount()

    def clicar(self, x, y, vezes=1):
        self._mao(); self._acionado = None
        with self._leme:
            self._clicando = True
        try:
            if (v := self._voo) and v[1] == (x, y):            # já está indo para lá
                v[0].join(1)
            self._voo = None
            if self._pos() != self._ponto(x, y):
                self._mover(x, y)
            time.sleep(.02); self._checar(); alvo = self._ponto(x, y); self.mostrar("clicar", x=alvo[0], y=alvo[1], duplo=vezes == 2)
            with self._leme:                                   # um esbarrão de poucos pixels não é a pessoa, mas o clique tem de cair no alvo: acerta e clica sem soltar o leme
                if self._pos() != alvo:
                    u32.SetCursorPos(*alvo)
                self._onde = alvo
                for _ in range(vezes):
                    _enviar(_ENT(0, _U(mi=_MOU(0, 0, 0, 0x0002, 0, _marca()))), _ENT(0, _U(mi=_MOU(0, 0, 0, 0x0004, 0, _marca()))))
        finally:
            self._clicando = False

    LENTOS = ("Notepad",)                                     # janelas que embaralham letra chegando depressa
    LENTO_CAMPO = ("RichEditD2D",)                            # a caixa de texto do Bloco de Notas novo (e de quem a usa)

    def _devagar(self):
        """O programa da frente embaralha o texto que chega depressa? O Bloco de Notas do Windows 11 repete e troca letras acima de umas 100 por segundo: «Arroz» virava «zzzzzzz» (20/12/2026, 0 de 3 nos
        ritmos de 12, 4 e 2 letras por vez; 3 de 3 com uma letra a cada 10 ms). Nele, uma letra por vez."""
        h = u32.GetForegroundWindow()
        if classe(h) in self.LENTOS:
            return True
        g = _FIO(); g.cbSize = ctypes.sizeof(_FIO)
        return bool(u32.GetGUIThreadInfo(u32.GetWindowThreadProcessId(h, None), ctypes.byref(g)) and g.hwndFocus and classe(g.hwndFocus).startswith(self.LENTO_CAMPO))

    def digitar(self, t):
        self._mao(); self._acionado = None; alvo = u32.GetForegroundWindow(); self.escrito = 0; self.mostrar("digitar", **self._campo())
        n, pausa = (1, .01) if self._devagar() else (12, .012)
        for i in range(0, len(t), n):
            self._checar()
            if u32.GetForegroundWindow() != alvo:             # a janela trocou no meio: o resto do texto não cai no lugar errado
                raise Pausa("a janela mudou enquanto eu digitava")
            self.escrito = i + n
            e = []
            for c in t[i:i + n].replace("\r", ""):
                if c == "\n":
                    e += [_ENT(1, _U(ki=_TEC(0x0D, 0, f, 0, _marca()))) for f in (0, 2)]; continue
                for u in memoryview(c.encode("utf-16-le")).cast("H"):
                    e += [_ENT(1, _U(ki=_TEC(0, u, f, 0, _marca()))) for f in (4, 6)]
            e and _enviar(*e); time.sleep(pausa)

    def tecla(self, t, mandado=False):
        """`mandado`: ela pediu com todas as letras uma combinação que ele não aperta sozinho («fecha o Word», «bloqueia o computador»)."""
        self._mao()
        if mandado and {x.strip().lower() for x in str(t).split("+")} == {"win", "l"}:      # o Windows ignora Win+L vindo de programa
            self._checar(); u32.LockWorkStation(); return
        vk = combinacao(t, mandado)
        if not vk:
            raise ValueError(f"tecla «{t}» não é minha")
        self._checar(); self._acionado = None                  # depois de uma tecla, o campo pode ser outro, ou ter mais do que o nosso
        if 0x1B in vk:
            self._nosso_esc = time.perf_counter()
        try:
            if onde := self._onde_a_tecla_mexe(str(t).lower().replace(" ", "")):      # a ave vai até onde a coisa acontece; o mouse de verdade fica parado
                self.mostrar("pousar", x=onde[0], y=onde[1])
        except Exception:                                      # é só enfeite: nunca impede a tecla
            pass
        _enviar(*[_ENT(1, _U(ki=_TEC(v, 0, 0, 0, _marca()))) for v in vk], *[_ENT(1, _U(ki=_TEC(v, 0, 2, 0, _marca()))) for v in reversed(vk)])

    def midia(self, quer):
        """Pausa ou solta o que está tocando. O Windows tem uma tecla só para as duas coisas: antes olha se há som, e depois confere se mudou. Falso = não era o caso; a IA olha a tela."""
        from .som import tocando
        if (agora := tocando()) is None or agora != (quer == "pausar"):
            return False
        self.tecla("TocarPausar"); fim = time.perf_counter() + 1.2
        while time.perf_counter() < fim:
            time.sleep(.1)
            if tocando(250) != agora:
                return True
        return False

    def _onde_a_tecla_mexe(self, t):
        """(x, y) na tela: o alto da janela para as abas, o miolo para a página, ou None."""
        r = w.RECT(); u32.GetWindowRect(u32.GetForegroundWindow(), ctypes.byref(r)); larg, alt = r.right - r.left, r.bottom - r.top
        if larg < 200 or alt < 200:
            return None
        if t in ("ctrl+t", "ctrl+w", "ctrl+tab", "ctrl+shift+tab", "ctrl+n", "ctrl+l"):
            return r.left + round(larg * .3), max(r.top, 0) + 24
        return {"pagedown": (r.right - 46, r.top + round(alt * .72)), "end": (r.right - 46, r.bottom - 60), "ctrl+end": (r.right - 46, r.bottom - 60), "pageup": (r.right - 46, r.top + round(alt * .32)), "home": (r.right - 46, r.top + 130), "ctrl+home": (r.right - 46, r.top + 130), "f5": (r.left + round(larg * .08), max(r.top, 0) + 62),
                "alt+left": (r.left + round(larg * .03), max(r.top, 0) + 62), "alt+right": (r.left + round(larg * .05), max(r.top, 0) + 62)}.get(t)

    def rolar(self, x, y, linhas):
        self._mao(); self._mover(x, y); self.mostrar("rolar", x=self._onde[0] if self._onde else 0, y=self._onde[1] if self._onde else 0, linhas=linhas)
        _enviar(_ENT(0, _U(mi=_MOU(0, 0, ctypes.c_ulong(int(-linhas * 40) & 0xFFFFFFFF).value, 0x0800, 0, _marca()))))

    def _campo(self):
        """Onde a ave fica enquanto digita: no cursor de texto, se o programa diz; senão no campo, se ele é pequeno; senão onde está o mouse (um documento inteiro não é um lugar)."""
        g = _FIO(); g.cbSize = ctypes.sizeof(_FIO)
        if u32.GetGUIThreadInfo(u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), None), ctypes.byref(g)) and g.hwndCaret:
            p = w.POINT(g.rcCaret.left, g.rcCaret.top); u32.ClientToScreen(g.hwndCaret, ctypes.byref(p))
            return {"x": p.x, "y": p.y, "l": 2, "a": max(16, g.rcCaret.bottom - g.rcCaret.top)}
        r = self.rotulos.foco_area() if self.rotulos.ok else None
        x, y = self._pos()
        return dict(zip(("x", "y", "l", "a"), r if r and r[2] <= 1200 and r[3] <= 160 else (x, y, 0, 0)))

    def na_tela(self, forma, x, y, l=0, a=0):
        """Da foto da IA para a tela de verdade (para anotar)."""
        return desenho(forma, *self._ponto(x, y), l / self.k, a / self.k, self.area)

    def texto(self):
        """O texto da página (ou do documento) que está na frente, inteiro, como o Windows o lê."""
        return self.rotulos.texto(u32.GetForegroundWindow()) if self.rotulos.ok else ""

    def copiar(self, t):
        """Põe um texto na área de transferência."""
        _transferir(13, (str(t).replace("\r", "").replace("\n", "\r\n") + "\0").encode("utf-16-le"))

    def print(self):
        """A foto da tela, sem a camada, na área de transferência: é só colar."""
        h = self.gravando(); im = self.lente.foto(self.area, [h]) if h else None; b = io.BytesIO()
        (im or ImageGrab.grab(self.area, all_screens=True)).convert("RGB").save(b, "BMP"); _transferir(8, b.getvalue()[14:])

    def fechar(self):
        self.parou.set(); self.lente.fechar(); self.pessoa.encerrar()
