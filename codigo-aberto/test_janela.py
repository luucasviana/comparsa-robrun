"""A janela do painel: onde abre, o que lembra e quando o Edge entra no lugar. Não abre janela nenhuma. Rodar: python -m unittest test_janela"""
import tempfile
import unittest
from pathlib import Path

import janela
import moldura

URL = "http://127.0.0.1:1"
MONITORES = [(True, 0, 0, 1920, 1032), (False, -1080, 0, 1080, 1872)]
GUARDADO = {"x": -900, "y": 250, "largura": 700, "altura": 600, "cheia": False}


class ComPasta(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)

    def trocar(self, onde, nome, valor):
        self.addCleanup(setattr, onde, nome, getattr(onde, nome))
        setattr(onde, nome, valor)


class TestIdiomaDoWindows(ComPasta):
    def test_portugues_espanhol_e_o_resto(self):
        for codigo, idioma in ((0x0416, "pt"), (0x0816, "pt"), (0x240A, "es"), (0x0C0A, "es"), (0x0409, "en"), (0x0407, "en")):
            self.trocar(janela.ctypes.windll.kernel32, "GetUserDefaultUILanguage", lambda: codigo)
            self.assertEqual(janela.idioma_do_windows(), idioma, hex(codigo))


    def test_vale_o_escolhido_no_instalador(self):
        self.trocar(janela, "ESCOLHIDO", self.pasta / "idioma.txt")
        self.trocar(janela, "idioma_do_windows", lambda: "en")
        self.assertEqual(janela.idioma_inicial(), "en")
        for escrito, idioma in (("es", "es"), ("pt\n", "pt"), ("fr", "en"), ("", "en")):
            janela.ESCOLHIDO.write_text(escrito, encoding="utf-8")
            self.assertEqual(janela.idioma_inicial(), idioma, repr(escrito))


class TestLugar(ComPasta):
    def test_primeira_vez(self):
        self.assertEqual(moldura.lugar(None, MONITORES), (-972, 187, 864, 1497, True))
        self.assertEqual(moldura.lugar(None, MONITORES[:1]), (0, 0, 1000, 1032, False))

    def test_volta_para_onde_o_jogador_deixou(self):
        self.assertEqual(moldura.lugar(GUARDADO, MONITORES), (-900, 250, 700, 600, False))
        self.assertEqual(moldura.lugar({**GUARDADO, "cheia": True}, MONITORES), (-900, 250, 700, 600, True))

    def test_monitor_que_sumiu_ou_arquivo_estranho_vale_como_primeira_vez(self):
        self.assertEqual(moldura.lugar(GUARDADO, MONITORES[:1]), (0, 0, 1000, 1032, False))
        for ruim in ([], {}, {"x": 1}, {**GUARDADO, "x": "a"}, {**GUARDADO, "y": None}, {**GUARDADO, "y": 5000}):
            self.assertEqual(moldura.lugar(ruim, MONITORES), moldura.lugar(None, MONITORES), ruim)

    def test_guarda_e_le_de_volta(self):
        m = moldura.Moldura(URL, self.pasta, None)
        m.solta, m.cheia = moldura.wintypes.RECT(-900, 250, -200, 850), True
        m.guardar()
        self.assertEqual(moldura.lembrar(self.pasta), {**GUARDADO, "cheia": True})
        (self.pasta / "janela.json").write_text("{quebrado", encoding="utf-8")
        self.assertIsNone(moldura.lembrar(self.pasta))
        m.pasta = self.pasta / "sumiu"
        m.guardar()  # falhar aqui não pode impedir a janela de fechar


class TestTamanhoMinimo(ComPasta):
    def test_acompanha_a_escala_e_nao_mexe_no_maximo(self):
        medidas = (moldura.ctypes.c_long * 10)(*range(10))
        self.trocar(moldura.usuario, "GetDpiForWindow", lambda _janela: 144)  # monitor em 150%
        moldura.Moldura(URL, self.pasta, None).responder(1, moldura.WM_GETMINMAXINFO, 0, moldura.ctypes.addressof(medidas))
        self.assertEqual(list(medidas), [0, 1, 2, 3, 4, 5, 750, 750, 8, 9])


class TestEscolha(ComPasta):
    def setUp(self):
        super().setUp()
        self.edge = []
        self.trocar(janela, "abrir_no_edge", lambda *dados: self.edge.append(dados))

    def abrir(self, ja_aberta=False, dll="x.dll", funcionou=True, erro=None):
        """Quantas janelas próprias, quantas vezes o Edge e o código de saída, que é por onde o programa sabe quando fechar junto."""
        proprias = []
        self.edge.clear()
        self.trocar(moldura.sys, "argv", ["moldura.py", URL, str(self.pasta)])
        self.trocar(moldura, "trazer", lambda nome: ja_aberta)
        self.trocar(moldura, "achar_webview2", lambda: dll)
        self.trocar(moldura.traceback, "print_exc", lambda: None)

        def desenhar(_moldura, nome):
            if erro:
                raise erro
            proprias.append(nome)
        self.trocar(moldura.Moldura, "abrir", desenhar)
        self.trocar(moldura.Moldura, "rodar", lambda m: funcionou)
        saida = moldura.main()
        return len(proprias), self.edge, saida

    def test_janela_propria_ou_edge(self):
        no_edge = [(URL, self.pasta)]
        self.assertEqual(self.abrir(), (1, [], moldura.FECHOU))
        self.assertEqual(self.abrir(ja_aberta=True), (0, [], moldura.JA_ABERTA))
        self.assertEqual(self.abrir(dll=None), (0, no_edge, moldura.NO_EDGE))
        self.assertEqual(self.abrir(funcionou=False), (1, no_edge, moldura.NO_EDGE))
        self.assertEqual(self.abrir(erro=AttributeError("função que este Windows não tem")), (0, no_edge, moldura.NO_EDGE))

    def test_fechar_antes_de_a_pagina_chegar_nao_abre_o_edge(self):
        m = moldura.Moldura(URL, self.pasta, None)
        m.janela, m.solta = 1, moldura.wintypes.RECT()
        m.responder(1, moldura.WM_DESTROY, 0, 0)
        m.com_controle(moldura.c_void_p())  # é no meio do fechamento que o WebView2 avisa que a criação foi interrompida
        self.assertFalse(m.desistiu)

    def test_abre_em_outro_processo_e_no_edge_se_ele_nao_subir(self):
        comandos = []
        self.trocar(janela.subprocess, "Popen", lambda comando: comandos.append(comando) or "processo")
        self.assertEqual(janela.abrir_painel(URL, self.pasta), "processo")
        programa, arquivo, *resto = comandos[0]
        self.assertEqual((programa.name, arquivo.name, resto, self.edge), ("pythonw.exe", "moldura.py", [URL, self.pasta], []))

        def falhar(_comando):
            raise FileNotFoundError
        janela.subprocess.Popen = falhar
        self.assertIsNone(janela.abrir_painel(URL, self.pasta))
        self.assertEqual(self.edge, [(URL, self.pasta)])


if __name__ == "__main__":
    unittest.main()
