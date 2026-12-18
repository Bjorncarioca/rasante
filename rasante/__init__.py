"""Rasante: você fala, o corvo vê a tela e age enquanto você ainda está falando."""
import sys

if sys.platform == "darwin" or sys.platform.startswith("linux"):      # no Mac e no Linux (prévia), as peças que falam com o sistema são outras, com o mesmo contrato: quem importa não percebe
    import importlib.abc, importlib.util
    from pathlib import Path

    class _PecasDoSistema(importlib.abc.MetaPathFinder):
        PECAS = {"rasante.telas_windows": "telas_mac.py", "rasante.microfone": "microfone_mac.py"} if sys.platform == "darwin" else {"rasante.telas_windows": "telas_linux.py", "rasante.microfone": "microfone_linux.py"}

        def find_spec(self, nome, caminho=None, alvo=None):
            return importlib.util.spec_from_file_location(nome, Path(__file__).with_name(self.PECAS[nome])) if nome in self.PECAS else None
    sys.meta_path.insert(0, _PecasDoSistema())
