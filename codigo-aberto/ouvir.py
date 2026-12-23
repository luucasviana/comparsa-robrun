"""Ouve o som que sai do Windows e transcreve a fala.

Usa só a saída de áudio padrão (loopback). Não acessa o microfone nem o jogo.
"""
import ctypes
import queue
import threading
import time
from pathlib import Path

import numpy as np

from textos import DELES

TAXA = 16000
BLOCO = TAXA // 2            # 0,5 s por leitura
SILENCIO_FINAL = TAXA * 6 // 10
FALA_MAXIMA = TAXA * 12
SOBRA = TAXA                 # áudio guardado quando ninguém está falando
MUDO = 1e-4                  # abaixo disso não há som nenhum saindo do PC
BLOCOS_SEM_SOM = 40          # 20 s
OUVIU_BEM = 10               # segundos: queda depois disso é outra queda, não a mesma se repetindo
TAMANHO_DO_MODELO = 464 * 1024 * 1024  # do "small", para mostrar o andamento


class Segmentador:
    """Junta blocos de áudio e devolve um trecho quando a pessoa para de falar."""

    def __init__(self, detectar):
        self.detectar = detectar  # audio -> [{"start": n, "end": n}, ...]
        self.buffer = np.zeros(0, dtype=np.float32)
        self.falando = False

    def alimentar(self, bloco):
        self.buffer = np.concatenate([self.buffer, bloco])
        falas = self.detectar(self.buffer)
        self.falando = bool(falas)
        if not falas:
            self.buffer = self.buffer[-SOBRA:]
            return None
        inicio, fim = falas[0]["start"], falas[-1]["end"]
        terminou = len(self.buffer) - fim >= SILENCIO_FINAL
        if not terminou and len(self.buffer) - inicio < FALA_MAXIMA:
            return None
        trecho = self.buffer[inicio:fim]
        self.buffer = self.buffer[fim:]
        self.falando = False
        return trecho


def niveis(bloco):
    """Cinco números de 0 a 1, um por décimo de segundo, na escala em que o ouvido percebe volume."""
    partes = np.array_split(bloco, 5)
    decibeis = [20 * np.log10(max(float(np.sqrt(np.mean(p * p))), 1e-6)) for p in partes]
    return [round(min(1.0, max(0.0, (d + 60) / 50)), 2) for d in decibeis]


def sem_repetir(Modelo):
    """O Whisper calcula o áudio inteiro para achar o idioma e calcula tudo de novo para transcrever.
    Aqui a transcrição aproveita o primeiro cálculo: o texto é o mesmo e sai em pouco mais da metade do tempo."""
    class SemRepetir(Modelo):
        guardado = ultimo = None

        def encode(self, trecho):
            if self.guardado is not None:
                calculado, self.guardado = self.guardado, None  # vale uma vez só: o pedido seguinte é outro pedaço do áudio
                return calculado
            self.ultimo = super().encode(trecho)
            return self.ultimo

        def detect_language(self, audio):
            self.guardado = None
            resposta = super().detect_language(audio)
            self.guardado = self.ultimo
            return resposta
    return SemRepetir


