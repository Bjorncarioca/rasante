"""A conta de cada pessoa (Castro, 19/12/2026): ela entra com o e-mail e confirma com um código de seis números. Sem senha para guardar nem para vazar.

A conta tem um número só dela, do mesmo feitio do número de um aparelho, e a carteira de Penas mora nesse número: quem entra no computador e no notebook vê o mesmo saldo e as mesmas compras. O que o aparelho
já tinha, de antes de existir conta, passa para ela. Conversar e mexer no computador não pedem conta nem passam por aqui."""
import hashlib, hmac, html, ipaddress, json, re, secrets, smtplib, ssl, threading, time
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path

from .penas import Carteira, _grava, _ler

VALE_S, ERROS = 600, 5                                        # o código vale dez minutos e aguenta cinco enganos
ESPERA_S, POR_HORA, POR_CAIXA = 45, 8, 15                     # por caixa de correio: um a cada 45 s, oito por hora e quinze por dia (75 palpites por dia em 1 milhão). Código que entrou não conta
POR_LUGAR, LUGAR_HORA, LUGAR_CAIXA = 20, 3, 5                 # por endereço de internet: vinte por dia; para a mesma caixa, três por hora e cinco por dia: sozinho, um estranho nunca gasta a hora nem o dia de ninguém
POR_DIA, DE_CASA = 300, 200                                   # da casa inteira: 300 por dia para e-mail novo e mais 200 só de quem já tem conta. A caixa que manda é a da Galdur e aguenta 2.000 por dia, com tudo o que sai dela
EMAIL = re.compile(r"[a-z0-9._%+'-]{1,64}@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}")


class Recusa(Exception):
    """Com o número da resposta e a frase para ela ler."""

    def __init__(self, status, frase):
        super().__init__(frase); self.status, self.frase = status, frase


def arruma(email):
    """O e-mail como se guarda e se compara, ou «»."""
    e = str(email).strip().lower(); return e if len(e) <= 200 and EMAIL.fullmatch(e) and ".." not in e else ""


def caixa(e):
    """A caixa de correio por trás do e-mail: «ana+1@» chega na de «ana@», e no Gmail o ponto não conta. Só para o freio; a conta é o e-mail como ela escreveu."""
    nome, _, casa = e.partition("@"); nome = nome.partition("+")[0]; return nome.replace(".", "") + "@gmail.com" if casa in ("gmail.com", "googlemail.com") else f"{nome}@{casa}"


def lugar(de):
    """De onde veio o pedido, sem guardar o endereço: só a impressão dele. No IPv6 vale a rede da casa (/64), que tem endereços sem fim."""
    try:
        ip = ipaddress.ip_address(str(de).strip())
    except ValueError:
        return ""
    return hashlib.sha256(str(ip if ip.version == 4 else ipaddress.ip_network(f"{ip}/64", strict=False)).encode()).hexdigest()[:16]


TEXTOS = {
    "pt": ("{c} é o seu código do Rasante", "Seu código para entrar no Rasante", "Digite este código no painel do Rasante. Ele vale por 10 minutos.", "Se não foi você que pediu, ignore este e-mail: sem o código, ninguém entra."),
    "en": ("{c} is your Rasante code", "Your code to sign in to Rasante", "Type this code in the Rasante panel. It is valid for 10 minutes.", "If you did not ask for it, ignore this e-mail: nobody can sign in without the code."),
}


def carta(de, para, codigo, idioma="pt"):
    assunto, titulo, diz, nao = TEXTOS.get(idioma, TEXTOS["pt"]); m = EmailMessage()
    m["Subject"], m["From"], m["To"], m["Date"], m["Message-ID"] = assunto.format(c=codigo), f"Rasante <{de}>", para, formatdate(localtime=True), make_msgid(domain=de.partition("@")[2] or None)
    m.set_content(f"{titulo}:\n\n{codigo}\n\n{diz}\n\n{nao}\n"); e = html.escape
    m.add_alternative(f"""<div style="background:#f6f1fb;padding:32px 16px;font-family:Segoe UI,Arial,sans-serif;color:#2b1c3d"><div style="max-width:440px;margin:0 auto;background:#fff;border-radius:18px;padding:30px 28px">
<p style="margin:0 0 18px;font-size:19px;font-weight:600;color:#6b3fa0">Rasante</p><p style="margin:0 0 14px;font-size:16px">{e(titulo)}:</p>
<p style="margin:0 0 18px;font-size:34px;font-weight:700;letter-spacing:8px">{e(codigo)}</p><p style="margin:0 0 10px;font-size:14px">{e(diz)}</p><p style="margin:0;font-size:13px;color:#7d6f8f">{e(nao)}</p></div></div>""", subtype="html")
    return m


def carteiro(casa, porta, usuario, senha, de=""):
    """Quem leva a carta: SMTP com STARTTLS (do servidor só a porta 587 sai)."""
    def levar(para, codigo, idioma):
        with smtplib.SMTP(casa, int(porta), timeout=25) as s:
            s.starttls(context=ssl.create_default_context()); s.login(usuario, senha); s.send_message(carta(de or usuario, para, codigo, idioma))
    return levar if casa and usuario and senha else None


