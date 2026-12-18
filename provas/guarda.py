"""As provas de tela mexem no mouse e no teclado de verdade: não rodam se há gente usando a máquina. O último toque da rodada anterior fica carimbado, para não ser confundido com uma pessoa."""
import atexit, ctypes, os, subprocess, sys, tempfile

CARIMBO = os.path.join(tempfile.gettempdir(), "rasante-ultimo-toque.txt")


class _Parada(ctypes.Structure):
    _fields_ = [("s", ctypes.c_uint), ("t", ctypes.c_uint)]


def _ultimo():
    p = _Parada(8, 0); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(p))
    return p.t


def parada():
    """Segundos desde o último toque de uma pessoa."""
    t, nosso = _ultimo(), int(open(CARIMBO).read()) if os.path.exists(CARIMBO) else 0
    return 9999 if abs(t - nosso) < 300 else (ctypes.windll.kernel32.GetTickCount() - t) / 1000


SOM = r"""
Add-Type @'
using System; using System.Runtime.InteropServices;
[Guid("BCDE0395-E52F-467C-8E3D-C4579291692E"), ComImport] class Enumera {}
[Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IEnumera { int a(); int GetDefaultAudioEndpoint(int f, int r, out IAparelho d); }
[Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IAparelho { int Activate(ref Guid id, int ctx, IntPtr p, [MarshalAs(UnmanagedType.IUnknown)] out object o); }
[Guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IMedidor { int GetPeakValue(out float v); }
public class Som { public static float Pico(int ms){ IAparelho d; object o; var g = typeof(IMedidor).GUID; ((IEnumera)(object)new Enumera()).GetDefaultAudioEndpoint(0, 1, out d); d.Activate(ref g, 23, IntPtr.Zero, out o); float m = 0, v; for (int i = 0; i < ms / 40; i++) { ((IMedidor)o).GetPeakValue(out v); m = Math.Max(m, v); System.Threading.Thread.Sleep(40); } return m; } }
'@
[Som]::Pico(1600).ToString([Globalization.CultureInfo]::InvariantCulture)"""


def tocando():
    """Há som saindo? Quem vê um vídeo fica uma hora sem tocar no mouse: em 15/12/2026 as provas apareceram por cima de um filme."""
    try:
        return float(subprocess.run(["powershell", "-NoProfile", "-Command", SOM], capture_output=True, text=True, timeout=25, creationflags=0x08000000).stdout.strip() or 0) > .0005
    except (ValueError, OSError, subprocess.TimeoutExpired):
        return True                                            # não deu para saber: não arrisca


def exigir(minimo=60):
    if tocando():
        print("há som tocando nesta máquina (alguém pode estar vendo um vídeo): não rodo"); sys.exit(3)
    if parada() < minimo:
        print(f"tem gente usando esta máquina (último toque há {parada():.0f} s): não rodo"); sys.exit(3)
    import rasante.telas_windows as tw                         # carimba o NOSSO último toque; se a pessoa mexeu depois, o carimbo não bate e a próxima rodada espera
    atexit.register(lambda: open(CARIMBO, "w").write(str(tw._nosso_tique[0] if abs(tw._nosso_tique[0] - _ultimo()) < 300 else 0)))
