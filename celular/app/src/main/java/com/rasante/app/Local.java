package com.rasante.app;

import java.util.List;
import java.util.Map;
import java.util.Set;

/** O que dá para fazer sem internet: abrir um aplicativo pelo nome, voltar, ir para o início, ver as notificações, mudar o volume e fechar. Só o que é certo; na dúvida, nulo, e o pedido espera a internet voltar. Sem nada do Android. */
final class Local {
    private Local() {}
    private static final Set<String> SOBRA = Set.of("rasante", "por", "favor", "ai", "agora", "pode", "para", "pra", "mim", "o", "a", "os", "as", "meu", "minha", "aplicativo", "app", "do", "da", "no", "na", "de", "ei", "e"), ABRE = Set.of("abre", "abrir", "abra", "entra", "entrar", "vai", "ir", "abrindo");
    private static final Map<String, String> TECLAS = Map.ofEntries(Map.entry("volta", "voltar"), Map.entry("voltar", "voltar"), Map.entry("volte", "voltar"), Map.entry("volta uma tela", "voltar"), Map.entry("tela inicial", "inicio"), Map.entry("vai tela inicial", "inicio"), Map.entry("volta tela inicial", "inicio"), Map.entry("inicio", "inicio"), Map.entry("vai inicio", "inicio"), Map.entry("abre notificacoes", "notificacoes"), Map.entry("notificacoes", "notificacoes"), Map.entry("mostra notificacoes", "notificacoes"), Map.entry("abre recentes", "recentes"), Map.entry("aplicativos recentes", "recentes"),
        Map.entry("aumenta volume", "volumeup"), Map.entry("aumentar volume", "volumeup"), Map.entry("sobe volume", "volumeup"), Map.entry("mais alto", "volumeup"), Map.entry("diminui volume", "volumedown"), Map.entry("diminuir volume", "volumedown"), Map.entry("abaixa volume", "volumedown"), Map.entry("baixa volume", "volumedown"), Map.entry("mais baixo", "volumedown"));
    private static final Set<String> SAI = Set.of("parar", "sair", "sai", "desligar", "desliga", "fechar", "encerrar", "tchau");

    private static List<String> palavras(String t) { java.util.ArrayList<String> l = new java.util.ArrayList<>(); for (String p : Nome.liso(t).split("[^a-z0-9]+")) if (!p.isEmpty()) l.add(p); return l; }

    /** «sair», «tecla:voltar», «abrir:com.whatsapp», ou nulo. `apps`: nome escrito no ícone → pacote. */
    static String entender(String dito, Map<String, String> apps) {
        List<String> p = palavras(dito); boolean nome = !p.isEmpty() && Nome.so(p.get(0)); if (nome) p = p.subList(1, p.size()); if (nome && p.size() == 1 && SAI.contains(p.get(0))) return "sair";
        java.util.ArrayList<String> l = new java.util.ArrayList<>(); for (String x : p) if (!SOBRA.contains(x)) l.add(x); if (l.isEmpty() || l.size() > 5) return null; String t = TECLAS.get(String.join(" ", l)); if (t != null) return "tecla:" + t;
        boolean abre = ABRE.contains(l.get(0)); String quer = String.join("", abre ? l.subList(1, l.size()) : l); if (quer.length() < 2) return null; String achou = null;
        for (Map.Entry<String, String> a : apps.entrySet()) { StringBuilder n = new StringBuilder(); for (String x : palavras(a.getKey())) n.append(x); if (n.toString().equals(quer)) return "abrir:" + a.getValue(); if (abre && quer.length() >= 4 && n.toString().startsWith(quer)) { if (achou != null && !achou.equals(a.getValue())) return null; achou = a.getValue(); } }      // «abre o whats» com dois parecidos é dúvida
        return achou == null ? null : "abrir:" + achou;
    }
}
