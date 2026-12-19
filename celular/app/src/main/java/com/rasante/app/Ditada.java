package com.rasante.app;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** A senha falada, com as mesmas regras do computador (rasante/cofre.py), sem nada do Android: é aqui que ela vira texto, e daqui não sai. */
final class Ditada {
    private Ditada() {}
    private static final Map<String, String> SINAIS = Map.ofEntries(e("arroba", "@"), e("ponto", "."), e("virgula", ","), e("traco", "-"), e("hifen", "-"), e("menos", "-"), e("underline", "_"), e("underscore", "_"), e("sublinhado", "_"), e("cerquilha", "#"), e("hashtag", "#"), e("jogo da velha", "#"), e("cifrao", "$"),
        e("exclamacao", "!"), e("interrogacao", "?"), e("asterisco", "*"), e("mais", "+"), e("igual", "="), e("barra", "/"), e("barra invertida", "\\"), e("porcento", "%"), e("por cento", "%"), e("e comercial", "&"), e("dois pontos", ":"), e("ponto e virgula", ";"), e("abre parenteses", "("), e("fecha parenteses", ")"),
        e("espaco", " "), e("til", "~"), e("aspas", "\""), e("ponto de exclamacao", "!"), e("ponto de interrogacao", "?"), e("sinal de mais", "+"), e("sinal de igual", "="));
    private static final Map<String, String> NUMEROS = Map.ofEntries(e("zero", "0"), e("um", "1"), e("uma", "1"), e("dois", "2"), e("duas", "2"), e("tres", "3"), e("quatro", "4"), e("cinco", "5"), e("seis", "6"), e("meia", "6"), e("sete", "7"), e("oito", "8"), e("nove", "9"));
    private static final Map<String, String> LETRAS = Map.ofEntries(e("be", "b"), e("ce", "c"), e("de", "d"), e("efe", "f"), e("fe", "f"), e("ge", "g"), e("gue", "g"), e("aga", "h"), e("jota", "j"), e("ji", "j"), e("ka", "k"), e("ca", "k"), e("ele", "l"), e("le", "l"), e("eme", "m"), e("me", "m"), e("ene", "n"), e("ne", "n"),
        e("pe", "p"), e("que", "q"), e("erre", "r"), e("re", "r"), e("esse", "s"), e("si", "s"), e("te", "t"), e("ve", "v"), e("dablio", "w"), e("dabliu", "w"), e("xis", "x"), e("ipsilon", "y"), e("ypsilon", "y"), e("ze", "z"));
    private static final Pattern GUARDA = Pattern.compile("[\\s,.;]*\\b(?:e |pode |e pode )?(?:guarda|guarde|guardar|salva|salve|salvar)(?: (?:a |essa |esta )?senha| ela| isso)?\\W*$", Pattern.CASE_INSENSITIVE);
    // o que ela diz em vez da senha: sem isto, «não lembro» e «espera um pouco» eram digitados no campo
    private static final String POUCO = "(?:um|1) (?:momento|momentinho|minuto|minutinho|segundo|segundinho|instante|pouco|pouquinho)";
    private static final Pattern DESISTE = Pattern.compile("(?:(?:nao|ah|ai|olha|rasante|entao) )*(?:cancela|cancelar|cancele|deixa|para|pare|parar|chega|esquece|esqueca|nao|agora nao|(?:deixa que )?eu (?:mesm[oa] )?digito(?: (?:a senha|eu mesm[oa]))?|(?:nao (?:sei|lembro|me lembro|quero|tenho)|esqueci|perdi)(?: (?:mais|agora|dela|qual (?:e|era)|(?:qual (?:e|era) )?(?:a|essa|esta|minha|a minha) senha))*)(?: (?:isso|isto|tudo|agora|pra la|para la|por favor|com isso|a senha))*");
    private static final Pattern ESPERE = Pattern.compile("(?:(?:ai|ah|opa|olha|so) )*(?:espera|espere|pera|perai|calma|aguarda|(?:so )?" + POUCO + "|deixa eu (?:ver|pensar|lembrar|pegar|procurar)|ja (?:vou|falo|digo)|como|o que|oi)(?: (?:ai|so|" + POUCO + "|por favor))*");
    private static final Pattern DE_NOVO = Pattern.compile("(?:(?:nao|ai|ah|opa|para) )*(?:errei|errado|(?:vou )?(?:comecar?|comeco|falar) de novo|de novo|recomeca|recomecar|apaga(?: (?:tudo|isso))?)");
    private static Map.Entry<String, String> e(String a, String b) { return Map.entry(a, b); }

    /** `senha` vazia: não disse nada que sirva. */
    record Dita(String senha, boolean guarda) {}

    /** O que ela disse não é a senha? «desiste», «espera», «de novo», ou vazio (é a senha). */
    static String ordem(String t) { String f = Nome.liso(t).replaceAll("[^a-z0-9]+", " ").trim(); return DESISTE.matcher(f).matches() ? "desiste" : ESPERE.matcher(f).matches() ? "espera" : DE_NOVO.matcher(f).matches() ? "de novo" : ""; }
    static boolean desistiu(String t) { return ordem(t).equals("desiste"); }

    private static final Pattern GUARDA_ESCRITA = Pattern.compile("\\s+e guarda$", Pattern.CASE_INSENSITIVE);
    /** Digitada na nossa caixa: vale como está, maiúscula e pontuação inclusive; só o « e guarda» do fim sai. Com espaços no meio, é um ditado. */
    static Dita escrita(String texto) { String t = texto == null ? "" : texto.trim(); Matcher m = GUARDA_ESCRITA.matcher(t); boolean g = m.find(); String s = g ? t.substring(0, m.start()) : t; return s.chars().anyMatch(Character::isWhitespace) ? ler(t) : new Dita(s, g); }

