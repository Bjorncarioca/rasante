"""O Rasante no iPhone. Lá nenhum aplicativo vê nem toca a tela dos outros: não há foto, lista de botões nem clique. O que o sistema deixa é pedir: abrir um endereço ou um aplicativo já no lugar certo, deixar uma mensagem pronta, ligar, criar um
lembrete, e rodar um atalho que a pessoa montou. O aparelho ouve, fala e abre; aqui se decide o quê. O que é óbvio sai sem IA (`direto.py`); o resto, a IA diz em linhas curtas, e cada linha é uma ordem que o aparelho confere."""
import queue, re, threading, time, traceback, sys
from . import direto, travas
from .celular import Escrita, MotorCelular, nome_certo, sem_chamar

SISTEMA = """Você é o Rasante no iPhone da pessoa. Ela fala, você faz. Você NÃO vê a tela e não toca nela: no iPhone nenhum aplicativo pode. Você só consegue mandar o aparelho fazer o que está na lista abaixo.
A fala vem de um transcritor, que às vezes troca palavras por outras de som parecido: entenda pelo som.
Responda SÓ com linhas, uma ordem por linha, no formato exato. Nada antes, nada depois, nenhuma aspa em volta.
navegar LUGAR (abre o mapa já com o caminho; o endereço ou o nome do lugar, com a cidade se ela disse)
rota LUGAR (só mostra o caminho)
procurar O QUE (procura no mapa: padaria, posto de gasolina)
mensagem NOME OU NÚMERO | texto (abre a conversa do WhatsApp com o texto pronto; quem toca em enviar é ela)
ligar NOME OU NÚMERO
lembrete AAAA-MM-DD HH:MM | texto
evento AAAA-MM-DD HH:MM MINUTOS | título
musica (volta a tocar)
musica O QUE ELA QUER OUVIR
bluetooth
atalho NOME EXATO (um atalho que ela já tem no aplicativo Atalhos, só se ela disser o nome)
abrir https://... (o endereço já na pesquisa ou na seção: https://www.youtube.com/results?search_query=gatos)
escrever o texto para ela ler no cartão (quebra de linha = \\n)
perguntar pergunta curta
ignorar
pronto frase curta, dita em voz alta
Regras:
- Aja, não converse. Faça só o que ela pediu, e tudo o que ela pediu, na ordem em que faz sentido. Abrir o mapa, uma conversa, a música ou um site tira o Rasante da frente, e o que vier depois só acontece quando ela voltar: ponha primeiro o que não tira (lembrete, evento), depois bluetooth e musica, e o mapa por último.
- «casa» e «trabalho» vão assim mesmo («navegar casa»): o endereço está guardado no aparelho.
- «pronto» sempre no fim. Sem frase quando o que ela pediu aparece na tela; com frase, em até 14 palavras, quando ela perguntou algo ou quando você não pode fazer.
- Pergunta que você sabe responder: responda no «pronto»; mais comprida, «escrever» e «pronto». Não sabe, ou depende de dado de agora (tempo, notícia, preço, jogo): «abrir» a pesquisa do Google.
- Ela pediu para ler a tela, tocar num botão, mexer dentro de outro aplicativo, enviar sozinho, pagar: não dá no iPhone. Diga isso em uma frase e, se houver, faça a parte que dá (a conversa aberta com o texto pronto).
- Falta algo sem o qual não dá para fazer (para quem é a mensagem)? «perguntar», uma vez.
- Nome de pessoa vai como ela disse: quem acha o número na agenda é o aparelho, e ele não conta o número a você. Nunca invente número, endereço nem horário.
- Data e hora: conte a partir do «Agora» que vem no pedido.
- Fala que claramente era com outra pessoa: «ignorar», e nada mais."""

HORA = r"(\d{4}-\d{2}-\d{2}) (\d{1,2}:\d{2})"


