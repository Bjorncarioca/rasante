"""O motor: liga o ouvido, a tela, a IA e a camada que se vê. A casca (Electron) abre este programa e fala com ele por uma porta desta máquina (`canal.py`).   python -m rasante.motor"""
import base64, ctypes, json, os, queue, re, sys, threading, time, traceback
from pathlib import Path
from . import abertos, aprender, cofre, comandos, confere, convivio, fala, fluxos, idioma, oracoes, penas, provedores, reflexos, travas, vocabulario, voo as voo_
from .caderno import Diario, Habitos, _gravar, _ler
from .canal import Canal
from .pressa import Pressa

FONE = re.compile(r"hands-?free|\bag audio|airpods|\bbuds\b|bluetooth|^(?:headset|fones? de ouvido)\b", re.I)      # ouvir o tempo todo por um fone sem fio derruba o som dele para qualidade de telefone
SEM_TITULO = re.compile(r"\b(?:login|entrar|fazer login|sign in|log in|carregando|loading|nova aba|new tab|nova guia|inicio rapido|erro|error|sem titulo|untitled)\b|https?:|^$")
CASA = re.compile(r"(?:localhost|127\.|10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.)")
PROGRAMA = {"winword": "Word", "excel": "Excel", "powerpnt": "PowerPoint", "explorer": "Arquivos do computador", "notepad": "Bloco de Notas", "calculatorapp": "Calculadora", "applicationframehost": "Programa do Windows", "code": "VS Code", "acad": "AutoCAD", "sketchup": "SketchUp", "acrobat": "Acrobat", "opera": "Opera", "chrome": "Chrome", "msedge": "Edge", "photoshop": "Photoshop", "lumion": "Lumion", "whatsapp.root": "WhatsApp"}
ESTADOS = {"pensando": "pensando", "pergunta": "perguntando", "pausado": "pausado", "retomou": "ouvindo", "cancelou": "ouvindo", "ignorou": "ouvindo"}


NO_MAC = """
- Este computador é um Mac. Escreva as teclas do mesmo jeito («tecla Ctrl+C», «tecla Ctrl+L»): o programa troca por Command sozinho. O menu do programa fica no alto da tela, não na janela. «abrir» usa o nome do aplicativo (Safari, Notas, Mail, Ajustes do Sistema)."""


NO_LINUX = """
- Este computador é Linux (prévia). As teclas são as mesmas do Windows («tecla Ctrl+L»); a tecla Win é a Super. «abrir» usa o nome do programa como aparece no menu (Firefox, Arquivos, Terminal, Configurações).
- Aqui o programa não lê o nome dos botões nem o texto da página: aponte pela foto, e diga sempre o nome do alvo."""


def telas():
    from . import telas_windows
    return telas_windows


class _NaoJogo(RuntimeError):
    pass


