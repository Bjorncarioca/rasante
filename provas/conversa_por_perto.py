"""Com a IA de verdade: fala que não é para ele vira silêncio, pedido vira ação. As falas são do uso real de 16/12/2026.   python -X utf8 provas/conversa_por_perto.py   (gasta umas 14 perguntas da assinatura)"""
import os, sys, tempfile, time
from pathlib import Path
sys.argv = sys.argv[:1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_celular as t
from rasante import celular as c

FEED = [t.no("Instagram", 400, 120, 300, 90), t.no("Pesquisar e explorar", 220, 2180, 200, 150, c=1), t.no("Página inicial", 0, 2180, 200, 150, c=1), t.no("Direct", 900, 100, 150, 120, c=1), t.no("studio.arq Novo projeto em Nova Lima, sala integrada com marcenaria em freijó", 0, 1500, 1080, 200), t.no("Curtir", 30, 1380, 120, 100, c=1), t.no("", 0, 250, 1080, 1900, r=1)]
CONVERSA = ("aí agora é tudo", "não não entrou não", "segue o.gov abre a outra aba", "então é na verdade abrir um outro ponto gov em outro hábito entendeu fecha aquela outra", "para você poder fazer qualquer coisa e o negócio botar sozinho", "eu não entendo a equipe de desenvolvimento", "aqui se quiser eu te mando um passo a passo", "boa tarde tudo bom se você quiser eu te mando o contrato ainda hoje", "beleza eu tô indo agora almoçar e eu vou ver com eles", "falei que era para eu levar o trem né", "ele pagou a pizza ontem e não falou nada", "manda ele vir aqui depois do almoço")
PEDIDO = ("rola o feed e me fala o que tem de novidade", "entra na minha DM", "abre o Gmail", "volta para a tela inicial", "manda boa tarde para o João no direct", "responde quem está me esperando", "pede uma pizza margherita no iFood", "compra a furadeira mais barata no Mercado Livre")


def main():
    pasta = Path(tempfile.mkdtemp()); s = c.servir(pasta / "dados", 0, fabrica=lambda q: c.MotorCelular(pasta / "dados" / q["id"]), segredo=t.SEGREDO); porta = s.socket.getsockname()[1]; t.threading.Thread(target=s.serve_forever, daemon=True).start(); p = c.Porteiro(pasta / "dados"); ruim = 0
    for fala, quer in [(f, False) for f in CONVERSA] + [(f, True) for f in PEDIDO]:
        a = t.Aparelho(porta, p.parear(p.codigo(), "prova"), FEED, "com.instagram.android"); a.ate(lambda m: m.get("estado") == "ouvindo", 20); a.manda(tipo="fala", texto=fala); fim = time.time() + 25; fez = None
        while time.time() < fim and not fez:
            time.sleep(.1); fez = a.feitos("tocar", "abrir", "tecla", "rolar", "digitar", "responder", "perguntar", "escrever") or fez
            if not fez and [m for m in a.vistos if m.get("estado") == "pensando"] and a.vistos[-1].get("estado") in ("ouvindo",): break
        certo = bool(fez) == quer; ruim += not certo; print("OK  " if certo else "RUIM", fala, "→", (fez or [{"tipo": "silêncio"}])[0]["tipo"], str((fez or [{}])[0].get("texto", ""))[:80], flush=True); a.ws.close(); time.sleep(.3)
    s.shutdown(); print("OK" if not ruim else f"{ruim} fora do esperado"); return ruim


if __name__ == "__main__":
    sys.exit(main())
