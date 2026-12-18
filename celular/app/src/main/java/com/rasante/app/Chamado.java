package com.rasante.app;

import android.annotation.SuppressLint;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.os.BatteryManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.os.PowerManager;
import android.os.SystemClock;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.util.Log;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.List;

/** Com o Rasante fechado, escuta só o próprio nome: «Rasante, ativar». O acesso à tela fica desligado, e nada vai para o servidor. Quatro peneiras, da mais barata para a mais cara: há som? é frase curta? é a voz dela? é o nome?
    Com a tela apagada e fora da tomada, para depois de dez minutos, e volta quando a tela acende. */
final class Chamado {
    interface Ouvinte { void chamou(String pedido); void mudou(boolean ouvindo); void pelaRede(); }
    private static final int HZ = Som.HZ, PASSO = HZ / 20, LARGADO = 10 * 60_000; private static final float CALA = .6f, MINIMA = .45f, MAXIMA = 7f;
    private final Context c; private final Voz voz; private final Ouvinte o; private final String arquivo; private final Handler h = new Handler(Looper.getMainLooper()); private final Bateria bateria;
    private volatile boolean ligado = true, ouvindo; private Thread linha; private SpeechRecognizer r; private int vez; private boolean noAparelho = true;
    private final Runnable descansa = () -> { if (ligado && !tela() && !tomada()) parar(); };
    private final BroadcastReceiver energia = new BroadcastReceiver() { @Override public void onReceive(Context x, Intent i) { ver(); } };

    Chamado(Context c, Voz voz, Ouvinte o, String arquivo) {
        this.c = c; this.voz = voz; this.o = o; this.arquivo = arquivo; bateria = new Bateria(c); IntentFilter f = new IntentFilter(Intent.ACTION_SCREEN_ON); f.addAction(Intent.ACTION_SCREEN_OFF); f.addAction(Intent.ACTION_POWER_CONNECTED); f.addAction(Intent.ACTION_POWER_DISCONNECTED); c.registerReceiver(energia, f, Context.RECEIVER_NOT_EXPORTED); ver();
    }
    private boolean tela() { return c.getSystemService(PowerManager.class).isInteractive(); }
    private boolean tomada() { return c.getSystemService(BatteryManager.class).isCharging(); }
    /** A tela acendeu ou apagou, a tomada entrou ou saiu. */
    private void ver() { if (!ligado) return; bateria.marcar(ouvindo); h.removeCallbacks(descansa); if (tela() || tomada()) comecar(); else h.postDelayed(descansa, LARGADO); }
    private void comecar() { if (ouvindo || !ligado) return; ouvindo = true; bateria.marcar(false); o.mudou(true); int k = ++vez; linha = new Thread(() -> ouvir(k), "chamado"); linha.start(); }
    private void parar() { if (!ouvindo) return; bateria.marcar(true); ouvindo = false; vez++; o.mudou(false); }
    void desligar() { ligado = false; juiz.shutdown(); h.removeCallbacks(descansa); try { c.unregisterReceiver(energia); } catch (IllegalArgumentException ignora) { } parar(); Thread x = linha; if (x != null) try { x.join(400); } catch (InterruptedException ignora) { } if (r != null) { r.destroy(); r = null; } }      // o microfone fica livre antes de o Rasante abrir o dele

    /** O que aconteceu com ele fechado: só contas, nunca o que foi dito. Vai ao servidor na próxima vez que ele abrir, e é por aqui que se descobre por que não atendeu. */
    private void conta(String k) { conta(c, k); }
    static synchronized void conta(Context c, String k) { android.content.SharedPreferences p = Guarda.p(c); p.edit().putInt("fechado_" + k, p.getInt("fechado_" + k, 0) + 1).putLong("fechado_em", System.currentTimeMillis() / 1000).apply(); }
    static synchronized org.json.JSONObject contas(Context c) throws org.json.JSONException { org.json.JSONObject j = new org.json.JSONObject(); android.content.SharedPreferences p = Guarda.p(c); for (java.util.Map.Entry<String, ?> e : p.getAll().entrySet()) if (e.getKey().startsWith("fechado_")) j.put(e.getKey().substring(8), e.getValue()); return j; }
    static synchronized void zerar(Context c) { android.content.SharedPreferences p = Guarda.p(c); android.content.SharedPreferences.Editor d = p.edit(); for (String k : p.getAll().keySet()) if (k.startsWith("fechado_")) d.remove(k); d.apply(); }

