"""O ouvinte com placa de som e modelo de mentira. Não captura som nenhum.

Rodar: python -m unittest test_ouvir
"""
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

import ouvir


class Gravador:
    def __init__(self, blocos):
        self.blocos = blocos

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def record(self, numframes):
        bloco = next(self.blocos)
        if isinstance(bloco, Exception):
            raise bloco
        return bloco.reshape(-1, 1)


class Placa:
    """Cada aparelho é uma lista de blocos; `padrao` diz qual o Windows usa agora."""

    def __init__(self, **aparelhos):
        self.fontes = {nome: iter(blocos) for nome, blocos in aparelhos.items()}
        self.padrao = next(iter(aparelhos))
        self.abertos = []

    def default_speaker(self):
        return NS(id=self.padrao, name=f"Fone {self.padrao}")

    def get_microphone(self, nome, include_loopback):
        self.abertos.append(nome)
        return NS(isloopback=True, recorder=lambda **_: Gravador(self.fontes[nome]))


FALA = np.ones(ouvir.BLOCO, dtype=np.float32) * 0.5
NADA = np.zeros(ouvir.BLOCO, dtype=np.float32)


def repetir(*blocos, depois=NADA):
    yield from blocos
    while True:
        time.sleep(0.001)
        yield depois


def por_volume(audio):
    fortes = np.flatnonzero(np.abs(audio) > 0.1)
    return [{"start": int(fortes[0]), "end": int(fortes[-1]) + 1}] if len(fortes) else []


class Modelo:
    def __init__(self, texto="Hey!", **chances):
        self.texto, self.chances, self.pedidos = texto, chances or {"en": 0.9, "pt": 0.05}, []

    def detect_language(self, audio):
        return max(self.chances, key=self.chances.get), 0, list(self.chances.items())

    def transcribe(self, audio, language, **_):
        self.pedidos.append(language)
        return [NS(text=self.texto, avg_logprob=-0.2, no_speech_prob=0.1)], None


class ComOuvinte(unittest.TestCase):
    def criar(self, placa=None, modelo=None, idioma="en", meu="pt"):
        self.falas, self.estados, self.eventos = [], [], []
        o = ouvir.Ouvinte(lambda t, i: self.falas.append((t, i)), lambda e, **d: self.estados.append((e, d)),
                          lambda t, **d: self.eventos.append((t, d)), lambda: idioma, lambda: meu)
        o.modelo = modelo or Modelo()
        o._som_do_windows = lambda: placa
        o._detector = lambda: por_volume
        self.addCleanup(o.desligar)
        return o

    def esperar(self, condicao, segundos=5):
        fim = time.monotonic() + segundos
        while not condicao():
            self.assertLess(time.monotonic(), fim, "não aconteceu a tempo")
            time.sleep(0.005)


class TestIdioma(ComOuvinte):
    def test_fala_no_idioma_do_jogador_e_ignorada(self):
        o = self.criar(modelo=Modelo(pt=0.8, en=0.1))
        self.assertEqual(o.transcrever(FALA), ("", "pt"))
        self.assertEqual(o.modelo.pedidos, [])

    def test_na_duvida_traduz(self):
        o = self.criar(modelo=Modelo(pt=0.45, en=0.4))
        self.assertEqual(o.transcrever(FALA), ("Hey!", "en"))

    def test_quem_fala_espanhol_ouve_portugues_como_fala_dos_outros(self):
        o = self.criar(modelo=Modelo(pt=0.9, en=0.05), meu="es")
        self.assertEqual(o.transcrever(FALA)[0], "Hey!")

    def test_detectar_fica_com_o_mais_provavel_dos_que_traduz(self):
        for meu, chances, esperado in (("pt", dict(uk=0.5, ru=0.3, en=0.1), "ru"), ("pt", dict(es=0.6, pt=0.3), "es"), ("en", dict(pt=0.4, es=0.2), "pt")):
            o = self.criar(modelo=Modelo(**chances), idioma="auto", meu=meu)
            self.assertEqual(o.transcrever(FALA), ("Hey!", esperado))

    def test_detectar_nao_traduz_o_idioma_do_jogador_nem_quando_ha_duvida(self):
        o = self.criar(modelo=Modelo(zh=0.47, pt=0.2, en=0.04), idioma="auto")
        self.assertEqual(o.transcrever(FALA), ("", "pt"))


