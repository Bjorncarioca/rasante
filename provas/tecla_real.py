"""Aperta uma combinação no teclado do computador, como uma pessoa.   python provas/tecla_real.py "Control+Alt+Shift+F8" """
import ctypes, sys, time
VK = {"Control": 0x11, "Alt": 0x12, "Shift": 0x10, "Super": 0x5B, "Space": 0x20, "Return": 0x0D, "Escape": 0x1B, **{f"F{i}": 0x6F + i for i in range(1, 25)}, **{c: ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}}
k = [VK[x] for x in sys.argv[1].split("+")]
for v in k: ctypes.windll.user32.keybd_event(v, 0, 0, 0); time.sleep(.03)
for v in reversed(k): ctypes.windll.user32.keybd_event(v, 0, 2, 0); time.sleep(.03)
