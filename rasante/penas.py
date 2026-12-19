"""As Penas: imagem e vídeo criados pela NOSSA conta na OpenRouter e pagos em Penas (1 Pena = R$ 0,10; cobra-se o dobro do custo).
A chave fica só no servidor. O computador da pessoa pede ao servidor com a senha do aparelho, a mesma do celular, e recebe o arquivo pronto.
A conversa com a IA continua sendo a da pessoa: Pena não paga conversa (decisão do Castro, 17/12/2026)."""
import base64, datetime as dt, hmac, json, math, os, re, secrets, threading, time
from pathlib import Path

PENA_REAIS, MARGEM, DOLAR, IOF = .10, 2.0, 5.73, 1.035      # o dólar é premissa: conferir de tempos em tempos
MODELOS = {"imagem": "google/gemini-nano-banana-3", "video": "google/veo-3.1-lite"}      # medido em 17/12/2026: a imagem em 8 s por US$ 0,039
RESERVA = {"imagem": 6, "video": 50}                          # o que se separa antes; o que sobra volta quando chega o custo de verdade
FORMATOS = ("16:9", "9:16", "1:1", "4:3", "3:4")
API = "https://openrouter.ai/api/v1"


def penas(custo_usd):
    """Quantas Penas custa o que custou `custo_usd` à nossa conta."""
    return max(1, math.ceil(float(custo_usd) * DOLAR * IOF * MARGEM / PENA_REAIS - 1e-9))


def _ler(f):
    try:
        d = json.loads(Path(f).read_text(encoding="utf-8")); return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


class SemPenas(Exception):
    """Acabaram as Penas, ou o aparelho não tem conta. A mensagem é para ela ler."""


def _trocar(novo, f):
    """Troca o arquivo de uma vez. No Windows a troca falha enquanto outra linha lê o arquivo: tenta de novo por até 0,4 s (no Linux do servidor, nunca falha)."""
    for i in range(40):
        try:
            os.replace(novo, f); return
        except PermissionError:
            if i == 39:
                raise
            time.sleep(.01)


class Carteira:
    """O saldo de um aparelho, em Penas, e o extrato. Uma trava por pasta: dois pedidos ao mesmo tempo não gastam a mesma Pena."""
    _travas, _geral = {}, threading.Lock()

    def __init__(self, pasta):
        self.pasta = Path(pasta); self.f, self.x = self.pasta / "penas.json", self.pasta / "penas.jsonl"
        with Carteira._geral:
            self.trava = Carteira._travas.setdefault(str(self.pasta.resolve()), threading.Lock())

    def saldo(self):
        return int(_ler(self.f).get("saldo", 0))

    def mexer(self, n, motivo, minimo=0, **k):
        """Soma `n` (negativo = gasta). Não deixa o saldo ficar abaixo de `minimo`: devolve None e nada muda. Devolve o saldo novo."""
        with self.trava:
            s = self.saldo() + int(n)
            if n < 0 and s < minimo:
                return None
            self.pasta.mkdir(parents=True, exist_ok=True); t = self.f.with_suffix(".tmp"); t.write_text(json.dumps({"saldo": s}), encoding="utf-8"); _trocar(t, self.f)
            with open(self.x, "a", encoding="utf-8") as e:
                e.write(json.dumps({"quando": time.strftime("%Y-%m-%d %H:%M:%S"), "motivo": motivo, "penas": int(n), "saldo": s, **k}, ensure_ascii=False) + "\n")
            return s

    def linhas(self):
        """O extrato inteiro, do mais velho ao mais novo."""
        try:
            return [json.loads(l) for l in self.x.read_text(encoding="utf-8").splitlines() if l.strip()]
        except (OSError, ValueError):
            return []

    def comprou(self):
        """Quanto, em reais, já se comprou nesta carteira: compras, menos estornos, mais o que veio de um aparelho que entrou na conta."""
        return round(sum(float(x.get("valor") or 0) * {"compra": 1, "estorno_compra": -1, "juntou": 1}.get(x.get("motivo"), 0) for x in self.linhas()), 2)


