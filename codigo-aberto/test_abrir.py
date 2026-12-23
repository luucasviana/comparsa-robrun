"""O começo do programa sem a janela preta: o que impede de abrir vira aviso na tela. Rodar: python -m unittest test_abrir"""
import sys
import unittest
from types import SimpleNamespace as NS

import abrir
import janela
import textos


class TestAvisos(unittest.TestCase):
    def abrir(self, erro=None):
        def main(sem_terminal):
            self.assertTrue(sem_terminal)
            if erro:
                raise erro
        avisos = []
        for onde, nome, valor in ((abrir, "avisar", avisos.append), (abrir.traceback, "print_exc", lambda: None),
                                  (janela, "idioma_inicial", lambda: "es")):
            self.addCleanup(setattr, onde, nome, getattr(onde, nome))
            setattr(onde, nome, valor)
        self.addCleanup(sys.modules.__setitem__, "servidor", sys.modules.get("servidor"))
        sys.modules["servidor"] = NS(main=main)
        abrir.main()
        return avisos

    def test_abriu_e_fechou_sem_aviso(self):
        self.assertEqual(self.abrir(), [])
        self.assertEqual(self.abrir(SystemExit(0)), [])

    def test_mostra_o_motivo(self):
        self.assertEqual(self.abrir(SystemExit("Otro programa…")), ["Otro programa…"])
        aviso, = self.abrir(ImportError("DLL load failed"))
        self.assertTrue(aviso.startswith(textos.TODOS["es"]["abrir"]["falha"]))
        self.assertIn("ImportError: DLL load failed", aviso)


if __name__ == "__main__":
    unittest.main()
