package com.rasante.app;

import java.text.Normalizer;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** «Rasante, ativar»: as mesmas regras do computador, sem nada do Android. */
final class Nome {
    private Nome() {}
    private static final Pattern PALAVRA = Pattern.compile("[\\p{L}\\p{N}]+"), NOME = Pattern.compile("(?:h|r|rr|g|c|k|b|v|m|d|l|p)?[ae]?r{0,2}[aei]?[sz]{1,2}ant(?:e|i|ey|es|y)");
    private static final Set<String> ANTES = Set.of("ei", "oi", "ola", "hey", "o", "ai", "e", "ok", "opa", "fala"), ATIVA = Set.of("ativar", "ativa", "ative", "ativo", "ativado", "ativada", "ativou", "acorda", "acordar", "acorde", "liga", "ligar", "ligue", "abre", "abrir", "abra", "comeca", "comecar", "inicia", "iniciar"), LEVA = Set.of("ativar", "ativa", "ative", "ativo", "ativado", "ativada", "ativou", "acorda", "acordar", "acorde"), GENTIL = Set.of("por", "favor", "agora", "ja", "pode", "ai", "obrigado", "obrigada", "valeu", "ta", "bom");
    static String liso(String t) { return Normalizer.normalize(t, Normalizer.Form.NFKD).replaceAll("\\p{M}", "").toLowerCase(Locale.ROOT); }

    /** Só o nome, e mais nada. */
    static boolean so(String t) { return NOME.matcher(liso(t).replaceAll("[^a-z0-9]+", "")).matches(); }

    private static final Pattern GOOGLE = Pattern.compile("^\\W*(?:(?:e|ai|o)\\W+)?(?:ok|okay|okey|oquei|hey|ei|oi|ola|alo|e\\W+ai)\\W+(?:google|gugol|gugou|gugo)\\b(?!\\W+(?:maps|agenda|calendario|drive|fotos?|play|chrome|tradutor|translate|docs|documentos|planilhas|sheets|meet|earth|lens|pay|wallet|carteira|home|noticias|news|keep|tv|one|gemini)\\b).*", Pattern.DOTALL);
    /** «Ok Google, que horas são»: não é comigo (Castro, 20/12/2026: os dois se atrapalhavam). «O Google Maps», resposta a «qual aplicativo?», é. */
    static boolean google(String t) { return GOOGLE.matcher(liso(t)).matches(); }

    private static final Set<String> ANTES_DE = Set.of("mas", "mais", "as", "das", "pras", "vez", "mes", "dez", "paz", "gas", "les");      // «mas antes…» colado dá «masantes», que parece o nome mal escrito
    /** O que já saiu escrito começa pelo nome? Ainda falta o «ativar», mas já vale ir adiantando. */
    static boolean comeca(String t) {
        java.util.ArrayList<String> p = new java.util.ArrayList<>(); Matcher m = PALAVRA.matcher(t); while (m.find() && p.size() < 4) p.add(liso(m.group())); int i = 0; while (i < p.size() && i < 2 && ANTES.contains(p.get(i))) i++;
        return i < p.size() && NOME.matcher(p.get(i)).matches() || i + 1 < p.size() && !ANTES_DE.contains(p.get(i)) && NOME.matcher(p.get(i) + p.get(i + 1)).matches();
    }

    /** Com a conversa dos outros por cima, às vezes só o «ativar» sobra escrito. Sozinho, e na voz dela, é o chamado: ninguém diz essa palavra solta. */
    static boolean soAtivar(String t) { return Set.of("ativar", "ativa", "ative", "ativado", "ativou").contains(liso(t).replaceAll("[^a-z0-9]+", "")); }

    /** «…e aí ela falou que ia. Rasante, ativar. Pois é…»: o nome e o «ativar», juntos, no meio da conversa dos outros. */
    static boolean noMeio(String t) { Matcher m = PALAVRA.matcher(t); while (m.find()) if (chamou(t.substring(m.start())) != null) return true; return false; }

    /** Nulo: não me chamaram. Texto: chamaram, e este é o pedido que veio junto («Rasante, ativar, abre o Maps» → «abre o Maps»; vazio: só abrir). */
    static String chamou(String t) {
        java.util.ArrayList<String> p = new java.util.ArrayList<>(); java.util.ArrayList<Integer> fim = new java.util.ArrayList<>(); Matcher m = PALAVRA.matcher(t); while (m.find()) { p.add(liso(m.group())); fim.add(m.end()); }
        int i = 0; while (i < p.size() && i < 2 && ANTES.contains(p.get(i))) i++; int n = 0; if (i < p.size() && NOME.matcher(p.get(i)).matches()) n = 1; else if (i + 1 < p.size() && NOME.matcher(p.get(i) + p.get(i + 1)).matches()) n = 2;
        int k = i + n; if (n == 0 || k >= p.size()) return null; if (p.get(k).equals("a") && k + 1 < p.size()) k++;      // «Rasante a ativar» é o que às vezes se escreve
        if (!ATIVA.contains(p.get(k))) return null; boolean so = true; for (int j = k + 1; j < p.size(); j++) so &= GENTIL.contains(p.get(j)); if (so) return "";
        return LEVA.contains(p.get(k)) ? t.substring(fim.get(k)).replaceFirst("^[\\s,.;:!?…-]+", "") : null;      // «Rasante, abre o Maps» sem ativar antes não é ordem de abrir
    }
}
