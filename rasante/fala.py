"""A voz do Rasante (a dela é com `vozes.py`). Três origens: as vozes que já vêm no computador, um modelo aberto que roda aqui mesmo (Supertonic 3, dez vozes, sem internet) e a ElevenLabs, com a chave dela.
O som é feito aqui e tocado na tela (`canal`, mensagens «falar»): assim a onda segue o som de verdade, e o ouvido sabe quando se calar para não se ouvir."""
import base64, collections, hashlib, json, os, queue, re, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request, wave
from pathlib import Path
import numpy as np
from .travas import liso

MAC, TAXA = sys.platform == "darwin", 22050


# ── do texto da tela para o que se diz ──
U = "zero um dois três quatro cinco seis sete oito nove dez onze doze treze catorze quinze dezesseis dezessete dezoito dezenove".split()
D, C = "  vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split(" "), " cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos".split(" ")
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()


def extenso(n, fem=False):
    """1234 → «mil duzentos e trinta e quatro». `fem`: horas, pessoas («duas», «duzentas»)."""
    n = int(n)
    if n < 0:
        return "menos " + extenso(-n, fem)
    g = lambda t: re.sub(r"entos\b", "entas", re.sub(r"\bdois\b", "duas", re.sub(r"\bum\b", "uma", t))) if fem else t
    if n < 20:
        return g(U[n])
    if n < 100:
        return g(D[n // 10] + (" e " + U[n % 10] if n % 10 else ""))
    if n < 1000:
        return "cem" if n == 100 else g(C[n // 100]) + (" e " + extenso(n % 100, fem) if n % 100 else "")
    for v, um_, mais in ((10 ** 9, "bilhão", "bilhões"), (10 ** 6, "milhão", "milhões"), (1000, "", "mil")):
        if n >= v:
            a, r = divmod(n, v); cab = "mil" if v == 1000 and a == 1 else f"{extenso(a, fem and v == 1000)} {um_ if a == 1 else mais}"
            return cab + ((" e " if r < 101 or r < 1000 and r % 100 == 0 else " ") + extenso(r, fem) if r else "")


def _dinheiro(m):
    i, c = int(re.sub(r"\D", "", m[1]) or 0), int((m[2] or "0").ljust(2, "0")[:2]); r = f"{extenso(i)} {'de ' if i >= 10 ** 6 and i % 10 ** 6 == 0 else ''}{'real' if i == 1 else 'reais'}" if i or not c else ""
    return r + (" e " if r and c else "") + (f"{extenso(c)} {'centavo' if c == 1 else 'centavos'}" if c else "")


def _data(m):
    d, mes, a = int(m[1]), int(m[2]), m[3]
    return m[0] if not 1 <= d <= 31 or not 1 <= mes <= 12 else f"{'primeiro' if d == 1 else extenso(d)} de {MESES[mes - 1]}" + (f" de {extenso(int(a) + (2000 if len(a) == 2 else 0))}" if a else "")


def _hora(m):
    h, mi = int(m[1]), int(m[2] or 0)
    return m[0] if h > 24 or mi > 59 else extenso(h, True) + (" horas" if not mi and h > 1 else " hora" if not mi else "") + (" e meia" if mi == 30 else f" e {extenso(mi)}" if mi else "")


def dizivel(texto, numeros=True):
    """O texto como se fala: sem marcas, sem endereço comprido, e com os números por extenso (a voz aberta tropeça neles; as do sistema sabem ler, mas leem «9h30» letra por letra)."""
    t = re.sub(r"```.*?```", " ", str(texto or ""), flags=re.S); t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t); t = re.sub(r"https?://(?:www\.)?([^/\s?#)]+)\S*", lambda m: m[1].replace(".", " ponto "), t)
    t = re.sub(r"(?m)^\s*(?:[-*•]|#{1,6}|>)\s+", "", t); t = re.sub(r"(?m)^\s*\|?[\s|:-]+\|?\s*$", "", t); t = re.sub(r"(?m)^[ \t]*\|[ \t]*|[ \t]*\|[ \t]*$", "", t); t = re.sub(r"[ \t]*\|[ \t]*", ", ", t); t = re.sub(r"[*_`#]|[«»“”]", "", t).replace("|", ", ").replace("…", "."); t = re.sub(r"(?<=\w)\s*/\s*(?=[^\W\d])", " ou ", t)
    t = re.sub(r"[\U0001f000-\U0001ffff☀-➿]", "", t); t = re.sub(r"\s*[—–]\s*", ", ", t); t = re.sub(r"[ \t]*\n+[ \t]*", lambda m: "\n", t); t = re.sub(r"(?m)([^\s.!?:;,])$", r"\1.", t); t = re.sub(r"\bCtrl\b", "Control", t); t = re.sub(r"(?<=\w)\s*\+\s*(?=\w)", " mais ", t)
    if numeros:
        t = re.sub(r"R\$\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?", _dinheiro, t); t = re.sub(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{4}|\d{2}))?\b", _data, t); t = re.sub(r"\b(\d{1,2})(?:h|:(?=\d\d\b))(\d{2})?(?:min)?\b", _hora, t)
        t = re.sub(r"\b1º", "primeiro", t); t = re.sub(r"\b1ª", "primeira", t); t = re.sub(r"(?<=\d)[ºª]", "", t); t = re.sub(r"(?<=\d)\s*%", " por cento", t); t = re.sub(r"(?<=\d)\s*m²", " metros quadrados", t); t = re.sub(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+)(?![\d.])", lambda m: m[1].replace(".", ""), t)
        t = re.sub(r"\b(\d{1,12}),(\d{1,4})\b", lambda m: f"{extenso(m[1])} vírgula {' '.join(['zero'] * (len(m[2]) - len(m[2].lstrip('0'))))} {extenso(m[2]) if int(m[2]) else ''}".rstrip(), t); t = re.sub(r"\d{13,}|\b0\d+", lambda m: " ".join(U[int(c)] for c in m[0]), t); t = re.sub(r"\d+", lambda m: extenso(m[0]), t)
    return re.sub(r"[ \t]+", " ", t).strip()


def frases(texto, maximo=220, junta=60):
    """Pedaços que se dizem de um fôlego: o primeiro já toca enquanto os outros ficam prontos."""
    r = []
    for s in re.split(r"(?<=[.!?:;])\s+|\n+", texto):
        while len(s) > maximo:
            i = max(s.rfind(", ", 0, maximo), s.rfind(" ", 0, maximo)); i = i if i > 40 else maximo; r.append(s[:i].strip(" ,")); s = s[i:].strip(" ,")
        if s.strip():
            r[-1:] = [r[-1] + " " + s.strip()] if r and len(r[-1]) + len(s) < junta else [*r[-1:], s.strip()]
    return r


# ── o que ele diz depois de agir ──
DELAS = set("agenda calculadora netflix amazon wikipedia camera loja galeria play store app store calendly lixeira steam planilha caixa biblioteca".split())
SEGUE = ("Qual é o próximo passo?", "O que mais?", "Pode pedir a próxima coisa.", "E agora?")
MEXEU = re.compile(r"^(?:rolei|apertei|arrastei|esperei|desenhei|apaguei os|trouxe|copiei|minimizei|fechei|abri o diario)")


def _com_artigo(nome):
    n = nome.strip(" .«»"); return f"{'a' if liso(n) in DELAS or liso(n).split(' ')[0] in ('minha', 'loja', 'pasta', 'planilha', 'agenda') else 'o'} {n}"


def do_feito(feitos, vez=0, tudo=False):
    """«Abri o Opera para você. Qual é o próximo passo?», do que foi feito de verdade. `tudo`: quem não vê a tela ouve também o que só mexeu nela."""
    ab = [m[1] for f in feitos if (m := re.match(r"abri (?!o di[aá]rio)(.+?)(?:, com a confirmação dela)?$", f))]; cl = [m[1] for f in feitos if (m := re.match(r"cliquei em «(.+?)»", f))]; segue = SEGUE[vez % len(SEGUE)]
    if ab:
        l = [_com_artigo(x) for x in dict.fromkeys(ab)]; return f"Abri {', '.join(l[:-1]) + ' e ' + l[-1] if len(l) > 1 else l[0]} para você. {segue}"
    if cl:
        return f"Cliquei em {cl[-1]}. {segue}"
    if any(f.startswith("digitei") for f in feitos):
        return f"Escrevi. {segue}"
    ultimo = next((f for f in reversed(feitos) if f), "")
    return f"{ultimo[0].upper()}{ultimo[1:].split(':')[0]}." if ultimo and (tudo or not MEXEU.match(liso(ultimo))) else ""


# ── as vozes que já vêm no computador ──
class DoWindows:
    """As do Windows, pelo SAPI: as de mesa e as «OneCore» (Maria, Daniel)."""

    def __init__(self):
        import clr, System                                     # noqa: F401  (o mesmo .NET que lê as janelas)
        from System import Activator, Array, Int32, Object, Type
        from System.Reflection import BindingFlags as B
        self.i32 = Int32; cria = lambda p: Activator.CreateInstance(Type.GetTypeFromProgID(p)); inv = lambda f: lambda o, n, *a: o.GetType().InvokeMember(n, f, None, o, Array[Object](list(a)))
        self.cria, self.ler, self.chamar, self.por, self.tok = cria, inv(B.GetProperty), inv(B.InvokeMethod), inv(B.SetProperty), {}
        for onde in (r"Speech_OneCore", r"Speech"):
            try:
                c = cria("SAPI.SpObjectTokenCategory"); self.chamar(c, "SetId", rf"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\{onde}\Voices", False); ts = self.chamar(c, "EnumerateTokens")
                for i in range(self.ler(ts, "Count")):
                    t = self.chamar(ts, "Item", i); d = str(self.chamar(t, "GetDescription")); n = re.sub(r"^Microsoft | Desktop\b| - .*$", "", d).strip(); lingua = {"416": "pt-BR", "816": "pt-PT"}.get(str(self.chamar(t, "GetAttribute", "Language")).split(";")[0], "")
                    self.tok.setdefault(n, (t, lingua, "feminina" if str(self.chamar(t, "GetAttribute", "Gender")) == "Female" else "masculina"))
            except Exception as e:                             # uma categoria que esta máquina não tem
                print("vozes do Windows:", onde, type(e).__name__, file=sys.stderr)
        self.v = cria("SAPI.SpVoice")

    def lista(self):
        return [{"id": f"sistema:{n}", "nome": n, "diz": f"{g}, do Windows", "lingua": l, "de": "sistema"} for n, (_, l, g) in self.tok.items()]

    def fazer(self, nome, texto, rapidez):
        t = self.tok.get(nome)
        if not t:
            raise RuntimeError("essa voz não está mais neste computador")
        m = self.cria("SAPI.SpMemoryStream"); self.por(self.ler(m, "Format"), "Type", self.i32(22)); self.por(self.v, "Voice", t[0]); self.por(self.v, "AudioOutputStream", m); self.por(self.v, "Rate", self.i32(round(max(-10, min(10, 10 * np.log(rapidez) / np.log(3))))))
        self.chamar(self.v, "Speak", texto, self.i32(16)); return np.frombuffer(bytes(self.chamar(m, "GetData")), "<i2"), TAXA      # 16: o texto não é XML


class DoMac:
    """As do Mac, pelo `say`. A Luciana já vem; as «aprimoradas» que a pessoa baixar aparecem sozinhas."""

    def __init__(self):
        self.vs = [(m[1].strip(), m[2].replace("_", "-")) for l in subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=20).stdout.splitlines() if (m := re.match(r"(.+?)\s+([a-z]{2}[_-][A-Z]{2})\b", l))]

    def lista(self):
        return [{"id": f"sistema:{n}", "nome": re.sub(r"\s*\(.*\)$", "", n), "diz": "do Mac" + (", aprimorada" if re.search(r"enhanced|premium|aprimorad", n, re.I) else ""), "lingua": l, "de": "sistema"} for n, l in self.vs]

    def fazer(self, nome, texto, rapidez):
        f = os.path.join(tempfile.gettempdir(), f"rasante-fala-{os.getpid()}.wav"); r = subprocess.run(["say", "-v", nome, "-r", str(round(178 * rapidez)), "-o", f, f"--data-format=LEI16@{TAXA}", "-f", "-"], input=texto, text=True, capture_output=True, timeout=60)
        if r.returncode:
            raise RuntimeError(r.stderr.strip()[:120] or "o Mac não fez a voz")
        with wave.open(f) as w:
            return np.frombuffer(w.readframes(w.getnframes()), "<i2"), w.getframerate()


# ── a voz aberta que roda aqui ──
class Aberta:
    """Supertonic 3 (Supertone, pesos Open RAIL-M, maio de 2026): 383 MB, dez vozes em português, só processador. Os arquivos vêm da página oficial, numa versão fixa, e cada um é conferido."""
    NOME, MB, DE = "Supertonic 3", 383, "https://huggingface.co/Supertone/supertonic-3/resolve/3cadd1ee6394adea1bd021217a0e650ede09a323/"
    VOZES = {"F1": "Andorinha", "F2": "Garça", "F3": "Arara", "F4": "Sabiá", "F5": "Coruja", "M1": "Gavião", "M2": "Falcão", "M3": "Tucano", "M4": "Albatroz", "M5": "Condor"}
    ARQUIVOS = {"LICENSE": "0d944a9110fed9a9602d60e0423a272903e7bd21ab060490774efc77c2275e9f", "onnx/duration_predictor.onnx": "c3eb91414d5ff8a7a239b7fe9e34e7e2bf8a8140d8375ffb14718b1c639325db", "onnx/text_encoder.onnx": "c7befd5ea8c3119769e8a6c1486c4edc6a3bc8365c67621c881bbb774b9902ff", "onnx/tts.json": "42078d3aef1cd43ab43021f3c54f47d2d75ceb4e75f627f118890128b06a0d09",
                "onnx/unicode_indexer.json": "9bf7346e43883a81f8645c81224f786d43c5b57f3641f6e7671a7d6c493cb24f", "onnx/vector_estimator.onnx": "883ac868ea0275ef0e991524dc64f16b3c0376efd7c320af6b53f5b780d7c61c", "onnx/vocoder.onnx": "085de76dd8e8d5836d6ca66826601f615939218f90e519f70ee8a36ed2a4c4ba",
                "voice_styles/F1.json": "bbdec6ee00231c2c742ad05483df5334cab3b52fda3ba38e6a07059c4563dbc2", "voice_styles/F2.json": "7c722c6a72707b1a77f035d67f0d1351ba187738e06f7683e8c72b1df3477fc6", "voice_styles/F3.json": "12f6ef2573baa2defa1128069cb59f203e3ab67c92af77b42df8a0e3a2f7c6ab", "voice_styles/F4.json": "c2fa764c1225a76dfc3e2c73e8aa4f70d9ee48793860eb34c295fff01c2e032b",
                "voice_styles/F5.json": "45966e73316415626cf41a7d1c6f3b4c70dbc1ba2bee5c1978ef0ce33244fc8d", "voice_styles/M1.json": "e35604687f5d23694b8e91593a93eec0e4eca6c0b02bb8ed69139ab2ea6b0a5b", "voice_styles/M2.json": "b76cbf62bac707c710cf0ae5aba5e31eea1a6339a9734bfae33ab98499534a50", "voice_styles/M3.json": "ea1ac35ccb91b0d7ecad533a2fbd0eec10c91513d8951e3b25fbba99954e159b",
                "voice_styles/M4.json": "ca8eefad4fcd989c9379032ff3e50738adc547eeb5e221b82593a6d7b3bac303", "voice_styles/M5.json": "dd22b92740314321f8ae11c5e87f8dd60d060f15dd3a632b5adf77f471f77af2"}
    PASSOS = 6

    def __init__(self, pasta):
        self.pasta, self.s, self.estilos = Path(pasta), None, {}

    def tem(self):
        return all((self.pasta / f).exists() for f in self.ARQUIVOS)

    def lista(self):
        return [{"id": f"aberta:{k}", "nome": n, "diz": f"{'feminina' if k[0] == 'F' else 'masculina'}, {self.NOME}, roda aqui", "lingua": "pt", "de": "aberta"} for k, n in self.VOZES.items()] if self.tem() else []

    def baixar(self, andou=lambda p: None, parar=lambda: False, abrir=urllib.request.urlopen):
        """Baixa o que falta, conferindo cada arquivo. Parou no meio? O que já chegou inteiro não se baixa de novo."""
        feito, total = 0, self.MB * 2 ** 20
        for f, soma in self.ARQUIVOS.items():
            d = self.pasta / f; d.parent.mkdir(parents=True, exist_ok=True)
            if d.exists():
                feito += d.stat().st_size; continue
            h, p = hashlib.sha256(), d.with_name(d.name + ".parte")
            with abrir(urllib.request.Request(self.DE + f, headers={"User-Agent": "Rasante"}), timeout=30) as r, open(p, "wb") as s:
                while b := r.read(1 << 18):
                    if parar():
                        raise RuntimeError("parado")
                    s.write(b); h.update(b); feito += len(b); andou(min(99, round(100 * feito / total)))
            if h.hexdigest() != soma:
                p.unlink(missing_ok=True); raise RuntimeError("um arquivo da voz chegou diferente do original; tente de novo")
            os.replace(p, d)
        andou(100)

    def _abrir(self):
        if self.s is None:
            import onnxruntime as ort
            o = ort.SessionOptions(); o.intra_op_num_threads = min(6, max(2, (os.cpu_count() or 4) // 2)); o.log_severity_level = 3      # com 12 fica dez vezes mais lento: entram os núcleos fracos (medido em 17/12/2026)
            self.s = {k: ort.InferenceSession(str(self.pasta / "onnx" / f"{k}.onnx"), o, providers=["CPUExecutionProvider"]) for k in ("duration_predictor", "text_encoder", "vector_estimator", "vocoder")}
            self.c = json.loads((self.pasta / "onnx" / "tts.json").read_text(encoding="utf-8")); self.letras = json.loads((self.pasta / "onnx" / "unicode_indexer.json").read_text(encoding="utf-8"))

    def _estilo(self, v):
        if v not in self.estilos:
            j = json.loads((self.pasta / "voice_styles" / f"{v}.json").read_text(encoding="utf-8")); self.estilos[v] = [np.array(j[k]["data"], np.float32).reshape(1, *j[k]["dims"][1:]) for k in ("style_ttl", "style_dp")]
        return self.estilos[v]

    def fazer(self, nome, texto, rapidez):
        """O caminho do modelo: letras → quanto dura → um ruído que vai virando voz, passo a passo → som."""
        import unicodedata
        self._abrir(); t = unicodedata.normalize("NFKD", texto); t = "".join(c for c in t if ord(c) < len(self.letras) and self.letras[ord(c)] >= 0); t = t if re.search(r"[.!?;:,]$", t) else t + "."
        ids = np.array([[self.letras[ord(c)] for c in f"<pt>{t}</pt>"]], np.int64); masc = np.ones((1, 1, ids.shape[1]), np.float32); ttl, dp = self._estilo(nome); a, l = self.c["ae"], self.c["ttl"]
        dura = self.s["duration_predictor"].run(None, {"text_ids": ids, "style_dp": dp, "text_mask": masc})[0] / (1.05 * rapidez); emb = self.s["text_encoder"].run(None, {"text_ids": ids, "style_ttl": ttl, "text_mask": masc})[0]
        n = int(np.ceil(float(dura[0]) * a["sample_rate"] / (a["base_chunk_size"] * l["chunk_compress_factor"]))); x, ml = np.random.default_rng(7).standard_normal((1, l["latent_dim"] * l["chunk_compress_factor"], n)).astype(np.float32), np.ones((1, 1, n), np.float32)
        for i in range(self.PASSOS):
            x = self.s["vector_estimator"].run(None, {"noisy_latent": x, "text_emb": emb, "style_ttl": ttl, "text_mask": masc, "latent_mask": ml, "current_step": np.array([i], np.float32), "total_step": np.array([self.PASSOS], np.float32)})[0]
        w = self.s["vocoder"].run(None, {"latent": x})[0].reshape(-1)[:int(a["sample_rate"] * float(dura[0]))]; w = w[:len(w) // 2 * 2].reshape(-1, 2).mean(1); return (np.clip(w * min(1.6, .85 / max(float(np.abs(w).max()), 1e-3)), -1, 1) * 32767).astype("<i2"), a["sample_rate"] // 2


# ── de fora: com a chave dela ──
class ElevenLabs:
    URL = "https://api.elevenlabs.io/v1/"

    def __init__(self, chave, abrir=urllib.request.urlopen):
        self.chave, self.abrir = chave, abrir

    def _pedir(self, caminho, corpo=None):
        r = urllib.request.Request(self.URL + caminho, json.dumps(corpo).encode() if corpo else None, {"xi-api-key": self.chave, "Content-Type": "application/json", "User-Agent": "Rasante"})
        try:
            with self.abrir(r, timeout=20) as s:
                return s.read()
        except urllib.error.HTTPError as e:
            raise RuntimeError({401: "a ElevenLabs não aceitou a chave", 402: "acabou o crédito da ElevenLabs", 429: "a ElevenLabs pediu para esperar um pouco"}.get(e.code, f"a ElevenLabs respondeu {e.code}")) from None

    def lista(self):
        return [{"id": f"elevenlabs:{v['voice_id']}", "nome": str(v.get("name") or "")[:60], "diz": ", ".join(x for x in ({"female": "feminina", "male": "masculina"}.get((v.get("labels") or {}).get("gender"), ""), "ElevenLabs, gasta seu crédito") if x), "lingua": "pt", "de": "elevenlabs"} for v in json.loads(self._pedir("voices")).get("voices", []) if re.fullmatch(r"\w{6,40}", str(v.get("voice_id")))]

    def fazer(self, nome, texto, rapidez):
        return np.frombuffer(self._pedir(f"text-to-speech/{nome}?output_format=pcm_{TAXA}", {"text": texto, "model_id": "eleven_flash_v2_5", "language_code": "pt", "voice_settings": {"speed": max(.7, min(1.2, rapidez))}}), "<i2"), TAXA


class DaCasa:
    """Um servidor de voz aberto que ela já roda neste computador (Kokoro e outros que falam a língua da OpenAI)."""
    PORTAS = (8880, 8000)

    def __init__(self, abrir=urllib.request.urlopen):
        self.abrir, self.url = abrir, ""

    def lista(self):
        for p in self.PORTAS:
            try:
                with self.abrir(f"http://127.0.0.1:{p}/v1/audio/voices", timeout=.4) as r:
                    vs = json.loads(r.read()); vs = vs.get("voices", []) if isinstance(vs, dict) else vs; self.url = f"http://127.0.0.1:{p}/v1/audio/speech"; n = [v if isinstance(v, str) else str(v.get("id") or v.get("name")) for v in vs]
                    return [{"id": f"casa:{v}", "nome": v, "diz": "do seu servidor de voz", "lingua": "pt", "de": "casa"} for v in n if re.match(r"p[fm]_|.*(?:pt|port)", v, re.I)] or [{"id": f"casa:{v}", "nome": v, "diz": "do seu servidor de voz", "lingua": "", "de": "casa"} for v in n[:12]]
            except (OSError, ValueError, AttributeError):
                pass
        return []

    def fazer(self, nome, texto, rapidez):
        self.url or self.lista()
        if not self.url:
            raise RuntimeError("o seu servidor de voz não está ligado")
        with self.abrir(urllib.request.Request(self.url, json.dumps({"model": "kokoro", "voice": nome, "input": texto, "response_format": "wav", "speed": rapidez}).encode(), {"Content-Type": "application/json"}), timeout=60) as r:
            b = r.read(); i = b.find(b"data"); return np.frombuffer(b[i + 8:][:(len(b) - i - 8) // 2 * 2], "<i2"), int.from_bytes(b[24:28], "little")


OFERECE = re.compile(r"\b(?:quer que eu|posso (?:ajudar|fazer)|o que mais|mais alguma|algo mais|qual (?:e )?o proximo|deseja|se quiser|me (?:avise|diga|fale)|estou (?:aqui|a disposicao)|e so (?:pedir|falar)|pode pedir)\b")


def curta(texto, letras=100):
    """O que se diz em voz alta: uma frase, e só. O resto está escrito na tela. Castro, 18/12/2026: «sempre resumo coisa breve»; oferta de ajuda e «qual é o próximo passo?» não se dizem."""
    f = [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", dizivel(texto, False)) if x.strip()]; f = [x for x in f if not OFERECE.search(liso(x))]
    if not f:
        return ""
    t = f[0]
    if len(t) > letras:
        i = max(t.rfind(c, 0, letras) for c in (", ", "; ", ": ")); i = i if i > 35 else t.rfind(" ", 0, letras); t = t[:i].rstrip(" ,;:") + "."
    return t


class PorCima:
    """Ela falou enquanto ele falava? A voz dele sai da caixa de som e volta pelo microfone: só a DELA, conhecida pelo cadastro, corta a fala. Devolve o som do que ela já disse, ou None."""
    LIMITE, TEM = .42, 26000                                   # a nota de quem não é ela fica até 0,33 (`vozes.py`); guarda 1,6 s

    def __init__(self, nota, gente, calar):
        self.nota, self.gente, self.calar, self.buf, self.n, self.voz = nota, gente, calar, np.zeros(0, np.float32), 0, 0

    def __call__(self, b):
        self.buf, self.n, self.voz = np.concatenate([self.buf, b])[-self.TEM:], self.n + 1, min(80, self.voz + 1) if self.gente(b) >= .5 else max(0, self.voz - 2)
        if self.voz < 35 or self.n % 15 or (self.nota(self.buf[-17600:]) or 0) < self.LIMITE:
            return None
        self.calar(); b, self.buf, self.voz = self.buf, np.zeros(0, np.float32), 0; return b


class Boca:
    """Uma fila de coisas a dizer, uma voz por vez. `enviar(tipo, **k)` é o canal; `cfg()` devolve os ajustes de agora."""

    def __init__(self, enviar, cfg=dict, abrir=urllib.request.urlopen):
        self.enviar, self.cfg, self.abrir = enviar, cfg, abrir; self.fila, self.linha, self.n, self.corta, self.trava = queue.Queue(), None, 0, 0, threading.RLock()
        self.ate, self.vivas, self.fim, self.guarda, self.do_sistema, self.abertas, self.casa, self._parar, self.caiu = 0.0, set(), {}, collections.OrderedDict(), None, None, DaCasa(abrir), False, ""

    # quem fala
    def pasta(self):
        return Path(os.environ.get("RASANTE_VOZ_ABERTA") or Path(self.cfg().get("pasta") or tempfile.gettempdir()) / "vozes" / "supertonic-3")

    def sistema(self):
        if self.do_sistema is None:
            self.do_sistema = (DoMac if MAC else DoWindows)()
        return self.do_sistema

    def aberta(self):
        if self.abertas is None or self.abertas.pasta != self.pasta():
            self.abertas = Aberta(self.pasta())
        return self.abertas

    def eleven(self):
        c = str((self.cfg().get("chaves") or {}).get("elevenlabs") or ""); return ElevenLabs(c, self.abrir) if c else None

    def lista(self):
        """Tudo o que dá para usar agora, e o que dá para baixar ou ligar. Uma origem que falha não esconde as outras."""
        r = {"vozes": [], "erros": {}, "aberta": {"nome": Aberta.NOME, "mb": Aberta.MB, "tem": self.aberta().tem()}, "elevenlabs": bool(self.eleven()), "padrao": ""}
        for nome, f in (("sistema", lambda: self.sistema().lista()), ("aberta", self.aberta().lista), ("casa", self.casa.lista), ("elevenlabs", lambda: self.eleven().lista() if self.eleven() else [])):
            try:
                r["vozes"] += f()
            except Exception as e:
                r["erros"][nome] = str(e)[:160] or type(e).__name__
        r["vozes"].sort(key=lambda v: (not v["lingua"].startswith("pt"), v["lingua"] != "pt-BR" and v["de"] == "sistema")); r["padrao"] = self.padrao(); return r

    def padrao(self):
        """A voz de quem não escolheu nenhuma: a do sistema em português daqui; sem ela, a aberta, se já está baixada; sem nada em português, a que houver."""
        try:
            l = self.sistema().lista()
        except Exception as e:                                 # sem vozes no sistema
            print("vozes do sistema:", type(e).__name__, file=sys.stderr); l = []
        p = [v for v in l if v["lingua"] == "pt-BR"] or [v for v in l if v["lingua"].startswith("pt")]; p.sort(key=lambda v: ("aprimorada" not in v["diz"], v["nome"] not in ("Maria", "Luciana")))
        return (p or ([{"id": "aberta:F1"}] if self.aberta().tem() else l) or [{"id": ""}])[0]["id"]

    def _som(self, voz, texto, rapidez):
        k = voz, round(rapidez, 2), texto
        if k in self.guarda:
            self.guarda.move_to_end(k); return self.guarda[k]
        de, _, nome = voz.partition(":"); q = {"sistema": self.sistema, "aberta": self.aberta, "casa": lambda: self.casa, "elevenlabs": self.eleven}.get(de, lambda: None)()
        if not q:
            raise RuntimeError("essa voz não está ligada")
        s = q.fazer(nome, dizivel(texto, de != "elevenlabs"), rapidez)
        if len(texto) <= 110:
            self.guarda[k] = s
            while len(self.guarda) > 80:
                self.guarda.popitem(last=False)
        return s

    # o que se pede a ela
    def dizer(self, texto, onde="camada", voz="", rapidez=0):
        """Põe na fila e devolve o número da fala. `espere(numero)` espera ela acabar de tocar."""
        with self.trava:
            self.disse = [*self.disse[-3:], (time.time(), set(re.findall(r"[a-z0-9]{3,}", liso(texto))))]; self.n += 1; n = self.n; self.vivas.add(n); self.fim[n] = threading.Event(); self.fila.put((n, str(texto or "")[:6000], onde, voz, rapidez))
            for velho in [k for k in self.fim if k < n - 40]:
                self.fim.pop(velho)
            if not self.linha or not self.linha.is_alive():
                self.linha = threading.Thread(target=self._trabalhar, daemon=True); self.linha.start()
        return n

    def espere(self, n, prazo=60):
        e = self.fim.get(n); return not e or e.wait(prazo)

    def calar(self):
        """Ela mandou parar, ou começou a falar: silêncio na hora, e o que estava na fila não se diz mais."""
        with self.trava:
            falava = self.falando(); self.corta = self.n; self.ate = 0.0
            for e in self.fim.values():
                e.set()
        if falava:
            self.enviar("calar")

    disse = []

    def repete(self, texto, prazo=12):
        """Isto é o que ele mesmo acabou de dizer, ouvido de volta? Só para frase de três palavras ou mais, quase toda com as palavras dele: o «sim» e o «abre» dela nunca são eco."""
        p = re.findall(r"[a-z0-9]{3,}", liso(texto)); return len(p) >= 3 and any(time.time() - t < prazo + len(d) * .5 and sum(x in d for x in p) >= .8 * len(p) for t, d in self.disse)

    def tocou(self, n):
        """A tela acabou de tocar a fala `n`."""
        self.vivas.discard(n)
        if n == self.n:
            self.ate = min(self.ate, time.time() + .25)
        if e := self.fim.get(n):
            e.set()

    def falando(self):
        return any(n > self.corta for n in tuple(self.vivas)) or time.time() < self.ate

    def _trabalhar(self):
        while True:
            n, texto, onde, voz, rapidez = self.fila.get()
            try:
                self._uma(n, texto, onde, voz, rapidez)
            except Exception as e:                             # a fala é um bônus: nunca derruba o motor
                print("fala:", type(e).__name__, e, file=sys.stderr); self.fim.get(n, threading.Event()).set(); self.enviar("falar", id=n, onde=onde, som="", taxa=0, fim=True, erro=str(e)[:160])
            finally:
                self.vivas.discard(n)

    def _uma(self, n, texto, onde, voz, rapidez):
        c = self.cfg(); voz, rapidez = voz or c.get("voz_dele") or self.padrao(), rapidez or float(c.get("voz_rapidez") or 1); p = frases(texto, junta=0 if voz.startswith("aberta") else 60); erro = ""      # a aberta leva 0,3 s por frase curta: quanto menor a primeira, antes ele começa
        if not voz:
            raise RuntimeError("este computador não tem nenhuma voz instalada")
        for i, f in enumerate(p):
            if n <= self.corta:
                return
            try:
                s, taxa = self._som(voz, f, rapidez)
            except Exception as e:                             # a escolhida caiu (sem internet, sem crédito): a do sistema assume, e ela fica sabendo
                erro, reserva = str(e)[:160] or type(e).__name__, self.padrao()
                if not reserva or reserva == voz:
                    raise
                voz = reserva; s, taxa = self._som(voz, f, rapidez)
            if n <= self.corta:
                return
            self.ate = max(time.time(), self.ate) + len(s) / taxa + (.25 if i == len(p) - 1 else 0); self.enviar("falar", id=n, onde=onde, taxa=taxa, som=base64.b64encode(s.tobytes()).decode(), texto=f, fim=i == len(p) - 1, **({"erro": erro} if erro and erro != self.caiu else {})); self.caiu = erro or self.caiu
        if not p:
            self.fim[n].set(); return
        falta = self.ate - time.time()
        threading.Timer(max(0, falta) + 1.5, lambda: self.fim.get(n, threading.Event()).set()).start()      # a tela pode ter fechado sem avisar

    def baixar(self, avisar):
        """Baixa a voz aberta, contando o quanto andou."""
        self._parar, ult = False, [-1]

        def andou(p):
            if p != ult[0]:
                ult[0] = p; avisar(p, "")
        try:
            self.aberta().baixar(andou, lambda: self._parar, self.abrir)
        except (OSError, RuntimeError) as e:
            avisar(-1, "Parei de baixar." if self._parar else str(e) if isinstance(e, RuntimeError) else "A internet caiu no meio. Tente de novo: continua de onde parou.")