# ── no servidor: quem fala com a OpenRouter ──
def _pedir(metodo, url, chave, corpo=None, prazo=120, cru=False):
    import urllib.error, urllib.request                      # só aqui: o servidor também abre em máquina que não tem o que o urllib procura ao nascer
    r = urllib.request.Request(url, json.dumps(corpo).encode() if corpo is not None else None, {"Authorization": "Bearer " + chave, "Content-Type": "application/json", "User-Agent": "Rasante"}, method=metodo)
    try:
        with urllib.request.urlopen(r, timeout=prazo) as x:
            b = x.read(); return b if cru else json.loads(b)
    except urllib.error.HTTPError as e:                       # a mensagem do provedor, nunca a chave
        try:
            m = json.loads(e.read()).get("error", {}); m = m.get("message") if isinstance(m, dict) else str(m)
        except ValueError:
            m = ""
        raise RuntimeError(f"o provedor recusou ({e.code}){': ' + str(m)[:160] if m else ''}") from None


def criar_imagem(texto, formato, chave, modelo=MODELOS["imagem"], exemplos=()):
    """(bytes da imagem, tipo, custo em dólar). `exemplos`: imagens em bytes que vão junto, para ele aproveitar a logo, a pessoa, o estilo."""
    d = _pedir("POST", API + "/images", chave, {"model": modelo, "prompt": texto, "resolution": "1K", "aspect_ratio": formato, **({"input_references": [
        {"type": "image_url", "image_url": {"url": f"data:image/{'jpeg' if x[:2] == bytes([255, 216]) else 'png'};base64,{base64.b64encode(x).decode()}"}} for x in exemplos]} if exemplos else {})})
    i = (d.get("data") or [{}])[0]
    if not i.get("b64_json"):
        raise RuntimeError("o provedor não devolveu a imagem")
    b = base64.b64decode(i["b64_json"]); return b, "image/jpeg" if b[:2] == b"\xff\xd8" else "image/png", float((d.get("usage") or {}).get("cost") or 0)


def criar_video(texto, formato, chave, modelo=MODELOS["video"], largar=lambda: False):
    """(bytes do vídeo, tipo, custo em dólar). O provedor faz por trás: pergunta-se de tempos em tempos."""
    d = _pedir("POST", API + "/videos", chave, {"model": modelo, "prompt": texto, "duration": 8, "resolution": "720p", "aspect_ratio": formato if formato in ("16:9", "9:16") else "16:9"}); fim = time.time() + 600
    while d.get("status") not in ("completed", "failed", "cancelled", "expired"):
        if time.time() > fim or largar():
            raise RuntimeError("o vídeo demorou demais")
        time.sleep(8); d = _pedir("GET", d.get("polling_url") or f"{API}/videos/{d['id']}", chave)
    if d["status"] != "completed" or not d.get("unsigned_urls"):
        raise RuntimeError(f"o vídeo não saiu ({d['status']})")
    return _pedir("GET", d["unsigned_urls"][0], chave, prazo=180, cru=True), "video/mp4", float((d.get("usage") or {}).get("cost") or 0)


MOTORES = {"gemini": "Gemini", "chatgpt": "ChatGPT"}
PEDE_MOTOR = (("gemini", re.compile(r"\b(?:gemini|nano ?banana|anti ?gravity)\b", re.I)), ("chatgpt", re.compile(r"\b(?:chat ?gpt|image ?gen|codex|open ?ai)\b", re.I)))


def motor_pedido(fala):
    """«Cria com o Gemini», «usa o ChatGPT»: qual dos dois ela quer, ou "" (o servidor escolhe). Só conta para quem cria pela assinatura."""
    return next((m for m, rx in PEDE_MOTOR if rx.search(str(fala or ""))), "")


def no_formato(b, formato):
    """(JPEG, "image/jpeg") na proporção pedida. O gerador da assinatura entrega WebP e nem sempre na proporção: corta a sobra por igual."""
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(b)).convert("RGB"); l, a = (int(x) for x in formato.split(":")); quer = l / a
    if abs(im.width / im.height / quer - 1) > .02:
        w, h = min(im.width, round(im.height * quer)), min(im.height, round(im.width / quer)); x, y = (im.width - w) // 2, (im.height - h) // 2; im = im.crop((x, y, x + w, y + h))
    s = io.BytesIO(); im.save(s, "JPEG", quality=93, subsampling=0); return s.getvalue(), "image/jpeg"


