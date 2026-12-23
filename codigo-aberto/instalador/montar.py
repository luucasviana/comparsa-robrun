"""Monta o pacote do Comparsa: o programa, um Python só dele e as bibliotecas. Quem recebe não instala mais nada.

Rodar com o Python do ambiente do Comparsa, que é de onde saem as bibliotecas já testadas:
    python instalador/montar.py PASTA_DE_TRABALHO PASTA_DE_SAIDA
Precisa do Inno Setup 7 (jrsoftware.org). Sai um Comparsa.zip com o instalador e os três LEIA-ME.
"""
import compileall
import hashlib
import importlib.metadata as metadados
import os
import py_compile
import re
import shutil
import subprocess
import sys
import textwrap
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PROGRAMA = AQUI.parent
RAIZ = PROGRAMA.parent  # os LEIA-ME, a licença e o versao.json ficam na raiz do repositório
# O Inno Setup pergunta se é para todos os usuários ou só para um, e cada resposta instala num lugar.
INNO = next((p for p in (Path(os.environ[onde]) / "Inno Setup 7/ISCC.exe" for onde in ("ProgramFiles", "ProgramFiles(x86)")) if p.exists()),
            Path(os.environ["LOCALAPPDATA"]) / "Programs/Inno Setup 7/ISCC.exe")
LEIA = {"README.md": "LEIA-ME.txt", "README.en.md": "README.txt", "README.es.md": "LEEME.txt"}
BASE = Path(sys.base_prefix)
BIBLIOTECAS = Path(sys.prefix) / "Lib/site-packages"
# Do Python: fora o que é de teste, de janela (tk) e de instalar pacote.
LIB_FORA = ("test", "idlelib", "tkinter", "turtledemo", "turtle.py", "ensurepip", "venv", "lib2to3", "pydoc_data", "site-packages", "__pycache__")
DLLS_FORA = ("_test*", "_ctypes_test*", "_tkinter*", "tcl*", "tk*", "zlib1.dll", "_msi*", "*.ico", "*.cat")
# O av só lê arquivo de áudio, coisa que o Comparsa não faz, e ocupa 78 MB. O hf_xet só acelera o download.
PACOTES_FORA = ("av", "hf-xet", "pip")
# A da NVIDIA só serve para placa de vídeo, que o Comparsa não usa.
ARQUIVOS_FORA = ("RECORD", "INSTALLER", "direct_url.json", "cudnn64_9.dll")
AV = '"""No lugar do PyAV: o faster_whisper importa ao abrir, mas só usa para ler arquivo de áudio, e o Comparsa entrega o som pronto."""\n'
CAMINHOS = "Lib\nDLLs\nLib\\site-packages\nLib\\site-packages\\anthropic.zip\n..\\app\n"  # com este arquivo, o Python daqui não enxerga outro Python que a pessoa tenha


def montar_python(destino):
    destino.mkdir(parents=True)
    for nome in ("pythonw.exe", "python312.dll", "python3.dll", "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"):
        shutil.copy2(BASE / nome, destino)
    # O onnxruntime e o ctranslate2 pedem a biblioteca de C++ da Microsoft, que um Windows recém-instalado não tem.
    for nome in ("msvcp140.dll", "msvcp140_1.dll"):
        shutil.copy2(Path(os.environ["SystemRoot"]) / "System32" / nome, destino)
    shutil.copytree(BASE / "DLLs", destino / "DLLs", ignore=shutil.ignore_patterns(*DLLS_FORA))
    shutil.copytree(BASE / "Lib", destino / "Lib", ignore=shutil.ignore_patterns(*LIB_FORA))
    (destino / "python312._pth").write_text(CAMINHOS, encoding="ascii")


def montar_bibliotecas(destino):
    """Copia cada pacote pela lista de arquivos dele mesmo. A pasta dist-info vai junto: é onde está a licença."""
    for pacote in metadados.distributions(path=[str(BIBLIOTECAS)]):
        if pacote.name in PACOTES_FORA:
            continue
        for arquivo in pacote.files:
            partes = arquivo.parts
            if partes[0] == ".." or "__pycache__" in partes or "tests" in partes or partes[-1] in ARQUIVOS_FORA:
                continue
            alvo = destino / arquivo
            alvo.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(BIBLIOTECAS / arquivo, alvo)
    (destino / "av.py").write_text(AV, encoding="utf-8")


def juntar_anthropic(pacote, bibliotecas):
    """São 3,7 mil arquivos que o antivírus confere um a um na primeira vez, e a abertura levava 20 segundos. Num arquivo só, leva 3."""
    pasta = bibliotecas / "anthropic"
    compilar(pacote, pasta, legacy=True)  # legacy: o .pyc ao lado do .py, que é como o Python lê de dentro de um zip
    with zipfile.ZipFile(bibliotecas / "anthropic.zip", "w") as junto:
        for arquivo in sorted(pasta.rglob("*")):
            # As pastas também entram: sem elas, o Python não acha pacote que não tem __init__.
            if arquivo.is_dir() or arquivo.suffix == ".pyc" or arquivo.name.startswith(("LICENSE", "NOTICE")):
                junto.write(arquivo, arquivo.relative_to(bibliotecas))
    shutil.rmtree(pasta)