class Motor:
    """Um por processo. As peças pesadas (modelo de voz e sessão da IA) ficam quentes entre uma abertura e outra; o microfone só fica ligado com o Rasante aberto."""

    protegida = "Uma janela protegida do Windows está na frente. Quando ela sair, me peça de novo."
    feitos, dito_no_cartao, vez_fala, quer_cad = (), "", 0, None      # o que se fez desde a última fala, para contar em voz alta
    instrucoes = None                                         # o celular fala de toque e de aplicativo, não de mouse e de janela
    portaria, mandado, mandados, so_de_fora, etiqueta, SOZINHO = None, None, (), False, "", 25      # pedidos de outros programas (`portaria.py`): o de agora e os que esperam; `so_de_fora`: a ave abriu só para eles

    def __init__(self, porta, senha):
        self.cfg, self.sair, self.aberto, self.cancelar = {}, threading.Event(), threading.Event(), threading.Event()
        self.digitadas, self.ouvido, self.cerebro, self.tela, self.com_ia, self.voo = queue.Queue(), None, None, None, "", None; self.secretas = queue.Queue()      # `secretas`: o que ela digita na nossa caixa com a senha em aberto; a rotina que disparar nessa hora continua indo para `digitadas`
        self.programas, self.tempos = reflexos.Programas(), []
        self.diario, self.habitos, self.dono, self.chamado, self.junto, self._tentou, self.rotinas, self.vez = Diario(), Habitos(), None, None, "", 0.0, {}, 0; self.saber, self.abriu, self._olhando = aprender.Saber(), [], threading.Lock(); self.uso, self.limites, self.vistos = provedores.Uso(), {}, {}      # `junto`: o pedido que veio na mesma frase do «Rasante, ativar»
        self.mandados, self.recentes, self._fila_mcp = [], {}, threading.Lock()
        self.estado, self.quente, self.desenhou = ("ouvindo", 0.0), False, False; self.ultima = time.time(); self.boca = fala.Boca(lambda tipo, **k: self.canal.enviar(tipo, **k), lambda: self.cfg); self.canal = Canal(porta, senha, self._recado)

    # ── o que a camada manda ──
    def _recado(self, m):
        t = m.get("tipo")
        if t == "config":
            velho, self.cfg = self.cfg, m; pasta = m.get("pasta") or ""
            if pasta != (velho.get("pasta") or ""):
                self.senhas = cofre.Cofre(pasta) if pasta else None; self.saber = aprender.Saber(pasta); self.uso = provedores.Uso(os.path.join(pasta, "uso.json") if pasta else ""); self.vistos = _ler(os.path.join(pasta, "limites.json")) if pasta else {}; self.limites = {i: j for i in self.vistos if (j := self._ainda_vale(i))}
            self._juntar()
            if pasta and (velho.get("pasta"), velho.get("diario")) != (pasta, m.get("diario")):
                self.diario = Diario(os.path.join(pasta, "diario") if m.get("diario") else ""); self.habitos = Habitos(os.path.join(pasta, "habitos.json")); self.jogos_em = os.path.join(pasta, "jogos.json")
            if m.get("aprender"):
                threading.Thread(target=self._aprender, daemon=True).start()
            elif velho.get("aprender"):                        # ela desligou: some o que veio do uso
                self.saber.apagar_uso(); self._juntar(); self.canal.enviar("aprendido")
            if not m.get("chamar"):
                threading.Thread(target=self._calar, daemon=True).start()
            if self.tela:
                self.tela.velocidade, self.tela.sem_mouse = m.get("velocidade", 1), m.get("sem_mouse", True)
                if getattr(self.tela, "privado", False) != bool(m.get("privado")):      # ligou ou desligou no painel com ele aberto
                    self.tela.privado = bool(m.get("privado")); self._modos()
            if m.get("pronto") and not self.quente:            # o modelo de voz já fica carregado: ela aperta o atalho e fala
                self.quente = True; threading.Thread(target=self._esquentar, daemon=True).start()
            if pasta != (velho.get("pasta") or "") or bool(self.portaria) != (bool(pasta) and m.get("outros_programas", True) is not False):
                self._abrir_portaria(pasta if m.get("outros_programas", True) is not False else "")
        elif t == "abrir":
            self.vez += 1; self.aberto.set()
        elif t == "fechar":
            self.aberto.clear()
        elif t == "sair":
            self.aberto.clear(); self.sair.set()
        elif t == "escondida":                                 # a camada saiu da captura: pode fotografar
            if self.tela:
                self.tela.escondida.set()
        elif t == "som":                                       # o microfone sem eco, que a casca abriu (`microfone_limpo.py`)
            self.mic_limpo and self.mic_limpo.chegou(m)
        elif t == "cadastro":
            threading.Thread(target=self._cadastrar, args=(m,), daemon=True).start()
        elif t == "cadastro-acao":                             # no meio da leitura: repetir, voltar, parar
            self.quer_cad and self.quer_cad.put((str(m.get("q")), m.get("i")))
        elif t == "dizer":                                     # o painel fala: prévia de voz, chegada, leitura de tela
            self.boca.dizer(m.get("texto"), str(m.get("onde") or "painel"), str(m.get("voz") or ""), float(m.get("rapidez") or 0))
        elif t == "calar":
            self.boca.calar()
        elif t == "tocou":
            self.boca.tocou(m.get("id"))
        elif t == "chegada":                                   # a ave está conversando com ela na tela: ninguém mais escuta o nome
            self.em_chegada = bool(m.get("aberta")); self.opcoes = self.opcoes and self.em_chegada; self._calar() if self.em_chegada else self.boca.calar()
        elif t == "opcoes":                                    # ela pode escolher falando
            self.opcoes = bool(m.get("ligar")); self.nomes_opcoes = [str(x)[:60] for x in m.get("nomes") or ()][:20]; self.opcoes and threading.Thread(target=self._ouvir_opcoes, daemon=True).start()
        elif t == "cofre":                                     # a aba «Senhas» do painel; conferir quem é pode demorar
            threading.Thread(target=self._cofre, args=(m,), daemon=True).start()
        elif t == "teclado":                                   # ela abriu ou fechou a caixa de digitar. Com ele trabalhando, ele espera: a senha e a resposta a uma pergunta não são interrupção
            self.digitando = bool(m.get("ligado")); v = self.voo
            if self.digitando and v and self.tela and not (self.segredo or v.confirmar or v.aberta):
                self.tela.pessoa.quando, self.tela.pessoa.motivo = time.perf_counter(), "abriu a caixa para digitar"
        elif t == "foco" and sys.platform == "win32":          # a caixa de digitar fechou: o teclado volta para a janela dela
            telas().devolver_foco(self.cfg.get("janela"), getattr(self.tela, "dela", None))
        elif t == "livre":                                     # dá para um compromisso começar, ou ela está apresentando, num jogo, num filme?
            self.canal.enviar("livre", sim=not convivio.tela_cheia())
        elif t == "fluxo":                                     # executar um fluxo do painel ou da agenda
            threading.Thread(target=self._rodar_fluxo, args=(m,), daemon=True).start()
        elif t == "parar-fluxo":
            self.corrida and self.corrida.para.set(); self.cancelar.set()
        elif t == "vozes":
            threading.Thread(target=lambda: self.canal.enviar("vozes", **self.boca.lista()), daemon=True).start()
        elif t == "baixar-voz":
            threading.Thread(target=lambda: (self.boca.baixar(lambda p, porque: self.canal.enviar("baixando-voz", andou=p, porque=porque)), self.canal.enviar("vozes", **self.boca.lista())), daemon=True).start()
        elif t == "parar-baixa":
            self.boca._parar = True
        elif t == "apagar-diario":                             # ela apagou nos ajustes: o que está na memória também vai
            self.diario.aberto = None; self.habitos.apagar(); self._apagar_jogos(); self.saber.d["ideias"] = []; self.saber.gravar(); self.canal.enviar("aprendido")
        elif t == "posso":                                     # chegou a hora de uma rotina: ela ainda existe, e a pessoa não está apresentando nem num jogo?
            n = str(m.get("nome") or ""); existe = " ".join(re.findall(r"[a-z0-9]+", travas.liso(n))) in self.rotinas
            self.canal.enviar("sem-rotina", nome=n) if not existe else self.canal.enviar("posso", nome=n, sim=not convivio.tela_cheia())
        elif t == "provedores":                                # o painel quer saber quem está ligado e quanto resta
            threading.Thread(target=provedores.olhar_todos, args=(self.cfg, self._provedor, m.get("quais")), daemon=True).start()
        elif t == "provar":
            threading.Thread(target=lambda: self.canal.enviar("provado", **provedores.provar({**self.cfg, "modelos": {**(self.cfg.get("modelos") or {}), **({str(m.get("id")): str(m["modelo"])} if m.get("modelo") else {})}}, str(m.get("id")), self.uso.contar, ao_limite=self._limite)), daemon=True).start()
        elif t == "apagar-uso":
            self.uso.apagar()
        elif t == "aprender":                                  # o painel pediu para olhar de novo, agora
            threading.Thread(target=self._aprender, args=(True,), daemon=True).start()
        elif t == "esquecer-voz":
            self._dono().perfil = None; self._dono().arquivo and self._dono().arquivo.unlink(missing_ok=True)
        elif t == "acao":
            a = str(m.get("acao", "")); self.ultima = time.time(); self.so_de_fora = False      # ela pegou: a ave fica aberta como se ela tivesse aberto
            if a == "parar":
                self.boca.calar(); self.cancelar.set(); self.corrida and self.corrida.para.set()
            elif a in ("pode", "nao"):
                (self.secretas if self.segredo else self.digitadas).put("pode" if a == "pode" else "não")
            elif a.startswith("rotina:"):
                if p := self.rotinas.get(" ".join(re.findall(r"[a-z0-9]+", travas.liso(a[7:])))):
                    self.digitadas.put(p)
                else:
                    self.canal.enviar("sem-rotina", nome=a[7:])
            elif a.startswith("pedido:") and travas.mandou_sair(a[7:]):      # «Rasante, parar», digitado, vale como falado
                self._ouviu(a[7:], True)
            elif a.startswith("pedido:") and not self.segredo and time.time() - self._fim_segredo < 1:      # o Enter saiu junto com o fim da espera: é a senha, e não vira pedido
                self.canal.enviar("recado", texto="Acabou o tempo da senha")
            elif a.startswith("pedido:") and a[7:].strip():
                (self.secretas if self.segredo else self.digitadas).put(a[7:].strip())
            elif a == "folha-fechada" and self.voo:            # ela fechou o cartão: «copia» volta a ser o que está selecionado
                self.voo.escrito = ""

    def _esquentar(self):
        try:
            from . import ouvidos, telas_windows               # noqa: F401  (só o carregar já demora)
            ouvidos.Fala.carregar(); self._voz_pronta()
        except Exception as x:                                 # sem o modelo, quem conta à pessoa é o `voar`
            print("esquentar:", type(x).__name__, file=sys.stderr)

    # ── de quem é a voz ──
    mic_limpo, nomes_ditos, fala_dela = None, None, ""

    def _mic(self):
        """O microfone: sem o som do próprio computador, se a casca sabe tirar; senão, o de sempre."""
        from . import microfone, microfone_limpo
        q = self.cfg.get("microfone") or ""
        if not self.cfg.get("mic_limpo"):
            return microfone.Microfone(q)
        self.mic_limpo = microfone_limpo.Limpo(lambda tipo, **k: self.canal.enviar(tipo, **k), q, microfone.Microfone); return self.mic_limpo

    def _certo(self, texto):
        """As palavras que o transcritor não conhece, no lugar: IDE, Antigravity, os programas deste computador e o que ela corrigiu."""
        if self.segredo:                                       # «Cloud 9» é a senha dela, não o Claude
            return texto
        if self.nomes_ditos is None and self.programas.pronto.is_set():
            self.nomes_ditos = vocabulario.nomes_bons(self.programas.nomes)
        return vocabulario.certo(texto, self.nomes_ditos, [(x.get("nome", ""), x.get("certo", "")) for x in self.saber.vale("palavras", self.cfg.get("fora"))])

    def _dono(self):
        from .vozes import Dono
        arq = os.path.join(self.cfg.get("pasta") or "", "voz.json") if self.cfg.get("pasta") else ""
        if self.dono is None or str(self.dono.arquivo or "") != str(arq):
            self.dono = Dono(arq)
        return self.dono

    def _voz_pronta(self):
        """Abre já o modelo que reconhece a voz dela: a primeira frase não pode passar porque ele ainda estava abrindo (0,3 s)."""
        if self._dono().perfil is not None:
            import numpy as np
            self._dono().assinatura(np.zeros(16000, np.float32))

    def _outra(self):
        """Quem confere se a frase é de outra pessoa, ou None: sem cadastro, ou com a opção desligada, ele ouve todo mundo."""
        d = self._quem(); return d.outra if d else None

    def _quem(self):
        """A voz cadastrada, no microfone de agora; None: sem cadastro, ou com a opção desligada."""
        from . import microfone
        d = self._dono() if self.cfg.get("so_eu", True) else None
        if not d or d.perfil is None:
            return None
        d.mic = self.cfg.get("microfone") or microfone.padrao(); return d

    FRASES = ("O céu amanheceu azul em cima da serra, e o café já está na mesa.", "Ontem choveu a tarde inteira, mas a obra não parou por causa disso.", "Esta é a minha voz, e é com ela que eu trabalho todos os dias.")
    CAPTEI, LEMBRA = ("Captei.", "Muito bem.", "Ótimo.", "Essa ficou boa.", "Perfeito."), 14      # segundos calada até ele lembrar que está ouvindo

    def _cadastrar(self, m=None):
        """A coleta guiada: a ave diz a frase, ela repete, a ave confirma e passa à próxima. Sem pressa: quem demora não perde o que já leu. O som fica só na memória, até acabar."""
        from . import microfone
        from .medidor import Medidor
        from .ouvidos import Corte
        from .vozes import Gente
        m = m or {}; textos = [str(f)[:200] for f in m.get("frases") or self.FRASES][:12]; n = len(textos); e = lambda **k: self.canal.enviar("cadastro", total=n, **k); mic = None
        if self.aberto.is_set():                               # aberto, ele obedeceria às frases lidas
            e(fase="erro", texto="Feche o Rasante primeiro: diga «Rasante, parar»."); return
        if getattr(self, "gravando_voz", False):               # dois cliques no botão não ligam dois microfones
            return
        self.gravando_voz, self.quer_cad = True, queue.Queue(); self._calar(); guardadas = getattr(self, "_lidas", {}) if m.get("continuar") else {}; sons = [guardadas.get(f) for f in textos]; dizer = bool(m.get("falar", True)); pedidas = [i for i in m.get("so") or () if 0 <= i < n]

        def quer():
            try:
                return self.quer_cad.get_nowait()
            except queue.Empty:
                return "fechou" if self.aberto.is_set() or self.sair.is_set() else None, None

        def falar(texto):
            """Diz e espera acabar, jogando fora o que o microfone ouviu dele. Devolve o que ela apertou no meio."""
            if not dizer:
                return None, None
            k = self.boca.dizer(texto, "painel"); fim = time.time() + 40
            while not self.boca.espere(k, 0) and time.time() < fim:
                mic.ler(); q = quer()
                if q[0]:
                    self.boca.calar(); return q
            while self.boca.falando() and time.time() < fim:   # o eco da sala
                mic.ler()
            return None, None
        try:
            mic = self._mic(); mic.iniciar(); medidor, i, fala_, vistas = Medidor(), pedidas[0] if pedidas else next((k for k, x in enumerate(sons) if x is None), 0), True, 0
            while True:
                if i >= n:
                    falta = [k for k, x in enumerate(sons) if x is None]
                    if falta:
                        i = falta[0]; continue
                    e(fase="aprendendo", i=n); self._lidas = dict(zip(textos, sons)); nao = self._dono().cadastrar(sons)
                    if nao and vistas < 2 and (pior := self._destoa(sons)) is not None:      # uma só saiu diferente: repete essa, não tudo
                        vistas += 1; i, sons[pior] = pior, None; e(fase="de-novo", i=pior, texto="Uma das frases saiu diferente das outras. Vamos repetir só ela."); falar("Uma das frases saiu diferente das outras. Vamos repetir só ela."); continue
                    e(fase="erro" if nao else "pronto", i=n, texto=nao or ""); falar(nao or "Pronto: aprendi a sua voz."); self._lidas = {}; return
                q, j = None, None
                if fala_:
                    e(fase="dizendo", i=i, texto=textos[i]); q, j = falar(textos[i])
                corte, quieta, lembrou, r = Corte(700, Gente()), time.time(), 0, None
                if not q:
                    e(fase="ouvindo", i=i, texto=textos[i])
                while not q and r is None:
                    b = mic.ler(); q, j = quer()
                    if b is None or not len(b):
                        continue
                    for v in medidor.medir(b):
                        self.canal.enviar("nivel", **v)
                    x = corte.alimentar(b)
                    if isinstance(x, str) and x != "nada":
                        quieta = time.time()
                    if x is not None and not isinstance(x, str):
                        r = x
                    elif time.time() - quieta > self.LEMBRA:
                        lembrou += 1; quieta = time.time()
                        if lembrou > 3:                        # foi embora: solta o microfone, e o que já leu fica guardado
                            self._lidas = {t: s for t, s in zip(textos, sons) if s is not None}; e(fase="parado", i=i, texto="Parei de ouvir. Quando quiser, continue de onde parou."); falar("Parei de ouvir. Quando quiser, continue de onde parou."); return
                        e(fase="espera", i=i, texto="Estou ouvindo. Leia quando quiser."); q, j = falar("Estou ouvindo. Leia quando quiser."); q or e(fase="ouvindo", i=i, texto=textos[i])
                if q in ("parar", "fechou"):
                    self._lidas = {t: s for t, s in zip(textos, sons) if s is not None}; e(fase="parado", i=i, texto="Parei. O que você já leu está guardado."); return
                if q:                                          # repetir esta, ir para outra, ou só ouvir a frase de novo
                    i = j if isinstance(j, int) and 0 <= j < n else i; fala_ = q != "sem-fala"; sons[i] = None if q == "repetir" else sons[i]; continue
                e(fase="conferindo", i=i); porque = self._amostra_ruim(r, textos[i], [s for k, s in enumerate(sons) if s is not None and k != i])
                if porque:
                    e(fase="de-novo", i=i, texto=porque); falar(porque); fala_ = "palavras" in porque; continue
                sons[i] = r; e(fase="captei", i=i); falar(self.CAPTEI[i % len(self.CAPTEI)]); i = n if pedidas and i == pedidas[-1] else next((k for k in range(i + 1, n) if sons[k] is None), n); fala_ = True
        except OSError as x:
            print("cadastro:", x, file=sys.stderr); e(fase="erro", texto="Não consegui ligar o microfone. Veja se ele está ligado e liberado para o Rasante."); dizer and self.boca.dizer("Não consegui ligar o microfone. Veja se ele está ligado e liberado para o Rasante.", "painel")
        finally:
            self.gravando_voz = False
            if mic:
                mic.encerrar()

    em_chegada = opcoes = ouvindo_opcoes = False
    nomes_opcoes = ()

    def _pelo_som(self):
        """Qual das opções da tela o som é, com certeza: «Claude» sai escrito «Cloud». O palpite fraco não serve: «Gemini» lembrava «Sim», e «sim» escolhe (medido em 17/12/2026)."""
        from .ouvidos import Fala
        if not self.nomes_opcoes:
            return {}
        try:
            return {"parece": Fala.comando([*self.nomes_opcoes, "Sim", "Não", "Voltar", "Repetir", "Agora não"])[0] or ""}
        except Exception as x:                                 # a dica é um bônus: sem ela, vale o texto
            print("som:", type(x).__name__, x, file=sys.stderr); return {}
    corrida, cartao_fluxo = None, ""

    # ── fluxos ──
    def _rodar_fluxo(self, m):
        """Um por vez. Conta cada etapa ao painel e, no fim, o resultado."""
        f = m.get("fluxo") or {}; conta = lambda **k: self.canal.enviar("fluxo", id=str(f.get("id") or ""), corrida=m.get("corrida"), **k)
        if self.corrida:
            conta(fim="ocupado", texto="Já estou fazendo outro fluxo. Espere ele acabar."); return
        c = self.corrida = fluxos.Corrida(self, f, str(m.get("quem") or "")); self.ultima = time.time()
        try:
            fim, texto = c.rodar(lambda no, estado, texto, ms: conta(no=no, estado=estado, texto=texto, ms=ms))
        except Exception as x:                                 # o fluxo quebra, o motor não
            traceback.print_exc(file=sys.stderr); fim, texto = "falhou", f"algo deu errado ({type(x).__name__})"
        self.corrida = None; nome = travas.nome(f.get("nome") or "fluxo", 60); conta(fim=fim, texto=str(texto)[:6000], abriu=c.abriu, mostrou=bool(c.mostrou))
        if c.abriu and self.aberto.is_set():
            self._estado("pronto" if fim == "feito" else "ouvindo", "")
            if fim == "falhou":
                self._responder(f"O fluxo «{nome}» parou: {texto}.")
            elif fim == "feito":
                self._dizer(f"Terminei o fluxo {nome}.")

    def _passo_do_fluxo(self, texto, aberto):
        if aberto:
            self._estado("agindo", texto)
        self.ultima = time.time()


    def _ouvir_opcoes(self):
        """Com opções na tela da chegada, o que ela diz vira texto, e a tela vê qual opção é. Nada disso é pedido nem vai para a IA."""
        from . import microfone
        from .medidor import Medidor
        from .ouvidos import Corte, Fala
        from .vozes import Gente
        if self.ouvindo_opcoes:
            return
        self.ouvindo_opcoes = True; mic = por_cima = None
        try:
            while self.opcoes and not self.sair.is_set() and not self.aberto.is_set():
                if getattr(self, "gravando_voz", False):       # a coleta está com o microfone
                    if mic:
                        mic.encerrar(); mic = None
                    time.sleep(.1); continue
                if mic is None:
                    mic = self._mic(); mic.iniciar(); corte, medidor = Corte(450, Gente()), Medidor()
                b = mic.ler()
                if b is None or not len(b):
                    continue
                if self.boca.falando() and not getattr(mic, "limpo", False):      # não se ouve a si mesmo; mas, conhecendo a voz dela, ela pode falar por cima
                    d = self._quem(); por_cima = por_cima or d and fala.PorCima(d.nota, Gente(), self.boca.calar); corte = Corte(450, Gente()) if corte.n else corte
                    if por_cima and (dito := por_cima(b)) is not None:
                        [corte.alimentar(dito[i:i + 320]) for i in range(0, len(dito) - 319, 320)]
                    continue
                for v in medidor.medir(b):
                    self.canal.enviar("nivel", **v)
                r = corte.alimentar(b)
                if corte.n >= 10 and self.boca.falando():      # sem eco no microfone, quem falou foi ela
                    self.boca.calar()
                if r is not None and not isinstance(r, str) and not ((q := self._quem()) and q.outra(r)) and (dito := Fala.escrever(r)):
                    self.canal.enviar("dito", texto=dito, **self._pelo_som())
        except OSError as x:
            print("opções:", x, file=sys.stderr); self.canal.enviar("dito", texto="", sem_microfone=True)
        finally:
            self.ouvindo_opcoes = False
            if mic:
                mic.encerrar()

    def _amostra_ruim(self, som, texto, outras):
        """None: serve. Senão, o que dizer a ela: curta, baixa, outras palavras, ou outra pessoa."""
        import numpy as np
        from .ouvidos import Fala
        from .vozes import aparar
        x = aparar(som); pal = lambda t: set(re.findall(r"[a-z]{3,}", travas.liso(t)))
        if len(x) < 1.2 * 16000:
            return "Ouvi pouco. Leia a frase inteira, sem pressa."
        if 20 * np.log10(max(float(np.sqrt(np.mean(x * x))), 1e-6)) < -48:
            return "Sua voz chegou baixinha. Chegue mais perto do microfone."
        if len(pal(Fala.escrever(som)) & pal(texto)) < .4 * len(pal(texto)):
            return "Ouvi outras palavras. Escute a frase e repita."
        if outras:
            d = self._dono(); v = [d.assinatura(aparar(o)) for o in outras]; s = sum(v); s = s / np.linalg.norm(s)
            if float(d.assinatura(x) @ s) < .33:
                return "Parece outra voz. Leia você, sem ninguém falando por perto."
        return None

    def _destoa(self, sons):
        """Qual leitura é a menos parecida com as outras, se só uma destoa."""
        import numpy as np
        from .vozes import aparar
        d = self._dono(); v = [d.assinatura(aparar(x)) for x in sons]; s = sum(v); notas = [float(x @ ((s - x) / np.linalg.norm(s - x))) for x in v]; return int(np.argmin(notas)) if len(sons) > 2 else None

    # ── fechado, escuta só o próprio nome ──
    def _calar(self):
        c, self.chamado = self.chamado, None
        if c:
            c.parar()

    def _escutar_nome(self):
        """Liga a escuta do «Rasante, ativar» se a pessoa quer, o modelo já está de pé e ela está por perto."""
        from . import chamado, microfone, ouvidos, vozes
        c = self.chamado
        if not self.cfg.get("chamar") or self.em_chegada or getattr(self, "gravando_voz", False) or ouvidos.Fala._m is None or c and not c.acabou.is_set() or time.time() - self._tentou < 2 or chamado.largado_ha() > 30 and c is not None:
            return
        self._tentou = time.time()
        try:
            qual = self.cfg.get("microfone") or microfone.padrao()
            if FONE.search(qual):
                self._diz_escuta(False, "o microfone é de um fone sem fio"); self._tentou += 30; return
            mic = self._mic(); c = chamado.Chamado(mic, self._chamaram, vozes.Gente, self._quem(), lambda: convivio.ditando() or self.boca.falando() and not getattr(mic, "limpo", False), ao_barrar=self._barrou); c.iniciar(); self.chamado = c; self._diz_escuta(True)
        except OSError as x:
            print("escuta:", x, file=sys.stderr); self._diz_escuta(False, "o microfone não abriu"); self._tentou += 30

    def _diz_escuta(self, ligada, porque=""):
        if (ligada, porque) != getattr(self, "_dita", None):
            self._dita = ligada, porque; self.canal.enviar("escuta", ligada=ligada, porque=porque)

    def _chamaram(self, pedido):
        self.boca.calar(); self.junto = self._certo(pedido) if pedido else pedido; self.canal.enviar("abrir"); self.dono and self.dono.gravar()      # o chamado ensinou a voz dela neste microfone: fica guardado já

    def _juntar(self):
        """O que vale agora: o que ela escreveu no painel, por cima do que ela ensinou falando, por cima do que se aprendeu com o uso."""
        fora, limpo, meus, vistos, ditos = self.cfg.get("fora"), lambda n: " ".join(re.findall(r"[a-z0-9]+", travas.liso(n))), {}, {}, {}
        for l in str(self.cfg.get("sites") or "").splitlines()[:60]:      # um por linha: «admin = https://...»
            nome, _, url = l.partition("=")
            if nome.strip() and (d := reflexos.dominio(url.strip())) and (url.strip().startswith("https://") or CASA.match(d[0])):      # sem cadeado, só dentro de casa
                meus[" ".join(reflexos.liso(nome).split())] = url.strip()
        for x in self.saber.vale("sites", fora):
            for n in (x.get("nome"), *(x.get("outros") or ())):
                if n and reflexos.dominio(x.get("url")):
                    (ditos if x.get("de") == "voz" else vistos)[limpo(n)] = x["url"]
        reflexos.meus_sites(vistos, meus, ditos)
        r = {limpo(x["nome"]): " e ".join(p if x.get("de") == "voz" else f"abre {p}" for p in ps) for x in self.saber.vale("rotinas", fora) if x.get("nome") and (ps := [p for p in x.get("passos") or () if aprender.passo_bom(p)])}
        self.rotinas = {**r, **reflexos.rotinas_de(self.cfg.get("rotinas"))}

    def _recados(self):
        """O que ela quer que ele lembre sempre: o que escreveu e o que ensinou falando."""
        return "\n".join(x for x in (str(self.cfg.get("instrucoes") or "").strip(), *(f"- {x['texto']}" for x in self.saber.vale("recados", self.cfg.get("fora")) if x.get("texto"))) if x)[:4000]

    def _so_abre(self, fala):
        """Os nomes do que esta fala abre, se ela só abre site ou programa conhecido; senão, None."""
        a, resto = reflexos.ler(fala, self.programas, False)
        return [x["nome"].title() for x in a] if a and not resto and all(x.get("abrir") in reflexos.SITES.values() or str(x.get("abrir", "")).endswith((".lnk", ".exe", ".app", ".desktop")) for x in a) else None

    OLHA = 600                                                # segundos entre uma espiada no relógio e outra

    def _aprender(self, ja=False):
        """Olha o uso e refaz o que se aprende com ele. De seis em seis horas, ou quando o painel pede."""
        if not self.saber.arquivo or not ja and time.time() - self.saber.d["quando"] < 6 * 3600 or not self._olhando.acquire(blocking=False):
            return
        try:
            self.programas.pronto.wait(20); s = self.saber; s.enterrar(self.cfg.get("fora")); dia = lambda n: time.strftime("%Y-%m-%d", time.localtime(time.time() - n * 86400))
            vis = [v for h in aprender.historicos() for v in aprender.visitas(h)]
            s.olhar(vis, reflexos.DE_FABRICA, [self.diario.do_dia(dia(n)) for n in range(14)] if self.diario.pasta else (), self._so_abre, [[p.removeprefix("abre ") for p in r.split(" e ")] for r in self.rotinas.values()], lambda n: self.programas.achar(n) is not None)
            if not self.cfg.get("aprender"):                   # desligou enquanto ele olhava
                s.apagar_uso()
            self._juntar(); self.canal.enviar("aprendido")
        except Exception as x:                                 # aprender é bônus: nunca derruba o motor
            print("aprender:", type(x).__name__, x, file=sys.stderr)
        finally:
            self._olhando.release()

    # ── quem pensa ──
    def _provedor(self, r):
        """Um provedor contou como está. O limite mais novo fica guardado; quando ele não diz o limite (o Claude às vezes recusa a consulta), vai o último visto, com a hora em que foi."""
        if r.get("modelos"):
            self.fichas = {**self.fichas, r["id"]: r["modelos"]}
        if r.get("janelas"):
            self._viu(r["id"], r["janelas"])
        elif r.get("estado") == "pronto" and (j := self._ainda_vale(r["id"])):
            r = {**r, "janelas": j, "visto": self.vistos[r["id"]]["em"]}
        self.canal.enviar("provedor", **r)

    def _limite(self, qual, janelas):
        """Chega junto com cada resposta da IA: é o limite de agora, sem perguntar nada a ninguém."""
        if janelas and janelas != self.limites.get(qual):
            self._viu(qual, janelas); self.canal.enviar("limite", id=qual, janelas=janelas)

    def _viu(self, qual, janelas):
        self.limites[qual] = janelas; self.vistos = {**self.vistos, qual: {"em": int(time.time()), "janelas": janelas}}
        if p := self.cfg.get("pasta"):
            _gravar(Path(p) / "limites.json", self.vistos)

    def _ainda_vale(self, qual):
        """As janelas do último limite visto que ainda não renovaram: depois da hora de renovar, o número velho mente."""
        try:
            v = self.vistos[qual]; return [j for j in v["janelas"] if {"nome", "usado", "renova"} <= j.keys() and (j["renova"] > time.time() or not j["renova"] and time.time() - v["em"] < 3600)]
        except (KeyError, TypeError, AttributeError):
            return []

    def _fila(self):
        """Quem ela escolheu e, se ela deixou, os reservas: os outros que ela já provou e funcionaram, na ordem dela."""
        p = str(self.cfg.get("provedor") or "claude"); return [p, *(r for r in (self.cfg.get("reservas") or []) if r != p and provedores.um(self.cfg, r))] if self.cfg.get("trocar", True) else [p]

    def _trocou(self, de, para):
        self.canal.enviar("trocou", de=de, para=para); self._recadinho(f"{self._acabou(de)}. Continuei com o {self._nome(para)}")

    def _nome(self, i):
        return (provedores.um(self.cfg, i) or {}).get("nome", i)

    def _acabou(self, de):
        """«O limite do Claude acabou, volta às 15h30»."""
        volta = max((j["renova"] for j in self.limites.get(de, []) if j["usado"] >= 99), default=0)
        return f"O limite do {self._nome(de)} acabou" + (time.strftime(", volta às %Hh%M" if volta - time.time() < 72000 else ", volta em %d/%m", time.localtime(volta)) if volta > time.time() else "")

    def _ensinou(self, t):
        """Ela ensinou alguma coisa em vez de pedir? Guarda, conta o que guardou e devolve True."""
        if par := vocabulario.ensinou(t):                      # «quando eu falo ideia, é IDE»: daqui para a frente já sai certo, e o pedido de agora há pouco se refaz com a palavra certa
            self.saber.palavra(*par); self.diario.disse(t); self.diario.fez("aprendi uma palavra"); self.diario.marcar(fim="feito"); self.diario.fechar(); self.canal.enviar("aprendido"); self._avisar_fala(f"Anotei: {par[1]}.")
            velho, quando = self.antes_dela
            if time.time() - quando < 60 and re.search(rf"(?<!\w){re.escape(par[0])}(?!\w)", velho, re.I):
                self.digitadas.put(re.sub(rf"(?<!\w){re.escape(par[0])}(?!\w)", lambda m: par[1], velho, flags=re.I))
            return True
        a = aprender.ensinou(t)
        if not a:
            return False
        s, q, n = self.saber, a["que"], travas.nome(a.get("nome", ""), 40)
        if q in ("nota", "esquecer_nota"):                    # vale só num programa ou site: fica nos ajustes, onde o painel mostra e muda
            lugar = travas.nome(a["lugar"], 40); novo, tirou = aprender.sem_nota(self.cfg.get("notas"), lugar) if q == "esquecer_nota" else (aprender.com_nota(self.cfg.get("notas"), lugar, a["texto"]), 1)
            if tirou:
                self.cfg["notas"] = novo; self.canal.enviar("ajuste", cfg={"notas": novo})
            diz = f"Guardei, só para {lugar}: «{travas.nome(a['texto'], 120)}»." if q == "nota" else f"Esqueci a nota de {lugar}." if tirou else f"Não achei nota para {lugar}."
        elif q == "recado":
            s.recado(a["texto"]); diz = f"Guardei: «{travas.nome(a['texto'], 120)}»."
        elif q in ("rotina", "isso"):
            p = a["passos"] if q == "rotina" else [f"abre {x}" for x in self.abriu[-8:]]
            fora = [x for x in p if not aprender.passo_bom(x)]; diz = "Ainda não abri nada desta vez. Peça as coisas e depois diga «salva isso como rotina»." if not p else f"Rotina «{n}» pronta. É só dizer o nome." + (f" Ficou sem «{travas.nome(fora[0], 60)}»: rotina só abre e mostra." if fora else "") if s.rotina(a["nome"], p) else "Rotina só abre e mostra. Enviar, pagar, publicar e apagar ficam de fora."
        elif q == "site":
            d = reflexos.dominio(u if "://" in u else "https://" + u) if (u := str(getattr(self.tela, "url_da_frente", str)() or "").strip()) else None
            if d:
                s.site(a["nome"], "https://" + re.sub(r"^https?://", "", u).split("?")[0].split("#")[0])
            diz = f"Pronto. Diga «abre {n}» quando quiser voltar aqui." if d else "Não consegui ler o endereço desta página."
        else:
            diz = f"Esqueci a rotina «{n}»." if s.esquecer(a["nome"]) else f"Não achei a rotina «{n}». Se foi você que escreveu, tire no painel."
        self._juntar(); self.diario.disse(t); self.diario.fez("aprendi"); self.diario.marcar(fim="feito"); self.diario.fechar(); self.canal.enviar("aprendido"); self._avisar_fala(diz); return True

    def _avisar_fala(self, texto):
        self._estado("pronto", ""); self.estado = "pronto", time.time() + len(texto) / 14; self._responder(texto)

    # ── respostas faladas ──
    def _dizer(self, texto, sempre=True):
        """Fala, se ela ligou as respostas faladas. `sempre=False`: aviso miúdo, só para quem usa sem olhar para a tela."""
        if texto and self.cfg.get("falar") and (sempre or self.cfg.get("acessivel")):
            if self._no_meio():
                self.guardado = texto; return
            self.boca.dizer(texto)
            fora = self._pedido_de_fora()                      # falou com ela: a resposta não precisa começar com o nome. Com pedido de outro programa, só se ele mandou falar com ela: senão a sala entrava
            if not fora or travas.manda_falar_com_ela(fora.texto):
                self._ate = time.time() + len(texto) / 14 + self.RESPONDE

    guardado = ""                                             # o que ele ia dizer em voz alta com ela no meio da frase: sai quando ela acabar
    _no_meio = lambda self: bool(getattr(getattr(self, "ouvido", None), "no_meio", bool)())

    def _responder(self, texto, **k):
        self.canal.enviar("responder", texto=texto, **k); self._dizer(texto)

    def _recadinho(self, texto, **k):
        self.canal.enviar("recado", texto=texto, **k); self._dizer(texto, False)

    antes_dela = "", 0.0
    PERGUNTA = re.compile(r"\?|^\W*(?:rasante\W+|me )*(?:qual|quais|quanto|quanta|quantos|quantas|quando|onde|quem|o que|que|como|por que|porque|tem|ha|cade|fala|diz|diga|conta|explica|resum|le|leia|verific|ve se|veja se|confer|descobr|acha|procura|ta|esta|sera|e verdade)\w*\b")

    def _fala_tudo(self):
        return bool(self.cfg.get("acessivel") or self.cfg.get("falar_tudo"))

    def _contar_falando(self, diz):
        """O fim de um pedido, em voz alta. Só o essencial (Castro, 18/12/2026: «ele somente faz»): fez o que ela mandou, não diz nada, porque ela está vendo; ela PERGUNTOU algo, uma frase. Quem usa sem olhar a tela, ou escolheu «contar tudo», ouve como antes."""
        c, f, self.dito_no_cartao, self.feitos = self.dito_no_cartao, self.feitos, "", []
        if not self._fala_tudo():
            if (c or diz) and (not f or c or self.PERGUNTA.search(travas.liso(self.fala_dela))):
                self._dizer(fala.curta(diz or c))
            return
        if c and not diz:
            p = fala.frases(fala.dizivel(c, False)); diz = c if self.cfg.get("acessivel") or len(c) < 600 else " ".join(p[:2]) + " O resto está escrito na tela."
        if not diz:
            diz = fala.do_feito(f, self.vez_fala, bool(self.cfg.get("acessivel"))); self.vez_fala += bool(diz)
        self._dizer(diz)

    def _fazer_o_junto(self):
        """O pedido que veio na mesma frase do «Rasante, ativar». Sem a voz cadastrada, não se sabe de quem veio: só vale o que abre site ou programa conhecido."""
        j, self.junto = self.junto, ""; acoes, resto = reflexos.ler(j, self.programas, False)
        if self._dono().perfil is not None or acoes and not resto and all("abrir" in a for a in acoes):
            self.digitadas.put(j)
        else:
            self.canal.enviar("recado", texto="Agora pode pedir")

    def _site(self, url, fala):
        """None = pode ir sem perguntar; texto = a pergunta."""
        d = reflexos.dominio(url)
        return None if d and (url in reflexos.SITES.values() or reflexos.site_livre(url, fala) or self._daqui(url)) else f"Isso abre o site «{d[0] if d else travas.nome(url)}». Posso?"

    def _daqui(self, url):
        """É a página que já está na frente dela, só em outra folha, busca ou filtro? Vai sem perguntar, na mesma aba."""
        return bool(reflexos.dominio(url) and self.tela and reflexos.so_mostra(url, self.tela.url_da_frente()))

    def _abrir(self, o_que, fala, pode=False):
        """None = abriu; «?…» = a pergunta a fazer antes; outro texto = por que não. `pode`: ela já disse que sim."""
        if o_que.startswith(("http://", "https://")):
            if not reflexos.dominio(o_que):
                return "não abri: esse endereço tenta se passar por outro"
            if not pode and not (self.voo and self.voo.livre and not getattr(self.voo, "de_outro", False)) and (p := self._site(o_que, fala)):
                if self.tela and self.tela.site_da_frente() == reflexos.dominio(o_que)[0]:      # outro canto do site em que ela já está: nem pergunta, nem abre às cegas
                    return "não abri por endereço: neste site, vá pelos links e menus da página («entrar» com o nome do link)"
                return "?" + p
            if not self._ja_aberto(o_que, fala) and not (o_que not in reflexos.SITES.values() and not abertos.quer_novo(fala) and self._daqui(o_que) and self.tela.navegar_aqui(o_que)):      # no mesmo site, na mesma aba: procurar em dez páginas não deixa dez abas
                self._na_frente(o_que); self._aprender_titulo(reflexos.site_de(o_que)[0] if o_que in reflexos.SITES.values() else "")
            if o_que in reflexos.SITES.values():
                self._abri(reflexos.site_de(o_que)[0])
            return None
        if not (o_que.endswith((".lnk", ".exe", ".app", ".desktop")) and o_que in self.programas.nomes.values() or o_que == "ms-settings:"):
            p = self.programas.achar(o_que)
            if not p:
                return f"não achei um programa chamado «{o_que[:40]}» no menu Iniciar"
            o_que = p[1]
        if not self._ja_aberto(o_que, fala):
            self._na_frente(o_que)
        self._abri(next((k for k, v in self.programas.nomes.items() if v == o_que), "")); return None

    def _abri(self, nome):
        """O que se abriu desde que ela chamou: «salva isso como rotina obra» usa."""
        if nome:
            self.abriu = [x for x in self.abriu if x != nome] + [nome]

    def _ja_aberto(self, o_que, fala):
        """Vai para a janela ou a aba que já existe, em vez de abrir outra. Ela disse «nova» ou «outra»? Então abre outra."""
        t = self.tela
        if not t or abertos.quer_novo(fala):
            return False
        try:
            if o_que.startswith("http"):
                nome, busca = reflexos.site_de(o_que); return bool(nome) and t.ir_para_site(nome, self.habitos.titulos.get(nome, ()), o_que if busca else "", reflexos.dominio(reflexos.SITES.get(nome, o_que))[0])
            if abertos.ESCREVE.search(travas.liso(fala)):      # «abre o bloco de notas e escreve…» é num papel em branco, não no que ela deixou aberto
                return False
            return t.ir_para_programa(o_que, next((k for k, v in self.programas.nomes.items() if v == o_que), ""), self.programas.atalho(o_que))
        except OSError:                                        # o Windows não deixou trazer aquela janela: abre do jeito comum
            return False

    def _aprender_titulo(self, site):
        """Como a aba desse site se chama: da próxima vez é só ir até ela."""
        def ver():
            if self.sair.wait(4) or not self.tela:
                return
            t = abertos.limpo(self.tela.titulo_do_meu())       # o título da aba que ELE abriu, não da que estiver na frente
            if t and not SEM_TITULO.search(t):
                self.habitos.titulo(site, t)
        if site:
            threading.Thread(target=ver, daemon=True).start()

    def _na_frente(self, o_que):
        if self.tela:
            self.tela.abrir_na_frente(lambda: reflexos.abrir(o_que), site=o_que.startswith("http"))
        else:
            reflexos.abrir(o_que)

    # ── imagem e vídeo, pagos em Penas ──
    def _conta(self):
        s = (self.cfg.get("chaves") or {}).get("rasante")
        return penas.Conta(lambda: s, self.cfg.get("servidor") or penas.SERVIDOR) if s else None

    def _apagar_jogos(self):
        """As estratégias guardam o nome dos sites em que ela joga: saem junto com o resto."""
        self.jogador.esquecer() if self.jogador else self.jogos_em and Path(self.jogos_em).unlink(missing_ok=True)

    jogador, jogos_em = None, ""                             # `jogos_em`: onde ficam as estratégias aprendidas, só neste computador

    def _jogar(self, a):
        """«Joga esse jogo para mim»: a IA estuda, escreve a estratégia, e este computador joga em milésimos (`partida.py`)."""
        from . import olho_windows, partida
        t, v = self.tela, self.voo; x, y = t._ponto(a["x"], a["y"]); area = [x, y, round(a["l"] / t.k), round(a["a"] / t.k)]; area[2], area[3] = min(area[2], t.area[2] - x), min(area[3], t.area[3] - y)
        if min(area[2:]) < 120:
            return "essa área é pequena demais para ser o campo do jogo: mande X Y LARGURA ALTURA do campo inteiro", False
        if self.jogador is None:
            self.jogador = partida.Jogador(lambda sistema: provedores.escritor(self.cfg, self._fila()[0], sistema, self.uso.contar, self._limite), olho_windows.Olho, None, guardar=self.jogos_em)

        def checar():
            """Mandou parar, pegou o mouse, abriu a nossa caixa, ou o Rasante foi fechado (no painel, ou porque a camada caiu)?"""
            if v.parar():
                raise voo_.Encerrado("fechado")
            if self.digitando:
                raise voo_.Pausa("abriu a caixa para digitar")
            t._checar()
        j = self.jogador; j.Maos = lambda ar, ex, ey: olho_windows.Maos(ar, ex, ey, t.ponteiro, olho_windows.da_frente, t.tocamos); j.avisar, j.checar, j.janela, j.frente = lambda s: self.canal.enviar("tarefa", texto=s), checar, t.janela, olho_windows.u32.GetForegroundWindow; j.lugar = lambda: getattr(t, "site_da_frente", lambda: "")() or t.janela().split(" - ")[-1]; j.largar = lambda: valendo() or bool(v._ouvir() or v.novas)

        def valendo():
            """A página virou cassino com a partida andando? O título e o site se olham umas quatro vezes por segundo; o texto, a cada partida."""
            if travas.a_dinheiro(t.janela()):
                raise _NaoJogo(voo_.A_DINHEIRO)

        def aperta(nome, x, y):
            """O mesmo cuidado de qualquer clique: o nome do botão quem diz é a IA, que leu a página. «Comprar vidas», «Enviar» e «Jogar com dinheiro real» não são começar uma partida."""
            r = getattr(t, "rotulo", lambda x, y: {"texto": ""})(x, y); ali = "" if r.get("conteudo") or len(r["texto"]) > 60 else r["texto"]
            if ruim := next((n for n in (nome, ali) if n and (travas.tipo(n) or travas.conferir_clique(n, "") or travas.a_dinheiro(n))), ""):
                raise _NaoJogo(f"não comecei: «{travas.nome(ruim)}» não é um botão de começar partida. Olhe a tela e diga o botão certo, ou conte a ela o que falta")
            t.clicar(x, y); return True

        def comecar(q):
            """Aperta o que começa a partida, com a estratégia já pronta. Falso = não achou."""
            f = travas.liso(q)
            if r := a.get("dinheiro", lambda: "")():
                raise _NaoJogo(r if isinstance(r, str) else voo_.A_DINHEIRO)
            if f == "ja":
                return True
            if "tecla" in f or f in ("space", "espaco", "enter", "barra de espaco"):
                n = next((v for k, v in (("espaco", "space"), ("space", "space"), ("enter", "enter"), ("cima", "up"), ("up", "up")) if k in f), f.split()[-1]); m = j.Maos(area, 1, 1); checar()
                if travas.conferir_tecla(n, t.janela(), getattr(t, "botao_em_foco", lambda: "")() or "", ""):      # Enter com o «Comprar» em foco é comprar
                    raise _NaoJogo("não comecei: com o que está em foco nesta página, essa tecla faria outra coisa. Olhe a tela e clique antes no campo do jogo")
                m.fazer(("tecla", n), 0.0); return n in olho_windows.VK
            if f.startswith("cliq"):
                return aperta("", round(a["x"] + a["l"] / 2), round(a["y"] + a["a"] / 2))
            t.reler(0.0); alvo = t.visivel(q)
            if not alvo:
                return False
            x, y = round(alvo[1] + alvo[3] / 2), round(alvo[2] + alvo[4] / 2)
            if not (a["x"] - .35 * a["l"] <= x <= a["x"] + 1.35 * a["l"] and a["y"] - .35 * a["a"] <= y <= a["y"] + 1.35 * a["a"]):      # o «Jogar» do menu, ou de outro jogo da página
                return False
            return aperta(alvo[0], x, y)
        j.comecar = comecar
        try:
            return j.jogar(area, a.get("texto", ""), a.get("inicio", "ja"), a.get("turno", False))
        except _NaoJogo as e:
            return str(e), False
        except RuntimeError as e:
            return f"não consegui montar a estratégia: {e}", False

    def _criar(self, tipo, texto, formato="16:9"):
        """Quem faz é o servidor (a chave da OpenRouter é nossa); aqui se pede, se mostra na tela e se guarda em Imagens\\Rasante. O vídeo leva minutos: corre por trás, e o voo segue livre."""
        e, conta = self.canal.enviar, self._conta()
        if not conta:
            e("recado", texto="Ligue a sua conta do Rasante para criar imagens"); return "não criei: este computador ainda não está ligado a uma conta do Rasante, e quem paga imagem e vídeo é a conta, em Penas. Diga isso a ela em uma frase", False
        e("criar", estado="comecou", arte=tipo, formato=formato, texto=texto[:120])
        if tipo == "video":
            threading.Thread(target=self._fazer_obra, args=(conta, tipo, texto, formato, self.sair.is_set), daemon=True).start()
            return "o vídeo começou a ser feito e aparece na tela quando ficar pronto, em uns dois minutos: diga isso a ela e siga", True
        return self._fazer_obra(conta, tipo, texto, formato, self.cancelar.is_set)

    def _fazer_obra(self, conta, tipo, texto, formato, largar):
        e = self.canal.enviar
        try:
            b, mime, n, saldo = conta.criar(tipo, texto, formato, largar, **({"motor": m} if (m := penas.motor_pedido(getattr(getattr(self, "voo", None), "pedido", ""))) else {}))
        except penas.SemPenas as x:
            e("criar", estado="falhou", texto=str(x)); return f"não criei: {x}", False
        except InterruptedError:
            e("criar", estado="falhou", texto=""); return "parei de criar, como ela mandou", False
        except OSError as x:
            e("criar", estado="falhou", texto="A imagem não saiu"); return f"não criei: {x}", False
        arq = None
        try:
            pasta = Path(self.cfg.get("obras") or Path(os.environ.get("USERPROFILE") or Path.home()) / "Pictures" / "Rasante"); pasta.mkdir(parents=True, exist_ok=True); arq = pasta / penas.nome_do_arquivo(texto, mime); arq.write_bytes(b)
        except OSError:                                        # disco cheio ou pasta trancada: a obra ainda aparece na tela
            arq = None
        e("criar", estado="pronta", arte=tipo, src=f"data:{mime};base64,{base64.b64encode(b).decode()}", arquivo=str(arq or ""), penas=n, saldo=saldo, por=getattr(conta, "por", ""), texto=texto[:120])
        return f"criei {'o vídeo' if tipo == 'video' else 'a imagem'} e ela já está na tela: {penas.custo(n, saldo, getattr(conta, 'por', ''))}" + ("; está salva em Imagens, pasta Rasante" if arq else ""), True

    # ── o que o voo conta ──
    def _avisar(self, q, d):
        if q in ("ignorou", "ignorou_fala"):
            self._foi_com_outro()
        elif q in ("diz", "pergunta", "pergunta_aberta", "rascunho") and not self._pedido_de_fora():      # acabou um pedido dela: o próximo pode vir sem o nome
            self.alheias, self._ate = 0, max(self._ate, time.time() + self.RESPONDE)
        self._contar(q, d); self._do_mcp(q, d)
        if self.diario.aberto and "fim" in self.diario.aberto and "onde" not in self.diario.aberto:      # o nome do lugar custa uma olhada na janela: só depois de ela já ter a resposta
            self.diario.marcar(onde=self._lugar())

    def _contar(self, q, d):
        e = self.canal.enviar; self._anotar(q, d)
        if q == "ordem":
            self.corrida and self.corrida.ouviu(q, d); return
        if c := self.corrida:
            if q == "escrever" and d["fim"]:
                self.cartao_fluxo = d["texto"]
            c = c.dentro or c; c.ouviu(q, d)
            if q == "diz" and not d:                           # o fim de uma etapa não é o fim do fluxo: nada de «qual é o próximo passo?»
                self.feitos, self.dito_no_cartao = [], ""; return
        if q == "diario":
            e("diario"); return
        if q == "ajuste":                                      # «liga a sua voz», «só escreve», «modo privado»: vale já, e a casca guarda
            self.cfg.update(d); e("ajuste", cfg=d)
            if "privado" in d:
                self.tela and setattr(self.tela, "privado", bool(d["privado"])); self._modos(); self._responder("Modo privado: a IA só vê a janela da frente, e o resto da tela vai preto." if d["privado"] else "Saí do modo privado: a IA volta a ver a tela inteira."); return
            self._responder("Pronto: agora eu respondo falando." if d.get("falar") else "Certo: daqui para a frente eu só escrevo."); return
        if q == "modos":                                       # «modo professor», «sai do modo professor»: vale até fechar
            self._modos(); self._responder("Modo professor: eu mostro onde fazer, e quem faz é você. Para eu voltar a fazer, diga «sai do modo professor»." if d.get("professor") else "Pronto: voltei a fazer por você."); return
        if q == "painel":                                      # «abre o seu painel», «abre as Penas»
            e("configurar", onde=d); return
        if q == "escrever":                                    # o cartão se enche enquanto a IA escreve
            self.dito_no_cartao = d["texto"] if d["fim"] else self.dito_no_cartao; e("escrever", texto=d["texto"], fim=d["fim"]); return
        if q == "tempo":                                       # da última palavra dela à primeira coisa feita
            self.tempos.append(d); e("tempo", ms=d); return
        if q in ESTADOS:
            self._estado(ESTADOS[q], "Você está no controle" if q == "pausado" else "")
        if q in ("pergunta", "pergunta_aberta"):
            if q == "pergunta_aberta":                         # a resposta dela é falada: volta a ouvir, com a pergunta na tela
                self._estado("ouvindo", "")
            e("perguntar" if q == "pergunta" else "responder", texto=d, segundos=60); self._dizer((d if len(d) <= 90 else (fala.curta(d, 70) or d[:70]) + (" Posso?" if d.rstrip().endswith("Posso?") else "")) if not self._fala_tudo() else d if q == "pergunta_aberta" or "Diga «pode»" in d else d + " Diga «pode», ou «não».")
        elif q == "diz":
            self._estado("pronto", ""); self.estado = "pronto", time.time() + len(d or "") / 14      # dá tempo de ler a resposta
            if d:
                e("responder", texto=d)
            self._contar_falando(d)
        elif q == "tarefa":
            self._estado("agindo", d)
        elif q == "anotar":
            self.desenhou = True; e("anotar", **{k: d[k] for k in ("forma", "x", "y", "l", "a", "texto") if k in d})
        elif q in ("limpar", "cancelou"):
            e("limpar", **({"so": "desenhos"} if d == "desenhos" else {}))
        elif q == "ia_caiu":
            print("IA:", d, file=sys.stderr); self._estado("pronto", ""); self._responder(self._acabou(getattr(self.cerebro, "provedor", "claude")) + ". Escolha outra IA no painel, em Inteligência." if provedores.conexoes.ACABOU.search(str(d)) or getattr(getattr(self.cerebro, "c", None), "cheio", False) else "A IA não respondeu. Pode repetir?")
        elif q in ("sem_tela", "tropecou"):
            self._estado("pronto", ""); self._responder(self.protegida if q == "sem_tela" else "Me atrapalhei aqui. Pode pedir de novo?")
        elif q == "parou":
            self._responder("Parei." if not d else f"Parei: {d}.")

    def _anotar(self, q, d):
        """O que entra no diário."""
        if q == "agiu":
            self.diario.fez(d); self.feitos = [*self.feitos, str(d)][-40:]
        elif q in ("pergunta", "pergunta_aberta"):
            self.diario.fez("perguntei antes de fazer" if q == "pergunta" else "fiz uma pergunta")
        elif q == "tempo":
            self.diario.marcar(ms=d)
        elif q == "decidiu":
            self.diario.marcar(quem="IA", ia=getattr(getattr(self.cerebro, "c", None), "quem", ""), prov=getattr(self.cerebro, "provedor", ""))
        elif q == "pausado":
            self.diario.fez("você pegou o controle")
        elif q in (FIM := {"diz": "feito", "cancelou": "você mandou parar", "ignorou": "não era comigo", "ia_caiu": "a IA não respondeu", "sem_tela": "janela protegida", "tropecou": "me atrapalhei", "parou": "parei"}):
            self.diario.marcar(fim=FIM[q])

    def _lugar(self):
        """Onde o pedido aconteceu, só o nome: o site, ou o programa. É o que dá título às atividades da agenda."""
        a = self.diario.aberto
        if not a or not self.tela:
            return ""
        if a["fez"] and a["fez"][-1].startswith("abri") and self.abriu:      # acabou de abrir: a janela nem apareceu ainda
            n = self.abriu[-1]; return aprender.BONITO.get(n, n.title())
        try:
            if s := getattr(self.tela, "site_da_frente", lambda: None)():
                casa = re.sub(r":\d+$", "", s); nomes = {reflexos.dominio(x["url"])[0]: x["nome"] for x in self.saber.d["sites"] if x.get("url") and reflexos.dominio(x["url"])}
                return nomes.get(casa) or next((aprender.BONITO.get(n, n.title()) for n, u in reflexos.DE_FABRICA.items() if reflexos.dominio(u)[0] == casa), casa.split(".")[-3 if casa.endswith(".br") and casa.count(".") > 1 else -2].title() if "." in casa else casa)
            exe = (telas().programa_da_frente() if sys.platform != "win32" else os.path.splitext(os.path.basename(abertos.programa_da(ctypes.windll.user32.GetForegroundWindow())))[0]).lower(); return PROGRAMA.get(exe, exe.replace("_", " ").title())[:40]
        except (OSError, IndexError, TypeError, KeyError):
            return ""

    def _barrou(self, porque):
        """Barulho, outra língua ou a voz de outra pessoa."""
        self.diario.barrou(porque)
        if porque == "outra voz" and self.estado[0] == "ouvindo":      # ela precisa saber por que nada aconteceu
            self._recadinho("Ouvi outra voz")
        elif porque == "língua" and self.voo and self.voo.confirmar:
            self.canal.enviar("recado", texto="Não entendi. Diga «pode» ou toque em Pode")
        elif porque == "outra voz" and self.voo and self.voo.confirmar:      # um «pode» curtinho dela pode não ser reconhecido: ela precisa saber o que fazer
            self.canal.enviar("recado", texto="Não reconheci a voz. Repita ou toque em Pode")

    def _modos(self):
        """A etiqueta da ave mostra o modo em que ele está: privado (a IA só vê a janela da frente) e professor (só mostra)."""
        self.canal.enviar("modos", privado=bool(self.cfg.get("privado")) and self.tela is not None and hasattr(type(self.tela), "privado"), professor=bool(getattr(self.voo, "professor", False)))      # onde a tela não sabe esconder (Mac), a etiqueta não diz «Privado»

    def _estado(self, estado, texto=None):
        self.estado = estado, time.time(); self.etiqueta = self.etiqueta if texto is None else texto; self.canal.enviar("estado", estado=estado, **({} if texto is None else {"texto": texto}))

    def _ela_falou(self):
        """Ela falou por cima: ele se cala na hora, e mostra que está ouvindo."""
        self.boca.calar(); self.canal.enviar("recado", texto="Pode falar")

    def _comecou(self):
        """Ela abriu a boca: a luz da voz volta na hora, e os nomes do que há na janela começam a ser lidos."""
        if self.estado[0] == "pronto":
            self._estado("ouvindo")
        if self.tela:
            self.tela.antecipar(foto=False)

    # ── a senha: ela fala, o computador digita, e ninguém mais vê ──
    _conferiu, _perguntando = 0.0, threading.Lock()           # quando o sistema confirmou que é ela, para ver senha no painel; uma pergunta do sistema por vez
    digitando = False                                         # a caixa de digitar está aberta, com o teclado dela
    segredo, _fim_segredo, _pos = False, 0.0, ("", 0.0)       # esperando a senha: a legenda mostra só pontos, e a fala não vai para a IA nem para o diário; quando a espera acabou sem ela ter escrito; onde se pôs a guardada, e quando
    DIGITA_SENHA = 20, 300                                    # com a caixa aberta, ele espera mais isto depois da última olhada, até este máximo
    ESPERA_SENHA, RESPIRA, senhas, _adiou = 90, 2.5, None, 0.0      # quanto espera ela começar; quanto silêncio fecha a senha (soletrar tem pausa, e o ouvido fecha a frase em 0,28 s); `senhas`: o cofre, quando há pasta de dados
    FALTA = "ela não disse a senha: pare aqui com «pronto Quando quiser, diga: coloca a senha». Não peça a senha: o que ela dissesse agora viria para você"

    def _lugar_da_senha(self):
        """De quem é este campo: o site da frente, ou o programa. Sem saber, "" (não se usa a guardada nem se guarda)."""
        t = self.tela
        try:
            return t.site_da_frente() or (f"programa {p}" if (p := getattr(t, "programa_da_frente", lambda: "")()) else "")
        except Exception:
            return ""

    def _no_campo(self, lugar=None):
        """O teclado está num campo de senha (do mesmo `lugar`), e não na nossa caixa ou no nosso painel, que também têm campo de senha?"""
        return bool(self.tela.senha_em_foco()) and not (self.cfg.get("janela_pid") and self._minha_janela()) and (lugar is None or self._lugar_da_senha() == lugar)

    def _senha(self, login=""):
        """`login`: de que conta é o campo, como a IA leu na tela. Escolhe entre as guardadas e identifica a que ela mandar guardar; não é a senha."""
        t = self.tela; fim = time.time() + .8
        while not (ok := self._no_campo()) and time.time() < fim:      # ele acabou de clicar: o navegador leva um instante para dizer em que campo está
            time.sleep(.05)
        if not ok:
            return "não há campo de senha em foco: clique no campo da senha e mande «senha» de novo", False
        lugar = self._lugar_da_senha(); conta, quais = self.senhas.escolher(lugar, login) if self.senhas and not (self.voo and self.voo.de_outro) else (None, [])      # pedido de outro programa não usa a guardada: ela é quem diz
        conta_a_ia = self.cfg.get("contas_ia") is not False
        if quais:
            return f"ela guardou mais de uma conta aqui{': ' + ', '.join(travas.nome(q, 80) for q in quais) if conta_a_ia else ''}. Veja na tela, ou no que ela pediu, qual é esta e mande «senha LOGIN». Não dá para saber? Pergunte a ela qual", False
        chave = conta and (conta["lugar"], conta["login"]); ja = bool(chave) and self._pos[0] == chave and time.time() - self._pos[1] < 240      # acabou de pôr a guardada aqui e o campo voltou: ela não serve mais
        v, de, guarda = None if ja or not conta else self.senhas.abrir(*chave), "que ela guardou", False
        fim = time.time()
        if not v:
            if self.ouvido and self.ouvido.aberta() and time.time() - self._adiou > 20:      # a frase que ela já começou é pedido, não é a senha
                self._adiou = time.time(); return "ela está falando agora: ouça o que ela disse e depois mande «senha» de novo", False
            v, guarda = self._ouvir_senha(lugar, ja); de, fim = "que ela disse", time.time() + 1.5
            if not v:
                return self.FALTA, False
        for vez in (0, 1, 2):
            if de == "que ela disse" and self.voo:
                self.voo._assumir(1.5); fim = time.time() + 1.5      # o mouse e o teclado com que ela respondeu na nossa caixa não são «pegou o controle»
            while not (ok := self._no_campo(lugar)) and time.time() < fim:      # quem digitou na nossa caixa: o foco leva um instante para voltar ao site
                time.sleep(.05)
            if not ok:
                return "não preenchi: a janela mudou enquanto ela falava. Volte ao campo da senha e mande «senha» de novo", False
            try:
                t.tecla("Ctrl+A"); t.digitar(v); break
            except voo_.Pausa as e:                             # ela mexeu bem na hora: espera largar e tenta de novo, sem pedir a senha outra vez
                if vez == 2 or not self.voo or self.voo._pausar(str(e)) is None or self.voo.novas:      # disse outra coisa enquanto isso: quem decide agora é ela
                    raise
        self._pos = (chave, time.time()) if de == "que ela guardou" else ("", 0.0)
        if de == "que ela guardou":
            self.senhas.usou(*chave)
        if guarda:                                             # a guardada não serviu e esta é a certa: fica no lugar dela
            onde, quem = chave if ja else (lugar, login); ok = bool(self.senhas) and self.senhas.guardar(onde, v, quem or login, no_lugar_de=quem if ja else None); self.canal.enviar("recado", texto="Senha guardada neste computador" if ok else "Não consegui guardar a senha"); self._cofre_mudou()
        return f"preenchi o campo com a senha {de}{f', da conta {travas.nome(chave[1], 80)}' if de == 'que ela guardou' and chave[1] and conta_a_ia else ''} (você não a vê). Siga o login", True

    def _cofre_mudou(self):
        self.canal.enviar("cofre", contas=self.senhas.contas() if self.senhas else [])

    VAI = re.compile(r"\b(?:entr(?:a|ar|e|o|ei|ando|asse)|acess(?:a|ar|e|o|ei|ando)|abr(?:e|a|ir)|vai|login|logar|loga|logue|logad[ao]|contas?|senhas?|sign ?in|log ?in)\b")      # pode ser para entrar: vão as contas do lugar que ela disse
    LOGIN = re.compile(r"\b(?:login|logar|loga|logue|logad[ao]|senhas?|sign ?in|log ?in|(?:entr|acess|troc|mud)\w+ (?:\w+ ){0,3}contas?)\b")      # é para entrar, e ela não disse um nome que se conheça: vai a lista

    def _citadas(self, pedido, l):
        """As contas do lugar (ou do login) que ela disse."""
        t = " ".join(re.findall(r"[a-z0-9]+", travas.liso(pedido))); ps, junto = set(t.split()), t.replace(" ", ""); casas = {cofre.lugar_de(n)[0] for n in reflexos.SITES if re.search(rf"\b{re.escape(n)}\b", t)}

        def nomes(c):
            p = c["lugar"].removeprefix("programa "); p = re.findall(r"[a-z0-9]+", travas.liso(p)) if p != c["lugar"] else [x for x in re.split(r"[.:]", p)[:-1] if x not in reflexos.FINAL]; return [*p, *re.findall(r"[a-z0-9]+", travas.liso(c["login"].split("@")[0])), *(["govbr"] if c["lugar"] == "acesso.gov.br" else [])]
        return [c for c in l if any(c["lugar"] == x or c["lugar"].endswith("." + x) for x in casas) or any(len(n) > 2 and n in ps or len(n) > 3 and n in junto for n in nomes(c))]

    def _contas(self, pedido):
        """O que a IA precisa saber para entrar sozinha: em que lugares ela tem conta guardada, e com que login. A senha, nunca. As deste lugar vão sempre; as outras, só as do lugar que ela disse; a lista toda, só quando o pedido é entrar numa conta e não se sabe qual."""
        if not self.senhas or self.cfg.get("contas_ia") is False or not (l := self.senhas.contas()):
            return ""
        p = travas.liso(pedido); outras = self._citadas(pedido, l) if self.VAI.search(p) else []; outras = outras or (l if self.LOGIN.search(p) else [])
        aqui = [(c["lugar"], c["login"]) for c in self.senhas.deste(self._lugar_da_senha())]; todas = [(c["lugar"], c["login"]) for c in outras]; por = {}
        for lugar, login in dict.fromkeys([*aqui, *todas][:80]):
            por.setdefault(lugar.removeprefix("programa "), []).append(travas.nome(login, 80) or "sem login anotado")
        return "Contas que ela guardou (para entrar, ponha o login e mande «senha LOGIN»; o programa tem a senha, você não): " + "; ".join(f"{travas.nome(k, 60)}: {', '.join(v)}" for k, v in por.items()) + ".\n" if por else ""

    def _e_ela(self, m):
        """O sistema confirmou quem está ali, agora ou há pouco. Dois toques no olhinho são uma pergunta só: o segundo espera a resposta do primeiro."""
        with self._perguntando:
            if not (time.time() - self._conferiu < 120 or (m.get("conferido") is True if sys.platform == "darwin" else not confere.tem() or confere.dono(int(m.get("janela") or 0), "Rasante: ver uma senha guardada"))):
                return False
            self._conferiu = time.time(); return True

    def _cofre(self, m):
        """A aba «Senhas» do painel. A lista vai sem as senhas; ver ou copiar uma só depois de o sistema conferir quem está ali."""
        s, faz, r = self.senhas, str(m.get("faz") or ""), {}; lugar, login = str(m.get("lugar") or "")[:300], str(m.get("login") or "").strip()[:120]
        try:
            if not s or not s.tem:
                r = {"erro": "Neste sistema ainda não há cofre."}
            elif faz == "guardar":
                novo, amplo = cofre.lugar_de(m.get("onde")); senha = str(m.get("senha") or "")[:500]; era = (lugar, str(m.get("era") or "")) if lugar else None; troca = era and era[0] == novo
                senha = senha or (s.abrir(*era) if era else "")      # mudou só o login: a senha é a mesma
                if not novo or not senha:
                    r = {"erro": "Diga o site ou o programa." if not novo else "Falta a senha."}
                elif era and any(c["lugar"] == novo and c["login"].lower() == login.lower() and (c["lugar"], c["login"]) != era for c in s.contas()):      # gravar por cima apagaria a senha da outra
                    r = {"erro": "Você já tem uma conta com este site e este login. Mude ou tire aquela."}
                elif not s.guardar(novo, senha, login, amplo, no_lugar_de=era[1] if troca else None):
                    r = {"erro": "Não consegui guardar."}
                else:
                    if era and not troca:
                        s.esquecer(*era)
                    r = {"lugar": novo, "icones": aprender.icones([novo])}
            elif faz == "tirar":
                s.esquecer(lugar, login)
            elif faz == "lista":
                r = {"confere": confere.tem(), "icones": aprender.icones([c["lugar"] for c in s.contas()])}
            elif faz in ("ver", "copiar"):
                if not self._e_ela(m):
                    r = {"erro": "Não mostrei: o sistema não confirmou que é você."}
                else:
                    v = s.abrir(lugar, login); r = {"senha": v} if v else {"erro": "Não consegui abrir esta senha."}
                    if v and faz == "copiar" and sys.platform == "win32":
                        telas().copiar_segredo(v); r = {}
        except Exception as e:
            r = {"erro": "Não consegui mexer no cofre."}; print("cofre:", type(e).__name__, file=sys.stderr)
        self.canal.enviar("cofre", id=m.get("id"), contas=s.contas() if s else [], **r)

    def _ouvir_senha(self, lugar, errou=False):
        """(a senha, guardar?) na voz dela ou na caixa de digitar; (None, False) se desistiu. Fica tudo nesta máquina."""
        onde = lugar.removeprefix("programa "); de_fora = f"Pedido de outro programa ({travas.nome(self.voo.de_quem, 30)}): " if self.voo and self.voo.de_outro else ""      # numa frase só: em voz alta sai só a primeira
        pede = de_fora + (f"A senha guardada{f' de {onde}' if onde else ''} não serviu: fale a certa." if errou else f"Fale a senha{f' de {onde}' if onde else ''}."); partes, ultima = [], 0.0; self.secretas = queue.Queue()
        self.segredo = True; self.canal.enviar("segredo", sim=True); self._estado("perguntando", "Fale a senha"); self._dizer(pede)
        self.canal.enviar("responder", texto=pede + " Só este computador ouve: ela não vai para a IA. Letra grande: «maiúscula M». Para eu guardar, termine com «e guarda»."); fim = time.time() + self.ESPERA_SENHA; teto, escrita = fim + self.DIGITA_SENHA[1], False
        try:
            while self.aberto.is_set() and not self.sair.is_set() and not self.cancelar.is_set():
                for d in [str(t).split(" (pelo som")[0] for t, f in (self.ouvido.falas() if self.ouvido else []) if f]:
                    q = cofre.ordem(d)
                    if q == "desiste" or travas.mandou_parar(d) and q != "espera" or travas.mandou_sair(d):
                        return None, False
                    partes = [] if q == "de novo" else partes if q else [*partes, d]; ultima = time.time(); fim = max(fim, ultima + (self.ESPERA_SENHA if q else 30))
                if not self.secretas.empty():
                    d, escrita = str(self.secretas.get()), True
                    if cofre.desistiu(d):
                        return None, False
                    if (r := cofre.escrita(d))[0]:
                        return r
                    escrita = False
                agora, falando = time.time(), bool(self.ouvido and self.ouvido.aberta())
                if self.digitando:                             # está com a caixa aberta: não se corta a senha no meio
                    fim = max(fim, min(agora + self.DIGITA_SENHA[0], teto))
                acabou = agora > fim and (not falando or agora > fim + 15)      # sala barulhenta: o ouvido não fecha nunca
                if partes and (not falando and not self.digitando and agora - ultima > self.RESPIRA or acabou):      # a senha inteira, com as pausas dela
                    r, partes = cofre.falada(", ".join(partes)), []
                    if r[0]:
                        return r
                if acabou:
                    break
                time.sleep(.05)
            return None, False
        finally:
            resto = time.time() + 2
            while self.ouvido and self.ouvido.aberta() and self.aberto.is_set() and time.time() < resto:      # a fala que começou com a senha em aberto acaba aqui: não vira pedido
                self.ouvido.falas(); time.sleep(.05)
            self.segredo, self._fim_segredo = False, 0.0 if escrita else time.time(); self.canal.enviar("segredo", sim=False); self.canal.enviar("limpar"); self._estado("agindo", "Preenchendo a senha")

    def _das_senhas(self, t):
        """«Esquece a senha do Gmail», «quais senhas você guardou?»: sem IA. Verdadeiro se era isso."""
        if not (r := cofre.sobre(t)):
            return False
        q, onde, certo = r; l = self.senhas.contas() if self.senhas else []; nome = lambda c: c["lugar"].removeprefix("programa ") + (f" ({c['login']})" if c["login"] else ""); limpo = lambda t: re.sub(r"[^a-z0-9]", "", travas.liso(t))
        nomes = lambda l: ", ".join(nome(c) for c in l); tem = (f"Guardei senha de: {nomes(l)}." if len(l) < 7 else f"Guardei {len(l)} senhas. Elas estão na aba Senhas do painel.") if l else "Não guardei nenhuma senha."
        if q in ("todas", "de"):
            outro = cofre.lugar_de(next((s for s in reflexos.SITES if limpo(s) == onde), ""))[0]      # «Gmail» é google.com, e a página que pede a senha é accounts.google.com
            alvos = [c for c in l if q == "todas" or onde in limpo(c["lugar"].removeprefix("programa ")) or outro and (c["lugar"] == outro or c["lugar"].endswith("." + outro))]
            alvos = alvos or [c for c in l if onde in (limpo(c["login"]), limpo(c["login"].split("@")[0]))]      # pelo login, só inteiro: «esquece a senha do Gmail» não é a da Netflix que usa um e-mail do Gmail
            if not alvos and not certo:                        # «tira a senha do PDF»: é um pedido, e a IA faz
                return False
            if q == "de" and len(alvos) > 1:                   # duas contas no mesmo lugar: apagar a errada não tem volta
                d = f"Há mais de uma: {nomes(alvos)}. Diga «esquece a senha de» e o login, ou tire na aba Senhas do painel."
            else:
                [self.senhas.esquecer(c["lugar"], c["login"]) for c in alvos]; d = f"Esqueci a senha de {nomes(alvos)}." if alvos else f"Não tenho senha guardada disso. {tem}"; self._cofre_mudou()
        else:
            d = tem + (" Diga «esquece a senha de» e o nome." if q == "qual" and l else "")
        self.diario.disse(t); self.diario.marcar(quem="atalho", fim="feito"); self.diario.fechar(); self._avisar_fala(d); return True

    def _ouviu(self, texto, fim):
        if self.segredo and not (fim and travas.mandou_sair(texto)):      # «Rasante, parar» vale sempre
            self.canal.enviar("legenda", texto="•" * min(14, max(3, len(texto))), fim=fim); return
        if self._so_pelo_nome() and travas.chamou(texto) is None and travas.parada(texto) is None:      # conversa da sala: nem aparece na etiqueta. Quem decide se a frase é com ele é o `_comigo`
            return
        self.canal.enviar("legenda", texto=texto, fim=fim)
        if fim and travas.mandou_sair(texto):                  # «Rasante, parar»: larga tudo e vai embora
            self.cancelar.set(); self.aberto.clear(); self.canal.enviar("fechar", texto="Até já. Para voltar, diga «Rasante, ativar»." if self.cfg.get("chamar") else "Até já."); self._dizer("Até já."); return
        if fim and travas.mandou_parar(texto):                 # vale no meio de um clique, de um texto ou da espera pela IA
            self.cancelar.set()

    def _mostrar(self, tipo, **k):
        if self.tela and (a := getattr(self.tela, "area", None)) and a != getattr(self, "_area", None):
            self._area = a; self.canal.enviar("monitor", area=list(a))
        self.canal.enviar(tipo, **k)

    fichas = {}                                               # os modelos que cada provedor contou da última vez

    def _trocou_a_ia(self, fala):
        """«Usa o Opus», «esforço alto», «liga o modo rápido», «que modelo você está usando?»."""
        r = provedores.por_voz(fala, self.cfg, self.fichas)
        if r is None:
            return False
        mudou, diz = r; self.diario.disse(fala); self.ultima = time.time()
        if mudou:
            self.cfg.update(mudou); self._guardar_escolha(mudou); self._ia_em_dia()
        self.diario.fez(diz); self.diario.marcar(quem="atalho", fim="feito"); self.canal.enviar("recado", texto=diz); self._dizer(diz); return True

    def _guardar_escolha(self, mudou):
        """Quem guarda os ajustes é a casca."""
        self.canal.enviar("escolheu", cfg=mudou)

    def _ia_em_dia(self):
        """Trocou a IA, o esforço ou a velocidade, falando ou no painel: o próximo pedido já vai para a nova."""
        if self.voo and self.cerebro and self.com_ia and not self.voo.ativo and self.com_ia != self._chave_da_ia():
            try:
                self.voo.cerebro = self._ia()
            except (RuntimeError, OSError) as e:
                print("ia:", e, file=sys.stderr)

    # ── com quem ela está falando ──
    RESPONDE, CONVERSA, TREGUA = 20, 4, 25                    # segundos em que a resposta dela não precisa do nome, depois de ele falar em voz alta ou de fazer um pedido dela; quantas falas seguidas com outra pessoa até ele só atender pelo nome; o silêncio que acaba com a conversa
    _ate, alheias, _alheia, _pede_nome = 0.0, 0, 0.0, False

    def _so_pelo_nome(self):
        """Agora só vale frase que começa com «Rasante»? Quando a ave abriu para o pedido de OUTRO programa, a conversa da sala não é com ele (21/12/2026: qualquer frase o deixava aberto, ouvindo tudo por meia hora, e a fala entrava no meio do pedido do Claude). E quando
        ela está claramente conversando com alguém: em seis dias de uso, quatro falas seguidas que não eram com ele nunca foram seguidas de um pedido; com duas, quinze pedidos de verdade se perderiam. Com uma pergunta na tela, ou no meio de um pedido DELA, vale tudo, como sempre."""
        if not self.so_de_fora and (self.alheias < self.CONVERSA or time.time() - self._alheia >= self.TREGUA):
            return False
        v = self.voo; return bool(v) and not (v.confirmar or v.aberta or v.preparando or v.ativo and not self._pedido_de_fora() or self.corrida or self.segredo or time.time() < self._ate)

    def _pedido_de_fora(self):
        return self.mandado

    def _comigo(self, n):
        """Das frases que o ouvido entregou, as que são com ele."""
        certas = []
        for t, fim in n:
            if isinstance(t, (oracoes.Emenda, oracoes.Preparo)):      # o resto de uma frase de que já se fez a primeira parte
                certas.append((t, fim)); continue
            if travas.dispensou(t):                            # «Rasante, eu não falei com você»: larga o que tiver entendido errado, e daqui em diante só pelo nome
                self.alheias, self._alheia, self._ate = self.CONVERSA, time.time(), 0.0; self.diario.barrou("conversa")
                if self.voo and self.voo.ativo and not self._pedido_de_fora():
                    self.cancelar.set()
                continue
            if travas.chamou(t) is not None:
                self.so_de_fora, self.alheias = False, 0       # chamou: a ave é dela, como se ela tivesse aberto
            elif self._so_pelo_nome():
                if travas.parada(t) is None or not self.voo.ativo:
                    self._alheia = time.time(); self.diario.barrou("conversa"); continue
                t = "Para."                                    # mandar parar vale de qualquer um; o que veio emendado, não
            elif travas.contando(t) and not (self.voo and (self.voo.confirmar or self.voo.aberta)):
                self._foi_com_outro(); self.diario.barrou("conversa"); continue
            certas.append((t, fim))
        return certas

    def _foi_com_outro(self):
        agora = time.time(); self.alheias = (self.alheias if agora - self._alheia < self.TREGUA else 0) + 1; self._alheia = agora

    def _mostrar_nome(self):
        """Enquanto ele só atende pelo nome, a etiqueta diz isso: senão parece que não ouviu."""
        s = bool(self._so_pelo_nome() and not self.mandado and not self.mandados)
        if s != self._pede_nome:
            self._pede_nome = s; self.canal.enviar("recado", texto="Diga «Rasante» para me chamar" if s else "", fica=s)

    def _aberta(self):
        """Há uma frase DELA em andamento? A conversa da sala não segura o pedido de outro programa. Nos primeiros instantes ainda não se sabe o que é: espera."""
        o = self.ouvido
        if not o or not o.aberta():
            return False
        dito = getattr(o, "parcial", str)(); return not dito or not self._so_pelo_nome() or travas.chamou(dito) is not None or travas.parada(dito) is not None

    def _respiro(self):
        r = self.ouvido.respiro() if self.ouvido else None
        return None if r and self._so_pelo_nome() and travas.chamou(r[1]) is None else r

    def _falas(self):
        n = []; self._mostrar_nome()
        if self.guardado and not self._no_meio():
            t, self.guardado = self.guardado, ""; self.boca.dizer(t)
        while not self.digitadas.empty():
            n.append((self.digitadas.get(), True))
        n += self._comigo(self.ouvido.falas()) if self.ouvido else []
        if (c := self.corrida) and (c := c.dentro or c).esperando and n:      # há uma pergunta do fluxo na tela: o que ela diz é a resposta
            [c.respondeu(t) for t, fim in n if fim]; return []
        if not (self.voo and (self.voo.confirmar or self.voo.aberta)):      # com uma pergunta na tela, o que ela diz é a resposta
            n = [(t, fim) for t, fim in n if isinstance(t, fluxos.Escrito) or not self._ensinou(t)]
            n = [(t, fim) for t, fim in n if isinstance(t, fluxos.Escrito) or not self._trocou_a_ia(t)]
            n = [(t, fim) for t, fim in n if isinstance(t, fluxos.Escrito) or not self._chamou_fluxo(t)]
            n = [(t, fim) for t, fim in n if isinstance(t, fluxos.Escrito) or not (fim and self._das_senhas(t))]
        if n:
            self._ia_em_dia()
        n = [(reflexos.rotina(t, self.rotinas), fim) for t, fim in n]
        for t, _ in n:
            if t not in ("pode", "não"):
                self.diario.disse(t); self.fala_dela = str(t); self.antes_dela = str(t), time.time()
        if n:
            self.ultima = time.time(); self.feitos, self.dito_no_cartao = [], ""
            if self.desenhou:                                  # o desenho fica na tela até ela pedir outra coisa
                self.desenhou = False; self.canal.enviar("limpar", so="desenhos")
            if (p := self.mandado) and p.estado == "esperando a pessoa" and any(not isinstance(t, voo_.DeOutroPrograma) for t, _ in n):      # ela respondeu à pergunta: o pedido de fora continua
                p.vai("fazendo")
        elif self.estado[0] == "pronto" and time.time() - self.estado[1] > 2.5:      # mostrou que terminou; volta a ouvir
            self._estado("ouvindo")
        return n or self._de_mcp()

    # ── pedidos de outros programas (Claude Code, Codex, Cursor), pela portaria ──
    def _abrir_portaria(self, pasta):
        from . import portaria
        if self.portaria:
            self.portaria.fechar(); self.portaria = None
        try:
            self.portaria = portaria.Portaria(self, pasta) if pasta else None
        except Exception as x:                                 # pasta torta, disco cheio: o Rasante segue, só sem atender outros programas
            print("portaria:", type(x).__name__, x, file=sys.stderr)

    def pedir_de_mcp(self, texto, de):
        """Entra na fila; a ave abre, se estava fechada, para ela ver o que está sendo feito. Quem faz é o voo, quando ela não está pedindo nada."""
        from .portaria import Pedido
        p = Pedido(texto, de)
        with self._fila_mcp:
            self.mandados.append(p); self.recentes = dict([*self.recentes.items(), (p.id, p)][-40:])
        if not self.aberto.is_set():
            self.so_de_fora, self.alheias, self._ate = True, 0, 0.0; self.canal.enviar("abrir")
        return p

    def pedido_de_mcp(self, qual):
        return self.recentes.get(qual)

    def estado_de_mcp(self):
        """O que outro programa pode saber: aberto ou não, ocupado, o que a etiqueta mostra, a pergunta e o resultado só do pedido DELE. O que ela pediu fica com ela."""
        v, p = self.voo, self.mandado; e = self.estado[0]
        return {"rasante": "aberto" if self.aberto.is_set() else "fechado, esperando o atalho ou a voz", "ocupado": bool(p or self.corrida or v and (v.ativo or v.confirmar or v.aberta)),
                "fazendo": (f"{e}: {self.etiqueta}" if e == "agindo" and self.etiqueta else e), "pedido_de_fora": p.conta() if p else None, "na_fila": len(self.mandados)}

    def parar_de_mcp(self, qual=None):
        """Sem `qual`: para o que estiver fazendo, como o botão de parar («para» vale de qualquer um). Com `qual`: desiste só daquele pedido."""
        with self._fila_mcp:
            fora = [p for p in self.mandados if not qual or p.id == qual]; self.mandados = [p for p in self.mandados if p not in fora]
        for p in fora:
            p.vai("não fez", "quem pediu desistiu")
        if not qual or self.mandado and self.mandado.id == qual:
            self.boca.calar(); self.cancelar.set(); self.corrida and self.corrida.para.set()
        return True

    def _de_mcp(self):
        """O próximo pedido de fora, quando ela não está pedindo nada, não está falando e não há pergunta na tela: nunca por cima do dela."""
        v, agora = self.voo, time.time()
        if not self.portaria:                                  # o celular não tem portaria: lá o pedido de fora é outro (`celular.DeFora`)
            return []
        with self._fila_mcp:
            velhos = [p for p in self.mandados if agora - p.quando > p.VALE]; self.mandados = [p for p in self.mandados if p not in velhos]
        for p in velhos:
            p.vai("não fez", "esperou dez minutos e o Rasante não ficou livre")
        if not self.mandados or self.mandado or not v or v.ativo or v.confirmar or v.aberta or v.pedido or self.corrida or self.digitando or self.estado[0] not in ("ouvindo", "pronto") or self._aberta():
            return []
        with self._fila_mcp:
            p = self.mandado = self.mandados.pop(0)
        p.vai("fazendo"); t = voo_.DeOutroPrograma(p.texto); t.de, t.confia = p.de, self.cfg.get("confiar_em_programas") is True; self.ultima = time.time(); self.feitos, self.dito_no_cartao = [], ""
        self.canal.enviar("recado", texto=f"Pedido de fora ({p.de}): {travas.nome(p.texto, 60)}", fica=True); self.diario.disse(f"[{p.de}] {p.texto}")      # na etiqueta, enquanto durar: ela vê que o pedido não é dela
        return [(t, True)]

    def _do_mcp(self, q, d):
        """O que aconteceu com o pedido de fora volta para quem pediu."""
        p = self.mandado
        if not p:
            return
        if q == "agiu":
            p.feitos.append(travas.nome(d, 200))
        elif q == "escrever" and d["fim"]:
            p.resposta = d["texto"][:6000]
        elif q in ("pergunta", "pergunta_aberta", "rascunho"):
            p.vai("esperando a pessoa", d)
        elif q == "senha":
            p.vai("esperando a pessoa", "é um campo de senha: quem digita é a pessoa")
        elif q == "diz" and p.estado == "esperando a pessoa" and str(d).startswith("É um campo de senha"):
            pass
        elif q in ("desistiu", "venceu", "diz", "ignorou", "cancelou", "tropecou", "ia_caiu", "sem_tela", "parou"):
            p.vai("feito" if q == "diz" else "não fez", (d or p.resposta or "; ".join(p.feitos[-6:])) if q == "diz" else {"cancelou": "pararam o pedido", "ignorou": "não entendi como um pedido", "venceu": "perguntei à pessoa e ela não respondeu em um minuto", "desistiu": "tentei e não consegui terminar"}.get(q, "não consegui terminar"))
            self._fim_mcp()

    def _fim_mcp(self):
        self.mandado = None; self.canal.enviar("recado", texto="", fica=False)

    def _adianta(self):
        """Pode fazer a primeira ordem da frase enquanto ela diz a segunda? Com uma pergunta na tela, num fluxo, num roteiro, no modo professor ou com a caixa de digitar aberta, não: ali a frase inteira é que vale."""
        v = self.voo; return bool(self.cfg.get("enquanto_fala", True) and v and not (v.confirmar or v.aberta or v.professor or v.missao or self.corrida or self.digitando or self.segredo or self._so_pelo_nome() or self._e_nome()))

    def _e_nome(self):
        """O que ela disse até aqui pode ser o nome de uma rotina ou de um fluxo («abre a loja e confere os pedidos»)? Então espera: é um pedido só."""
        pal = lambda t: " ".join(re.findall(r"[a-z0-9]+", travas.liso(t))); t = pal(self.ouvido.parcial()) if self.ouvido else ""
        return bool(t) and any(pal(n).startswith(t) for n in (*(self.rotinas or ()), *(x.get("frase") or "" for x in self.cfg.get("fluxos") or ())))

    def _chamou_fluxo(self, fala):
        """«Resumo da manhã»: é o nome que ela deu a um fluxo? Quem tem o desenho dele é a casca."""
        l = {" ".join(re.findall(r"[a-z0-9]+", travas.liso(x.get("frase")))): str(x.get("id")) for x in self.cfg.get("fluxos") or () if x.get("frase")}; i = l and reflexos.rotina(fala, l)
        if not i or i == fala or i not in l.values():
            return False
        self.diario.disse(fala); self.diario.marcar(quem="atalho"); self.ultima = time.time(); self.canal.enviar("quer-fluxo", id=i); return True

    def _conhecidos(self, texto):
        """Frase curta que não virou comando nenhum: o que ela pode ter sido. Frase que se entende, ou comprida, não passa por aqui."""
        v = self.voo
        if self.segredo or len(texto.split()) > 5 or not self.tela or v and (v.confirmar or v.aberta) or travas.confirmou(texto) or travas.parada(texto) is not None:      # com uma pergunta na tela, nada se adivinha: vale o que foi dito
            return ()
        if (nome := reflexos.clique_em(texto)) and getattr(self.tela, "na_pagina", lambda n: False)(nome):      # «clica em Oscar Niemeyer»: o link existe na página, não há o que corrigir
            return ()
        acoes, resto = reflexos.ler(texto, self.programas, True, lambda dito: self.tela.visivel(dito, adotar=False))
        return () if acoes and not resto else comandos.candidatos(texto, self.tela.nomes(), reflexos.SITES, [n for n in self.programas.nomes if len(n.split()) <= 2])

    def _vale(self, texto):
        """Português, ou o nome de um programa, de um site ou de algo na tela («Word», «Sign in» respondendo a «qual deles?»)."""
        t = " ".join(re.findall(r"[a-z0-9]+", travas.liso(texto)))
        return self.segredo or travas.parada(texto) is not None or idioma.portugues(texto) or t in reflexos.SITES or len(t) > 1 and (self.programas.achar(t) is not None or self._esta_na_tela(t))

    def _esta_na_tela(self, t):
        """Uma palavra só tem de ser o nome inteiro: «The» não vale por «The New York Times». Duas já podem ser o começo: «Sign in» por «Sign in with Google»."""
        a = self.tela.visivel(t, adotar=False) if self.tela else None
        return a is not None and (" " in t or t == " ".join(re.findall(r"[a-z0-9]+", travas.liso(a[0]))))

    def _minha_janela(self):
        """O teclado está na nossa caixa de digitar? Então não é a pessoa voltando ao trabalho dela."""
        if sys.platform != "win32":
            return telas().pid_da_frente() == self.cfg.get("janela_pid")
        pid = ctypes.c_ulong(); u = ctypes.windll.user32; u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
        return pid.value == self.cfg.get("janela_pid")

    def _chave_da_ia(self):
        quem = [(i, provedores.modelo_de(self.cfg, p), provedores.esforco_de(self.cfg, p), provedores.rapido_de(self.cfg, p), p.get("url"), provedores.chave_de(self.cfg, p)) for i in self._fila() if (p := provedores.um(self.cfg, i))]; return json.dumps([quem, self._recados()])

    def _ia(self):
        from .cerebro import SISTEMA, sem_jogo
        SISTEMA = self.instrucoes or (SISTEMA if sys.platform == "win32" else sem_jogo(SISTEMA)) + (NO_MAC if sys.platform == "darwin" else NO_LINUX if sys.platform.startswith("linux") else "")
        fila, recados, quer = self._fila(), self._recados(), self._chave_da_ia()      # mudou a escolha, o modelo, a chave ou um recado: abre de novo
        if self.cerebro and self.com_ia == quer and self.cerebro.vivo():
            return self.cerebro
        if self.cerebro:
            self.cerebro.fechar()
        sistema = SISTEMA + (f"\n\nPreferências desta pessoa (não mudam as regras acima):\n{recados[:4000]}" if recados.strip() else "")
        self.cerebro, self.com_ia = provedores.Revezamento(fila, lambda i: provedores.abrir(self.cfg, i, sistema, self.uso.contar, self._limite), self._trocou, lambda i: max((j["renova"] for j in self.limites.get(i, []) if j["usado"] >= 99), default=0)), quer
        return self.cerebro

    def voar(self):
        """De abrir até fechar."""
        from . import microfone, vozes
        from .ouvidos import Ouvido
        from .telas_windows import TelaWindows
        from .voo import Voo
        self.cancelar.clear(); self.abriu, self.guardado = [], ""; self.ultima = time.time(); e, minha = self.canal.enviar, self.vez
        aquece = threading.Thread(target=self._ia, daemon=True); aquece.start()
        try:
            self.tela = TelaWindows(self._mostrar, self.cfg.get("velocidade", 1), self._minha_janela, lambda: self.cfg.get("janela_pid"), lambda: self.cfg.get("janela") if self.cfg.get("gravar") else 0); self.tela.sem_mouse, self.tela.privado = self.cfg.get("sem_mouse", True), bool(self.cfg.get("privado"))      # «Trabalhar sem mexer no meu mouse» e «Modo privado», do painel
        except OSError as x:                                   # no Linux: sessão Wayland, X fora do ar. Ela precisa saber o porquê, não «algo deu errado»
            self.aberto.clear(); e("fechar", texto=f"Não consigo ver a tela: {x}."); return

        try:
            try:
                mic = self._mic(); self.ouvido = Ouvido(mic, dele=lambda: getattr(mic, "limpo", False) and self.boca.falando(), calar=self._ela_falou, certo=self._certo, eco=self.boca.repete, ao_medir=lambda m: e("voz", **m), ao_ouvir=self._ouviu, ao_comecar=self._comecou, conhecidos=self._conhecidos, vale=self._vale, ao_respirar=lambda: self.tela and self.tela.antecipar(), gente=vozes.Gente, outra=self._outra(), **({"nota": d.nota, "recorte": d.recorte} if (d := self._quem()) else {}), calado=lambda: self._ditando() or self.boca.falando() and not getattr(mic, "limpo", False), por_cima=fala.PorCima(d.nota, vozes.Gente(), self.boca.calar) if (d := self._quem()) else None, ao_barrar=self._barrou, decisivo=lambda: bool(self.voo and (self.voo.confirmar or self.voo.aberta)), adianta=self._adianta); self.ouvido.iniciar()
            except OSError as x:
                if self.ouvido:
                    self.ouvido.fechar(); self.ouvido = None
                print(x, file=sys.stderr); self._responder("Não consegui ligar o microfone. Você pode digitar o pedido.")
            aquece.join(20); self._estado("ouvindo"); self._modos(); self.tela.pessoa.ligar()
            if self.junto:
                self._fazer_o_junto()
            else:
                self._dizer("Pode falar.", False)

            def acabou():
                if self.ouvido and self.ouvido.morto:
                    e("fechar", texto="O microfone parou de funcionar. Me abra de novo."); return True
                if self.voo and (self.voo.ativo or self.voo.confirmar):      # no meio de uma tarefa não está «sem uso», por mais longa que seja
                    self.ultima = time.time()
                if time.time() - self.ultima > 60 * max(1, self.cfg.get("dormir_min", 30)):
                    e("fechar", texto="Fechei por falta de uso."); return True
                if self.so_de_fora and not self.mandado and not self.mandados and not (self.voo and (self.voo.ativo or self.voo.confirmar or self.voo.aberta)) and time.time() - self.ultima > self.SOZINHO:      # abriu só para o pedido de outro programa, e ela não usou: fecha sozinho, e o microfone desliga
                    self.so_de_fora = False; e("fechar", texto=""); return True
                return self.sair.is_set() or not self.aberto.is_set() or self.tela.parou.is_set() or self.canal.caiu.is_set()
            v = self.voo = Voo(self.tela, self._ia(), self._falas, self._avisar, parar=acabou, cancelar=self.cancelar, reflexo=lambda f, nav: reflexos.ler(f, self.programas, nav, self.tela.visivel), abrir=self._abrir, falando=self._aberta, respiro=self._respiro, clique_em=reflexos.clique_em, site=self._site, habitos=self.habitos, quer_ler=reflexos.quer_ler, quer_achar=reflexos.quer_achar)
            v.dizendo = lambda: getattr(self.ouvido, "dizendo", str)(); v.calou = lambda: self.ouvido.calou if self.ouvido and self.ouvido.calou else time.perf_counter(); v.criar = self._criar; v.jogar = self._jogar if sys.platform == "win32" else None; v.ocupada = lambda: self.digitando; v.contas = self._contas; v.senha = self._senha if getattr(self.tela, "sabe_o_foco", True) else None; v.sem_rodeio, v.livre = True, bool(self.cfg.get("autonomia")); v.notas = lambda janela, site: aprender.notas_daqui(self.cfg.get("notas"), janela, site)
            v.voar(lambda: False)
            if self.tela.parou.is_set():
                e("fechar")
        except Exception as x:
            traceback.print_exc(); e("fechar", texto=f"Algo deu errado ({type(x).__name__}).")
        finally:
            self.corrida and self.corrida.para.set()
            if self.vez == minha:                              # fechou: o pedido de fora que estava no meio, e os que esperavam, não se fazem às escondidas depois
                with self._fila_mcp:
                    fora, self.mandados = [*([self.mandado] if self.mandado else []), *self.mandados], []
                for p in fora:
                    p.vai("não fez", "o Rasante foi fechado antes de terminar")
                self.mandado and self._fim_mcp(); self.so_de_fora = False
            self.vez == minha and self.aberto.clear()          # abriram de novo enquanto esta fechava: a próxima volta atende
            self.diario.fechar(); self.tela.fechar(); self.tela = self.voo = None; self.dono and self.dono.gravar(); self.jogador and self.jogador.fechar()      # o que se aprendeu de cada jogo fica; a sessão de quem escreve, não
            if self.ouvido:
                self.ouvido.fechar(); self.ouvido = None

    def _ditando(self):
        d = convivio.ditando()
        if d != getattr(self, "_dita_la", False):              # ele vê por que o Rasante ficou quieto
            self._dita_la = d; self.canal.enviar("recado", texto="Ditado no Transcript: não estou ouvindo" if d else "", fica=d)
        return d

    def rodar(self):
        olhou = time.time()
        while not self.sair.is_set() and not self.canal.caiu.is_set():
            if self.cfg.get("aprender") and time.time() - olhou > self.OLHA:      # o `_aprender` é quem sabe se já passaram as seis horas
                olhou = time.time(); threading.Thread(target=self._aprender, daemon=True).start()
            if self.aberto.wait(.2):
                self._calar()
                with Pressa():
                    self.voar()
            else:
                self._escutar_nome()
        self._calar()
        if self.portaria:                                      # fechado de vez: o endereço sai da pasta, e quem chamar ouve que ele está fechado
            self.portaria.fechar()
        if self.cerebro:
            self.cerebro.fechar()


if __name__ == "__main__":
    porta, senha = os.environ.pop("RASANTE_PORTA", ""), os.environ.pop("RASANTE_SENHA", "")
    if not porta.isdigit():
        sys.exit("abra pelo Rasante: este é só o motor dele")
    Motor(int(porta), senha).rodar()
