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
        e(Nome.soAtivar("Ativar."), true, "ativar"); e(Nome.soAtivar("abre"), false, "abre"); e(Nome.soAtivar("ativar o alarme"), false, "ativar o alarme"); 
        // «Ok Google» é com o outro; e o que já começa pelo nome adianta o que demora (20/12/2026)
        for (String s : new String[]{"Ok Google", "ok, google, que horas são", "Hey Google abre o mapa", "Ei, Google", "e aí Google", "Okay google", "ok gugou toca uma música"}) e(Nome.google(s), true, s);
        for (String s : new String[]{"Rasante, ativar", "abre o Google Maps", "ok", "pesquisa no google", "o que o Google disse", "google", "ok rasante", "", "O Google Maps", "o Google", "e o Google Agenda", "ok, Google Fotos"}) e(Nome.google(s), false, s);
        for (String s : new String[]{"rasante", "Razante ati", "ei, rasante", "Ras ante ativar", "oi rasante abre"}) e(Nome.comeca(s), true, s); for (String s : new String[]{"ra", "bastante gente", "vamos de rasante", "ativar", "", "ok google", "mas antes de sair", "mais antes", "e as antes", "mês antes"}) e(Nome.comeca(s), false, s);
        // a senha falada: a mesma tabela do computador (provas/test_senha.py)
        String[][] d = {{"M maiúsculo, a, t, e, u, s, arroba, 2026 e guarda", "Mateus@2026", "1"}, {"Mateus arroba 2026.", "mateus@2026", ""}, {"maiúscula B, r, a, s, i, l, exclamação, um, dois, três", "Brasil!123", ""}, {"Minha casa azul 22", "minhacasaazul22", ""}, {"erre, o, esse, a, quatro, cinco, ponto e vírgula", "rosa45;", ""},
            {"cavalo traço branco traço 9, pode guardar", "cavalo-branco-9", "1"}, {"xis, ípsilon, zê, jogo da velha, 77", "xyz#77", ""}, {"maiúscula cavalo sete", "Cavalosete", ""}, {"Ouro Preto 1711 ponto de exclamação", "ouropreto1711!", ""}, {"e guarda", "", "1"}, {"", "", ""}};
        for (String[] s : d) { Ditada.Dita r = Ditada.ler(s[0]); e(r.senha(), s[1], s[0]); e(r.guarda(), !s[2].isEmpty(), s[0]); } for (String s : new String[]{"Não.", "deixa que eu digito", "cancela", "para"}) e(Ditada.desistiu(s), true, s); e(Ditada.desistiu("parada 7"), false, "parada 7");
        String[][] q = {{"não lembro", "desiste"}, {"Esqueci a senha.", "desiste"}, {"cancela isso", "desiste"}, {"eu mesma digito", "desiste"}, {"espera um pouco", "espera"}, {"só um minutinho", "espera"}, {"errei", "de novo"}, {"nao sei 22", ""}, {"casa azul", ""}, {"esqueci meu guarda-chuva", ""}}; for (String[] s : q) e(Ditada.ordem(s[0]), s[1], s[0]);
        e(Ditada.escrita("MinhaSenha2!"), new Ditada.Dita("MinhaSenha2!", false), "escrita"); e(Ditada.escrita("Çã.9? e guarda"), new Ditada.Dita("Çã.9?", true), "escrita e guarda"); e(Ditada.ler("Mateus@2026.").senha(), "mateus@2026", "letra grande do transcritor"); e(Ditada.ler("M maiúsculo, a, t, e., u, s, arroba., 7, 3, cinco.").senha(), "Mateus@735", "em pedaços");
        for (String s : new String[]{"apaga a senha", "coloca a senha", "tira as senhas"}) e(Ditada.sobre(s), null, s); e(Ditada.sobre("tira a senha do PDF"), new Ditada.Sobre("de", "pdf", false), "pdf"); for (String[] s : new String[][]{{"esquece a senha", "qual"}, {"esquece a senha do app", "qual"}, {"esquece todas as senhas", "todas"}, {"quais senhas você guardou?", "lista"}, {"esquece a senha do Instagram", "de"}}) e(Ditada.sobre(s[0]).que(), s[1], s[0]);
        e(Local.entender("Rasante, parar", Map.of()), "sair", "sair com a senha em aberto");
        System.out.println(ruins == 0 ? "OK" : ruins + " errados"); System.exit(ruins);
    }
}
