"""Escreve como se lê uma frase em inglês, com as letras de quem vai ler em voz alta.

Os sons vêm do dicionário CMUdict e as letras, de regras fixas. As regras em português foram medidas com vozes
do Windows e um reconhecedor de fala. As em espanhol ainda não foram medidas.
"""
import re
from functools import lru_cache
from pathlib import Path

ARQUIVO = Path(__file__).parent / "dados" / "cmudict.dict"
VOGAIS = {"AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY", "IH", "IY", "OW", "OY", "UH", "UW"}

PT = {
    "tonica": {"AA": "ó", "AE": "é", "AH": "â", "AO": "ó", "AW": "áu", "AY": "ái", "EH": "é", "ER": "âr", "EY": "êi",
               "IH": "í", "IY": "í", "OW": "ôu", "OY": "ói", "UH": "ú", "UW": "ú"},
    "atona": {"AA": "o", "AE": "e", "AH": "a", "AO": "o", "AW": "au", "AY": "ai", "EH": "e", "ER": "er", "EY": "ei",
              "IH": "i", "IY": "i", "OW": "ou", "OY": "oi", "UH": "u", "UW": "u"},
    "consoante": {"B": "b", "CH": "tch", "D": "d", "DH": "d", "F": "f", "JH": "dj", "L": "l", "M": "m", "N": "n", "P": "p",
                  "R": "r", "S": "s", "SH": "ch", "T": "t", "TH": "t", "V": "v", "W": "u", "Y": "i", "Z": "z", "ZH": "j"},
    # Palavras em que a regra geral não foi entendida no teste, ou em que a forma falada é outra.
    "excecoes": {"i": "ai", "i'm": "ai ém", "a": "a", "the": "da", "to": "tu", "for": "for", "my": "mai", "is": "iz",
                 "english": "ínglich", "together": "tuguéder", "gun": "gan", "one": "uán", "left": "léfit", "bag": "béag",
                 "here": "ríer", "hear": "ríer", "luck": "lóc", "thanks": "ténks",
                 "police": "pâlís", "sec": "séc"},
}
ES = {
    "vogal": {"AA": "a", "AE": "a", "AH": "a", "AO": "o", "AW": "au", "AY": "ai", "EH": "e", "ER": "er", "EY": "ei",
              "IH": "i", "IY": "i", "OW": "ou", "OY": "oi", "UH": "u", "UW": "u"},
    "consoante": {"B": "b", "CH": "ch", "D": "d", "DH": "d", "F": "f", "HH": "j", "JH": "y", "L": "l", "M": "m", "N": "n",
                  "P": "p", "R": "r", "S": "s", "SH": "sh", "T": "t", "TH": "t", "V": "v", "W": "u", "Y": "i", "Z": "s", "ZH": "sh"},
    "excecoes": {"i": "ai", "i'm": "ai em", "a": "a", "the": "da", "to": "tu", "for": "for", "of": "of", "my": "mai",
                 "english": "ínglish", "together": "tuguéder", "here": "jíer", "hear": "jíer"},
}


@lru_cache(maxsize=1)
def _dicionario():
    # O texto inteiro (3,6 MB), sem montar 135 mil entradas: achar uma palavra leva cerca de 1 ms.
    return "\n" + ARQUIVO.read_text(encoding="utf-8")


def _sons(palavra):
    texto = _dicionario()
    inicio = texto.find(f"\n{palavra} ")
    if inicio < 0:
        return None
    linha = texto[inicio + 1:texto.index("\n", inicio + 1)]
    return linha.split("#")[0].split()[1:]


def _vizinhos(base, i):
    return base[i - 1] if i else "", base[i + 1] if i + 1 < len(base) else "", base[i + 2] if i + 2 < len(base) else ""


