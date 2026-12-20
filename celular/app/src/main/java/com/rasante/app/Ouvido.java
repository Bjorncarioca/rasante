package com.rasante.app;

import android.annotation.SuppressLint;
import android.content.Context;
import android.content.Intent;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.os.SystemClock;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.util.Log;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Ouve sem parar, no próprio aparelho: o microfone é nosso e fica aberto; quem escreve o que foi dito é o reconhecedor do Android, uma frase por vez, sem apito e sem buraco entre uma e outra. */
final class Ouvido {
    interface Ouvinte { void parcial(String t); void frase(String t); void respirou(String t); void falando(boolean sim); void volume(float v, float graves, float agudos); void erro(String porque, boolean grave); void avisa(String t); void outraVoz(boolean curta); boolean ecoa(); default boolean secreta() { return false; } boolean repete(String t); void interrompeu(); }

    static final int HZ = 16000, PASSO = HZ / 50;                                // 20 ms por vez
    private static final float CALA = .55f;                                      // silêncio que fecha a frase, em segundos
    private final Context c; private final Ouvinte o; private final Handler h = new Handler(Looper.getMainLooper()); private final String arquivo; private final ArrayList<String> palavras;
    private volatile boolean ligado = true, calado; private volatile OutputStream boca; private volatile boolean falando; private SpeechRecognizer r; private ParcelFileDescriptor orelha;
    private String parcial = "", respirado = ""; private long mudou; private int erros; private boolean fechando, noAparelho = true; private Thread linha;
    private final Chao chao = new Chao(50);
    private final short[][] antes = new short[75][]; private int iAntes;         // segundo e meio guardado: a primeira sílaba vem de antes de a gente saber que era fala
    // de quem é a frase: o som dela fica aqui só até a conferência
    private final Voz voz; private final ExecutorService juiz = Executors.newSingleThreadExecutor(); private final short[] fala = new short[12 * HZ]; private int nFala, vozes; private final short[][] volta = new short[16][]; private int iVolta;
    private volatile int caso; private int julgado = -1, vale = Voz.ELA; private volatile boolean alheia, estrito, eco; private volatile long falouElaEm = -99_999, falouOutraEm = -99_999;

    /** `arquivo`: fala gravada (PCM de 16 kHz) no lugar do microfone, para as provas. */
    Ouvido(Context c, Ouvinte o, String arquivo, ArrayList<String> palavras, Voz voz) { this.c = c; this.o = o; this.arquivo = arquivo; this.palavras = palavras; this.voz = voz; linha = new Thread(this::ouvir, "ouvido"); linha.start(); h.postDelayed(this::vigiar, 100); }

    void calar(boolean sim) { calado = sim; }

