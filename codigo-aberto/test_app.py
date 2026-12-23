"""O fluxo inteiro do servidor, com quem traduz e quem ouve de mentira. Rodar: python -m unittest test_app"""
import io
import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace as NS

import truststore

import chave as cofre
import preferencias
import servicos
import servidor
from servicos import ErroTraducao

RESPOSTAS = [{"texto": "I am friendly.", "pronuncia": "-", "significado": "Sou amigo."}]


class Servico:
    """Responde pelo formato pedido. `erro` faz falhar; `espera` segura a resposta até ser liberada."""

    def __init__(self, quem="claude", chave="", **ajustes):
        self.quem, self.chave, self.erro, self.pedidos = quem, chave, None, []
        self.pede, self.preco, self.espera = True, 0.01, None
        self.__dict__.update(ajustes)

    def pedir(self, instrucao, texto, formato, qualidade="melhor", urgente=True):
        self.pedidos.append((sorted(formato["properties"]), texto, qualidade, instrucao))
        if self.espera:
            self.espera.wait(5)
        if self.erro:
            raise self.erro if isinstance(self.erro, ErroTraducao) else ErroTraducao(codigo=self.erro)
        campos = {"traducao": "Oi.", "pedeResposta": self.pede, "respostas": RESPOSTAS if self.pede else [], "texto": "Wait for me.",
                  "pronuncia": "-", "significado": "Me espera."}
        return {c: campos[c] for c in formato["properties"]}, self.preco

    def conferir(self):
        if self.erro:
            raise ErroTraducao(codigo=self.erro)
        return 0.0001

    def feitos(self):
        return ["+".join(p[0]) for p in self.pedidos]


class Ouvinte:
    ligado = False

    def ligar(self):
        self.ligado = True

    def desligar(self):
        self.ligado = False

    def preparar(self):
        self.preparou = True


TRADUZIR, SUGERIR, JUNTO = "pedeResposta+traducao", "respostas", "pedeResposta+respostas+traducao"


class ComApp(unittest.TestCase):
    quem = "claude"

    def setUp(self):
        pasta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)  # uma gravação pode estar terminando
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.criados, self.abertos, self.ajustes = [], [], {}
        if self.quem:
            preferencias.salvar(self.pasta / "config.json", {**preferencias.PADRAO, "quemTraduz": self.quem, "configurado": True})
            nome = "chave.bin" if self.quem == "claude" else f"chave-{self.quem}.bin"
            cofre.salvar("guardada", self.pasta / nome)
        self.app = self.novo_app()
        self.fila = servidor.queue.Queue()
        self.app.clientes.add(self.fila)

    def novo_app(self):
        def criar(quem, chave):
            self.criados.append(Servico(quem, chave, **self.ajustes))
            return self.criados[-1]
        return servidor.App(ouvinte=Ouvinte(), arquivo=self.pasta / "config.json", arquivo_chave=self.pasta / "chave.bin", criar=criar,
                            abrir=self.abertos.append)

    @property
    def servico(self):
        return self.app.tradutor.servico

    def evento(self, tipo, segundos=3):
        """O próximo evento desse tipo; os outros são guardados em `passaram`."""
        self.passaram, fim = [], time.monotonic() + segundos
        while True:
            try:
                e = self.fila.get(timeout=max(0.01, fim - time.monotonic()))
            except servidor.queue.Empty:
                self.fail(f"não chegou {tipo}; passaram {self.passaram}")
            if e["tipo"] == tipo:
                return e
            self.passaram.append(e)

    def calma(self, segundos=0.15):
        time.sleep(segundos)
        eventos = []
        while not self.fila.empty():
            eventos.append(self.fila.get())
        return eventos


