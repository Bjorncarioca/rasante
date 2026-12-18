package com.rasante.figurantes;

import android.app.Activity;
import android.media.*;
import android.os.Bundle;
import android.util.Log;
import java.io.*;

/** Prova de 18/12/2026: toca um vídeo de mentira no alto-falante e grava por dois caminhos, para ver o que o cancelador de eco do aparelho tira. */
public class Ecoa extends Activity {
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b); File d = getExternalFilesDir(null); int seg = getIntent().getIntExtra("seg", 14);
        new Thread(() -> grava(d, "reconhece", MediaRecorder.AudioSource.VOICE_RECOGNITION, seg)).start(); new Thread(() -> grava(d, "conversa", MediaRecorder.AudioSource.VOICE_COMMUNICATION, seg)).start();
        new Thread(() -> { try { Thread.sleep(1500); MediaPlayer p = new MediaPlayer(); p.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MOVIE).build()); p.setDataSource(new File(d, "video.wav").getPath()); p.prepare(); p.start(); Thread.sleep(1500);
            AudioManager m = getSystemService(AudioManager.class); Log.i("Ecoa", "toca? " + m.isMusicActive() + " volume " + m.getStreamVolume(AudioManager.STREAM_MUSIC) + "/" + m.getStreamMaxVolume(AudioManager.STREAM_MUSIC)); for (AudioPlaybackConfiguration c : m.getActivePlaybackConfigurations()) Log.i("Ecoa", "conf " + c.getAudioAttributes()); } catch (Exception e) { Log.e("Ecoa", "toca", e); } }).start();
    }
    private void grava(File d, String nome, int fonte, int seg) {
        int hz = 16000; AudioRecord r = new AudioRecord(fonte, hz, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, hz); android.media.audiofx.AcousticEchoCanceler a = null;
        if (fonte == MediaRecorder.AudioSource.VOICE_COMMUNICATION) { Log.i("Ecoa", "cancelador disponível " + android.media.audiofx.AcousticEchoCanceler.isAvailable()); a = android.media.audiofx.AcousticEchoCanceler.create(r.getAudioSessionId()); if (a != null) { a.setEnabled(true); Log.i("Ecoa", "cancelador ligado " + a.getEnabled()); } }
        r.startRecording(); byte[] q = new byte[640];
        try (OutputStream o = new FileOutputStream(new File(d, nome + ".pcm"))) { for (int i = 0; i < seg * 50; i++) { int n = r.read(q, 0, q.length); if (n > 0) o.write(q, 0, n); } } catch (IOException e) { Log.e("Ecoa", nome, e); }
        r.stop(); r.release(); Log.i("Ecoa", "gravei " + nome); if (nome.equals("conversa")) finish();
    }
}