class Assinatura:
    """A imagem pela assinatura de IA do dono do servidor, sem API e sem Penas, só para os aparelhos dele (Castro, 19/12/2026). Todo o resto continua em Penas.
    O arquivo diz quem e por onde: {"donos": [aparelho ou pessoa…], "portas": {"gemini": soquete, "chatgpt": soquete}}. Vale a ordem das portas; sem o arquivo, ninguém."""
    PRAZO = 240

    def __init__(self, arquivo):
        self.arquivo = str(arquivo or "")

    def _le(self):
        d = _ler(self.arquivo) if self.arquivo else {}; return d if isinstance(d.get("donos"), list) and isinstance(d.get("portas"), dict) and d["portas"] else {}

    def vale(self, *quem):
        return bool({str(q) for q in quem if q} & {str(x) for x in self._le().get("donos", [])})

    def _pedir(self, porta, texto, formato, exemplos):
        import socket
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(self.PRAZO); s.connect(porta)
            s.sendall(json.dumps({"verbo": "imagem", "descricao": texto[:3900], "formato": formato, "referencias": [{"tipo": "image/jpeg" if x[:2] == bytes([255, 216]) else "image/png", "dados_base64": base64.b64encode(x).decode()} for x in exemplos[:4]]}).encode() + b"\n")
            b = bytearray()
            while x := s.recv(1 << 18):
                b += x
        return json.loads(bytes(b))

    def criar(self, texto, formato, exemplos=(), motor=""):
        """(bytes, tipo, quem fez). Um não deu conta (cota, fora do ar)? O outro faz. Os dois não deram? Diz por quê: nunca cai na API."""
        portas = self._le()["portas"]; porques = []
        for m in sorted(portas, key=lambda m: m != motor):        # o que ela pediu primeiro; senão, a ordem do arquivo
            nome = MOTORES.get(m, m)
            try:
                r = self._pedir(portas[m], texto, formato, exemplos)
                if r.get("ok") is True:
                    return *no_formato(base64.b64decode(r["dados_base64"]), formato), nome
                porques.append(f"{nome}: {str(r.get('motivo') or r.get('erro'))[:90]}")
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                porques.append(f"{nome}: não respondeu")
        raise RuntimeError("; ".join(porques))


class Oficina:
    """Os pedidos em andamento no servidor. Separa as Penas antes, acerta pelo custo de verdade depois, devolve tudo se der errado."""

    def __init__(self, chave, fazer=None, assinatura=None):
        self.assinatura = assinatura or Assinatura(""); self.chave, self.pedidos, self.trava = chave, {}, threading.Lock(); self.fazer = fazer or {"imagem": criar_imagem, "video": criar_video}

    def comecar(self, pasta, quem, tipo, texto, formato, exemplos=(), motor="", aparelho=""):
        if tipo not in RESERVA or not (texto := " ".join(str(texto).split())[:2400]):
            raise ValueError("pedido incompleto")
        if tipo == "imagem" and self.assinatura.vale(quem, aparelho):      # o dono: a assinatura dele faz, e nenhuma Pena sai
            n = secrets.token_urlsafe(9); p = {"estado": "criando", "tipo": tipo, "quem": quem, "carteira": Carteira(pasta), "desde": time.time()}
            with self.trava:
                self.pedidos = {k: v for k, v in self.pedidos.items() if time.time() - v["desde"] < 3600}; self.pedidos[n] = p
            threading.Thread(target=self._pela_assinatura, args=(p, texto, formato if formato in FORMATOS else "16:9", exemplos, motor), daemon=True).start()
            return {"id": n, "estado": "criando", "saldo": p["carteira"].saldo()}
        if not self.chave:
            raise SemPenas("As Penas ainda não estão ligadas neste servidor.")
        c, formato = Carteira(pasta), formato if formato in FORMATOS else "16:9"
        with self.trava:                                      # separar as Penas e anotar o pedido é uma coisa só: quem entra na conta nesta hora leva os dois
            if c.mexer(-RESERVA[tipo], "reserva", tipo=tipo) is None:
                raise SemPenas(f"Faltam Penas: {'um vídeo' if tipo == 'video' else 'uma imagem'} usa até {RESERVA[tipo]} e você tem {c.saldo()}.")
            n = secrets.token_urlsafe(9); p = {"estado": "criando", "tipo": tipo, "quem": quem, "carteira": c, "desde": time.time()}
            self.pedidos = {k: v for k, v in self.pedidos.items() if time.time() - v["desde"] < 3600}; self.pedidos[n] = p
        threading.Thread(target=self._fazer, args=(p, tipo, texto, formato, exemplos), daemon=True).start()
        return {"id": n, "estado": "criando", "saldo": c.saldo()}

    def _pela_assinatura(self, p, texto, formato, exemplos, motor):
        try:
            b, mime, por = self.assinatura.criar(texto, formato, exemplos, motor); p.update(estado="pronta", arquivo=b, mime=mime, penas=0, por=por, saldo=p["carteira"].saldo())
        except Exception as e:
            p.update(estado="falhou", erro=str(e)[:200], saldo=p["carteira"].saldo())

    def passar(self, de, para, levar):
        """O aparelho ganhou dono: o que ele está criando passa a ser da pessoa, e a sobra ou a devolução cai na conta dela. `levar()` passa o saldo, com os acertos parados."""
        with self.trava:
            for p in self.pedidos.values():
                if p["quem"] == de:
                    p.update(quem=para, carteira=Carteira(p["carteira"].pasta.parent / para))
            levar()

    def _acerta(self, p, n, motivo, **k):
        with self.trava:
            return p["carteira"].mexer(n, motivo, minimo=-10**9, **k)

    def _fazer(self, p, tipo, texto, formato, exemplos=()):
        try:
            b, mime, custo = self.fazer[tipo](texto, formato, self.chave, **({"exemplos": exemplos} if exemplos and tipo == "imagem" else {}))
            n = penas(custo) if custo else RESERVA[tipo]; s = self._acerta(p, RESERVA[tipo] - n, "criou", tipo=tipo, custo_usd=round(custo, 5), cobrado=n)
            p.update(estado="pronta", arquivo=b, mime=mime, penas=n, saldo=s)
        except Exception as e:                                # deu errado: as Penas voltam
            p.update(estado="falhou", erro=str(e)[:200], saldo=self._acerta(p, RESERVA[tipo], "estorno", tipo=tipo, erro=str(e)[:120]))

    def ver(self, n, quem):
        """O pedido, se for deste aparelho. Pronto, sai daqui: o arquivo é entregue uma vez."""
        with self.trava:
            p = self.pedidos.get(n)
            if not p or p["quem"] != quem:
                return None
            if p["estado"] != "criando":
                self.pedidos.pop(n)
        return {k: v for k, v in p.items() if k not in ("quem", "desde", "carteira")}


