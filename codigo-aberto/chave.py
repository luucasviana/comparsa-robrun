"""Guarda a chave da API criptografada pelo Windows (DPAPI).

Só esta conta do Windows, neste computador, consegue abrir o arquivo.
"""
import ctypes
from ctypes import wintypes
from pathlib import Path

ARQUIVO = Path.home() / ".tradutor-voz" / "chave.bin"


class _Bloco(ctypes.Structure):
    _fields_ = [("tamanho", wintypes.DWORD), ("dados", ctypes.POINTER(ctypes.c_char))]


def _dpapi(nome, dados):
    memoria = ctypes.create_string_buffer(dados, len(dados))
    entrada = _Bloco(len(dados), ctypes.cast(memoria, ctypes.POINTER(ctypes.c_char)))
    saida = _Bloco()
    sem_janela = 0x1
    if not getattr(ctypes.windll.crypt32, nome)(
            ctypes.byref(entrada), None, None, None, None, sem_janela, ctypes.byref(saida)):
        raise OSError("O Windows não conseguiu proteger ou abrir a chave.")
    try:
        return ctypes.string_at(saida.dados, saida.tamanho)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(saida.dados, ctypes.c_void_p))


def salvar(chave, arquivo=ARQUIVO):
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_bytes(_dpapi("CryptProtectData", chave.encode()))


def ler(arquivo=ARQUIVO):
    """Devolve a chave, ou None se não houver uma que este usuário consiga abrir."""
    try:
        return _dpapi("CryptUnprotectData", arquivo.read_bytes()).decode()
    except OSError:
        return None


def remover(arquivo=ARQUIVO):
    arquivo.unlink(missing_ok=True)
