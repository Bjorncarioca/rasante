package com.rasante.app;

import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.GestureDescription;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Path;
import android.graphics.Rect;
import android.graphics.RectF;
import android.hardware.HardwareBuffer;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityNodeInfo.AccessibilityAction;
import android.view.accessibility.AccessibilityWindowInfo;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

/** Os olhos e os dedos: lê o que está na tela, fotografa sem a nossa camada e toca. Só existe com o Rasante aberto. */
public class Piloto extends AccessibilityService {
    static volatile Piloto eu;
    static volatile Runnable aoMudar;

    final AtomicInteger mudancas = new AtomicInteger(); volatile long ultimaMudanca; private volatile long gestoDe, gestoAte, tocado, tudoAte; private volatile boolean sombra; private volatile long lerAte; volatile long levou; private final AtomicInteger focos = new AtomicInteger(); private volatile int focosAntes; private final Handler h = new Handler(Looper.getMainLooper()); private final Executor fotos = Executors.newFixedThreadPool(3);

    @Override protected void onServiceConnected() { eu = this; Sessao s = Sessao.eu; if (s != null) s.aoLigar(); else if (Guarda.ligaSozinho(this)) h.postDelayed(larga, 4000); }
    static volatile long adiado;      // o nome começou a ser dito de novo agora: desligar neste instante fecharia o Rasante na cara de quem o chama
    private final Runnable larga = new Runnable() { @Override public void run() { if (Sessao.eu != null) return; long falta = adiado + 4000 - SystemClock.uptimeMillis(); if (falta > 0) h.postDelayed(this, falta); else Guarda.acesso(Piloto.this, false); } };
    @Override public boolean onUnbind(Intent i) { eu = null; Sessao s = Sessao.eu; if (s != null) s.aoDesligar(); return false; }
    @Override public void onInterrupt() {}
    @Override public android.accessibilityservice.InputMethod onCreateInputMethod() { return new android.accessibilityservice.InputMethod(this) { @Override public void onStartInput(android.view.inputmethod.EditorInfo e, boolean r) { super.onStartInput(e, r); ligadoEm = SystemClock.uptimeMillis(); ligacaoVelha = false; } }; }
    private volatile long ligadoEm; private volatile boolean ligacaoVelha;                 // quando o campo de agora começou a receber texto; a ligação ainda é a do campo anterior
    /** A ligação com o campo em foco, a mesma que um teclado tem. Nula: nenhum campo está recebendo texto. */
    private android.accessibilityservice.InputMethod.AccessibilityInputConnection teclado() { android.accessibilityservice.InputMethod m = getInputMethod(); return m != null && m.getCurrentInputStarted() ? m.getCurrentInputConnection() : null; }

    /** O que está escrito no campo, de verdade. Há aplicativo (o WhatsApp) que conta a dica em cinza («Mensagem») como se fosse texto: em 16/12/2026 o «Oi» saiu «MensagemOi». */
    private String escrito(AccessibilityNodeInfo c) {
        if (c.isPassword()) return "";
        if (c.isFocused() && !ligacaoVelha) try { android.accessibilityservice.InputMethod.AccessibilityInputConnection t = teclado(); android.view.inputmethod.SurroundingText s = t == null ? null : t.getSurroundingText(4000, 4000, 0); if (s != null && (s.getText().length() > 0 || c.isShowingHintText() || c.getTextSelectionStart() <= 0)) return s.getText().toString(); }      // ligação vazia e cursor lá na frente: a janela acabou de voltar, e quem sabe o texto é o campo
         catch (RuntimeException ignora) { }
        String t = c.getText() == null || c.isShowingHintText() ? "" : c.getText().toString(); return c.getHintText() != null && t.contentEquals(c.getHintText()) ? "" : t;
    }
    @Override public void onAccessibilityEvent(AccessibilityEvent e) {
        String p = e.getPackageName() == null ? "" : e.getPackageName().toString(); int q = e.getEventType(); if (p.equals(getPackageName()) || q == AccessibilityEvent.TYPE_VIEW_CLICKED) return;
        if (p.equals("com.android.systemui") && q == AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED && !sombra) return;                 // o relógio e o ícone da bateria mudam sozinhos: não é a tela da pessoa
        if (q == AccessibilityEvent.TYPE_VIEW_FOCUSED) focos.incrementAndGet();
        mudancas.incrementAndGet(); ultimaMudanca = SystemClock.uptimeMillis(); Runnable r = aoMudar; if (r != null) r.run();
    }