class TestSemRepetir(unittest.TestCase):
    def test_a_transcricao_aproveita_uma_vez_o_calculo_do_idioma(self):
        contas = []

        class Base:
            def encode(self, trecho):
                contas.append(trecho)
                return f"conta de {trecho}"

            def detect_language(self, audio):
                return self.encode(audio)
        modelo = ouvir.sem_repetir(Base)()
        modelo.detect_language("a")
        self.assertEqual([modelo.encode("a"), modelo.encode("resto de a")], ["conta de a", "conta de resto de a"])
        modelo.detect_language("b")  # era no idioma do jogador: não foi transcrita
        modelo.detect_language("c")
        self.assertEqual(modelo.encode("c"), "conta de c")
        self.assertEqual(contas, ["a", "resto de a", "b", "c"])


class TestCaptura(ComOuvinte):
    def test_fala_chega_e_os_avisos_acompanham(self):
        o = self.criar(Placa(a=repetir(FALA, FALA)))
        o.ligar()
        self.esperar(lambda: self.falas)
        self.assertEqual(self.falas, [("Hey!", "en")])
        self.assertEqual([e for e, _ in self.estados], ["ligando", "ouvindo"])
        self.assertEqual(self.estados[1][1], {"aparelho": "Fone a"})
        self.esperar(lambda: [d["valor"] for t, d in self.eventos if t == "chegando"] == [True, False])
        som = next(d["niveis"] for t, d in self.eventos if t == "som")
        self.assertEqual(len(som), 5)
        self.assertTrue(all(0 <= n <= 1 for n in som))

    def test_troca_de_fone_e_seguida(self):
        placa = Placa(a=repetir(), b=repetir(FALA, FALA))
        o = self.criar(placa)
        o.ligar()
        self.esperar(lambda: self.estados[-1:] == [("ouvindo", {"aparelho": "Fone a"})])
        placa.padrao = "b"
        self.esperar(lambda: self.falas)
        self.assertEqual(self.estados[-1], ("ouvindo", {"aparelho": "Fone b"}))

    def test_religar_depressa_nao_perde_a_fala(self):
        solta, saiu = threading.Event(), threading.Event()

        def antiga():
            solta.wait(5)  # o bloco que ainda estava sendo gravado quando a pessoa desligou
            yield NADA

        def nova():
            yield NADA
            saiu.wait(5)
            yield from repetir(FALA, FALA)
        placa = Placa(a=antiga(), b=nova())
        o = self.criar(placa)
        antes = set(threading.enumerate())
        o.ligar()
        captura = (set(threading.enumerate()) - antes).pop()
        self.esperar(lambda: self.estados[-1:] == [("ouvindo", {"aparelho": "Fone a"})])
        o.desligar()
        placa.padrao = "b"
        o.ligar()
        self.esperar(lambda: self.estados[-1] == ("ouvindo", {"aparelho": "Fone b"}))
        solta.set()
        captura.join(5)
        saiu.set()
        self.esperar(lambda: self.falas)
        self.assertEqual(placa.abertos, ["a", "b"])  # não precisou reabrir

    def test_fone_que_some_nao_desliga_o_tradutor(self):
        placa = Placa(a=iter([NADA, RuntimeError("aparelho desconectado")]), b=repetir(FALA, FALA))
        o = self.criar(placa)
        o.ligar()
        self.esperar(lambda: "a" in placa.abertos)
        placa.padrao = "b"
        self.esperar(lambda: self.falas)
        self.assertTrue(o.ligado)

    def test_quedas_espalhadas_pela_partida_nao_desligam(self):
        class Parar(threading.Event):
            def wait(self, timeout=None):  # sem esperar de verdade entre uma tentativa e outra
                return self.is_set()
        for ouviu, erro in ((60, False), (0, True)):
            relogio, vezes, parar = [0.0], [], Parar()
            o = self.criar(Placa(a=repetir()))

            def cai(*_):
                vezes.append(1)
                relogio[0] += ouviu
                if len(vezes) == 30:
                    parar.set()
                raise RuntimeError("aparelho desconectado")
            o._ouvir_aparelho = cai
            original, ouvir.time = ouvir.time, NS(monotonic=lambda: relogio[0])
            try:
                o._capturar(parar)
            finally:
                ouvir.time = original
            self.assertEqual((("erro", {"codigo": "som"}) in self.estados, len(vezes)), (erro, 11 if erro else 30))

    def test_sem_som_por_vinte_segundos_avisa_e_volta(self):
        o = self.criar(Placa(a=repetir(*[NADA] * ouvir.BLOCOS_SEM_SOM, FALA * 0.01)))
        o.ligar()
        self.esperar(lambda: [d["valor"] for t, d in self.eventos if t == "semsom"][:2] == [True, False])

    def test_falha_ao_carregar_vira_aviso(self):
        o = self.criar(Placa(a=repetir()))
        o.modelo = None
        o._procurar_modelo = lambda: 1 / 0
        o.ligar()
        self.esperar(lambda: self.estados[-1:] == [("erro", {"codigo": "download"})])
        self.assertFalse(o.ligado)


