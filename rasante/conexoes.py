"""As outras IAs que podem pensar pelo Rasante, todas com a mesma forma da sessão do Claude (`cerebro.CerebroClaude`): recebem a foto e o texto e devolvem uma `Resposta` que vai se enchendo.
Três portas, todas públicas e documentadas pelos donos: o servidor do Codex (`codex app-server`), o protocolo ACP (OpenCode, Hermes, Goose, Gemini…) e o endereço compatível com a OpenAI (OpenRouter, Ollama, LM Studio, o dela).
Nenhuma recebe ferramenta: quem mexe no computador é o Rasante, e só com as ações que ele entende. Cada programa é aberto com as ferramentas dele DESLIGADAS, e isso foi provado em 16/12/2026 mandando cada um usar as suas:
o OpenCode solto criou um arquivo sem pedir licença; com a trava, recebe zero ferramentas e não cria nada. Agente cuja trava não foi provada não entra na lista (`preparo`)."""
import base64, ctypes, http.client, itertools, json, os, queue, re, shutil, socket, ssl, subprocess, sys, tempfile, threading, time
from urllib.parse import urlsplit
from .cerebro import NAO_E_LIMITE, SISTEMA, Resposta

SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ACABOU = re.compile(r"usage ?limit|rate.?limit|quota|insufficient.{0,12}(?:credit|fund|balance)|out of credits|limit (?:reached|exceeded)|hit your limit|too many requests|\b(?:402|429)\b", re.I)
CASA = re.compile(r"(?:localhost|127\.\d+\.\d+\.\d+|\[?::1\]?|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+)$")


def achar(programa):
    """O programa no caminho do Windows, ou None. O npm põe ao lado um arquivo sem final, para outros sistemas: esse não serve aqui."""
    for fim in (".exe", ".cmd", ".bat", "") if os.name == "nt" else ("",):
        if (c := shutil.which(programa + fim)) and (os.name != "nt" or c.lower().endswith((".exe", ".cmd", ".bat"))):
            return c
    return None


# ── o que se abre, se fecha ──
class _Basico(ctypes.Structure):
    _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("marcas", ctypes.c_uint32), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", ctypes.c_uint32), ("f", ctypes.c_size_t), ("g", ctypes.c_uint32), ("h", ctypes.c_uint32)]


class _Estendido(ctypes.Structure):
    _fields_ = [("basico", _Basico), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]


_dono = None


def amarrar(p):
    """Se o Rasante morrer, mesmo à força, o Windows fecha junto este programa e tudo o que ele abriu."""
    global _dono
    if os.name != "nt":
        return
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.CreateJobObjectW.restype = ctypes.c_void_p; k.SetInformationJobObject.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32); k.AssignProcessToJobObject.argtypes = (ctypes.c_void_p, ctypes.c_void_p)
    if _dono is None:
        _dono = k.CreateJobObjectW(None, None); e = _Estendido(); e.basico.marcas = 0x2000; k.SetInformationJobObject(_dono, 9, ctypes.byref(e), ctypes.sizeof(e))      # 0x2000: fechou o dono, fecham todos
    k.AssignProcessToJobObject(_dono, int(p._handle))


def pasta_vazia():
    """Onde essas IAs trabalham: uma pasta sem nada dentro. Elas não precisam ver arquivo nenhum dela."""
    p = os.path.join(tempfile.gettempdir(), "rasante-ia"); os.makedirs(p, exist_ok=True); return p


