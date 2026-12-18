package com.rasante.app;

import android.app.PendingIntent;
import android.content.Intent;
import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;

/** O botão na aba de atalhos do Android. */
public class Azulejo extends TileService {
    @Override public void onStartListening() { Tile t = getQsTile(); if (t != null) { t.setState(Sessao.aberta ? Tile.STATE_ACTIVE : Tile.STATE_INACTIVE); t.updateTile(); } }
    @Override public void onClick() { startActivityAndCollapse(PendingIntent.getActivity(this, 1, new Intent(this, Abrir.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE)); }
}