class TestSugestoes(ComApp):
    def test_pergunta_pede_na_hora(self):
        self.app.ao_ouvir("Are you friendly?", "en")
        self.assertTrue(self.evento("fala")["sugerir"])
        self.assertEqual(self.evento("sugestoes")["valor"][0]["pronuncia"], "ai ém frénli.")
        self.calma()
        self.assertEqual(sorted(self.servico.feitos()), [TRADUZIR, SUGERIR])

    def test_sem_pergunta_espera_a_traducao_dizer(self):
        self.app.ao_ouvir("Come with me", "en")
        self.assertFalse(self.evento("fala")["sugerir"])
        self.assertTrue(self.evento("traducao")["pedeResposta"])
        self.evento("sugestoes")
        self.servico.pede = False
        self.app.ao_ouvir("Run!", "en")
        self.assertFalse(self.evento("traducao")["pedeResposta"])
        self.assertNotIn("sugestoes", [e["tipo"] for e in self.calma()])
        self.assertEqual(self.servico.feitos(), [TRADUZIR, SUGERIR, TRADUZIR])

    def test_sempre_e_nunca(self):
        self.servico.pede = False
        self.app.configurar({"sugestoes": "sempre"})
        self.app.ao_ouvir("Run!", "en")
        self.calma()
        self.app.configurar({"sugestoes": "nunca"})
        self.app.ao_ouvir("Friendly?", "en")
        self.calma()
        self.assertEqual(sorted(self.servico.feitos()), [TRADUZIR, TRADUZIR, SUGERIR])

    def test_pedir_mesmo_assim(self):
        self.servico.pede = False
        self.app.ao_ouvir("Run!", "en")
        numero = self.evento("traducao")["id"]
        self.servico.pede = True
        self.app.refazer(numero, "sugestoes")
        self.assertEqual(self.evento("sugestoes")["id"], numero)
        for ruim in ((99, "sugestoes"), (numero, "outra"), (None, "traducao")):
            with self.assertRaises(ValueError):
                self.app.refazer(*ruim)

    def test_resposta_escolhida_entra_na_conversa(self):
        self.app.ao_ouvir("Friendly?", "en")
        self.evento("sugestoes")
        self.app.escolher("I am friendly.")
        self.app.ao_ouvir("Ok, wanna play?", "en")
        self.evento("sugestoes")
        self.assertIn("Eu: I am friendly.\nOutro jogador: Ok, wanna play?", [p[1] for p in self.servico.pedidos if p[0] == ["respostas"]][-1])


    def test_refazer_a_traducao_nao_paga_as_sugestoes_de_novo(self):
        self.app.ao_ouvir("Friendly?", "en")
        numero = self.evento("sugestoes")["id"]
        self.calma()
        self.app.refazer(numero, "traducao")
        self.evento("traducao")
        self.assertNotIn("sugestoes", [e["tipo"] for e in self.calma()])
        self.assertEqual(sorted(self.servico.feitos()), [TRADUZIR, TRADUZIR, SUGERIR])

    def test_se_as_sugestoes_falharam_a_traducao_refeita_traz_outras(self):
        self.servico.erro = "demora"
        self.app.ao_ouvir("Friendly?", "en")
        self.calma()
        self.servico.erro = None
        self.app.refazer(1, "traducao")
        self.assertEqual(self.evento("sugestoes")["valor"][0]["significado"], "Sou amigo.")


class TestGoogle(ComApp):
    quem = "google"

    def test_um_pedido_so_e_conta_as_falas(self):
        self.app.ao_ouvir("Friendly?", "en")
        self.assertFalse(self.evento("fala")["sugerir"])
        self.evento("traducao")
        self.evento("sugestoes")
        self.calma()
        self.assertEqual(self.servico.feitos(), [JUNTO])
        self.assertEqual(self.app.resumo()["gasto"]["falasHoje"], 1)
        self.assertEqual(self.novo_app().resumo()["gasto"]["falasHoje"], 1)  # sobrevive a fechar e abrir

    def test_disco_cheio_nao_perde_a_traducao(self):
        original, preferencias.salvar = preferencias.salvar, lambda *_: (_ for _ in ()).throw(OSError(28, "sem espaço"))
        self.addCleanup(setattr, preferencias, "salvar", original)
        self.app.ao_ouvir("Friendly?", "en")
        self.assertEqual(self.evento("traducao")["valor"], "Oi.")
        self.evento("sugestoes")
        self.assertNotIn("traducao", [e["tipo"] for e in self.calma()])

    def test_nunca_pede_so_a_traducao(self):
        self.app.configurar({"sugestoes": "nunca"})
        self.app.ao_ouvir("Friendly?", "en")
        self.evento("traducao")
        self.assertEqual(self.servico.feitos(), [TRADUZIR])

    def test_limite_do_dia_para_e_volta_na_hora(self):
        volta = datetime.now(timezone.utc) + timedelta(hours=3)
        self.servico.erro = ErroTraducao(codigo="limite", volta=volta)
        self.app.ao_ouvir("Hey", "en")
        self.assertEqual(self.evento("parada")["valor"], {"motivo": "limite", "volta": volta.isoformat()})
        self.app.ao_ouvir("Hey again", "en")
        self.assertEqual(self.evento("traducao")["codigo"], "limite")
        self.assertEqual(self.evento("traducao")["codigo"], "limite")
        self.assertEqual(len(self.servico.pedidos), 1)
        self.app.soltar_limite()
        self.assertTrue(self.app.parada)
        self.app.parada["volta"] = datetime.now(timezone.utc) - timedelta(seconds=1)
        self.app.soltar_limite()
        self.assertIsNone(self.evento("parada")["valor"])