class Gente:
    """`casas`: os cadastros de aparelho (os que o Admin pareou e os que só têm Penas). Cada um guarda de quem é, em «pessoa»."""

    def __init__(self, pasta, casas, levar=None, relogio=time.time):
        self.pasta, self.casas, self.levar, self.relogio, self.trava = Path(pasta), casas, levar, relogio, threading.RLock()
        self.p, self.e, self.j = self.pasta / "pessoas.json", self.pasta / "entradas.json", self.pasta / "juntando.json"; self.caixa = self.oficina = None      # quem mais guarda coisa no nome do aparelho: as compras e o que está sendo criado
        self._terminar()

    def email(self, qual):
        return (_ler(self.p).get(qual) or {}).get("email", "") if qual else ""

    def dono(self, aparelho):
        """O número da pessoa deste aparelho, ou o do próprio aparelho. É para onde vão as Penas de uma compra feita antes de ela entrar."""
        return next((v["pessoa"] for c in self.casas for v in c.aparelhos() if v["id"] == aparelho and v.get("pessoa")), aparelho)

    @staticmethod
    def _dedo(qual, codigo):
        return hashlib.sha256(f"{qual}:{codigo}".encode()).hexdigest()

    # ── pedir o código ──
    def pedir(self, email, idioma="pt", de=""):
        """{"id"}: manda o código. A resposta é a mesma para e-mail conhecido e desconhecido. `de`: o endereço de quem pede, contado pelo servidor web."""
        if not self.levar:
            raise Recusa(503, "A entrada por e-mail ainda não está ligada neste servidor.")
        if not (e := arruma(email)):
            raise Recusa(400, "Confira o e-mail: ele parece incompleto.")
        with self.trava:
            agora, onde, cx = self.relogio(), lugar(de), caixa(e); d = {k: v for k, v in _ler(self.e).items() if agora - v.get("em", 0) < 86400}; meus = [v["em"] for v in d.values() if caixa(v["email"]) == cx and not v.get("usou")]; daqui = [v for v in d.values() if onde and v.get("de") == onde and not v.get("usou")]; minhas = [v["em"] for v in daqui if caixa(v["email"]) == cx]
            if meus and agora - max(meus) < ESPERA_S:
                raise Recusa(429, "Acabei de mandar um código para este e-mail. Espere um minuto para pedir outro.")
            if sum(agora - x < 3600 for x in meus) >= POR_HORA or sum(agora - x < 3600 for x in minhas) >= LUGAR_HORA:
                raise Recusa(429, "Muitos códigos pedidos para este e-mail. Tente de novo daqui a uma hora.")
            if len(meus) >= POR_CAIXA or len(daqui) >= POR_LUGAR or len(minhas) >= LUGAR_CAIXA:
                raise Recusa(429, "Muitos códigos pedidos hoje. Tente de novo amanhã.")
            tem = any(x["email"] == e for x in _ler(self.p).values()); novos = sum(not v.get("tem") for v in d.values())
            if len(d) >= POR_DIA + DE_CASA or not tem and novos >= POR_DIA:
                print(time.strftime("%H:%M:%S"), "freio de códigos: a casa chegou ao limite do dia", len(d), flush=True); raise Recusa(429, "Muita gente entrando hoje. Tente de novo mais tarde.")
            qual, codigo = secrets.token_hex(12), f"{secrets.randbelow(10**6):06d}"
            d[qual] = {"email": e, "em": agora, "vale": agora + VALE_S, "dedo": self._dedo(qual, codigo), "erros": 0, "de": onde, "tem": tem}; _grava(self.e, d)      # o de antes continua valendo os dez minutos dele: senão, um estranho que pede com o e-mail dela mataria o código que ela tem na mão
        try:
            self.levar(e, codigo, idioma)
        except (OSError, smtplib.SMTPException) as x:
            with self.trava:
                d = _ler(self.e); d.pop(qual, None); _grava(self.e, d)
            print(time.strftime("%H:%M:%S"), "o código não saiu:", type(x).__name__, flush=True); raise Recusa(502, "Não consegui mandar o e-mail agora. Tente de novo em instantes.") from None
        return {"id": qual}

    # ── entrar ──
    def entrar(self, qual, codigo, nome="", senha=""):
        """{"senha", "email", "nova"}: o código conferiu. `senha`: a do aparelho, se ele já tinha uma; as Penas dele vão para a conta."""
        with self.trava:
            d = _ler(self.e); v = d.get(str(qual)); c = re.sub(r"\D", "", str(codigo))
            if not v or v.get("vale", 0) < self.relogio() or v.get("erros", 0) >= ERROS:
                raise Recusa(403, "Este código venceu. Peça outro.")
            if not hmac.compare_digest(v["dedo"], self._dedo(qual, c)):
                v["erros"] += 1; _grava(self.e, d); falta = ERROS - v["erros"]
                raise Recusa(403, "O código não confere." + (f" Você ainda pode tentar {falta} {'vez' if falta == 1 else 'vezes'}." if falta else " Peça outro."))
            v["vale"], v["usou"] = 0, True; _grava(self.e, d)   # vale uma vez; fica guardado para a conta da casa inteira
            g = _ler(self.p); eu = next((k for k, x in g.items() if x["email"] == v["email"]), None); nova = eu is None; hoje = time.strftime("%Y-%m-%d %H:%M", time.localtime(self.relogio()))
            if nova:
                usados = {x["id"] for casa in self.casas for x in casa.aparelhos()} | set(g); eu = secrets.token_hex(4)
                while eu in usados or (self.pasta / eu).exists():
                    eu = secrets.token_hex(4)
            g[eu] = {**g.get(eu, {"email": v["email"], "desde": hoje}), "visto": hoje}; _grava(self.p, g)
            casa, aparelho = next(((c, a) for c in self.casas if senha and (a := c.quem(senha))), (None, None))
            if aparelho and aparelho.get("pessoa") in (None, eu):
                self._juntar(aparelho["id"], eu); casa.marcar(senha, pessoa=eu)      # nesta ordem: se o servidor cair no meio, o painel continua oferecendo «Entrar», e entrar de novo termina o que faltou
            else:                                              # aparelho novo, ou que era de outra pessoa
                senha, _ = self.casas[-1].abrir(nome, set(g), pessoa=eu)
        print(time.strftime("%H:%M:%S"), "entrou:", eu, "conta nova" if nova else "", flush=True); return {"senha": senha, "email": v["email"], "nova": nova}

    def _juntar(self, aparelho, eu):
        """O que era do aparelho passa para a pessoa: as compras, o que está sendo criado agora e o saldo. Daqui em diante um pagamento, um estorno ou uma devolução atrasada cai na conta dela, mesmo que ela saia deste computador."""
        velha, nova = Carteira(self.pasta / aparelho), Carteira(self.pasta / eu)

        def levar():
            while (s := velha.saldo()) or (v := velha.comprou()):
                v = velha.comprou(); _grava(self.j, {"de": aparelho, "para": eu, "n": s, "valor": v, "tinha": nova.saldo()})
                if velha.mexer(-s, "juntou", para=eu, valor=-v) is not None:
                    nova.mexer(s, "juntou", minimo=-10**9, de=aparelho, valor=v); break
            self.j.unlink(missing_ok=True)
        if self.caixa:
            self.caixa.passar(aparelho, eu)
        self.oficina.passar(aparelho, eu, levar) if self.oficina else levar()

    def _terminar(self):
        """O servidor caiu entre tirar do aparelho e pôr na conta? Põe agora."""
        if n := _ler(self.j):
            nova = Carteira(self.pasta / n["para"])
            if n["n"] and Carteira(self.pasta / n["de"]).saldo() != n["n"] and nova.saldo() == n["tinha"]:
                nova.mexer(n["n"], "juntou", minimo=-10**9, de=n["de"], valor=n["valor"])
        self.j.unlink(missing_ok=True)

    def sair(self, senha):
        """Este aparelho deixa de ser dela; as Penas ficam na conta."""
        with self.trava:
            for c in self.casas:
                if a := c.quem(senha):
                    c.esquecer(senha) if a.get("so_penas") else c.marcar(senha, pessoa=None); return {"ok": True, "fica": not a.get("so_penas")}      # `fica`: pareado pelo Admin, a senha do aparelho continua valendo
        return {"ok": True}

    def vista(self, qual):
        """Ela abriu o painel hoje."""
        with self.trava:
            g = _ler(self.p); hoje = time.strftime("%Y-%m-%d %H:%M", time.localtime(self.relogio()))
            if qual in g and str(g[qual].get("visto", ""))[:10] != hoje[:10]:
                g[qual]["visto"] = hoje; _grava(self.p, g)

    def lista(self):
        """Para o Admin: cada pessoa, os aparelhos, o saldo e o que já comprou. A mais nova primeiro."""
        de = {}
        for c in self.casas:
            for a in c.aparelhos():
                if a.get("pessoa"):
                    de.setdefault(a["pessoa"], []).append({k: a.get(k, "") for k in ("id", "nome", "desde")})
        saida = []
        for k, v in _ler(self.p).items():
            c = Carteira(self.pasta / k); criacoes = sum(x.get("motivo") == "criou" for x in c.linhas())
            saida.append({"id": k, "email": v["email"], "desde": v.get("desde", ""), "visto": v.get("visto", ""), "aparelhos": de.get(k, []), "saldo": c.saldo(), "comprou": c.comprou(), "criacoes": criacoes})
        return sorted(saida, key=lambda x: x["desde"], reverse=True)


def atender(gente, que, corpo, senha="", de=""):
    """(status, resposta) para o POST «/rasante/conta/<que>»."""
    try:
        if que == "codigo":
            return 200, gente.pedir(corpo.get("email", ""), "en" if corpo.get("idioma") == "en" else "pt", de)
        if que == "entrar":
            return 200, gente.entrar(corpo.get("id", ""), corpo.get("codigo", ""), corpo.get("aparelho", ""), senha)
        if que == "sair":
            return 200, gente.sair(senha)
    except Recusa as r:
        return r.status, {"erro": r.frase}
    return 404, {"erro": "nao existe"}
