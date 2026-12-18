package com.rasante.app;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.util.Base64;
import android.util.Log;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import java.io.File;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.TimeUnit;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** A chegada: a ave por cima da tela do celular, com a mesma conversa do computador (chegada.js). Aqui fica só o que é do Android: falar, ouvir, gravar e pedir permissão. O fundo é a tela da pessoa. */
public class Chegada extends Activity {
    private WebView w; private final Handler h = new Handler(Looper.getMainLooper()); private boolean carregou, morta; private final List<String> fila = new ArrayList<>();
    private TextToSpeech t; private volatile boolean temVoz; private volatile int cala, ultima; private volatile boolean falando; private final List<Object[]> paraDizer = new ArrayList<>(); private final List<Voice> vozes = new ArrayList<>();
    private Ouvido ouvido; private volatile boolean gravando; private short[][] lidas = new short[12][];

    @SuppressLint("SetJavaScriptEnabled") @Override protected void onCreate(Bundle b) {
        super.onCreate(b); getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); getWindow().setDecorFitsSystemWindows(false); getWindow().setStatusBarColor(0); getWindow().setNavigationBarColor(0); getWindow().setNavigationBarContrastEnforced(false); WindowManager.LayoutParams a = getWindow().getAttributes(); a.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS; getWindow().setAttributes(a);      // a tela da pessoa aparece até a borda
        if (Guarda.teste(this)) WebView.setWebContentsDebuggingEnabled(true); Guarda.p(this).edit().putBoolean("chegada_vista", true).apply();
        w = new WebView(this); w.setBackgroundColor(0); WebSettings s = w.getSettings(); s.setJavaScriptEnabled(true); s.setAllowFileAccess(true); s.setTextZoom(100); s.setMediaPlaybackRequiresUserGesture(false); w.addJavascriptInterface(new Casa(), "Android"); setContentView(w);
        String so = getIntent().getStringExtra("so"); w.loadUrl("file:///android_asset/chegada-celular.html" + (so == null || !so.matches("[a-z]{1,12}") ? "" : "#" + so)); t = new TextToSpeech(this, this::abriuVoz);
    }
    @Override public void onBackPressed() { w.evaluateJavascript("document.getElementById('sair').click()", null); }
    @Override protected void onDestroy() { morta = true; gravando = false; parouDeOuvir(); if (t != null) { t.stop(); t.shutdown(); t = null; } w.destroy(); super.onDestroy(); }

    private void conta(JSONObject m) { String js = "receba(" + m + ")"; h.post(() -> { if (!morta) w.evaluateJavascript(js, null); }); }
    private static JSONObject j(Object... kv) { JSONObject o = new JSONObject(); try { for (int i = 0; i < kv.length; i += 2) o.put((String) kv[i], kv[i + 1]); } catch (JSONException e) { throw new IllegalArgumentException(e); } return o; }

    // ── a voz dele: feita em arquivo e tocada na própria tela, para a onda seguir o som de verdade ──
    private void abriuVoz(int q) {
        if (q != TextToSpeech.SUCCESS || t == null || t.setLanguage(Locale.forLanguageTag("pt-BR")) < 0) { Log.w("Rasante", "sem voz em português: " + q); h.post(() -> { for (Object[] x : paraDizer) conta(j("tipo", "falar", "id", x[0], "som", "", "fim", true)); paraDizer.clear(); }); return; }
        try { for (Voice v : t.getVoices()) if (v.getLocale().getLanguage().equals("pt") && "BR".equals(v.getLocale().getCountry()) && !v.isNetworkConnectionRequired() && !v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) vozes.add(v); } catch (RuntimeException e) { Log.w("Rasante", "vozes", e); }
        vozes.sort((a, b) -> a.getQuality() != b.getQuality() ? b.getQuality() - a.getQuality() : a.getName().compareTo(b.getName())); t.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANT).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build()); t.setSpeechRate(1.08f);
        t.setOnUtteranceProgressListener(new UtteranceProgressListener() { @Override public void onStart(String i) { } @Override public void onDone(String i) { fez(i); } @Override public void onError(String i) { fez(i); } });
        temVoz = true; h.post(() -> { for (Object[] x : paraDizer) dizer((int) x[0], (String) x[1], (String) x[2]); paraDizer.clear(); });
    }
    private void usar(String qual) { String q = qual.isEmpty() ? Guarda.p(this).getString("voz_dele", "") : qual.replace("sistema:", ""); Voice m = vozes.isEmpty() ? null : vozes.get(0); for (Voice v : vozes) if (v.getName().equals(q)) m = v; if (m != null) t.setVoice(m); }
    private File som(String i) { return new File(getCacheDir(), "fala-" + i + ".wav"); }
    private void dizer(int id, String texto, String voz) {
        if (!temVoz) { paraDizer.add(new Object[]{id, texto, voz}); return; } String x = Boca.lida(texto).trim(); if (x.isEmpty() || id <= cala) { conta(j("tipo", "falar", "id", id, "som", "", "fim", true)); return; } ultima = id; falando = true; calarOuvido(true); usar(voz);
        String[] p = x.split("(?<=[.!?:])\\s+"); for (int i = 0; i < p.length; i++) { String u = id + "." + i + "." + (i == p.length - 1 ? 1 : 0); t.synthesizeToFile(p[i], new Bundle(), som(u), u); }
    }
    private void fez(String u) {
        String[] p = u.split("\\."); int id = Integer.parseInt(p[0]); File f = som(u); JSONObject m = j("tipo", "falar", "id", id, "onde", "painel", "som", "", "taxa", 0, "fim", p[2].equals("1"));
        try { if (id > cala && f.length() > 44) { byte[] b = Files.readAllBytes(f.toPath()); ByteBuffer q = ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN); int taxa = q.getInt(24), d = 12; while (d + 8 < b.length && !(b[d] == 'd' && b[d + 1] == 'a' && b[d + 2] == 't' && b[d + 3] == 'a')) d += 8 + Math.max(0, q.getInt(d + 4)); m.put("taxa", taxa); m.put("som", Base64.encodeToString(Arrays.copyOfRange(b, Math.min(b.length, d + 8), b.length), Base64.NO_WRAP)); } } catch (java.io.IOException | JSONException | RuntimeException e) { Log.w("Rasante", "fala", e); }
        f.delete(); if (id > cala) conta(m);
    }

    // ── escolher falando: o mesmo ouvido do Rasante, só para saber qual opção é ──
    private void calarOuvido(boolean sim) { if (ouvido != null) ouvido.calar(sim); }
    private void parouDeOuvir() { if (ouvido != null) { ouvido.desligar(); ouvido = null; } }
    private void ouvir(ArrayList<String> nomes) {
        if (!Guarda.ouve(this) || Sessao.aberta) return; parouDeOuvir();
        ouvido = new Ouvido(this, new Ouvido.Ouvinte() {
            @Override public void parcial(String x) { } @Override public void respirou(String x) { } @Override public void falando(boolean sim) { } @Override public void avisa(String x) { } @Override public void outraVoz(boolean curta) { } @Override public boolean ecoa() { return falando; } @Override public boolean repete(String x) { return false; } @Override public void interrompeu() { }
            @Override public void frase(String x) { if (!falando) conta(j("tipo", "dito", "texto", x)); } @Override public void volume(float v, float g, float a) { if (!falando) conta(j("tipo", "nivel", "volume", v, "graves", g, "agudos", a)); } @Override public void erro(String porque, boolean grave) { if (grave) h.post(Chegada.this::parouDeOuvir); }
        }, null, nomes, null); ouvido.calar(falando);
    }

    // ── uma frase da leitura: grava até ela calar ──
    @SuppressLint("MissingPermission") private void gravar(int qual) {
        gravando = true; new Thread(() -> {
            AudioRecord m = null; JSONObject r = j("tipo", "gravou", "i", qual);
            try {
                int hz = Som.HZ, passo = hz / 50; m = new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, hz, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, Math.max(hz, 2 * AudioRecord.getMinBufferSize(hz, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT))); if (m.getState() != AudioRecord.STATE_INITIALIZED) throw new IllegalStateException("o microfone está ocupado");
                m.startRecording(); Ouvido.NOSSAS.add(m.getAudioSessionId()); Chao chao = new Chao(50); short[] tudo = new short[12 * hz], q = new short[passo]; int n = 0, altos = 0, quieto = 0, espera = 0; double soma = 0;
                while (gravando) {
                    int l = m.read(q, 0, passo); if (l <= 0) throw new IllegalStateException("o microfone parou"); double s = 0; for (int k = 0; k < l; k++) s += (double) q[k] * q[k]; double v = Math.sqrt(s / l); chao.ouvir(v); boolean alto = v > chao.limite(); if (espera % 3 == 0) conta(j("tipo", "nivel", "volume", Math.min(1, v / 5200), "graves", Math.min(1, v / 9000), "agudos", Math.min(1, v / 14000)));
                    altos += alto ? 1 : 0; quieto = alto ? 0 : quieto + 1; if (alto) soma += v; if (altos > 0 && n + l <= tudo.length) { System.arraycopy(q, 0, tudo, n, l); n += l; } if (altos > 40 && quieto > 40 || n + l > tudo.length) break; if (altos <= 40 && quieto > 75) { altos = 0; n = 0; soma = 0; } if (++espera > 700 && altos == 0) { r.put("calada", true); break; }
                }
                if (!gravando) return; if (!r.has("calada")) { lidas[qual] = Arrays.copyOf(tudo, n); r.put("s", altos / 50.0); r.put("baixo", soma / Math.max(1, altos) < 260); }
            } catch (Exception e) { Log.w("Rasante", "leitura", e); try { r.put("erro", String.valueOf(e.getMessage())); } catch (JSONException ignora) { } }
            finally { if (m != null) { try { m.stop(); } catch (RuntimeException ignora) { } m.release(); } }
            gravando = false; conta(r);
        }, "leitura").start();
    }

    /** O que a conversa pode pedir ao aparelho. */
    private final class Casa {
        @JavascriptInterface public String config() { android.content.SharedPreferences p = Guarda.p(Chegada.this); try { return j("falar", Guarda.jeito(Chegada.this, "falar"), "chamar", Guarda.jeito(Chegada.this, "chamar"), "so_eu", Guarda.soEu(Chegada.this), "acessivel", p.getBoolean("acessivel", false), "voz_dele", p.getString("voz_dele", ""), "chegada", new JSONObject(p.getString("chegada", "{}")), "atalho", "", "provedor", p.getString("provedor", ""), "provados", new JSONObject()).toString(); } catch (JSONException e) { return "{}"; } }
        @JavascriptInterface public void guardar(String x) { try { JSONObject o = new JSONObject(x); android.content.SharedPreferences.Editor e = Guarda.p(Chegada.this).edit(); for (String k : new String[]{"falar", "chamar"}) if (o.has(k)) e.putBoolean("jeito_" + k, o.getBoolean(k)); for (String k : new String[]{"so_eu", "acessivel"}) if (o.has(k)) e.putBoolean(k, o.getBoolean(k)); for (String k : new String[]{"voz_dele", "provedor"}) if (o.has(k)) e.putString(k, o.getString(k).replace("sistema:", "")); if (o.has("chegada")) e.putString("chegada", o.getJSONObject("chegada").toString()); e.apply(); } catch (JSONException e) { Log.w("Rasante", "guardar", e); } }
        @JavascriptInterface public void dizer(int id, String texto, String voz) { h.post(() -> Chegada.this.dizer(id, texto, voz)); }
        @JavascriptInterface public void calar() { h.post(() -> { cala = ultima; falando = false; paraDizer.clear(); if (t != null) t.stop(); calarOuvido(false); }); }
        @JavascriptInterface public void tocou(int id) { h.postDelayed(() -> { if (id == ultima) { falando = false; calarOuvido(false); } }, 250); }
        @JavascriptInterface public void opcoes(boolean ligar, String nomes) { h.post(() -> { if (!ligar) { parouDeOuvir(); return; } ArrayList<String> l = new ArrayList<>(); try { JSONArray a = new JSONArray(nomes); for (int i = 0; i < a.length(); i++) l.add(a.getString(i)); } catch (JSONException e) { Log.w("Rasante", "nomes", e); } ouvir(l); }); }
        @JavascriptInterface public void vozes() { h.post(() -> { try { JSONArray a = new JSONArray(); String[] aves = {"Andorinha", "Gavião", "Garça", "Falcão", "Arara", "Tucano", "Sabiá", "Condor"}; for (int i = 0; i < Math.min(vozes.size(), aves.length); i++) a.put(j("id", "sistema:" + vozes.get(i).getName(), "nome", aves[i], "diz", "do Android, sem internet", "lingua", "pt-BR", "de", "sistema")); conta(j("tipo", "vozes", "vozes", a, "erros", new JSONObject(), "aberta", j("tem", true), "elevenlabs", false, "padrao", vozes.isEmpty() ? "" : "sistema:" + vozes.get(0).getName())); } catch (RuntimeException e) { Log.w("Rasante", "vozes", e); } }); }
        @JavascriptInterface public void gravar(int i) { h.post(() -> { parouDeOuvir(); Chegada.this.gravar(Math.max(0, Math.min(11, i))); }); }
        @JavascriptInterface public void pararDeGravar() { gravando = false; }
        @JavascriptInterface public void esquecerLeitura() { lidas = new short[12][]; }
        @JavascriptInterface public void aprender(int n) { new Thread(() -> { String nao; try { List<short[]> l = new ArrayList<>(); for (int i = 0; i < Math.min(n, 12); i++) if (lidas[i] != null) l.add(lidas[i]); nao = new Voz(Chegada.this).cadastrar(l); } catch (Exception e) { Log.w("Rasante", "aprender", e); nao = "Não consegui aprender agora. Tente de novo."; } conta(j("tipo", "aprendeu", "nao", nao == null ? "" : nao)); }, "aprender").start(); }
        @JavascriptInterface public boolean leitor() { return getSystemService(AccessibilityManager.class).isTouchExplorationEnabled(); }
        @JavascriptInterface public boolean mudo() { return getSystemService(AudioManager.class).getRingerMode() != AudioManager.RINGER_MODE_NORMAL; }
        @JavascriptInterface public String provedores() { JSONArray a = new JSONArray(); String[][] l = {{"claude", "Claude"}, {"codex", "Codex"}, {"gemini", "Gemini"}}; for (String[] x : l) a.put(j("id", x[0], "nome", x[1], "onde", "assinatura")); return a.toString(); }
        @JavascriptInterface public void ia(String qual) { if (qual.isEmpty() || qual.matches("[a-z0-9-]{1,30}")) new Thread(() -> perguntarIA(qual), "ia").start(); }
        @JavascriptInterface public String licencas() { boolean bateria = getSystemService(android.os.PowerManager.class).isIgnoringBatteryOptimizations(getPackageName()); return j("conta", Guarda.pareado(Chegada.this), "microfone", Guarda.ouve(Chegada.this), "tela", Guarda.ligaSozinho(Chegada.this) || Piloto.eu != null, "bateria", bateria, "atualizar", Atualiza.pode(Chegada.this)).toString(); }
        @JavascriptInterface public void pedirLicenca(String q) { h.post(() -> { Uri eu = Uri.parse("package:" + getPackageName()); try { switch (q) {
            case "microfone": requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO, Manifest.permission.POST_NOTIFICATIONS}, 1); break;
            case "conta": startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(getString(R.string.servidor).replaceAll("/rasante/ws$", "/#rasante")))); break;
            case "tela": startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)); break;
            case "bateria": startActivity(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, eu)); break;
            case "atualizar": startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, eu)); break;
            default: startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, eu)); } } catch (android.content.ActivityNotFoundException e) { Log.w("Rasante", "licença " + q, e); } }); }
        @JavascriptInterface public void fechar(String para) { h.post(() -> { parouDeOuvir(); finish(); overridePendingTransition(0, 0); if (para.equals("abrir")) startActivity(new Intent(Chegada.this, Abrir.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); else if (!para.isEmpty()) startActivity(new Intent(Chegada.this, Painel.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); else if (Guarda.pareado(Chegada.this) && Guarda.ouve(Chegada.this) && Guarda.jeito(Chegada.this, "chamar") && !Sessao.aberta) startForegroundService(new Intent(Chegada.this, Sessao.class).putExtra("vigiar", true)); }); }
    }

    /** Quem pensa pelo celular é o servidor dela: ele conta o que está ligado lá, e prova a que ela escolher. */
    private void perguntarIA(String qual) {
        JSONObject r = null; try (Response x = new OkHttpClient.Builder().readTimeout(110, TimeUnit.SECONDS).build().newCall(new Request.Builder().url(Guarda.servidor(this).replaceFirst("^ws", "http") + "?ia" + (qual.isEmpty() ? "" : "=" + qual)).header("Authorization", "Bearer " + Guarda.senha(this)).build()).execute()) { if (x.isSuccessful()) r = new JSONObject(x.body().string()); } catch (java.io.IOException | JSONException | IllegalArgumentException e) { Log.w("Rasante", "ia", e); }
        try { if (!qual.isEmpty()) { conta(r == null ? j("tipo", "provado", "id", qual, "ok", false, "porque", "o servidor não respondeu", "s", JSONObject.NULL, "modelo", "") : r.put("tipo", "provado")); return; } JSONArray l = r == null ? new JSONArray() : r.getJSONArray("lista"); for (int i = 0; i < l.length(); i++) conta(l.getJSONObject(i).put("tipo", "provedor")); if (l.length() == 0) for (String i : new String[]{"claude", "codex", "gemini"}) conta(j("tipo", "provedor", "id", i, "estado", "instalar")); } catch (JSONException e) { Log.w("Rasante", "ia", e); }
    }
}