    private static final Pattern LISTA = Pattern.compile("(?:quais|que|me diz (?:quais|as)|mostra (?:as|quais)) (?:as )?senhas? (?:voce |eu )?(?:tem |estao )?(?:guard\\w+|salv\\w+)(?: ai)?");
    private static final Pattern ESQUECE = Pattern.compile("(esquece|esqueca|apaga|apague|tira|remove) ((?:a |as |todas |minha |minhas )*)(senhas?)( guardadas?| salvas?| que voce (?:guardou|salvou|tem))?(?: (?:d[aeo]|no|na) (?:(?:site|aplicativo|app|programa) )?(?:d[aeo] )?(?:o |a )?(.+))?");
    private static final Set<String> VAGO = Set.of("site", "sites", "aplicativo", "app", "programa", "pagina", "conta", "login", "com", "br", "org", "net", "www", "android", "senha", "isso", "ai", "aqui");      // «a senha do app» não diz qual, e «com» está em todos
    /** `que`: «lista», «todas», «qual» (não disse de onde) ou «de», com o lugar em `onde`. `certo`: é mesmo das guardadas que ela fala. */
    record Sobre(String que, String onde, boolean certo) {}
    /** Ela fala das senhas guardadas? Nulo: não. «Apaga a senha» é limpar o campo, e «tira a senha do PDF» é um pedido: nenhum dos dois mexe no cofre. */
    static Sobre sobre(String t) {
        String f = Nome.liso(t).replaceAll("[^a-z0-9.]+", " ").replaceAll("[ .]+$", "").trim(); if (LISTA.matcher(f).matches()) return new Sobre("lista", "", true); Matcher m = ESQUECE.matcher(f); if (!m.matches()) return null;
        boolean certo = m.group(1).startsWith("esque") || m.group(4) != null; String onde = m.group(5) == null ? "" : m.group(5).replaceAll("[^a-z0-9]", ""); if (onde.length() < 3 || VAGO.contains(onde)) onde = "";
        if (!onde.isEmpty()) return new Sobre("de", onde, certo); return !certo ? null : new Sobre(m.group(5) == null && (m.group(3).equals("senhas") || m.group(2).contains("todas")) ? "todas" : "qual", "", true);
    }
    private static int caixa(String l) { return l.matches("maiuscul[ao]s?") ? 1 : l.matches("minuscul[ao]s?") ? -1 : 0; }
    private static String muda(String t, int c) { return t.isEmpty() ? t : (c > 0 ? t.substring(0, 1).toUpperCase(java.util.Locale.ROOT) : t.substring(0, 1).toLowerCase(java.util.Locale.ROOT)) + t.substring(1); }

    static Dita ler(String fala) {
        String f = fala == null ? "" : fala.trim(); Matcher m = GUARDA.matcher(f); boolean g = m.find(); if (g) f = f.substring(0, m.start());
        List<String> ls = new ArrayList<>();
        for (String p : f.split("[\\s,;]+")) if (!p.isEmpty()) { String q = p.replaceAll("^[\"'«»“”]+|[.?!:\"'«»“”]+$", ""); if (q.isEmpty()) q = p; ls.add(Nome.liso(q)); }
        int n = ls.size(), junto = 0, soltas = 0;
        for (int i = 0; i < n; ) { int k = 1; for (int x = 3; x > 1; x--) if (i + x <= n && SINAIS.containsKey(String.join(" ", ls.subList(i, i + x)))) { k = x; break; } String l = String.join(" ", ls.subList(i, i + k)); junto++; if (l.length() == 1 || LETRAS.containsKey(l) || NUMEROS.containsKey(l) || l.matches("\\d+") || SINAIS.containsKey(l) || caixa(l) != 0) soltas++; i += k; }
        boolean soletra = junto > 2 && soltas >= .7 * junto; List<String> saiu = new ArrayList<>(); int modo = 0;
        for (int i = 0; i < n; ) {
            int k = 0; for (int x = 3; x > 0; x--) if (i + x <= n && SINAIS.containsKey(String.join(" ", ls.subList(i, i + x)))) { k = x; break; }
            if (k > 0) { saiu.add(SINAIS.get(String.join(" ", ls.subList(i, i + k)))); i += k; continue; }
            String l = ls.get(i); i++; int c = caixa(l);
            if (c != 0) { String u = saiu.isEmpty() ? "" : saiu.get(saiu.size() - 1); if (modo == 0 && !u.isEmpty() && u.chars().allMatch(Character::isLetter)) saiu.set(saiu.size() - 1, muda(u, c)); else modo = c; continue; }      // «M maiúsculo» é a de trás; «maiúscula M», a da frente
            if ((l.equals("em") || l.equals("letra")) && i < n && caixa(ls.get(i)) != 0) continue;
            String t = soletra || l.equals("zero") ? NUMEROS.get(l) : null; if (t == null && soletra) t = LETRAS.get(l); if (t == null) t = l;      // «Mateus@2026», que o transcritor escreve com letra grande por conta própria: grande, só com «maiúscula»
            if (modo != 0) { t = muda(t, modo); modo = 0; } saiu.add(t);
        }
        return new Dita(String.join("", saiu), g);
    }
}