    // ── olhos ──
    private boolean nossa(AccessibilityWindowInfo w) { return w.getType() == AccessibilityWindowInfo.TYPE_ACCESSIBILITY_OVERLAY; }

    /** As janelas que a pessoa vê, da de trás para a da frente, sem a nossa. */
    private List<AccessibilityWindowInfo> janelas() {
        List<AccessibilityWindowInfo> l = new ArrayList<>(); for (AccessibilityWindowInfo w : getWindows()) if (!nossa(w)) l.add(w);
        l.sort((a, b) -> a.getLayer() - b.getLayer()); return l;
    }

    private static final int DE_UMA_VEZ = AccessibilityNodeInfo.FLAG_PREFETCH_DESCENDANTS_HYBRID;      // traz os filhos junto: sem isto é uma viagem por elemento, e um feed leva segundos

    /** A janela em que a pessoa está: a ativa, mesmo que seja a aba de notificações; sem ativa, o aplicativo da frente. O teclado nunca. */
    private AccessibilityWindowInfo daFrente() {
        AccessibilityWindowInfo boa = null;
        for (AccessibilityWindowInfo w : janelas()) { int t = w.getType(); if (w.isActive() && t != AccessibilityWindowInfo.TYPE_INPUT_METHOD) return w; if (t == AccessibilityWindowInfo.TYPE_APPLICATION && (boa == null || w.isFocused() || !boa.isFocused())) boa = w; }
        return boa;
    }
    AccessibilityNodeInfo raiz() { AccessibilityWindowInfo w = daFrente(); AccessibilityNodeInfo r = w == null ? null : w.getRoot(DE_UMA_VEZ); return r != null ? r : getRootInActiveWindow(); }

    private Rect tela() { return getSystemService(WindowManager.class).getMaximumWindowMetrics().getBounds(); }

    private static String limpa(CharSequence t) { return t == null ? "" : t.toString().replaceAll("[\\u200B-\\u200F\\u202A-\\u202E\\u2060\\uFFFC]", "").replaceAll("\\s+", " ").trim(); }

    private static String nome(AccessibilityNodeInfo n) {
        if (n.isPassword()) return limpa(n.getHintText());                             // com «falar senhas» ligado, o texto seria a própria senha
        String t = n.isShowingHintText() ? "" : limpa(n.getText()); if (t.isEmpty()) t = limpa(n.getContentDescription()); if (t.isEmpty() && n.isEditable()) t = limpa(n.getHintText()); return t;
    }

    /** O nome de um botão que só tem nome nos filhos (uma linha da lista, um cartão). */
    private static int junta(AccessibilityNodeInfo n, StringBuilder s, int fundo) {
        int q = 0;
        for (int i = 0; i < n.getChildCount() && s.length() < 90 && fundo < 6; i++) {
            AccessibilityNodeInfo f = n.getChild(i, DE_UMA_VEZ); if (f == null || !f.isVisibleToUser()) continue;
            String t = nome(f); if (!t.isEmpty()) { if (s.length() > 0) s.append(' '); s.append(t); q++; } else q += junta(f, s, fundo + 1);
        }
        return q;
    }