    /** Os microfones que o próprio Rasante abriu (este, o do chamado, o do cadastro de voz). Qualquer outro gravando é de outro aplicativo. */
    static final java.util.Set<Integer> NOSSAS = java.util.concurrent.ConcurrentHashMap.newKeySet();
    private volatile boolean outroGrava; private volatile long outroAte = -99_999; private boolean avisouOutro; private int olhou, outroApp;
    /** 17/12/2026: ele ditava no teclado do celular e o Rasante tomava cada pedaço por pedido. Ditado do teclado, áudio do WhatsApp ou ligação: fica quieto até um segundo e meio depois. */
    static boolean outro(Context c) { try { for (android.media.AudioRecordingConfiguration x : ((android.media.AudioManager) c.getSystemService(Context.AUDIO_SERVICE)).getActiveRecordingConfigurations()) if (!NOSSAS.contains(x.getClientAudioSessionId())) return true; } catch (RuntimeException ignora) { } return false; }
    /** Chamou o Google, e não a mim: quieto por quatro segundos. Se ele abrir e ouvir, o microfone dele prolonga o silêncio sozinho. */
    private boolean praOGoogle(String t) { if (!Nome.google(t)) return false; if (!quieto()) o.outraVoz(true); outroAte = SystemClock.uptimeMillis() + 2500; alheia = true; return true; }
    private void outroGravando() {
        boolean sim = outro(c);
        if (sim) outroAte = Math.max(outroAte, SystemClock.uptimeMillis());
        if (sim == outroGrava) return; outroGrava = sim;
        if (sim) { alheia = true; outroApp++; if (!avisouOutro) { avisouOutro = true; h.post(() -> o.avisa("Outro aplicativo está usando o microfone: fico quieto")); } }
    }
    // ── o som do próprio celular: com um Reel ou um vídeo tocando no alto-falante, o que chega ao microfone é o vídeo (18/12/2026)
    private volatile boolean midia; private int olhouMidia; private static final java.util.regex.Pattern CHAMOU = java.util.regex.Pattern.compile("(?iu)^\\W*(?:(?:ei|oi|ô|o|fala|hey)\\W+)?[rh]a[sz]ante\\b.*", java.util.regex.Pattern.DOTALL);
    private void ouvirMidia() {
        boolean sim = false; android.media.AudioManager a = (android.media.AudioManager) c.getSystemService(Context.AUDIO_SERVICE);
        try {
            if (a.isMusicActive()) for (android.media.AudioPlaybackConfiguration x : a.getActivePlaybackConfigurations()) { int u = x.getAudioAttributes().getUsage(); if (u == android.media.AudioAttributes.USAGE_MEDIA || u == android.media.AudioAttributes.USAGE_GAME || u == android.media.AudioAttributes.USAGE_UNKNOWN) { sim = true; break; } }
            if (sim) for (android.media.AudioDeviceInfo d : a.getDevices(android.media.AudioManager.GET_DEVICES_OUTPUTS)) { int q = d.getType(); if (q == android.media.AudioDeviceInfo.TYPE_BLUETOOTH_A2DP || q == android.media.AudioDeviceInfo.TYPE_BLE_HEADSET || q == android.media.AudioDeviceInfo.TYPE_WIRED_HEADPHONES || q == android.media.AudioDeviceInfo.TYPE_WIRED_HEADSET || q == android.media.AudioDeviceInfo.TYPE_USB_HEADSET) { sim = false; break; } }      // no fone, o microfone não ouve o vídeo
        } catch (RuntimeException ignora) { }
        if (sim != midia) { midia = sim; if (Guarda.teste(c)) Log.i("Rasante", sim ? "mídia tocando" : "mídia parou"); }
    }
    private boolean quieto() { return outroGrava || SystemClock.uptimeMillis() - outroAte < 1500; }
    /** Há uma pergunta na tela: até a resposta curtinha tem de ser dela. */
    void estrito(boolean sim) { estrito = sim; }

    /** Curto demais para saber de quem é a voz, mas com ele falando por cima só serve para uma coisa: calar. */
    private static final java.util.regex.Pattern CHEGA = java.util.regex.Pattern.compile("(?iu)\\W*(?:(?:para|pare|chega|sil[êe]ncio|quieto|sil[êe]ncio|tá bom|ok|calma|espera|rasante)\\W*)+(?:de falar\\W*)?");

