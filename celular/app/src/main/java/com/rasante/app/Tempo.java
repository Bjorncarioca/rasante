package com.rasante.app;

import android.os.SystemClock;
import java.util.LinkedHashMap;
import java.util.Map;
import org.json.JSONException;
import org.json.JSONObject;

/** Quanto demora do chamado até a ave na tela, etapa por etapa, em milésimos desde que a pessoa se calou (ou tocou). Vai no boletim: só assim se vê o tempo do aparelho de verdade (Castro, 20/12/2026: «demora uns 5 a 6 segundos»). */
final class Tempo {
    private Tempo() {}
    private static final Map<String, Long> T = new LinkedHashMap<>(); private static long zero;
    static synchronized void zera(String de, long quando) { T.clear(); zero = quando; T.put(de, quando); }
    static synchronized void marca(String k) { if (zero != 0) T.putIfAbsent(k, SystemClock.uptimeMillis()); }
    static synchronized JSONObject conta() { JSONObject j = new JSONObject(); try { for (Map.Entry<String, Long> e : T.entrySet()) j.put(e.getKey(), e.getValue() - zero); } catch (JSONException ignora) { } return j; }
}
