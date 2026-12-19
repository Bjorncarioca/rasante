package com.rasante.app;

import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.net.Uri;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.OutputStream;

/** As imagens que a ave cria: guardadas na galeria, no álbum Rasante, e mostradas na tela numa cópia leve. Não precisa de permissão: cada aplicativo cria e lê as suas. */
final class Galeria {
    private Galeria() { }

    static Uri guardar(Context c, byte[] b, String mime, String nome) throws IOException {
        ContentResolver r = c.getContentResolver(); ContentValues v = new ContentValues();
        v.put(MediaStore.MediaColumns.DISPLAY_NAME, nome); v.put(MediaStore.MediaColumns.MIME_TYPE, mime); v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/Rasante"); v.put(MediaStore.MediaColumns.IS_PENDING, 1);
        Uri u = r.insert(MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY), v); if (u == null) throw new IOException("a galeria não abriu");
        try (OutputStream s = r.openOutputStream(u)) { if (s == null) throw new IOException("a galeria não abriu"); s.write(b); } catch (IOException | RuntimeException e) { r.delete(u, null, null); throw e; }      // celular cheio: não deixa um arquivo pela metade
        v.clear(); v.put(MediaStore.MediaColumns.IS_PENDING, 0); r.update(u, v, null, null); return u;
    }

    /** A cópia que a folha da ave mostra: até `lado` pontos. A inteira já está na galeria. */
    static String leve(byte[] b, int lado) throws IOException {
        BitmapFactory.Options o = new BitmapFactory.Options(); o.inJustDecodeBounds = true; BitmapFactory.decodeByteArray(b, 0, b.length, o); if (o.outWidth <= 0) throw new IOException("não é uma imagem");
        o.inJustDecodeBounds = false; o.inSampleSize = Math.max(1, Integer.highestOneBit(Math.max(1, Math.max(o.outWidth, o.outHeight) / lado))); Bitmap m = BitmapFactory.decodeByteArray(b, 0, b.length, o); if (m == null) throw new IOException("não é uma imagem");
        ByteArrayOutputStream s = new ByteArrayOutputStream(); m.compress(Bitmap.CompressFormat.JPEG, 85, s); m.recycle(); return "data:image/jpeg;base64," + Base64.encodeToString(s.toByteArray(), Base64.NO_WRAP);
    }

    static Intent ver(Uri u, String mime) { return new Intent(Intent.ACTION_VIEW).setDataAndType(u, mime).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK); }
    static Intent mandar(Context c, Uri u, String mime) {
        Intent i = new Intent(Intent.ACTION_SEND).setType(mime).putExtra(Intent.EXTRA_STREAM, u).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION); i.setClipData(android.content.ClipData.newUri(c.getContentResolver(), "Imagem", u));
        return Intent.createChooser(i, "Compartilhar").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_GRANT_READ_URI_PERMISSION);
    }
}