def ler(texto):
    """As linhas da IA → as ordens que o aparelho conhece. Linha que não se entende fica de fora; depois dela, nada vale: o resto podia contar com ela."""
    r = []
    for l in str(texto).split("\n"):
        if not (l := l.strip()):
            continue
        q, _, x = l.partition(" "); q, x, o = travas.liso(q), x.strip(), None
        if q in ("navegar", "rota", "procurar", "ligar", "atalho") and 1 < len(x) < 200:
            o = {"o_que": q, "x": x}
        elif q == "mensagem" and (m := re.fullmatch(r"([^|]{2,80}?)\s*\|\s*(.{1,2000})", x)):
            o = {"o_que": q, "x": m[1], "texto": m[2].replace("\\n", "\n")}
        elif q == "lembrete" and (m := re.fullmatch(HORA + r"\s*\|\s*(.{1,300})", x)):
            o = {"o_que": q, "quando": f"{m[1]} {m[2]:0>5}", "texto": m[3]}
        elif q == "evento" and (m := re.fullmatch(HORA + r" (\d{1,4})\s*\|\s*(.{1,300})", x)):
            o = {"o_que": q, "quando": f"{m[1]} {m[2]:0>5}", "minutos": int(m[3]), "texto": m[4]}
        elif q in ("musica", "bluetooth"):
            o = {"o_que": q, "x": x[:120]}
        elif q == "abrir" and re.match(r"https://[\w.-]+\.[a-z]{2,}(?:[/?#]|$)", x, re.I) and len(x) < 2000:      # só site, e só com cadeado: os outros endereços (tel:, aplicativos) têm a sua própria linha
            o = {"o_que": q, "x": x}
        elif q == "escrever" and x:
            o = {"o_que": q, "x": x.replace("\\n", "\n")[:6000]}
        elif q in ("pronto", "perguntar", "ignorar"):
            o = {"o_que": q, "x": x[:300]}
        if not o:
            break
        r.append(o)
        if q in ("pronto", "perguntar", "ignorar"):
            break
    return r


NOMES = {"navegar": "Abrindo o caminho", "rota": "Abrindo a rota", "procurar": "Procurando no mapa", "mensagem": "Preparando a mensagem", "ligar": "Ligando", "lembrete": "Criando o lembrete", "evento": "Pondo na agenda", "musica": "Música", "bluetooth": "Bluetooth", "atalho": "Rodando o atalho", "abrir": "Abrindo"}
SAI_DA_FRENTE = {"navegar", "rota", "procurar", "mensagem", "ligar", "abrir", "musica", "bluetooth", "atalho"}      # abre outro aplicativo por cima: o iPhone congela o Rasante até ela voltar


