"""A janela do painel sem a barra do Windows. A página vai dentro dela pelo WebView2, que já vem no Windows 11.

Rodar: pythonw moldura.py URL PASTA. É outro processo de propósito: se a janela travar, o tradutor continua.
O código de saída conta como acabou: FECHOU, JA_ABERTA ou NO_EDGE.
"""
import ctypes
import json
import os
import sys
import sysconfig
import traceback
import uuid
import winreg
from ctypes import POINTER, WINFUNCTYPE, byref, c_void_p, wintypes
from pathlib import Path

import janela

FECHOU, JA_ABERTA, NO_EDGE = range(3)
FUNDO, BARRA = 0x1D1E1E, 0x171818  # #1E1E1D e #181817: o Windows escreve as cores de trás para a frente
TIRA = 5  # px da janela acima da página, por onde se puxa a borda de cima
MINIMO = 500  # px de largura e de altura: menor que isso, os créditos e o "Atualizar" não cabem ao lado dos botões
ESPERA = 60_000  # ms para o WebView2 responder, com folga para um PC ocupado abrindo o jogo
PEDIDOS = {"minimizar": 0xF020, "maximizar": 0xF030, "fechar": 0xF060}  # SC_MINIMIZE, SC_MAXIMIZE e SC_CLOSE
WM_DESTROY, WM_SETFOCUS, WM_CLOSE, WM_ERASEBKGND, WM_ENDSESSION, WM_WINDOWPOSCHANGED = 0x2, 0x7, 0x10, 0x14, 0x16, 0x47
WM_GETMINMAXINFO, WM_NCCALCSIZE, WM_NCHITTEST, WM_NCRBUTTONUP, WM_SYSCOMMAND, WM_TIMER = 0x24, 0x83, 0x84, 0xA5, 0x112, 0x113
WM_DPICHANGED, WM_POPUPSYSTEMMENU, WM_APP = 0x2E0, 0x313, 0x8000

