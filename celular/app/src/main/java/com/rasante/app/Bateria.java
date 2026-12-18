package com.rasante.app;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.BatteryManager;
import android.os.PowerManager;
import android.os.SystemClock;
import org.json.JSONException;
import org.json.JSONObject;

/** Quanto a escuta do nome custa de verdade, neste aparelho: com a tela apagada e fora da tomada, soma horas e carga gasta, ouvindo e sem ouvir. A diferença é o preço. */
final class Bateria {
    private final Context c; private long de = -1; private int carga; private boolean apagada;
    Bateria(Context c) { this.c = c; }
    private int carga() { return c.getSystemService(BatteryManager.class).getIntProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER); }      // microampères-hora que restam

    /** Chamado a cada mudança (tela, tomada, começou ou parou de ouvir); `ouvindo`: como estava até agora. */
    void marcar(boolean ouvindo) {
        long t = SystemClock.elapsedRealtime(); int q = carga(); boolean vale = apagada && de >= 0 && t - de >= 5 * 60_000 && q > 0 && carga > q;
        if (vale) { SharedPreferences p = Guarda.p(c); String k = ouvindo ? "ouvindo" : "calado"; p.edit().putFloat("bat_h_" + k, p.getFloat("bat_h_" + k, 0) + (t - de) / 3_600_000f).putFloat("bat_u_" + k, p.getFloat("bat_u_" + k, 0) + (carga - q)).apply(); }
        de = t; carga = q; apagada = !c.getSystemService(PowerManager.class).isInteractive() && !c.getSystemService(BatteryManager.class).isCharging();
    }
    private static float porHora(Context c, String k) { SharedPreferences p = Guarda.p(c); float h = p.getFloat("bat_h_" + k, 0); return h < .5f ? -1 : p.getFloat("bat_u_" + k, 0) / h; }
    private static float cheia(Context c) { BatteryManager b = c.getSystemService(BatteryManager.class); int s = b.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY), q = b.getIntProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER); return s > 5 && q > 0 ? q * 100f / s : 4_700_000f; }
    /** Para ela ler. */
    static String diz(Context c) {
        float o = porHora(c, "ouvindo"), s = porHora(c, "calado"), k = 100 / cheia(c); if (o < 0) return "Ainda medindo quanto isso gasta neste celular.";
        return String.format(new java.util.Locale("pt", "BR"), s < 0 ? "Medido aqui, com a tela apagada: %.1f%% da bateria por hora enquanto ouve." : "Medido aqui, com a tela apagada: %.1f%% da bateria por hora ouvindo, %.1f%% sem ouvir.", o * k, s * k);
    }
    static JSONObject conta(Context c) throws JSONException { SharedPreferences p = Guarda.p(c); JSONObject j = new JSONObject(); for (String k : new String[]{"ouvindo", "calado"}) j.put(k + "_h", Math.round(p.getFloat("bat_h_" + k, 0) * 100) / 100.0).put(k + "_uah", Math.round(p.getFloat("bat_u_" + k, 0))); return j.put("cheia_uah", Math.round(cheia(c))); }
}