def atender(oficina, pasta, quem, partes, nome="", caixa=None, email="", aparelho=""):
    """(status, resposta) para «/rasante/penas[/criar/<tipo>/<pedido em base64>|/pronto/<id>]»."""
    pasta = Path(pasta) / quem
    if partes == []:
        return 200, {"saldo": Carteira(pasta).saldo(), "pena_reais": PENA_REAIS, "reserva": RESERVA, "aparelho": nome, "email": email}
    if partes == ["extrato"]:                                 # os 40 movimentos mais novos, para o painel
        try:
            linhas = Carteira(pasta).x.read_text(encoding="utf-8").splitlines()[-40:]
        except OSError:
            linhas = []
        return 200, {"extrato": [json.loads(l) for l in reversed(linhas) if l.strip()]}
    if partes[0] == "criar" and len(partes) == 3:
        try:
            d = json.loads(base64.urlsafe_b64decode(partes[2] + "=" * (-len(partes[2]) % 4)).decode("utf-8"))
            return 200, oficina.comecar(pasta, quem, partes[1], d.get("texto", ""), d.get("formato", ""), motor=str(d.get("motor") or ""), aparelho=aparelho)
        except SemPenas as e:
            return 402, {"erro": str(e), "saldo": Carteira(pasta).saldo()}
        except (ValueError, AttributeError):
            return 400, {"erro": "pedido incompleto"}
    if partes[0] == "comprar" and len(partes) == 2:
        if not email:                                         # 19/12/2026: compra é de uma pessoa, não de um computador. A frase é para quem ainda está na versão antiga
            return 403, {"erro": "Para comprar Penas, entre com o seu e-mail no painel do Rasante. Não achou onde? Atualize o Rasante.", "entrar": True}
        try:
            return 200, (caixa or Caixa(pasta, "", "")).comprar(quem, nome, partes[1], email)
        except SemPenas as e:
            return 503, {"erro": str(e)}
        except ValueError:
            return 400, {"erro": "pacote"}
        except (RuntimeError, OSError) as e:
            return 502, {"erro": f"Não consegui abrir o pagamento agora ({e}). Tente de novo em instantes."}
    if partes[0] == "pronto" and len(partes) == 2 and (p := oficina.ver(partes[1], quem)):
        if p["estado"] == "pronta":
            p["arquivo"] = base64.b64encode(p["arquivo"]).decode()
        return 200, p
    return 404, {"erro": "nao existe"}


