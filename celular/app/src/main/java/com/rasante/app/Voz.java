package com.rasante.app;

import ai.onnxruntime.OnnxTensor;
import ai.onnxruntime.OrtEnvironment;
import ai.onnxruntime.OrtException;
import ai.onnxruntime.OrtSession;
import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.util.Log;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.nio.channels.FileChannel;
import java.util.Collections;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONException;

/** De quem é a voz: a dele ou a de quem está por perto. O modelo (CAM++ da 3D-Speaker, o mesmo do computador) roda aqui; o som não sai do aparelho e dele só se guarda a «assinatura», 192 números. */
final class Voz {
    static final int ELA = 1, CURTA = 0, OUTRA = -1;
    // a partir de quantos segundos de voz, abaixo de que nota é outra pessoa. Medido em 16/12/2026 com áudios gravados neste mesmo celular: em 2 s, a dele passa 94 vezes em 100, e 96 em 100 das outras 15 pessoas param
    private static final float[][] LIMITES = {{3f, .40f}, {2f, .36f}, {1.6f, .33f}, {1.2f, .30f}, {.8f, .24f}};
    private static OrtSession modelo; private static float[] mel;
    private final Context c; private float[] perfil; private long em; private int aprendeu; volatile float nota; static volatile String falhou = "";

    Voz(Context c) { this.c = c; ler(); }

    static synchronized void preparar(Context c) throws IOException, OrtException {
        if (modelo != null) return;
        try (InputStream i = c.getAssets().open("mel.bin")) { FloatBuffer f = ByteBuffer.wrap(i.readAllBytes()).order(ByteOrder.LITTLE_ENDIAN).asFloatBuffer(); mel = new float[f.remaining()]; f.get(mel); }
        try (AssetFileDescriptor a = c.getAssets().openFd("pessoa.onnx"); FileInputStream f = a.createInputStream(); OrtSession.SessionOptions o = new OrtSession.SessionOptions()) { o.setIntraOpNumThreads(2); o.setInterOpNumThreads(1); modelo = OrtEnvironment.getEnvironment().createSession(f.getChannel().map(FileChannel.MapMode.READ_ONLY, a.getStartOffset(), a.getLength()), o); }
    }

    private static float[] unitario(float[] v) { double s = 0; for (float x : v) s += x * x; s = Math.max(1e-9, Math.sqrt(s)); float[] r = new float[v.length]; for (int i = 0; i < v.length; i++) r[i] = (float) (v[i] / s); return r; }
    private static float parecido(float[] a, float[] b) { float s = 0; for (int i = 0; i < a.length; i++) s += a[i] * b[i]; return s; }

    static float[] assinatura(Context c, float[] x) throws IOException, OrtException {
        preparar(c); float[][] f = Som.faixas(x, mel);
        try (OnnxTensor t = OnnxTensor.createTensor(OrtEnvironment.getEnvironment(), new float[][][]{f}); OrtSession.Result r = modelo.run(Collections.singletonMap("x", t))) { return unitario(((float[][]) r.get(0).getValue())[0]); }
    }

    // ── o cadastro ──
    boolean tem() { return perfil != null; }
    long em() { return em; }
    private void ler() { try { String s = Guarda.p(c).getString("voz", ""); if (!s.isEmpty()) { perfil = deJson(new JSONArray(s)); em = Guarda.p(c).getLong("voz_em", 0); } } catch (JSONException | RuntimeException e) { perfil = null; } }
    private static float[] deJson(JSONArray a) throws JSONException { if (a.length() != 192) throw new JSONException("voz torta"); float[] v = new float[192]; for (int i = 0; i < 192; i++) v[i] = (float) a.getDouble(i); return unitario(v); }
    void guardar(float[] v, long quando) { perfil = v; em = quando; JSONArray a = new JSONArray(); try { for (float x : v) a.put(Math.round(x * 1e5) / 1e5); } catch (JSONException ignora) { return; } Guarda.p(c).edit().putString("voz", a.toString()).putLong("voz_em", quando).apply(); }
    /** A voz que o servidor já conhece: a do computador, reforçada com falas deste celular. */
    void receber(JSONArray a, long quando) { try { guardar(deJson(a), quando); } catch (JSONException e) { Log.w("Rasante", "voz", e); } }
    static void esquecer(Context c) { Guarda.p(c).edit().remove("voz").remove("voz_em").apply(); }

