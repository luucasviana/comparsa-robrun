"""Os testes da primeira versão, que continuam valendo. Rodar: python -m unittest test_tradutor"""
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

import chave as cofre
import ouvir
import servidor
import textos
import traduzir
from servicos import Claude
from traduzir import ErroTraducao, Tradutor


def detectar_volume(audio):
    fortes = np.flatnonzero(np.abs(audio) > 0.1)
    return [{"start": int(fortes[0]), "end": int(fortes[-1]) + 1}] if len(fortes) else []


class TestSegmentador(unittest.TestCase):
    def setUp(self):
        self.seg = ouvir.Segmentador(detectar_volume)
        self.fala = np.ones(ouvir.BLOCO, dtype=np.float32)
        self.silencio = np.zeros(ouvir.BLOCO, dtype=np.float32)

    def test_entrega_a_fala_inteira_depois_do_silencio(self):
        self.assertIsNone(self.seg.alimentar(self.fala))
        self.assertIsNone(self.seg.alimentar(self.fala))
        self.assertIsNone(self.seg.alimentar(self.silencio))
        self.assertEqual(len(self.seg.alimentar(self.silencio)), 2 * ouvir.BLOCO)
        self.assertIsNone(self.seg.alimentar(self.silencio))  # não repete

    def test_silencio_nao_acumula_memoria(self):
        for _ in range(50):
            self.assertIsNone(self.seg.alimentar(self.silencio))
        self.assertLessEqual(len(self.seg.buffer), ouvir.SOBRA)

    def test_fala_sem_pausa_e_cortada_no_limite(self):
        saidas = [self.seg.alimentar(self.fala) for _ in range(24)]
        self.assertEqual(len(saidas[-1]), ouvir.FALA_MAXIMA)


class ClienteFalso:
    def __init__(self, conteudo, parada="end_turn"):
        self.pedidos = []
        self.beta = NS(messages=NS(create=self.criar))
        self.resposta = NS(stop_reason=parada, content=[NS(type="text", text=conteudo)])

    def criar(self, **pedido):
        self.pedidos.append(pedido)
        return self.resposta


class TestTradutor(unittest.TestCase):
    def test_sugestoes_usam_persona_e_param_em_tres(self):
        item = {"intencao": "aceita", "texto": "hi", "pronuncia": "rái", "significado": "oi"}
        cliente = ClienteFalso(json.dumps({"respostas": [item] * 5}))
        persona = {"nome": "Paz", "descricao": "Evito briga."}
        saida = Tradutor(Claude(cliente=cliente)).sugerir([("Eu", "hey")], "en", persona)
        self.assertEqual(len(saida), 3)
        self.assertEqual(set(saida[0]), {"texto", "pronuncia", "significado"})  # a intenção é só para o modelo
        self.assertIn("Evito briga.", cliente.pedidos[0]["system"])

    def test_todo_par_de_idiomas_tem_o_pedido_completo(self):
        resposta = {"texto": "x", "pronuncia": "da IA", "significado": "x", "respostas": [{"texto": "hi", "pronuncia": "da IA", "significado": "x"}], "traducao": "x", "pedeResposta": True}
        for meu in textos.IDIOMAS:
            for deles in set(textos.DELES) - {meu}:
                cliente = ClienteFalso(json.dumps(resposta))
                t = Tradutor(Claude(cliente=cliente), meu=meu)
                r = t.traduzir_e_sugerir([("Outro jogador", "x")], deles, textos.tons(meu)[0])["respostas"][0]
                t.responder("x", deles), t.conferir("x", deles)
                self.assertEqual(r["pronuncia"] == "da IA", deles != "en", (meu, deles))  # só o inglês sai do dicionário
                for pedido in cliente.pedidos:
                    self.assertNotRegex(pedido["system"], r"\{\w*\}", (meu, deles))
                    self.assertIn(traduzir.DELES[deles], pedido["system"])
                for pedido in cliente.pedidos[:2] if deles != "en" else []:  # as frases prontas ensinam a escrever os sons
                    self.assertIn(textos.TODOS[meu]["prontas"][deles][0]["pronuncia"], pedido["system"])

    def test_recusa_vira_aviso(self):
        with self.assertRaises(ErroTraducao):
            Tradutor(Claude(cliente=ClienteFalso("", "refusal"))).traduzir("x")


class ServicoFalso:
    def __init__(self, quem="claude", chave=""):
        self.quem, self.chave = quem, chave

    def conferir(self):
        if self.chave.endswith("ruim"):
            raise ErroTraducao("Chave recusada.")
        return 0.0


class TradutorFalso:
    servico = ServicoFalso()

    def traduzir(self, fala):
        return {"traducao": "Amigo ou inimigo?", "pedeResposta": True}

    def sugerir(self, conversa, idioma, persona):
        raise ErroTraducao("Sem conexão.")

    def responder(self, texto, idioma):
        return {"texto": f"[{idioma}] {texto}", "pronuncia": "-"}