class TestModeloNoDisco(unittest.TestCase):
    def setUp(self):
        from faster_whisper import utils
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.daqui, self.comum = Path(pasta.name) / "daqui", Path(pasta.name) / "comum"
        self.pedidos = []
        self.addCleanup(setattr, utils, "download_model", utils.download_model)
        utils.download_model = self.baixar
        self.o = ouvir.Ouvinte(None, None, None, None, None, pasta=self.daqui)

    def baixar(self, nome, local_files_only=False, cache_dir=None):
        self.pedidos.append((local_files_only, cache_dir))
        pasta = cache_dir or self.comum
        if local_files_only and not pasta.exists():
            raise FileNotFoundError(pasta)
        return str(pasta)

    def test_baixa_na_pasta_do_comparsa_e_aproveita_o_que_outro_programa_baixou(self):
        self.assertIsNone(self.o._procurar_modelo())
        self.o._baixar_modelo()
        self.assertEqual(self.pedidos[-1], (False, self.daqui))
        self.comum.mkdir()
        self.assertIsNone(self.o._procurar_modelo())  # outro programa parou no meio
        (self.comum / "model.bin").touch()
        self.assertEqual(self.o._procurar_modelo(), str(self.comum))
        self.daqui.mkdir()
        (self.daqui / "model.bin").touch()
        self.assertEqual(self.o._procurar_modelo(), str(self.daqui))

    def test_download_novo_apaga_a_sobra_do_que_foi_interrompido(self):
        blobs = self.daqui / "models--Systran--faster-whisper-small/blobs"
        blobs.mkdir(parents=True)
        (blobs / "abc.1234.incomplete").touch()
        (blobs / "def").touch()
        self.o.ao_mudar = lambda *_, **__: None
        self.o._baixar_mostrando()
        self.assertEqual([a.name for a in blobs.iterdir()], ["def"])


class TestDownload(ComOuvinte):
    def test_mostra_o_andamento_e_termina_desligado(self):
        o = self.criar()
        o.modelo = None
        o._procurar_modelo = lambda: None
        o._baixar_modelo = lambda: time.sleep(0.05) or "pasta"
        leituras = iter([300, 300, ouvir.TAMANHO_DO_MODELO * 2])  # 300 sobraram de um download interrompido
        o._ja_baixado = lambda: next(leituras, ouvir.TAMANHO_DO_MODELO * 2)
        o._abrir_modelo = lambda pasta: Modelo(pasta)
        o.preparar()
        self.esperar(lambda: self.estados[-1:] == [("desligado", {})])
        self.assertEqual([d["feito"] for e, d in self.estados if e == "baixando"][0], 0)
        self.assertLessEqual(max(d["feito"] for e, d in self.estados if e == "baixando"), ouvir.TAMANHO_DO_MODELO)

    def test_tentar_de_novo_tira_o_aviso_de_erro(self):
        o = self.criar()
        o.modelo = None
        respostas = iter([RuntimeError("arquivo preso pelo antivírus"), Modelo()])

        def abrir(_):
            r = next(respostas)
            if isinstance(r, Exception):
                raise r
            return r
        o._procurar_modelo, o._abrir_modelo = lambda: "pasta", abrir
        o.preparar()
        self.esperar(lambda: self.estados[-1:] == [("erro", {"codigo": "download"})])
        o.preparar()
        self.esperar(lambda: self.estados[-1:] == [("desligado", {})])

    def test_desligar_no_meio_do_download_nao_deixa_a_tela_presa(self):
        o = self.criar(Placa(a=repetir()))
        o.modelo = None
        o._procurar_modelo = lambda: None
        o._ja_baixado = lambda: 0
        o._baixar_modelo = lambda: time.sleep(0.2) or "pasta"
        o._abrir_modelo = lambda pasta: Modelo()
        o.ligar()
        self.esperar(lambda: self.estados[-1:] == [("baixando", {"feito": 0, "total": ouvir.TAMANHO_DO_MODELO})])
        o.desligar()
        self.esperar(lambda: o.modelo)
        self.assertEqual(self.estados[-1], ("desligado", {}))

    def test_sem_internet_avisa(self):
        o = self.criar()
        o.modelo = None
        o._procurar_modelo = lambda: None
        o._ja_baixado = lambda: 0
        o._baixar_modelo = lambda: 1 / 0
        o.preparar()
        self.esperar(lambda: self.estados[-1:] == [("erro", {"codigo": "download"})])


if __name__ == "__main__":
    unittest.main()