class TestParadas(ComApp):
    def test_credito_tenta_uma_vez_por_minuto_e_volta_sozinho(self):
        self.servico.erro = "credito"
        self.app.ao_ouvir("Friendly?", "en")
        e = self.evento("traducao")
        self.assertEqual((e["codigo"], e["erro"]), ("credito", "Acabou o crédito do Claude."))
        self.calma()
        antes = len(self.servico.pedidos)
        self.app.ao_ouvir("Hey?", "en")
        self.assertEqual(self.evento("traducao")["codigo"], "credito")
        self.assertEqual(len(self.servico.pedidos), antes)
        self.app.parada["tentou"] -= 61
        self.servico.erro = None
        self.app.ao_ouvir("Hello?", "en")
        self.assertFalse(self.evento("fala")["sugerir"])  # parado, tenta só a tradução
        self.assertEqual(self.evento("traducao")["valor"], "Oi.")
        self.assertIsNone(self.app.resumo()["parada"])

    def test_pagou_e_voltou_ao_painel(self):
        self.app.conferir_credito()  # sem parada, não faz nada
        self.servico.erro = "credito"
        self.app.ao_ouvir("Hey", "en")
        self.evento("parada")
        self.calma()
        with self.assertRaises(ErroTraducao):
            self.app.conferir_credito()
        self.assertTrue(self.app.parada)
        self.servico.erro = None
        self.app.conferir_credito()
        self.assertIsNone(self.app.parada)

    def test_chave_recusada_nao_tenta_mais(self):
        self.servico.erro = "chave"
        self.app.ao_ouvir("Hey", "en")
        self.evento("parada")
        self.app.parada["tentou"] -= 9999
        self.app.ao_ouvir("Hey", "en")
        self.calma()
        self.assertEqual(len(self.servico.pedidos), 1)

    def test_falha_de_uma_fala_nao_para_as_outras(self):
        for codigo in ("internet", "demora", "fora", "muitos", "recusa", "falha"):
            self.servico.erro = codigo
            self.app.ao_ouvir("Hey", "en")
            self.assertEqual(self.evento("traducao")["codigo"], codigo)
            self.assertIsNone(self.app.parada)

    def test_erro_inesperado_vira_aviso_sem_detalhe(self):
        self.servico.pedir = lambda *a, **k: 1 / 0
        self.app.ao_ouvir("Hey", "en")
        self.assertEqual(self.evento("traducao")["erro"], "Essa eu não consegui traduzir.")

    def test_sem_chave_nao_chama_ninguem(self):
        self.app.remover_chave()
        self.app.ao_ouvir("Hey", "en")
        self.assertEqual(self.evento("traducao")["codigo"], "semchave")
        with self.assertRaises(ErroTraducao):
            self.app.responder("oi")


class TestLimpar(ComApp):
    def test_resposta_a_caminho_nao_volta_depois_de_limpar(self):
        self.servico.espera = threading.Event()
        self.app.ao_ouvir("Friendly?", "en")
        saida = []
        digitada = threading.Thread(target=lambda: saida.append(self.app.responder("me espera")))
        digitada.start()
        time.sleep(0.1)
        self.app.limpar()
        self.servico.espera.set()
        digitada.join(3)
        self.assertEqual([e["tipo"] for e in self.calma() if e["tipo"] in ("traducao", "sugestoes")], [])
        self.assertTrue(saida[0]["descartada"])
        self.assertEqual(len(self.app.conversa), 0)

    def test_conversa_apagada_nao_e_enviada_para_sugerir(self):
        self.servico.espera = threading.Event()
        self.app.ao_ouvir("Come with me", "en")
        time.sleep(0.1)
        self.app.limpar()
        self.servico.espera.set()
        self.calma()
        self.assertEqual(self.servico.feitos(), [TRADUZIR])

    def test_guarda_so_as_ultimas_falas(self):
        for i in range(60):
            self.app.ao_ouvir(f"{i}", "en")
        self.assertEqual(len(self.app.falas), servidor.FALAS_GUARDADAS)


