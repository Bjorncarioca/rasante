"""A pessoa fala português, sempre (Castro, 15/12/2026). O modelo de voz conhece 25 línguas, e de um ventilador ou de uma batida na mesa ele tira «Yeah», «What», «Habría too»: isso não é pedido de ninguém."""
import re
from functools import lru_cache
from pathlib import Path
from .travas import liso

# ordem em português que o espanhol ou o italiano também têm: «abre word» é dela
NOSSAS = set("abre abra abrir volta voltar para pare busca buscar procura entra entrar passa baixa salva copia cola continua manda envia muda troca tira mostra responde confirma cancela espera anota marca toca escuta role".split())
# palavrinhas que só o português tem: uma delas na frase, e quem fala é ela, mesmo com nome em inglês no meio («clica em Sign in with Google»)
PROPRIAS = set("que para pra pro em um uma da na com nao meu minha isso esse este essa esta aquele aquela por dos das ao aos os eu ele ela voce mais muito aqui ali entao quero pode faz vai".split())
# começou mandando em português: o resto pode ser um nome ou um texto em outra língua («escreve thank you very much»)
MANDA = re.compile(r"(?:por favor |rasante |agora |entao |ai |e )*(?:abr|acess|entr|clic|apert|toc|selec|escrev|digit|procur|pesquis|busc|coloc|cri|fech|rol|mostr|mand|respond|anot|copi|tir|troc|baix)(?:a|e|o|ar|er|ir|ue|ua|que)?\b")
BARULHO = set("uh uhh uhm ha haha hm hmm hmmm mm mmm mhm huh ugh uhuh".split())      # o que o modelo escreve quando ouve um sopro


@lru_cache(1)
def _listas():
    l = (Path(__file__).parent / "estrangeiras.txt").read_text(encoding="utf-8").splitlines()
    return set(l[1].split()) - NOSSAS, set(l[2].split()) - NOSSAS


def portugues(texto):
    """False só quando TODAS as palavras são das comuns de outra língua e ao menos uma não existe em português. Nome de programa, de gente e palavra que ninguém conhece passam: na dúvida, é ela falando."""
    fora, dos_dois = _listas(); p = re.findall(r"[a-z]+", re.sub(r"['’]", " ", liso(texto)))      # «that's» são duas palavras: colada, não estava em lista nenhuma
    if p and all(x in BARULHO for x in p):
        return False
    if len(p) >= 3 and 2 * sum(x in fora for x in p) >= len(p) and not any(x in PROPRIAS or x in NOSSAS for x in p) and not MANDA.match(" ".join(p)):      # conversa em inglês tem sempre alguma palavra fora da lista
        return False
    return not (p and any(x in fora for x in p) and all(x in fora or x in dos_dois for x in p))
