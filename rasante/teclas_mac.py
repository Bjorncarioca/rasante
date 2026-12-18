"""As teclas do Mac. O Rasante inteiro fala a língua de teclas do Windows («Ctrl+S», «Alt+Left», «Win+D»); aqui cada uma vira a do Mac. Só contas: nada da Apple, para se provar em qualquer computador."""
CODIGO = {"a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9, "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "o": 31, "u": 32, "i": 34, "p": 35, "l": 37, "j": 38, "k": 40, "n": 45, "m": 46,
          "1": 18, "2": 19, "3": 20, "4": 21, "5": 23, "6": 22, "7": 26, "8": 28, "9": 25, "0": 29, "=": 24, "mais": 24, "-": 27, "menos": 27, "[": 33, "]": 30, ",": 43, ".": 47, "/": 44,
          "enter": 36, "return": 36, "tab": 48, "space": 49, "espaco": 49, "backspace": 51, "esc": 53, "delete": 117, "home": 115, "end": 119, "pageup": 116, "pagedown": 121, "left": 123, "right": 124, "down": 125, "up": 126,
          "f1": 122, "f2": 120, "f3": 99, "f4": 118, "f5": 96, "f6": 97, "f7": 98, "f8": 100, "f9": 101, "f10": 109, "f11": 103, "f12": 111}
CMD, SHIFT, ALT, CTRL = 1 << 20, 1 << 17, 1 << 19, 1 << 18
MODO = {"ctrl": CMD, "cmd": CMD, "win": CMD, "shift": SHIFT, "alt": ALT}
# o que não é só trocar Ctrl por Command. Nestas, «ctrl» à direita é o Control do Mac
TROCA = {"alt+left": "cmd+[", "alt+right": "cmd+]", "f5": "cmd+r", "ctrl+f5": "cmd+shift+r", "ctrl+home": "cmd+up", "ctrl+end": "cmd+down", "home": "cmd+left", "end": "cmd+right", "alt+f4": "cmd+q", "win+l": "cmd+ctrl+q", "win+d": "cmd+f3", "f11": "cmd+ctrl+f", "win+up": "cmd+ctrl+f", "alt+tab": "cmd+tab",
         "ctrl+tab": "ctrl+tab", "ctrl+shift+tab": "ctrl+shift+tab", "ctrl+y": "cmd+shift+z", "ctrl+h": "cmd+y", "ctrl+left": "alt+left", "ctrl+right": "alt+right", "ctrl+backspace": "alt+backspace", "win": "cmd+space", "win+s": "cmd+space", "win+e": "", "win+r": "", "ctrl+shift+n": "cmd+shift+n"}
# fecham o programa, a sessão, ou apagam de vez: só a pessoa
PROIBIDAS = {"alt+f4", "win+l", "ctrl+alt+delete", "ctrl+shift+esc", "shift+delete", "win+r", "cmd+q", "ctrl+q", "cmd+ctrl+q", "cmd+alt+esc", "cmd+shift+q", "ctrl+shift+q", "cmd+backspace", "cmd+shift+backspace", "cmd+alt+shift+q"}
ORDEM, MESMA = ["cmd", "ctrl", "win", "alt", "shift"], {"control": "ctrl", "escape": "esc", "del": "delete", "espaço": "space", "command": "cmd", "option": "alt", "opt": "alt"}


def combinacao(texto, mandado=False):
    """«Ctrl+S» → (código da tecla, Command). Tecla que não conheço, ou combinação que fecha, sai ou apaga: None, e nada é apertado."""
    p = [MESMA.get(y, y) for x in str(texto).replace("++", "+mais").split("+") if (y := x.strip().lower())]
    if not p:
        return None
    chave = "+".join(sorted(p[:-1], key=lambda x: ORDEM.index(x) if x in ORDEM else 9) + p[-1:])
    if chave in PROIBIDAS and not mandado:
        return None
    modo = MODO
    if chave in TROCA:
        chave, modo = TROCA[chave], {**MODO, "ctrl": CTRL}
    *antes, ultima = chave.split("+") if chave else [""]
    if ultima not in CODIGO or any(x not in modo for x in antes):
        return None
    marcas = 0
    for x in antes:
        marcas |= modo[x]
    return CODIGO[ultima], marcas