class TestDigitar(ComApp):
    def test_conferir_ve_so_o_ingles(self):
        r = self.app.responder("me espera na saída")
        self.assertEqual((r["texto"], r["pronuncia"], r["idioma"]), ("Wait for me.", "uêit for mí.", "en"))
        self.assertEqual(self.app.conferir(r["texto"], r["idioma"]), {"significado": "Me espera."})
        self.assertNotIn("saída", self.servico.pedidos[-1][1] + self.servico.pedidos[-1][3])

    def test_automatico_responde_no_idioma_da_ultima_fala(self):
        self.app.configurar({"idioma": "auto"})
        self.assertEqual(self.app.resumo()["deles"], "en")  # ninguém falou ainda
        self.app.ao_ouvir("Привет", "ru")
        self.assertEqual(self.app.resumo()["deles"], "ru")
        self.calma()
        self.app.responder("oi")
        self.assertIn("russo", self.servico.pedidos[-1][3])

    def test_quem_fala_ingles_responde_nos_outros_idiomas(self):
        self.app.ao_ouvir("Hey", "en")
        self.app.configurar({"meuIdioma": "en"})
        self.assertEqual([self.app.resumo()[c] for c in ("idioma", "deles")], ["auto", "pt"])  # nunca no idioma do próprio jogador
        self.app.ao_ouvir("Hola", "es")
        self.calma()
        r = self.app.responder("wait for me")
        self.assertIn("espanhol", self.servico.pedidos[-1][3])
        self.assertEqual((r["idioma"], r["pronuncia"]), ("es", "-"))  # fora do inglês, vale a grafia da IA

    def test_soma_o_gasto(self):
        self.app.ao_ouvir("Friendly?", "en")
        self.calma()
        self.app.responder("oi")
        self.assertEqual(self.app.resumo()["gasto"]["dolares"], 0.03)

    def test_qualidade_e_idioma_do_jogador_chegam_ao_pedido(self):
        self.app.configurar({"qualidade": "economica", "meuIdioma": "es"})
        self.app.ao_ouvir("Hey", "en")
        self.calma()
        self.assertEqual(self.servico.pedidos[0][2], "economica")
        self.assertIn("espanhol", self.servico.pedidos[0][3])
        self.assertEqual(self.app.config["personas"][0]["nome"], "Paz y amistad")