# ── a compra de Penas (no servidor) ──
PACOTES = {"100": (100, 10.0), "300": (300, 27.0), "1000": (1000, 80.0)}      # Castro, 17/12/2026: recebe a Galdur, pelo Asaas
ASAAS = "https://api.asaas.com/v3"
FORMA = {"PIX": "pix", "BOLETO": "boleto", "CREDIT_CARD": "cartao", "DEBIT_CARD": "cartao"}


def _grava(f, d):
    f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8"); _trocar(t, f)


class Caixa:
    """A venda de Penas pelo Asaas da Galdur. Cada compra é um link de pagamento só daquele aparelho e daquele pacote. O aviso do Asaas põe as Penas
    na conta uma vez só (cartão avisa duas: confirmado e recebido), o estorno tira, e a venda entra no banco-mestre. A conta do Asaas é da Galdur
    inteira: pagamento que não é de Penas volta 200 e é esquecido, senão o Asaas trava a fila de avisos dos outros produtos."""

    def __init__(self, pasta, chave, token, banco=None, asaas=None, dono=lambda aparelho: aparelho):
        self.pasta, self.chave, self.token, self.banco, self.dono = Path(pasta), chave, token, banco, dono      # `dono`: de quem é aquele aparelho agora
        self.asaas, self.f, self.trava = asaas or self._asaas, Path(pasta) / "compras.json", threading.Lock()

    def _asaas(self, metodo, caminho, corpo=None):
        import urllib.error, urllib.request
        r = urllib.request.Request(ASAAS + caminho, json.dumps(corpo).encode() if corpo is not None else None, {"access_token": self.chave, "Content-Type": "application/json", "User-Agent": "Rasante"}, method=metodo)
        try:
            with urllib.request.urlopen(r, timeout=40) as x:
                return json.loads(x.read() or b"{}")
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"o Asaas recusou ({e.code})") from None

    def comprar(self, quem, nome, pacote, email=""):
        """{"url", "penas", "valor"}: a página de pagamento do Asaas (Pix, cartão ou boleto) daquele pacote."""
        if pacote not in PACOTES:
            raise ValueError("pacote")
        if not (self.chave and self.token):
            raise SemPenas("A compra de Penas ainda não está ligada neste servidor.")
        n, valor = PACOTES[pacote]
        d = self.asaas("POST", "/paymentLinks", {"name": f"{n} Penas do Rasante", "description": "Penas para criar imagem e vídeo na tela com o Rasante. Pagamento único, sem mensalidade.",
                                                 "value": valor, "billingType": "UNDEFINED", "chargeType": "DETACHED", "dueDateLimitDays": 2, "notificationEnabled": False, "externalReference": f"rasante-penas:{quem}:{pacote}"})
        if not d.get("id") or not str(d.get("url", "")).startswith("https://"):
            raise RuntimeError("o Asaas não devolveu o link")
        with self.trava:
            c = _ler(self.f); c[d["id"]] = {"quem": quem, "nome": nome, "email": email, "pacote": pacote, "criado": time.strftime("%Y-%m-%d %H:%M:%S"), "pagos": [], "estornos": []}; _grava(self.f, c)
        return {"url": d["url"], "penas": n, "valor": valor}

    def passar(self, de, para):
        """As compras do aparelho passam para a pessoa que entrou nele, para sempre: boleto que cai depois e estorno vão para ela."""
        with self.trava:
            c = _ler(self.f); meus = [x for x in c.values() if x.get("quem") == de]
            for x in meus:
                x["quem"] = para
            if meus:
                _grava(self.f, c)

    def aviso(self, token, corpo):
        """(status, resposta) para o aviso do Asaas."""
        if not self.token or not hmac.compare_digest(str(token or "").encode(), self.token.encode()):
            return 401, {"erro": "token"}
        ev, p = corpo.get("event"), corpo.get("payment") or {}
        paga, volta = ev in ("PAYMENT_CONFIRMED", "PAYMENT_RECEIVED"), ev in ("PAYMENT_REFUNDED", "PAYMENT_CHARGEBACK_REQUESTED")
        link, ref, pid = p.get("paymentLink"), str(p.get("externalReference") or ""), str(p.get("id") or "")
        if not (paga or volta) or not pid:
            return 200, {"ignorado": True}
        with self.trava:
            c = _ler(self.f); k = link if link in c else None
            if not k and (m := re.fullmatch(r"rasante-penas:([0-9a-f]{8}):(\d+)", ref)) and m[2] in PACOTES:      # cobrança feita à mão para um aparelho, sem link
                k = "ref:" + pid; c.setdefault(k, {"quem": m[1], "nome": "", "pacote": m[2], "criado": time.strftime("%Y-%m-%d %H:%M:%S"), "pagos": [], "estornos": []})
            if not k:
                return 200, {"ignorado": True}
            compra = c[k]; n = PACOTES[compra["pacote"]][0]; car = Carteira(self.pasta / self.dono(compra["quem"]))
            if paga:
                if pid in compra["pagos"]:
                    return 200, {"ja": True}
                compra["pagos"].append(pid); _grava(self.f, c)
                s = car.mexer(n, "compra", minimo=-10**9, pacote=compra["pacote"], valor=float(p.get("value") or 0), asaas=pid)
            else:
                if pid not in compra["pagos"] or pid in compra["estornos"]:
                    return 200, {"ja": True}
                compra["estornos"].append(pid); _grava(self.f, c)
                s = car.mexer(-n, "estorno_compra", minimo=-10**9, pacote=compra["pacote"], valor=float(p.get("value") or 0), asaas=pid)
        if paga:
            threading.Thread(target=self._depois, args=(link if k == link else None, p, dict(compra)), daemon=True).start()
        return 200, {"ok": True, "saldo": s}

    def _depois(self, link, p, compra):
        """Com as Penas já na conta: fecha o link (não paga duas vezes) e registra a venda no banco-mestre. Falha aqui não tira Penas de ninguém."""
        if link:
            try:
                a = self.asaas("GET", f"/paymentLinks/{link}"); self.asaas("PUT", f"/paymentLinks/{link}", {**{k: a[k] for k in ("name", "value", "billingType", "chargeType", "dueDateLimitDays") if a.get(k) is not None}, "active": False})
            except (RuntimeError, OSError, KeyError, ValueError):
                pass
        if not self.banco or p.get("status") == "RECEIVED_IN_CASH":      # dinheiro marcado à mão no Asaas não é venda pelo aplicativo: quem lança é a pessoa
            return
        try:
            cli = self.asaas("GET", f"/customers/{p.get('customer', '')}") if p.get("customer") else {}
            data = dt.date.fromisoformat(str(p.get("clientPaymentDate") or p.get("paymentDate") or p.get("confirmedDate") or dt.date.today().isoformat())[:10])
            self.banco(nome=cli.get("name") or compra.get("nome") or "Comprador do Rasante", email=compra.get("email") or cli.get("email") or "", cpf=re.sub(r"\D", "", cli.get("cpfCnpj") or "") or None, telefone=cli.get("mobilePhone") or cli.get("phone") or None,
                       valor=float(p.get("value") or PACOTES[compra["pacote"]][1]), data=data, pid=str(p["id"]), forma=FORMA.get(p.get("billingType"), str(p.get("billingType") or "").lower() or None), pacote=compra["pacote"])
        except Exception as e:                                 # fica registrado no diário do serviço para conferir
            print(time.strftime("%H:%M:%S"), "banco-mestre: venda de Penas", p.get("id"), "não gravou:", type(e).__name__, str(e)[:200], flush=True)