    private void ler(AccessibilityNodeInfo n, boolean clica, JSONArray saida, int fundo, Rect teclado) throws JSONException {
        if (n == null || saida.length() > 500 || fundo > 60 || SystemClock.uptimeMillis() > lerAte) return;
        if (n.isVisibleToUser()) {
            Rect b = new Rect(); n.getBoundsInScreen(b); boolean c = n.isClickable() || n.isLongClickable() || n.isCheckable(), e = n.isEditable(); String t = nome(n);
            int partes = 0; if (t.isEmpty() && c) { StringBuilder s = new StringBuilder(); partes = junta(n, s, 0); t = s.toString(); }
            if (b.width() > 1 && b.height() > 1 && !teclado.contains(b.centerX(), b.centerY()) && (!t.isEmpty() || c || e)) {
                JSONObject o = new JSONObject().put("t", t.length() > 600 ? t.substring(0, 600) : t).put("b", new JSONArray().put(b.left).put(b.top).put(b.width()).put(b.height()));
                if (partes > 1) o.put("j", partes); if (c) o.put("c", 1); else if (clica) o.put("d", 1);                 // c: clica; d: está dentro de algo que clica
                if (e) { o.put("e", 1); if (n.isPassword()) o.put("s", 1); if (n.isFocused()) o.put("f", 1); o.put("v", n.isFocused() ? limpa(escrito(n)) : n.isPassword() || n.isShowingHintText() || n.getText() != null && n.getHintText() != null && n.getText().toString().contentEquals(n.getHintText()) ? "" : limpa(n.getText())); o.put("h", limpa(n.getHintText())); }
                if (n.isChecked()) o.put("k", 1); if (n.isSelected()) o.put("m", 1); if (n.isScrollable()) o.put("r", 1); if (!n.isEnabled()) o.put("x", 1);
                String id = n.getViewIdResourceName(); if (id != null) o.put("i", id); o.put("u", n.hashCode()); saida.put(o);
            }
            clica |= c;
        }
        for (int i = 0; i < n.getChildCount(); i++) ler(n.getChild(i, DE_UMA_VEZ), clica, saida, fundo + 1, teclado);
    }

    /** O que há na tela da frente, em palavras e retângulos. */
    synchronized JSONObject arvore() throws JSONException {
        long t0 = SystemClock.uptimeMillis(); lerAte = t0 + 1600;                     // feed que não para de mudar: o que se leu em um segundo e meio basta
        int n = mudancas.get(); AccessibilityNodeInfo r = raiz(); JSONArray nos = new JSONArray(); Rect ime = new Rect(); for (AccessibilityWindowInfo w : janelas()) if (w.getType() == AccessibilityWindowInfo.TYPE_INPUT_METHOD) w.getBoundsInScreen(ime); ler(r, false, nos, 0, ime); String pacote = r == null || r.getPackageName() == null ? "" : r.getPackageName().toString(), titulo = ""; sombra = pacote.equals("com.android.systemui");
        for (AccessibilityWindowInfo w : janelas()) if (r != null && w.getId() == r.getWindowId() && w.getTitle() != null) titulo = limpa(w.getTitle());
        Rect b = tela(); JSONObject o = new JSONObject().put("tela", new JSONArray().put(b.width()).put(b.height())); if (!ime.isEmpty()) o.put("ime", new JSONArray().put(ime.left).put(ime.top).put(ime.width()).put(ime.height()));
        levou = SystemClock.uptimeMillis() - t0; return o.put("ms", levou).put("tipo", "arvore").put("n", n).put("pacote", pacote).put("titulo", titulo).put("nos", nos);
    }

    /** A foto da tela como a pessoa a vê, sem a ave: janela por janela, montadas na ordem. `largura`: quantos pontos tem o lado menor. Nulo: o aplicativo da frente não deixa fotografar; vazia: a tela estava trocando. */
    byte[] foto(int largura, int nitidez) throws InterruptedException { byte[] f = new byte[0]; for (int i = 0; i < 4 && f != null && f.length == 0; i++) { if (i > 0) Thread.sleep(160); f = fotografa(largura, nitidez); } return f; }

