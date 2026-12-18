"""O programa aparece como «Rasante» no Windows, com a ave.   python -X utf8 provas/test_batizar.py"""
import ctypes, os, subprocess, sys, tempfile, unittest
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / "interface"))
import batizar as b

DE = Path(sys._base_executable)                               # um programa de verdade, pequeno, com ícone e ficha próprios


def diz(exe, campo):
    v = ctypes.WinDLL("version"); n = v.GetFileVersionInfoSizeW(str(exe), None); d = ctypes.create_string_buffer(n); v.GetFileVersionInfoW(str(exe), 0, n, d); p, t = ctypes.c_wchar_p(), ctypes.c_uint()
    return p.value if v.VerQueryValueW(d, "\\StringFileInfo\\040904B0\\" + campo, ctypes.byref(p), ctypes.byref(t)) else None


class Batismo(unittest.TestCase):
    def test_nome_icone_e_continua_abrindo(self):
        with tempfile.TemporaryDirectory() as d:
            para = Path(d) / "Rasante.exe"; antes = DE.read_bytes(); b.batizar(DE, para, versao="1.2.3")
            self.assertEqual([diz(para, c) for c in ("FileDescription", "ProductName", "ProductVersion", "OriginalFilename")], ["Rasante", "Rasante", "1.2.3", "Rasante.exe"])
            tem = b.que_tem(para); quantos = int.from_bytes(b.ICO.read_bytes()[4:6], "little"); self.assertEqual(sorted(n for t, n, _ in tem if t == b.ICONE), list(range(1, quantos + 1))); self.assertEqual((sum(t == b.GRUPO for t, *_ in tem), sum(t == b.VERSAO for t, *_ in tem)), (1, 1))
            self.assertEqual(DE.read_bytes(), antes); self.assertEqual(os.listdir(d), ["Rasante.exe"])      # o original não muda, e não sobra rascunho
            r = subprocess.run([str(para), "-c", "print(7)"], env={**os.environ, "PATH": f"{DE.parent};{os.environ['PATH']}", "PYTHONHOME": str(DE.parent)}, capture_output=True, text=True, timeout=30); self.assertEqual(r.stdout.strip(), "7", r.stderr)

    def test_so_refaz_quando_muda(self):
        with tempfile.TemporaryDirectory() as d:
            para, marca = Path(d) / "Rasante.exe", Path(d) / "selo.txt"; self.assertFalse(b.em_dia(DE, para, marca, "1")); para.write_bytes(b"x"); marca.write_text(b.selo(DE, "1"), encoding="utf-8"); self.assertTrue(b.em_dia(DE, para, marca, "1")); self.assertFalse(b.em_dia(DE, para, marca, "2")); para.unlink(); self.assertFalse(b.em_dia(DE, para, marca, "1"))

    def test_arquivo_ruim_nao_deixa_rascunho(self):
        with tempfile.TemporaryDirectory() as d:
            ruim = Path(d) / "a.exe"; ruim.write_text("nada"); self.assertRaises(OSError, b.batizar, ruim, Path(d) / "Rasante.exe"); self.assertEqual(os.listdir(d), ["a.exe"])


if __name__ == "__main__":
    unittest.main()
