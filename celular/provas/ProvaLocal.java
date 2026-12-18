package com.rasante.app;

import java.util.LinkedHashMap;
import java.util.Map;

/** O nome e o que se faz sem internet, sem Android.   javac -d S Nome.java Local.java ProvaLocal.java && java -cp S com.rasante.app.ProvaLocal */
public class ProvaLocal {
    static int ruins; static void e(Object a, Object b, String de) { if (!java.util.Objects.equals(a, b)) { ruins++; System.out.println("ERRADO " + de + ": " + a + " (era " + b + ")"); } }
    public static void main(String[] x) {
        Map<String, String> a = new LinkedHashMap<>(); a.put("WhatsApp", "com.whatsapp"); a.put("WhatsApp Business", "com.whatsapp.w4b"); a.put("Gmail", "gm"); a.put("Configurações", "cfg"); a.put("Samsung Notes", "notes"); a.put("Uber", "uber"); a.put("Mercado Livre", "ml"); a.put("Mercado Pago", "mp");
        String[][] c = {{"abre o WhatsApp", "abrir:com.whatsapp"}, {"Rasante, abre o Gmail por favor", "abrir:gm"}, {"WhatsApp", "abrir:com.whatsapp"}, {"abre as configurações", "abrir:cfg"}, {"abre o mercado livre", "abrir:ml"}, {"abre o mercado", null}, {"abre o samsung", "abrir:notes"}, {"volta", "tecla:voltar"}, {"tela inicial", "tecla:inicio"}, {"vai para a tela inicial", "tecla:inicio"}, {"abre as notificações", "tecla:notificacoes"}, {"aumenta o volume", "tecla:volumeup"}, {"Rasante, parar", "sair"}, {"parar", null},
            {"manda mensagem para a Ana no WhatsApp", null}, {"paga o boleto no mercado pago", null}, {"abre o WhatsApp e manda oi para a Ana", null}, {"apaga tudo", null}, {"", null}, {"abre", null}, {"volta a fita", null}};
        for (String[] q : c) e(Local.entender(q[0], a), q[1], q[0]);
        for (String s : new String[]{"pois é, e aí ela foi. Rasante ativar", "muito caro razante ativa", "Rasante, ativar"}) e(Nome.noMeio(s), true, s); for (String s : new String[]{"vamos ativar o rasante amanhã", "bastante gente ativa", "", "o voo foi rasante e ativo", "rasante abre o maps"}) e(Nome.noMeio(s), false, s);
        e(Nome.soAtivar("Ativar."), true, "ativar"); e(Nome.soAtivar("abre"), false, "abre"); e(Nome.soAtivar("ativar o alarme"), false, "ativar o alarme"); System.out.println(ruins == 0 ? "OK" : ruins + " errados"); System.exit(ruins);
    }
}