    // ── de quem é a voz, com gente falando sem parar em volta ──
    private static final int JANELA = 8 * HZ / 5; private static final float QUENTE = .22f, OUTRA = .12f;      // no meio da conversa, a partir de que nota vale conferir o que foi dito; abaixo de que nota é claramente outra pessoa
    private final java.util.concurrent.ExecutorService juiz = java.util.concurrent.Executors.newSingleThreadExecutor(); private volatile boolean medindo; private volatile float medida = Float.NaN; private volatile boolean chegouMedida;
    private static short[] junta(short[] a, short[] b) { short[] r = java.util.Arrays.copyOf(a, a.length + b.length); System.arraycopy(b, 0, r, a.length, b.length); return r; }

    @SuppressLint("MissingPermission")
    private void ouvir(int k) {
        AudioRecord m = null; InputStream f = null; Chao chao = new Chao(20); short[] q = new short[PASSO], frase = new short[8 * HZ]; short[][] volta = new short[8][]; int iv = 0, n = 0, altos = 0, quieto = 0, passos = 0; boolean longa = false;
        long total = 0, desde = 0, ate = 0, pedida = 0, anteriorFim = -99L * HZ; int devo = 0; boolean quente = false, sua = true, primeira = true; float melhor = 0; short[] anterior = null; medindo = chegouMedida = false; boolean confere = Guarda.soEu(c) && voz.tem();
        try {
            if (arquivo != null) f = new FileInputStream(arquivo);
            else { m = new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, HZ, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, Math.max(4 * HZ, 2 * AudioRecord.getMinBufferSize(HZ, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT))); if (m.getState() != AudioRecord.STATE_INITIALIZED) throw new IllegalStateException("microfone ocupado"); m.startRecording(); Ouvido.NOSSAS.add(m.getAudioSessionId()); }
            byte[] b = new byte[2 * PASSO];
            while (ligado && vez == k) {
                if (f != null) { int l = f.readNBytes(b, 0, b.length); java.util.Arrays.fill(b, l, b.length, (byte) 0); for (int i = 0; i < PASSO; i++) q[i] = (short) (b[2 * i] & 255 | b[2 * i + 1] << 8); Thread.sleep(50); } else if (m.read(q, 0, PASSO) <= 0) throw new IllegalStateException("o microfone parou");
                total += PASSO; double s = 0; for (int i = 0; i < PASSO; i++) s += (double) q[i] * q[i]; double v = Math.sqrt(s / PASSO); chao.ouvir(v); boolean alto = chao.agora() > chao.limite();
                if (n == 0 && !alto) { volta[iv = (iv + 1) % volta.length] = q.clone(); continue; }
                if (n == 0) { for (int j = 1; j <= volta.length; j++) { short[] x = volta[(iv + j) % volta.length]; if (x != null) { System.arraycopy(x, 0, frase, n, PASSO); n += PASSO; } } java.util.Arrays.fill(volta, null); altos = quieto = passos = devo = 0; longa = quente = false; sua = primeira = true; melhor = 0; chegouMedida = false; pedida = 0; }
                if (n + PASSO > frase.length) { longa = true; System.arraycopy(frase, 2 * HZ, frase, 0, n - 2 * HZ); n -= 2 * HZ; }                    // conversa que não para: guardam-se só os últimos segundos
                System.arraycopy(q, 0, frase, n, PASSO); n += PASSO; passos++;
                altos += alto ? 1 : 0; quieto = alto ? 0 : quieto + 1;
                if (confere && !medindo && passos % 10 == 0 && altos >= 20 && n >= JANELA) { medindo = true; pedida = total; short[] x = java.util.Arrays.copyOfRange(frase, n - JANELA, n); juiz.execute(() -> { medida = voz.nota(x, x.length); chegouMedida = true; medindo = false; }); }      // de meio em meio segundo: é ela quem fala agora?
                if (chegouMedida) {
                    chegouMedida = false; float nota = medida; boolean antes = quente; quente = nota >= QUENTE; if (primeira) { sua = quente; primeira = false; }
                    if (quente) { if (!antes) desde = pedida; ate = pedida; devo++; melhor = Math.max(melhor, nota); }
                    if (devo > 0 && (!quente || devo >= 3 && (!sua || longa || passos * .05f > MAXIMA))) {      // ela se calou e os outros seguem falando, ou ela fala há um tempo no meio deles. A frase que é só dela espera a pausa, que traz o pedido inteiro
                        devo = 0; meio(frase, n, total, desde, ate, k, melhor); if (!quente) melhor = 0;
                    }
                }
                if (quieto * .05f >= CALA) {
                    float falou = altos * .05f; if (Guarda.teste(c)) Log.i("Rasante", "chamado, frase de " + falou + (longa ? " longa" : "")); conta(longa ? "longas" : "frases");
                    if (!longa && falou >= MINIMA && passos * .05f <= MAXIMA + 1) { short[] x = java.util.Arrays.copyOf(frase, n), y = anterior != null && total - n - anteriorFim < 2 * HZ ? junta(anterior, x) : null; julgar(x, y, k, falou); anterior = falou <= 1.3f ? java.util.Arrays.copyOf(x, Math.max(HZ / 2, n - 9 * HZ / 20)) : null; anteriorFim = total; }      // «Rasante…» e, depois de uma pausa, «ativar»: julgam-se juntos
                    else { anterior = null; if (devo > 0) meio(frase, n, total, desde, ate, k, melhor); }
                    n = 0;
                }
            }
        } catch (IOException | InterruptedException | RuntimeException e) { if (ligado && vez == k) { Log.w("Rasante", "chamado", e); conta("microfone"); h.postDelayed(() -> { if (vez == k) { ouvindo = false; ver(); } }, 15_000); } }      // alguém está com o microfone: tenta de novo daqui a pouco
        finally { if (m != null) { try { m.stop(); } catch (RuntimeException ignora) { } m.release(); } if (f != null) try { f.close(); } catch (IOException ignora) { } }
    }

    /** Gente falando sem parar: a frase não acaba, e o nome pode ter sido dito ali no meio (uso real, 16/12/2026). Escreve-se só o trecho em que a voz é a dela. */
    private void meio(short[] frase, int n, long total, long desde, long ate, int k, float nota) {
        int de = (int) Math.max(0, n - (total - desde) - JANELA - HZ / 5), fim = (int) Math.min(n, n - (total - ate) + HZ / 5); if (fim - de < HZ / 2) return; short[] x = java.util.Arrays.copyOfRange(frase, de, fim); conta("meio");
        juiz.execute(() -> { short[] y = voz.recorte(x); h.post(() -> escrever(new Trecho(y, k, nota >= .33f, nota, true))); });
    }

    private void julgar(short[] q, short[] junto, int k, float falou) {
        juiz.execute(() -> {
            float nota = Guarda.soEu(c) && voz.tem() ? voz.nota(q, q.length) : Float.NaN; if (nota < OUTRA) { conta("outra"); return; }
            h.post(() -> { if (junto != null) escrever(new Trecho(junto, k, false, nota, true)); else escrever(new Trecho(q, k, (Float.isNaN(nota) ? !Guarda.soEu(c) : nota >= .3f) && falou >= .85f, nota, false)); });
        });
    }

    /** Um som para escrever. `basta`: é a voz dela, e falou mais que o nome: se só o nome saiu escrito («rasante»), o «ativar» é que se perdeu. `meio`: pode haver fala de outros antes e depois. */
    private record Trecho(short[] q, int k, boolean basta, float nota, boolean meio) { }
    private Trecho espera; private long teimou = -99_999;
    /** É o nome. Na dúvida sobre a voz, quem insiste abre: ficar trancado para fora é pior, e aqui só se abre a janela. */
    private void decide(Trecho t, String dito) {
        String d = Nome.chamou(dito); if (d == null && t.basta && Nome.so(dito)) d = ""; if (d == null && t.meio && (Nome.noMeio(dito) || t.nota >= .33f && Nome.soAtivar(dito))) d = ""; if (Guarda.teste(c)) Log.i("Rasante", "chamado ouviu: " + dito); if (d == null) return;
        long agora = SystemClock.uptimeMillis(); if (t.nota < QUENTE && agora - teimou > 30_000) { teimou = agora; conta("duvida"); return; } conta("chamou"); o.chamou(d);
    }

    /** O português não está neste aparelho: as frases curtas que são a voz dela vão para o reconhecimento do Google. Isso nunca acontece calado; e o Android é chamado a baixar a língua, para da próxima ser aqui mesmo. */
    private void naRede() { if (noAparelho) { noAparelho = false; o.pelaRede(); } }
    private Intent pedido() { return new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM).putExtra(RecognizerIntent.EXTRA_LANGUAGE, "pt-BR").putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, c.getPackageName()).putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true); }
    /** Só aqui o reconhecedor do Android entra, com a frase já pronta. Um por vez; enquanto ele escreve, guarda-se o último que chegou. */
    private void escrever(Trecho t) {
        if (!ligado || vez != t.k) return; if (r != null) { espera = t; return; } short[] q = t.q; conta("escreveu");
        try {
            if (noAparelho && !SpeechRecognizer.isOnDeviceRecognitionAvailable(c)) naRede(); SpeechRecognizer x = r = noAparelho ? SpeechRecognizer.createOnDeviceSpeechRecognizer(c) : SpeechRecognizer.createSpeechRecognizer(c); ParcelFileDescriptor[] p = ParcelFileDescriptor.createPipe(); Runnable fim = () -> { if (r == x) { r = null; x.destroy(); try { p[0].close(); } catch (IOException ignora) { } Trecho y = espera; espera = null; if (y != null) h.post(() -> escrever(y)); } };
            x.setRecognitionListener(new RecognitionListener() {
                private String parcial = ""; private final Runnable decide = () -> { if (r != x) return; fim.run(); decide(t, parcial); };
                /** O texto parou de mudar: é isso que foi dito. Nem sempre o reconhecedor avisa que acabou. */
                private void leu(Bundle b, boolean ultimo) { List<String> l = b == null ? null : b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION); if (r != x) return; if (l != null && !l.isEmpty() && !l.get(0).trim().isEmpty()) parcial = l.get(0).trim(); h.removeCallbacks(decide); if (ultimo) decide.run(); else if (!parcial.isEmpty()) h.postDelayed(decide, 800); }
                @Override public void onResults(Bundle b) { leu(b, true); }
                @Override public void onError(int e) { h.removeCallbacks(decide); if (Guarda.teste(c)) Log.i("Rasante", "chamado, reconhecedor: " + e); if (e == SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED || e == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE) { boolean de = noAparelho; if (de) { naRede(); try { x.triggerModelDownload(pedido()); } catch (RuntimeException ignora) { } } espera = de ? t : espera; fim.run(); return; } conta(e == SpeechRecognizer.ERROR_NO_MATCH || e == SpeechRecognizer.ERROR_SPEECH_TIMEOUT ? "vazio" : "erro_" + e); decide.run(); }
                @Override public void onPartialResults(Bundle b) { leu(b, false); } @Override public void onReadyForSpeech(Bundle b) {} @Override public void onBeginningOfSpeech() {} @Override public void onRmsChanged(float v) {} @Override public void onBufferReceived(byte[] b) {} @Override public void onEndOfSpeech() {} @Override public void onEvent(int t, Bundle b) {}
            });
            x.startListening(pedido()
                .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE, p[0]).putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_CHANNEL_COUNT, 1).putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_ENCODING, AudioFormat.ENCODING_PCM_16BIT).putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_SAMPLING_RATE, HZ).putStringArrayListExtra(RecognizerIntent.EXTRA_BIASING_STRINGS, new ArrayList<>(List.of("Rasante, ativar", "Rasante", "ativar"))));
            new Thread(() -> { try (OutputStream s = new ParcelFileDescriptor.AutoCloseOutputStream(p[1])) { int antes = HZ, depois = HZ / 2; byte[] b = new byte[2 * (antes + q.length + depois)]; for (int i = 0; i < q.length; i++) { b[2 * (antes + i)] = (byte) q[i]; b[2 * (antes + i) + 1] = (byte) (q[i] >> 8); } s.write(b); s.flush(); Thread.sleep(Math.min(900, b.length / 64)); } catch (IOException | InterruptedException ignora) { } h.post(() -> { if (r == x) x.stopListening(); }); }, "chamado-som").start();      // o reconhecedor engole o som em pedaços: fechar cedo demais corta o fim
            h.postDelayed(fim, 6000);
        } catch (IOException | RuntimeException e) { Log.w("Rasante", "chamado", e); if (r != null) { r.destroy(); r = null; } }
    }
}