class Rpc:
    """Conversa por linhas de JSON com um programa. `ao_ouvir(metodo, dados)`: o que ele avisa; `ao_pedirem(metodo, dados)`: o que ele pede (a resposta é o que ela devolver; None = «não faço isso»)."""

    def __init__(self, comando, ao_ouvir=lambda m, d: None, ao_pedirem=lambda m, d: None, env=None):
        self.ao_ouvir, self.ao_pedirem, self.n, self.esperas, self.trava, self.erros, self.ao_fechar = ao_ouvir, ao_pedirem, itertools.count(1), {}, threading.Lock(), [], lambda: None
        self.p = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", creationflags=SEM_JANELA, cwd=pasta_vazia(), env={**os.environ, **env} if env else None); amarrar(self.p)
        threading.Thread(target=self._ler, daemon=True).start(); threading.Thread(target=self._ler_erros, daemon=True).start()

    def _ler_erros(self):
        for l in self.p.stderr:
            self.erros = [*self.erros, l.strip()][-8:]

    def _ler(self):
        for linha in self.p.stdout:
            try:
                d = json.loads(linha)
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            if "method" not in d:
                if q := self.esperas.pop(d.get("id"), None):
                    q.put(d)
                continue
            try:
                if "id" in d:
                    r = self.ao_pedirem(d["method"], d.get("params") or {}); self._manda({"id": d["id"], **({"result": r} if r is not None else {"error": {"code": -32601, "message": "o Rasante não faz isso"}})})
                else:
                    self.ao_ouvir(d["method"], d.get("params") or {})
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as x:      # um aviso de forma nova não pode derrubar a conversa
                print("conexão:", type(x).__name__, x, file=sys.stderr)
        for q in list(self.esperas.values()):
            q.put({"error": {"message": "o programa fechou" + (": " + self.erros[-1][:160] if self.erros else "")}})
        self.ao_fechar()

    def _manda(self, d):
        with self.trava:
            self.p.stdin.write(json.dumps({"jsonrpc": "2.0", **d}, ensure_ascii=False) + "\n"); self.p.stdin.flush()

    def avisar(self, metodo, dados=None):
        self._manda({"method": metodo, **({"params": dados} if dados is not None else {})})

    def pedir(self, metodo, dados=None, prazo=20):
        """O resultado; RuntimeError com o que ele disse, se não deu."""
        q = queue.Queue(); i = next(self.n); self.esperas[i] = q
        if not self.vivo():
            raise RuntimeError("o programa fechou")
        self._manda({"id": i, "method": metodo, "params": dados or {}})
        try:
            r = q.get(timeout=prazo)
        except queue.Empty:
            self.esperas.pop(i, None); raise RuntimeError("não respondeu a tempo") from None
        if "error" in r:
            raise RuntimeError(str((r["error"] or {}).get("message") or r["error"])[:400])
        return r.get("result") or {}

    def vivo(self):
        return self.p.poll() is None

    def fechar(self):
        if self.vivo():                                        # o .cmd do npm abre outro programa por dentro: fecha a família
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.p.pid)], capture_output=True, creationflags=SEM_JANELA) if os.name == "nt" else self.p.kill()


class Sessao:
    """O que é igual nas três portas. `conta(dados)`: quanto esta volta gastou; `ao_limite(janelas)`: quanto da assinatura já foi."""
    letras, conta, ao_limite, provedor = 0, None, None, ""
    dona = None                                               # de qual resposta é a volta que está no ar: o resto de uma pergunta interrompida ainda chega depois que a nova nasceu
    emperrada = False                                         # não larga a pergunta antiga, ou o programa morreu: quem usa abre outra
    prazo = 25                                                # a primeira resposta destas IAs demora mais que a da sessão do Claude

    def __init__(self, modelo="", sistema=SISTEMA, pequena=False):
        self.modelo = self.quem = modelo; self.sistema, self.pequena, self.agora, self.pedidos, self.pronta, self.porque = sistema, pequena, None, 0, threading.Event(), ""

    def pedir(self, foto, texto, ao_ponto=None, prazo=1.5):
        """Manda a foto e volta na hora. A resposta anterior, se ainda vinha, não serve mais."""
        self.interromper(); r = self.agora = Resposta(foto.fator if foto and self.pequena else 1.0, ao_ponto); r.prazo = self.prazo; self.pedidos += 1; self.letras += len(texto)
        jpeg = foto and (foto.pequena if self.pequena else foto.grande); threading.Thread(target=self._tentar, args=(r, jpeg or None, texto), daemon=True).start(); return r

    def _tentar(self, r, jpeg, texto):
        try:
            self._mandar(r, jpeg, texto)
        except (RuntimeError, OSError, ValueError, KeyError, TypeError, AttributeError, http.client.HTTPException) as e:
            self._fim(r, str(e) or type(e).__name__)

    def _fim(self, r, erro="", entra=0, sai=0, guardado=0, cortada=False):
        if r.fim.is_set():
            return
        erro = self._limpo(erro); r.limite = bool(erro and ACABOU.search(erro) and not NAO_E_LIMITE.search(erro)); r.acabou(erro[:300], cortada)
        if self.conta:
            self.conta({"provedor": self.provedor, "modelo": self.modelo, "entra": entra, "sai": sai, "guardado": guardado, "ms": round(1000 * (time.perf_counter() - r.t0)), "erro": bool(erro)})

    def interromper(self):
        r = self.agora
        if r and not r.fim.is_set():
            r.largada = True; self._parar(r); r.acabou("")

    def _limpo(self, erro):
        return erro

    def _caiu(self):
        """O programa fechou no meio: quem esperava fica sabendo agora, não daqui a vinte e cinco segundos."""
        self.emperrada = True
        if self.dona and not self.dona.fim.is_set():
            self._fim(self.dona, "o programa fechou")

    def _parar(self, r):
        pass

    def vivo(self):
        return True

    def fechar(self):
        self.interromper()


