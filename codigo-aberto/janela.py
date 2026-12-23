"""A janela do painel e o atalho do teclado, só com funções oficiais do Windows."""
import ctypes
import os
import subprocess
import sys
import threading
from ctypes import wintypes
from pathlib import Path

import textos

ATALHO = "Ctrl + Alt + X"
# O Edge não oferece guardar a chave como senha nem anota o que é digitado no painel.
EDGE_NAO_GUARDA = '{"credentials_enable_service": false, "autofill": {"profile_enabled": false}}'


ESCOLHIDO = Path(__file__).with_name("idioma.txt")  # quem escreve é o instalador


def idioma_inicial():
    """O escolhido no instalador. Sem ele, o do Windows."""
    try:
        escolhido = ESCOLHIDO.read_text(encoding="utf-8").strip()
    except OSError:
        escolhido = ""
    return escolhido if escolhido in textos.IDIOMAS else idioma_do_windows()


def idioma_do_windows():
    """'pt' ou 'es' para quem usa o Windows nesses idiomas; 'en' para o resto do mundo."""
    return {0x16: "pt", 0x0A: "es"}.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")


class _Monitor(ctypes.Structure):
    _fields_ = [("tamanho", wintypes.DWORD), ("inteiro", wintypes.RECT), ("livre", wintypes.RECT), ("marcas", wintypes.DWORD)]


def monitores():
    """[(é o principal, x, y, largura, altura)], sem contar a barra de tarefas."""
    achados = []
    tipo = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def anotar(monitor, _dc, _retangulo, _dado):
        dados = _Monitor(ctypes.sizeof(_Monitor))
        if ctypes.windll.user32.GetMonitorInfoW(wintypes.HMONITOR(monitor), ctypes.byref(dados)):
            r = dados.livre
            achados.append((bool(dados.marcas & 1), r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True
    ctypes.windll.user32.EnumDisplayMonitors(None, None, tipo(anotar), 0)
    return achados


def lugar_da_janela(achados):
    """O segundo monitor inteiro; com um só, 1000 px de largura e toda a altura livre."""
    segundo = next((m[1:] for m in achados if not m[0]), None)
    if segundo:
        return segundo
    principal = next((m[1:] for m in achados if m[0]), (0, 0, 1000, 900))
    return (*principal[:2], min(1000, principal[2]), principal[3])


def abrir_painel(url, pasta):
    """A janela é outro processo: se ela travar, o tradutor continua. Sem o WebView2, é ela que chama o Edge.
    Devolve esse processo, ou None se ele nem começou."""
    try:
        return subprocess.Popen([Path(sys.executable).with_name("pythonw.exe"), Path(__file__).with_name("moldura.py"), url, pasta])
    except OSError:
        abrir_no_edge(url, pasta)
        return None


def fechar_painel(url):
    """Pede para a janela própria fechar, como no X: assim ela guarda o lugar. O nome da classe é o do moldura.py."""
    usuario = ctypes.WinDLL("user32")
    usuario.FindWindowW.restype = wintypes.HWND
    aberta = usuario.FindWindowW(f"Comparsa {url}", None)
    if aberta:
        usuario.PostMessageW(wintypes.HWND(aberta), 0x10, 0, 0)  # WM_CLOSE


def abrir_no_edge(url, pasta):
    """Janela própria do Edge. Só a primeira vez diz onde abrir: depois o Edge lembra onde o jogador deixou."""
    ajustes = pasta / "edge/Default/Preferences"  # perfil só do painel
    for base in ("ProgramFiles(x86)", "ProgramFiles"):
        edge = Path(os.environ.get(base, "")) / "Microsoft/Edge/Application/msedge.exe"
        if edge.exists():
            # Sem as duas últimas opções, o Edge entra na conta do Windows e traz extensões, senhas e histórico para dentro do painel.
            comando = [str(edge), f"--app={url}", f"--user-data-dir={pasta / 'edge'}", "--no-first-run", "--disable-sync", "--disable-extensions"]
            if not ajustes.exists():
                x, y, largura, altura = lugar_da_janela(monitores())
                comando += [f"--window-position={x},{y}", f"--window-size={largura},{altura}"]
                ajustes.parent.mkdir(parents=True, exist_ok=True)
                ajustes.write_text(EDGE_NAO_GUARDA, encoding="utf-8")
            subprocess.Popen(comando)
            return
    os.startfile(url)


def escutar_atalho(ao_apertar):
    """RegisterHotKey só avisa desta combinação. Devolve False se outro programa já usa o atalho."""
    pronto, livre = threading.Event(), []

    def ouvir():
        usuario = ctypes.windll.user32
        ctrl, alt, sem_repetir = 0x2, 0x1, 0x4000
        livre.append(bool(usuario.RegisterHotKey(None, 1, ctrl | alt | sem_repetir, ord("X"))))
        pronto.set()
        mensagem = wintypes.MSG()
        while livre[0] and usuario.GetMessageW(ctypes.byref(mensagem), None, 0, 0) > 0:
            if mensagem.message == 0x0312:  # WM_HOTKEY
                ao_apertar()
    threading.Thread(target=ouvir, daemon=True).start()
    pronto.wait(5)
    return bool(livre and livre[0])