usuario, nucleo = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
TRATAR = WINFUNCTYPE(wintypes.LPARAM, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
usuario.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
usuario.DefWindowProcW.restype = wintypes.LPARAM
for funcao in (usuario.CreateWindowExW, usuario.FindWindowW, usuario.GetForegroundWindow):
    funcao.restype = wintypes.HWND


class _Classe(ctypes.Structure):
    _fields_ = [("tamanho", wintypes.UINT), ("estilo", wintypes.UINT), ("tratar", TRATAR), ("extra", ctypes.c_int), ("extra_janela", ctypes.c_int),
                ("programa", wintypes.HANDLE), ("icone", wintypes.HANDLE), ("cursor", wintypes.HANDLE), ("fundo", wintypes.HANDLE),
                ("menu", wintypes.LPCWSTR), ("nome", wintypes.LPCWSTR), ("icone_pequeno", wintypes.HANDLE)]


def com(posicao, *tipos):
    """Um método COM pela posição na tabela, a mesma do WebView2.h. Falha vira OSError."""
    return WINFUNCTYPE(ctypes.HRESULT, *tipos)(posicao, "")


# Estas posições não mudam: método novo do WebView2 entra sempre em outra interface.
virar, segurar = com(0, ctypes.c_char_p, POINTER(c_void_p)), WINFUNCTYPE(ctypes.c_ulong)(1, "")  # QueryInterface e AddRef
criar_controle = com(3, wintypes.HWND, c_void_p)
mostrar, ocupar, focar = com(4, wintypes.BOOL), com(6, wintypes.RECT), com(12, ctypes.c_int)
mexeu, fechar, pegar_pagina = com(23), com(24), com(25, POINTER(c_void_p))
pegar_ajustes, navegar, recarregar, avisar = com(3, POINTER(c_void_p)), com(5, wintypes.LPCWSTR), com(31), com(33, wintypes.LPCWSTR)
IUNKNOWN = uuid.UUID("00000000-0000-0000-c000-000000000046").bytes_le
AJUSTES_9 = uuid.UUID("0528a73b-e92d-49f4-927a-e547dddaa37d").bytes_le
AJUSTES = {  # posição de cada put_ no ICoreWebView2Settings9, que traz junto os das versões anteriores
    10: False,  # barra de status
    12: False,  # ferramentas de desenvolvedor
    24: False,  # atalhos de navegador; copiar, colar e Ctrl + roda continuam
    26: False,  # guardar senhas
    28: False,  # preenchimento automático
    38: True,   # app-region: a barra desenhada na página arrasta a janela
}
vivos = []  # o WebView2 guarda o endereço destes objetos; sem isto, o Python os apagaria


def ouvinte(iid, ao_avisar):
    """Um objeto COM de um método só: é por ele que o WebView2 conta o que aconteceu."""
    aceitos = (uuid.UUID(iid).bytes_le, IUNKNOWN)

    def consultar(este, pedido, saida):
        serve = ctypes.string_at(pedido, 16) in aceitos
        c_void_p.from_address(saida).value = este if serve else None
        return 0 if serve else -2147467262  # E_NOINTERFACE

    def invocar(_este, _quem, dado):
        ao_avisar(c_void_p(dado))
        return 0

    referencia = WINFUNCTYPE(ctypes.c_ulong, c_void_p)(lambda _este: 1)  # vive até o programa terminar: não há o que contar
    tipo = WINFUNCTYPE(ctypes.c_long, c_void_p, c_void_p, c_void_p)
    funcoes = (tipo(consultar), referencia, referencia, tipo(invocar))
    tabela = (c_void_p * 4)(*(ctypes.cast(f, c_void_p) for f in funcoes))
    objeto = (c_void_p * 1)(ctypes.addressof(tabela))
    vivos.append((funcoes, tabela, objeto))
    return objeto


def ler(posicao, objeto):
    """O texto que um método COM devolve. Quem pede é que libera a memória."""
    texto = wintypes.LPWSTR()
    com(posicao, POINTER(wintypes.LPWSTR))(objeto, byref(texto))
    try:
        return texto.value
    finally:
        ctypes.windll.ole32.CoTaskMemFree(texto)


def achar_webview2():
    """A DLL do WebView2 deste PC, no lugar em que o carregador oficial procura. None se não houver."""
    chave = r"SOFTWARE\Microsoft\EdgeUpdate\ClientState\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    maquina = {"win-amd64": "x64", "win-arm64": "arm64"}.get(sysconfig.get_platform(), "x86")  # a do Python, não a do Windows
    for raiz in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(raiz, chave, access=winreg.KEY_READ | winreg.KEY_WOW64_32KEY) as aberta:
                dll = Path(winreg.QueryValueEx(aberta, "EBWebView")[0]) / "EBWebView" / maquina / "EmbeddedBrowserWebView.dll"
        except OSError:
            continue
        if dll.exists():
            return dll
    return None


def lembrar(pasta):
    try:
        return json.loads((pasta / "janela.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def lugar(guardado, achados):
    """(x, y, largura, altura, cheia). O lugar guardado só vale se a barra da janela ainda cai em algum monitor."""
    try:
        x, y, largura, altura = (int(guardado[campo]) for campo in ("x", "y", "largura", "altura"))
        if any(mx <= x + largura // 2 < mx + ml and my <= y + 20 < my + ma for _, mx, my, ml, ma in achados):
            return x, y, largura, altura, guardado["cheia"] is True
    except (KeyError, TypeError, ValueError):
        pass
    x, y, largura, altura = janela.lugar_da_janela(achados)
    if all(principal for principal, *_ in achados):
        return x, y, largura, altura, False
    # Segundo monitor: abre cheia. O tamanho aqui é o de quando o jogador restaurar.
    return x + largura // 10, y + altura // 10, largura * 8 // 10, altura * 8 // 10, True


def ou_edge(passo):
    """Passo da criação da página: se falhar, a janela fecha e o painel abre no Edge."""
    def tentar(self, *dados):
        try:
            passo(self, *dados)
        except (OSError, ValueError, AttributeError):  # ValueError: o objeto pedido não veio
            self.desistir()
    return tentar


class Moldura:
    """A janela, a página dentro dela e a conversa entre as duas."""

    def __init__(self, url, pasta, dll):
        self.url, self.pasta, self.dll = url, pasta, dll
        self.controle = self.pagina = None  # ICoreWebView2Controller e ICoreWebView2, quando ficarem prontos
        self.cheia = self.reabriu = self.desistiu = False

    def abrir(self, nome):
        usuario.SetProcessDpiAwarenessContext(c_void_p(-4))  # cada monitor com a escala dele
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Comparsa.Painel")  # na barra de tarefas, separado do Python
        ctypes.windll.ole32.CoInitializeEx(None, 2)
        os.environ["WEBVIEW2_DEFAULT_BACKGROUND_COLOR"] = "0xFF1E1E1D"  # sem isto, a página nasce branca
        self.fundo, self.barra = map(ctypes.windll.gdi32.CreateSolidBrush, (FUNDO, BARRA))
        grande, pequeno = (usuario.LoadImageW(None, str(Path(__file__).with_name("comparsa.ico")), 1, lado, lado, 0x10)
                           for lado in map(usuario.GetSystemMetrics, (11, 49)))
        self.tratar = TRATAR(self.receber)
        usuario.RegisterClassExW(byref(_Classe(ctypes.sizeof(_Classe), 0, self.tratar, 0, 0, None, grande, usuario.LoadCursorW(None, 32512),
                                               None, None, nome, pequeno)))
        x, y, largura, altura, cheia = lugar(lembrar(self.pasta), janela.monitores())
        self.solta = wintypes.RECT(x, y, x + largura, y + altura)  # onde a janela fica quando não está cheia
        self.janela = usuario.CreateWindowExW(0, nome, "Comparsa", 0x02CF0000, x, y, largura, altura, None, None, None, None)
        for qual, valor in ((20, 1), (33, 2), (34, BARRA)):  # modo escuro, cantos redondos e cor da borda
            ctypes.windll.dwmapi.DwmSetWindowAttribute(self.janela, qual, byref(ctypes.c_int(valor)), 4)
        usuario.SetPropW(self.janela, "NonRudeHWND", 1)  # cheia não é tela cheia: a barra de tarefas que se esconde continua voltando
        usuario.ShowWindow(self.janela, 3 if cheia else 1)

    def rodar(self):
        """Só volta quando a janela fecha. Devolve False se o WebView2 não funcionou."""
        self.criar_pagina()
        mensagem = wintypes.MSG()
        while usuario.GetMessageW(byref(mensagem), None, 0, 0) > 0:
            usuario.TranslateMessage(byref(mensagem))
            usuario.DispatchMessageW(byref(mensagem))
        return not self.desistiu

    @ou_edge
    def criar_pagina(self):
        usuario.SetTimer(self.janela, 1, ESPERA, None)
        # shortcut: função interna do WebView2, a mesma que o carregador oficial chama; se um dia mudar, o painel cai no Edge
        # e a saída é distribuir o WebView2Loader.dll.
        criar = ctypes.WinDLL(str(self.dll)).CreateWebViewEnvironmentWithOptionsInternal
        criar.argtypes, criar.restype = [ctypes.c_bool, ctypes.c_int, wintypes.LPCWSTR, c_void_p, c_void_p], ctypes.HRESULT
        criar(True, 0, str(self.pasta / "webview"), None, ouvinte("4e8a3389-c9d8-4bd2-b6b5-124fee6cc14d", self.com_ambiente))

    @ou_edge
    def com_ambiente(self, ambiente):
        criar_controle(ambiente, self.janela, ouvinte("6c4819f3-c9b7-4260-8127-c9f5bde7f68c", self.com_controle))

    @ou_edge
    def com_controle(self, controle):
        segurar(controle)
        pagina, ajustes, ajustes9 = c_void_p(), c_void_p(), c_void_p()
        pegar_pagina(controle, byref(pagina))
        pegar_ajustes(pagina, byref(ajustes))
        virar(ajustes, AJUSTES_9, byref(ajustes9))  # falha se o WebView2 for antigo demais
        for posicao, valor in AJUSTES.items():
            com(posicao, wintypes.BOOL)(ajustes9, valor)
        for posicao, iid, ao_avisar in ((7, "9adbe429-f36d-432b-9ddc-f8881fbd76e3", self.navegando),
                                        (25, "79e0aea4-990b-42d9-aa1d-0fcc2e5bc7f1", self.caiu),
                                        (34, "57213f19-00e6-49fa-8e07-898ea01ecbd2", self.pediu),
                                        (44, "d4c185fe-c81c-4989-97af-2d3fa7ab5651", self.outra_janela)):
            com(posicao, c_void_p, POINTER(ctypes.c_int64))(pagina, ouvinte(iid, ao_avisar), byref(ctypes.c_int64()))
        self.controle, self.pagina = controle, pagina
        self.arrumar(self.janela)
        navegar(pagina, self.url)
        if usuario.GetForegroundWindow() == self.janela:
            focar(controle, 0)

    def desistir(self):
        if self.janela:
            self.desistiu = True
            usuario.PostMessageW(self.janela, WM_CLOSE, 0, 0)

    def navegando(self, aviso):
        """Só o painel abre aqui: link ou arquivo solto na janela não muda o endereço."""
        if ler(3, aviso).rstrip("/") != self.url.rstrip("/"):
            com(8, wintypes.BOOL)(aviso, True)  # put_Cancel

    def outra_janela(self, aviso):
        com(6, wintypes.BOOL)(aviso, True)  # put_Handled: dá o pedido por atendido, sem abrir nada

    def pediu(self, aviso):
        """Recado da página: minimizar, maximizar (vai e volta), fechar ou estado."""
        pedido = ler(5, aviso)
        if pedido == "estado":
            self.contar_estado()
        elif pedido in PEDIDOS:
            restaurar = pedido == "maximizar" and self.cheia
            usuario.PostMessageW(self.janela, WM_SYSCOMMAND, 0xF120 if restaurar else PEDIDOS[pedido], 0)

    def contar_estado(self):
        avisar(self.pagina, "cheia" if self.cheia else "normal")

    def caiu(self, aviso):
        processo = ctypes.c_int()
        com(3, POINTER(ctypes.c_int))(aviso, byref(processo))
        usuario.PostMessageW(self.janela, WM_APP, processo.value, 0)  # o conserto só pode vir depois que este aviso terminar

    def levantar(self, processo):
        if processo == 1:  # o que desenha a página
            recarregar(self.pagina)  # shortcut: página que sempre cai ao abrir recarrega sem parar; contar as quedas se isso acontecer
        elif processo == 0:  # o WebView2 inteiro
            self.controle = self.pagina = None
            if self.reabriu:
                self.desistir()
            else:
                self.reabriu = True
                self.criar_pagina()

    def receber(self, janela_, qual, w, l):
        try:
            resposta = self.responder(janela_, qual, w, l)
        except OSError:  # o WebView2 caiu no meio; o aviso da queda chega em seguida
            resposta = None
        return usuario.DefWindowProcW(janela_, qual, w, l) if resposta is None else resposta

    def responder(self, janela_, qual, w, l):
        """As mensagens que esta janela trata do jeito dela. None deixa com o Windows."""
        if qual == WM_NCCALCSIZE:
            # O Windows desconta as bordas e a barra dele. Devolver o topo tira só a barra.
            area = wintypes.RECT.from_address(l)
            topo = area.top
            usuario.DefWindowProcW(janela_, qual, w, l)
            area.top = topo
            if usuario.IsZoomed(janela_):
                escala = usuario.GetDpiForWindow(janela_)  # cheia, a borda de cima fica para fora da tela
                area.top += usuario.GetSystemMetricsForDpi(33, escala) + usuario.GetSystemMetricsForDpi(92, escala)
            return 0
        if qual == WM_NCHITTEST:
            toque = usuario.DefWindowProcW(janela_, qual, w, l)
            if toque != 1:  # HTCLIENT
                return toque
            ponto = wintypes.POINT(ctypes.c_short(l & 0xFFFF).value, ctypes.c_short(l >> 16 & 0xFFFF).value)
            usuario.ScreenToClient(janela_, byref(ponto))
            area = self.area(janela_)
            if ponto.y >= area.top:
                return 2  # HTCAPTION: enquanto a página não chega, a janela vazia arrasta por qualquer ponto
            ponta = 4 * area.top  # nas pontas, a tira puxa também o lado
            return 13 if ponto.x < ponta else 14 if ponto.x >= area.right - ponta else 12  # HTTOPLEFT, HTTOPRIGHT e HTTOP
        if qual == WM_NCRBUTTONUP and w == 2:  # HTCAPTION
            # O WebView2 só repassa o soltar do botão direito na barra, e o Windows abre o menu a partir do apertar.
            usuario.PostMessageW(janela_, WM_POPUPSYSTEMMENU, 0, l)
            return 0
        if qual == WM_GETMINMAXINFO:
            minimo = MINIMO * usuario.GetDpiForWindow(janela_) // 96
            (ctypes.c_long * 10).from_address(l)[6:8] = minimo, minimo  # ptMinTrackSize; o resto fica como o Windows preencheu
            return 0
        if qual == WM_ERASEBKGND:
            area = self.area(janela_)
            usuario.FillRect(wintypes.HDC(w), byref(area), self.fundo)
            area.top, area.bottom = 0, area.top
            usuario.FillRect(wintypes.HDC(w), byref(area), self.barra)
            return 1
        if qual == WM_WINDOWPOSCHANGED:
            self.arrumar(janela_)
            return 0
        if qual == WM_DPICHANGED:
            area = wintypes.RECT.from_address(l)
            usuario.SetWindowPos(janela_, None, area.left, area.top, area.right - area.left, area.bottom - area.top, 0x14)
        elif qual == WM_SETFOCUS and self.controle:
            focar(self.controle, 0)
        elif qual == WM_APP:
            self.levantar(w)
        elif qual == WM_TIMER:
            usuario.KillTimer(janela_, 1)
            if not self.pagina:
                self.desistir()
        elif qual == WM_ENDSESSION and w:
            self.guardar()
        elif qual == WM_DESTROY:
            self.janela = None  # daqui em diante, criação interrompida é o jogador que fechou, não motivo para abrir o Edge
            usuario.PostQuitMessage(0)
            self.guardar()
            if self.controle:
                fechar(self.controle)
        return None

    def area(self, janela_):
        """O lugar da página: a janela toda, menos a tira de cima, que some quando a janela está cheia."""
        area = wintypes.RECT()
        usuario.GetClientRect(janela_, byref(area))
        area.top = 0 if usuario.IsZoomed(janela_) else TIRA * usuario.GetDpiForWindow(janela_) // 96
        return area

    def arrumar(self, janela_):
        """A cada mudança de lugar ou de tamanho, a página acompanha e fica sabendo se a janela encheu a tela."""
        minimizada = usuario.IsIconic(janela_)
        if self.controle:
            mostrar(self.controle, not minimizada)  # minimizada, a página para de desenhar
        if minimizada:
            return
        antes, self.cheia = self.cheia, bool(usuario.IsZoomed(janela_))
        agora = wintypes.RECT()
        usuario.GetWindowRect(janela_, byref(agora))
        if self.cheia:  # o lugar guardado é o de quando restaurar, e só muda se ela foi cheia para outro monitor
            usuario.InflateRect(byref(agora), (agora.left - agora.right) // 10, (agora.top - agora.bottom) // 10)
        if not self.cheia or usuario.MonitorFromRect(byref(agora), 2) != usuario.MonitorFromRect(byref(self.solta), 2):
            self.solta = agora
        if self.controle:
            ocupar(self.controle, self.area(janela_))
            mexeu(self.controle)
            if self.cheia != antes:
                self.contar_estado()

    def guardar(self):
        s = self.solta
        dados = {"x": s.left, "y": s.top, "largura": s.right - s.left, "altura": s.bottom - s.top, "cheia": self.cheia}
        try:
            (self.pasta / "janela.json").write_text(json.dumps(dados), encoding="utf-8")
        except OSError:
            pass  # sem o lugar guardado, a próxima abertura usa o segundo monitor


def trazer(nome):
    """Se já existe uma janela deste painel, ela vem para a frente."""
    outra = usuario.FindWindowW(nome, None)
    if outra and usuario.IsIconic(outra):
        usuario.ShowWindowAsync(outra, 9)  # SW_RESTORE: volta como estava, cheia ou não
    if outra:
        usuario.SetForegroundWindow(outra)
    return bool(outra)


def abrir_janela(url, pasta):
    """Só volta quando a janela fecha, ou logo, se ela já estava aberta. NO_EDGE: não deu, e o Edge entra no lugar."""
    nome = f"Comparsa {url}"  # classe da janela: é por ela que a segunda abertura acha a primeira
    trava = nucleo.CreateMutexW(None, False, nome)
    nucleo.WaitForSingleObject(trava, 10_000)  # dois cliques seguidos: o segundo espera a janela do primeiro existir
    if trazer(nome):
        return JA_ABERTA
    dll = achar_webview2()
    if not dll:
        return NO_EDGE
    moldura = Moldura(url, pasta, dll)
    moldura.abrir(nome)
    nucleo.ReleaseMutex(trava)
    return FECHOU if moldura.rodar() else NO_EDGE


def main():
    url, pasta = sys.argv[1], Path(sys.argv[2])
    try:
        fim = abrir_janela(url, pasta)
    except Exception:  # imprevisto na janela não pode deixar o jogador sem o painel
        traceback.print_exc()
        fim = NO_EDGE
    if fim == NO_EDGE:
        usuario.SetThreadDpiAwarenessContext(c_void_p(-1))  # o Edge recebe as mesmas medidas que receberia do servidor
        janela.abrir_no_edge(url, pasta)
    return fim


if __name__ == "__main__":
    sys.exit(main())
