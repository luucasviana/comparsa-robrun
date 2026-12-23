"""Baixar, conferir e chamar o instalador, com um servidor local. Rodar: python -m unittest test_atualizacao"""
import hashlib
import io
import sys
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace as NS

import atualizacao
import versao


def zipado(**arquivos):
    junto = io.BytesIO()
    with zipfile.ZipFile(junto, "w") as z:
        for nome, dado in arquivos.items():
            z.writestr(nome.replace("_", "-") + ".exe", dado)
    return junto.getvalue()


BOM = zipado(Comparsa_Setup=b"x" * 600_000, outro=b"y")


class TestBaixar(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta, self.corpo, self.anunciado = Path(pasta.name) / "atualizacao", BOM, None
        teste = self

        class P(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Length", str(teste.anunciado or len(teste.corpo)))
                self.end_headers()
                self.wfile.write(teste.corpo)

            def log_message(self, *_):
                pass
        servidor = HTTPServer(("127.0.0.1", 0), P)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        self.url, self.andou = f"http://127.0.0.1:{servidor.server_port}/", []

    def baixar(self, corpo=BOM, **mais):
        return atualizacao.baixar(self.url, hashlib.sha256(corpo).hexdigest(), self.pasta, lambda *a: self.andou.append(a), **mais)

    def test_baixa_e_tira_so_o_instalador(self):
        self.pasta.mkdir()
        (self.pasta / "velho.exe").write_text("de outra vez")
        self.assertEqual(self.baixar().read_bytes(), b"x" * 600_000)
        self.assertEqual([a.name for a in self.pasta.iterdir()], ["Comparsa-Setup.exe"])
        self.assertEqual(self.andou[-1], (len(BOM), len(BOM)))

    def test_arquivo_trocado_ou_pela_metade_nao_serve(self):
        self.corpo = zipado(Comparsa_Setup=b"outro")
        self.assertRaises(ValueError, self.baixar)
        self.corpo, self.anunciado = BOM[:300_000], len(BOM)  # a internet caiu no meio
        self.assertRaises((ValueError, OSError), self.baixar)
        self.assertFalse((self.pasta / "Comparsa-Setup.exe").exists())

    def test_cancelar_para_o_download(self):
        self.assertRaises(atualizacao.Cancelou, self.baixar, cancelado=lambda: True)

    def test_sem_espaco_nem_comeca(self):
        original = atualizacao.shutil.disk_usage
        self.addCleanup(setattr, atualizacao.shutil, "disk_usage", original)
        atualizacao.shutil.disk_usage = lambda _: NS(free=1000)
        self.assertRaises(OSError, self.baixar)
        self.assertEqual(self.andou, [])


class TestInstalar(unittest.TestCase):
    def chamar(self, codigo, espera):
        pedidos, original = [], atualizacao.subprocess.Popen
        self.addCleanup(setattr, atualizacao.subprocess, "Popen", original)

        def abrir(comando, cwd):
            pedidos.append((comando[1:], cwd))
            processo = original([sys.executable, "-c", codigo])
            self.addCleanup(processo.wait)
            return processo
        atualizacao.subprocess.Popen = abrir
        atualizacao.instalar(Path("C:/x/Comparsa-Setup.exe"), "es", espera)
        return pedidos

    def test_chama_em_silencio_no_idioma_da_pessoa_e_fora_da_pasta_do_programa(self):
        (comando, cwd), = self.chamar("import time; time.sleep(1)", 0.1)
        self.assertEqual(comando, ["/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/ATUALIZAR", "/LANG=es"])
        self.assertEqual(cwd, Path("C:/x"))

    def test_instalador_que_sai_logo_e_falha(self):
        self.assertRaises(OSError, self.chamar, "raise SystemExit(1)", 10)


class TestAnuncio(unittest.TestCase):
    def test_so_aceita_soma_bem_escrita(self):
        original = versao.urllib.request.urlopen
        self.addCleanup(setattr, versao.urllib.request, "urlopen", original)
        for soma, vale in (("A" * 64, "a" * 64), ("a" * 63, ""), ("../x", "")):
            versao.urllib.request.urlopen = lambda *a, **k: io.BytesIO(b'{"versao": "9.0.0", "sha256": "%s"}' % soma.encode())
            self.assertEqual(versao.conferir()["sha256"], vale)


if __name__ == "__main__":
    unittest.main()
