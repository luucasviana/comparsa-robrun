"""Os textos que saem no instalador: os LEIA-ME da pasta zipada e os termos de uso."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).with_name("instalador")))
import abrir
import montar
import servidor
import versao


def ler(nome, pasta=montar.RAIZ):
    return (pasta / nome).read_text(encoding="utf-8")


class Textos(unittest.TestCase):
    def test_o_txt_fica_limpo_e_com_os_passos_numerados(self):
        for origem in montar.LEIA:
            with self.subTest(origem):
                texto = montar.em_txt(ler(origem))
                for marca in ("<!--", "**", "](", "\n#", "\n1. 1. "):
                    self.assertNotIn(marca, texto)
                self.assertRegex(texto, r"\n1\. .+\n(   .+\n)*2\. ")
                self.assertLessEqual(max(map(len, texto.splitlines())), 78)

    def test_o_que_e_do_github_nao_vai_no_txt_e_o_contrario_tambem(self):
        md = "a\n<!-- só no GitHub -->\nb\n<!-- fim -->\n<!-- só no TXT\nc\nfim -->\nd\n"
        self.assertEqual(montar.em_txt(md).split(), ["a", "c", "d"])

    def test_os_termos_guardam_acentos_e_chaves(self):
        rtf = montar.em_rtf("# Fora\n\n## Só isto\n\nação {x}\n")
        self.assertNotIn("Fora", rtf)
        self.assertIn(r"\b S\u243? isto", rtf)
        self.assertIn(r"a\u231?\u227?o \u123?x\u125?", rtf)

    def test_os_tres_idiomas_tem_as_mesmas_partes(self):
        def partes(texto):
            return [re.match(r"#+|1\.|-|!|<!--|", linha)[0] for linha in texto.splitlines() if linha.strip()]
        self.assertEqual(partes(ler("README.md")), partes(ler("README.en.md")))
        self.assertEqual(partes(ler("README.md")), partes(ler("README.es.md")))
        for idioma in ("en", "es"):
            self.assertEqual(partes(ler("pt.md", montar.AQUI / "termos")), partes(ler(f"{idioma}.md", montar.AQUI / "termos")))

    def test_o_botao_atualizar_anuncia_esta_versao(self):
        anuncio = json.loads(ler("versao.json"))
        self.assertEqual(anuncio["versao"], versao.VERSAO)
        self.assertRegex(anuncio["sha256"], r"^[0-9a-f]{64}$")

    def test_o_instalador_espera_as_mesmas_travas_do_programa(self):
        iss = ler("comparsa.iss", montar.AQUI)
        self.assertIn(f"AppMutex={abrir.ABERTO}\n", iss)
        self.assertIn(f'CheckForMutexes(\'{abrir.ABERTO},', iss)
        self.assertIn(f'#define Janela "Comparsa http://127.0.0.1:{servidor.PORTA}"', iss)  # a trava do moldura.py


if __name__ == "__main__":
    unittest.main()
