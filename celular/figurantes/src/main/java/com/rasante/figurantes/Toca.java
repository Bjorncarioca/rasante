package com.rasante.figurantes;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.util.Log;
import android.view.KeyEvent;

/** O tocador de mentira: recebe o botão de mídia, como o Spotify, e «toca» oito segundos de silêncio (para o Android, é música tocando). */
public class Toca extends BroadcastReceiver {
    static AudioTrack som;

    @Override public void onReceive(Context c, Intent i) {
        KeyEvent k = i.getParcelableExtra(Intent.EXTRA_KEY_EVENT, KeyEvent.class); if (k == null || k.getAction() != KeyEvent.ACTION_DOWN) return;
        Log.i("Figurante", BuildConfig.FLAVOR + "|midia|" + KeyEvent.keyCodeToString(k.getKeyCode()) + "|"); if (som != null || !BuildConfig.FLAVOR.equals("whatsapp")) return;      // o outro sabor recebe e não toca: o caso do tocador que não obedece
        int n = 48000 * 8; som = new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build()).setAudioFormat(new AudioFormat.Builder().setSampleRate(48000).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build()).setTransferMode(AudioTrack.MODE_STATIC).setBufferSizeInBytes(n * 2).build();
        som.write(new short[n], 0, n); som.play();
    }
}
