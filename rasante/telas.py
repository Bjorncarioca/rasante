"""O que as telas têm em comum."""
import time
from PIL import ImageChops, ImageStat

LARGURA_IA = 1280                                             # a foto que a IA cuidadosa recebe; os pontos dela são sempre nesta escala


def mudou(a, b, limiar=1.2, fino=False):
    """Duas miniaturas são de telas diferentes? `fino`: vale também a mudança num cantinho (um dígito no visor da calculadora), que some na média da tela inteira. O cursor de texto piscando não conta."""
    if a is None or b is None or a.size != b.size:
        return True
    d = ImageChops.difference(a, b)
    return ImageStat.Stat(d).mean[0] > limiar or fino and d.reduce((10, 10)).getextrema()[1] > 12 * limiar


def quanto(a, b):
    """Que parte da tela está se mexendo, de 0 a 1: o retângulo em volta de tudo o que mudou. Separa o vídeo (grande) da rodinha de carregar (pequena)."""
    if a.size != b.size:
        return 1.0
    c = ImageChops.difference(a, b).point(lambda v: 255 if v > 16 else 0).getbbox(); return (c[2] - c[0]) * (c[3] - c[1]) / (a.size[0] * a.size[1]) if c else 0.0


def vazia(m):
    """A página ainda está em branco? Olha o miolo da miniatura: o alto (abas e endereço) e o pé (barra do Windows) têm sempre alguma coisa."""
    l, a = m.size; return ImageStat.Stat(m.crop((round(l * .04), round(a * .18), round(l * .96), round(a * .92)))).stddev[0] < 2


def assentada(quadro, base, espera_mudar, maximo, passo=.06, idade=0.0, calmou=None, largar=lambda: False):
    """(foto, miniatura) com a tela parada. `base`: a miniatura de antes da última ação, para esperar até `espera_mudar` ela fazer efeito; `maximo`: até quanto esperar a tela parar de se mexer.
    Trocou de página? Então um quadro igual ao outro não basta, nem página em branco: a IA olharia uma tela pela metade e gastaria uma volta inteira só para dizer «esperar».
    `passo` é o compasso: o tempo que a foto leva já conta. `calmou(desde quando)` é chamada assim que a tela para; com None, se ela volta a mexer: dali em diante já dá para ler os botões, em vez de esperar o fim (19/12/2026). `largar()`: ela mandou parar; devolve o que houver, na hora."""
    t0 = vez = time.perf_counter(); j, ant = quadro(idade)

    def outro():
        nonlocal vez
        time.sleep(max(.004, passo - (time.perf_counter() - vez))); vez = time.perf_counter(); return quadro()
    while base is not None and not mudou(base, ant, .35, fino=True) and time.perf_counter() - t0 < espera_mudar and not largar():
        j, ant = outro()
    nova, iguais, parou = base is not None and mudou(base, ant), 0, vez
    while time.perf_counter() - t0 < maximo and not largar():
        j, m = outro(); mexeu = mudou(ant, m, .35); antes, iguais = iguais, 0 if mexeu else iguais + 1; ant = m; parou = vez if mexeu else parou
        nova = nova or base is not None and mudou(base, m)
        if calmou and (iguais == 1 or mexeu and antes):
            calmou(None if mexeu else parou)
        if iguais >= (3 if nova else 1) and not (nova and vazia(m)):
            break
    return j, ant


def trocou(quadro, base, espera=.3):
    """A página é outra, e não só um cantinho dela? Um botão que afunda também muda a tela, mas ainda é a de antes."""
    t0 = time.perf_counter()
    while not (foi := mudou(base, quadro()[1])) and time.perf_counter() - t0 < espera:
        time.sleep(.04)
    return foi


def aguardar(quadro, base, minimo=1.0, largar=lambda: False, passo=.08):
    """A IA disse que a tela está carregando: espera AQUI, em vez de perguntar a ela de segundo em segundo (uso real de 17/12/2026: 69 de 150 ações eram «esperei», uns 2,7 s cada uma).
    Volta assim que a tela muda e assenta. Nada mudou em `minimo`? Volta também. Verdadeiro = mudou em relação a `base`, a tela que a IA viu."""
    t0 = time.perf_counter(); ant, viu, calma, grande = quadro()[1], False, t0, t0
    while not largar():
        time.sleep(passo); m = quadro()[1]; t = time.perf_counter()
        if mudou(ant, m, .35, fino=True):
            calma = t
        if quanto(ant, m) > .08:
            grande = t
        ant = m; viu = viu or base is None or mudou(base, m, .35, fino=True)
        if not viu:
            if t - t0 >= minimo:
                return False
        elif t - calma >= .24 and not vazia(m):                # parou de mexer, e há o que ver
            return True
        elif t - t0 >= (2 if t - grande < .5 else 4):      # vídeo ou animação grande não para nunca: dois segundos bastam. Uma rodinha girando num canto ainda é carregamento: até quatro
            return True
    return viu
