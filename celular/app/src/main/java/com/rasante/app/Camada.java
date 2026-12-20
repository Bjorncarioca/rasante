package com.rasante.app;

import android.annotation.SuppressLint;
import android.content.Context;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.util.ArrayList;
import java.util.List;

/** A ave por cima de tudo: o mesmo desenho do computador, numa janela que deixa o toque passar. Só os botões dela recebem o dedo, por janelinhas invisíveis do tamanho deles. */
final class Camada {
    interface Ouvinte { void acao(String a); void toque(long quando); }

    final WebView tela; private volatile int topo; final float denso;
    private WindowManager wm; private WindowManager.LayoutParams lp; private Context c; private final Ouvinte o;
    private final Handler h = new Handler(Looper.getMainLooper()); private final List<View> zonas = new ArrayList<>(); private View vigia; private final List<String> fila = new ArrayList<>();
    private String ultimas = ""; private boolean pronta, fechada, escrevendo; boolean morreu; private long meuToque;

    @SuppressLint({"SetJavaScriptEnabled", "ClickableViewAccessibility"})
    /** Só monta a folha e carrega o desenho, sem mostrar nada: isso leva perto de dois segundos, e fica feito de antemão. Parada não gasta: escondida, o desenho dela dorme (nunca `pauseTimers`: ele para os relógios de TODAS as folhas do aplicativo, e a chegada abria vazia), e com pouca memória o Android pode levá-la (`morreu`). Quem põe na tela é `mostrar`. */
    Camada(Context c, Ouvinte o) {
        this.c = c; this.o = o; denso = c.getResources().getDisplayMetrics().density; WindowManager m = c.getSystemService(WindowManager.class); Rect b = m.getMaximumWindowMetrics().getBounds(); medir(m);
        tela = new WebView(c); tela.setBackgroundColor(0); tela.setRendererPriorityPolicy(WebView.RENDERER_PRIORITY_WAIVED, true);
        tela.setWebViewClient(new android.webkit.WebViewClient() { @Override public boolean onRenderProcessGone(WebView v, android.webkit.RenderProcessGoneDetail d) { morreu = true; return wm == null; } });
        tela.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS); WebSettings s = tela.getSettings(); s.setJavaScriptEnabled(true); s.setAllowFileAccess(true); s.setTextZoom(100);
        tela.addJavascriptInterface(new Object() {
            @JavascriptInterface public void acao(String a) { h.post(() -> { if (a.equals("digitar")) escrever(true); else { if (a.equals("fim-digitar") || a.startsWith("pedido:")) escrever(false); o.acao(a); } }); }
            @JavascriptInterface public float topo() { return topo / denso; }
            @JavascriptInterface public void areas(String a) { h.post(() -> zonear(a)); }
            @JavascriptInterface public void pronta() { Tempo.marca("pronta"); h.post(() -> { if (fechada) return; pronta = true; if (wm == null) tela.onPause(); for (String x : fila) tela.evaluateJavascript(x, null); fila.clear(); }); }
        }, "Android");
        tela.measure(View.MeasureSpec.makeMeasureSpec(b.width(), View.MeasureSpec.EXACTLY), View.MeasureSpec.makeMeasureSpec(b.height(), View.MeasureSpec.EXACTLY)); tela.layout(0, 0, b.width(), b.height()); tela.loadUrl("file:///android_asset/celular.html");
    }

    /** Põe a folha por cima de tudo. `c`: o acesso à tela, o único que pode. */
    @SuppressLint("ClickableViewAccessibility")
    void mostrar(Context c) {
        this.c = c; wm = c.getSystemService(WindowManager.class); Rect b = wm.getMaximumWindowMetrics().getBounds(); medir(wm);
        lp = janela(0, 0, b.width(), b.height(), WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE | WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE); lp.setTitle("Rasante");
        tela.setRendererPriorityPolicy(WebView.RENDERER_PRIORITY_IMPORTANT, false); tela.onResume(); wm.addView(tela, lp); if (pronta) Tempo.marca("pronta"); if (pronta) tela.evaluateJavascript("dispatchEvent(new Event('resize'))", null);
        // a pessoa pôs o dedo na tela: ele para e espera. Toque em botão nosso, ou feito por nós, não conta (quem filtra o nosso gesto é o Piloto)
        vigia = new View(c); vigia.setOnTouchListener((v, e) -> { if (e.getActionMasked() == MotionEvent.ACTION_OUTSIDE) { long t = e.getEventTime(); h.postDelayed(() -> { if (Math.abs(meuToque - t) > 150) o.toque(t); }, 60); } return false; });
        wm.addView(vigia, janela(0, 0, 1, 1, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL | WindowManager.LayoutParams.FLAG_WATCH_OUTSIDE_TOUCH));
    }

    private WindowManager.LayoutParams janela(int x, int y, int l, int a, int f) {
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(l, a, x, y, WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY, f | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS | WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED, PixelFormat.TRANSLUCENT);
        p.gravity = Gravity.TOP | Gravity.LEFT; p.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS; p.setFitInsetsTypes(0); return p;
    }

    private void medir(WindowManager wm) { topo = wm.getMaximumWindowMetrics().getWindowInsets().getInsetsIgnoringVisibility(WindowInsets.Type.statusBars() | WindowInsets.Type.displayCutout()).top; }
    /** Ela virou o celular: a folha toma o tamanho novo. */
    void virou() { if (fechada || wm == null) return; medir(wm); Rect b = wm.getMaximumWindowMetrics().getBounds(); lp.width = b.width(); lp.height = b.height(); wm.updateViewLayout(tela, lp); ultimas = ""; }

    /** Manda um recado para o desenho. Pontos em pixels da tela viram pontos da folha da camada. */
    void diz(JSONObject m) {
        try {
            m = new JSONObject(m.toString());
            for (String k : new String[]{"x", "y", "l", "a"}) if (m.has(k)) m.put(k, m.getDouble(k) / denso);
                    } catch (JSONException e) { return; }
        if ("estado".equals(m.optString("tipo"))) { boolean faz = "pensando agindo perguntando pausado".contains(m.optString("estado", "-")); h.post(() -> { h.removeCallbacks(apagar); acender(true); if (!faz) h.postDelayed(apagar, 120_000); }); }
        String js = "receba(" + m + ")"; h.post(() -> { if (fechada) return; if (pronta) tela.evaluateJavascript(js, null); else fila.add(js); });
    }

    private boolean acesa; private final Runnable apagar = () -> acender(false);
    /** Enquanto ele trabalha ou espera uma resposta, a tela não apaga sozinha (uso real, 17/12/2026: apagava no meio da tarefa). Parado, em dois minutos ela volta a obedecer ao tempo que a pessoa escolheu no celular. */
    private void acender(boolean sim) { if (fechada || wm == null || sim == acesa) return; acesa = sim; int f = WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON; lp.flags = sim ? lp.flags | f : lp.flags & ~f; wm.updateViewLayout(tela, lp); }

    /** A caixa de digitar precisa do teclado: enquanto ela está aberta, a camada recebe o foco. */
    private void escrever(boolean sim) {
        if (fechada || sim == escrevendo) return;
        escrevendo = sim; int f = WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE; lp.flags = sim ? lp.flags & ~f : lp.flags | f; wm.updateViewLayout(tela, lp);
        if (sim) { tela.requestFocus(); h.postDelayed(() -> { tela.evaluateJavascript("document.querySelector('form input').focus()", null); c.getSystemService(android.view.inputmethod.InputMethodManager.class).showSoftInput(tela, 0); }, 120); }
    }
    boolean escrevendo() { return escrevendo; }

    /** Algum botão ou cartão nosso está no caminho deste gesto? */
    private boolean cobre(float x0, float y0, float x1, float y1) { for (View v : zonas) { int[] p = (int[]) v.getTag(); if (Math.max(x0, x1) >= p[0] && Math.min(x0, x1) <= p[0] + v.getWidth() && Math.max(y0, y1) >= p[1] && Math.min(y0, y1) <= p[1] + v.getHeight()) return true; } return false; }
    /** O nosso dedo vai passar por ali: os nossos botões deixam o toque seguir para o aplicativo de baixo, só enquanto isso (16/12/2026: o cartão aberto engolia o toque). Devolve se precisou. Fora da linha principal. */
    boolean abrirCaminho(float x0, float y0, float x1, float y1) throws InterruptedException {
        boolean[] foi = {false}; java.util.concurrent.CountDownLatch f = new java.util.concurrent.CountDownLatch(1);
        h.post(() -> { try { if (!fechada && cobre(x0, y0, x1, y1)) { foi[0] = passando = true; for (View v : zonas) { WindowManager.LayoutParams p = (WindowManager.LayoutParams) v.getLayoutParams(); p.flags |= WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE; wm.updateViewLayout(v, p); } } } finally { f.countDown(); } });
        f.await(500, java.util.concurrent.TimeUnit.MILLISECONDS); if (foi[0]) Thread.sleep(60); return foi[0];
    }
    void fecharCaminho() { h.post(() -> { passando = false; if (fechada) return; for (View v : zonas) { WindowManager.LayoutParams p = (WindowManager.LayoutParams) v.getLayoutParams(); p.flags &= ~WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE; wm.updateViewLayout(v, p); } }); }
    private boolean passando;

    @SuppressLint("ClickableViewAccessibility")
    private void zonear(String a) {
        if (fechada || wm == null || passando || a.equals(ultimas)) return;
        ultimas = a;
        try {
            JSONArray l = new JSONArray(a); int folga = Math.round(8 * denso);
            while (zonas.size() > l.length()) wm.removeView(zonas.remove(zonas.size() - 1));
            for (int i = 0; i < l.length(); i++) {
                JSONArray q = l.getJSONArray(i); int x = Math.round((float) q.getDouble(0) * denso) - folga, y = Math.round((float) q.getDouble(1) * denso) - folga, w = Math.round((float) q.getDouble(2) * denso) + 2 * folga, t = Math.round((float) q.getDouble(3) * denso) + 2 * folga;
                WindowManager.LayoutParams p = janela(x, y, w, t, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL);
                if (i < zonas.size()) { zonas.get(i).setTag(new int[]{x, y}); wm.updateViewLayout(zonas.get(i), p); continue; }
                View v = new View(c); v.setTag(new int[]{x, y}); v.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
                v.setOnTouchListener((z, e) -> {      // o dedo é entregue à folha, no lugar certo: rolar o cartão e tocar no botão funcionam como se a janela fosse dela
                    meuToque = e.getEventTime(); int[] de = (int[]) z.getTag(); MotionEvent m = MotionEvent.obtain(e); m.offsetLocation(de[0], de[1]); tela.dispatchTouchEvent(m); m.recycle(); return true;
                });
                wm.addView(v, p); zonas.add(v);
            }
        } catch (JSONException e) { ultimas = ""; }
    }

    void fechar() {
        if (fechada) return;
        fechada = true; if (wm != null) { for (View v : zonas) wm.removeView(v); zonas.clear(); wm.removeView(vigia); wm.removeView(tela); } tela.destroy();
    }
}