def _portugues(sons):
    base = [s.rstrip("012") for s in sons]
    pecas = []
    for som, limpo in zip(sons, base):
        tabela = PT["tonica"] if som[-1] in "12" else PT["atona"]
        pecas.append(tabela.get(limpo) or PT["consoante"].get(limpo, ""))
    saida = ""
    for i, som in enumerate(base):
        antes, depois, terceiro = _vizinhos(base, i)
        frente = i + 1 < len(base) and pecas[i + 1][:1] in tuple("eéêií")
        if som == "AA" and depois == "R" and terceiro not in VOGAIS:
            saida += "á"  # are, car (mas não sorry, em que o R abre a sílaba seguinte)
        elif som == "G":
            saida += "gu" if frente else "g"
        elif som == "K":
            saida += "k" if frente or not depois or depois in PT["consoante"] and depois != "S" else "c"
        elif som == "NG":
            saida += "n" if not depois or depois in ("K", "G") else "ng"
        elif som == "S":
            saida += "ss" if antes in VOGAIS and depois in VOGAIS else "s"
        elif som == "D" and antes == "N" and depois in ("L", "Z", "M"):
            pass  # friendly, sounds: o d não se ouve
        elif som == "HH":
            saida += "rr" if i and saida[-1] not in "rn" else "r"
        elif som == "R" and not i:
            # O R do começo soa como H em português. Só atrapalha antes destes dois sons: road viraria "hold", ride viraria "hide".
            saida += "ur" if depois in ("AY", "OW") else "r"
        else:
            saida += pecas[i]
    return saida


def _espanhol(sons):
    base = [s.rstrip("012") for s in sons]
    silabas = sum(b in VOGAIS for b in base)
    saida = ""
    for i, som in enumerate(base):
        antes, depois, _ = _vizinhos(base, i)
        if som in VOGAIS:
            letra = ES["vogal"][som]
            if som == "AE" and depois in ("N", "M", "NG"):
                letra = "e"  # man, can, thanks
            elif som == "AH" and depois == "L" and i + 2 == len(base):
                letra = "o"  # people, trouble
            if silabas > 1 and sons[i][-1] == "1":
                letra = letra[0].translate(str.maketrans("aeiou", "áéíóú")) + letra[1:]
            saida += letra
        elif som in ("G", "K"):
            proxima = ES["vogal"].get(depois, "")[:1]
            if depois == "AE" and i + 2 < len(base) and base[i + 2] in ("N", "M", "NG"):
                proxima = "e"
            frente = proxima in ("e", "i")
            saida += ("gu" if frente else "g") if som == "G" else ("c" if proxima and not frente else "k")
        elif som == "NG":
            saida += "n"
        elif som == "D" and antes == "N" and depois in ("L", "Z", "M"):
            pass
        elif som == "JH" and not depois:
            saida += "ch"
        elif som == "W" and depois in ("UH", "UW"):
            saida += "w"
        else:
            saida += ES["consoante"][som]
    return saida


@lru_cache(maxsize=2000)
def _palavra(ingles, leitor):
    """Grafia de uma palavra, ou None se ela não estiver no dicionário."""
    regra = ES if leitor == "es" else PT
    if ingles in regra["excecoes"]:
        return regra["excecoes"][ingles]
    sons = _sons(ingles)
    return sons and (_espanhol if leitor == "es" else _portugues)(sons)


def pronunciar(texto, leitor="pt", reserva=""):
    """`reserva` é a grafia da IA: cobre só as palavras que o dicionário não tem."""
    texto = texto.lower().replace("’", "'").replace("…", "...")
    achadas = re.findall(r"[a-z']+|\d+", texto)
    partes = reserva.split()
    falta = [p for p in achadas if not p.isdigit() and _palavra(p, leitor) is None]
    if (falta or any(p.isdigit() for p in achadas)) and reserva and len(partes) != len(achadas):
        return reserva
    ordem = iter(range(len(achadas)))

    def trocar(achado):
        i, palavra = next(ordem), achado.group()
        grafia = None if palavra.isdigit() else _palavra(palavra, leitor)
        return grafia or (partes[i].strip(".,!?;:").lower() if partes else palavra)
    return re.sub(r"[a-z']+|\d+", trocar, texto)
