"""A troca de versão com um clique: baixa o Comparsa.zip do lançamento, confere e chama o instalador. Só roda quando a pessoa manda."""
import hashlib
import shutil
import ssl
import subprocess
import urllib.request
import zipfile
from pathlib import Path

import truststore

INSTALADOR = "Comparsa-Setup.exe"
LIMITE = 300 * 1024 * 1024  # bytes; o de hoje tem 51 MB
FOLGA = 700 * 1024 * 1024   # espaço livre pedido: o zip, o instalador e os 270 MB do programa


class Cancelou(Exception):
    pass


def instalado(pasta=Path(__file__).parent):
    """Quem roda pelo código não tem desinstalador ao lado, e o instalador não deve mexer ali."""
    return (pasta.parent / "unins000.exe").exists()


def baixar(url, sha256, pasta, ao_andar, cancelado=lambda: False):
    """Devolve o caminho do instalador, já conferido. ValueError se o arquivo não é o publicado, OSError se não deu para baixar ou gravar."""
    limpar(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(pasta).free < FOLGA:
        raise OSError("falta espaço no disco")
    arquivo, soma, feito = pasta / "Comparsa.zip", hashlib.sha256(), 0
    contexto = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)  # o certificado quem confere é o Windows, como em versao.py
    with urllib.request.urlopen(url, timeout=30, context=contexto) as resposta, open(arquivo, "wb") as saida:
        total = int(resposta.headers.get("Content-Length") or 0)
        while pedaco := resposta.read(256 * 1024):
            if cancelado():
                raise Cancelou
            feito += len(pedaco)
            if feito > LIMITE:
                raise ValueError("arquivo grande demais")
            saida.write(pedaco)
            soma.update(pedaco)
            ao_andar(feito, max(total, feito))
    if soma.hexdigest() != sha256:
        raise ValueError("o arquivo baixado não é o publicado")
    with zipfile.ZipFile(arquivo) as junto:
        junto.extract(INSTALADOR, pasta)
    arquivo.unlink()
    return pasta / INSTALADOR


def instalar(instalador, idioma, espera=2):
    """Começa o instalador, que fica esperando o Comparsa fechar. OSError se o Windows não deixou ou se ele desistiu logo."""
    # cwd: a pasta em que o programa roda vai ser apagada, e o instalador não pode estar dentro dela.
    processo = subprocess.Popen([instalador, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/ATUALIZAR", f"/LANG={idioma}"], cwd=instalador.parent)
    try:
        processo.wait(espera)
    except subprocess.TimeoutExpired:
        return
    raise OSError(f"o instalador saiu com o código {processo.returncode}")


def limpar(pasta):
    shutil.rmtree(pasta, ignore_errors=True)
