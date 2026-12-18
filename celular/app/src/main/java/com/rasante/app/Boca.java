package com.rasante.app;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.os.Bundle;
import android.os.SystemClock;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.util.Log;
import java.io.File;
import java.text.Normalizer;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

/** A resposta em voz alta, com a voz que o próprio Android tem, sem internet. Celular no silencioso ou no vibrar: só escreve. Enquanto fala, o Ouvido sabe, e não toma a própria voz por pedido. */
final class Boca {
    private static final String GOOGLE = "com.google.android.tts"; private static final int MAXIMO = 900;
    private final Context c; private TextToSpeech t; private volatile boolean pronta, falando; private volatile long calouEm = -99_999; private volatile Set<String> dito = new HashSet<>(); private String espera; private int n;

    Boca(Context c) {
        this.c = c; boolean g; try { c.getPackageManager().getPackageInfo(GOOGLE, 0); g = true; } catch (android.content.pm.PackageManager.NameNotFoundException e) { g = false; }
        t = new TextToSpeech(c, this::abriu, g ? GOOGLE : null);
    }
    private void abriu(int q) {
        if (q != TextToSpeech.SUCCESS || t == null) { Log.w("Rasante", "sem voz para falar: " + q); return; }
        t.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANT).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
        Locale br = Locale.forLanguageTag("pt-BR"); if (t.setLanguage(br) < 0) { Log.w("Rasante", "sem voz em português"); return; }
        try { Voice m = null; for (Voice v : t.getVoices()) if (v.getLocale().getLanguage().equals("pt") && v.getLocale().getCountry().equals("BR") && !v.isNetworkConnectionRequired() && !v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED) && (m == null || v.getQuality() > m.getQuality() || v.getQuality() == m.getQuality() && v.getName().compareTo(m.getName()) < 0)) m = v; for (Voice v : t.getVoices()) if (v.getName().equals(Guarda.p(c).getString("voz_dele", ""))) m = v; if (m != null) t.setVoice(m); } catch (RuntimeException e) { Log.w("Rasante", "vozes", e); }
        t.setSpeechRate(1.12f);
        t.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String i) { falando = true; if (Guarda.teste(c)) Log.i("Rasante", "boca começou"); } @Override public void onDone(String i) { acabou(i); } @Override public void onError(String i) { acabou(i); } @Override public void onStop(String i, boolean m) { acabou(i); }
        });
        pronta = true; String e = espera; espera = null; if (e != null) falar(e);
    }
    private void acabou(String i) { if (Guarda.teste(c)) Log.i("Rasante", "boca parou"); if (i.equals("r" + n)) { falando = false; calouEm = SystemClock.uptimeMillis(); } }

    /** Há voz nossa no ar, ou acabou de haver: o alto-falante ainda ecoa. */
    boolean ecoa() { return falando || SystemClock.uptimeMillis() - calouEm < 350; }
    private static Set<String> palavras(String t) { Set<String> s = new HashSet<>(Arrays.asList(Normalizer.normalize(t, Normalizer.Form.NFKD).replaceAll("\\p{M}", "").toLowerCase(Locale.ROOT).split("[^a-z0-9]+"))); s.removeIf(x -> x.length() < 3); return s; }
    /** Isto é o que nós mesmos dissemos, ouvido de volta? */
    boolean repete(String t) { Set<String> p = palavras(t); if (p.isEmpty()) return false; int tem = 0; for (String x : p) if (dito.contains(x)) tem++; return tem >= .6 * p.size(); }

    /** O texto como se lê: sem marcador, sem aspas, sem endereço. */
    static String lida(String t) {
        t = t.replaceAll("https?://\\S+", "").replaceAll("(?m)^\\s*[-•*]\\s*", "").replaceAll("[«»*_#`]", "").replaceAll("[\\x{1F000}-\\x{1FAFF}\\x{2600}-\\x{27BF}]", "").replaceAll("([^.!?:;,])\\s*\\n+", "$1. ").replaceAll("\\s+", " ").trim();
        if (t.length() <= MAXIMO) return t; int i = Math.max(t.lastIndexOf(". ", MAXIMO), MAXIMO / 2); return t.substring(0, i + 1) + " O resto está na tela.";
    }
    private static final java.util.regex.Pattern OFERECE = java.util.regex.Pattern.compile("(?iu)(?:quer que eu|posso ajudar|o que mais|mais alguma|algo mais|qual (?:é )?o próximo|deseja|se quiser|estou à disposição|é só (?:pedir|falar))");
    /** O que se diz em voz alta: uma frase, e só; o resto está na tela (Castro, 18/12/2026: «sempre resumo coisa breve»). */
    static String curta(String t) {
        for (String f : lida(t).split("(?<=[.!?])\\s+")) {
            f = f.trim(); if (f.isEmpty() || OFERECE.matcher(f).find()) continue; if (f.length() <= 100) return f;
            int i = Math.max(f.lastIndexOf(", ", 100), f.lastIndexOf(": ", 100)); if (i < 35) i = f.lastIndexOf(' ', 100); return f.substring(0, Math.max(i, 35)).replaceAll("[ ,;:]+$", "") + ".";
        }
        return "";
    }
    void falar(String texto) {
        String x = Guarda.p(c).getBoolean("falar_tudo", false) ? lida(texto) : curta(texto); if (x.isEmpty() || t == null) return; if (!pronta) { espera = texto; return; }
        if (c.getSystemService(AudioManager.class).getRingerMode() != AudioManager.RINGER_MODE_NORMAL && !fone()) return;
        dito = palavras(x); falando = true; if (t.speak(x, TextToSpeech.QUEUE_FLUSH, new Bundle(), "r" + ++n) != TextToSpeech.SUCCESS) falando = false;
    }
    /** No silencioso, com fone, ninguém mais ouve: pode falar. */
    private boolean fone() { for (android.media.AudioDeviceInfo d : c.getSystemService(AudioManager.class).getDevices(AudioManager.GET_DEVICES_OUTPUTS)) { int q = d.getType(); if (q == android.media.AudioDeviceInfo.TYPE_BLUETOOTH_A2DP || q == android.media.AudioDeviceInfo.TYPE_BLE_HEADSET || q == android.media.AudioDeviceInfo.TYPE_WIRED_HEADPHONES || q == android.media.AudioDeviceInfo.TYPE_WIRED_HEADSET || q == android.media.AudioDeviceInfo.TYPE_USB_HEADSET) return true; } return false; }
    void calar() { espera = null; if (t != null && falando) t.stop(); }
    void fechar() { espera = null; TextToSpeech x = t; t = null; if (x != null) { x.stop(); x.shutdown(); } falando = false; }
    /** Ainda há o que dizer? Quem fecha o Rasante espera a despedida. */
    boolean falando() { return falando; }
    void gravar(String texto, File f) { if (t != null) t.synthesizeToFile(texto, new Bundle(), f, "g"); }
}
