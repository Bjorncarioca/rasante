package com.rasante.app;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** As senhas que ela quis guardar, cifradas com uma chave que mora no chip de segurança do aparelho e não sai dele. Não vão para o servidor nem para a cópia de segurança. O lugar é o pacote do aplicativo ou o site: a de um nunca vai para outro. */
final class Cofre {
    private Cofre() {}
    private static final String CHAVE = "rasante-senhas", CIFRA = "AES/GCM/NoPadding";
    private static SharedPreferences p(Context c) { return c.getSharedPreferences("senhas", Context.MODE_PRIVATE); }
    private static SecretKey chave() throws GeneralSecurityException, java.io.IOException {
        KeyStore k = KeyStore.getInstance("AndroidKeyStore"); k.load(null); if (k.getKey(CHAVE, null) instanceof SecretKey s) return s;
        KeyGenerator g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        g.init(new KeyGenParameterSpec.Builder(CHAVE, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT).setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).setKeySize(256).setUnlockedDeviceRequired(true).build()); return g.generateKey();
    }
    static boolean guardar(Context c, String lugar, String senha) {
        if (lugar.isEmpty() || senha.isEmpty()) return false;
        try { Cipher x = Cipher.getInstance(CIFRA); x.init(Cipher.ENCRYPT_MODE, chave()); x.updateAAD(lugar.getBytes(StandardCharsets.UTF_8)); byte[] b = x.doFinal(senha.getBytes(StandardCharsets.UTF_8)); return p(c).edit().putString(lugar, Base64.encodeToString(x.getIV(), Base64.NO_WRAP) + ":" + Base64.encodeToString(b, Base64.NO_WRAP)).commit(); }
        catch (GeneralSecurityException | java.io.IOException | RuntimeException e) { android.util.Log.w("Rasante", "cofre: " + e.getClass().getSimpleName()); return false; }
    }
    static String abrir(Context c, String lugar) {
        String v = lugar.isEmpty() ? null : p(c).getString(lugar, null); if (v == null) return null;
        try { String[] q = v.split(":"); Cipher x = Cipher.getInstance(CIFRA); x.init(Cipher.DECRYPT_MODE, chave(), new GCMParameterSpec(128, Base64.decode(q[0], Base64.NO_WRAP))); x.updateAAD(lugar.getBytes(StandardCharsets.UTF_8)); return new String(x.doFinal(Base64.decode(q[1], Base64.NO_WRAP)), StandardCharsets.UTF_8); }
        catch (GeneralSecurityException | java.io.IOException | RuntimeException e) { android.util.Log.w("Rasante", "cofre: " + e.getClass().getSimpleName()); return null; }
    }
    static void esquecer(Context c, String lugar) { p(c).edit().remove(lugar).commit(); }
    static java.util.Set<String> lugares(Context c) { return new java.util.TreeSet<>(p(c).getAll().keySet()); }
}