def compilar(pacote, pasta, **como):
    """Já compilado, para a primeira abertura ser rápida. O caminho deste PC não vai dentro."""
    compileall.compile_dir(pasta, quiet=2, workers=0, stripdir=str(pacote), prependdir="Comparsa",
                           invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH, **como)


def montar_programa(destino):
    destino.mkdir(parents=True)
    for arquivo in PROGRAMA.glob("*.py"):
        if not arquivo.name.startswith("test_"):
            shutil.copy2(arquivo, destino)
    for arquivo in (PROGRAMA / "comparsa.ico", RAIZ / "LICENSE", PROGRAMA / "LICENCAS.md"):
        shutil.copy2(arquivo, destino)
    for pasta in ("painel", "textos", "dados"):
        shutil.copytree(PROGRAMA / pasta, destino / pasta)


def montar_pacote(pacote):
    if pacote.exists():
        shutil.rmtree(pacote)
    montar_python(pacote / "python")
    bibliotecas = pacote / "python/Lib/site-packages"
    montar_bibliotecas(bibliotecas)
    juntar_anthropic(pacote, bibliotecas)
    montar_programa(pacote / "app")
    compilar(pacote, pacote / "python/Lib")


def em_txt(md):
    """O README para o Bloco de Notas: nome de botão entre aspas, listas numeradas de verdade e linhas curtas."""
    md = re.sub(r"<!-- só no GitHub -->\n.*?<!-- fim -->\n", "", md, flags=re.S)
    md = re.sub(r"<!-- só no TXT\n(.*?)fim -->\n", r"\1", md, flags=re.S)
    saida, passo = [], 0
    for linha in md.splitlines():
        passo = passo + 1 if linha.startswith("1. ") else 0
        if linha.startswith("#"):
            titulo = linha.lstrip("# ").upper()
            saida += ["", titulo, ("=" if linha.startswith("# ") else "-") * len(titulo)]
            continue
        comeco = f"{passo}. " if passo else "- " if linha.startswith("- ") else "    " if linha.startswith("> ") else ""
        texto = re.sub(r"\*\*(.+?)\*\*", r'"\1"', re.sub(r"^(1\. |- |> )", "", linha))
        saida += textwrap.wrap(texto, 78, initial_indent=comeco, subsequent_indent=" " * len(comeco),
                               break_long_words=False, break_on_hyphens=False) or [""]
    return re.sub(r"\n{3,}", "\n\n\n", "\n".join(saida)).strip() + "\n"


def em_rtf(md):
    """Os termos para a tela do instalador, só com os subtítulos em negrito: o título já está no alto da tela."""
    def letras(texto):
        return "".join(c if ord(c) < 128 and c not in "\\{}" else f"\\u{ord(c)}?" for c in texto)
    partes = [r"{\rtf1\ansi\deff0{\fonttbl{\f0 Segoe UI;}}\f0\fs19"]
    for linha in md.splitlines():
        if linha.startswith("## "):
            partes.append(r"\pard\sb140\sa40\b " + letras(linha[3:]) + r"\b0\par")
        elif linha and not linha.startswith("#"):
            partes.append(r"\pard\sb0\sa90 " + letras(linha) + r"\par")
    return "\n".join(partes) + "}"


def versao():
    return re.search(r'^VERSAO = "([\d.]+)"', (PROGRAMA / "versao.py").read_text(encoding="utf-8"), re.M)[1]


def montar_instalador(trabalho, saida):
    for termos in (AQUI / "termos").glob("*.md"):
        (trabalho / f"termos-{termos.stem}.rtf").write_text(em_rtf(termos.read_text(encoding="utf-8")), encoding="ascii")
    saida.mkdir(parents=True, exist_ok=True)
    subprocess.run([INNO, "/Q", f"/DVersao={versao()}", f"/DTrabalho={trabalho}", f"/DSaida={saida}", AQUI / "comparsa.iss"], check=True)


def montar_zip(saida):
    with zipfile.ZipFile(saida / "Comparsa.zip", "w") as junto:  # o instalador já vem comprimido
        junto.write(saida / "Comparsa-Setup.exe", "Comparsa-Setup.exe")
        for origem, nome in LEIA.items():  # marca de UTF-8 e fim de linha do Windows, para qualquer Bloco de Notas acertar os acentos
            texto = em_txt((RAIZ / origem).read_text(encoding="utf-8")).replace("\n", "\r\n")
            junto.writestr(nome, texto.encode("utf-8-sig"), zipfile.ZIP_DEFLATED)


def anunciar(saida):
    """É o arquivo que o botão "Atualizar" lê no GitHub. O sha256 é o que o programa confere: o zip publicado tem que ser exatamente este."""
    sha256 = hashlib.sha256((saida / "Comparsa.zip").read_bytes()).hexdigest()
    (RAIZ / "versao.json").write_text(f'{{"versao": "{versao()}", "sha256": "{sha256}"}}\n', encoding="utf-8")


if __name__ == "__main__":
    trabalho, saida = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    montar_pacote(trabalho / "pacote")
    montar_instalador(trabalho, saida)
    montar_zip(saida)
    anunciar(saida)
    print(f"{saida / 'Comparsa.zip'}: {(saida / 'Comparsa.zip').stat().st_size / 1024 / 1024:.0f} MB")
