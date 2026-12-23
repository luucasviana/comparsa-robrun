"""Preferências, versão nova, janela e textos. Rodar: python -m unittest test_preferencias"""
import json
import re
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import janela
import preferencias
import textos
import versao
from pronuncia import pronunciar

AQUI = Path(__file__).parent


class ComPasta(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.arquivo = Path(pasta.name) / "novo" / "config.json"
        self.antigo = Path(pasta.name) / "antigo.json"
        self.arquivo.parent.mkdir()


class TestPreferencias(ComPasta):
    def test_primeira_vez(self):
        c = preferencias.carregar(self.arquivo, self.antigo, (), "es")
        self.assertEqual((c["meuIdioma"], c["configurado"], c["quemTraduz"], c["personas"][0]["nome"]), ("es", False, "", "Paz y amistad"))
        c = preferencias.carregar(self.arquivo, self.antigo, (), "en")
        self.assertEqual((c["idioma"], c["personas"][0]["nome"]), ("auto", "Friendly"))

    def test_arquivo_da_primeira_versao(self):
        minhas = [{"nome": "Irmão", "descricao": "Só na paz."}]
        for sugestoes, modelo, esperado in ((True, "claude-opus-5-5", ("auto", "melhor")), (False, "claude-haiku-5-5", ("nunca", "economica"))):
            self.antigo.write_text(json.dumps({"modelo": modelo, "sugestoes": sugestoes, "idioma": "auto", "persona": 0, "personas": minhas,
                                               "transcricao": "small"}), encoding="utf-8")
            c = preferencias.carregar(self.arquivo, self.antigo, ["claude"], "es")
            self.assertEqual((c["sugestoes"], c["qualidade"]), esperado)
            self.assertEqual((c["personas"], c["idioma"], c["quemTraduz"], c["configurado"], c["meuIdioma"]), (minhas, "auto", "claude", True, "pt"))

    def test_o_novo_vence_o_antigo(self):
        self.antigo.write_text('{"idioma": "ru"}', encoding="utf-8")
        preferencias.salvar(self.arquivo, {**preferencias.PADRAO, "idioma": "en"})
        self.assertEqual(preferencias.carregar(self.arquivo, self.antigo)["idioma"], "en")

    def test_arquivo_estragado_vira_padrao_e_fica_guardado(self):
        self.arquivo.write_text("{quebrado", encoding="utf-8")
        self.assertEqual(preferencias.carregar(self.arquivo)["idioma"], "en")
        self.assertEqual(self.arquivo.with_name("config.estragado.json").read_text(encoding="utf-8"), "{quebrado")

    def test_arquivo_estragado_nao_escolhe_sozinho_quem_traduz(self):
        self.arquivo.write_text("\0\0\0", encoding="utf-8")  # quem estava no Google grátis não pode passar a pagar o Claude
        c = preferencias.carregar(self.arquivo, guardadas=["claude"])
        self.assertEqual((c["quemTraduz"], c["configurado"]), ("", True))

    def test_quem_tem_chave_nao_volta_a_primeira_vez(self):
        for guardadas, quem in ((["google"], "google"), (["claude", "gpt"], "")):  # com duas, não dá para saber qual estava em uso
            c = preferencias.carregar(self.arquivo, guardadas=guardadas)
            self.assertEqual((c["quemTraduz"], c["configurado"]), (quem, True))

    def test_campo_de_outra_versao_nao_derruba_o_resto(self):
        self.arquivo.write_text(json.dumps({"idioma": "ko", "qualidade": "economica", "personas": [], "persona": "x", "googleHoje": 3,
                                            "campoNovo": 1}), encoding="utf-8")
        c = preferencias.carregar(self.arquivo)
        self.assertEqual((c["idioma"], c["qualidade"], len(c["personas"]), c["persona"]), ("en", "economica", 3, 0))
        self.assertNotIn("campoNovo", c)

    def test_painel_so_muda_o_que_pode(self):
        self.assertEqual(preferencias.validar({"idioma": "ru", "quemTraduz": "gpt", "googleHoje": {}, "x": 1}), {"idioma": "ru"})
        for ruim in ({"idioma": "ko"}, {"idioma": ["en"]}, {"sugestoes": True}, {"semChave": "sim"}, {"persona": "1"}, {"personas": "abc"},
                     {"personas": [{"nome": "x"}]}, {"personas": [None]}):
            with self.assertRaises(ValueError, msg=ruim):
                preferencias.validar(ruim)

    def test_trocar_de_idioma_so_troca_os_tons_de_fabrica(self):
        meu = {"nome": "Meu", "descricao": "Do meu jeito."}
        antes = {**preferencias.PADRAO, "personas": [textos.tons("pt")[1], meu]}
        depois = preferencias.juntar(antes, {"meuIdioma": "es"})
        self.assertEqual(depois["personas"], [textos.tons("es")[1], meu])

    def test_idioma_deles_nunca_e_o_do_jogador(self):
        def troca(meu, deles, **novo):
            return preferencias.juntar({**preferencias.PADRAO, "meuIdioma": meu, "idioma": deles}, novo)["idioma"]
        self.assertEqual(troca("pt", "en", meuIdioma="en"), "auto")  # o de fábrica acompanha
        self.assertEqual(troca("en", "auto", meuIdioma="pt"), "en")
        self.assertEqual(troca("es", "pt", meuIdioma="pt"), "en")    # bateu com o novo
        self.assertEqual(troca("pt", "ru", meuIdioma="es"), "ru")    # escolhido pela pessoa: fica
        self.assertEqual(troca("pt", "auto", meuIdioma="es"), "auto")
        self.assertEqual(troca("pt", "en", idioma="pt"), "en")
        self.assertEqual(troca("pt", "en", idioma="es"), "es")
        for deles in ("en", "auto", "ru"):  # abriu em inglês só para ver e voltou: tudo como estava
            foi = preferencias.juntar({**preferencias.PADRAO, "idioma": deles}, {"meuIdioma": "en"})
            self.assertEqual(preferencias.juntar(foi, {"meuIdioma": "pt"})["idioma"], deles)
        self.arquivo.write_text('{"meuIdioma": "en", "idioma": "en"}', encoding="utf-8")
        self.assertEqual(preferencias.carregar(self.arquivo)["idioma"], "auto")


class TestVersao(unittest.TestCase):
    def responder(self, corpo):
        class Pagina(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(corpo)
        http = HTTPServer(("127.0.0.1", 0), Pagina)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)
        return versao.conferir(f"http://127.0.0.1:{http.server_port}")

    def test_compara_numero_e_nao_texto(self):
        self.assertTrue(versao.mais_nova("1.10.0", "1.9.9"))
        self.assertFalse(versao.mais_nova("1.0.0", "1.0.0"))

    def test_versao_nova_com_recado(self):
        recado = {"id": "kefir-1", "pt": "A Kefir   respondeu.", "es": "Kefir respondió.", "en": "Kefir replied.", "link": "https://golpe"}
        achado = self.responder(json.dumps({"versao": "9.0.0", "recado": recado, "pagina": "https://golpe"}).encode())
        self.assertEqual(achado, {"versao": "9.0.0", "recado": {"id": "kefir-1", "pt": "A Kefir respondeu.", "es": "Kefir respondió.", "en": "Kefir replied."}})

    def test_mesma_versao(self):
        self.assertEqual(self.responder(json.dumps({"versao": versao.VERSAO}).encode()), {"versao": "", "recado": None})

    def test_resposta_estranha_e_ignorada(self):
        for corpo in (b"<html>404</html>", b"[]", b"{}", b'{"versao": "9.0.0; rm"}', b'{"versao": 9}', b"\xff\xfe"):
            self.assertIsNone(self.responder(corpo), corpo)
        self.assertIsNone(self.responder(b'{"versao": "9.0.0", "x": "' + b"a" * 30_000 + b'"}'))
        self.assertEqual(self.responder(b'{"versao": "9.0.0", "recado": {"id": "1", "pt": 3}}')["recado"], None)


class TestJanela(unittest.TestCase):
    def test_lugar(self):
        em_pe = [(True, 0, 0, 1920, 1040), (False, -1080, -200, 1080, 1920)]
        self.assertEqual(janela.lugar_da_janela(em_pe), (-1080, -200, 1080, 1920))
        self.assertEqual(janela.lugar_da_janela(em_pe[:1]), (0, 0, 1000, 1040))
        self.assertEqual(janela.lugar_da_janela([(True, 0, 0, 800, 560)]), (0, 0, 800, 560))
        self.assertEqual(janela.lugar_da_janela([]), (0, 0, 1000, 900))

    def test_o_edge_do_painel_nao_sincroniza_nem_guarda_o_que_e_digitado(self):
        comandos, antes = [], dict(janela.os.environ)
        self.addCleanup(lambda: (janela.os.environ.clear(), janela.os.environ.update(antes)))
        original, janela.subprocess.Popen = janela.subprocess.Popen, comandos.append
        self.addCleanup(setattr, janela.subprocess, "Popen", original)
        with tempfile.TemporaryDirectory() as pasta:
            edge = Path(pasta) / "Microsoft/Edge/Application/msedge.exe"
            edge.parent.mkdir(parents=True)
            edge.touch()
            janela.os.environ["ProgramFiles(x86)"] = pasta
            janela.abrir_no_edge("http://127.0.0.1:1", Path(pasta))
            ajustes = Path(pasta) / "edge/Default/Preferences"
            self.assertEqual(json.loads(ajustes.read_text(encoding="utf-8")), {"credentials_enable_service": False, "autofill": {"profile_enabled": False}})
            ajustes.write_text("{}", encoding="utf-8")  # daqui em diante o arquivo é do Edge
            janela.abrir_no_edge("http://127.0.0.1:1", Path(pasta))
            self.assertEqual(ajustes.read_text(encoding="utf-8"), "{}")
        for comando in comandos:
            self.assertLessEqual({"--disable-sync", "--disable-extensions"}, set(comando))
        self.assertEqual([any("--window-position" in c for c in comando) for comando in comandos], [True, False])

    def test_le_os_monitores_deste_pc(self):
        self.assertEqual(sum(m[0] for m in janela.monitores()), 1)


class TestTextos(unittest.TestCase):
    def folhas(self, dado, caminho=""):
        if isinstance(dado, dict):
            for chave, valor in dado.items():
                yield from self.folhas(valor, f"{caminho}.{chave}")
        elif isinstance(dado, list):
            for i, valor in enumerate(dado):
                yield from self.folhas(valor, f"{caminho}[{i}]")
        else:
            yield caminho, dado

    def test_os_idiomas_tem_os_mesmos_textos(self):
        pt, *outros = ({c: t for c, t in self.folhas(textos.TODOS[i]) if not c.startswith(".prontas")} for i in textos.IDIOMAS)
        for outro in outros:
            self.assertEqual(set(pt), set(outro))
            for caminho in pt:
                self.assertEqual(sorted(re.findall(r"\{\w+\}", pt[caminho])), sorted(re.findall(r"\{\w+\}", outro[caminho])), caminho)
        for idioma in textos.IDIOMAS:
            for caminho, texto in self.folhas(textos.TODOS[idioma]):
                self.assertTrue(texto.strip(), caminho)
                self.assertNotRegex(texto, "[—–]", caminho)

    def test_todo_texto_usado_no_painel_existe_e_nenhum_sobra(self):
        js = (AQUI / "painel" / "painel.js").read_text(encoding="utf-8")
        usados = set(re.findall(r"""\bT\(\s*['"]([\w-]*\w)['"]""", js))
        tela = textos.TODOS["pt"]["tela"]
        self.assertEqual(usados - set(tela), set())
        sobra = {c for c in tela if c not in usados and not re.search(rf"['\"`]{re.escape(c)}['\"`]", js) and not c.startswith(("custo-", "sobre-"))}
        self.assertEqual(sobra, set())

    def test_frases_prontas_sao_as_medidas(self):
        medidas = ["ai ém frénli.", "dôunt chút!", "léts plêi tuguéder!", "nôu fáit, plíz.", "mai ínglich iz béd.", "slôu dáun, plíz.",
                   "uêit a séc.", "ténks!"]
        self.assertEqual([pronunciar(p["texto"]) for p in textos.TODOS["pt"]["prontas"]["en"]], medidas)

    def test_frases_prontas_em_todos_os_idiomas_deles(self):
        ditas = {}
        for meu in textos.IDIOMAS:
            prontas = textos.TODOS[meu]["prontas"]
            self.assertEqual(set(prontas), set(textos.DELES) - {meu})
            for deles, frases in prontas.items():
                self.assertEqual(len(frases), 8)
                self.assertEqual([p["texto"] for p in frases], ditas.setdefault(deles, [p["texto"] for p in frases]), (meu, deles))
                self.assertTrue(all(p["significado"] and (deles == "en" or p["pronuncia"]) for p in frases), (meu, deles))


if __name__ == "__main__":
    unittest.main()