def janela(minutos, usado, renova):
    """Um pedaço do limite, do jeito que se mostra: {nome, usado (0 a 100), renova (segundos)}."""
    m = int(minutos or 0); nome = {300: "5 horas", 1440: "dia", 10080: "semana"}.get(m) or ("mês" if 40000 <= m <= 45000 else f"{m // 1440} dias" if m >= 2880 else f"{m // 60} horas" if m >= 120 else f"{m} minutos" if m else "período")
    return {"nome": nome, "usado": max(0, min(100, round(float(usado or 0), 1))), "renova": int(renova or 0)}


# ── Codex ──
# só a conversa: sem terminal, sem internet, sem as ferramentas que ela instalou para programar (medido em 16/12/2026: metade do texto por pergunta)
# 17/12/2026, versão 0.178: ela ganhou ajudantes («spawn_agent»), um executor de código e leitor de imagem. `agents.enabled` tira os ajudantes; `environments` vazio, na abertura da conversa, tira o computador dela do alcance do resto (provas/trava_codex.py)
SO_CONVERSA = {"agents": {"enabled": False}, "tools": {"view_image": False}, "web_search": "disabled", "project_doc_max_bytes": 0, "mcp_servers": {}, "features": {f: False for f in ("shell_tool", "unified_exec", "apps", "plugins", "remote_plugin", "browser_use", "computer_use", "in_app_browser", "in_app_local_automation", "image_generation", "multi_agent", "goals", "hooks", "skill_search", "tool_suggest", "sleep_tool", "code_mode_host")}}
FALA = ("userMessage", "agentMessage", "reasoning", "plan", "contextCompaction")      # o que uma conversa tem; qualquer outra coisa é ferramenta


def trava_do_codex(rpc):
    """`SO_CONVERSA` e cada servidor de ferramentas que ela ligou no Codex, desligado pelo nome: `mcp_servers` vazio não desliga nenhum (medido em 16/12/2026)."""
    nomes = list(((rpc.pedir("config/read", {"includeLayers": False}).get("config") or {}).get("mcp_servers")) or {}); return {**SO_CONVERSA, "mcp_servers": {n: {"enabled": False} for n in nomes}}


def janelas_do_codex(r):
    l = r.get("rateLimits") or {}; return [janela(j.get("windowDurationMins"), j.get("usedPercent"), j.get("resetsAt")) for j in (l.get("primary"), l.get("secondary")) if j]


def versao(t):
    """«codex-cli 0.178.0-alpha.5» → (0, 178, 0, 0): a de teste vale menos que a pronta de mesmo número."""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(-)?", str(t)); return (*map(int, m.groups()[:3]), 0 if m[4] else 1) if m else (0, 0, 0, 0)


_novos = {}
LUGARES = {"codex": [("LOCALAPPDATA", "OpenAI/Codex/bin/*/codex.exe"), *(("USERPROFILE", p + "/extensions/openai.chatgpt-*/bin/*/codex.exe") for p in (".vscode", ".cursor", ".antigravity", ".antigravity-ide"))], "antigravity": [("LOCALAPPDATA", "agy/bin/agy.exe")]}