class TestChaves(ComApp):
    def test_trocar_guarda_a_anterior(self):
        r = self.app.definir_chave("AIza" + "x" * 35)
        self.assertEqual((r["conectou"], r["quemTraduz"], r["chaves"]), ("google", "google", ["google", "claude"]))
        self.assertEqual(cofre.ler(self.pasta / "chave.bin"), "guardada")
        self.app.trocar_quem("claude")
        self.assertEqual((self.servico.quem, self.servico.chave), ("claude", "guardada"))
        self.app.remover_chave("google")
        self.assertEqual((self.app.resumo()["chaves"], self.app.resumo()["quemTraduz"]), (["claude"], "claude"))
        with self.assertRaises(ErroTraducao):
            self.app.trocar_quem("google")
        self.assertEqual(self.novo_app().resumo()["quemTraduz"], "claude")

    def test_chave_que_nao_da_para_reconhecer_nao_sai_do_pc(self):
        self.assertEqual(self.app.definir_chave("sk-0123456789"), {"pergunta": "gpt"})
        for chave, codigo in (("gsk_abc", "outroservico"), ("sk-or-v1-x", "outroservico"), ("bom dia", "naochave"), ("", "naochave")):
            with self.assertRaises(ErroTraducao) as caso:
                self.app.definir_chave(chave)
            self.assertEqual(caso.exception.codigo, codigo)
        self.assertEqual(len(self.criados), 1)  # só a que já estava em uso
        self.assertEqual(self.app.definir_chave("sk-0123456789", "gpt")["conectou"], "gpt")

    def test_chave_certa_sem_credito_fica_guardada_sem_trocar(self):
        self.ajustes = {"erro": "credito"}
        r = self.app.definir_chave("sk-proj-nova")
        self.assertEqual((r["aviso"], r["quemTraduz"], r["chaves"], r["parada"]), ("credito", "claude", ["claude", "gpt"], None))

    def test_resposta_atrasada_de_quem_foi_trocado_nao_para_o_novo(self):
        velho = self.servico
        velho.espera, velho.erro = threading.Event(), "credito"
        self.app.ao_ouvir("Hey", "en")
        self.app.definir_chave("sk-proj-nova")
        velho.espera.set()
        self.calma()
        self.assertIsNone(self.app.parada)

    def test_quem_mudou_de_ideia_no_meio_da_conferencia_fica_com_o_que_escolheu(self):
        self.addCleanup(setattr, servidor.time, "sleep", servidor.time.sleep)
        for escolha in (lambda: self.app.trocar_quem("claude"), lambda: self.app.configurar({"semChave": True}), self.app.remover_chave):
            cofre.salvar("guardada", self.pasta / "chave.bin")
            self.app.trocar_quem("claude")
            self.ajustes = {"erro": "chave"}  # chave nova do Google: a primeira tentativa é recusada e a segunda vale
            servidor.time.sleep = lambda _: (escolha(), [setattr(s, "erro", None) for s in self.criados])
            with self.assertRaises(ErroTraducao) as caso:
                self.app.definir_chave("AQ.nova")
            self.assertEqual(caso.exception.codigo, "desistiu")
            self.assertNotEqual(self.app.resumo()["quemTraduz"], "google")
            self.assertNotIn("google", self.app.resumo()["chaves"])

    def test_todas_as_janelas_ficam_sabendo_da_mudanca(self):
        self.app.definir_chave("AIza" + "x" * 35)
        self.assertEqual(self.evento("ajustes")["quemTraduz"], "google")
        self.app.configurar({"personas": [{"nome": "Meu", "descricao": "Calmo"}]})
        self.assertEqual(self.evento("ajustes")["personas"][0]["nome"], "Meu")
        self.app.remover_chave("claude")
        self.assertEqual(self.evento("ajustes")["chaves"], ["google"])

    def test_chave_nova_do_google_espera_valer(self):
        dormiu = []
        original, servidor.time.sleep = servidor.time.sleep, lambda s: (dormiu.append(s), setattr(self.criados[-1], "erro", None))
        self.addCleanup(setattr, servidor.time, "sleep", original)
        self.ajustes = {"erro": "chave"}
        self.assertEqual(self.app.definir_chave("AQ.nova")["conectou"], "google")
        self.assertEqual(dormiu, [4])
        with self.assertRaises(ErroTraducao):  # nos outros, recusou é recusou
            self.app.definir_chave("sk-proj-nova")


class TestPrimeiraVez(ComApp):
    quem = ""

    def test_sem_credito_passa_a_usar_e_avisa_que_parou(self):
        self.assertFalse(self.app.resumo()["configurado"])
        self.ajustes = {"erro": "credito"}
        r = self.app.definir_chave("sk-ant-nova")
        self.assertEqual((r["aviso"], r["quemTraduz"], r["parada"]["motivo"]), ("credito", "claude", "credito"))

    def test_usar_sem_chave(self):
        self.app.configurar({"semChave": True, "configurado": True})
        r = self.novo_app().resumo()
        self.assertEqual((r["semChave"], r["configurado"], r["temChave"]), (True, True, False))
        self.assertFalse(self.app.definir_chave("sk-ant-nova")["semChave"])

    def test_usar_sem_chave_vale_mesmo_com_uma_guardada(self):
        self.ajustes = {"erro": "credito"}
        self.app.definir_chave("sk-ant-pobre")
        self.app.configurar({"semChave": True, "configurado": True})
        r = self.app.resumo()
        self.assertEqual((r["temChave"], r["parada"], r["chaves"]), (False, None, ["claude"]))
        self.app.ao_ouvir("Hey", "ru")  # num Windows em inglês, fala em inglês não precisa de tradução
        self.assertEqual(self.evento("traducao")["codigo"], "semchave")
        self.assertEqual(self.criados[-1].pedidos, [])
        self.app.trocar_quem("claude")  # pagou e quer voltar
        self.assertFalse(self.app.resumo()["semChave"])


