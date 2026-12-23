"""Os textos que o jogador lê, um arquivo por idioma em textos/. Outro idioma entra do mesmo jeito."""
import copy
import json
from pathlib import Path

PASTA = Path(__file__).parent / "textos"
IDIOMAS = ("pt", "es", "en")      # o do jogador
DELES = ("en", "es", "pt", "ru")  # os que ele pode ouvir: todos menos o dele
TODOS = {idioma: json.loads((PASTA / f"{idioma}.json").read_text(encoding="utf-8")) for idioma in IDIOMAS}


def deles_de_fabrica(meu):
    """O que se ouve mais no servidor é inglês. Quem já fala inglês precisa dos outros."""
    return "auto" if meu == "en" else "en"


def tons(idioma):
    """Os tons que vêm com o programa."""
    return copy.deepcopy(TODOS[idioma]["tonsDeFabrica"])


def erro(idioma, codigo, quem=""):
    """O texto de um erro, com o nome de quem traduz no lugar de {quem}."""
    frases = TODOS[idioma]["erros"]
    return frases.get(codigo, frases["falha"]).replace("{quem}", quem)
