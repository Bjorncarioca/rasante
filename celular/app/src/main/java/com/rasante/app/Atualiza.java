package com.rasante.app;

import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.net.ConnectivityManager;
import android.util.Log;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;

/** Versão nova: vem do servidor a que este aparelho já obedece, e o Android só a aceita com a mesma assinatura desta. */
public class Atualiza extends BroadcastReceiver {
    interface Fim { void foi(String porque); }

    static void saber(Context c, int codigo, String versao) { Guarda.p(c).edit().putInt("nova", codigo).putString("nova_nome", versao).apply(); }
    static boolean ha(Context c) { return Guarda.p(c).getInt("nova", 0) > BuildConfig.VERSION_CODE; }
    static String qual(Context c) { return Guarda.p(c).getString("nova_nome", ""); }
    static boolean pode(Context c) { return c.getPackageManager().canRequestPackageInstalls(); }
    /** Sozinho, só pelo Wi-Fi: o aplicativo tem uns 40 MB. */
    static boolean semCusto(Context c) { ConnectivityManager m = c.getSystemService(ConnectivityManager.class); return m.getActiveNetwork() != null && !m.isActiveNetworkMetered(); }

    static void baixar(Context c, Fim f) {
        new Thread(() -> {
            PackageInstaller p = c.getPackageManager().getPackageInstaller(); int id = -1; String nao = null;
            try (Response r = new OkHttpClient().newCall(new Request.Builder().url(Guarda.servidor(c) + "?app").header("Authorization", "Bearer " + Guarda.senha(c)).build()).execute()) {
                if (!r.isSuccessful() || r.body() == null) throw new IOException("o servidor respondeu " + r.code());
                PackageInstaller.SessionParams q = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL); q.setAppPackageName(c.getPackageName()); q.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED); id = p.createSession(q);
                try (PackageInstaller.Session s = p.openSession(id)) {
                    try (InputStream i = r.body().byteStream(); OutputStream o = s.openWrite("rasante", 0, r.body().contentLength())) { byte[] b = new byte[1 << 16]; int n; while ((n = i.read(b)) > 0) o.write(b, 0, n); s.fsync(o); }
                    if (Sessao.aberta) throw new IOException("ele foi chamado no meio");      // instalar fecharia o Rasante na mão dela
                    s.commit(PendingIntent.getBroadcast(c, 3, new Intent(c, Atualiza.class), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_MUTABLE).getIntentSender());
                }
            } catch (IOException | RuntimeException e) { Log.w("Rasante", "atualizar", e); nao = e.getMessage() == null ? "não deu" : e.getMessage(); if (id >= 0) try { p.abandonSession(id); } catch (RuntimeException ignora) { } }
            f.foi(nao);
        }, "atualizar").start();
    }

    @Override public void onReceive(Context c, Intent i) {
        int q = i.getIntExtra(PackageInstaller.EXTRA_STATUS, -99); Log.i("Rasante", "instalar: " + q + " " + i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE));
        if (q == PackageInstaller.STATUS_PENDING_USER_ACTION) { Intent e = i.getParcelableExtra(Intent.EXTRA_INTENT, Intent.class); if (e != null) c.startActivity(e.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }
    }
}