class TestNovidade(ComApp):
    def test_confere_ao_abrir_e_recado_some_depois_de_lido(self):
        recado = {"id": "k1", "pt": "A Kefir respondeu.", "es": "Kefir respondió.", "en": "Kefir replied."}
        achados = [{"versao": "9.0.0", "recado": recado}]
        original, servidor.versao.conferir = servidor.versao.conferir, lambda url=None: achados.pop()
        self.addCleanup(setattr, servidor.versao, "conferir", original)
        self.app.conferir_versao()
        self.app.conferir_versao()  # já conferiu: só de novo amanhã, ou quando abrir outra vez
        self.assertEqual(self.evento("versao")["valor"], {"versao": "9.0.0", "umClique": False, "recado": recado})
        achados.append({"versao": "9.0.1", "recado": recado})
        reaberto = self.novo_app()
        reaberto.conferir_versao()
        self.assertEqual((reaberto.novidade()["versao"], achados), ("9.0.1", []))
        self.app.ler_recado()
        self.assertEqual(self.novo_app().resumo()["novidade"], {"versao": "9.0.0", "umClique": False, "recado": None})
        self.app.config["versao"]["versao"] = servidor.versao.VERSAO  # depois de atualizar, o aviso some
        self.assertEqual(self.app.novidade()["versao"], "")


    def test_sem_resposta_espera_uma_hora(self):
        pedidos = []
        original, servidor.versao.conferir = servidor.versao.conferir, lambda url=None: pedidos.append(1)
        self.addCleanup(setattr, servidor.versao, "conferir", original)
        for _ in range(5):
            self.app.conferir_versao()
        self.assertEqual(len(pedidos), 1)
        self.app.proxima_versao -= 3601
        self.app.conferir_versao()
        self.assertEqual(len(pedidos), 2)

    def test_quem_confere_o_certificado_e_o_windows(self):
        """Num Windows novo, o certificado do GitHub só chega quando é o próprio Windows que confere."""
        pedidos, original = [], servidor.versao.urllib.request.urlopen
        self.addCleanup(setattr, servidor.versao.urllib.request, "urlopen", original)
        servidor.versao.urllib.request.urlopen = lambda *a, **k: pedidos.append(k) or io.BytesIO(b'{"versao": "9.0.0"}')
        self.assertEqual(servidor.versao.conferir()["versao"], "9.0.0")
        self.assertIsInstance(pedidos[0].get("context"), truststore.SSLContext)


class TestAtualizar(ComApp):
    def setUp(self):
        super().setUp()
        self.app.um_clique = True
        self.fez, self.achado = [], {"versao": "9.0.0", "sha256": "a" * 64, "recado": None}
        self.app.fechar = lambda: self.fez.append("fechou")
        self.no_lugar(servidor.versao, "conferir", lambda url=None: self.achado)
        self.no_lugar(servidor.atualizacao, "baixar", self.baixar)
        self.no_lugar(servidor.atualizacao, "instalar", lambda arquivo, idioma: self.fez.append((arquivo, idioma)))
        self.no_lugar(servidor, "print", lambda *_: None)
        self.segura = None

    def no_lugar(self, onde, nome, valor):
        self.addCleanup(lambda a=getattr(onde, nome, None): setattr(onde, nome, a) if a else delattr(onde, nome))
        setattr(onde, nome, valor)

    def baixar(self, url, sha256, pasta, ao_andar, cancelado):
        self.fez.append((url, sha256))
        ao_andar(50, 100)
        if self.segura:
            self.segura.wait(5)
        if cancelado():
            raise servidor.atualizacao.Cancelou
        return "setup"

    def fases(self):
        return [e["valor"] and e["valor"]["fase"] for e in self.calma(0.3) if e["tipo"] == "atualizacao"]

    def test_baixa_instala_e_fecha(self):
        self.app.atualizar()
        self.assertEqual(self.fases(), ["baixando", "baixando", "instalando"])
        self.assertEqual(self.fez, [("https://github.com/luucasviana/comparsa-robrun/releases/download/v9.0.0/Comparsa.zip", "a" * 64), ("setup", "pt"), "fechou"])
        self.app.cancelar_atualizacao()  # tarde demais
        self.assertEqual(self.app.resumo()["atualizacao"]["fase"], "instalando")

    def test_segundo_clique_nao_baixa_de_novo_e_cancelar_para(self):
        self.segura = threading.Event()
        self.app.atualizar()
        self.app.atualizar()
        self.calma()
        self.app.cancelar_atualizacao()
        self.segura.set()
        self.assertEqual(self.fases(), [None])
        self.assertEqual(len(self.fez), 1)
        self.app.atualizar()  # e dá para começar outra vez
        self.assertEqual(self.fases()[-1], "instalando")

    def test_se_falhar_o_programa_continua_aberto(self):
        def barrado(*_):
            raise OSError("o Windows não deixou")
        servidor.atualizacao.instalar = barrado
        self.app.atualizar()
        self.assertEqual(self.fases()[-1], "erro")
        for self.achado in (None, {"versao": "", "sha256": "a" * 64}, {"versao": "9.0.0", "sha256": ""}):
            self.app.atualizar()
            self.assertEqual(self.fases()[-1], "erro")
        self.assertEqual(len(self.fez), 1)
        self.assertNotIn("fechou", self.fez)

    def test_rodando_pelo_codigo_nao_instala_nada(self):
        self.app.um_clique = False
        self.app.atualizar()
        self.assertEqual((self.fases(), self.fez), ([], []))