    // ── de quem é a voz ──
    private boolean confere() { return voz != null && voz.tem() && Guarda.soEu(c); }
    /** O veredito da frase que está no ar. Frase comprida pode juntar duas pessoas: vale se ela está no fim, que é onde está o pedido. Curta demais para saber: é de quem estava falando agora há pouco. */
    private int julgar(short[] q, int n) {
        boolean e = estrito, x = eco; int r = voz.quem(q, n, e, x); if (x) return r; if (r == Voz.OUTRA && n > 4 * HZ) { int m = 5 * HZ / 2; r = voz.quem(java.util.Arrays.copyOfRange(q, n - m, n), m, e, false); }
        long t = SystemClock.uptimeMillis(); if (r == Voz.ELA) falouElaEm = t; else if (r == Voz.OUTRA) falouOutraEm = t; else r = falouOutraEm > falouElaEm && t - falouOutraEm < 8000 ? Voz.OUTRA : Voz.ELA;
        return r;
    }
    private static final int JANELA = 8 * HZ / 5, LARGA = 11 * HZ / 5;           // um segundo e meio de som já diz de quem é a voz, mesmo com conversa por trás (medido em 16/12/2026: 96 em 100)
    private volatile int corta; private volatile boolean dela, acaba, marcaNivel, julgando; private int fora; private double nivel; private short[] prefixo; private byte[] inicio; private int iInicio;      // `dela`: já se sabe que esta frase é dela; `acaba`: ela parou e quem continua são os outros; `nivel`: a altura da voz dela agora
    private boolean agitado() { return SystemClock.uptimeMillis() - falouOutraEm < 10_000; }
    /** Na linha do microfone. A cada meio segundo de voz olha só o último pedaço: é assim que se acha onde ela começou e onde parou quando há gente falando sem parar em volta. No fim, a frase inteira. */
    private void conferir(boolean fim) {
        if (!confere() || nFala == 0 || !fim && julgando) return;
        boolean e = eco, sabe = fim && dela; int k = caso; if (sabe) { juiz.execute(() -> { if (k == caso) { julgado = k; vale = Voz.ELA; falouElaEm = SystemClock.uptimeMillis(); } }); return; }
        short[] q = java.util.Arrays.copyOfRange(fala, e || !fim ? Math.max(0, nFala - JANELA) : 0, nFala); julgando = !fim;
        juiz.execute(() -> {
            int r; long t0 = SystemClock.uptimeMillis(); try { r = fim ? julgar(q, q.length) : voz.quem(q, q.length, false, true); } catch (Throwable x) { Log.w("Rasante", "voz", x); falhasVoz++; r = Voz.CURTA; } finally { if (!fim) julgando = false; } levouVoz = SystemClock.uptimeMillis() - t0;
            if (k != caso) return; long t = SystemClock.uptimeMillis();
            if (fim) { julgado = k; vale = r; if (e && r == Voz.ELA) { corta = JANELA; h.post(o::interrompeu); } return; }
            if (r == Voz.ELA) {
                falouElaEm = t; fora = 0; if (e) { corta = JANELA; h.post(o::interrompeu); return; }      // ela falou por cima: ele se cala, e a frase dela começa aqui
                if (!dela) { if (alheia) corta = LARGA; else { dela = marcaNivel = true; } }      // havia outra pessoa falando antes: larga o que era dela
            } else if (r == Voz.OUTRA && !e) {
                falouOutraEm = t; if (dela) { if (++fora >= 2) acaba = true; }                    // a voz dela saiu e a conversa continua: a frase dela acabou
                else if (!alheia) { alheia = true; h.post(() -> { if (ligado && k == caso) o.falando(false); }); }
            }
        });
    }
    private double altura(int de) { int n = Math.max(0, (nFala - de) / PASSO); if (n == 0) return 0; double[] e = new double[n]; for (int i = 0; i < n; i++) { double s = 0; for (int j = 0; j < PASSO; j++) { double x = fala[de + i * PASSO + j]; s += x * x; } e[i] = Math.sqrt(s / PASSO); } java.util.Arrays.sort(e); return e[(int) (n * .8)]; }
    /** Larga o que veio antes (a nossa própria voz, ou a de outra pessoa) e começa uma frase nova com o último pedacinho. Na linha do microfone. */
    private void cortar(int fica) {
        dela = fica >= JANELA; fica = Math.min(fica, nFala); System.arraycopy(fala, nFala - fica, fala, 0, fica); nFala = fica; vozes = dela ? 80 : 0; eco = alheia = acaba = false; fora = 0; caso++; nivel = dela ? altura(Math.max(0, nFala - JANELA)) : 0; short[] rabo = java.util.Arrays.copyOf(fala, fica); boolean minha = dela; if (Guarda.teste(c)) Log.i("Rasante", "frase nova");
        h.post(() -> {
            if (!ligado) return; escuta++; OutputStream s = boca; boca = null; try { if (s != null) s.close(); if (orelha != null) orelha.close(); } catch (IOException ignora) { } orelha = null; fechando = false; parcial = respirado = ""; if (r != null) r.cancel();
            synchronized (antes) { java.util.Arrays.fill(antes, null); prefixo = rabo; } if (minha) o.falando(true);
            h.postDelayed(() -> { if (ligado && boca == null && !fechando) abrir(); }, 70);
        });
    }
    /** A frase escrita só segue se a voz for dela. A conferência começou quando ela se calou: aqui quase sempre já está pronta. */
    private String ultimo = ""; private long ultimoEm = -99_999;
    private void entregar(String t) {
        if (quieto() || praOGoogle(t)) return;                                      // falou para outro aplicativo
        long agora = SystemClock.uptimeMillis(); if (t.equals(ultimo) && agora - ultimoEm < 1200) return; ultimo = t; ultimoEm = agora;      // o reconhecedor às vezes devolve a mesma frase duas vezes: um pedido só
        boolean e = eco; if (Guarda.teste(c) && !o.secreta()) Log.i("Rasante", "ouvi: " + t); boolean m = e && midia, chamou = CHAMOU.matcher(t).matches(); if (e && !confere() && (o.repete(t) || m && !chamou)) return;      // com vídeo tocando e sem voz cadastrada, só vale quem chama pelo nome
        if (!confere()) { if (e) o.interrompeu(); entregues++; o.frase(t); return; }
        int k = caso; boolean curta = t.length() < 12; short[] q = julgado == k ? null : java.util.Arrays.copyOf(fala, nFala);
        boolean[] foi = {false}; h.postDelayed(() -> { if (!foi[0] && ligado && !e && !estrito) { foi[0] = true; falhasVoz++; entregues++; o.frase(t); } }, 3000);      // a conferência da voz não respondeu: melhor obedecer do que emudecer
        juiz.execute(() -> { int r; try { r = julgado == k ? vale : q == null || q.length == 0 ? Voz.ELA : julgar(q, q.length); } catch (Throwable x) { Log.w("Rasante", "voz", x); falhasVoz++; r = e || estrito ? Voz.OUTRA : Voz.ELA; } if (r == Voz.OUTRA && m && chamou && voz.nota >= .18f) r = Voz.ELA;      /* chamou pelo nome por cima do vídeo: a mistura derruba a nota dela, e a de quem está no vídeo fica abaixo disso */ int r1 = r; h.post(() -> { int r0 = r1; if (!ligado || foi[0]) return; foi[0] = true; if (r0 == Voz.OUTRA) outras++; else entregues++; if (r0 != Voz.OUTRA) { if (e) o.interrompeu(); o.frase(t); } else if (e) { if (CHEGA.matcher(t).matches()) o.interrompeu(); } else o.outraVoz(curta); }); });
    }

