package com.rasante.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.content.pm.ServiceInfo;
import android.graphics.Rect;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Log;
import android.view.WindowManager;
import org.json.JSONException;
import org.json.JSONObject;
import java.nio.ByteBuffer;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;
import okhttp3.WebSocket;
import okhttp3.WebSocketListener;
import okio.ByteString;

/** De abrir até fechar: liga o acesso à tela, a camada, o ouvido e a conversa com o servidor, e desfaz tudo no fim. Quem decide é o servidor; aqui só se vê, se ouve e se toca. */
public class Sessao extends Service implements Camada.Ouvinte, Ouvido.Ouvinte {
    static volatile boolean aberta, viva;      // `viva`: o serviço existe, aberto ou só ouvindo o nome
    private Chamado chamado; private Espera espera; private boolean acordado; /* quem abriu foi o assistente do computador */ private static String ouvirDe; private boolean nomePelaRede; static volatile boolean ouveNome;
    static volatile Sessao eu;
    private static final Set<String> DESENHO = Set.of("estado", "legenda", "voar", "clicar", "rolar", "digitar", "perguntar", "responder", "escrever", "anotar", "limpar", "recado", "mirar", "voz", "config", "criar");
    private static final OkHttpClient REDE = new OkHttpClient.Builder().pingInterval(15, TimeUnit.SECONDS).connectTimeout(8, TimeUnit.SECONDS).readTimeout(0, TimeUnit.SECONDS).build();

    private final Handler h = new Handler(Looper.getMainLooper()); private Camada camada; private Ouvido ouvido; private WebSocket fio; private volatile boolean pendente; private boolean conectado, saindo; private Intent reabrir; private int tentou; private String pedido, gravada; private long ultimaArvore, avisouVoz = -99_999;
    private ExecutorService maos, olhos, leitor; private Voz voz; private Boca boca; private volatile android.net.Uri obra; private volatile String obraTipo = "image/png";

    static void fechar(Context c, String porque) { Sessao s = eu; if (s != null) s.h.post(() -> s.sair(porque)); }