class TestPainelFechado(ComApp):
    def test_desliga_quando_ninguem_esta_vendo(self):
        self.app.alternar(True)
        self.app.desligar_sem_painel()
        self.app.clientes.clear()
        self.app.desligar_sem_painel()
        self.assertTrue(self.app.ouvinte.ligado)  # pode ser só a página recarregando
        self.app.desligar_sem_painel()
        self.assertFalse(self.app.ouvinte.ligado)


    def test_sem_a_janela_preta_fecha_junto_com_o_painel(self):
        saidas = []
        servidor.sair_com_o_painel(self.app, NS(wait=lambda: 0), saidas.append)
        self.assertEqual(saidas, [0])

    def test_no_edge_fecha_um_minuto_depois_de_ficar_sem_painel(self):
        for processo in (NS(wait=lambda: 2), None):
            saidas, app = [], self.novo_app()
            app.sem_painel = 9  # o tempo antes de a janela abrir não conta
            servidor.sair_com_o_painel(app, processo, saidas.append)
            for _ in range(2):
                app.desligar_sem_painel()
            self.assertEqual(saidas, [])
            app.clientes.add(self.fila)
            app.desligar_sem_painel()
            app.clientes.clear()
            for _ in range(3):
                app.desligar_sem_painel()
            self.assertEqual(saidas, [0])

    def test_com_a_janela_preta_nunca_fecha_sozinho(self):
        self.app.clientes.clear()
        for _ in range(30):
            self.app.desligar_sem_painel()  # se tentasse sair, o teste morreria aqui