def achar_novo(programa):
    """O mais novo desta máquina: o do terminal, o que vem no aplicativo dele ou na extensão do editor, o do OpenBot. É a versão que diz quais modelos a conta oferece: com o Codex do terminal parado na 0.153, apareciam dois; com a 0.178, dez (Castro, 17/12/2026). Nada é instalado aqui."""
    quando, c = _novos.get(programa, (0, None))
    if c and time.time() - quando < 3600 and os.path.exists(c):
        return c
    from pathlib import Path
    ha = [achar(programa), *([achar("agy")] if programa == "antigravity" else [])]
    if sys.platform == "darwin":
        casa = Path.home(); ha += [str(x) for f in (f"Library/Application Support/OpenBot/provider-runtimes/{programa}/darwin-*/*/bin/{programa}", f".local/bin/{programa}") for x in casa.glob(f)] + ([c for c in ("/Applications/Codex.app/Contents/Resources/codex", "/Applications/ChatGPT.app/Contents/Resources/codex") if os.path.exists(c)] if programa == "codex" else [])
    for raiz, forma in (*LUGARES.get(programa, ()), ("APPDATA", f"OpenBot/provider-runtimes/{programa}/*/*/bin/{programa}.exe")):
        ha += [str(x) for x in Path(os.environ[raiz]).glob(forma)] if os.environ.get(raiz) else []

    def qual(c):
        try:
            return versao(subprocess.run([c, "--version"], capture_output=True, text=True, timeout=15, creationflags=SEM_JANELA, stdin=subprocess.DEVNULL).stdout)
        except (OSError, subprocess.SubprocessError):
            return 0, 0, 0, 0
    ha = list(dict.fromkeys(c for c in ha if c)); c = max(ha, key=qual) if len(ha) > 1 else next(iter(ha), None); _novos[programa] = time.time(), c; return c


achar_codex = lambda: achar_novo("codex")


def abrir_codex(ao_ouvir=lambda m, d: None):
    """O servidor do Codex, já apresentado. Quem chama fecha."""
    c = achar_codex()
    if not c:
        raise FileNotFoundError("não achei o Codex neste computador")
    rpc = Rpc([c, "app-server"], ao_ouvir, lambda m, d: {"decision": "decline"} if m.endswith("requestApproval") else None)
    try:
        rpc.pedir("initialize", {"clientInfo": {"name": "rasante", "title": "Rasante", "version": "1"}, "capabilities": {"experimentalApi": True}}); rpc.avisar("initialized"); return rpc
    except (RuntimeError, OSError):
        rpc.fechar(); raise


DIZ_CODEX = ((r"visual understanding|computer use", "Feito para ver e usar a tela"), (r"most capable", "O mais capaz"), (r"complex", "Para trabalho difícil"), (r"go-to|everyday", "Para o dia a dia"), (r"affordable|easier|simpler|fast", "O mais leve"), (r"balanced", "Equilibrado"))


def modelos_do_codex(rpc):
    """Todos, página por página, com os níveis de esforço de cada um. «ultra» e «persistent» ficam de fora: são o «max» com ajudantes e o trabalho de horas, e aqui os dois estão desligados. Dos escondidos entram só os GPT de versão (o dono os tira da vitrine, mas eles respondem); o de revisão automática e o de reserva, não."""
    saiu, todos, pagina = [], [], None
    for _ in range(9):
        r = rpc.pedir("model/list", {"includeHidden": True, "limit": 100, **({"cursor": pagina} if pagina else {})}); todos += r.get("data", []); pagina = r.get("nextCursor")
        if not pagina:
            break
    for m in todos:
        if m.get("hidden") and not re.match(r"gpt-\d", str(m.get("id"))):
            continue
        r = next((t for t in m.get("serviceTiers") or () if t.get("id") == "priority"), None); vezes = re.search(r"([\d.]+)x", str((r or {}).get("description") or ""))
        saiu.append({"id": m["id"], "nome": m.get("displayName") or m["id"], "diz": next((d for rx, d in DIZ_CODEX if re.search(rx, str(m.get("description") or ""), re.I)), ""), "grupo": "Anteriores" if m.get("hidden") or re.search(r"previous generation|legacy", str(m.get("description") or ""), re.I) else "", "padrao": bool(m.get("isDefault")), "esforcos": [e["reasoningEffort"] for e in m.get("supportedReasoningEfforts") or () if e.get("reasoningEffort") not in (None, "ultra", "persistent")], "normal": str(m.get("defaultReasoningEffort") or ""), "cego": "image" not in (m.get("inputModalities") or ("image",)),
                     **({"rapido": f"{vezes[1].replace('.', ',') + ' vezes' if vezes else 'Bem'} mais rápido. Gasta mais do seu limite."} if r else {})})
    return sorted(saiu, key=lambda m: bool(m["grupo"]))