    private byte[] fotografa(int largura, int nitidez) throws InterruptedException {
        Rect t = getSystemService(WindowManager.class).getMaximumWindowMetrics().getBounds(); float k = largura / (float) Math.min(t.width(), t.height()); Bitmap f = Bitmap.createBitmap(Math.round(t.width() * k), Math.round(t.height() * k), Bitmap.Config.ARGB_8888); Canvas c = new Canvas(f); c.drawColor(Color.rgb(24, 24, 28));
        List<AccessibilityWindowInfo> l = new ArrayList<>(); for (AccessibilityWindowInfo w : janelas()) { Rect q = new Rect(); w.getBoundsInScreen(q); if (w.getType() != AccessibilityWindowInfo.TYPE_SYSTEM || w.isActive() || w.isFocused() || q.height() > t.height() * .4f) l.add(w); }      // a barra do relógio e a de baixo não interessam, e às vezes levam segundos
        Bitmap[] b = new Bitmap[l.size()]; int[] erro = new int[l.size()]; CountDownLatch falta = new CountDownLatch(l.size()); int q0 = 0; for (AccessibilityWindowInfo w : l) if (w.getType() != AccessibilityWindowInfo.TYPE_INPUT_METHOD) q0++; CountDownLatch principal = new CountDownLatch(q0);
        for (int i = 0; i < l.size(); i++) { final int j = i; final boolean ime = l.get(i).getType() == AccessibilityWindowInfo.TYPE_INPUT_METHOD; janela(l.get(i).getId(), 0, (x, e) -> { b[j] = x; erro[j] = e; falta.countDown(); if (!ime) principal.countDown(); }); }
        /* o que interessa é o aplicativo; o teclado entra se já estiver pronto */ principal.await(2500, TimeUnit.MILLISECONDS); falta.await(120, TimeUnit.MILLISECONDS); boolean viu = false;
        for (int i = 0; i < l.size(); i++) {
            AccessibilityWindowInfo w = l.get(i); if (b[i] == null) { if (w.isActive() && erro[i] == ERROR_TAKE_SCREENSHOT_SECURE_WINDOW) return null; continue; }
            Rect r = new Rect(); w.getBoundsInScreen(r); c.drawBitmap(b[i], null, new RectF(r.left * k, r.top * k, r.right * k, r.bottom * k), null); b[i].recycle(); viu |= w.getType() != AccessibilityWindowInfo.TYPE_INPUT_METHOD;
        }
        if (!viu) { f.recycle(); android.util.Log.i("Rasante", "foto sem janela: " + java.util.Arrays.toString(erro)); return new byte[0]; }
        ByteArrayOutputStream o = new ByteArrayOutputStream(200_000); f.compress(Bitmap.CompressFormat.JPEG, nitidez, o); f.recycle(); return o.toByteArray();
    }

    private interface Pronta { void foi(Bitmap b, int erro); }

    private void janela(int id, int vez, Pronta p) {
        takeScreenshotOfWindow(id, fotos, new TakeScreenshotCallback() {
            @Override public void onSuccess(ScreenshotResult r) { try (HardwareBuffer hb = r.getHardwareBuffer()) { Bitmap b = Bitmap.wrapHardwareBuffer(hb, r.getColorSpace()); p.foi(b == null ? null : b.copy(Bitmap.Config.ARGB_8888, false), 0); } catch (RuntimeException e) { p.foi(null, -1); } }
            @Override public void onFailure(int e) { if (e == ERROR_TAKE_SCREENSHOT_INTERVAL_TIME_SHORT && vez < 4) h.postDelayed(() -> janela(id, vez + 1, p), 110); else p.foi(null, e); }      // o Android só deixa uma foto por janela a cada terço de segundo
        });
    }

    /** Espera a tela mudar depois de `desde` (até `mudar` ms) e depois parar de se mexer (até `parar` ms). */
    void assentar(int desde, long mudar, long parar) throws InterruptedException {
        long t0 = SystemClock.uptimeMillis(); while (mudancas.get() <= desde && SystemClock.uptimeMillis() - t0 < mudar) Thread.sleep(12);
        while (SystemClock.uptimeMillis() - ultimaMudanca < 140 && SystemClock.uptimeMillis() - t0 < mudar + parar) Thread.sleep(12);
    }

    // ── dedos ──
    private boolean gesto(GestureDescription g, long ms) throws InterruptedException {
        boolean[] ok = {false}; CountDownLatch f = new CountDownLatch(1); gestoDe = SystemClock.uptimeMillis(); gestoAte = gestoDe + ms + 2000;
        if (!dispatchGesture(g, new GestureResultCallback() { @Override public void onCompleted(GestureDescription d) { ok[0] = true; f.countDown(); } @Override public void onCancelled(GestureDescription d) { f.countDown(); } }, null)) return false;
        f.await(ms + 1500, TimeUnit.MILLISECONDS); gestoAte = SystemClock.uptimeMillis() + 40; return ok[0];
    }
    /** O toque desse instante fomos nós que demos? Pela hora em que o dedo encostou, não pela hora em que o aviso chegou. */
    boolean foiNosso(long quando) { return quando >= gestoDe - 10 && quando <= gestoAte; }
    private static GestureDescription traco(float x0, float y0, float x1, float y1, long ms) { Path p = new Path(); p.moveTo(x0, y0); if (x0 != x1 || y0 != y1) p.lineTo(x1, y1); return new GestureDescription.Builder().addStroke(new GestureDescription.StrokeDescription(p, 0, ms)).build(); }

