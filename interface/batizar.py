"""Faz o Rasante.exe: o Electron com o nome e a ave do Rasante, para o Windows mostrar «Rasante» na barra de tarefas, no Gerenciador de Tarefas e nos avisos.   python interface/batizar.py
Só troca o que o Windows mostra do arquivo (nome, versão e ícone), numa cópia ao lado do electron.exe, que fica como veio. Sem pacote de fora: é a função UpdateResource do próprio Windows."""
import ctypes, json, os, shutil, struct, sys
from ctypes import wintypes as W
from pathlib import Path

CAMADA = Path(__file__).resolve().parent / "camada"; DIST = CAMADA / "node_modules/electron/dist"; ICO = CAMADA.parent.parent / "marca/oficial/rasante.ico"
ICONE, GRUPO, VERSAO = 3, 14, 16
k = ctypes.WinDLL("kernel32", use_last_error=True)
NOMES, LINGUAS = ctypes.WINFUNCTYPE(W.BOOL, W.HMODULE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p), ctypes.WINFUNCTYPE(W.BOOL, W.HMODULE, ctypes.c_void_p, ctypes.c_void_p, W.WORD, ctypes.c_void_p)
k.LoadLibraryExW.restype, k.LoadLibraryExW.argtypes = W.HMODULE, [W.LPCWSTR, W.HANDLE, W.DWORD]; k.FreeLibrary.argtypes = [W.HMODULE]
k.EnumResourceNamesW.argtypes = [W.HMODULE, ctypes.c_void_p, NOMES, ctypes.c_void_p]; k.EnumResourceLanguagesW.argtypes = [W.HMODULE, ctypes.c_void_p, ctypes.c_void_p, LINGUAS, ctypes.c_void_p]
k.BeginUpdateResourceW.restype, k.BeginUpdateResourceW.argtypes = W.HANDLE, [W.LPCWSTR, W.BOOL]; k.EndUpdateResourceW.argtypes = [W.HANDLE, W.BOOL]
k.UpdateResourceW.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_void_p, W.WORD, ctypes.c_char_p, W.DWORD]


def certo(x):
    if not x:
        raise ctypes.WinError(ctypes.get_last_error())
    return x


def que_tem(exe):
    """[(tipo, nome, língua)] dos ícones e da versão que o arquivo já traz."""
    m = certo(k.LoadLibraryExW(str(exe), None, 2)); r = []
    try:
        for tipo in (ICONE, GRUPO, VERSAO):
            def nome(h, t, n, _, tipo=tipo):
                chave = n if (n or 0) >> 16 == 0 else ctypes.wstring_at(n)
                def lingua(h, t, n, l, _):
                    r.append((tipo, chave, l)); return True
                k.EnumResourceLanguagesW(h, tipo, n, LINGUAS(lingua), None); return True
            k.EnumResourceNamesW(m, tipo, NOMES(nome), None)
    finally:
        k.FreeLibrary(m)
    return r


def bloco(chave, valor=b"", filhos=(), texto=False):
    """Um pedaço da ficha de versão, no formato do Windows: tudo alinhado de quatro em quatro."""
    par = lambda b: b + b"\0" * (-len(b) % 4)
    c = par(b"\0" * 6 + (chave + "\0").encode("utf-16-le"))[6:] + valor
    for f in filhos:
        c = par(b"\0" * 6 + c)[6:] + f
    return struct.pack("<HHH", 6 + len(c), len(valor) // 2 if texto else len(valor), int(texto)) + c


def ficha(versao, nome="Rasante.exe"):
    n = ([int(x) for x in versao.split(".")] + [0, 0, 0, 0])[:4]; ms, ls = n[0] << 16 | n[1], n[2] << 16 | n[3]
    fixa = struct.pack("<13I", 0xFEEF04BD, 0x10000, ms, ls, ms, ls, 0x3F, 0, 0x40004, 1, 0, 0, 0)
    t = {"CompanyName": "Rasante", "FileDescription": "Rasante", "FileVersion": versao, "InternalName": "Rasante", "LegalCopyright": "Feito com Electron", "OriginalFilename": nome, "ProductName": "Rasante", "ProductVersion": versao}
    return bloco("VS_VERSION_INFO", fixa, [bloco("StringFileInfo", filhos=[bloco("040904B0", filhos=[bloco(c, (v + "\0").encode("utf-16-le"), texto=True) for c, v in t.items()], texto=True)], texto=True), bloco("VarFileInfo", filhos=[bloco("Translation", struct.pack("<HH", 0x409, 1200))], texto=True)])


def batizar(de, para, ico=ICO, versao="0.1.0"):
    novo = Path(str(para) + ".novo"); shutil.copyfile(de, novo)
    try:
        velhos = que_tem(novo); grupo = next(((n, l) for t, n, l in velhos if t == GRUPO), (1, 0x409)); d = Path(ico).read_bytes(); total = struct.unpack_from("<H", d, 4)[0]; lista = struct.pack("<HHH", 0, 1, total)
        h = certo(k.BeginUpdateResourceW(str(novo), False)); texto = []
        def poe(tipo, nome, lingua, dados):
            if isinstance(nome, str):
                b = ctypes.create_unicode_buffer(nome); texto.append(b); nome = ctypes.addressof(b)
            certo(k.UpdateResourceW(h, tipo, nome, lingua, dados, len(dados) if dados else 0))
        try:
            for v in velhos:
                poe(*v, None)
            for i in range(total):
                cabeca, tam, onde = d[6 + 16 * i:14 + 16 * i], *struct.unpack_from("<II", d, 14 + 16 * i); poe(ICONE, i + 1, grupo[1], d[onde:onde + tam]); lista += cabeca + struct.pack("<IH", tam, i + 1)
            poe(GRUPO, grupo[0], grupo[1], lista); poe(VERSAO, 1, 0x409, ficha(versao, Path(para).name))
        except BaseException:
            k.EndUpdateResourceW(h, True); raise
        certo(k.EndUpdateResourceW(h, False)); os.replace(novo, para)
    finally:
        novo.unlink(missing_ok=True)


def em_dia(de, para, marca, versao):
    """Já existe, e foi feito deste Electron, com esta ave e esta versão?"""
    try:
        return para.exists() and marca.read_text(encoding="utf-8") == selo(de, versao)
    except OSError:
        return False


def selo(de, versao):
    s = de.stat(); return f"{s.st_size} {int(s.st_mtime)} {ICO.stat().st_size} {versao} {Path(__file__).stat().st_size}"


if __name__ == "__main__":
    de, para, marca = DIST / "electron.exe", DIST / "Rasante.exe", DIST / "rasante-selo.txt"; versao = json.loads((CAMADA / "package.json").read_text(encoding="utf-8"))["version"]
    if not em_dia(de, para, marca, versao):
        batizar(de, para, versao=versao); marca.write_text(selo(de, versao), encoding="utf-8")
    print(para)