def banco_mestre(url, jwt):
    """Grava a venda no banco-mestre pelo PostgREST desta máquina, com o papel rasante_penas_writer (só clientes da Galdur, só pagamentos de origem
    'rasante-penas'). Idempotente pelo id do pagamento no Asaas. Vencimento = pago_em = data real do dinheiro; competência = 1º do mês."""
    import urllib.error, urllib.parse, urllib.request

    def pede(metodo, caminho, corpo=None, prefer=""):
        r = urllib.request.Request(url.rstrip("/") + caminho, json.dumps(corpo).encode() if corpo is not None else None, {"Authorization": "Bearer " + jwt, "Content-Type": "application/json", "Accept": "application/json", **({"Prefer": prefer} if prefer else {})}, method=metodo)
        with urllib.request.urlopen(r, timeout=20) as x:
            b = x.read(); return json.loads(b) if b else []

    def registrar(nome, email, cpf, telefone, valor, data, pid, forma, pacote):
        q = urllib.parse.quote
        if pede("GET", f"/galdur_pagamentos?select=id&origem=eq.rasante-penas&origem_ref=eq.{q(pid)}"):
            return
        achado = [c for c in pede("GET", f"/galdur_clientes?select=id,status,email&entidade=eq.galdur&email=ilike.{q(email)}&limit=5") if str(c.get("email") or "").lower() == email.lower()] if email else []
        if not achado and cpf:
            achado = pede("GET", f"/galdur_clientes?select=id,status&entidade=eq.galdur&cpf_cnpj=eq.{q(cpf)}&limit=1")
        if achado:
            cid = achado[0]["id"]
            if achado[0].get("status") != "ativo":
                pede("PATCH", f"/galdur_clientes?id=eq.{q(str(cid))}", {"status": "ativo"})
        else:
            novo = {"nome": nome, "cpf_cnpj": cpf, "tipo": "PJ" if cpf and len(cpf) == 14 else "PF", "entidade": "galdur", "email": email or None, "telefone": telefone, "status": "ativo", "observacoes": f"Rasante: comprou {PACOTES[pacote][0]} Penas em {data.strftime('%d/%m/%Y')}."}
            try:
                cid = pede("POST", "/galdur_clientes", novo, "return=representation")[0]["id"]
            except urllib.error.HTTPError as e:                # o CPF já é de um cliente de outra entidade: entra sem ele, como no Guia do Hóspede
                if e.code != 409 or not cpf:
                    raise
                cid = pede("POST", "/galdur_clientes", {**novo, "cpf_cnpj": None}, "return=representation")[0]["id"]
        pede("POST", "/galdur_pagamentos", {"cliente_id": cid, "tipo": "avulso", "descricao": f"Rasante — {PACOTES[pacote][0]} Penas", "valor": valor, "competencia": data.replace(day=1).isoformat(), "vencimento": data.isoformat(),
                                             "pago_em": data.isoformat(), "status": "pago", "metodo": forma, "origem": "rasante-penas", "origem_ref": pid, "recorrente": False})
    return registrar