class SessaoCodex(Sessao):
    """Uma conversa no servidor do Codex, pela assinatura dela."""
    esforco, rapido = "low", False

    def __init__(self, modelo="", sistema=SISTEMA, pequena=False, abrir=abrir_codex):
        super().__init__(modelo, sistema, pequena); self.rpc, self.abrir, self.linha, self.volta, self.livre, self.gasto = None, abrir, "", "", threading.Event(), {}; self.livre.set()
        threading.Thread(target=self._ligar, daemon=True).start()

    def _ligar(self):
        try:
            self.rpc = self.abrir(self._ouvir)
            if not self.modelo:                                # o mais leve que houver: a pessoa está esperando olhando para a tela
                ms = modelos_do_codex(self.rpc); self.modelo = self.quem = next((m["id"] for m in ms if re.search(r"luna|mini|spark|flash", m["id"])), next((m["id"] for m in ms if m["padrao"]), ms[0]["id"] if ms else ""))
            self.rpc.ao_fechar = self._caiu; self.linha = self.rpc.pedir("thread/start", {"model": self.modelo, "cwd": pasta_vazia(), "approvalPolicy": "never", "sandbox": "read-only", "environments": [], "ephemeral": True, "baseInstructions": self.sistema, "config": trava_do_codex(self.rpc)})["thread"]["id"]
        except (RuntimeError, OSError, KeyError) as e:
            self.porque = str(e) or "o Codex não abriu"
        self.pronta.set()

    def _mandar(self, r, jpeg, texto):
        if not self.pronta.wait(20) or self.porque:
            raise RuntimeError(self.porque or "o Codex não abriu a tempo")
        if not self.livre.wait(3):
            self.emperrada = True; raise RuntimeError("o Codex não largou a pergunta anterior")
        if r is not self.agora or r.fim.is_set():
            return
        self.livre.clear(); self.gasto, self.volta, self.dona = {}, "", r
        try:
            v = self.rpc.pedir("turn/start", {"threadId": self.linha, "effort": self.esforco, **({"serviceTier": "priority"} if self.rapido else {}), "input": ([{"type": "image", "url": "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()}] if jpeg else []) + [{"type": "text", "text": texto}]})
        except RuntimeError:
            self.livre.set(); raise
        self.volta = ((v.get("turn") or {}).get("id")) or self.volta
        if r.largada:
            self._parar(r)

    def _ouvir(self, m, d):
        r = self.dona
        if m == "account/rateLimits/updated":
            if self.ao_limite and (j := janelas_do_codex(d)):
                self.ao_limite(j)
            return
        if d.get("threadId") != self.linha:
            return
        if m == "turn/started":
            self.volta = (d.get("turn") or {}).get("id") or self.volta
        elif m == "thread/tokenUsage/updated":
            u = (d.get("tokenUsage") or {}).get("last") or {}; self.gasto = {"entra": u.get("inputTokens", 0), "sai": u.get("outputTokens", 0), "guardado": u.get("cachedInputTokens", 0)}
        elif m == "turn/completed":
            t = d.get("turn") or {}; e = t.get("error") or {}
            if t.get("id") and self.volta and t["id"] != self.volta:      # o fim repetido de uma volta antiga
                return
            self.livre.set()
            if r and not r.largada:
                self._fim(r, "" if t.get("status") != "failed" else f"{e.get('message') or 'o Codex não conseguiu responder'} {e.get('codexErrorInfo') or ''}".strip(), **self.gasto)
        elif r is None or r.fim.is_set():
            return
        elif m == "item/agentMessage/delta":
            r.mais(str(d.get("delta") or ""))
        elif m == "item/reasoning/summaryTextDelta":
            r.vida = time.perf_counter()
        elif m == "item/started" and (d.get("item") or {}).get("type") not in FALA:
            self._parar(r); self._fim(r, "essa IA tentou usar uma ferramenta dela em vez de responder")

    def _parar(self, r):
        if self.rpc and self.volta and not self.livre.is_set():
            def parar(volta=self.volta):
                try:
                    self.rpc.pedir("turn/interrupt", {"threadId": self.linha, "turnId": volta}, 3)
                except (RuntimeError, OSError):
                    pass
            threading.Thread(target=parar, daemon=True).start()

    def vivo(self):
        return not self.emperrada and (not self.pronta.is_set() or not self.porque and self.rpc.vivo())

    def fechar(self):
        self.interromper(); threading.Thread(target=lambda: self.pronta.wait(20) and self.rpc and self.rpc.fechar(), daemon=True).start()


# ── ACP: o protocolo aberto dos agentes de terminal ──
class SessaoACP(Sessao):
    """Um agente que fala ACP (agentclientprotocol.com). Não oferece arquivo nem terminal, e nega toda permissão que ele pedir."""
    esforco, pasta = "", None                                 # quanto pensar; a pasta em que ele trabalha (None: a vazia)

    def __init__(self, comando, modelo="", sistema=SISTEMA, pequena=False, env=None, esforco="", pasta=None):
        super().__init__(modelo, sistema, pequena); self.esforco, self.pasta = esforco, pasta; self.env, self.comando, self.rpc, self.id, self.enxerga, self.modelos, self.falou, self.livre = env, comando, None, "", True, [], False, threading.Event(); self.livre.set()
        threading.Thread(target=self._ligar, daemon=True).start()

    def _ligar(self):
        try:
            c = (achar if self.comando[0] == "opencode" else achar_novo)(self.comando[0])      # o OpenCode 2 ainda não teve a trava provada (o limite grátis acabou no meio da prova, 17/12/2026): fica o do terminal
            if not c:
                raise RuntimeError("não achei esse programa neste computador")
            self.rpc = Rpc([c, *self.comando[1:]], self._ouvir, lambda m, d: {"outcome": {"outcome": "cancelled"}} if m == "session/request_permission" else None, self.env); self.rpc.ao_fechar = self._caiu
            i = self.rpc.pedir("initialize", {"protocolVersion": 1, "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False}, "clientInfo": {"name": "rasante", "title": "Rasante", "version": "1"}}, 30)
            self.enxerga = bool(((i.get("agentCapabilities") or {}).get("promptCapabilities") or {}).get("image")); s = self.rpc.pedir("session/new", {"cwd": self.pasta or pasta_vazia(), "mcpServers": []}, 45); self.id = s["sessionId"]
            op = {o.get("category"): o for o in s.get("configOptions") or [] if isinstance(o, dict)}; por = lambda o, v: self.rpc.pedir("session/set_config_option", {"sessionId": self.id, "configId": o["id"], "value": v})
            if op.get("model"):                                # o jeito novo do protocolo: modelo e esforço são opções separadas, e os níveis mudam com o modelo
                self.modelos = [{"id": x["value"], "nome": x.get("name") or x["value"], "padrao": x["value"] == op["model"].get("currentValue")} for x in op["model"].get("options") or []]
                if self.modelo and self.modelo != op["model"].get("currentValue"):
                    n = por(op["model"], self.modelo); op.update({o.get("category"): o for o in n.get("configOptions") or [] if isinstance(o, dict)})
                if (t := op.get("thought_level")) and self.esforco in [x.get("value") for x in t.get("options") or []]:
                    por(t, self.esforco)
                self.modelo = self.quem = self.modelo or op["model"].get("currentValue") or ""; self.pronta.set(); return
            self.modelo += f"/{self.esforco}" if self.modelo and self.esforco else ""      # no jeito antigo do OpenCode, o esforço fazia parte do nome
            m = s.get("models") or {}; self.modelos = [{"id": x["modelId"], "nome": x.get("name") or x["modelId"], "padrao": x["modelId"] == m.get("currentModelId")} for x in m.get("availableModels") or []]
            if self.modelo and self.modelo != m.get("currentModelId"):
                self.rpc.pedir("session/set_model", {"sessionId": self.id, "modelId": self.modelo})
            self.modelo = self.quem = self.modelo or m.get("currentModelId") or ""
        except (RuntimeError, OSError, KeyError) as e:
            self.porque = str(e) or "não abriu"
        self.pronta.set()

    def _mandar(self, r, jpeg, texto):
        if not self.pronta.wait(45) or self.porque:
            raise RuntimeError(self.porque or "não abriu a tempo")
        if jpeg and not self.enxerga:
            raise RuntimeError("esse agente não recebe imagem: não dá para ele ver a tela")
        if not self.livre.wait(5):
            self.emperrada = True; raise RuntimeError("não largou a pergunta anterior")
        if r is not self.agora or r.fim.is_set():
            return
        self.livre.clear(); self.dona = r; antes = "" if self.falou else self.sistema + "\nNão use ferramenta nenhuma: responda só com as linhas de ação.\n\n"; self.falou = True
        try:
            v = self.rpc.pedir("session/prompt", {"sessionId": self.id, "prompt": ([{"type": "image", "mimeType": "image/jpeg", "data": base64.b64encode(jpeg).decode()}] if jpeg else []) + [{"type": "text", "text": antes + texto}]}, 120)
        finally:
            self.livre.set()
        u = v.get("usage") or (v.get("_meta") or {}).get("usage") or {}
        if not r.largada:
            self._fim(r, "" if r.dito.strip() else "respondeu vazio: escolha outro modelo para ele", cortada=v.get("stopReason") in ("max_tokens", "cancelled"), entra=u.get("inputTokens", 0) or 0, sai=u.get("outputTokens", 0) or 0, guardado=u.get("cachedReadTokens", 0) or 0)

    def _ouvir(self, m, d):
        r, u = self.dona, d.get("update") or {}
        if m != "session/update" or r is None or r.fim.is_set():
            return
        if u.get("sessionUpdate") == "agent_message_chunk":
            r.mais(str((u.get("content") or {}).get("text") or ""))
        elif u.get("sessionUpdate") == "agent_thought_chunk":
            r.vida = time.perf_counter()
        elif u.get("sessionUpdate") == "tool_call":
            self._parar(r); self._fim(r, "essa IA tentou usar uma ferramenta dela em vez de responder")

    def _parar(self, r):
        if self.rpc and self.id and not self.livre.is_set():
            try:
                self.rpc.avisar("session/cancel", {"sessionId": self.id})
            except (OSError, ValueError):
                pass

    def vivo(self):
        return not self.emperrada and (not self.pronta.is_set() or not self.porque and self.rpc.vivo())

    def fechar(self):
        self.interromper(); threading.Thread(target=lambda: self.pronta.wait(45) and self.rpc and self.rpc.fechar(), daemon=True).start()


# ── o endereço compatível com a OpenAI: OpenRouter, Ollama, LM Studio, llama.cpp, o servidor dela ──
def ligar_http(url, prazo):
    """A conexão e o começo do caminho. Sem cadeado, só dentro de casa: chave e foto da tela não viajam abertas."""
    u = urlsplit(url); casa = u.hostname or ""
    if u.scheme not in ("http", "https") or not casa or u.username or u.password:
        raise RuntimeError("esse endereço não serve: ele é como https://exemplo.com/v1")
    if u.scheme == "http" and not CASA.match(casa):
        raise RuntimeError("esse endereço não tem cadeado (https): a foto da sua tela iria aberta pela internet")
    c = http.client.HTTPSConnection(casa, u.port, timeout=prazo, context=ssl.create_default_context()) if u.scheme == "https" else http.client.HTTPConnection(casa, u.port, timeout=prazo)
    return c, u.path.rstrip("/")


def ler_http(url, caminho, chave="", prazo=6):
    """GET com resposta em JSON."""
    c, antes = ligar_http(url, prazo)
    try:
        c.request("GET", antes + caminho, headers={"Accept": "application/json", "User-Agent": "Rasante", **({"Authorization": "Bearer " + chave} if chave else {})}); r = c.getresponse(); corpo = r.read(8_000_000)
        if r.status != 200:
            raise RuntimeError(recusa(r.status, corpo))
        return json.loads(corpo)
    finally:
        c.close()


def recusa(status, corpo):
    """O que dizer quando o endereço não aceita. O código vai junto: é por ele que se sabe que o limite acabou."""
    try:
        e = json.loads(corpo); e = e.get("error", e) if isinstance(e, dict) else e; t = str(e.get("message") if isinstance(e, dict) else e)[:200]
    except ValueError:
        t = ""
    return {401: "a chave não foi aceita", 403: "a chave não tem permissão para isso", 404: "não há esse modelo nesse endereço"}.get(status, f"o provedor respondeu {status}") + (f": {t}" if t else "")


class SessaoHTTP(Sessao):
    """`/chat/completions`, com a resposta chegando aos poucos. A conversa mora aqui; foto, só a da tela de agora (as antigas não dizem mais nada e custam caro)."""
    esforco, rapido, ajustes = "", False, "openai"            # quanto pensar; o mais depressa possível; de que jeito se pede isso nesse endereço
    VOLTAS = 12                                               # quantas perguntas e respostas antigas vão junto

    def __init__(self, url, modelo, chave="", sistema=SISTEMA, pequena=False):
        super().__init__(modelo, sistema, pequena); self.url, self.chave, self.antes, self.con = url, chave, [], None; self.pronta.set()

    def _limpo(self, erro):
        return erro.replace(self.chave, "•••") if self.chave else erro

    def _mandar(self, r, jpeg, texto):
        if not self.modelo:
            raise RuntimeError("falta escolher o modelo")
        c, antes = ligar_http(self.url, self.prazo); r.con = c; foto = [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()}}] if jpeg else []
        corpo = {"model": self.modelo, "stream": True, "max_tokens": 4000, "temperature": 0, "stream_options": {"include_usage": True}, "messages": [{"role": "system", "content": self.sistema}, *self.antes[-2 * self.VOLTAS:], {"role": "user", "content": foto + [{"type": "text", "text": texto}]}]}
        if self.ajustes == "openrouter":
            corpo.update(**({"reasoning": {"enabled": False} if self.esforco == "none" else {"effort": self.esforco}} if self.esforco else {}), **({"provider": {"sort": "throughput"}} if self.rapido else {}))
        elif self.esforco:
            corpo["reasoning_effort"] = self.esforco
        cabeca = {"Content-Type": "application/json", "Accept": "text/event-stream", "User-Agent": "Rasante", "X-Title": "Rasante", **({"Authorization": "Bearer " + self.chave} if self.chave else {})}
        try:
            try:
                c.request("POST", antes + "/chat/completions", json.dumps(corpo, ensure_ascii=False).encode(), cabeca); h = c.getresponse()
            except (ConnectionRefusedError, socket.gaierror):
                raise RuntimeError("esse provedor não está ligado ou o endereço está errado") from None
            if h.status == 400:                                # nem todo servidor aceita os ajustes finos: pede de novo só com o essencial
                h.read(); c.close(); c, antes = ligar_http(self.url, self.prazo); r.con = c
                for k in ("max_tokens", "temperature", "stream_options", "reasoning", "reasoning_effort", "provider"):
                    corpo.pop(k, None)
                c.request("POST", antes + "/chat/completions", json.dumps(corpo, ensure_ascii=False).encode(), cabeca); h = c.getresponse()
            if h.status != 200:
                raise RuntimeError(recusa(h.status, h.read(20000)))
            u, inteira, parou = {}, False, ""
            if "json" in (h.getheader("Content-Type") or ""):      # servidor que ignora o «aos poucos» e responde de uma vez
                d = json.loads(h.read(4_000_000)); e = (d.get("choices") or [{}])[0]; r.mais(str((e.get("message") or {}).get("content") or "")); u, inteira, parou = d.get("usage") or {}, True, e.get("finish_reason") or ""
            for linha in h:
                if r.largada:
                    return
                l = linha.decode("utf-8", "replace").strip()
                if l.startswith("data:") and l[5:].strip() == "[DONE]":
                    inteira = True; break
                if not l.startswith("data:"):
                    continue
                d = json.loads(l[5:]); u = d.get("usage") or u
                if d.get("error"):
                    raise RuntimeError(str((d["error"] or {}).get("message") if isinstance(d["error"], dict) else d["error"])[:300])
                for e in d.get("choices") or ():
                    if e.get("finish_reason"):
                        inteira, parou = True, e["finish_reason"]
                    t = (e.get("delta") or {}).get("content") or ""
                    r.mais(t) if t else setattr(r, "vida", time.perf_counter())      # IA que pensa antes de falar: está viva
        except (OSError, http.client.HTTPException, ValueError) as e:
            if r.largada:                   # fomos nós que desligamos
                return
            raise RuntimeError("a conexão caiu" if not isinstance(e, TimeoutError) else "não respondeu a tempo") from None
        finally:
            c.close()
        if not inteira and r.dito.strip() and not r.dito.endswith("\n"):                     # fechou sem dizer que tinha acabado: a última linha pode estar pela metade
            raise RuntimeError("a conexão caiu no meio da resposta")
        if r.dito.strip():
            self.antes += [{"role": "user", "content": texto}, {"role": "assistant", "content": r.dito}]
        self._fim(r, "" if r.dito.strip() else "respondeu vazio: talvez esse modelo não enxergue imagem", cortada=parou == "length", entra=u.get("prompt_tokens", 0) or 0, sai=u.get("completion_tokens", 0) or 0, guardado=(u.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0)

    def _parar(self, r):
        if c := getattr(r, "con", None):
            threading.Thread(target=c.close, daemon=True).start()