class MotorIphone(MotorCelular):
    """Um por aparelho. Herda o que é da casa (quem pensa, o limite, o diário); a tela, não: não há."""
    PRAZO, la = 25, ""                                       # `la`: a hora no iPhone. A do servidor é outra (ele vive em outro fuso)

    def __init__(self, pasta, cfg=None):
        super().__init__(pasta, cfg); self.instrucoes, self.pedidos, self.antes = SISTEMA, queue.Queue(), []

    def recado(self, m):
        t = m.get("tipo")
        if t in ("fala", "pedido"):
            self.ultima = time.time(); x = str(m.get("texto", ""))[:2000].strip(); self.la = m["agora"] if re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", str(m.get("agora"))) else ""
            if travas.mandou_sair(x):
                self.cancelar.set(); self.canal.enviar("depois", ordens=[]); self.canal.enviar("fechar", texto="Até já.")
            elif travas.mandou_parar(x):
                self.cancelar.set(); self.canal.enviar("depois", ordens=[]); self.canal.enviar("calar")
            elif x:
                x = nome_certo(x); y = sem_chamar(x); self.pedidos.put(Escrita(y) if t == "pedido" or y != x else y)
        elif t == "acao" and m.get("acao") == "parar":
            self.cancelar.set(); self.canal.enviar("depois", ordens=[]); self.canal.enviar("calar")

    def voar_com(self, fio, ola):
        self.canal, self.tem = fio, {str(x)[:40] for x in (ola.get("tem") or ())[:40]}; self.vez += 1; vez = self.vez; self.cancelar.clear(); self.sair.clear(); self.aberto.set(); self.ultima = time.time()
        while not self.pedidos.empty():                        # o que ficou da conversa que caiu não se faz agora, às escondidas
            self.pedidos.get()

        def correr():
            try:
                threading.Thread(target=self._aquecer, daemon=True).start(); self._estado("ouvindo")
                while not fio.caiu.is_set() and not self.sair.is_set():
                    if time.time() - self.ultima > 60 * max(1, self.cfg.get("dormir_min", 10)):
                        fio.enviar("fechar", texto=""); break
                    try:
                        p = self.pedidos.get(timeout=.2)
                    except queue.Empty:
                        continue
                    self.cancelar.clear(); self._atender(p, fio); self.ultima = time.time()
            except Exception as x:
                traceback.print_exc(file=sys.stderr); fio.enviar("fechar", texto=f"Algo deu errado ({type(x).__name__}).")
            finally:
                self.diario.fechar()
                if self.vez == vez:
                    self.aberto.clear(); threading.Thread(target=self._esfriar, args=(vez,), daemon=True).start()
        self.linha = x = threading.Thread(target=correr, daemon=True); x.start(); return x

    def _aquecer(self):
        try:
            self._ia()
        except (RuntimeError, OSError) as e:
            print("ia:", e, file=sys.stderr)

    # ── um pedido ──
    def _atender(self, p, fio):
        t0 = time.time(); self.diario.disse(str(p)); a = self._sem_ia(p); ia = not a
        if ia:
            self._estado("pensando", ""); a = self._perguntar(p)
            if a is None or self.cancelar.is_set():
                self.diario.marcar(fim="você mandou parar" if self.cancelar.is_set() else "a IA não respondeu"); self.diario.fechar(); self._estado("ouvindo", ""); return
        fala, fim, fez = "", "feito", []; tiram = [o for o in a if o["o_que"] in SAI_DA_FRENTE]
        if len(tiram) > 1:                                     # abriu o mapa, o iPhone congela o Rasante: o resto fica com o aparelho, que faz um a cada volta dela
            fio.enviar("depois", ordens=tiram[1:])
        for i, o in enumerate(a):
            q = o["o_que"]
            if self.cancelar.is_set() or fio.caiu.is_set():
                break
            if q == "ignorar":
                fim = "não era comigo"; break
            if q == "escrever":
                fio.enviar("escrever", texto=o["x"], fim=True); fez.append("escrevi no cartão"); continue
            if q == "pronto":
                fala = o["x"]; break
            if q == "perguntar":
                fala = o["x"]; fez.append("fiz uma pergunta"); fio.enviar("perguntar", texto=fala); break
            if q in SAI_DA_FRENTE and o is not tiram[0]:
                fez.append(f"{q} {travas.nome(o.get('x') or '', 60)}".strip() + " quando ela voltar"); continue
            self._estado("agindo", NOMES[q])
            try:
                r, _ = fio.pedir("fazer", self.PRAZO, self.cancelar.is_set, **o); fez.append(f"{q} {travas.nome(o.get('x') or o.get('texto') or '', 60)}".strip())
                fala = str(r.get("diz") or "")[:200] or fala
            except ValueError as e:                            # o aparelho disse por que não deu: ela precisa saber
                fala = str(e)[:200]; fez.append(f"não deu: {fala}"); len(tiram) > 1 and fio.enviar("depois", ordens=[]); break
            except OSError:
                fez.append("o iPhone não respondeu"); break
        [self.diario.fez(x) for x in fez]; self.diario.marcar(fim=fim, ms=round(1000 * (time.time() - t0)), quem="IA" if ia else "atalho"); self.diario.fechar()
        self.antes = [*self.antes, (str(p)[:200], "; ".join([*fez, *([f"disse «{fala}»"] if fala else [])])[:300])][-6:]; self._estado("pronto", "")
        if fala:
            fio.enviar("responder", texto=fala)

    def _sem_ia(self, p):
        """Rota, música e Bluetooth: a mesma leitura do Android, e o aparelho faz do jeito dele. Um só sai na frente; dois ou três juntos também, com a rota por último (o Atalhos volta sozinho para o Rasante)."""
        l = direto.ler(p, set(direto.TOCADORES.values()) | ({"com.waze"} if "waze" in self.tem else set())); nomes = {"tocar": "musica", "waze": "navegar"}
        return [{"o_que": nomes.get(q := direto.qual(a["abrir"]), q), "x": "" if q in ("tocar", "bluetooth") else direto.dado(a["abrir"]), **({"com": "waze"} if q == "waze" else {})} for a in l] if len(l) == 1 else []

    def _perguntar(self, p):
        h = "".join(f"- ela pediu «{a}» → {b}\n" for a, b in self.antes); d = time.strptime(self.la, "%Y-%m-%d %H:%M") if self.la else time.localtime()
        texto = (f"O que já aconteceu:\n{h}" if h else "") + f"Agora: {['segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado', 'domingo'][d.tm_wday]}, {time.strftime('%Y-%m-%d %H:%M', d)}.\nNeste iPhone: {', '.join(sorted(self.tem)) or 'só o que vem de fábrica'}.\nEla disse: {str(p)[:2000]}"
        for vez in (0, 1):
            try:
                r = self._ia().c.pedir(None, texto); fim = time.time() + self.PRAZO
                while not r.fim.wait(.05):
                    if self.cancelar.is_set() or self.canal.caiu.is_set():
                        return None
                    if time.time() > fim or r.muda():
                        raise RuntimeError("a IA não respondeu a tempo")
                if r.erro:
                    raise RuntimeError(r.erro)
                a = ler(r.dito); getattr(self.cerebro, "renovar", lambda: None)(); return a or [{"o_que": "pronto", "x": "Não entendi. Pode repetir?"}]
            except (RuntimeError, OSError, ValueError, AttributeError) as e:
                print("ia:", type(e).__name__, str(e)[:160], file=sys.stderr); self.com_ia = ""      # a sessão pode ter morrido parada: abre outra e tenta uma vez
        self.canal.enviar("responder", texto="A IA não respondeu. Tente de novo."); return None

    def pedir_de_fora(self, texto, de):
        p = super().pedir_de_fora(texto, de); self.fora.clear(); p.vai("não fez", "no iPhone, só a pessoa pede"); return p