class Ouvinte:
    def __init__(self, ao_ouvir, ao_mudar, emitir, idioma, meu, modelo="small", pasta=None):
        self.ao_ouvir = ao_ouvir    # (texto, idioma)
        self.ao_mudar = ao_mudar    # (estado, **dados): desligado, baixando, ligando, ouvindo, erro
        self.emitir = emitir        # (tipo, **dados): som, semsom, chegando
        self.idioma = idioma        # função: um de DELES, ou "auto" para detectar
        self.meu = meu              # função: idioma do jogador; fala nesse idioma é ignorada
        self.nome_modelo = modelo
        self.pasta = pasta          # onde baixar o modelo. None: a pasta comum do Hugging Face
        self.modelo = None
        self.parar = None
        self.chegando = self.semsom = False
        self.trava = threading.Lock()
        self.trava_modelo = threading.Lock()
        self.fila = queue.Queue(maxsize=4)
        self.transcrevendo = False
        self.segmentador = None
        threading.Thread(target=self._transcrever, daemon=True).start()

    @property
    def ligado(self):
        return self.parar is not None and not self.parar.is_set()

    # ligar, desligar e preparar
    def ligar(self):
        with self.trava:
            if self.ligado:
                return
            self.parar = threading.Event()
            threading.Thread(target=self._capturar, args=(self.parar,), daemon=True).start()

    def desligar(self):
        with self.trava:
            if self.parar:
                self.parar.set()
            self.ao_mudar("desligado")
        self._avisar_silencio(False)
        self._avisar_chegada(False)

    def preparar(self):
        """Baixa (na primeira vez) e carrega o modelo, para "Ligar" responder na hora."""
        def rodar():
            try:
                self._carregar()
            except Exception:
                pass  # o aviso já foi dado
        threading.Thread(target=rodar, daemon=True).start()

    # o modelo que transcreve
    def _procurar_modelo(self):
        """Pasta do modelo já baixado, aqui ou por outro programa, ou None."""
        from faster_whisper.utils import download_model
        for onde in (self.pasta, None):
            try:
                pasta = download_model(self.nome_modelo, local_files_only=True, cache_dir=onde)
                if (Path(pasta) / "model.bin").exists():  # o de outro programa pode ter parado no meio
                    return pasta
            except Exception:
                pass  # não está lá, ou ficou pela metade
        return None

    def _baixar_modelo(self):
        from faster_whisper.utils import download_model
        return download_model(self.nome_modelo, cache_dir=self.pasta)

    def _ja_baixado(self):
        from huggingface_hub.constants import HF_HUB_CACHE
        pastas = Path(self.pasta or HF_HUB_CACHE).glob(f"models--*faster-whisper-{self.nome_modelo}/blobs/*")
        total = 0
        for arquivo in pastas:
            try:
                total += arquivo.stat().st_size
            except OSError:
                pass  # mudou de nome enquanto baixava
        return total

    def _abrir_modelo(self, pasta):
        from faster_whisper import WhisperModel
        # CPU de propósito: a placa de vídeo fica livre para o jogo.
        return sem_repetir(WhisperModel)(pasta, device="cpu", compute_type="int8", cpu_threads=4)

    def _carregar(self):
        with self.trava_modelo:
            if self.modelo is not None:
                return
            try:
                self.modelo = self._abrir_modelo(self._procurar_modelo() or self._baixar_mostrando())
            except Exception as erro:
                print(f"Não consegui preparar o modelo: {erro!r}")
                self.ao_mudar("erro", codigo="download")
                raise
            with self.trava:  # sai do "baixando", ou do "erro" se a tentativa anterior falhou
                self.ao_mudar("ligando" if self.ligado else "desligado")

    def _baixar_mostrando(self):
        fim = threading.Event()
        # De um download interrompido: a biblioteca não aproveita, não apaga e recomeça do zero.
        for resto in self.pasta.glob("models--*/blobs/*.incomplete") if self.pasta else ():
            try:
                resto.unlink()
            except OSError:
                pass  # preso por outro programa: só ocupa espaço
        sobra = self._ja_baixado()

        def mostrar():
            while True:
                feito = max(0, min(self._ja_baixado() - sobra, TAMANHO_DO_MODELO))
                self.ao_mudar("baixando", feito=feito, total=TAMANHO_DO_MODELO)
                if fim.wait(1):
                    return
        aviso = threading.Thread(target=mostrar, daemon=True)
        aviso.start()
        try:
            return self._baixar_modelo()
        finally:
            fim.set()
            aviso.join()

    # captura
    def _avisar(self, parar, estado, **dados):
        with self.trava:  # sem a trava, um aviso atrasado poderia passar por cima do "desligado"
            if not parar.is_set():
                self.ao_mudar(estado, **dados)

    def _avisar_chegada(self, agora):
        if agora != self.chegando:
            self.chegando = agora
            self.emitir("chegando", valor=agora)

    def _avisar_silencio(self, agora):
        if agora != self.semsom:
            self.semsom = agora
            self.emitir("semsom", valor=agora)

    def _conferir_chegada(self):
        falando = self.segmentador is not None and self.segmentador.falando
        self._avisar_chegada(self.ligado and (falando or self.transcrevendo or not self.fila.empty()))

    def _detector(self):
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        opcoes = VadOptions(min_silence_duration_ms=500, speech_pad_ms=200)
        return lambda audio: get_speech_timestamps(audio, opcoes)

    def _som_do_windows(self):
        import soundcard  # antes do COM: ao ser importado, ele falha se o COM já estiver ativo
        return soundcard

    def _capturar(self, parar):
        placa = self._som_do_windows()
        ctypes.windll.ole32.CoInitializeEx(None, 0)  # o WASAPI exige COM em cada thread
        try:
            self._avisar(parar, "ligando")
            try:
                self._carregar()
            except Exception:
                return  # o aviso já foi dado
            detectar = self._detector()
            falhas = 0
            while not parar.is_set():
                comeco = time.monotonic()
                try:
                    self._ouvir_aparelho(parar, placa, detectar)
                    falhas = 0
                except Exception:
                    # Fone desligado no meio da partida: espera o Windows escolher outro antes de desistir.
                    falhas = 1 if time.monotonic() - comeco > OUVIU_BEM else falhas + 1
                    if falhas > 10:
                        raise
                    parar.wait(1)
        except Exception as erro:
            print(f"Não consegui ouvir o som do PC: {erro!r}")
            self._avisar(parar, "erro", codigo="som")
        finally:
            parar.set()
            if self.parar is parar:  # religou depressa: o segmentador já é da captura nova
                self.segmentador = None
            ctypes.windll.ole32.CoUninitialize()

    def _ouvir_aparelho(self, parar, placa, detectar):
        """Ouve o aparelho padrão até desligar ou até o Windows passar a usar outro."""
        saida = placa.default_speaker()
        fonte = placa.get_microphone(saida.id, include_loopback=True)
        if not fonte.isloopback:
            raise RuntimeError("a saída de som padrão não permite captura")
        self.segmentador = Segmentador(detectar)
        mudos = blocos = 0
        with fonte.recorder(samplerate=TAXA, channels=1, blocksize=BLOCO) as gravador:
            self._avisar(parar, "ouvindo", aparelho=saida.name)
            while not parar.is_set():
                bloco = gravador.record(numframes=BLOCO)[:, 0].astype(np.float32)
                if parar.is_set():
                    return
                self.emitir("som", niveis=niveis(bloco))
                mudos = mudos + 1 if float(np.abs(bloco).max(initial=0)) < MUDO else 0
                self._avisar_silencio(mudos >= BLOCOS_SEM_SOM)
                trecho = self.segmentador.alimentar(bloco)
                if trecho is not None:
                    self._enfileirar(parar, trecho)
                self._conferir_chegada()
                blocos += 1
                if blocos % 2 == 0 and placa.default_speaker().id != saida.id:
                    return

    def _enfileirar(self, parar, trecho):
        while True:
            try:
                self.fila.put_nowait((parar, trecho))
                return
            except queue.Full:  # atrasou: a fala mais antiga já não interessa
                try:
                    self.fila.get_nowait()
                except queue.Empty:
                    pass

    # transcrição
    def _transcrever(self):
        while True:
            parar, trecho = self.fila.get()
            if parar.is_set():
                continue
            self.transcrevendo = True
            try:
                texto, idioma = self.transcrever(trecho)
                if texto and not parar.is_set():
                    self.ao_ouvir(texto, idioma)
            except Exception as erro:
                print(f"Não consegui transcrever uma fala: {erro}")
            finally:
                self.transcrevendo = False
                self._conferir_chegada()

    def transcrever(self, audio):
        """(texto, idioma). Texto vazio: não era fala, ou era no idioma do próprio jogador."""
        self._carregar()
        chances = dict(self.modelo.detect_language(audio)[2])
        meu, idioma = self.meu(), self.idioma()
        if idioma == "auto":
            idioma = max(DELES, key=lambda i: chances.get(i, 0))
        if chances.get(meu, 0) >= 0.5 or idioma == meu:
            return "", meu
        segmentos, _ = self.modelo.transcribe(audio, language=idioma, beam_size=2, condition_on_previous_text=False)
        # Som de tiro ou motor costuma virar texto inventado com confiança baixa.
        bons = [s.text.strip() for s in segmentos if s.avg_logprob > -1.0 and s.no_speech_prob < 0.7]
        return " ".join(bons).strip(), idioma