class TestRotas(ComApp):
    def setUp(self):
        super().setUp()
        self.http = servidor.Servidor(("127.0.0.1", 0), type("P", (servidor.Pedido,), {"app": self.app}))
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)
        self.url = f"http://127.0.0.1:{self.http.server_port}"

    def pedir(self, caminho, dados=None, **cabecalhos):
        corpo = None if dados is None else dados if isinstance(dados, bytes) else json.dumps(dados).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(self.url + caminho, corpo, cabecalhos), timeout=5) as r:
                return r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as erro:
            return erro.code, erro.read(), dict(erro.headers)

    def test_reconhece_se_quem_esta_na_porta_e_ele_mesmo(self):
        original = servidor.PORTA
        self.addCleanup(setattr, servidor, "PORTA", original)
        servidor.PORTA = self.http.server_port
        self.assertTrue(servidor.ja_aberto())
        outro = servidor.ThreadingHTTPServer(("127.0.0.1", 0), type("Outro", (servidor.BaseHTTPRequestHandler,), {"log_message": lambda *_: None}))
        threading.Thread(target=outro.serve_forever, daemon=True).start()
        self.addCleanup(outro.server_close)
        self.addCleanup(outro.shutdown)
        servidor.PORTA = outro.server_port
        self.assertFalse(servidor.ja_aberto())

    def test_segunda_abertura_espera_a_primeira_terminar_de_carregar(self):
        self.addCleanup(setattr, servidor, "PORTA", servidor.PORTA)
        lento = servidor.Servidor(("127.0.0.1", 0), type("P", (servidor.Pedido,), {"app": self.app}))  # a porta já é dele, mas ainda não atende
        servidor.PORTA = lento.server_port
        threading.Timer(3.5, lambda: threading.Thread(target=lento.serve_forever, daemon=True).start()).start()
        self.assertTrue(servidor.ja_aberto())
        lento.shutdown()
        lento.server_close()

    def test_so_abre_paginas_da_lista(self):
        self.assertEqual(self.pedir("/abrir", {"pagina": "som"})[0], 200)
        self.assertEqual(self.pedir("/abrir", {"pagina": "yowpi"})[0], 200)
        self.assertEqual(self.pedir("/abrir", {"pagina": "versao"})[0], 200)
        self.assertEqual(self.pedir("/abrir", {"pagina": "seguir"})[0], 200)
        for ruim in ("https://golpe", "", "../x"):
            self.assertEqual(self.pedir("/abrir", {"pagina": ruim})[0], 400, ruim)
        self.assertEqual(self.abertos, ["ms-settings:sound", "https://yowpi.com", "https://github.com/luucasviana/comparsa-robrun/releases/latest",
                                        "https://x.com/intent/follow?screen_name=luucasviana"])

    def test_atualizar_e_cancelar_tem_rota(self):
        pedidos = []
        self.app.atualizar, self.app.cancelar_atualizacao = lambda: pedidos.append("sim"), lambda: pedidos.append("não")
        self.assertEqual([self.pedir(r, {})[0] for r in ("/atualizar", "/atualizar/cancelar")], [200, 200])
        self.assertEqual(pedidos, ["sim", "não"])
        self.assertEqual(self.pedir("/atualizar", {}, Origin="https://exemplo.com")[0], 403)
        self.assertEqual(len(pedidos), 2)

    def test_so_entrega_arquivos_do_painel(self):
        codigo, _, cabecalhos = self.pedir("/arquivos/painel.css")
        self.assertEqual((codigo, cabecalhos["Content-Type"]), (200, "text/css; charset=utf-8"))
        for ruim in ("/arquivos/servidor.py", "/arquivos/../servidor.py", "/arquivos/index.html", "/servidor.py", "/arquivos/"):
            self.assertEqual(self.pedir(ruim)[0], 404, ruim)

    def test_pagina_sem_codigo_solto(self):
        _, corpo, cabecalhos = self.pedir("/")
        texto = corpo.decode()
        self.assertIn("script-src 'self'", cabecalhos["Content-Security-Policy"])
        self.assertNotIn("unsafe", cabecalhos["Content-Security-Policy"])
        self.assertNotIn("{{", texto)
        self.assertNotIn(" style=", texto)
        dados = json.loads(texto.split('id="dados">')[1].split("</script>")[0])
        pt, en = (dados["textos"][i]["prontas"] for i in ("pt", "en"))
        self.assertEqual((pt["en"][0]["pronuncia"], pt["ru"][0]["pronuncia"], en["es"][0]["pronuncia"]), ("ai ém frénli.", "iá drúk.", "soy ah-MEE-goh."))

    def test_outro_site_nao_entra(self):
        self.assertEqual(self.pedir("/", Host="exemplo.com")[0], 403)
        self.assertEqual(self.pedir("/limpar", {}, Origin="https://exemplo.com")[0], 403)
        self.assertEqual(self.pedir("/", **{"Sec-Fetch-Site": "cross-site"})[0], 403)  # imagem ou script de outro site não manda Origin
        for daqui in ("same-origin", "none"):
            self.assertEqual(self.pedir("/", **{"Sec-Fetch-Site": daqui})[0], 200)

    def test_pedido_estranho_nao_derruba(self):
        for corpo in (b"[]", b"{", b"\xff", b'"x"'):
            self.assertEqual(self.pedir("/config", corpo)[0], 400, corpo)
        self.assertEqual(self.pedir("/refazer", {"id": [1], "oQue": "traducao"})[0], 400)
        self.assertEqual(self.pedir("/naoexiste", {})[0], 404)
        self.assertEqual(self.pedir("/responder", {"texto": "  "})[0], 400)

    def test_ligar_duas_vezes_nao_inverte(self):
        for esperado in (True, True, False):
            self.pedir("/alternar", {"ligar": esperado})
            self.assertEqual(self.app.ouvinte.ligado, esperado)

    def test_erros_dizem_o_codigo(self):
        codigo, corpo, _ = self.pedir("/chave", {"chave": "gsk_x"})
        self.assertEqual((codigo, json.loads(corpo)["codigo"]), (400, "outroservico"))
        self.servico.erro = "internet"
        codigo, corpo, _ = self.pedir("/responder", {"texto": "oi"})
        self.assertEqual((codigo, json.loads(corpo)), (502, {"erro": "Estou sem internet.", "codigo": "internet"}))

    def test_a_chave_nunca_volta(self):
        _, corpo, _ = self.pedir("/chave", {"chave": "sk-ant-segredo-123"})
        self.assertNotIn(b"segredo", corpo)
        self.assertNotIn("segredo", (self.pasta / "config.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
