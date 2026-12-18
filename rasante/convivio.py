"""O Galdur Transcript e o Rasante usam o mesmo microfone. Enquanto ele dita no Transcript, o Rasante não ouve: o ditado não é pedido. O Transcript acende um aviso do Windows com este nome ao começar a gravar e apaga ao parar."""
import ctypes, os
from ctypes import wintypes as w

AVISO = "Local\\GaldurTranscript.gravando"
if os.name == "nt":
    k32 = ctypes.WinDLL("kernel32", use_last_error=True); k32.OpenEventW.restype = w.HANDLE; k32.OpenEventW.argtypes = (w.DWORD, w.BOOL, w.LPCWSTR); k32.WaitForSingleObject.argtypes = (w.HANDLE, w.DWORD); k32.CloseHandle.argtypes = (w.HANDLE,)


def ditando(aviso=AVISO):
    """Há um ditado em andamento no Transcript? (Custa uns 5 milésimos de milésimo.)"""
    if os.name != "nt":
        return False
    h = k32.OpenEventW(0x00100000, False, aviso)
    if not h:
        return False
    try:
        return k32.WaitForSingleObject(h, 0) == 0
    finally:
        k32.CloseHandle(h)


def tela_cheia():
    """Ela está apresentando, num jogo ou num filme em tela cheia? Rotina com hora marcada espera."""
    if os.name != "nt":
        return False
    v = ctypes.c_int(5); return ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(v)) == 0 and v.value in (2, 3, 4)      # ocupado, tela cheia exclusiva, modo de apresentação
