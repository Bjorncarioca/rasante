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
    /** `talvez`: uma frase curta, na voz dela, começou a ser escrita. `quase`: ela começa pelo nome. As duas só servem para adiantar o que demora. */
    interface Ouvinte { void chamou(String pedido); void mudou(boolean ouvindo); void pelaRede(); void talvez(); void quase(); }
    private static final int HZ = Som.HZ, PASSO = HZ / 20, LARGADO = 10 * 60_000; private static final float CALA = .6f, CEDO = .25f, CURTA = 2.2f, MINIMA = .45f, MAXIMA = 7f;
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
        long total = 0, desde = 0, ate = 0, pedida = 0, anteriorFim = -99L * HZ; int devo = 0; boolean quente = false, sua = true, primeira = true; int cedo = -1; float melhor = 0; short[] anterior = null; medindo = chegouMedida = false; boolean confere = Guarda.soEu(c) && voz.tem();
        try {
            if (arquivo != null) f = new FileInputStream(arquivo);
            else { m = new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, HZ, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, Math.max(4 * HZ, 2 * AudioRecord.getMinBufferSize(HZ, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT))); if (m.getState() != AudioRecord.STATE_INITIALIZED) throw new IllegalStateException("microfone ocupado"); m.startRecording(); Ouvido.NOSSAS.add(m.getAudioSessionId()); }
            byte[] b = new byte[2 * PASSO];
            while (ligado && vez == k) {
                if (f != null) { int l = f.readNBytes(b, 0, b.length); java.util.Arrays.fill(b, l, b.length, (byte) 0); for (int i = 0; i < PASSO; i++) q[i] = (short) (b[2 * i] & 255 | b[2 * i + 1] << 8); Thread.sleep(50); } else if (m.read(q, 0, PASSO) <= 0) throw new IllegalStateException("o microfone parou");
                total += PASSO; if (total == 5L * HZ) caiu = 0; if (total % (5L * HZ) == 0) outro(); double s = 0; for (int i = 0; i < PASSO; i++) s += (double) q[i] * q[i]; double v = Math.sqrt(s / PASSO); chao.ouvir(v); boolean alto = chao.agora() > chao.limite();
                if (n == 0 && !alto) { volta[iv = (iv + 1) % volta.length] = q.clone(); continue; }
                if (n == 0) { for (int j = 1; j <= volta.length; j++) { short[] x = volta[(iv + j) % volta.length]; if (x != null) { System.arraycopy(x, 0, frase, n, PASSO); n += PASSO; } } java.util.Arrays.fill(volta, null); altos = quieto = passos = devo = 0; cedo = -1; qualFrase++; longa = quente = false; sua = primeira = true; melhor = 0; chegouMedida = false; pedida = 0; }
                if (n + PASSO > frase.length) { longa = true; System.arraycopy(frase, 2 * HZ, frase, 0, n - 2 * HZ); n -= 2 * HZ; }                    // conversa que não para: guardam-se só os últimos segundos
                System.arraycopy(q, 0, frase, n, PASSO); n += PASSO; passos++;
                altos += alto ? 1 : 0; quieto = alto ? 0 : quieto + 1; altosAgora = altos;
                if (quieto == Math.round(CEDO / .05f) && !longa && altos * .05f >= MINIMA && altos * .05f <= CURTA && altos != cedo) { cedo = altos; calou = SystemClock.uptimeMillis() - quieto * 50L; julgar(java.util.Arrays.copyOf(frase, n), null, k, altos * .05f, altos); }      // ela mal se calou: já se escreve o que foi dito. Se voltar a falar, isto não vale, e julga-se a frase inteira
                if (confere && !medindo && passos % 10 == 0 && altos >= 20 && n >= JANELA) { medindo = true; pedida = total; short[] x = java.util.Arrays.copyOfRange(frase, n - JANELA, n); juiz.execute(() -> { medida = voz.nota(x, x.length); chegouMedida = true; medindo = false; }); }      // de meio em meio segundo: é ela quem fala agora?
                if (chegouMedida) {
                    chegouMedida = false; float nota = medida; boolean antes = quente; quente = nota >= QUENTE; if (primeira) { sua = quente; primeira = false; }
                    if (quente) { if (!antes) desde = pedida; ate = pedida; devo++; melhor = Math.max(melhor, nota); }
                    if (devo > 0 && (!quente || devo >= 3 && (!sua || longa || passos * .05f > MAXIMA))) {      // ela se calou e os outros seguem falando, ou ela fala há um tempo no meio deles. A frase que é só dela espera a pausa, que traz o pedido inteiro
                        devo = 0; meio(frase, n, total, desde, ate, k, melhor); if (!quente) melhor = 0;
                    }
                }
                if (quieto * .05f >= CALA) {
                    calou = SystemClock.uptimeMillis() - quieto * 50L;
                    float falou = altos * .05f; if (Guarda.teste(c)) Log.i("Rasante", "chamado, frase de " + falou + (longa ? " longa" : "")); conta(longa ? "longas" : "frases");
                    if (!longa && falou >= MINIMA && passos * .05f <= MAXIMA + 1) { short[] x = java.util.Arrays.copyOf(frase, n), y = anterior != null && total - n - anteriorFim < 2 * HZ ? junta(anterior, x) : null; if (y != null || altos != cedo && largada != qualFrase) julgar(x, y, k, falou, -1); else if (altos == cedo) julgar(x, null, k, falou, SO_DUVIDA); anterior = falou <= 1.3f ? java.util.Arrays.copyOf(x, Math.max(HZ / 2, n - 9 * HZ / 20)) : null; anteriorFim = total; }      // «Rasante…» e, depois de uma pausa, «ativar»: julgam-se juntos
                    else { anterior = null; if (devo > 0) meio(frase, n, total, desde, ate, k, melhor); }
                    n = 0;
                }
            }
        } catch (IOException | InterruptedException | RuntimeException e) { if (ligado && vez == k) { Log.w("Rasante", "chamado", e); conta("microfone"); h.postDelayed(() -> { if (vez == k) { ouvindo = false; ver(); } }, Math.min(15_000, 1500L << Math.min(4, caiu++))); } }      // alguém está com o microfone: tenta de novo daqui a pouco
        finally { if (m != null) { try { m.stop(); } catch (RuntimeException ignora) { } m.release(); } if (f != null) try { f.close(); } catch (IOException ignora) { } }
    }

    /** Gente falando sem parar: a frase não acaba, e o nome pode ter sido dito ali no meio (uso real, 16/12/2026). Escreve-se só o trecho em que a voz é a dela. */
    private void meio(short[] frase, int n, long total, long desde, long ate, int k, float nota) {
        int de = (int) Math.max(0, n - (total - desde) - JANELA - HZ / 5), fim = (int) Math.min(n, n - (total - ate) + HZ / 5); if (fim - de < HZ / 2) return; short[] x = java.util.Arrays.copyOfRange(frase, de, fim); conta("meio");
        juiz.execute(() -> { short[] y = voz.recorte(x); h.post(() -> escrever(new Trecho(y, k, nota >= .33f, nota, true, 9, -1, -1))); });
    }

    private void julgar(short[] q, short[] junto, int k, float falou, int cedo) {
        long qual = qualFrase;
        juiz.execute(() -> {
            if (cedo == SO_DUVIDA && duvida != qual) return; float nota = Guarda.soEu(c) && voz.tem() ? voz.nota(q, q.length) : Float.NaN; if (nota < OUTRA) { conta("outra"); return; } if (cedo >= 0 && nota < QUENTE) { duvida = qual; return; }      // na dúvida sobre a voz, espera-se a frase inteira; se ela não disse mais nada, a frase inteira é esta mesma (`SO_DUVIDA`)
            h.post(() -> { if (junto != null) escrever(new Trecho(junto, k, false, nota, true, falou, -1, qual)); else escrever(new Trecho(q, k, (Float.isNaN(nota) ? !Guarda.soEu(c) : nota >= .3f) && falou >= .85f, nota, false, falou, Math.max(-1, cedo), qual)); });
        });
    }

    /** Um som para escrever. `basta`: é a voz dela, e falou mais que o nome: se só o nome saiu escrito («rasante»), o «ativar» é que se perdeu. `meio`: pode haver fala de outros antes e depois. `cedo`: quantos pedaços com som a frase tinha quando se adiantou; -1, é a frase inteira. */
    private record Trecho(short[] q, int k, boolean basta, float nota, boolean meio, float falou, int cedo, long frase) { }
    private static final int SO_DUVIDA = -2; private long duvida = -1;      // só na linha do juiz
    private Trecho espera; private long teimou = -99_999; private volatile long calou, qualFrase, largada = -1; private long calaAte; private static volatile long outroDesde; private int caiu; private volatile int altosAgora;
    /** É o nome. Na dúvida sobre a voz, quem insiste abre: ficar trancado para fora é pior, e aqui só se abre a janela. */
    private void decide(Trecho t, String dito) {
        if (t.cedo >= 0 && !Nome.comeca(dito) && dito.trim().split("\\s+").length > 2) largada = t.frase;      // já se sabe como a frase começa, e não é pelo nome: o resto dela não precisa ser escrito
        if (t.cedo >= 0 && t.frase == qualFrase && altosAgora > t.cedo + 1) return;      // ela voltou a falar depois de uma pausa curta: quem decide é a frase inteira
        String d = Nome.chamou(dito); if (d == null && t.basta && Nome.so(dito)) d = ""; if (d == null && t.meio && (Nome.noMeio(dito) || t.nota >= .33f && Nome.soAtivar(dito))) d = ""; if (Guarda.teste(c)) Log.i("Rasante", "chamado ouviu: " + dito); if (d == null) return;
        long agora = SystemClock.uptimeMillis(); if (t.nota < QUENTE && agora - teimou > 30_000) { teimou = agora; conta("duvida"); return; } conta("chamou"); Tempo.zera("fala", calou); Tempo.marca("ouviu"); o.chamou(d);
    }

    /** O português não está neste aparelho: as frases curtas que são a voz dela vão para o reconhecimento do Google. Isso nunca acontece calado; e o Android é chamado a baixar a língua, para da próxima ser aqui mesmo. */
    private void naRede() { if (noAparelho) { noAparelho = false; o.pelaRede(); } }
    private Intent pedido() { return new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM).putExtra(RecognizerIntent.EXTRA_LANGUAGE, "pt-BR").putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, c.getPackageName()).putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true); }
    private boolean outro() { boolean sim = Ouvido.outro(c); outroDesde = !sim ? 0 : outroDesde == 0 ? SystemClock.uptimeMillis() : outroDesde; return sim; }
    /** O reconhecedor já leu todo o som? Enquanto há som no cano, «rasante ativar» pode ser só o começo de «rasante ativar abre o YouTube». */
    @SuppressWarnings("resource") private static boolean vazio(ParcelFileDescriptor p) { try { return new FileInputStream(p.getFileDescriptor()).available() == 0; } catch (IOException | RuntimeException e) { return false; } }
    /** Só aqui o reconhecedor do Android entra, com a frase já pronta. Um por vez; enquanto ele escreve, guarda-se o último que chegou. */
    private void escrever(Trecho t) {
        if (!ligado || vez != t.k) return; long ja = SystemClock.uptimeMillis(); boolean outro = outro();
        if (ja < calaAte || outro && ja - outroDesde < 120_000) { conta("outro_app"); return; }      // quem escreve é uma peça do próprio Google: com ele (ou o ditado, ou uma ligação) ouvindo, não se disputa. Há celular em que o Google grava o tempo todo: aí, depois de dois minutos, ignora-se
        if (r != null) { espera = t; return; } short[] q = t.q; conta("escreveu");
        try {
            if (noAparelho && !SpeechRecognizer.isOnDeviceRecognitionAvailable(c)) naRede(); SpeechRecognizer x = r = noAparelho ? SpeechRecognizer.createOnDeviceSpeechRecognizer(c) : SpeechRecognizer.createSpeechRecognizer(c); ParcelFileDescriptor[] p = ParcelFileDescriptor.createPipe(); boolean[] escrito = {false}; Runnable fim = () -> { if (r == x) { r = null; x.destroy(); try { p[0].close(); } catch (IOException ignora) { } Trecho y = espera; espera = null; if (y != null) h.post(() -> escrever(y)); } };
            x.setRecognitionListener(new RecognitionListener() {
                private String parcial = ""; private boolean avisou; private final Runnable decide = () -> { if (r != x) return; fim.run(); decide(t, parcial); };
                /** O texto parou de mudar: é isso que foi dito. Nem sempre o reconhecedor avisa que acabou. */
                private void leu(Bundle b, boolean ultimo) { List<String> l = b == null ? null : b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION); if (r != x) return; if (l != null && !l.isEmpty() && !l.get(0).trim().isEmpty()) parcial = l.get(0).trim(); if (Guarda.teste(c)) Log.i("Rasante", "  " + (SystemClock.uptimeMillis() - calou) + " parcial " + parcial + " escrito " + escrito[0] + (ultimo ? " FIM" : "")); h.removeCallbacks(decide); if (Nome.google(parcial)) { h.removeCallbacks(decide); calaAte = SystemClock.uptimeMillis() + 4000; largada = t.frase; espera = null; conta("google"); fim.run(); return; } if (!avisou && !(t.nota < QUENTE) && Nome.comeca(parcial)) { avisou = true; o.quase(); } if (ultimo) decide.run(); else if (!parcial.isEmpty()) h.postDelayed(decide, escrito[0] && !t.meio && t.falou <= 2 && "".equals(Nome.chamou(parcial)) && vazio(p[0]) ? 150 : 800); }
                @Override public void onResults(Bundle b) { leu(b, true); }
                @Override public void onError(int e) { h.removeCallbacks(decide); if (Guarda.teste(c)) Log.i("Rasante", "chamado, reconhecedor: " + e); if (e == SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED || e == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE) { boolean de = noAparelho; if (de) { naRede(); try { x.triggerModelDownload(pedido()); } catch (RuntimeException ignora) { } } espera = de ? t : espera; fim.run(); return; } conta(e == SpeechRecognizer.ERROR_NO_MATCH || e == SpeechRecognizer.ERROR_SPEECH_TIMEOUT ? "vazio" : "erro_" + e); decide.run(); }
                @Override public void onPartialResults(Bundle b) { leu(b, false); } @Override public void onReadyForSpeech(Bundle b) { if (Guarda.teste(c)) Log.i("Rasante", "  " + (SystemClock.uptimeMillis() - calou) + " reconhecedor pronto"); } @Override public void onBeginningOfSpeech() {} @Override public void onRmsChanged(float v) {} @Override public void onBufferReceived(byte[] b) {} @Override public void onEndOfSpeech() {} @Override public void onEvent(int t, Bundle b) {}
            });
            x.startListening(pedido()
                .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE, p[0]).putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_CHANNEL_COUNT, 1).putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_ENCODING, AudioFormat.ENCODING_PCM_16BIT).putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_SAMPLING_RATE, HZ).putStringArrayListExtra(RecognizerIntent.EXTRA_BIASING_STRINGS, new ArrayList<>(List.of("Rasante, ativar", "Rasante", "ativar"))));
            new Thread(() -> { try (OutputStream s = new ParcelFileDescriptor.AutoCloseOutputStream(p[1])) { int antes = HZ, depois = HZ / 2; byte[] b = new byte[2 * (antes + q.length + depois)]; for (int i = 0; i < q.length; i++) { b[2 * (antes + i)] = (byte) q[i]; b[2 * (antes + i) + 1] = (byte) (q[i] >> 8); } s.write(b); s.flush(); escrito[0] = true; if (Guarda.teste(c)) Log.i("Rasante", "  " + (SystemClock.uptimeMillis() - calou) + " som entregue"); Thread.sleep(300); } catch (IOException | InterruptedException ignora) { } h.post(() -> { if (r == x) x.stopListening(); }); }, "chamado-som").start();      // ele só responde depois deste aviso de que acabou. Eram 0,9 s de espera; com 0,15 s a 0,4 s o texto saiu inteiro em 24 de 24 (20/12/2026)
            if (Guarda.teste(c)) Log.i("Rasante", "  " + (SystemClock.uptimeMillis() - calou) + " reconhecedor chamado"); h.postDelayed(fim, 6000); if (!(t.nota < QUENTE)) o.talvez();
        } catch (IOException | RuntimeException e) { Log.w("Rasante", "chamado", e); if (r != null) { r.destroy(); r = null; } }
    }
}