class OuvinteFalso:
    ligado = False

    def ligar(self):
        self.ligado = True

    def desligar(self):
        self.ligado = False


class TestPainel(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.arquivo = Path(self.pasta.name) / "config.json"
        self.app = servidor.App(TradutorFalso(), OuvinteFalso(), self.arquivo,
                                self.arquivo.with_name("chave.bin"), criar=ServicoFalso)
        self.app.config.update(meuIdioma="pt", idioma="en")  # num Windows em inglês, o de fábrica seria outro
        manipulador = type("P", (servidor.Pedido,), {"app": self.app})
        self.http = servidor.Servidor(("127.0.0.1", 0), manipulador)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)
        self.url = f"http://127.0.0.1:{self.http.server_port}"

    def post(self, caminho, dados, **cabecalhos):
        pedido = urllib.request.Request(self.url + caminho, json.dumps(dados).encode(), cabecalhos)
        try:
            with urllib.request.urlopen(pedido, timeout=5) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as erro:
            return erro.code, json.load(erro)

    def test_persona_e_salva_com_acentos(self):
        personas = [{"nome": "Irmão", "descricao": "Só na paz, sem confusão."}]
        codigo, _ = self.post("/config", {"personas": personas, "persona": 7})
        self.assertEqual(codigo, 200)
        salvo = json.loads(self.arquivo.read_text(encoding="utf-8"))
        self.assertEqual((salvo["personas"], salvo["persona"]), (personas, 0))

    def test_persona_vazia_e_recusada(self):
        codigo, _ = self.post("/config", {"personas": [{"nome": " ", "descricao": "x"}]})
        self.assertEqual(codigo, 400)
        self.assertFalse(self.arquivo.exists())

    def test_chave_fica_criptografada_e_nao_volta_ao_painel(self):
        codigo, resumo = self.post("/chave", {"chave": " sk-ant-teste-123\n"})
        self.assertEqual((codigo, resumo["temChave"]), (200, True))
        self.assertNotIn("sk-ant-teste-123", json.dumps(resumo))
        self.assertNotIn(b"sk-ant", self.app.arquivo_chave.read_bytes())
        self.assertEqual(cofre.ler(self.app.arquivo_chave), "sk-ant-teste-123")
        self.assertFalse(self.post("/chave/remover", {})[1]["temChave"])
        self.assertIsNone(cofre.ler(self.app.arquivo_chave))

    def test_chave_recusada_nao_substitui_a_que_funciona(self):
        self.post("/chave", {"chave": "sk-ant-boa"})
        self.assertEqual(self.post("/chave", {"chave": "sk-ant-ruim"})[0], 502)
        self.assertEqual(self.post("/chave", {"chave": "qualquer coisa"})[0], 400)
        self.assertEqual(cofre.ler(self.app.arquivo_chave), "sk-ant-boa")

    def test_limpar_apaga_o_contexto_das_sugestoes(self):
        self.app.ao_ouvir("Friendly?", "en")
        self.post("/responder", {"texto": "oi"})
        self.assertEqual(len(self.app.conversa), 2)
        self.assertEqual(self.post("/limpar", {})[0], 200)
        self.assertEqual(len(self.app.conversa), 0)

    def test_fala_que_virou_do_idioma_do_jogador_nao_entra(self):
        self.app.ao_ouvir("oi, tudo bem?", "pt")
        self.assertEqual((len(self.app.falas), len(self.app.conversa)), (0, 0))

    def test_outro_site_nao_controla_o_painel(self):
        try:
            self.assertEqual(self.post("/alternar", {}, Origin="https://exemplo.com")[0], 403)
        except ConnectionError:
            pass  # a recusa vem sem ler o pedido, e o Windows às vezes corta a conexão antes de a resposta chegar
        self.assertFalse(self.app.ouvinte.ligado)

    def test_liga_desliga_e_responde(self):
        self.post("/alternar", {})
        self.assertTrue(self.app.ouvinte.ligado)
        self.post("/alternar", {})
        self.assertFalse(self.app.ouvinte.ligado)
        self.assertEqual(self.post("/responder", {"texto": "oi"})[1]["texto"], "[en] oi")

    def test_falha_nas_sugestoes_nao_perde_a_traducao(self):
        with urllib.request.urlopen(self.url + "/eventos", timeout=5) as fluxo:
            def proximo():
                while True:
                    linha = fluxo.readline().decode()
                    if linha.startswith("data:"):
                        return json.loads(linha[5:])
            self.assertEqual(proximo()["tipo"], "inicio")
            self.app.ao_ouvir("Friendly?", "en")
            eventos = {e["tipo"]: e for e in (proximo(), proximo(), proximo())}
        self.assertEqual(eventos["traducao"]["valor"], "Amigo ou inimigo?")
        self.assertEqual(eventos["sugestoes"]["erro"], "Sem conexão.")


if __name__ == "__main__":
    unittest.main()