def aviso_por_http(caixa, casa, porta, conta=None):
    """O aviso do Asaas e a entrada por e-mail chegam por POST, e o servidor do celular só fala websocket: um ouvido HTTP numa porta ao lado. `conta(que, corpo, senha, de)`: pessoas.atender; `de` é o X-Real-IP que o servidor web põe."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Ouvido(BaseHTTPRequestHandler):
        def do_POST(s):
            n, caminho = int(s.headers.get("Content-Length") or 0), s.path.split("?")[0]; que = caminho[len("/rasante/conta/"):] if conta and caminho.startswith("/rasante/conta/") else ""
            if caminho != "/rasante/penas/asaas" and not que or not 0 < n <= (4096 if que else 512_000):
                s._diz(404, {"erro": "nao existe"}); return
            try:
                corpo = json.loads(s.rfile.read(n))
            except ValueError:
                s._diz(400, {"erro": "json"}); return
            corpo = corpo if isinstance(corpo, dict) else {}
            if que and s.headers.get("Origin"):                # o Rasante não manda isto; uma página aberta no navegador de alguém manda
                s._diz(403, {"erro": "nao"}); return
            s._diz(*(conta(que, corpo, str(s.headers.get("Authorization") or "").removeprefix("Bearer ").strip(), str(s.headers.get("X-Real-IP") or "")) if que else caixa.aviso(s.headers.get("asaas-access-token"), corpo)))

        def _diz(s, st, d):
            b = json.dumps(d, ensure_ascii=False).encode(); s.send_response(st); s.send_header("Content-Type", "application/json"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)

        def log_message(s, *a):
            pass
    h = ThreadingHTTPServer((casa, porta), Ouvido); threading.Thread(target=h.serve_forever, daemon=True).start(); return h


# ── no computador da pessoa ──
SERVIDOR = "https://admin.galdur.com.br"


class Conta:
    """A conta do Rasante neste computador: o servidor e a senha do aparelho. `senha()` devolve a senha já aberta (o cofre do Windows guarda cifrada)."""
    por = ""                                                  # quem fez a última imagem, quando foi pela assinatura do dono do servidor

    def __init__(self, senha, servidor=SERVIDOR):
        self.senha, self.servidor = senha, servidor.rstrip("/")

    def _pedir(self, caminho, prazo=30):
        import urllib.error, urllib.request
        r = urllib.request.Request(self.servidor + "/rasante/penas" + caminho, headers={"Authorization": "Bearer " + self.senha(), "User-Agent": "Rasante"})
        try:
            with urllib.request.urlopen(r, timeout=prazo) as x:
                return json.loads(x.read())
        except urllib.error.HTTPError as e:
            try:
                d = json.loads(e.read())
            except ValueError:
                d = {}
            if e.code == 401:
                raise SemPenas("Este computador não está ligado à sua conta do Rasante.") from None
            if e.code == 402:
                raise SemPenas(d.get("erro") or "Acabaram as Penas.") from None
            raise OSError(d.get("erro") or f"o servidor respondeu {e.code}") from None

    def saldo(self):
        return self._pedir("")["saldo"]

    def criar(self, tipo, texto, formato="16:9", largar=lambda: False, aviso=lambda d: None, motor=""):
        """(bytes, tipo do arquivo, Penas gastas, saldo). `aviso` recebe o andamento; `largar()` verdadeiro = ela mandou parar (as Penas daquele pedido se resolvem no servidor)."""
        pedido = base64.urlsafe_b64encode(json.dumps({"texto": texto, "formato": formato, **({"motor": motor} if motor else {})}, ensure_ascii=False).encode()).decode().rstrip("=")
        d = self._pedir(f"/criar/{tipo}/{pedido}"); aviso(d); n, fim = d["id"], time.time() + (660 if tipo == "video" else ESPERA_IMAGEM)
        while time.time() < fim:
            if largar():
                raise InterruptedError("ela mandou parar")
            time.sleep(1.2 if tipo == "imagem" else 4); d = self._pedir(f"/pronto/{n}", 60)
            if d["estado"] == "pronta":
                self.por = str(d.get("por") or ""); return base64.b64decode(d["arquivo"]), d["mime"], d["penas"], d["saldo"]
            if d["estado"] == "falhou":
                raise OSError(d.get("erro") or "não saiu")
        raise OSError("demorou demais")


ESPERA_IMAGEM = 490                                           # pela assinatura leva de meio a dois minutos, e se o primeiro falhar vem o segundo


def custo(n, saldo, por=""):
    """O que dizer do preço, depois de criar."""
    return f"foi pela assinatura do {por}, sem gastar Penas" if por and not n else f"custou {n} Pena{'s' if n != 1 else ''}, sobraram {saldo}"


class ContaDaqui:
    """A conta de quem usa pelo celular: o motor dele já mora no servidor, então pede direto à oficina, sem senha nem rede. `de()` diz de quem é a carteira agora (o aparelho, ou a pessoa que entrou na conta)."""

    por = ""

    def __init__(self, oficina, pasta, de, aparelho=""):
        self.oficina, self.pasta, self.de, self.aparelho = oficina, Path(pasta), de, aparelho

    def saldo(self):
        return Carteira(self.pasta / self.de()).saldo()

    def criar(self, tipo, texto, formato="16:9", largar=lambda: False, exemplos=(), motor=""):
        n, fim = self.oficina.comecar(self.pasta / self.de(), self.de(), tipo, texto, formato, exemplos, motor, self.aparelho)["id"], time.time() + ESPERA_IMAGEM
        while time.time() < fim:
            if largar():
                raise InterruptedError("ela mandou parar")
            time.sleep(.25); p = self.oficina.ver(n, self.de())
            if p is None:
                raise OSError("o pedido se perdeu")
            if p["estado"] == "pronta":
                self.por = p.get("por", ""); return p["arquivo"], p["mime"], p["penas"], p["saldo"]
            if p["estado"] == "falhou":
                raise OSError(p.get("erro") or "não saiu")
        raise OSError("demorou demais")


def nome_do_arquivo(texto, mime, agora=time.localtime):
    """«2026-12-17 19h40 uma ave sobre a cidade.png»: o que ela pediu, sem o que não pode ir num nome de arquivo."""
    t = re.sub(r"[^\w\s-]", "", str(texto), flags=re.U); t = " ".join(t.split()[:8])[:60].strip() or "Rasante"
    return time.strftime("%Y-%m-%d %Hh%M ", agora()) + t + {"image/png": ".png", "image/jpeg": ".jpg", "video/mp4": ".mp4"}.get(mime, ".bin")