    boolean tocar(float x, float y, boolean segura) throws InterruptedException { long ms = segura ? 650 : 50; focosAntes = focos.get(); tocado = SystemClock.uptimeMillis(); tudoAte = 0; return gesto(traco(x, y, x, y, ms), ms); }

    boolean arrastar(float x, float y, float x2, float y2) throws InterruptedException { return gesto(traco(x, y, x2, y2, 320), 320); }

    /** Positivo desce a página (o dedo sobe). Cada linha é um pedaço de 1/14 da tela. */
    boolean rolar(float x, float y, int linhas) throws InterruptedException {
        Rect t = getSystemService(WindowManager.class).getMaximumWindowMetrics().getBounds(); float passo = t.height() / 14f, falta = Math.min(60, Math.abs(linhas)) * passo, max = t.height() * .5f; boolean ok = true;
        x = Math.max(t.width() * .12f, Math.min(t.width() * .88f, x)); int sinal = linhas > 0 ? 1 : -1;
        while (falta > 20 && ok) { float d = Math.min(max, falta), meio = t.height() * .5f; ok = gesto(traco(x, meio + sinal * d / 2, x, meio - sinal * d / 2, 260), 260); falta -= d; if (falta > 20) Thread.sleep(60); }
        return ok;
    }

    private AccessibilityNodeInfo campo() {
        AccessibilityNodeInfo r = raiz(), f = r == null ? null : r.findFocus(AccessibilityNodeInfo.FOCUS_INPUT); if (f == null) f = findFocus(AccessibilityNodeInfo.FOCUS_INPUT); return f != null && f.isEditable() ? f : null;
    }