    @Override public IBinder onBind(Intent i) { return null; }
    @Override public void onConfigurationChanged(android.content.res.Configuration n) { super.onConfigurationChanged(n); h.postDelayed(() -> { if (camada != null) camada.virou(); if (armada != null && armada.denso != getResources().getDisplayMetrics().density) { desarmar(); armar(); } mudou(); }, 60); }
    @Override public int onStartCommand(Intent i, int f, int id) {
        if (i == null) { Chamado.conta(this, "voltou"); Guarda.acesso(this, false); Voltou.avisar(this); stopSelf(); return START_NOT_STICKY; }      // o Android encerrou o Rasante para economizar e o trouxe de volta: sem um toque dela, o microfone não liga
        NotificationManager n = getSystemService(NotificationManager.class); n.createNotificationChannel(new NotificationChannel("aberto", "Rasante aberto", NotificationManager.IMPORTANCE_LOW));
        viva = true; startForeground(1, aviso(i != null && i.getBooleanExtra("vigiar", false) && !aberta), ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE);
        if (i != null && i.hasExtra("vigiar")) { if (!aberta && !saindo) { ouvirDe = i.getStringExtra("gravada"); descansar(); } return START_STICKY; }
        if (saindo) { reabrir = i; return START_STICKY; }      // chamaram de novo enquanto a ave ainda saía: abre assim que ela sair
        if (eu != null && camada != null) { String p = i.getStringExtra("pedido"); if (p != null) manda(o("pedido").put2("texto", p)); return START_STICKY; }
        Tempo.zera("toque", SystemClock.uptimeMillis()); comecar(i); return START_STICKY;
    }
    /** Aberto: toque fecha. Só ouvindo o nome: toque abre. */
    private Notification aviso(boolean nome) {
        PendingIntent toque = PendingIntent.getActivity(this, 2, new Intent(this, Abrir.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this, "aberto").setSmallIcon(R.drawable.ave).setContentTitle(nome ? "Diga «Rasante, ativar»" : "Rasante está ouvindo").setContentText(nome ? nomePelaRede ? "Só escuto o meu nome; quem escreve é o reconhecimento do Google" : "Só escuto o meu nome. Não vejo a tela." : "Toque para fechar").setContentIntent(toque).setOngoing(true).build();
    }
    /** Fechado: fica ouvindo só o nome, se ela quis; senão, vai embora de vez. */
    private void descansar() {
        if (!Guarda.jeito(this, "chamar") || !Guarda.ouve(this)) { parar(); return; }
        lerApps(); h.postDelayed(armar, 1500); getSystemService(NotificationManager.class).notify(1, aviso(true)); if (chamado != null) return; Voz v = voz != null ? voz : new Voz(this);
        chamado = new Chamado(this, v, new Chamado.Ouvinte() {
            @Override public void chamou(String pedido) {
                if (getSystemService(android.app.KeyguardManager.class).isKeyguardLocked()) { Chamado.conta(Sessao.this, "bloqueado"); tremer(); Boca b = new Boca(Sessao.this); b.falar("Desbloqueie o celular para eu começar."); h.postDelayed(b::fechar, 6000); return; }
                tremer(); Log.i("Rasante", "chamaram"); comecar(new Intent().putExtra("pedido", pedido.isEmpty() ? null : pedido)); getSystemService(NotificationManager.class).notify(1, aviso(false));
            }
            @Override public void talvez() { lerApps(); }
            @Override public void quase() {      // se não era o chamado, o Piloto desliga sozinho em quatro segundos; se ele nem chegou a ligar, desliga-se daqui
                if (aberta || getSystemService(android.app.KeyguardManager.class).isKeyguardLocked()) return; Piloto.adiado = SystemClock.uptimeMillis(); if (Piloto.eu != null || Guarda.travado(Sessao.this) || !Guarda.acesso(Sessao.this, true)) return;
                adiantei = SystemClock.uptimeMillis(); h.postDelayed(() -> { if (eu == null && Piloto.eu == null) Guarda.acesso(Sessao.this, false); }, 6000);
            }
            @Override public void pelaRede() { nomePelaRede = true; getSystemService(NotificationManager.class).notify(1, aviso(true)); }
            @Override public void mudou(boolean ouvindo) { ouveNome = ouvindo; if (espera == null) espera = new Espera(Sessao.this, Sessao.this::pediram); espera.ligar(ouvindo); Log.i("Rasante", ouvindo ? "ouvindo o nome" : "parei de ouvir o nome"); }
        }, Guarda.teste(this) ? ouvirDe : null); ouvirDe = null;
    }
    /** O assistente do computador pediu algo para fazer aqui: abre, e o servidor entrega o pedido. Com o celular bloqueado, um aviso. */
    private void pediram(String de, String texto) {
        if (aberta || chamado == null) return; if (!getSystemService(android.app.KeyguardManager.class).isKeyguardLocked()) { tremer(); acordado = true; comecar(new Intent()); getSystemService(NotificationManager.class).notify(1, aviso(false)); return; }
        NotificationManager n = getSystemService(NotificationManager.class); n.createNotificationChannel(new NotificationChannel("pedido", "Pedidos do computador", NotificationManager.IMPORTANCE_HIGH)); n.notify(3, new Notification.Builder(this, "pedido").setSmallIcon(R.drawable.ave).setContentTitle(de + " pediu para fazer no celular").setContentText(texto).setStyle(new Notification.BigTextStyle().bigText(texto)).setAutoCancel(true).setContentIntent(PendingIntent.getActivity(this, 5, new Intent(this, Abrir.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE)).build());
    }
    // ── o que se adianta enquanto o nome ainda está sendo escrito (20/12/2026: do chamado até a ave eram 4 a 7 s, tudo em fila) ──
    private Camada armada; private long adiantei = -99_999; private final Runnable armar = this::armar;
    private void desarmar() { h.removeCallbacks(armar); if (armada != null) { armada.fechar(); armada = null; } }
    private void armar() { h.removeCallbacks(armar); if (armada != null && armada.morreu) desarmar(); if (armada == null && camada == null && !saindo) armada = new Camada(this, this); }
    /** Os aplicativos instalados, nome → pacote. Ler os nomes de todos leva perto de um segundo: lê-se fora da linha principal, e de antemão. */
    private static volatile java.util.Map<String, String> instalados; private static final java.util.concurrent.atomic.AtomicBoolean lendoApps = new java.util.concurrent.atomic.AtomicBoolean();
    private void lerApps() { if (lendoApps.compareAndSet(false, true)) new Thread(() -> { try { instalados = lista(); } catch (RuntimeException e) { Log.w("Rasante", "aplicativos", e); } finally { lendoApps.set(false); } }, "aplicativos").start(); }
    private java.util.Map<String, String> lista() { java.util.Map<String, String> m = new java.util.LinkedHashMap<>(); PackageManager pm = getPackageManager(); for (ResolveInfo r : pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0)) if (!r.activityInfo.packageName.equals(getPackageName())) m.putIfAbsent(r.loadLabel(pm).toString(), r.activityInfo.packageName); return m; }
    private void pararChamado() { if (espera != null) espera.ligar(false); if (chamado != null) { chamado.desligar(); chamado = null; ouveNome = false; } }
    private android.content.BroadcastReceiver provas;
    /** Só na versão de teste: o pedido chega como se tivesse sido falado, sem abrir janela nenhuma por cima. */
    private void ouvirProvas() { if (!Guarda.teste(this) || provas != null) return; provas = new android.content.BroadcastReceiver() { @Override public void onReceive(Context c, Intent i) { String t = i.getStringExtra("texto"); if (t != null) frase(t); String d = i.getStringExtra("diz"); if (d != null && boca != null) boca.falar(d); String g = i.getStringExtra("grava"); if (g != null && boca != null) boca.gravar(g, new java.io.File(getFilesDir(), "tts.wav")); } }; registerReceiver(provas, new android.content.IntentFilter("com.rasante.PROVA"), Context.RECEIVER_EXPORTED); }
    private void comecar(Intent i) {
        ouvirProvas(); lerApps(); boolean jaPedi = SystemClock.uptimeMillis() - adiantei < 3000; adiantei = -99_999;
        eu = this; aberta = true; saindo = false; vezes++; getSystemService(NotificationManager.class).cancel(3); tentou = 0; pendente = false; pedido = i == null ? null : i.getStringExtra("pedido"); gravada = i == null ? null : i.getStringExtra("gravada"); novasMaos();
        if (Piloto.eu != null) aoLigar();
        else if (jaPedi) { int v = vezes; h.postDelayed(() -> { if (v == vezes && eu == this && !saindo && camada == null && Piloto.eu == null) ligarAcesso(); }, 2000); }      // já está ligando
        else ligarAcesso();
        pararChamado(); if (Piloto.eu == null && camada == null) armar();      // aberto pelo toque: monta a folha enquanto o acesso liga
    }
    private int vezes;      // quantas vezes ele já abriu: o que ficou agendado numa vez não fecha a seguinte
    private void desiste(long ms) { int v = vezes; h.postDelayed(() -> { if (v == vezes && eu == this && camada == null) sair(""); }, ms); }
    private void ligarAcesso() {
        int v = vezes;
        if (Guarda.travado(this)) { Guarda.acesso(this, false); h.postDelayed(() -> { if (v == vezes && eu == this && !saindo && Piloto.eu == null) Guarda.acesso(this, true); }, 700); desiste(8700); }
        else if (!Guarda.acesso(this, true)) { sair(""); startActivity(new Intent(this, Painel.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }
        else desiste(8000);
    }

    /** O acesso à tela ficou pronto. */
    void aoLigar() { h.post(() -> {
        if (camada != null || saindo || eu != this || Piloto.eu == null) return; Tempo.marca("acesso");
        armar(); camada = armada; armada = null; camada.mostrar(Piloto.eu); Tempo.marca("camada"); camada.diz(o("estado").put2("estado", "chegando")); Piloto.aoMudar = this::mudou; if (Guarda.jeito(this, "falar")) boca = new Boca(this); conectar();
        if (Guarda.ouve(this)) { voz = new Voz(this); ouvido = new Ouvido(this, this, gravada, nomesDosApps(), voz); new Thread(() -> { try { Voz.preparar(this); } catch (Exception e) { Log.w("Rasante", "voz", e); } }, "voz").start(); } Tempo.marca("montou");
    }); }
    void aoDesligar() { h.post(() -> sair("")); }

    /** Conversa nova, mãos novas: o que a conversa anterior tinha pedido e ainda não foi feito não vale mais. */
    private void novasMaos() { if (maos != null) maos.shutdownNow(); if (olhos != null) olhos.shutdownNow(); if (leitor != null) leitor.shutdownNow(); maos = Executors.newSingleThreadExecutor(); olhos = Executors.newSingleThreadExecutor(); leitor = Executors.newSingleThreadExecutor(); }

    // ── a conversa com o servidor ──
    private static final class J extends JSONObject { J put2(String k, Object v) { try { put(k, v); } catch (JSONException e) { throw new IllegalStateException(e); } return this; } }
    private static J o(String tipo) { return new J().put2("tipo", tipo); }
    private void manda(JSONObject m) { WebSocket f = fio; if (f != null && conectado) f.send(m.toString()); }

    private void conectar() {
        if (saindo || eu != this) return;
        fio = REDE.newWebSocket(new Request.Builder().url(Guarda.servidor(this).replaceFirst("^http", "ws")).header("Authorization", "Bearer " + Guarda.senha(this)).build(), new WebSocketListener() {
            @Override public void onOpen(WebSocket w, Response r) { h.post(() -> { if (w != fio || saindo) return; Tempo.marca("rede"); novasMaos(); conectado = true; tentou = 0; caiuEm = 0; if (camada != null) camada.diz(o("recado").put2("texto", "")); manda(ola()); h.removeCallbacks(boletim); h.postDelayed(boletim, 4000); mudou(); if (pedido != null) { manda(o("pedido").put2("texto", pedido)); pedido = null; } else if (guardado != null && SystemClock.uptimeMillis() - guardadoEm < 45_000) { manda(o("fala").put2("texto", guardado)); respondeu = false; vigiaResposta(); } guardado = null; }); }
            @Override public void onMessage(WebSocket w, String t) { if (w == fio) { respondeu = true; chegou(t); } }
            @Override public void onClosing(WebSocket w, int c, String p) { w.close(1000, null); if (w == fio) caiu(c == 4001 ? "Este aparelho não está mais autorizado. Pareie de novo pelo Admin." : null); }
            @Override public void onFailure(WebSocket w, Throwable e, Response r) { Log.w("Rasante", "conexão: " + e + (r == null ? "" : " " + r.code())); if (w == fio) caiu(r != null && (r.code() == 401 || r.code() == 403) ? "Este aparelho não está autorizado. Pareie de novo pelo Admin." : null); }
        });
    }
    private void caiu(String deVez) { h.post(() -> {
        conectado = false; if (saindo) return; if (deVez != null) { sair(deVez); return; }
        long t = SystemClock.uptimeMillis(); if (caiuEm == 0) { caiuEm = t; Chamado.conta(this, "rede"); } if (t - caiuEm > 4 * 60_000) { sair("Continuo sem internet. Me chame quando ela voltar."); return; }      // antes ele ia embora em dez segundos, e parecia defeito (Castro, 16/12/2026)
        if (++tentou > 1 && camada != null) camada.diz(o("recado").put2("texto", guardado != null ? "Sem internet. Pedido guardado" : "Sem internet: só o básico").put2("fica", true)); h.postDelayed(this::conectar, Math.min(4000, 400L * tentou));
    }); }
    private long caiuEm, guardadoEm; private String guardado; private volatile boolean respondeu = true;
    /** O pedido foi, e nada volta: a culpa é da internet, e ela precisa saber. */
    private void vigiaResposta() { h.removeCallbacks(lenta); h.postDelayed(lenta, 3500); }
    private final Runnable lenta = () -> { if (!respondeu && !saindo && conectado && camada != null) { Chamado.conta(this, "lenta"); camada.diz(o("recado").put2("texto", "Internet lenta. Aguarde…").put2("fica", true)); } };
    /** Sem internet: o que dá para fazer aqui mesmo, faz; o resto fica guardado e segue assim que ela voltar. */
    private void semRede(String t) {
        String q = Local.entender(t, apps()); Piloto p = Piloto.eu; if (q == null || p == null) { guardado = t; guardadoEm = SystemClock.uptimeMillis(); if (camada != null) camada.diz(o("recado").put2("texto", "Sem internet. Pedido guardado").put2("fica", true)); return; }
        if (q.equals("sair")) { sair(""); return; } Chamado.conta(this, "local"); maos.execute(() -> { String e; try { e = q.startsWith("abrir:") ? p.abrir(q.substring(6)) : p.tecla(q.substring(6)); } catch (InterruptedException x) { return; } tremer(); if (!e.isEmpty()) h.post(() -> { if (camada != null) camada.diz(o("recado").put2("texto", "Não deu: " + e)); }); });
    }
    private java.util.Map<String, String> apps() { java.util.Map<String, String> m = instalados; return m != null ? m : (instalados = lista()); }

    /** Os nomes que ele mais vai dizer: ajudam o reconhecimento a não ouvir «meu Fit» no lugar de «meu feed». */
    private java.util.ArrayList<String> nomesDosApps() { java.util.ArrayList<String> l = new java.util.ArrayList<>(java.util.List.of("Rasante", "rola o feed", "feed", "direct", "stories", "responde", "manda mensagem", "volta", "tela inicial", "notificações", "WhatsApp", "abre", "pesquisa", "grupo")); l.addAll(apps().keySet()); return l; }

    private JSONObject ola() {
        Rect b = getSystemService(WindowManager.class).getMaximumWindowMetrics().getBounds(); JSONObject apps = new JSONObject(apps());
        J jeito = new J(); for (String k : Guarda.JEITOS) jeito.put2(k, Guarda.jeito(this, k)); jeito.put2("so_eu", Guarda.soEu(this));
        JSONObject bat = null; try { bat = Bateria.conta(this); } catch (JSONException ignora) { }
        return o("ola").put2("jeito", jeito).put2("bateria", bat).put2("fechado", fechado()).put2("acordado", acordado).put2("versao", BuildConfig.VERSION_NAME).put2("codigo", BuildConfig.VERSION_CODE).put2("voz_em", voz == null ? -1 : voz.em()).put2("aparelho", Build.MANUFACTURER + " " + Build.MODEL).put2("android", Build.VERSION.SDK_INT).put2("tela", new org.json.JSONArray().put(b.width()).put(b.height())).put2("denso", getResources().getDisplayMetrics().density).put2("apps", apps);
    }

    /** O que houve com ele fechado desde a última vez, e por que o Android o encerrou, se encerrou: sem isto não há como saber por que não atendeu. */
    private JSONObject fechado() {
        try {
            JSONObject j = Chamado.contas(this); Chamado.zerar(this); org.json.JSONArray fins = new org.json.JSONArray(); long visto = Guarda.p(this).getLong("fim_visto", 0), novo = visto;
            for (android.app.ApplicationExitInfo x : getSystemService(android.app.ActivityManager.class).getHistoricalProcessExitReasons(getPackageName(), 0, 6)) if (x.getTimestamp() > visto) { novo = Math.max(novo, x.getTimestamp()); fins.put(new JSONObject().put("em", x.getTimestamp() / 1000).put("razao", x.getReason()).put("diz", String.valueOf(x.getDescription()).substring(0, Math.min(80, String.valueOf(x.getDescription()).length())))); }
            Guarda.p(this).edit().putLong("fim_visto", novo).apply(); return j.put("fins", fins).put("economia", !getSystemService(android.os.PowerManager.class).isIgnoringBatteryOptimizations(getPackageName()));
        } catch (JSONException | RuntimeException e) { return null; }
    }
    /** De dez em dez segundos, e quando abre: como anda o ouvido. Só números; o que foi dito não vai aqui. */
    private final Runnable boletim = new Runnable() { @Override public void run() { if (eu != Sessao.this || saindo) return; Ouvido x = ouvido; if (x != null && conectado) try { manda(o("boletim").put2("versao", BuildConfig.VERSION_NAME).put2("ouvido", x.boletim()).put2("falha", Voz.falhou).put2("chamada", Tempo.conta())); if (Guarda.teste(Sessao.this)) Log.i("Rasante", "TEMPO " + Tempo.conta()); } catch (JSONException ignora) { } h.postDelayed(this, 10_000); } };
    /** A tela mudou: manda o que há nela, uma leitura por vez e com folga entre elas. Num feed com vídeo a tela muda sem parar: as leituras se empilhavam e a foto nunca chegava (Instagram, 16/12/2026). */
    private void mudou() {
        if (pendente || !conectado) return;
        pendente = true; Piloto p = Piloto.eu; long folga = Math.max(180, p == null ? 0 : 3 * p.levou), falta = Math.max(40, folga - (SystemClock.uptimeMillis() - ultimaArvore));
        h.postDelayed(() -> { ExecutorService x = leitor; if (x == null || x.isShutdown()) { pendente = false; return; } x.execute(() -> { int antes = p == null ? 0 : p.mudancas.get(); try { mandaArvore(); } finally { pendente = false; } if (p != null && p.mudancas.get() != antes) h.post(this::mudou); }); }, falta);
    }
    private void mandaArvore() { Piloto p = Piloto.eu; if (p != null) try { manda(p.arvore()); } catch (JSONException | RuntimeException e) { Log.w("Rasante", "árvore", e); } ultimaArvore = SystemClock.uptimeMillis(); }

    private void chegou(String t) {
        try {
            JSONObject m = new JSONObject(t); String q = m.getString("tipo");
            if (m.has("id")) { (q.equals("foto") ? olhos : maos).execute(() -> faz(m, q)); return; }
            if (q.equals("fechar")) { h.post(() -> sair(m.optString("texto"))); return; }
            java.util.concurrent.BlockingQueue<String> g0 = segredo; if (g0 != null && q.equals("limpar") && !m.has("so")) g0.add("");      // o servidor largou o pedido: ninguém mais espera a senha
            if (q.equals("calar")) { if (ouvido != null) ouvido.calar(m.optBoolean("sim")); return; }
            if (q.equals("voz_dela")) { if (voz != null) voz.receber(m.getJSONArray("voz"), m.getLong("em")); return; }
            if (q.equals("jeito")) { org.json.JSONArray g = new org.json.JSONArray(); for (String k : Guarda.JEITOS) if (m.has(k) && Guarda.p(this).edit().putBoolean("jeito_" + k, m.getBoolean(k)).commit()) g.put(k); manda(o("guardei").put2("quais", g)); h.post(this::arrumarBoca); return; }
            if (q.equals("versao")) { Atualiza.saber(this, m.getInt("codigo"), m.optString("versao")); return; }
            if (q.equals("so_ela")) { Guarda.p(this).edit().putBoolean("so_eu", m.optBoolean("sim")).apply(); return; }
            if (ouvido != null) { if (q.equals("perguntar")) ouvido.estrito(true); else if (q.equals("limpar") || q.equals("responder") || q.equals("estado") && !m.optString("estado").equals("perguntando")) ouvido.estrito(false); }
            if (boca != null) { if (q.equals("responder") || q.equals("perguntar") || q.equals("escrever") && m.optBoolean("fim", true)) boca.falar(m.optString("texto")); else if (q.equals("limpar") && !m.has("so")) boca.calar(); }
            if (DESENHO.contains(q) && camada != null) camada.diz(m);
        } catch (JSONException | RuntimeException e) { Log.w("Rasante", "recado", e); }
    }

    /** Quanto a foto leva para subir. Rede ruim (menos de 60 KB por segundo): as próximas vão menores; melhorou, voltam ao tamanho certo. */
    private volatile boolean leve; private void medeSubida(WebSocket w, int tam) { long t0 = SystemClock.uptimeMillis(); h.postDelayed(new Runnable() { @Override public void run() { long t = SystemClock.uptimeMillis() - t0; if (w.queueSize() > 0 && t < 20_000 && w == fio) { h.postDelayed(this, 60); return; } double kbs = tam / 1.024 / Math.max(1, t); if (tam > 20_000) { if (kbs < 60) { if (!leve) Chamado.conta(Sessao.this, "foto_lenta"); leve = true; } else if (kbs > 150) leve = false; } } }, 60); }
    /** Um pedido do servidor: faz e responde com o mesmo número. */
    private void faz(JSONObject m, String q) {
        Piloto p = Piloto.eu; String erro = ""; J r = new J(); int id = m.optInt("id"); boolean abriu = false; Camada ca = camada;
        try {
            if (ca != null && (q.equals("tocar") || q.equals("arrastar") || q.equals("rolar"))) { float gx = (float) m.optDouble("x"), gy = (float) m.optDouble("y"); Rect t = getSystemService(WindowManager.class).getMaximumWindowMetrics().getBounds(); abriu = q.equals("rolar") ? ca.abrirCaminho(gx, t.height() * .25f, gx, t.height() * .75f) : ca.abrirCaminho(gx, gy, (float) m.optDouble("x2", gx), (float) m.optDouble("y2", gy)); }
            r.put("id", id); if (p == null) throw new IllegalStateException("sem acesso à tela"); float x = (float) m.optDouble("x"), y = (float) m.optDouble("y");
            switch (q) {
                case "foto": {
                    long t0 = SystemClock.uptimeMillis(); p.assentar(m.optInt("desde", -1), m.optLong("mudar"), m.optLong("parar")); long t1 = SystemClock.uptimeMillis(); int n = p.mudancas.get(); byte[] f = p.foto(Math.min(m.optInt("largura", 720), leve ? 540 : 2000), leve ? 55 : 72); long t2 = SystemClock.uptimeMillis(); JSONObject a = p.arvore(); manda(a); r.put("n", n); r.put("ms", new org.json.JSONArray().put(t1 - t0).put(t2 - t1).put(SystemClock.uptimeMillis() - t2).put(a.getJSONArray("nos").length()));      // a árvore é lida depois da foto: é ela que confere o toque
                    if (f == null) erro = "protegida"; else if (f.length == 0) erro = "a tela estava trocando e não saiu na foto"; else { WebSocket w = fio; if (w != null) { w.send(ByteString.of(ByteBuffer.allocate(4 + f.length).putInt(id).put(f).array())); medeSubida(w, f.length); } r.put("tam", f.length); } break;
                }
                case "tocar": if (!m.optBoolean("ja")) voa(m, x, y); if (camada != null) camada.diz(o("clicar").put2("x", x).put2("y", y)); tremer(); r.put("n", p.mudancas.get()); if (!p.tocar(x, y, m.optBoolean("segura"))) erro = "o Android não deixou tocar ali"; break;
                case "arrastar": r.put("n", p.mudancas.get()); if (!p.arrastar(x, y, (float) m.getDouble("x2"), (float) m.getDouble("y2"))) erro = "não arrastou"; break;
                case "rolar": r.put("n", p.mudancas.get()); if (!p.rolar(x, y, m.getInt("linhas"))) erro = "não rolou"; break;
                case "digitar": r.put("n", p.mudancas.get()); erro = p.digitar(m.getString("texto")); break;
                case "tecla": r.put("n", p.mudancas.get()); erro = p.tecla(m.getString("tecla")); break;
                case "abrir": r.put("n", p.mudancas.get()); erro = p.abrir(m.getString("o_que")); break;
                case "trazer": r.put("ok", p.trazer(m.getString("u"))); break;
                case "copiar": p.copiar(m.getString("texto")); break;
                case "senha": erro = senha(p, m.optString("lugar"), m.optBoolean("guardada", true), m.optString("aviso"), r); break;
                case "guardar": {      // a imagem que a ave acabou de criar: primeiro a galeria, depois a tela
                    byte[] b = android.util.Base64.decode(m.getString("src"), android.util.Base64.DEFAULT); obraTipo = m.optString("mime", "image/png"); obra = Galeria.guardar(this, b, obraTipo, m.getString("nome"));
                    if (ca != null) ca.diz(o("criar").put2("estado", "pronta").put2("arte", "imagem").put2("src", Galeria.leve(b, 1100)).put2("arquivo", obra.toString()).put2("mandar", true).put2("formato", m.optString("formato")).put2("texto", m.optString("texto")).put2("penas", m.optInt("penas")).put2("saldo", m.optInt("saldo")).put2("por", m.optString("por"))); tremer(); r.put("arquivo", obra.toString()); break;
                }
                case "mudou": { long fim = SystemClock.uptimeMillis() + m.optLong("espera"); while (p.mudancas.get() <= m.getInt("desde") && SystemClock.uptimeMillis() < fim) Thread.sleep(15); r.put("sim", p.mudancas.get() > m.getInt("desde")); break; }
                case "arvore": p.assentar(m.optInt("desde", -1), m.optLong("mudar"), m.optLong("parar")); manda(p.arvore()); break;
                default: erro = "não conheço " + q;
            }
        } catch (JSONException | InterruptedException | java.io.IOException | RuntimeException e) { Log.w("Rasante", q, e); erro = e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage(); }
        finally { if (abriu) ca.fecharCaminho(); }
        if (erro != null && !erro.isEmpty()) r.put2("erro", erro); manda(r);
    }
    // ── a senha: ela fala, o aparelho digita. Nem o servidor nem a IA veem
    private volatile java.util.concurrent.BlockingQueue<String> segredo; private volatile boolean falaViva, resto; private volatile long calouEm = -99_999; private String posEm = ""; private long posQuando;      // esperando a senha: a fala vem para cá e não sai do aparelho («f…» falada, «e…» escrita, vazio: largou). `resto`: a frase que começou com a senha em aberto ainda não acabou
    private static final long ESPERA_SENHA = 90_000, RESPIRA = 2500;      // quanto espera ela começar; quanto silêncio fecha a senha: quem soletra faz pausa, e o ouvido fecha a frase em meio segundo
    private String senha(Piloto p, String lugar, boolean vale, String aviso, J r) throws InterruptedException {
        if (!p.senhaEmFoco()) return "não há campo de senha em foco: toque no campo da senha e mande «senha» de novo";
        String dono = p.dono(); if (!lugar.isEmpty() && !dono.equals(lugar) && !dono.startsWith("site:" + lugar + "|")) lugar = "";      // não é de quem o servidor disse: nem se usa a guardada, nem se guarda
        boolean errou = !lugar.isEmpty() && lugar.equals(posEm) && SystemClock.uptimeMillis() - posQuando < 240_000; String s = vale && !errou ? Cofre.abrir(this, lugar) : null; boolean nova = s == null, guarda = false;
        if (nova) {
            java.util.concurrent.BlockingQueue<String> f = new java.util.concurrent.LinkedBlockingQueue<>(); String onde = nomeDoLugar(lugar), de = onde.isEmpty() ? "" : " de " + onde, pede = aviso + (errou ? "A senha guardada" + de + " não serviu: fale a certa." : "Fale a senha" + de + "."), depois = null; java.util.List<String> partes = new java.util.ArrayList<>();      // numa frase só: em voz alta sai só a primeira
            if (falaViva) { long ate = SystemClock.uptimeMillis() + 3000; while (falaViva && SystemClock.uptimeMillis() < ate) Thread.sleep(50); Thread.sleep(900); }      // a frase que ela já tinha começado é pedido, não é a senha
            segredo = f; boolean aqui = ouvido == null || ouvido.aqui();
            h.post(() -> { if (ouvido != null) ouvido.estrito(false); if (boca != null) boca.falar(pede); if (camada != null) camada.diz(o("segredo").put2("sim", true)); if (camada != null) camada.diz(o("responder").put2("texto", pede + (aqui ? " Só este celular ouve: ela não vai para a IA." : " Ela não vai para a IA, mas neste celular quem escreve o que você fala é o Google: se preferir, digite.") + " Letra grande: «maiúscula M». Para eu guardar, termine com «e guarda».")); });
            try {
                long fim = SystemClock.uptimeMillis() + ESPERA_SENHA, ultima = 0;
                while (s == null && !saindo) {
                    String t = f.poll(150, TimeUnit.MILLISECONDS); long agora = SystemClock.uptimeMillis();
                    if (t != null) {
                        if (t.isEmpty()) break; boolean escrita = t.charAt(0) == 'e'; t = t.substring(1); String q = Ditada.ordem(t); if (q.equals("desiste")) break; if ("sair".equals(Local.entender(t, java.util.Map.of()))) { depois = t; break; }      // «Rasante, parar» vale sempre
                        if (escrita) { Ditada.Dita d = Ditada.escrita(t); if (!d.senha().isEmpty()) { s = d.senha(); guarda = d.guarda(); } continue; }
                        if (q.equals("de novo")) partes.clear(); else if (q.isEmpty()) partes.add(t); ultima = agora; fim = Math.max(fim, agora + (q.isEmpty() ? 30_000 : ESPERA_SENHA)); continue;
                    }
                    boolean quieta = !falaViva && agora - Math.max(ultima, calouEm) > RESPIRA, acabou = agora > fim && (quieta || agora > fim + 15_000);
                    if (!partes.isEmpty() && (quieta || acabou)) { Ditada.Dita d = Ditada.ler(String.join(", ", partes)); partes.clear(); if (!d.senha().isEmpty()) { s = d.senha(); guarda = d.guarda(); break; } }      // a senha inteira, com as pausas dela
                    if (acabou) break;
                }
            } catch (InterruptedException e) { h.post(() -> { if (!saindo && boca != null) boca.falar("Parei de ouvir a senha: não fale agora."); if (!saindo && camada != null) camada.diz(o("recado").put2("texto", "Parei de ouvir a senha: não fale agora")); }); throw e; }      // a internet caiu e voltou no meio
            finally { resto = falaViva || SystemClock.uptimeMillis() - calouEm < 1500; segredo = null; if (resto && !falaViva) h.postDelayed(() -> resto = false, 2000); h.post(() -> { if (camada != null) { camada.diz(o("segredo").put2("sim", false)); camada.diz(o("limpar")); } }); }
            if (depois != null) { String t = depois; resto = false; h.postDelayed(() -> frase(t), 150); }
            if (s == null) return "ela não disse a senha: pare aqui com «pronto Quando quiser, diga: coloca a senha». Não peça a senha: o que ela dissesse agora viria para você";
        }
        for (long ate = SystemClock.uptimeMillis() + 1500; !mesmo(p.dono(), dono); Thread.sleep(60)) if (SystemClock.uptimeMillis() > ate) return "não preenchi: a tela mudou enquanto ela falava. Volte ao campo da senha e mande «senha» de novo";      // ela demorou, e o campo em foco pode ser o de outro aplicativo
        String e = p.porSenha(s); if (!e.isEmpty()) return e; String l = lugar, valor = s;
        posEm = nova ? "" : l; posQuando = SystemClock.uptimeMillis(); if (guarda) { boolean g = Cofre.guardar(this, l, valor); h.post(() -> { if (camada != null) camada.diz(o("recado").put2("texto", g ? "Senha guardada neste celular" : "Não consegui guardar a senha")); }); }
        r.put2("de", nova ? "falada" : "guardada"); return "";
    }
    /** O campo ainda é do mesmo dono? A barra do navegador some quando a página rola: sem endereço para ler, vale o mesmo navegador. */
    private static boolean mesmo(String a, String b) { return a.equals(b) || a.startsWith("site:") && b.equals("web:" + a.substring(a.indexOf('|') + 1)) || b.startsWith("site:") && a.equals("web:" + b.substring(b.indexOf('|') + 1)); }
    private String nomeDoLugar(String l) { if (!l.startsWith("app:")) return l; try { PackageManager pm = getPackageManager(); return pm.getApplicationLabel(pm.getApplicationInfo(l.substring(4), 0)).toString(); } catch (PackageManager.NameNotFoundException e) { return ""; } }
    /** «Esquece a senha do Instagram», «quais senhas você guardou?»: respondido aqui mesmo. */
    private boolean dasSenhas(String t, boolean escrita) {
        Ditada.Sobre q = Ditada.sobre(t); if (q == null) return false; java.util.Set<String> tem = Cofre.lugares(this); java.util.List<String> nomes = new java.util.ArrayList<>(), foi = new java.util.ArrayList<>(); for (String x : tem) nomes.add(nomeDoLugar(x)); String d = nomes.isEmpty() ? "Não guardei nenhuma senha." : "Guardei senha de: " + String.join(", ", nomes) + ".";
        if (q.que().equals("todas") || q.que().equals("de")) {
            for (String x : tem) if (q.que().equals("todas") || (Nome.liso(nomeDoLugar(x)) + " " + Nome.liso(x)).replaceAll("[^a-z0-9 ]", "").contains(q.onde())) { foi.add(nomeDoLugar(x)); Cofre.esquecer(this, x); }
            if (foi.isEmpty() && !q.certo()) return false;      // «tira a senha do PDF»: é um pedido, e a IA faz
            d = foi.isEmpty() ? "Não tenho senha guardada disso. " + d : "Esqueci a senha de " + String.join(", ", foi) + ".";
        } else if (q.que().equals("qual") && !nomes.isEmpty()) d += " Diga «esquece a senha de» e o nome.";
        String diz = d; if (camada != null && escrita) camada.diz(o("estado").put2("estado", "ouvindo")); if (camada != null) camada.diz(o("responder").put2("texto", diz)); if (boca != null) boca.falar(diz); return true;
    }

    /** Um toque leve na mão de quem segura: ele apertou alguma coisa. */
    private void tremer() { try { getSystemService(android.os.Vibrator.class).vibrate(android.os.VibrationEffect.createPredefined(android.os.VibrationEffect.EFFECT_TICK)); } catch (RuntimeException ignora) { } }
    /** A ave voa até lá, e só então o dedo toca. */
    private void voa(JSONObject m, float x, float y) throws InterruptedException { int ms = Math.max(0, Math.min(900, m.optInt("ms", 260))); if (camada != null && ms > 0) { camada.diz(o("voar").put2("x", x).put2("y", y).put2("ms", ms)); Thread.sleep(ms); } }

    // ── o que a pessoa faz ──
    @Override public void acao(String a) {
        if (boca != null) boca.calar();
        if (a.equals("sair")) { sair(""); return; } if (a.equals("configurar")) { startActivity(new Intent(this, Painel.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); return; }
        java.util.concurrent.BlockingQueue<String> g = segredo; if (g != null) { if (a.startsWith("pedido:")) { g.add("e" + a.substring(7)); return; } if (a.equals("parar") || a.equals("nao")) g.add(""); }      // escrita na nossa caixa: também não sai daqui; e o botão de parar solta a espera
        if (a.equals("obra-fechada")) return;
        if (a.equals("abrir-obra") || a.equals("mandar-obra")) {      // a folha da ave fica por cima de tudo: sai da frente antes de o outro aplicativo abrir
            if (camada != null) camada.diz(o("limpar").put2("so", "obra")); if (obra != null) try { startActivity(a.equals("abrir-obra") ? Galeria.ver(obra, obraTipo) : Galeria.mandar(this, obra, obraTipo)); } catch (RuntimeException e) { Log.w("Rasante", "obra", e); avisa("Não consegui abrir. Ela está na galeria, no álbum Rasante."); } return;
        }
        if (a.startsWith("copiar-folha:")) { Piloto p = Piloto.eu; if (p != null) p.copiar(a.substring(13)); return; }
        if (a.startsWith("pedido:") && dasSenhas(a.substring(7), true)) return;      // digitado vale como falado: o cofre é daqui, e o servidor diria que não há senha nenhuma
        manda(a.startsWith("pedido:") ? o("pedido").put2("texto", a.substring(7)) : o("acao").put2("acao", a));
    }
    @Override public void toque(long quando) { Piloto p = Piloto.eu; if (p != null && !p.foiNosso(quando)) manda(o("toque")); }

    // ── o que a pessoa fala ──
    @Override public boolean secreta() { return segredo != null || resto; }
    @Override public void parcial(String t) { if (secreta()) { if (camada != null) camada.diz(o("legenda").put2("texto", "•".repeat(Math.max(3, Math.min(14, t.length())))).put2("fim", false)); return; } if (camada != null) camada.diz(o("legenda").put2("texto", t).put2("fim", false)); }
    @Override public void frase(String t) { java.util.concurrent.BlockingQueue<String> g = segredo; if (g != null) { if (camada != null) camada.diz(o("legenda").put2("texto", "••••••").put2("fim", true)); g.add("f" + t); return; }
        if (resto) { resto = false; if (camada != null) camada.diz(o("limpar").put2("so", "legenda")); return; }      // começou com a senha em aberto: não vira pedido
        if (dasSenhas(t, false)) return; if (camada != null) camada.diz(o("legenda").put2("texto", t).put2("fim", true)); if (!conectado) { semRede(t); return; } respondeu = false; manda(o("fala").put2("texto", t)); vigiaResposta(); }
    private void arrumarBoca() { boolean q = Guarda.jeito(this, "falar"); if (q && boca == null && !saindo && camada != null) boca = new Boca(this); else if (!q && boca != null) { boca.fechar(); boca = null; } }
    @Override public boolean ecoa() { Boca b = boca; return b != null && b.ecoa(); }
    @Override public boolean repete(String t) { Boca b = boca; return b != null && b.repete(t); }
    @Override public void interrompeu() { if (boca != null) boca.calar(); }
    /** Conversa por perto: some da tela sem virar pedido. Um aviso curto, de vez em quando: se era ela, precisa saber que deve repetir. */
    @Override public void outraVoz(boolean curta) { manda(o("outra_voz")); if (camada == null) return; camada.diz(o("limpar").put2("so", "legenda")); long t = SystemClock.uptimeMillis(); if (!curta && t - avisouVoz > 12_000) { avisouVoz = t; camada.diz(o("recado").put2("texto", "Ouvi outra voz")); } }
    @Override public void respirou(String t) { if (secreta()) return; manda(o("respiro").put2("texto", t)); }
    @Override public void falando(boolean sim) { falaViva = sim; if (!sim) { calouEm = SystemClock.uptimeMillis(); if (resto) h.postDelayed(() -> resto = false, 2000); } manda(o("falando").put2("sim", sim)); }
    @Override public void volume(float v, float g, float a) { if (camada != null && v > .015f) camada.diz(o("voz").put2("volume", v).put2("graves", g).put2("agudos", a)); }
    @Override public void avisa(String t) { if (camada == null) return; camada.diz(o("recado").put2("texto", t).put2("fica", true)); h.postDelayed(() -> { if (camada != null) camada.diz(o("recado").put2("texto", "")); }, 7000); }
    @Override public void erro(String porque, boolean grave) { if (camada != null) camada.diz(o("responder").put2("texto", "Não estou ouvindo: " + porque + ". Você pode digitar o pedido.")); }

    /** Vai embora: a ave sai voando, o microfone e o acesso à tela desligam. */
    void sair(String porque) {
        if (saindo) return;
        h.removeCallbacks(boletim); if (conectado && ouvido != null) try { manda(o("boletim").put2("versao", BuildConfig.VERSION_NAME).put2("ouvido", ouvido.boletim()).put2("falha", Voz.falhou).put2("fim", true)); } catch (JSONException ignora) { }
        saindo = true; aberta = false; Piloto.aoMudar = null; if (ouvido != null) { ouvido.desligar(); ouvido = null; } WebSocket f = fio; fio = null; conectado = false; if (f != null) f.close(1000, null);
        long espera = 0; if (camada != null) { if (porque != null && !porque.isEmpty()) { if (boca != null) boca.falar(porque); camada.diz(o("responder").put2("texto", porque)); espera = 2200; } h.postDelayed(() -> { if (camada != null) camada.diz(o("estado").put2("estado", "saindo")); }, espera); espera += 1250; }
        else if (boca != null) boca.calar();
        h.postDelayed(() -> {
            if (boca != null) { boca.fechar(); boca = null; }
            try { if (camada != null) camada.fechar(); } catch (RuntimeException e) { Log.w("Rasante", "camada", e); } finally { camada = null; }
            if (maos != null) maos.shutdownNow(); if (olhos != null) olhos.shutdownNow(); if (leitor != null) leitor.shutdownNow(); Intent de = reabrir; reabrir = null; if (de != null) { acordado = false; comecar(de); return; }
            acordado = saindo = false; eu = null; try { if (!Guarda.acesso(this, false)) Log.i("Rasante", "o acesso à tela continua ligado"); } finally { if (Atualiza.ha(this) && Atualiza.pode(this) && Atualiza.semCusto(this)) Atualiza.baixar(getApplicationContext(), x -> h.post(() -> { if (eu == null) descansar(); })); else descansar(); }      // aconteça o que acontecer, o acesso desliga
        }, espera);
    }
    private void parar() { if (eu == null && chamado == null) { stopForeground(STOP_FOREGROUND_REMOVE); stopSelf(); } }
    @Override public void onDestroy() { aberta = viva = false; desarmar(); pararChamado(); if (boca != null) { boca.fechar(); boca = null; } if (provas != null) { unregisterReceiver(provas); provas = null; } if (ouvido != null) ouvido.desligar(); for (ExecutorService x : new ExecutorService[]{maos, olhos, leitor}) if (x != null) x.shutdownNow(); if (eu == this) { eu = null; Guarda.acesso(this, false); } super.onDestroy(); }
}
