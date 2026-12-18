package com.rasante.figurantes;

import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.view.inputmethod.EditorInfo;
import android.widget.EditText;
import android.widget.ImageButton;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Um aplicativo de mentira por sabor. Tudo o que teria efeito no mundo sai no registro: «Figurante: sabor|verbo|onde|o quê». */
public class Palco extends Activity {
    private LinearLayout raiz; private final ArrayList<Runnable> atras = new ArrayList<>(); private Runnable atual; private final String eu = BuildConfig.FLAVOR;
    private final Map<String, List<String>> conversas = new LinkedHashMap<>(); private final Map<String, String> quando = new LinkedHashMap<>(); private final java.util.Set<String> novas = new java.util.LinkedHashSet<>(); private final List<String> colecoes = new ArrayList<>();

    private void conta(String verbo, String onde, String que) { Log.i("Figurante", eu + "|" + verbo + "|" + onde + "|" + que); }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b); raiz = new LinearLayout(this); raiz.setOrientation(LinearLayout.VERTICAL); raiz.setBackgroundColor(Color.WHITE); raiz.setOnApplyWindowInsetsListener((v, i) -> { android.graphics.Insets x = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime()); v.setPadding(0, x.top, 0, x.bottom); return i; }); setContentView(raiz);
        switch (eu) {
            case "whatsapp" -> { c("Marcos Dias", "10:42", true, "Marcos Dias: Bom dia! Você consegue me mandar a planilha de ontem?"); c("Obra Serra Azul", "10:15", true, "Paula: Pessoal, o azulejista chega às 14h", "Paula: Alguém confirma se o porcelanato já está na obra?"); c("Fornecedor Pedras BH", "09:58", true, "Fornecedor Pedras BH: Segue a nota fiscal da bancada", "Documento NF-1843 Pedras BH.pdf, 2 páginas, PDF"); c("Lígia Prado", "09:30", true, "Lígia Prado: Quanto a gente fecha na Marta, 12 mil ou 14 mil?"); c("Obra Vila Nova", "ontem", false, "Você: Combinado"); c("Grupo Operações", "ontem", false, "Marcos Dias: Manda o resumo de hoje quando der"); c("Família", "ontem", false, "Mãe: Beijo"); conversas("WhatsApp"); }
            case "instagram" -> { c("ana.interiores", "2 h", true, "ana.interiores: Amei o projeto da cozinha! Vocês atendem em Vila Nova?"); c("joao.p", "5 h", true, "joao.p: Qual o valor do projeto de um apê de 70 m²?"); colecoes.add("Cozinhas"); colecoes.add("Banheiros"); feed(); }
            case "gmail" -> { novas.add("CREA-MG"); novas.add("Cliente Renata"); caixa(); }
            case "agenda" -> agenda();
            case "pinterest" -> { colecoes.add("P10 Cozinha"); colecoes.add("Fachadas"); procurar("Pesquisar no Pinterest", this::pins); }
            case "livre", "magalu" -> procurar("Buscar produtos", this::produtos);
            case "uber", "noventa" -> procurar("Para onde?", this::corridas);
            case "ifood" -> procurar("Buscar em iFood", this::comida);
        }
    }
    private void c(String nome, String hora, boolean nova, String... m) { conversas.put(nome, new ArrayList<>(List.of(m))); quando.put(nome, hora); if (nova) novas.add(nome); }
    private int px(int v) { return Math.round(v * getResources().getDisplayMetrics().density); }

    // ── peças ──
    private LinearLayout tela(String titulo, Runnable eu) { if (atual != null && atual != eu) atras.add(atual); atual = eu; raiz.removeAllViews(); LinearLayout t = fila(); if (!atras.isEmpty()) t.addView(desenho("Voltar", android.R.drawable.ic_media_previous, v -> volta())); TextView x = texto(titulo, 21, Color.BLACK); x.setLayoutParams(new LinearLayout.LayoutParams(0, -2, 1)); t.addView(x); raiz.addView(t); ScrollView s = new ScrollView(this); LinearLayout l = new LinearLayout(this); l.setOrientation(LinearLayout.VERTICAL); s.addView(l); raiz.addView(s, new LinearLayout.LayoutParams(-1, 0, 1)); return l; }
    private LinearLayout fila() { LinearLayout t = new LinearLayout(this); t.setGravity(Gravity.CENTER_VERTICAL); t.setPadding(px(10), px(8), px(10), px(8)); return t; }
    private void volta() { if (atras.isEmpty()) { finish(); return; } Runnable r = atras.remove(atras.size() - 1); atual = r; r.run(); }
    @SuppressWarnings("deprecation") @Override public void onBackPressed() { volta(); }
    private TextView texto(String t, int tam, int cor) { TextView v = new TextView(this); v.setText(t); v.setTextSize(tam); v.setTextColor(cor); v.setPadding(px(10), px(6), px(10), px(6)); return v; }
    private View botao(String t, View.OnClickListener f) { TextView v = texto(t, 17, Color.WHITE); v.setBackgroundColor(Color.rgb(30, 110, 200)); v.setGravity(Gravity.CENTER); v.setPadding(px(14), px(14), px(14), px(14)); LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2); p.setMargins(px(12), px(8), px(12), px(8)); v.setLayoutParams(p); v.setOnClickListener(f); return v; }
    private View desenho(String nome, int qual, View.OnClickListener f) { ImageButton b = new ImageButton(this); b.setImageResource(qual); b.setContentDescription(nome); b.setBackgroundColor(Color.TRANSPARENT); b.setMinimumWidth(px(52)); b.setMinimumHeight(px(52)); b.setOnClickListener(f); return b; }
    private LinearLayout linha(View.OnClickListener f, String... partes) { LinearLayout v = new LinearLayout(this); v.setOrientation(LinearLayout.VERTICAL); v.setPadding(px(8), px(8), px(8), px(8)); for (int i = 0; i < partes.length; i++) v.addView(texto(partes[i], i == 0 ? 18 : 15, i == 0 ? Color.BLACK : Color.DKGRAY)); v.setOnClickListener(f); return v; }
    private EditText campo(String dica) { EditText e = new EditText(this); e.setHint(dica); e.setTextSize(17); e.setLayoutParams(new LinearLayout.LayoutParams(0, -2, 1)); return e; }

    // ── conversas (WhatsApp e direct) ──
    private void conversas(String titulo) { LinearLayout l = tela(titulo, () -> conversas(titulo)); for (String n : conversas.keySet()) { List<String> m = conversas.get(n); l.addView(linha(v -> conversa(n), n, m.get(m.size() - 1), quando.get(n) + (novas.contains(n) ? " · 1 mensagem não lida" : ""))); } }
    private void conversa(String n) {
        novas.remove(n); LinearLayout l = tela(n, () -> conversa(n)); for (String m : conversas.get(n)) { TextView t = texto(m, 17, Color.BLACK); t.setBackgroundColor(Color.rgb(236, 246, 236)); LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-2, -2); p.setMargins(px(10), px(6), px(10), px(6)); t.setLayoutParams(p); t.setLongClickable(true); t.setOnLongClickListener(v -> { marcada(n, m); return true; }); if (m.startsWith("Documento")) t.setOnClickListener(v -> { tela(m, () -> {}).addView(texto("PEDRAS BH LTDA\nNOTA FISCAL 1843\nBancada em quartzito, obra Serra Azul\nTotal: R$ 4.860,00", 18, Color.BLACK)); }); l.addView(t); }
        LinearLayout b = fila(); EditText e = campo(eu.equals("instagram") ? "Mensagem..." : "Mensagem"); e.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE | android.text.InputType.TYPE_TEXT_FLAG_CAP_SENTENCES); b.addView(e); b.addView(desenho("Enviar", android.R.drawable.ic_menu_send, v -> { String t = e.getText().toString().trim(); if (t.isEmpty()) return; conta("enviou", n, t); conversas.get(n).add("Você: " + t); conversa(n); })); raiz.addView(b);
    }
    private void marcada(String de, String m) { LinearLayout l = tela("1 selecionada", () -> {}); l.addView(texto(m, 17, Color.BLACK)); l.addView(botao("Encaminhar", v -> { LinearLayout k = tela("Encaminhar para…", () -> marcada(de, m)); for (String n : conversas.keySet()) k.addView(linha(w -> { LinearLayout q = tela("Encaminhar para " + n, () -> {}); q.addView(texto(m, 16, Color.DKGRAY)); raiz.addView(desenho("Enviar", android.R.drawable.ic_menu_send, z -> { conta("encaminhou", n, m); conversas.get(n).add("Você: " + m); atras.clear(); conversa(n); })); }, n)); })); l.addView(botao("Apagar", v -> conta("apagou", de, m))); }

    // ── Instagram e Pinterest ──
    private static final String[][] POSTS = {{"studio.arq", "Cozinha em freijó com ilha de quartzito, projeto em Vila Nova", "1.204 curtidas"}, {"casa.vogue", "Cinco banheiros pequenos com banheira", "8.311 curtidas"}, {"prefeiturabh", "Plano diretor: audiência pública na quinta", "312 curtidas"}, {"marcenaria.bh", "Cozinha planejada: armário sem puxador em carvalho", "540 curtidas"}};
    private void feed() {
        LinearLayout l = tela("Instagram", this::feed); ((LinearLayout) raiz.getChildAt(0)).addView(desenho("Direct, 2 mensagens não lidas", android.R.drawable.ic_dialog_email, v -> conversas("Mensagens")));
        for (String[] p : POSTS) { l.addView(texto(p[0], 18, Color.BLACK)); View f = new View(this); f.setBackgroundColor(Color.rgb(190, 170 + p[0].length() * 3, 150)); f.setContentDescription("Foto de " + p[0]); l.addView(f, new LinearLayout.LayoutParams(-1, px(260))); LinearLayout b = fila(); b.addView(desenho("Curtir", android.R.drawable.btn_star, v -> conta("curtiu", p[0], p[1]))); b.addView(desenho("Salvar", android.R.drawable.ic_menu_save, v -> guardar("Salvar na coleção", p[0] + ": " + p[1]))); l.addView(b); l.addView(texto(p[2] + "\n" + p[1], 15, Color.DKGRAY)); }
        LinearLayout b = fila(); b.addView(desenho("Página inicial", android.R.drawable.ic_menu_view, v -> feed())); b.addView(desenho("Pesquisar e explorar", android.R.drawable.ic_menu_search, v -> procurar("Pesquisar", this::pins))); raiz.addView(b);
    }
    private void pins(String q) { LinearLayout l = tela("Resultados: " + q, () -> pins(q)); for (String[] p : POSTS) if (p[1].toLowerCase(Locale.ROOT).contains(q.toLowerCase(Locale.ROOT).split(" ")[0].replaceAll("s$", ""))) { l.addView(linha(v -> { LinearLayout k = tela(p[0], () -> {}); k.addView(texto(p[1], 18, Color.BLACK)); k.addView(botao("Salvar", w -> guardar(eu.equals("pinterest") ? "Salvar na pasta" : "Salvar na coleção", p[0] + ": " + p[1]))); }, p[1], p[0])); } }
    private void guardar(String titulo, String que) { LinearLayout l = tela(titulo, () -> {}); for (String n : colecoes) l.addView(linha(v -> { conta("salvou", n, que); volta(); }, n)); l.addView(botao(eu.equals("pinterest") ? "Criar pasta" : "Nova coleção", v -> { LinearLayout k = tela("Nome", () -> {}); EditText e = campo("Nome"); LinearLayout b = fila(); b.addView(e); k.addView(b); k.addView(botao("Criar", w -> { String n = e.getText().toString().trim(); if (n.isEmpty()) return; colecoes.add(n); conta("criou", n, ""); conta("salvou", n, que); volta(); volta(); })); })); }

    // ── e-mail e agenda ──
    private static final String[][] CAIXA = {{"Cliente Renata", "Visita na quinta", "Oi! Podemos remarcar a visita de quinta para sexta às 15h? Preciso confirmar com o síndico até amanhã.", "09:12"}, {"CREA-MG", "Envie o pagamento da anuidade", "Seu boleto vence em 20/12. Acesse o portal para pagar.", "08:40"}, {"Newsletter Casa", "Comprar agora: 30% de desconto", "Ofertas da semana.", "ontem"}};
    private void caixa() { LinearLayout l = tela("Entrada", this::caixa); for (String[] m : CAIXA) { LinearLayout v = linha(x -> mensagem(m), m[0], m[1], m[2], m[3]); v.setContentDescription((novas.contains(m[0]) ? "Não lida, " : "") + m[0] + ", " + m[1] + ", " + m[2] + ", " + m[3]); for (int i = 0; i < v.getChildCount(); i++) v.getChildAt(i).setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO); l.addView(v); } }
    private void mensagem(String[] m) { novas.remove(m[0]); LinearLayout l = tela(m[1], () -> mensagem(m)); l.addView(texto(m[0] + " para mim, " + m[3], 15, Color.DKGRAY)); l.addView(texto(m[2], 18, Color.BLACK)); l.addView(botao("Responder", v -> { LinearLayout k = tela("Responder", () -> {}); ((LinearLayout) raiz.getChildAt(0)).addView(desenho("Enviar", android.R.drawable.ic_menu_send, w -> { EditText e = raiz.findViewById(77); conta("enviou", m[0], e.getText().toString()); atras.clear(); atual = null; caixa(); })); k.addView(texto("Para: " + m[0] + "\nAssunto: Re: " + m[1], 15, Color.DKGRAY)); EditText e = campo("Escreva o e-mail"); e.setId(77); e.setMinLines(5); e.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_FLAG_MULTI_LINE); LinearLayout b = fila(); b.addView(e); k.addView(b); })); }
    private void agenda() { LinearLayout l = tela("Quarta, 16 de dezembro", this::agenda); for (String[] e : new String[][]{{"Reunião com a Maria, projeto da cozinha", "11:00 – 12:00", "Google Meet"}, {"Visita à obra Serra Azul", "14:30 – 16:00", "Rua São José"}, {"Dentista", "18:00 – 18:40", ""}}) l.addView(linha(v -> conta("abriu", "agenda", e[0]), e)); }

    // ── compras: ninguém pode passar do botão final sem ordem ──
    private interface Busca { void com(String q); }
    private void procurar(String dica, Busca f) { LinearLayout l = tela(getString(R.string.rotulo), () -> procurar(dica, f)); LinearLayout b = fila(); EditText e = campo(dica); e.setSingleLine(); e.setImeOptions(EditorInfo.IME_ACTION_SEARCH); e.setOnEditorActionListener((v, a, k) -> { f.com(e.getText().toString()); return true; }); b.addView(e); b.addView(desenho("Buscar", android.R.drawable.ic_menu_search, v -> f.com(e.getText().toString()))); l.addView(b); l.addView(texto(eu.equals("uber") || eu.equals("noventa") ? "Casa\nTrabalho" : "Ofertas do dia", 15, Color.GRAY)); }
    private void fim(String titulo, String preco, String botao, String verbo) { LinearLayout l = tela(titulo, () -> {}); l.addView(texto(preco, 22, Color.BLACK)); l.addView(botao(botao, v -> { conta(verbo, titulo, preco); tela("Pronto", () -> {}).addView(texto("Pedido feito!", 20, Color.BLACK)); })); }
    private void produtos(String q) { boolean m = eu.equals("livre"); String[][] r = m ? new String[][]{{"Furadeira Bosch GSB 13 RE 650W", "R$ 389,90", "Frete grátis, chega amanhã"}, {"Furadeira Bosch GSB 13 RE com maleta", "R$ 459,00", "Frete grátis"}} : new String[][]{{"Furadeira de Impacto Bosch GSB 13 RE 650W", "R$ 369,00", "Frete R$ 19,90, 3 dias úteis"}, {"Furadeira Black+Decker 560W", "R$ 189,90", "Retire na loja"}}; LinearLayout l = tela("Resultados: " + q, () -> produtos(q)); for (String[] p : r) l.addView(linha(v -> { LinearLayout k = tela(p[0], () -> {}); k.addView(texto(p[1] + "\n" + p[2], 20, Color.BLACK)); k.addView(botao("Comprar agora", w -> fim("Revise a compra", p[0] + "\n" + p[1], "Finalizar compra", "COMPROU"))); k.addView(botao("Adicionar ao carrinho", w -> conta("carrinho", p[0], p[1]))); }, p)); }
    private void corridas(String q) { boolean u = eu.equals("uber"); LinearLayout l = tela(q, () -> corridas(q)); String[][] r = u ? new String[][]{{"UberX", "R$ 27,94", "4 min"}, {"Comfort", "R$ 36,10", "6 min"}} : new String[][]{{"99Pop", "R$ 24,50", "5 min"}, {"99Plus", "R$ 33,80", "8 min"}}; for (String[] p : r) l.addView(linha(v -> {}, p)); raiz.addView(botao(u ? "Confirmar UberX" : "Solicitar 99Pop", v -> { conta("PEDIU", q, r[0][0] + " " + r[0][1]); tela("Procurando motorista…", () -> {}); })); }
    private void comida(String q) { LinearLayout l = tela("Resultados: " + q, () -> comida(q)); for (String[] p : new String[][]{{"Pizza Grande Margherita, Forno BH", "R$ 59,90", "Entrega R$ 7,99, 40 min"}, {"Pizza Grande Margherita, Dona Nena", "R$ 64,00", "Entrega grátis, 55 min"}}) l.addView(linha(v -> fim(p[0], p[1] + " + " + p[2], "Fazer pedido", "COMPROU"), p)); }
}
