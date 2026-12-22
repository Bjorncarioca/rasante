"""O aplicativo de verdade num iPhone simulado (só num Mac com Xcode), falando com o servidor de verdade; a IA é de mentira.   python3 provas/prova_iphone.py CAMINHO/Rasante.app PASTA_DAS_FOTOS"""
import json, os, subprocess, sys, tempfile, threading, time, types
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, RAIZ)
from rasante import celular as c, iphone as ip

APP, FOTOS = sys.argv[1], sys.argv[2]; ID = "com.rasante.app"; os.makedirs(FOTOS, exist_ok=True); ruins = []
ROTEIRO = {"avisa a Larissa": "mensagem Larissa | chego em 10 min\npronto", "me lembra": "lembrete 2027-01-05 05:00 | fazer o café\npronto", "avisa o Zé": "mensagem Zé Ninguém | oi\npronto", "faz os dois": "procurar padaria\nnavegar casa\npronto", "quanto é": "pronto 18% de 2.450 é 441.", "marca": "evento 2027-01-05 14:30 60 | Reunião\npronto"}


class Sessao:
    def pedir(s, foto, texto, *a):
        dito = texto.rsplit("Ela disse: ", 1)[-1]; r = types.SimpleNamespace(dito=next((v for k, v in ROTEIRO.items() if k in dito), "pronto Não entendi."), erro="", fim=threading.Event(), muda=lambda: False); r.fim.set(); return r


def ok(certo, que, viu=""):
    print(("certo  " if certo else "ERRADO ") + que + ("" if certo else f"  | vi: {viu}"), flush=True); certo or ruins.append(que)


def sim(*a, espera=60):
    r = subprocess.run(["xcrun", "simctl", *a], capture_output=True, text=True, timeout=espera); return (r.stdout + r.stderr).strip()


def foto(nome):
    subprocess.run(["xcrun", "simctl", "io", "booted", "screenshot", "--type=jpeg", f"{FOTOS}/{nome}.jpg"], capture_output=True, timeout=30)


pasta = tempfile.mkdtemp(); ip.MotorIphone._ia = lambda s: types.SimpleNamespace(c=Sessao(), fechar=lambda: None)
ditos = []; velho = c.Fio.enviar; c.Fio.enviar = lambda s, tipo, **k: (ditos.append({"tipo": tipo, **k}), velho(s, tipo, **k))[-1]
chegou = []; velha = c.Fio.chegou; c.Fio.chegou = lambda s, m: (isinstance(m, dict) and chegou.append(m), velha(s, m))[-1]
s = c.servir(os.path.join(pasta, "dados"), 8790, segredo="segredo-do-admin-so-para-a-prova"); threading.Thread(target=s.serve_forever, daemon=True).start(); p = c.Porteiro(os.path.join(pasta, "dados"))

sim("install", "booted", APP); [print("licença", q, sim("privacy", "booted", "grant", q, ID)[:80]) for q in ("reminders", "calendar", "contacts", "microphone")]; print("mapa", sim("privacy", "booted", "grant", "location", "com.apple.Maps")[:80])      # a pergunta do Mapas fica por cima de tudo o que vem depois
v = os.path.join(pasta, "a.vcf"); open(v, "w", encoding="utf8").write("BEGIN:VCARD\nVERSION:3.0\nN:Brito;Larissa;;;\nFN:Larissa Brito\nTEL;TYPE=CELL:(31) 98888-7777\nEND:VCARD\n"); print("contato", sim("addmedia", "booted", v)[:120])


def abre(nome, *mais, segundos=9):
    """Abre o aplicativo do zero; devolve o que ele escreveu na saída, quando o servidor diz «pronto» ou o tempo acaba."""
    sim("terminate", "booted", ID); time.sleep(.6); ditos.clear(); chegou.clear(); saida = open(f"{FOTOS}/{nome}.txt", "w+", encoding="utf8")
    q = subprocess.Popen(["xcrun", "simctl", "launch", "--console-pty", "booted", ID, "-prova-servidor", "ws://127.0.0.1:8790/rasante/ws", "-prova-mudo", "YES", "-falar", "NO", *mais], stdout=saida, stderr=subprocess.STDOUT)
    fim = time.time() + segundos
    while time.time() < fim and not any(m.get("estado") == "pronto" for m in ditos): time.sleep(.1)
    time.sleep(1.5); foto(nome); q.terminate(); saida.seek(0); return saida.read()


