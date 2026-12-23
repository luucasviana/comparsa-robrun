"""Número da versão e a conferência no repositório, feita quando o programa abre. Só lê um arquivo pequeno: quem baixa e instala, quando a pessoa manda, é o atualizacao.py."""
import json
import re
import ssl
import urllib.request

import truststore

import textos

VERSAO = "1.0.3"
REPOSITORIO = "luucasviana/comparsa-robrun"
FORMATO = re.compile(r"\d{1,4}\.\d{1,4}\.\d{1,4}")


def pagina():
    """Fica aqui, e não no arquivo lido, para ninguém conseguir mandar o jogador a outro endereço."""
    return f"https://github.com/{REPOSITORIO}/releases/latest"


def endereco():
    return f"https://raw.githubusercontent.com/{REPOSITORIO}/main/versao.json"


def arquivo(numero):
    return f"https://github.com/{REPOSITORIO}/releases/download/v{numero}/Comparsa.zip"


def mais_nova(a, b=VERSAO):
    return tuple(map(int, a.split("."))) > tuple(map(int, b.split(".")))


def limpar_recado(dados):
    if not isinstance(dados, dict) or not re.fullmatch(r"[\w-]{1,40}", str(dados.get("id", ""))):
        return None
    limpo = {"id": str(dados["id"])}
    for idioma in textos.IDIOMAS:
        texto = dados.get(idioma)
        if not isinstance(texto, str) or not texto.strip():
            return None
        limpo[idioma] = " ".join(texto.split())[:240]
    return limpo


def conferir(url=None):
    """{"versao": "1.1.0" ou "", "sha256": do Comparsa.zip ou "", "recado": {...} ou None}, ou None se não deu para saber."""
    try:
        # Quem confere o certificado é o Windows: num PC novo, o Python sozinho ainda não teria o do GitHub e o aviso nunca chegaria.
        contexto = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        with urllib.request.urlopen(url or endereco(), timeout=10, context=contexto) as resposta:
            dados = json.loads(resposta.read(20_000))
        numero = str(dados["versao"])
        if not FORMATO.fullmatch(numero):
            return None
    except (OSError, ValueError, KeyError, TypeError):
        return None
    sha256 = str(dados.get("sha256", "")).lower()
    return {"versao": numero if mais_nova(numero) else "", "sha256": sha256 if re.fullmatch(r"[0-9a-f]{64}", sha256) else "", "recado": limpar_recado(dados.get("recado"))}
