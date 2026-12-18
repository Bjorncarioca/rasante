package com.rasante.app;

import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.provider.Settings;
import android.Manifest;
import java.util.LinkedHashSet;
import java.util.Set;

/** O que fica guardado no aparelho (o endereço do servidor e a senha deste aparelho) e o interruptor do acesso à tela. */
final class Guarda {
    private Guarda() {}

    static SharedPreferences p(Context c) { return c.getSharedPreferences("rasante", Context.MODE_PRIVATE); }
    static String servidor(Context c) { return p(c).getString("servidor", ""); }
    static String senha(Context c) { return p(c).getString("senha", ""); }
    static boolean pareado(Context c) { return !servidor(c).isEmpty() && !senha(c).isEmpty(); }
    static boolean ouve(Context c) { return c.checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED; }
    static boolean ligaSozinho(Context c) { return c.checkSelfPermission(Manifest.permission.WRITE_SECURE_SETTINGS) == PackageManager.PERMISSION_GRANTED; }

    /** Só a voz cadastrada manda nele; ligado de fábrica, e só vale depois de haver uma voz cadastrada. */
    static boolean soEu(Context c) { return p(c).getBoolean("so_eu", true); }

    /** Como ela quer que ele trabalhe. Fica no aparelho; o servidor recebe a cada abertura. */
    static final String[] JEITOS = {"rascunho", "falar", "chamar"};
    static boolean jeito(Context c, String qual) { return p(c).getBoolean("jeito_" + qual, qual.equals("falar")); }

    /** Versão de teste: só nela um pedido pode chegar escrito por fora, ou uma fala gravada no lugar do microfone. Na de verdade, outro aplicativo não manda nada aqui. */
    static boolean teste(Context c) { return (c.getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0; }

    private static Set<String> ligados(Context c) {
        Set<String> r = new LinkedHashSet<>(); String s = Settings.Secure.getString(c.getContentResolver(), Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES);
        if (s != null) for (String x : s.split(":")) if (!x.isEmpty() && !x.equals("null")) r.add(x);
        return r;
    }

    /** Consta ligado, mas o Android não ligou: depois de uma atualização ou de um encerramento à força ele marca o serviço como
     *  travado e só religa quando o ajuste muda. Gravar o mesmo valor não muda nada: a ave sumiu depois da atualização automática
     *  de 18/12/2026 (S24 FE, «Crashed services»), e desligar e religar resolveu. */
    static boolean travado(Context c) {
        if (Piloto.eu != null || !ligaSozinho(c)) return false;
        Set<String> l = ligados(c); return l.contains(new ComponentName(c, Piloto.class).flattenToString()) || l.contains(new ComponentName(c, Piloto.class).flattenToShortString());
    }

    /** Liga ou desliga só o nosso acesso à tela; o de qualquer outro aplicativo fica como está. Falso: não temos permissão, e quem liga é a pessoa. */
    static boolean acesso(Context c, boolean sim) {
        if (!ligaSozinho(c)) return false;
        String nos = new ComponentName(c, Piloto.class).flattenToString(), curto = new ComponentName(c, Piloto.class).flattenToShortString(); Set<String> l = ligados(c); l.remove(nos); l.remove(curto);
        if (sim) l.add(nos);
        Settings.Secure.putString(c.getContentResolver(), Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES, String.join(":", l));
        Settings.Secure.putInt(c.getContentResolver(), Settings.Secure.ACCESSIBILITY_ENABLED, l.isEmpty() ? 0 : 1);
        return true;
    }
}
