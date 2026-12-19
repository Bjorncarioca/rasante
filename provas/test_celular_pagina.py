"""A página da ave no celular (celular.html) carrega scripts da camada do computador. Em 18/12/2026 o ligar.js passou a
usar o Tocador (a voz) e a página do celular não carregava o tocador.js: o script morria antes de criar o `receba`, o
aplicativo mandava «chegando» para ninguém e a ave nunca aparecia, com o resto funcionando. Esta prova lê a página na
ordem dos scripts e exige que toda classe usada com `new` já exista, e que a ponte do celular tenha tudo o que a camada chama."""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "celular/app/src/main/assets"
CAMADA = RAIZ / "interface/camada"
NATIVOS = {"Set", "Map", "Image", "Promise", "Date", "Error", "AudioContext", "Float32Array", "Uint8Array", "Int16Array", "WeakMap",
           "Path2D", "URL", "Blob", "Worker", "IntersectionObserver", "ResizeObserver", "MutationObserver", "Event", "CustomEvent", "MouseEvent",
           "OffscreenCanvas", "TextDecoder", "TextEncoder", "DOMMatrix", "Audio", "AbortController", "Function", "RegExp", "Array", "Object"}


def scripts(pagina):
    html = (ASSETS / pagina).read_text(encoding="utf-8")
    nomes = re.findall(r'<script src="([^"]+)"', html)
    return [(n, ((ASSETS / n) if (ASSETS / n).exists() else (CAMADA / n)).read_text(encoding="utf-8")) for n in nomes]


def definidos(js):
    return set(re.findall(r"\bclass\s+([A-Z]\w*)", js)) | set(re.findall(r"\bfunction\s+([A-Z]\w*)", js)) | \
        set(re.findall(r"window\.([A-Z]\w*)\s*=", js))


class PaginaDoCelular(unittest.TestCase):
    def test_toda_classe_existe_antes_de_ser_usada(self):
        for pagina in ("celular.html",):
            vistos = set()
            for nome, js in scripts(pagina):
                vistos |= definidos(js)
                faltam = {c for c in re.findall(r"\bnew\s+([A-Z]\w*)\s*\(", js) if c not in NATIVOS} - vistos
                self.assertFalse(faltam, f"{pagina}: {nome} usa {sorted(faltam)} antes de algum script carregar (falta <script> na página?)")

    def test_a_ponte_do_celular_tem_tudo_o_que_a_camada_chama(self):
        ponte = (ASSETS / "ponte-celular.js").read_text(encoding="utf-8")
        tem = set(re.findall(r"\b(\w+)\s*\(", ponte.split("window.ponte", 1)[1].split("};", 1)[0]))
        for nome, js in scripts("celular.html"):
            if nome == "ponte-celular.js":
                continue
            faltam = set(re.findall(r"\bponte\.(\w+)", js)) - tem
            self.assertFalse(faltam, f"{nome} chama ponte.{sorted(faltam)}, que a ponte do celular não tem")


if __name__ == "__main__":
    unittest.main()
