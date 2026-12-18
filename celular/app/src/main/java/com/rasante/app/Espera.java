package com.rasante.app;

import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import java.util.concurrent.TimeUnit;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;
import okhttp3.WebSocket;
import okhttp3.WebSocketListener;
import org.json.JSONException;
import org.json.JSONObject;

/** Fechado, mas ouvindo o nome: uma linha quieta com o servidor (um sinal de vida a cada minuto e meio), para o assistente do computador poder chamar. Por ela não passa tela, nem som, nem pedido: só o aviso de que há um. */
final class Espera {
    interface Ouvinte { void acorda(String de, String texto); }
    private static final OkHttpClient REDE = new OkHttpClient.Builder().connectTimeout(8, TimeUnit.SECONDS).pingInterval(100, TimeUnit.SECONDS).readTimeout(0, TimeUnit.SECONDS).build();
    private final Context c; private final Ouvinte o; private final Handler h = new Handler(Looper.getMainLooper()); private WebSocket fio; private boolean ligada; private int tentou;
    private final android.net.ConnectivityManager.NetworkCallback rede = new android.net.ConnectivityManager.NetworkCallback() { private android.net.Network de; @Override public void onAvailable(android.net.Network n) { h.post(() -> { if (ligada && de != null && !de.equals(n)) refazer(); de = n; }); } };      // saiu do Wi-Fi para a rua: a linha velha morre calada
    Espera(Context c, Ouvinte o) { this.c = c; this.o = o; }

    void ligar(boolean sim) { if (sim == ligada) return; ligada = sim; h.removeCallbacksAndMessages(null); tentou = 0; android.net.ConnectivityManager m = c.getSystemService(android.net.ConnectivityManager.class); try { if (sim) m.registerDefaultNetworkCallback(rede); else m.unregisterNetworkCallback(rede); } catch (RuntimeException ignora) { } if (sim) conectar(); else { WebSocket f = fio; fio = null; if (f != null) f.close(1000, null); } }
    private void refazer() { WebSocket f = fio; fio = null; if (f != null) f.cancel(); tentou = 0; conectar(); }
    private void conectar() {
        if (!ligada) return;
        fio = REDE.newWebSocket(new Request.Builder().url(Guarda.servidor(c).replaceFirst("^http", "ws")).header("Authorization", "Bearer " + Guarda.senha(c)).header("X-Modo", "espera").build(), new WebSocketListener() {
            @Override public void onOpen(WebSocket w, Response r) { h.post(() -> tentou = 0); }
            @Override public void onMessage(WebSocket w, String t) { try { JSONObject m = new JSONObject(t); if (m.getString("tipo").equals("acorda")) h.post(() -> { if (ligada && w == fio) o.acorda(m.optString("de"), m.optString("texto")); }); } catch (JSONException e) { Log.w("Rasante", "espera", e); } }
            @Override public void onClosing(WebSocket w, int q, String p) { w.close(1000, null); caiu(w); }
            @Override public void onFailure(WebSocket w, Throwable e, Response r) { caiu(w); }
        });
    }
    private void caiu(WebSocket w) { h.post(() -> { if (ligada && w == fio) h.postDelayed(this::conectar, Math.min(600_000L, 5000L << Math.min(7, tentou++))); }); }
}