    /** De três frases. Nulo se deu certo, ou o que dizer a ela. */
    String cadastrar(List<short[]> frases) throws IOException, OrtException {
        java.util.ArrayList<float[]> v = new java.util.ArrayList<>(); for (short[] q : frases) { float[] x = Som.aparar(Som.flutua(q, q.length)); if (x.length >= 1.2 * Som.HZ) v.add(assinatura(c, x)); }
        if (v.size() < 2) return "Ouvi pouco. Fale as frases inteiras, perto do celular.";
        float[] s = new float[192]; for (float[] x : v) for (int i = 0; i < 192; i++) s[i] += x[i]; s = unitario(s);
        for (float[] x : v) if (parecido(x, s) < .45f) return "As frases saíram diferentes demais. Tente de novo, sem barulho nem outra pessoa falando.";
        guardar(s, System.currentTimeMillis() / 1000); return null;
    }

    /** De -1 a 1, o quanto este trecho é a voz dela. NaN: não há cadastro, é curto demais, ou não deu para medir. */
    float nota(short[] q, int n) {
        if (perfil == null) return Float.NaN;
        try { float[] x = Som.aparar(Som.flutua(q, n)); return x.length < .8f * Som.HZ ? Float.NaN : parecido(assinatura(c, x.length > 6 * Som.HZ ? java.util.Arrays.copyOfRange(x, x.length - 6 * Som.HZ, x.length) : x), perfil); } catch (IOException | OrtException | RuntimeException | LinkageError | OutOfMemoryError e) { Log.w("Rasante", "voz", e); return Float.NaN; }
    }
    /** Só o pedaço em que é ela quem fala: com muita conversa dos outros na frente, quem transcreve escreve os outros e esquece dela (medido em 17/12/2026 no computador: de 94 para 67 em 100). */
    short[] recorte(short[] q) {
        int janela = 4 * Som.HZ / 5, passo = Som.HZ / 5; if (perfil == null || q.length < janela + 2 * passo) return q;
        try {
            int n = (q.length - janela) / passo + 1; float[] v = new float[n]; float maior = -1; for (int i = 0; i < n; i++) { v[i] = parecido(assinatura(c, Som.flutua(java.util.Arrays.copyOfRange(q, i * passo, i * passo + janela), janela)), perfil); maior = Math.max(maior, v[i]); }
            if (maior < .3f) return q; int a = 0, b = n - 1; while (v[a] < .55f * maior) a++; while (v[b] < .55f * maior) b--; int de = a * passo + Som.HZ / 20, ate = Math.min(q.length, b * passo + 3 * Som.HZ / 4); return ate - de < Som.HZ / 2 ? q : java.util.Arrays.copyOfRange(q, de, ate);
        } catch (IOException | OrtException | RuntimeException | LinkageError | OutOfMemoryError e) { Log.w("Rasante", "voz", e); return q; }
    }

    /** De quem é este trecho? `estrito`: há uma pergunta na tela esperando o «pode». `eco`: o próprio celular estava falando, ou tocando um vídeo; a voz dele, medida contra a dela, nunca passou de 0,26. */
    int quem(short[] q, int n, boolean estrito, boolean eco) {
        if (perfil == null) return ELA;
        try {
            float[] x = Som.aparar(Som.flutua(q, n)); float dura = x.length / (float) Som.HZ, limite = -1; for (float[] l : LIMITES) if (dura >= l[0]) { limite = l[1]; break; }
            if (eco) limite = dura >= .6f ? .30f : 2;
            if (limite < 0 && estrito && dura >= .6f) limite = .20f;
            if (limite < 0) return CURTA;      // o «pode» dela dura 0,3 s e era sempre recusado (18/12/2026): curta assim não diz de quem é, e vale quem falou por último
            float[] v = assinatura(c, x.length > 6 * Som.HZ ? java.util.Arrays.copyOfRange(x, x.length - 6 * Som.HZ, x.length) : x); nota = parecido(v, perfil); if (Guarda.teste(c)) Log.i("Rasante", String.format(java.util.Locale.ROOT, "voz %.2f em %.1f s", nota, dura));
            if (nota > .55f && dura >= 1.6f && !eco) { float[] p = new float[192]; for (int i = 0; i < 192; i++) p[i] = .97f * perfil[i] + .03f * v[i]; perfil = unitario(p); if (++aprendeu % 20 == 0) guardar(perfil, em); }      // é ela, sem dúvida: a assinatura acompanha o aparelho e o dia, bem devagar
            return nota < limite ? OUTRA : ELA;
        } catch (IOException | OrtException | RuntimeException | LinkageError | OutOfMemoryError e) { Log.w("Rasante", "voz", e); falhou = e.getClass().getSimpleName() + ": " + String.valueOf(e.getMessage()).substring(0, Math.min(120, String.valueOf(e.getMessage()).length())); return estrito || eco ? OUTRA : ELA; }      // sem como conferir, ele continua obedecendo; só o «pode» é que passa a exigir o dedo
    }
}
