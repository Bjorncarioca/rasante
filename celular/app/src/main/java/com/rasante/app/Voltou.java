package com.rasante.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** O celular reiniciou, a versão nova entrou, ou o Android encerrou o Rasante para economizar: o Android não deixa ligar o microfone sem um toque dela. Um aviso, e um toque nele resolve. */
public class Voltou extends BroadcastReceiver {
    @Override public void onReceive(Context c, Intent i) {
        avisar(c);
    }
    static void avisar(Context c) {
        if (!Guarda.jeito(c, "chamar") || !Guarda.pareado(c) || !Guarda.ouve(c) || Sessao.viva) return;
        NotificationManager n = c.getSystemService(NotificationManager.class); n.createNotificationChannel(new NotificationChannel("voltou", "Voltar a ouvir o nome", NotificationManager.IMPORTANCE_DEFAULT));
        n.notify(2, new Notification.Builder(c, "voltou").setSmallIcon(R.drawable.ave).setContentTitle("Toque para eu voltar a ouvir").setContentText("Depois é só dizer «Rasante, ativar»").setAutoCancel(true).setContentIntent(PendingIntent.getActivity(c, 4, new Intent(c, Abrir.class).putExtra("vigiar", true).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT)).build());
    }
}
