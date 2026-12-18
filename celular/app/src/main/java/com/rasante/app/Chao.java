package com.rasante.app;

/** O que é silêncio NESTE lugar, agora: o ponto mais baixo do som nos últimos dois segundos. Entre uma palavra e outra a voz some, e o que sobra é o ronco do carro, a rua, o ventilador.
    Antes o chão só aprendia quando já estava em silêncio: quem abrisse o Rasante no barulho nunca tinha a frase dada por terminada (16/12/2026, uso real, duas vezes). Sem nada do Android. */
final class Chao {
    private final double[] ultimos; private int i, n; private double liso = -1; volatile double altura = 250;
    /** `porSegundo`: quantas medidas chegam por segundo. */
    Chao(int porSegundo) { ultimos = new double[2 * porSegundo]; }
    void ouvir(double v) { liso = liso < 0 ? v : liso + (v - liso) * Math.min(1, 8.0 / ultimos.length * 2.5); ultimos[i] = liso; i = (i + 1) % ultimos.length; if (n < ultimos.length) n++; double m = Double.MAX_VALUE; for (int k = 0; k < n; k++) m = Math.min(m, ultimos[k]); altura = m; }
    /** O som de agora, já sem os picos de um vigésimo de segundo: num ronco que oscila, um quadro alto não é fala. */
    double agora() { return liso; }
    /** Daqui para cima é som de alguém. Em lugar barulhento a voz sobra menos sobre o fundo. */
    double limite() { return Math.max(260, altura * (altura < 200 ? 2.6 : altura < 600 ? 2.1 : 1.6)); }
}
