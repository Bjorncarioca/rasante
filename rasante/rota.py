"""O caminho do cursor. Dois voos: o RÁPIDO, um rasante que mergulha e nivela em até 0,28 s, para quando ela está esperando a primeira ação; e o CALMO, um deslize com balanço leve, em até 0,36 s (era 0,85 até 19/12/2026: numa tarefa de dez cliques, cinco segundos só de passeio), para as etapas seguintes.
Nunca um pulo: até o salto mais curto é um caminho. Só conta; não mexe em nada."""
import math


def duracao(x0, y0, x1, y1, velocidade=1.0, calma=False):
    """Segundos do voo. `velocidade` 0,4 (devagar) a 3 (rápido)."""
    d = math.hypot(x1 - x0, y1 - y0)
    return 0.0 if d < 3 else (min(.36, .10 + .0075 * math.sqrt(d)) if calma else min(.28, .06 + .0065 * math.sqrt(d))) / max(.4, min(3.0, velocidade))


def rota(x0, y0, x1, y1, velocidade=1.0, quadros=120, calma=False):
    """[(segundos desde a saída, x, y)], terminando EXATAMENTE em (x1, y1). Rápido: o ponto de controle fica abaixo da linha reta. Calmo: arco menor e um balanço de lado que morre antes da chegada."""
    t = duracao(x0, y0, x1, y1, velocidade, calma); n = max(1, round(t * quadros)); d = math.hypot(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + min(90, d * .14) * (.55 if calma else 1); nx, ny = (-(y1 - y0) / d, (x1 - x0) / d) if d else (0, 0); balanco = min(22, d * .035) if calma else 0
    pontos = []
    for i in range(1, n + 1):
        u = i / n; s = u * u * u * (u * (6 * u - 15) + 10) if calma else u * u * (3 - 2 * u)      # sai e chega devagar
        b = balanco * math.sin(2 * math.pi * s) * (1 - s)
        pontos.append((t * u, (1 - s) ** 2 * x0 + 2 * (1 - s) * s * cx + s * s * x1 + nx * b, (1 - s) ** 2 * y0 + 2 * (1 - s) * s * cy + s * s * y1 + ny * b))
    pontos[-1] = (t, x1, y1)
    return pontos


def resumo(pontos, x0, y0, n=20):
    """O mesmo caminho em poucos pontos, [instante de 0 a 1, x, y], para a camada desenhar a ave por cima do mouse de verdade."""
    t = pontos[-1][0] or 1; passo = max(1, math.ceil(len(pontos) / n)); p = pontos[passo - 1:-1:passo] + [pontos[-1]]
    return [[0, x0, y0], *([round(a / t, 4), round(x, 1), round(y, 1)] for a, x, y in p)]


def desenho(forma, cx, cy, l, a, area):
    """De «o centro e o tamanho do alvo», como a IA diz, para o que a camada desenha: {x, y, l, a} a partir do canto (na seta, da cauda até a ponta). A seta chega por baixo, ou por cima se não couber, sem tampar o alvo."""
    if forma == "circulo":
        l, a = max(44, l + 18), max(36, a + 14)
    if forma == "seta":
        baixo = cy + a / 2 + 90 < area[3]; ponta = cy + (a / 2 + 6) * (1 if baixo else -1); lado = 1 if cx - 100 > area[0] else -1
        return {"x": round(cx - 95 * lado), "y": round(ponta + (78 if baixo else -78)), "l": 95 * lado, "a": -78 if baixo else 78}
    return {"x": round(cx - l / 2), "y": round(cy - a / 2), "l": round(l), "a": round(a)}
