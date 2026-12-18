package com.rasante.app;

/** O som em números, sem nada do Android: as contas são as mesmas do computador (o «wespeaker» do onnx-asr), para a voz cadastrada lá valer aqui. */
final class Som {
    private Som() {}
    static final int HZ = 16000, N = 512, QUADRO = 400, PULO = 160, FAIXAS = 80;
    private static final float[] JANELA = new float[QUADRO]; private static final double[] COS = new double[N / 2], SEN = new double[N / 2];
    static { for (int i = 0; i < QUADRO; i++) JANELA[i] = (float) (.54 - .46 * Math.cos(2 * Math.PI * i / (QUADRO - 1))); for (int i = 0; i < N / 2; i++) { COS[i] = Math.cos(2 * Math.PI * i / N); SEN[i] = -Math.sin(2 * Math.PI * i / N); } }

    static float[] flutua(short[] q, int n) { float[] x = new float[n]; for (int i = 0; i < n; i++) x[i] = q[i] / 32768f; return x; }

    /** Só o miolo falado: o silêncio das pontas não é voz de ninguém. */
    static float[] aparar(float[] x) {
        if (x.length < 3200) return x;
        int n = x.length / 320, folga = 1600, de = -1, ate = -1; double[] e = new double[n]; for (int i = 0; i < n; i++) { double s = 0; for (int k = 0; k < 320; k++) s += (double) x[i * 320 + k] * x[i * 320 + k]; e[i] = Math.sqrt(s / 320); }
        double[] o = e.clone(); java.util.Arrays.sort(o); double p = .9 * (n - 1); int b = (int) p; double alto = .25 * (o[b] + (b + 1 < n ? (p - b) * (o[b + 1] - o[b]) : 0));
        for (int i = 0; i < n; i++) if (e[i] > alto) { if (de < 0) de = i; ate = i; }
        return de < 0 ? x : java.util.Arrays.copyOfRange(x, Math.max(0, de * 320 - folga), Math.min(x.length, ate * 320 + 320 + folga));
    }

    /** As faixas de energia de cada 10 ms, já sem a média do trecho: [quadros][80]. `mel`: 257 por 80. */
    static float[][] faixas(float[] x, float[] mel) {
        int t = Math.max(0, 1 + (x.length - QUADRO) / PULO); float[][] f = new float[t][FAIXAS]; double[] re = new double[N], im = new double[N]; double[] media = new double[FAIXAS];
        for (int i = 0; i < t; i++) {
            double m = 0; for (int k = 0; k < QUADRO; k++) m += x[i * PULO + k]; m /= QUADRO; java.util.Arrays.fill(re, 0); java.util.Arrays.fill(im, 0);
            for (int k = QUADRO - 1; k >= 0; k--) { double v = x[i * PULO + k] - m, a = x[i * PULO + Math.max(0, k - 1)] - m; re[k] = (v - .97 * a) * JANELA[k]; }
            fft(re, im);
            for (int b = 0; b < FAIXAS; b++) { double s = 0; for (int k = 0; k <= N / 2; k++) { float w = mel[k * FAIXAS + b]; if (w != 0) s += (re[k] * re[k] + im[k] * im[k]) * w; } f[i][b] = (float) Math.log(Math.max(s, 1.1920929e-7)); media[b] += f[i][b]; }
        }
        for (int b = 0; b < FAIXAS; b++) { float q = (float) (media[b] / Math.max(1, t)); for (int i = 0; i < t; i++) f[i][b] -= q; }
        return f;
    }

    private static void fft(double[] re, double[] im) {
        for (int i = 1, j = 0; i < N; i++) { int b = N >> 1; for (; (j & b) != 0; b >>= 1) j ^= b; j ^= b; if (i < j) { double z = re[i]; re[i] = re[j]; re[j] = z; z = im[i]; im[i] = im[j]; im[j] = z; } }
        for (int l = 2; l <= N; l <<= 1) for (int i = 0, p = N / l; i < N; i += l) for (int k = 0; k < l / 2; k++) { int a = i + k, b = a + l / 2; double c = COS[k * p], s = SEN[k * p], r = re[b] * c - im[b] * s, q = re[b] * s + im[b] * c; re[b] = re[a] - r; im[b] = im[a] - q; re[a] += r; im[a] += q; }
    }
}