    private void abrir() {                                                       // na linha principal
        if (!ligado) return;
        try {
            if (r == null) {
                if (noAparelho && !SpeechRecognizer.isOnDeviceRecognitionAvailable(c)) pelaRede(); r = noAparelho ? SpeechRecognizer.createOnDeviceSpeechRecognizer(c) : SpeechRecognizer.createSpeechRecognizer(c); 
            }
            r.setRecognitionListener(new Escuta(++escuta));
            ParcelFileDescriptor[] p = ParcelFileDescriptor.createPipe(); orelha = p[0]; parcial = respirado = ""; fechando = false; mudou = SystemClock.uptimeMillis();
            Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM).putExtra(RecognizerIntent.EXTRA_LANGUAGE, "pt-BR").putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true).putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, c.getPackageName())
                .putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE, p[0]).putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_CHANNEL_COUNT, 1).putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_ENCODING, AudioFormat.ENCODING_PCM_16BIT).putExtra(RecognizerIntent.EXTRA_AUDIO_SOURCE_SAMPLING_RATE, HZ);
            i.putStringArrayListExtra(RecognizerIntent.EXTRA_BIASING_STRINGS, palavras); r.startListening(i); OutputStream s = new ParcelFileDescriptor.AutoCloseOutputStream(p[1]);
            synchronized (antes) { java.io.ByteArrayOutputStream c0 = new java.io.ByteArrayOutputStream(80_000); if (prefixo != null) { c0.write(bytes(prefixo, prefixo.length)); prefixo = null; } for (int k = 0; k < antes.length; k++) { short[] q = antes[(iAntes + 1 + k) % antes.length]; if (q != null) c0.write(bytes(q, q.length)); } java.util.Arrays.fill(antes, null); inicio = c0.toByteArray(); iInicio = 0; boca = s; } abertas++;
        } catch (IOException | RuntimeException e) { Log.w("Rasante", "ouvido", e); o.erro("não consegui ligar o reconhecimento de fala", true); }
    }

    /** Sem reconhecimento em português no aparelho, quem escreve é o do Google, pela internet. Isso nunca acontece calado. */
    /** Quem escreve o que ela diz é este aparelho, e não a internet? */
    boolean aqui() { return noAparelho; }
    private void pelaRede() { noAparelho = false; o.avisa("Este celular não entende português sozinho: a sua voz vai para o reconhecimento do Google"); }

    private static byte[] bytes(short[] q, int n) { byte[] b = new byte[2 * n]; for (int i = 0; i < n; i++) { b[2 * i] = (byte) q[i]; b[2 * i + 1] = (byte) (q[i] >> 8); } return b; }

    @SuppressLint("MissingPermission")
    private void ouvir() {
        AudioRecord m = null; InputStream f = null; double graves = 0; int cheio = 0, vazio = 0; short[] q = new short[PASSO];
        try {
            if (arquivo != null) f = new FileInputStream(new File(arquivo));
            else { m = new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, HZ, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, Math.max(HZ, 2 * AudioRecord.getMinBufferSize(HZ, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT))); if (m.getState() != AudioRecord.STATE_INITIALIZED) { h.post(() -> o.erro("o microfone está ocupado", true)); return; } m.startRecording(); NOSSAS.add(m.getAudioSessionId()); }
            byte[] b = new byte[2 * PASSO];
            while (ligado) {
                int n;
                if (f != null) { int l = f.readNBytes(b, 0, b.length); java.util.Arrays.fill(b, l, b.length, (byte) 0); for (int i = 0; i < PASSO; i++) q[i] = (short) (b[2 * i] & 255 | b[2 * i + 1] << 8); n = PASSO; Thread.sleep(20); }
                else n = m.read(q, 0, PASSO);
                if (n <= 0) { h.post(() -> o.erro("o microfone parou", true)); return; }
                double s = 0, g = 0; for (int i = 0; i < n; i++) { s += (double) q[i] * q[i]; graves += .08 * (q[i] - graves); g += graves * graves; } double v = Math.sqrt(s / n); g = Math.sqrt(g / n);
                if (m != null && ++olhou % 15 == 0) outroGravando();      // a cada 0,3 s
                if (m != null && ++olhouMidia % 10 == 0) ouvirMidia();
                boolean mudo = calado || quieto(); if (mudo) v = 0;
                if (!mudo) chao.ouvir(v); boolean alto = (mudo ? v : chao.agora()) > Math.max(chao.limite(), dela ? nivel * (agitado() ? .38 : .16) : 0);
                if (marcaNivel) { marcaNivel = false; nivel = altura(Math.max(0, nFala - JANELA)); } if (acaba) { acaba = false; if (falando) { vazio = 999; alto = false; } }
                //                 // o chão desce depressa e sobe devagar: ventilador vira silêncio, voz não
                cheio = alto ? cheio + 1 : Math.max(0, cheio - 1); vazio = alto ? 0 : vazio >= 999 ? 999 : vazio + 1;
                volta[iVolta = (iVolta + 1) % volta.length] = q.clone();
                if (!falando && cheio >= 4 && boca == null && !fechando) { caso++; alheia = eco = dela = acaba = marcaNivel = false; nFala = vozes = fora = 0; nivel = 0; prefixo = null; for (int k = 0; k < volta.length - 1; k++) guardar(volta[(iVolta + 1 + k) % volta.length]); }      // frase nova: com o comecinho, que veio antes de a gente saber que era fala
                if ((falando || cheio >= 4) && !eco && !dela && (o.ecoa() || midia)) eco = true;
                if (falando || cheio >= 4) { guardar(q); if (alto && ++vozes % 25 == 0 && vozes >= (eco ? 25 : 50)) conferir(false); }
                if (corta > 0) { int fica = corta; corta = 0; if (falando) cortar(fica); } else if (falando && eco && !o.ecoa() && !midia) cortar(HZ / 3);      // ele acabou de falar, e ela já respondeu em cima: o «sim» dela não se perde dentro da fala dele      // já dá para saber, com um segundo e meio de voz: de outra pessoa, nem a legenda aparece
                if (!falando && cheio >= 4) { falando = true; h.post(() -> { o.falando(true); if (boca == null && !fechando) abrir(); }); }
                else if (falando && vazio * .02f > CALA) { falando = false; cheio = vazio = 0; conferir(true); h.post(() -> o.falando(false)); h.postDelayed(this::fechar, 30); }
                float fv = (float) Math.min(1, v / 6500), fg = (float) Math.min(1, g / 5000), fa = (float) Math.min(1, Math.max(0, v - g) / 5000); h.post(() -> o.volume(fv, fg, fa));
                synchronized (antes) {                                             // o que veio antes sai primeiro, em pedaços, sem nunca segurar a linha principal
                    OutputStream w = boca;
                    if (w == null) antes[iAntes = (iAntes + 1) % antes.length] = q.clone();
                    else try { if (inicio != null) { byte[] j = new byte[inicio.length + 2 * n]; System.arraycopy(inicio, 0, j, 0, inicio.length); System.arraycopy(bytes(q, n), 0, j, inicio.length, 2 * n); inicio = j; int m0 = Math.min(6400, inicio.length - iInicio); w.write(inicio, iInicio, m0); iInicio += m0; if (iInicio >= inicio.length) inicio = null; } else w.write(bytes(q, n)); } catch (IOException e) { boca = null; inicio = null; }
                }
            }
        } catch (IOException | InterruptedException | RuntimeException e) { if (ligado) { Log.w("Rasante", "microfone", e); h.post(() -> o.erro("o microfone parou", true)); } }
        finally { if (m != null) { try { m.stop(); } catch (RuntimeException ignora) { } m.release(); } if (f != null) try { f.close(); } catch (IOException ignora) { } }
    }

    private void guardar(short[] q) { if (q == null) return; if (nFala + q.length > fala.length) { System.arraycopy(fala, fala.length / 2, fala, 0, fala.length / 2); nFala = fala.length / 2; } System.arraycopy(q, 0, fala, nFala, q.length); nFala += q.length; }

    /** A frase acabou: fecha o som, e o reconhecedor entrega o que faltava. */
    private void fechar() {
        OutputStream s = boca; if (s == null || falando || fechando) return;
        byte[] resta; int deOnde; synchronized (antes) { resta = inicio; deOnde = iInicio; inicio = null; boca = null; } fechando = true; fechadas++;
        if (resta != null && deOnde < resta.length) { new Thread(() -> { try { s.write(resta, deOnde, resta.length - deOnde); } catch (IOException ignora) { } h.post(() -> encerrar(s)); }, "resto").start(); return; }      // frase curtinha: o começo ainda nem tinha saído todo
        encerrar(s);
    }
    private void encerrar(OutputStream s) {
        try { s.close(); } catch (IOException ignora) { } if (r != null) r.stopListening(); long marca = mudou; int minha = escuta;
        h.postDelayed(() -> { if (fechando && ligado && minha == escuta) { String t = parcial; solta(); if (!t.isEmpty() && mudou >= marca) entregar(t); } }, 900);      // não respondeu: vale o que já tinha escrito
    }
    private void solta() { fechando = false; parcial = respirado = ""; try { if (orelha != null) orelha.close(); } catch (IOException ignora) { } orelha = null; if (r != null) r.cancel(); if (falando) h.postDelayed(() -> { if (ligado && falando && boca == null && !fechando) abrir(); }, 70); }      // o reconhecedor precisa de um instante para largar a frase anterior

    // ── o boletim: só números, para quem cuida do Rasante ver de longe por que uma frase não chegou ──
    private int abertas, fechadas, entregues, outras, pelaPalavra, falhasVoz; private volatile int ultimoErro; private volatile long levouVoz;
    org.json.JSONObject boletim() throws org.json.JSONException { return new org.json.JSONObject().put("chao", Math.round(chao.altura)).put("limite", Math.round(chao.limite())).put("nivel", Math.round(nivel)).put("falando", falando).put("abertas", abertas).put("fechadas", fechadas).put("entregues", entregues).put("outras", outras).put("pela_palavra", pelaPalavra).put("erro", ultimoErro).put("no_aparelho", noAparelho).put("voz", voz != null && voz.tem()).put("so_ela", Guarda.soEu(c)).put("nota", voz == null ? 0 : Math.round(voz.nota * 100) / 100.0).put("voz_ms", levouVoz).put("falhas_voz", falhasVoz).put("dela", dela).put("alheia", alheia).put("letras", parcial.length()).put("outro_app", outroApp).put("quieto", quieto()); }

    private void vigiar() {
        if (!ligado) return;
        if (falando && boca != null && parcial.isEmpty() && SystemClock.uptimeMillis() - mudou > 15_000) { acaba = true; mudou = SystemClock.uptimeMillis(); }      // quinze segundos de som e nem uma palavra: não é fala, larga
        if (falando && boca != null && !parcial.isEmpty() && SystemClock.uptimeMillis() - mudou > 2200) { acaba = true; pelaPalavra++; mudou = SystemClock.uptimeMillis(); }      // o texto parou de crescer há mais de dois segundos: a frase acabou, por mais barulho que haja
        if (!parcial.isEmpty() && !parcial.equals(respirado) && SystemClock.uptimeMillis() - mudou > 260) { respirado = parcial; if (!alheia && !eco) o.respirou(parcial); }      // ela tomou fôlego: a IA já pode ir pensando
        h.postDelayed(this::vigiar, 60);
    }

    void desligar() { ligado = false; juiz.shutdown(); OutputStream s = boca; boca = null; try { if (s != null) s.close(); if (orelha != null) orelha.close(); } catch (IOException ignora) { } if (r != null) { r.cancel(); r.destroy(); r = null; } }

    private int escuta;
    /** Uma por escuta: o resultado atrasado da anterior (que podia ser a nossa própria voz) não vale mais. */
    private final class Escuta implements RecognitionListener {
        private final int eu; Escuta(int eu) { this.eu = eu; }
        private String texto(Bundle b) { ArrayList<String> l = b == null ? null : b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION); return l == null || l.isEmpty() ? "" : l.get(0).trim(); }
        @Override public void onPartialResults(Bundle b) { if (eu != escuta) return; String t = texto(b); if (!t.isEmpty() && !t.equals(parcial)) { parcial = t; mudou = SystemClock.uptimeMillis(); erros = 0; if (!praOGoogle(t) && !alheia && !(eco && o.repete(t))) o.parcial(t); } }
        @Override public void onResults(Bundle b) { if (eu != escuta) return; String t = texto(b); if (t.isEmpty()) t = parcial; boolean meio = boca != null; erros = 0; if (meio) { try { boca.close(); } catch (IOException ignora) { } boca = null; } solta(); if (!t.isEmpty()) entregar(t); }
        @Override public void onError(int e) {
            if (eu != escuta) return;
            String t = parcial; OutputStream s = boca; boca = null; try { if (s != null) s.close(); } catch (IOException ignora) { }
            boolean vazio = e == SpeechRecognizer.ERROR_NO_MATCH || e == SpeechRecognizer.ERROR_SPEECH_TIMEOUT || e == SpeechRecognizer.ERROR_CLIENT; Log.i("Rasante", "reconhecedor: " + e); ultimoErro = e;
            if (!vazio) { if (r != null) { r.destroy(); r = null; } if (noAparelho && (e == SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED || e == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE)) { pelaRede(); erros = 0; } else if (++erros > 5) { o.erro("o reconhecimento de fala não respondeu", false); erros = 0; } }
            solta(); if (!t.isEmpty()) entregar(t);
        }
        @Override public void onReadyForSpeech(Bundle b) {} @Override public void onBeginningOfSpeech() {} @Override public void onRmsChanged(float v) {} @Override public void onBufferReceived(byte[] b) {} @Override public void onEndOfSpeech() {} @Override public void onEvent(int t, Bundle b) {}
    }
}
