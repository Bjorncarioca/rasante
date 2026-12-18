"""Só nas provas ao vivo (RASANTE_TRACO = pasta): o programa inteiro roda como sempre, com o microfone e a caixa de som de verdade, mas conta num arquivo a hora de cada coisa e não faz o que ouviu.
Recebe ordens por `ordens.txt`, uma por linha: «dizer texto» faz a ave falar; «vivo» / «morto» liga e desliga fazer de verdade; «situacao» conta como está o microfone."""
import os, sys
P = os.environ.get("RASANTE_TRACO")
if P and "rasante.motor" in " ".join(sys.orig_argv):
    sys.path.insert(0, os.getcwd())
    import json, threading, time
    from rasante import canal, fala, ouvidos          # o motor roda como programa principal: as classes dele não se alcançam daqui, as destes três sim

    def conta(q, **k):
        with open(os.path.join(P, "traco.jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps({"t": round(time.time(), 3), "q": q, **k}, ensure_ascii=False) + "\n")
    VE, vivo, boca, ouvido = ("falar", "calar", "legenda", "mic", "perguntar", "responder", "fechar", "recado", "estado"), [False], [None], [None]
    C, B, O = canal.Canal, fala.Boca, ouvidos.Ouvido; c0, e0, b0, o0, f0 = C.__init__, C.enviar, B.__init__, O.__init__, O.falas

    def nasce(self, porta, senha, ao_receber=lambda m: None):
        def chega(m):
            if m.get("tipo") == "tocou": conta("tocou", id=m.get("id"))
            if m.get("tipo") == "som" and m.get("modo"): conta("modo", texto=m["modo"])
            ao_receber(m)
        c0(self, porta, senha, chega)

    def enviar(self, tipo, **k):
        if tipo in VE: conta(tipo, **{x: (len(v) if x == "som" else v) for x, v in k.items() if x in ("id", "texto", "fim", "som", "taxa", "estado", "ligar")})
        e0(self, tipo, **k)

    def fala_(self, *a, **k): b0(self, *a, **k); boca[0] = self; threading.Thread(target=ordens, daemon=True).start()

    def ouve(self, fonte, *a, **k):
        barra = k.get("ao_barrar") or (lambda q: None); k["ao_barrar"] = lambda q: (conta("barrou", texto=q), barra(q)); o0(self, fonte, *a, **k); ouvido[0] = self

    def falas(self):
        n = f0(self); [conta("ouvi", texto=str(t)) for t, _ in n]; return n if vivo[0] else []

    def ordens():
        while True:
            f = os.path.join(P, "ordens.txt")
            try: l = open(f, encoding="utf-8-sig").read().splitlines(); os.remove(f)
            except OSError: l = []
            for x in l:
                conta("ordem", texto=x)
                if x.startswith("dizer "): boca[0].dizer(x[6:])
                if x in ("vivo", "morto"): vivo[0] = x == "vivo"
                if x == "situacao": m = ouvido[0] and ouvido[0].fonte; conta("situacao", limpo=getattr(m, "limpo", None), modo=getattr(m, "modo", None), falando=boca[0].falando())
            time.sleep(.05)
    s0 = O._serve

    def serve(self, texto, frase, espera=0.0, contar=False):
        r = s0(self, texto, frase, espera, contar); contar and conta("julgou", texto=texto, vale=bool(r)); return r
    O._serve = serve
    C.__init__, C.enviar, B.__init__, O.__init__, O.falas = nasce, enviar, fala_, ouve, falas
