"""Abre o Comparsa sem a janela preta do terminal. É por aqui que entram os atalhos do instalador: pythonw abrir.py"""
import ctypes
import traceback

import janela
import textos

ABERTO = "Comparsa.Aberto"  # o mesmo nome está no AppMutex do instalador, que pede para fechar o programa antes de trocar os arquivos


def avisar(texto):
    ctypes.windll.user32.MessageBoxW(None, texto, "Comparsa", 0x10)  # MB_ICONERROR


def main():
    ctypes.windll.kernel32.CreateMutexW(None, False, ABERTO)
    try:
        import servidor  # aqui dentro, para biblioteca que não carrega também virar aviso
        servidor.main(sem_terminal=True)
    except SystemExit as saida:
        if isinstance(saida.code, str):
            avisar(saida.code)
    except Exception as erro:
        traceback.print_exc()
        avisar(f"{textos.TODOS[janela.idioma_inicial()]['abrir']['falha']}\n\n{type(erro).__name__}: {erro}")


if __name__ == "__main__":
    main()
