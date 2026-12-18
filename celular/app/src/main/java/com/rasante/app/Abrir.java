package com.rasante.app;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;

/** O toque no ícone (ou a tecla lateral): chama o Rasante e some na hora, para a pessoa continuar onde estava. Já aberto, fecha. */
public class Abrir extends Activity {
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b); boolean t = Guarda.teste(this); String pedido = t ? getIntent().getStringExtra("pedido") : null, gravada = t ? getIntent().getStringExtra("gravada") : null;
        String j = t ? getIntent().getStringExtra("jeito") : null; if (j != null) for (String x : j.split(",")) Guarda.p(this).edit().putBoolean(x.split("=")[0], x.endsWith("=true")).commit();      // para as provas
        String chegada = t ? getIntent().getStringExtra("chegada") : null;
        if (chegada != null || pedido == null && !Guarda.p(this).getBoolean("chegada_vista", false) && !Guarda.pareado(this)) { if (Sessao.aberta) Sessao.fechar(this, ""); startActivity(new Intent(this, Chegada.class).putExtra("so", chegada).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }      // a primeira vez: quem recebe é a ave
        else if (!Guarda.pareado(this) || !Guarda.ouve(this) || !Guarda.ligaSozinho(this) && Piloto.eu == null) startActivity(new Intent(this, Painel.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        else if (getIntent().getBooleanExtra("vigiar", false)) { if (!Sessao.aberta) startForegroundService(new Intent(this, Sessao.class).putExtra("vigiar", true).putExtra("gravada", gravada)); }
        else if (Sessao.aberta && pedido == null) Sessao.fechar(this, "");
        else startForegroundService(new Intent(this, Sessao.class).putExtra("pedido", pedido).putExtra("gravada", gravada));
        finish(); overridePendingTransition(0, 0);
    }
}