    /** Escreve no campo em foco, no lugar do cursor. Devolve vazio, ou por que não deu. */
    String digitar(String texto) throws InterruptedException {
        while (focos.get() == focosAntes && SystemClock.uptimeMillis() - tocado < 450) Thread.sleep(15);                  // acabou de tocar num campo: o foco ainda pode estar no anterior
        AccessibilityNodeInfo c = null; for (int i = 0; i < 12 && (c = campo()) == null; i++) Thread.sleep(50);
        if (c == null) return "não há campo de texto em foco: toque nele primeiro"; if (c.isPassword()) return "é um campo de senha";
        // o campo mudou agora há pouco: o aviso do aplicativo chega antes de o teclado trocar de campo, e o texto iria para o anterior. Espera a ligação nova; não veio, escreve direto no campo
        boolean trocou = focos.get() != focosAntes && SystemClock.uptimeMillis() - tocado < 8000; android.accessibilityservice.InputMethod.AccessibilityInputConnection k2 = null; for (int i = 0; i < 16; i++) { k2 = teclado(); if (k2 != null && (!trocou || ligadoEm >= tocado)) break; k2 = null; Thread.sleep(40); }
        ligacaoVelha = k2 == null && trocou; boolean tudo = SystemClock.uptimeMillis() < tudoAte;
        if (k2 != null) {                                                              // como um teclado: entra onde está o cursor, por cima do que estiver marcado, e o aplicativo percebe que alguém digitou
            String antes = escrito(c); if (tudo) { k2.performContextMenuAction(android.R.id.selectAll); k2.setSelection(0, antes.length()); } k2.commitText(texto, 1, null); String depois = antes; long fim = SystemClock.uptimeMillis() + 1200;
            while (depois.equals(antes) && SystemClock.uptimeMillis() < fim) { Thread.sleep(30); depois = escrito(c); }
            boolean sobrou = tudo && !antes.isEmpty() && depois.length() > texto.length() && depois.contains(antes) && depois.contains(texto);      // o aplicativo não deixou marcar tudo: o novo foi somado ao velho
            if (!sobrou && (!depois.equals(antes) || texto.isEmpty() || tudo && antes.equals(texto))) { tudoAte = 0; return ""; }
        }
        String tem = escrito(c); int a = c.getTextSelectionStart(), b = c.getTextSelectionEnd(); if (tem.isEmpty() || a < 0 || b < 0 || a > tem.length() || b > tem.length()) a = b = tem.length(); if (a > b) { int z = a; a = b; b = z; } if (SystemClock.uptimeMillis() < tudoAte) { a = 0; b = tem.length(); } tudoAte = 0;
        Bundle k = new Bundle(); k.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, tem.substring(0, a) + texto + tem.substring(b));
        if (c.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, k)) { Bundle s = new Bundle(); s.putInt(AccessibilityNodeInfo.ACTION_ARGUMENT_SELECTION_START_INT, a + texto.length()); s.putInt(AccessibilityNodeInfo.ACTION_ARGUMENT_SELECTION_END_INT, a + texto.length()); c.performAction(AccessibilityNodeInfo.ACTION_SET_SELECTION, s); return ""; }
        copiar(texto); return c.performAction(AccessibilityNodeInfo.ACTION_PASTE) ? "" : "este campo não aceita texto";
    }

    /** O campo em foco é de senha? */
    boolean senhaEmFoco() throws InterruptedException { while (focos.get() == focosAntes && SystemClock.uptimeMillis() - tocado < 450) Thread.sleep(15); AccessibilityNodeInfo c = null; for (int i = 0; i < 12 && (c = campo()) == null; i++) Thread.sleep(50); return c != null && c.isPassword(); }
    /** De quem é o campo em foco: «app:pacote», «site:endereço» (navegador), ou «web:pacote», uma página aberta dentro de outro aplicativo: ali quem pede a senha não é o aplicativo (o link de um anúncio aberto dentro do Instagram). Lido aqui, na hora: o servidor sabe da tela de um instante atrás. */
    String dono() {
        AccessibilityNodeInfo c = campo(), r = raiz(); String p = c == null || c.getPackageName() == null ? "" : c.getPackageName().toString(); if (p.isEmpty()) return "";
        if (r != null && p.contentEquals(String.valueOf(r.getPackageName()))) for (String i : new String[]{":id/url_bar", ":id/location_bar_edit_text", ":id/url_field"}) for (AccessibilityNodeInfo b : r.findAccessibilityNodeInfosByViewId(p + i)) if (b.getText() != null && b.getText().length() > 0) return "site:" + b.getText().toString().toLowerCase(Locale.ROOT).replaceFirst("^https?://", "").replaceFirst("^www\\.", "").split("[/?#]", 2)[0] + "|" + p;
        AccessibilityNodeInfo n = c; for (int i = 0; n != null && i < 60; i++, n = n.getParent()) if (String.valueOf(n.getClassName()).contains("WebView")) return "web:" + p; return "app:" + p;
    }
    /** Põe a senha no campo de senha em foco, no lugar do que houver. Vazio: pôs. */
    String porSenha(String s) throws InterruptedException {
        AccessibilityNodeInfo c = campo(); if (c == null || !c.isPassword()) return "o campo da senha saiu de foco";
        android.accessibilityservice.InputMethod.AccessibilityInputConnection k = null; for (int i = 0; i < 16 && (k = teclado()) == null; i++) Thread.sleep(40);
        Bundle b = new Bundle(); b.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, s); if (c.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, b)) return "";
        if (k == null) return "este campo não aceita texto"; k.performContextMenuAction(android.R.id.selectAll); k.commitText(s, 1, null); Thread.sleep(1700); return "";      // digitada assim, o Android a mostra por um segundo e meio, e a próxima foto é da IA; e nunca pela área de transferência: outro aplicativo leria
    }

    /** O botão azul do teclado (buscar, ir, próximo), quando o campo tem um. */
    private boolean confirmar() {
        android.accessibilityservice.InputMethod m = getInputMethod(); android.accessibilityservice.InputMethod.AccessibilityInputConnection k = teclado(); android.view.inputmethod.EditorInfo e = m == null ? null : m.getCurrentInputEditorInfo(); if (k == null || e == null) return false;
        int q = e.imeOptions & android.view.inputmethod.EditorInfo.IME_MASK_ACTION; if ((e.imeOptions & android.view.inputmethod.EditorInfo.IME_FLAG_NO_ENTER_ACTION) != 0 || q == android.view.inputmethod.EditorInfo.IME_ACTION_NONE || q == android.view.inputmethod.EditorInfo.IME_ACTION_UNSPECIFIED) return false;
        k.performEditorAction(q); return true;
    }

    void copiar(String t) { getSystemService(ClipboardManager.class).setPrimaryClip(ClipData.newPlainText("Rasante", t)); }

    /** As teclas que fazem sentido num celular. Devolve vazio, ou por que não deu. */
    /** O «play» do tocador que ela disse, pelo botão de mídia dele: a música volta sem abrir nada na frente dela. Só vale se o som começou mesmo; senão quem pediu abre o aplicativo e toca no botão. */
    private String tocaMusica(String pacote, AudioManager som) throws InterruptedException {
        if (!pacote.matches("[a-z0-9_.]{3,80}")) return "tocador desconhecido"; if (som.isMusicActive()) return "";
        long q = SystemClock.uptimeMillis(); for (int a : new int[]{android.view.KeyEvent.ACTION_DOWN, android.view.KeyEvent.ACTION_UP}) sendOrderedBroadcast(new Intent(Intent.ACTION_MEDIA_BUTTON).setPackage(pacote).addFlags(Intent.FLAG_RECEIVER_FOREGROUND).putExtra(Intent.EXTRA_KEY_EVENT, new android.view.KeyEvent(q, q, a, android.view.KeyEvent.KEYCODE_MEDIA_PLAY, 0)), null);
        while (!som.isMusicActive() && SystemClock.uptimeMillis() - q < 2500) Thread.sleep(50);
        return som.isMusicActive() ? "" : "não começou a tocar";
    }

    String tecla(String nome) throws InterruptedException {
        String t = nome.toLowerCase(Locale.ROOT).replace(" ", ""); AccessibilityNodeInfo c = campo(); if (c != null && c.isPassword() && (t.startsWith("ctrl") || t.equals("backspace") || t.equals("apagar") || t.equals("delete"))) return "é um campo de senha"; AudioManager som = getSystemService(AudioManager.class); Rect r = getSystemService(WindowManager.class).getMaximumWindowMetrics().getBounds();
        if (t.startsWith("tocar")) return tocaMusica(t.substring(5), som);
        switch (t) {
            case "voltar": case "back": case "alt+left": case "esc": case "escape": return performGlobalAction(GLOBAL_ACTION_BACK) ? "" : "não voltou";
            case "inicio": case "início": case "home": case "win+d": return performGlobalAction(GLOBAL_ACTION_HOME) ? "" : "não foi";
            case "recentes": case "alt+tab": return performGlobalAction(GLOBAL_ACTION_RECENTS) ? "" : "não foi";
            case "notificacoes": case "notificações": return performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS) ? "" : "não foi";
            case "ajustesrapidos": return performGlobalAction(GLOBAL_ACTION_QUICK_SETTINGS) ? "" : "não foi";
            case "bluetoothligado": return android.provider.Settings.Global.getInt(getContentResolver(), "bluetooth_on", 0) == 0 ? "está desligado" : "";
            case "bloquear": case "win+l": return performGlobalAction(GLOBAL_ACTION_LOCK_SCREEN) ? "" : "não foi";
            case "enter": case "return":
                c = campo(); if (c == null) return "não há campo de texto em foco";
                if (SystemClock.uptimeMillis() > 0 && confirmar()) return ""; if (c.performAction(AccessibilityAction.ACTION_IME_ENTER.getId())) return ""; return c.isMultiLine() ? digitar("\n") : "este campo não tem Enter: toque no botão ao lado dele";
            case "backspace": case "apagar": case "delete":
                c = campo(); if (c == null) return "não há campo de texto em foco"; android.accessibilityservice.InputMethod.AccessibilityInputConnection kb = teclado(); if (kb != null) { if (SystemClock.uptimeMillis() < tudoAte) kb.performContextMenuAction(android.R.id.selectAll); tudoAte = 0; long q0 = SystemClock.uptimeMillis(); kb.sendKeyEvent(new android.view.KeyEvent(q0, q0, 0, android.view.KeyEvent.KEYCODE_DEL, 0)); kb.sendKeyEvent(new android.view.KeyEvent(q0, q0 + 10, 1, android.view.KeyEvent.KEYCODE_DEL, 0)); return ""; }
                String v = escrito(c); int a = c.getTextSelectionStart(), b = c.getTextSelectionEnd(); if (a < 0 || b < 0 || a > v.length() || b > v.length()) a = b = v.length(); if (SystemClock.uptimeMillis() < tudoAte) { a = 0; b = v.length(); } tudoAte = 0; if (a == b && a > 0) a = v.offsetByCodePoints(a, -1);
                Bundle k = new Bundle(); k.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, v.substring(0, Math.min(a, b)) + v.substring(Math.max(a, b))); return c.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, k) ? "" : "não apagou";
            case "ctrl+a": c = campo(); if (c == null) return "não há campo de texto em foco"; Bundle s = new Bundle(); s.putInt(AccessibilityNodeInfo.ACTION_ARGUMENT_SELECTION_START_INT, 0); s.putInt(AccessibilityNodeInfo.ACTION_ARGUMENT_SELECTION_END_INT, c.getText() == null ? 0 : c.getText().length()); c.performAction(AccessibilityNodeInfo.ACTION_SET_SELECTION, s); tudoAte = SystemClock.uptimeMillis() + 20_000; return "";      // há campo que não marca o texto: o que vier a seguir troca tudo do mesmo jeito
            case "ctrl+c": c = campo(); return c != null && c.performAction(AccessibilityNodeInfo.ACTION_COPY) ? "" : "não há nada selecionado para copiar";
            case "ctrl+v": c = campo(); return c != null && c.performAction(AccessibilityNodeInfo.ACTION_PASTE) ? "" : "não há onde colar";
            case "volumeup": som.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_RAISE, AudioManager.FLAG_SHOW_UI); return "";
            case "volumedown": som.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_LOWER, AudioManager.FLAG_SHOW_UI); return "";
            case "pagedown": case "down": case "space": return rolar(r.width() / 2f, r.height() / 2f, t.equals("down") ? 2 : 6) ? "" : "não rolou";
            case "pageup": case "up": return rolar(r.width() / 2f, r.height() / 2f, t.equals("up") ? -2 : -6) ? "" : "não rolou";
            case "ctrl+end": return ateOFim(1); case "ctrl+home": return ateOFim(-1);
            case "print": return performGlobalAction(GLOBAL_ACTION_TAKE_SCREENSHOT) ? "" : "não tirou";
            default: return "essa tecla não existe no celular";
        }
    }
    private String ateOFim(int para) throws InterruptedException { for (int i = 0; i < 14; i++) { int antes = mudancas.get(); if (!rolar(getResources().getDisplayMetrics().widthPixels / 2f, 0, 7 * para)) return "não rolou"; Thread.sleep(120); if (mudancas.get() == antes) break; } return ""; }

    /** Rola até o elemento com esse nome aparecer (o Android traz o que está na lista e fora da vista). */
    boolean trazer(String u) { AccessibilityNodeInfo n = acha(raiz(), Integer.parseInt(u), 0); return n != null && n.performAction(AccessibilityAction.ACTION_SHOW_ON_SCREEN.getId()); }
    private AccessibilityNodeInfo acha(AccessibilityNodeInfo n, int u, int fundo) { if (n == null || fundo > 60) return null; if (n.hashCode() == u) return n; for (int i = 0; i < n.getChildCount(); i++) { AccessibilityNodeInfo f = acha(n.getChild(i), u, fundo + 1); if (f != null) return f; } return null; }

    /** Abre um aplicativo pelo pacote, ou um endereço. Devolve vazio, ou por que não deu. */
    String abrir(String oQue) {
        try {
            Intent i = oQue.startsWith("http://") || oQue.startsWith("https://") ? new Intent(Intent.ACTION_VIEW, Uri.parse(oQue)) : oQue.equals("ajustes") ? new Intent(android.provider.Settings.ACTION_SETTINGS) : getPackageManager().getLaunchIntentForPackage(oQue);
            if (i == null) return "esse aplicativo não abre"; startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); return "";
        } catch (RuntimeException e) { return "o Android não deixou abrir"; }
    }
}