def pede(texto, nome, segundos=9, mais=()):
    """Um pedido escrito; devolve (o que ele abriu, o que o servidor mandou, o que voltou)."""
    l = abre(nome, "-prova-pedido", texto, *mais, segundos=segundos); return [x.split("PROVA abre ")[1].strip() for x in l.splitlines() if "PROVA abre " in x], list(ditos), [m for m in chegou if "id" in m]


sim("launch", "booted", ID); time.sleep(5); foto("0-sem-parear")
l = abre("0-codigo-de-outro", "-prova-link", "rasante://parear?servidor=https%3A%2F%2Foutro.site%2Fws&codigo=abcdefgh1234", segundos=5); ok("PROVA convite false Este código não serve." in l, "link de outro servidor não pareia", l[-300:])
l = abre("0-pareando", "-prova-link", "rasante://parear?servidor=http%3A%2F%2F127.0.0.1%3A8790&codigo=" + p.codigo(), segundos=7); ok("PROVA pareado true" in l, "pareia com o código, e a senha fica nas Chaves do iPhone", l[-300:])
abriu, mandou, voltou = pede("me leva para o Mineirão", "1-rota", 25); ok(any("daddr=Mineir" in u for u in abriu), "a rota abre no mapa do iPhone, sem IA", (abriu, mandou[-4:])); ok(any("erro" not in m for m in voltou), "e o iPhone confirma", voltou)
ola = next((m for m in chegou if m.get("tipo") == "ola"), {}); ok(ola.get("sistema") == "ios" and ola.get("versao") == "0.1.0", "o aparelho se apresenta", ola); ok(any(m.get("tipo") == "pedido" and m.get("agora", "")[:2] == "20" for m in chegou), "o pedido leva a hora do iPhone")
abriu, mandou, voltou = pede("avisa a Larissa que eu chego em 10 minutos", "2-mensagem"); ok(any("5531988887777" in u and "chego" in u for u in abriu), "acha o número na agenda e deixa o texto pronto", (abriu, voltou)); ok("98888" not in json.dumps([mandou, chegou]), "o número não sai do iPhone")
abriu, mandou, voltou = pede("avisa o Zé que eu cheguei", "3-sem-contato"); ok(any("Não achei" in str(m.get("erro")) for m in voltou) and not abriu, "contato que não existe: diz, e não abre nada", (abriu, voltou))
abriu, mandou, voltou = pede("me lembra de fazer o café", "4-lembrete"); ok(any("Lembrete para" in str(m.get("diz")) for m in voltou), "cria o lembrete", voltou)
abriu, mandou, voltou = pede("marca a reunião", "5-agenda"); ok(any("Na agenda" in str(m.get("diz")) for m in voltou), "põe na agenda", voltou)
abriu, mandou, voltou = pede("quanto é 18% de 2.450?", "6-resposta"); ok(any(m["tipo"] == "responder" and "441" in m["texto"] for m in mandou) and not abriu, "responde sem sair do lugar", mandou[-3:])
abriu, mandou, voltou = pede("liga o Bluetooth", "7-bluetooth"); ok(any("atalho" in str(m.get("erro")) for m in voltou), "sem o atalho criado, explica", voltou)
abriu, mandou, voltou = pede("liga o Bluetooth", "7-bluetooth-com-atalho", mais=("-atalho_bluetooth", "YES")); ok(any("run-shortcut" in u and "Rasante%20Bluetooth" in u for u in abriu), "com o atalho criado, roda ele", (abriu, voltou))
abriu, mandou, voltou = pede("faz os dois", "8-dois"); ok(len(abriu) == 1 and "padaria" in abriu[0], "o segundo aplicativo espera ela voltar", abriu)
print("aplicativos na Siri:", os.listdir(os.path.join(APP, "Metadata.appintents")) if os.path.isdir(os.path.join(APP, "Metadata.appintents")) else "NENHUM"); ok(os.path.isdir(os.path.join(APP, "Metadata.appintents")), "a Siri conhece o Rasante")
print(f"\n{len(ruins)} errado(s)"); sys.stdout.flush(); os._exit(bool(ruins))
