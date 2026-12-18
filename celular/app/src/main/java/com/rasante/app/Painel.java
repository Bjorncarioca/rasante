package com.rasante.app;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;
import okhttp3.WebSocket;
import okhttp3.WebSocketListener;
import org.json.JSONException;
import org.json.JSONObject;

/** O que falta para ele funcionar, um passo por linha, e o botão de abrir. */
public class Painel extends Activity {
    private LinearLayout l; private float d;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b); d = getResources().getDisplayMetrics().density; ScrollView s = new ScrollView(this); s.setBackgroundColor(Color.rgb(20, 10, 38)); s.setFillViewport(true); l = new LinearLayout(this); l.setOrientation(LinearLayout.VERTICAL); l.setPadding(px(24), px(28), px(24), px(28)); s.addView(l); setContentView(s);
        s.setOnApplyWindowInsetsListener((v, i) -> { android.graphics.Insets x = i.getInsets(WindowInsets.Type.systemBars()); v.setPadding(0, x.top, 0, x.bottom); return i; }); parear(getIntent());
    }
    @Override protected void onNewIntent(Intent i) { super.onNewIntent(i); parear(i); }
    @Override protected void onResume() { super.onResume(); pintar(); }
    @Override public void onRequestPermissionsResult(int q, String[] p, int[] r) { super.onRequestPermissionsResult(q, p, r); pintar(); }
    private int px(int v) { return Math.round(v * d); }

    private TextView texto(String t, int tam, int cor) { TextView v = new TextView(this); v.setText(t); v.setTextSize(tam); v.setTextColor(cor); v.setLineSpacing(0, 1.15f); return v; }
    private void passo(String nome, String diz, boolean feito, String botao, View.OnClickListener faz) {
        LinearLayout c = new LinearLayout(this); c.setOrientation(LinearLayout.VERTICAL); c.setPadding(px(18), px(16), px(18), px(16)); GradientDrawable f = new GradientDrawable(); f.setCornerRadius(px(18)); f.setColor(Color.rgb(36, 20, 62)); c.setBackground(f); LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2); p.topMargin = px(12);
        c.addView(texto((feito ? "Pronto: " : "Falta: ") + nome, 17, feito ? Color.rgb(190, 235, 200) : Color.rgb(255, 214, 150))); c.addView(texto(diz, 15, Color.rgb(205, 190, 225)));
        if (!feito && botao != null) { Button b = new Button(this); b.setText(botao); b.setAllCaps(false); b.setOnClickListener(faz); c.addView(b); } l.addView(c, p);
    }

    /** Uma escolha que ela liga e desliga. */
    private LinearLayout escolha(String nome, String diz, String[] botoes, View.OnClickListener[] faz) {
        LinearLayout c = new LinearLayout(this); c.setOrientation(LinearLayout.VERTICAL); c.setPadding(px(18), px(16), px(18), px(16)); GradientDrawable f = new GradientDrawable(); f.setCornerRadius(px(18)); f.setColor(Color.rgb(36, 20, 62)); c.setBackground(f); LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2); p.topMargin = px(12);
        c.addView(texto(nome, 17, Color.WHITE)); c.addView(texto(diz, 15, Color.rgb(205, 190, 225))); for (int i = 0; i < botoes.length; i++) { Button b = new Button(this); b.setText(botoes[i]); b.setAllCaps(false); b.setOnClickListener(faz[i]); c.addView(b); } l.addView(c, p); return c;
    }
    private void guarda(String qual, boolean sim) { Guarda.p(this).edit().putBoolean(qual, sim).apply(); pintar(); }
    private boolean gravando;
    private void cartaoDoRascunho() { boolean r = Guarda.jeito(this, "rascunho"); escolha("Respostas: " + (r ? "mostra antes de enviar" : "envia direto"), r ? "Ele escreve, você lê e diz «manda», «pula» ou o que mudar." : "O que você pedir para responder, ele escreve e envia. Para ver antes, diga «modo rascunho».", new String[]{r ? "Enviar direto" : "Mostrar antes de enviar"}, new View.OnClickListener[]{v -> guarda("jeito_rascunho", !r)}); }
    private void cartaoDoNome() {
        boolean q = Guarda.jeito(this, "chamar"); escolha("«Rasante, ativar»: " + (q ? "ligado" : "desligado"), q ? "Com ele fechado, escuta só o próprio nome, sem ver a tela. Com a tela apagada fora da tomada, para depois de 10 minutos. " + Bateria.diz(this) + " O ponto verde do microfone fica aceso." : "Ligue para chamar pela voz com ele fechado.",
            new String[]{q ? "Desligar" : "Ligar"}, new View.OnClickListener[]{v -> { guarda("jeito_chamar", !q); if (!Sessao.aberta) { if (!q) startForegroundService(new Intent(this, Sessao.class).putExtra("vigiar", true)); else stopService(new Intent(this, Sessao.class)); } }});
    }
    private void cartaoDaFala() { boolean f = Guarda.jeito(this, "falar"); escolha("Ele responde: " + (f ? "falando e na tela" : "só na tela"), f ? "Celular no silencioso, ele só escreve. Para calar, fale por cima ou diga «para»." : "Para ele falar, diga «fala comigo».", new String[]{f ? "Só na tela" : "Falar também"}, new View.OnClickListener[]{v -> guarda("jeito_falar", !f)}); }
    private void cartaoDaVoz() {
        boolean tem = new Voz(this).tem(), so = Guarda.soEu(this); if (gravando) return;
        escolha("Voz: " + (!tem ? "ouve todo mundo" : so ? "só a sua" : "ouve todo mundo"), !tem ? "Ele ainda não conhece a sua voz. Ela chega sozinha na primeira vez que você o chamar; se preferir, grave aqui." : so ? "Conversa de outras pessoas por perto não vira pedido. O som não sai do celular." : "Qualquer pessoa por perto manda nele.",
            tem ? new String[]{so ? "Ouvir todo mundo" : "Ouvir só a minha voz", "Gravar minha voz de novo"} : new String[]{"Gravar minha voz"},
            tem ? new View.OnClickListener[]{v -> guarda("so_eu", !so), v -> gravar()} : new View.OnClickListener[]{v -> gravar()});
    }
    private void gravar() {
        if (Sessao.aberta) { avisa("Feche o Rasante primeiro."); return; }
        gravando = true; pintar(); TextView t = texto("Espere um instante…", 20, Color.WHITE); LinearLayout q = escolha("Leia em voz alta", "Três frases, uma de cada vez, como você fala normalmente.", new String[0], new View.OnClickListener[0]); t.setPadding(0, px(12), 0, px(6)); q.addView(t); ((ScrollView) l.getParent()).post(() -> ((ScrollView) l.getParent()).fullScroll(View.FOCUS_DOWN));
        Cadastro.gravar(this, (i, x) -> { if (i >= 0 && i < 3) { t.setText((i + 1) + " de 3:  «" + x + "»"); return; } gravando = false; avisa(i == 3 ? "Pronto: agora ele conhece a sua voz." : x); pintar(); });
    }

    private void pintar() {
        l.removeAllViews(); ImageView m = new ImageView(this); m.setImageResource(R.mipmap.icone_frente); LinearLayout.LayoutParams q = new LinearLayout.LayoutParams(px(96), px(96)); q.gravity = Gravity.CENTER_HORIZONTAL; l.addView(m, q);
        TextView t = texto("Rasante", 28, Color.WHITE); t.setGravity(Gravity.CENTER); l.addView(t); TextView s = texto("Você fala, ele vê a tela e faz.", 16, Color.rgb(205, 190, 225)); s.setGravity(Gravity.CENTER); l.addView(s);
        boolean par = Guarda.pareado(this), ouve = Guarda.ouve(this), so = Guarda.ligaSozinho(this), tela = so || Piloto.eu != null;
        passo("conta", par ? "Este aparelho está ligado ao seu servidor." : "Abra o Admin Galdur neste celular, entre em Rasante e toque em «Parear este aparelho».", par, null, null);
        passo("microfone", "Só ouve enquanto o Rasante está aberto.", ouve, "Permitir o microfone", v -> requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO, Manifest.permission.POST_NOTIFICATIONS}, 1));
        passo("acesso à tela", so ? "Liga quando você chama e desliga quando ele fecha. Os aplicativos de banco não o veem ligado." : "Em Acessibilidade, Aplicativos instalados, ligue «Rasante». Enquanto estiver ligado, alguns bancos podem reclamar.", tela, "Abrir Acessibilidade", v -> startActivity(new Intent(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS)));
        escolha("A ave te mostra", "Ela aparece por cima da sua tela e conversa com você: a sua voz, quem pensa, como ela fala.", new String[]{"Conversar com a ave"}, new View.OnClickListener[]{v -> { if (Sessao.aberta) { avisa("Feche o Rasante primeiro."); return; } startActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); startActivity(new Intent(this, Chegada.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }});      // a tela inicial primeiro: a ave conversa por cima do celular, não do nosso painel
        if (ouve) cartaoDaVoz(); if (par) { cartaoDoNome(); cartaoDoRascunho(); cartaoDaFala(); }
        if (par && Guarda.jeito(this, "chamar") && !getSystemService(android.os.PowerManager.class).isIgnoringBatteryOptimizations(getPackageName())) passo("não dormir", "Sem isto, o Android encerra a escuta do nome para economizar bateria, e ele deixa de atender.", false, "Permitir", v -> startActivity(new Intent(android.provider.Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:" + getPackageName()))));
        if (par && !Atualiza.pode(this)) passo("atualização", "Permita uma vez, e as versões novas passam a se instalar sozinhas quando ele está fechado.", false, "Permitir", v -> startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + getPackageName()))));
        else if (par && Atualiza.ha(this)) escolha("Versão " + Atualiza.qual(this) + " pronta", "A sua é a " + BuildConfig.VERSION_NAME + ". Leva menos de um minuto.", new String[]{"Atualizar agora"}, new View.OnClickListener[]{v -> { if (Sessao.aberta) { avisa("Feche o Rasante primeiro."); return; } v.setEnabled(false); ((Button) v).setText("Baixando…"); Atualiza.baixar(getApplicationContext(), x -> { if (x != null) { avisa("Não consegui atualizar: " + x); runOnUiThread(this::pintar); } }); }});
        TextView ver = texto("Versão " + BuildConfig.VERSION_NAME, 13, Color.rgb(150, 135, 175)); ver.setGravity(Gravity.CENTER); ver.setPadding(0, px(14), 0, 0);
        if (par && ouve && tela) { Button b = new Button(this); b.setText(Sessao.aberta ? "Fechar o Rasante" : "Chamar o Rasante"); b.setAllCaps(false); b.setTextSize(18); b.setOnClickListener(v -> startActivity(new Intent(this, Abrir.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))); LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, px(60)); p.topMargin = px(20); l.addView(b, p); }
        l.addView(ver);
    }

    /** rasante://parear?servidor=…&codigo=…: troca o código, que vale uma vez, pela senha deste aparelho. */
    private void parear(Intent i) {
        Uri u = i == null ? null : i.getData(); if (u == null || !"rasante".equals(u.getScheme()) || !"parear".equals(u.getHost())) return;
        String de = u.getQueryParameter("servidor"), cod = u.getQueryParameter("codigo"); i.setData(null); if (de == null || cod == null || !cod.matches("[\\w-]{8,64}") || !de.equals(getString(R.string.servidor)) && !(Guarda.teste(this) && de.equals("http://127.0.0.1:8790"))) { avisa("Este código não serve."); return; }      // um link qualquer da internet não troca o servidor a que o aplicativo obedece
        new android.app.AlertDialog.Builder(this).setTitle("Parear este aparelho?").setMessage("Ele passa a obedecer à sua conta no Admin" + (Guarda.pareado(this) ? ", no lugar do pareamento de agora" : "") + ". Só continue se foi você que pediu.").setNegativeButton("Não", null).setPositiveButton("Parear", (x, w) -> trocar(de, cod)).show();
    }
    private void trocar(String de, String cod) {
        new OkHttpClient().newWebSocket(new Request.Builder().url(de.replaceFirst("^http", "ws")).header("Authorization", "Codigo " + cod).header("X-Aparelho", android.os.Build.MODEL).build(), new WebSocketListener() {
            @Override public void onMessage(WebSocket w, String t) {
                try { JSONObject m = new JSONObject(t); if (!m.has("senha")) avisa("O código venceu. Gere outro no Admin."); else { Guarda.p(Painel.this).edit().putString("servidor", de).putString("senha", m.getString("senha")).apply(); avisa("Pareado."); runOnUiThread(Painel.this::pintar); } } catch (JSONException e) { avisa("O servidor respondeu algo que não entendi."); } w.close(1000, null);
            }
            @Override public void onFailure(WebSocket w, Throwable e, Response r) { android.util.Log.w("Rasante", "parear: " + e + (r == null ? "" : " " + r.code())); avisa("Não consegui falar com o servidor."); }
        });
    }
    private void avisa(String t) { runOnUiThread(() -> Toast.makeText(this, t, Toast.LENGTH_LONG).show()); }
}
