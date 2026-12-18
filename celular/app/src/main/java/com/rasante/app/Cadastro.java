package com.rasante.app;

import android.annotation.SuppressLint;
import android.content.Context;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import java.util.ArrayList;
import java.util.List;

/** Três frases e ele passa a conhecer a voz. Só é preciso se o servidor ainda não a conhecer, ou se ela quiser refazer. */
final class Cadastro {
    interface Conta { void passo(int qual, String texto); }
    static final String[] FRASES = {"Rasante, abre o WhatsApp e me mostra as mensagens novas.", "Rola o feed do Instagram e me conta o que tem de novidade.", "Responde esse e-mail e depois volta para a tela inicial."};

    /** `conta(0..2, frase)`: leia esta; `conta(3, vazio)`: pronto; `conta(-1, porque)`: não deu. */
    @SuppressLint("MissingPermission")
    static void gravar(Context c, Conta o) {
        Handler h = new Handler(Looper.getMainLooper());
        new Thread(() -> {
            AudioRecord m = null; String nao = null;
            try {
                int hz = Som.HZ, passo = hz / 50; m = new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, hz, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, Math.max(hz, 2 * AudioRecord.getMinBufferSize(hz, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)));
                if (m.getState() != AudioRecord.STATE_INITIALIZED) throw new IllegalStateException("o microfone está ocupado"); m.startRecording(); Ouvido.NOSSAS.add(m.getAudioSessionId()); Chao chao = new Chao(50); List<short[]> frases = new ArrayList<>();
                for (int i = 0; i < FRASES.length && nao == null; i++) {
                    final int k = i; h.post(() -> o.passo(k, FRASES[k])); short[] tudo = new short[12 * hz], q = new short[passo]; int n = 0, altos = 0, quieto = 0, espera = 0;
                    while (true) {
                        int l = m.read(q, 0, passo); if (l <= 0) throw new IllegalStateException("o microfone parou"); double s = 0; for (int j = 0; j < l; j++) s += (double) q[j] * q[j]; double v = Math.sqrt(s / l); chao.ouvir(v); boolean alto = v > chao.limite();
                        altos += alto ? 1 : 0; quieto = alto ? 0 : quieto + 1; if (altos > 0 && n + l <= tudo.length) { System.arraycopy(q, 0, tudo, n, l); n += l; }
                        if (altos > 60 && quieto > 45 || n + l > tudo.length) break; if (altos <= 60 && quieto > 75) { altos = 0; n = 0; } if (++espera > 1000) { nao = "Não ouvi a frase. Tente de novo, perto do celular."; break; }
                    }
                    frases.add(java.util.Arrays.copyOf(tudo, n));
                }
                if (nao == null) nao = new Voz(c).cadastrar(frases);
            } catch (Exception e) { Log.w("Rasante", "cadastro", e); nao = "Não consegui gravar: " + e.getMessage(); }
            finally { if (m != null) { try { m.stop(); } catch (RuntimeException ignora) { } m.release(); } }
            final String r = nao; h.post(() -> o.passo(r == null ? 3 : -1, r == null ? "" : r));
        }, "cadastro").start();
    }
}
