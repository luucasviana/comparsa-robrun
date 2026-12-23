"""Comparsa: tradutor de voz com painel local para o segundo monitor."""
import faulthandler
import http.client
import itertools
import json
import os
import queue
import sys
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import atualizacao
import chave as cofre
import janela
import preferencias
import servicos
import textos
import versao
from pronuncia import pronunciar
from traduzir import ErroTraducao, Tradutor

PASTA = Path(__file__).parent
PAINEL = PASTA / "painel"
DADOS = Path(os.environ.get("COMPARSA_DADOS") or Path.home() / ".tradutor-voz")
PORTA = int(os.environ.get("COMPARSA_PORTA") or 8765)
FALAS_GUARDADAS = 40
PARAM = ("chave", "credito", "gasto", "limite")  # erros que param a tradução; os outros valem só para aquela fala
PAGINAS = {**servicos.PAGINAS, "som": "ms-settings:sound", "lucas": "https://x.com/luucasviana",
           "seguir": "https://x.com/intent/follow?screen_name=luucasviana", "yowpi": "https://yowpi.com"}
TIPOS = {".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml", ".ico": "image/x-icon", ".woff2": "font/woff2",
         ".wav": "audio/wav"}
ARQUIVOS = {a.name: a for a in PAINEL.rglob("*") if a.suffix in TIPOS}  # lista fechada: nenhum outro arquivo sai daqui
SEGURANCA = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; "
                               "media-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


class App:
    def __init__(self, tradutor=None, ouvinte=None, arquivo=DADOS / "config.json", arquivo_chave=DADOS / "chave.bin",
                 criar=servicos.criar, abrir=os.startfile, antigo=None):
        self.arquivo, self.arquivo_chave = arquivo, arquivo_chave
        self.criar, self.abrir_endereco = criar, abrir
        self.trava = threading.RLock()
        self.config = preferencias.carregar(arquivo, antigo, self._guardadas(), janela.idioma_inicial())
        self.sessao = uuid.uuid4().hex
        self.estado = {"estado": "desligado"}
        self.sinais = {"chegando": False, "semsom": False}
        self.conversa = deque(maxlen=8)  # só em memória; nada é gravado em disco
        self.falas = {}                  # id -> fala, para refazer
        self.geracao = 0                 # muda ao limpar: resposta pedida antes não vale mais
        self.ultimo_idioma = ""
        self.ids = itertools.count(1)
        self.clientes = set()
        self.parada = None               # {"motivo", "volta", "tentou"} quando a tradução parou
        self.gasto = 0.0
        self.conexao = 0                 # muda a cada chave colada e a cada troca: a conferência anterior desiste
        self.sem_painel = 0              # voltas seguidas do vigia sem nenhum painel aberto
        self.sair = None                 # sem a janela preta e com o painel no Edge: como fechar o programa
        self.proxima_versao = 0.0
        self.um_clique = atualizacao.instalado()
        self.atualizacao = None          # {"fase": "baixando", "instalando" ou "erro"} durante a troca de versão
        self.fechar = lambda: None       # fecha a janela e o programa, para o instalador trocar os arquivos
        self.atalho_livre = True
        self.tradutor = tradutor or Tradutor()
        self.tradutor.meu, self.tradutor.qualidade = self.config["meuIdioma"], self.config["qualidade"]
        self.tradutor.ao_gastar = self._gastou
        if tradutor is None:
            self.tradutor.servico = self._servico_guardado(self.config["quemTraduz"])
        if ouvinte is None:
            from ouvir import Ouvinte
            ouvinte = Ouvinte(self.ao_ouvir, self.mudar_estado, self.sinalizar, lambda: self.config["idioma"],
                              lambda: self.config["meuIdioma"], self.config["transcricao"], DADOS / "modelo")
        self.ouvinte = ouvinte

    # eventos para o painel
    def emitir(self, tipo, **dados):
        with self.trava:
            for fila in self.clientes:
                fila.put({"tipo": tipo, **dados})

    def mudar_estado(self, estado, **dados):
        self.estado = {"estado": estado, **dados}
        self.emitir("estado", **self.estado)

    def sinalizar(self, tipo, **dados):
        if tipo in self.sinais:
            self.sinais[tipo] = dados["valor"]
        self.emitir(tipo, **dados)

    def resumo(self):
        with self.trava:
            campos = ("meuIdioma", "idioma", "sugestoes", "qualidade", "quemTraduz", "semChave", "configurado", "persona", "personas")
            return {
                "sessao": self.sessao, **self.estado, **self.sinais, "atalho": janela.ATALHO, "atalhoLivre": self.atalho_livre,
                "temChave": self.tradutor.servico is not None,  # a chave em si nunca volta ao painel
                "chaves": self._guardadas(),
                "deles": self._idioma_deles(), "parada": self._parada(), "gasto": self._gasto(), "novidade": self.novidade(),
                "atualizacao": self.atualizacao and dict(self.atualizacao),
                **{c: self.config[c] for c in campos}}

    def _erro(self, erro):
        quem = servicos.NOMES.get(getattr(erro, "quem", "") or self.config["quemTraduz"], "")
        return {"erro": erro.mensagem or textos.erro(self.config["meuIdioma"], erro.codigo, quem), "codigo": erro.codigo}

    # preferências
    def _guardar(self, **novo):
        with self.trava:
            config = preferencias.juntar(self.config, novo)
            preferencias.salvar(self.arquivo, config)
            self.config = config
            self.tradutor.meu, self.tradutor.qualidade = config["meuIdioma"], config["qualidade"]

    def configurar(self, dados):
        novo = preferencias.validar(dados)
        if novo.get("semChave"):  # a chave guardada fica, mas ninguém traduz até a pessoa mudar de ideia
            self._usar("", None)
        self._guardar(**novo)
        self._avisar_ajustes()

    def _avisar_ajustes(self):
        """O painel pode estar aberto em duas janelas, ou já em outra tela quando a conferência da chave termina."""
        self.emitir("ajustes", **self.resumo())

    # quem traduz
    def _arquivo_da(self, quem):
        return self.arquivo_chave if quem == "claude" else self.arquivo_chave.with_name(f"chave-{quem}.bin")

    def _guardadas(self):
        return [q for q in preferencias.SERVICOS if self._arquivo_da(q).exists()]

    def _servico_guardado(self, quem):
        chave = cofre.ler(self._arquivo_da(quem)) if quem else None
        return self.criar(quem, chave) if chave else None

    def _usar(self, quem, servico, erro=None):
        with self.trava:
            self.conexao += 1  # a pessoa escolheu: chave que ainda estava em conferência não vale mais
            self.tradutor.servico = servico
            self._guardar(quemTraduz=quem, **({"semChave": False} if servico else {}))
            self.parada = None
        if erro:
            self._parar(servico, erro)
        else:
            self.emitir("parada", valor=None)

    def definir_chave(self, chave, confirmada=""):
        """Reconhece de quem é a chave, confere com um pedido mínimo e só então guarda."""
        chave = chave.strip()
        quem = servicos.reconhecer(chave)
        if quem == "talvez-gpt":  # outros serviços usam o mesmo começo: pergunta antes de enviar a chave a alguém
            if confirmada != "gpt":
                return {"pergunta": "gpt"}
            quem = "gpt"
        if quem not in servicos.NOMES:
            raise ErroTraducao(codigo="outroservico" if quem == "outro" else "naochave")
        with self.trava:
            self.conexao += 1
            minha = self.conexao
        servico = self.criar(quem, chave)
        try:
            aviso = self._conferir_chave(servico, quem, minha)
        except ErroTraducao as erro:
            erro.quem = quem
            raise
        with self.trava:
            if minha != self.conexao:
                raise ErroTraducao(codigo="desistiu")
            cofre.salvar(chave, self._arquivo_da(quem))
            if not aviso or self.tradutor.servico is None or self.config["quemTraduz"] == quem:
                self._usar(quem, servico, aviso)
        self._avisar_ajustes()
        return {**self.resumo(), "conectou": quem, "aviso": aviso.codigo if aviso else ""}

    def _conferir_chave(self, servico, quem, minha):
        """None se está tudo certo, ou o erro de uma chave certa numa conta sem crédito ou no limite."""
        prazo = time.monotonic() + (60 if quem == "google" else 0)  # chave nova do Google leva até um minuto para valer
        while True:
            try:
                self._gastou(servico.conferir())
                return None
            except ErroTraducao as erro:
                if erro.codigo == "muitos":
                    return None
                if erro.codigo in ("credito", "gasto", "limite"):
                    return erro
                if erro.codigo != "chave" or time.monotonic() >= prazo or minha != self.conexao:
                    raise
            time.sleep(4)

    def trocar_quem(self, quem):
        servico = self._servico_guardado(quem) if quem in preferencias.SERVICOS else None
        if servico is None:
            raise ErroTraducao(codigo="semchave")
        self._usar(quem, servico)
        self._avisar_ajustes()

    def remover_chave(self, quem=""):
        quem = quem or self.config["quemTraduz"] or "claude"
        if quem not in preferencias.SERVICOS:
            raise ValueError("Serviço desconhecido.")
        cofre.remover(self._arquivo_da(quem))
        if quem == self.config["quemTraduz"]:
            self._usar("", None)
        self._avisar_ajustes()

    # a tradução parou?
    def _parada(self):
        p = self.parada
        return p and {"motivo": p["motivo"], "volta": p["volta"] and p["volta"].isoformat()}

    def _parar(self, servico, erro):
        with self.trava:
            if servico is not self.tradutor.servico:
                return  # resposta atrasada de quem já foi trocado
            self.parada = {"motivo": erro.codigo, "volta": erro.volta, "tentou": time.monotonic()}
            self.emitir("parada", valor=self._parada())

    def _voltar(self, servico):
        with self.trava:
            if self.parada and servico is self.tradutor.servico:
                self.parada = None
                self.emitir("parada", valor=None)

    def _impedimento(self):
        """O código que impede de chamar quem traduz agora, ou None."""
        with self.trava:
            if self.tradutor.servico is None:
                return "semchave"
            p = self.parada
            if p is None or p["volta"] and datetime.now(timezone.utc) >= p["volta"]:
                return None
            if p["motivo"] in ("credito", "gasto") and time.monotonic() - p["tentou"] >= 60:
                p["tentou"] = time.monotonic()
                return None
            return p["motivo"]

    def _chamar(self, pedido):
        codigo = self._impedimento()
        if codigo:
            raise ErroTraducao(codigo=codigo)
        servico = self.tradutor.servico
        try:
            resultado = pedido(self.tradutor)
        except ErroTraducao as erro:
            if erro.codigo in PARAM:
                self._parar(servico, erro)
            raise
        self._voltar(servico)
        return resultado

    def conferir_credito(self):
        """A pessoa voltou ao painel, talvez depois de pagar: confere na hora, sem esperar alguém falar."""
        with self.trava:
            if not self.parada or self.parada["motivo"] not in ("credito", "gasto"):
                return
            self.parada["tentou"] -= 60
        self._gastou(self._chamar(lambda t: t.servico.conferir()))

    def _gasto(self):
        hoje = self.config["googleHoje"]
        return {"dolares": round(self.gasto, 4), "falasHoje": hoje["falas"] if hoje["dia"] == servicos.dia_do_google() else 0}

    def _gastou(self, dolares):
        with self.trava:
            self.gasto += dolares
            self.emitir("gasto", **self._gasto())

    # falas
    def ao_ouvir(self, texto, idioma):
        if idioma == self.config["meuIdioma"]:
            return  # o jogador trocou o idioma dele enquanto esta fala era transcrita
        with self.trava:
            fala = {"id": next(self.ids), "texto": texto, "idioma": idioma}
            self.ultimo_idioma = idioma
            self.conversa.append(("Outro jogador", texto))
            fala["conversa"] = list(self.conversa)
            self.falas[fala["id"]] = fala
            while len(self.falas) > FALAS_GUARDADAS:
                self.falas.pop(next(iter(self.falas)))
            servico, modo = self.tradutor.servico, self.config["sugestoes"]
            # Pergunta pede sugestão junto com a tradução. No Google, as duas vêm num pedido só; parado, tenta só a tradução.
            junto = bool(servico and servico.quem != "google" and not self.parada and (modo == "sempre" or modo == "auto" and "?" in texto))
            fala["sugerida"] = junto
        self.emitir("fala", id=fala["id"], texto=texto, idioma=idioma, sugerir=junto)
        self._em_paralelo("traducao", fala, lambda: self._traduzir(fala))
        if junto:
            self._em_paralelo("sugestoes", fala, lambda: self._sugerir(fala))

    def _da_fala(self, tipo, fala, **dados):
        with self.trava:
            if fala["id"] in self.falas:  # se limpou, a resposta não interessa mais
                self.emitir(tipo, id=fala["id"], **dados)

    def _em_paralelo(self, tipo, fala, tarefa):
        def rodar():
            try:
                tarefa()
            except ErroTraducao as erro:
                self._da_fala(tipo, fala, **self._erro(erro))
            except Exception as erro:
                print(f"Erro inesperado em {tipo}: {type(erro).__name__}")
                self._da_fala(tipo, fala, **self._erro(ErroTraducao(codigo="falha")))
        threading.Thread(target=rodar, daemon=True).start()

    def _tom(self):
        return self.config["personas"][self.config["persona"]]

    def _traduzir(self, fala):
        modo, servico = self.config["sugestoes"], self.tradutor.servico
        no_google = servico is not None and servico.quem == "google"
        if no_google and modo != "nunca":
            r = self._chamar(lambda t: t.traduzir_e_sugerir(fala["conversa"], fala["idioma"], self._tom(), modo == "sempre"))
        else:
            r = self._chamar(lambda t: t.traduzir(fala["texto"]))
        self._da_fala("traducao", fala, valor=r["traducao"], pedeResposta=r["pedeResposta"])
        if no_google:
            self._contar_fala()
        if r.get("respostas"):
            self._da_fala("sugestoes", fala, valor=r["respostas"])
        elif fala["id"] in self.falas and not fala["sugerida"] and (modo == "sempre" or modo == "auto" and r["pedeResposta"]):
            self._em_paralelo("sugestoes", fala, lambda: self._sugerir(fala))

    def _sugerir(self, fala):
        fala["sugerida"] = True  # refazer a tradução não paga por elas outra vez
        try:
            respostas = self._chamar(lambda t: t.sugerir(fala["conversa"], fala["idioma"], self._tom()))
            if not respostas:
                raise ErroTraducao(codigo="falha")
        except ErroTraducao:
            fala["sugerida"] = False
            raise
        self._da_fala("sugestoes", fala, valor=respostas)

    def _contar_fala(self):
        with self.trava:
            dia, hoje = servicos.dia_do_google(), self.config["googleHoje"]
            try:
                self._guardar(googleHoje={"dia": dia, "falas": (hoje["falas"] if hoje["dia"] == dia else 0) + 1})
            except OSError:
                pass  # disco cheio: perde a conta do dia, não a tradução que acabou de chegar
            self.emitir("gasto", **self._gasto())

    def refazer(self, numero, o_que):
        with self.trava:
            fala = self.falas.get(numero)
        if fala is None or o_que not in ("traducao", "sugestoes"):
            raise ValueError("Essa fala não está mais na tela.")
        self._em_paralelo(o_que, fala, (lambda: self._traduzir(fala)) if o_que == "traducao" else (lambda: self._sugerir(fala)))

    # respostas do jogador
    def _idioma_deles(self):
        """O escolhido nos ajustes. Para quem pediu para detectar, o da última fala."""
        meu, idioma = self.config["meuIdioma"], self.config["idioma"]
        if idioma != "auto":
            return idioma
        return self.ultimo_idioma if self.ultimo_idioma not in ("", meu) else "pt" if meu == "en" else "en"

    def responder(self, texto):
        idioma, geracao = self._idioma_deles(), self.geracao
        r = self._chamar(lambda t: t.responder(texto, idioma))
        with self.trava:
            if geracao != self.geracao:
                return {**r, "descartada": True}
            self.conversa.append(("Eu", r["texto"]))
        return {**r, "idioma": idioma}

    def escolher(self, texto):
        self.conversa.append(("Eu", texto))

    def conferir(self, texto, idioma):
        return {"significado": self._chamar(lambda t: t.conferir(texto, idioma if idioma in textos.DELES else "en"))}

    # botões
    def alternar(self, ligar=None):
        if ligar is None:
            ligar = not self.ouvinte.ligado
        self.ouvinte.ligar() if ligar else self.ouvinte.desligar()

    def limpar(self):
        with self.trava:
            self.conversa.clear()  # as próximas sugestões não usam mais a conversa antiga
            self.falas.clear()
            self.geracao += 1
            self.emitir("limpar")

    def abrir(self, pagina):
        endereco = versao.pagina() if pagina == "versao" else PAGINAS.get(pagina)
        if not endereco:
            raise ValueError("Página desconhecida.")
        self.abrir_endereco(endereco)

    # versão nova
    def novidade(self):
        guardado = self.config["versao"]
        numero, recado = str(guardado.get("versao", "")), versao.limpar_recado(guardado.get("recado"))
        return {"versao": numero if versao.FORMATO.fullmatch(numero) and versao.mais_nova(numero) else "",
                "umClique": self.um_clique,
                "recado": recado if recado and recado["id"] != guardado.get("lido") else None}

    def conferir_versao(self, url=None):
        """Toda vez que o programa abre e, se ele ficar aberto, uma vez por dia. Só depois que existir um repositório."""
        if time.monotonic() < self.proxima_versao:
            return
        achado = versao.conferir(url)
        self.proxima_versao = time.monotonic() + (24 if achado else 1) * 3600  # sem resposta, tenta de novo daqui a uma hora
        if achado:
            self._guardar(versao={**achado, "lido": self.config["versao"].get("lido", "")})
            self.emitir("versao", valor=self.novidade())

    def ler_recado(self):
        recado = self.config["versao"].get("recado")
        if recado:
            self._guardar(versao={**self.config["versao"], "lido": recado["id"]})
        self.emitir("versao", valor=self.novidade())

    def atualizar(self):
        """A pessoa mandou trocar de versão. Segundo clique e segunda janela não começam outra."""
        with self.trava:
            if not self.um_clique or self.atualizacao and self.atualizacao["fase"] != "erro":
                return
            pedido = self.atualizacao = {"fase": "baixando", "feito": 0, "total": 0}
            self.emitir("atualizacao", valor=dict(pedido))
        threading.Thread(target=self._trocar_versao, args=(pedido,), daemon=True).start()

    def cancelar_atualizacao(self):
        with self.trava:
            if self.atualizacao and self.atualizacao["fase"] != "instalando":
                self.atualizacao = None
                self.emitir("atualizacao", valor=None)

    def _trocar_versao(self, pedido):
        def contar(**dados):
            """Devolve False se a pessoa cancelou no meio: o pedido dela não é mais este."""
            with self.trava:
                if self.atualizacao is not pedido:
                    return False
                pedido.update(dados)
                self.emitir("atualizacao", valor=dict(pedido))
                return True

        def andar(feito, total):
            if feito == total or feito * 100 // total != pedido["feito"] * 100 // (pedido["total"] or total):
                contar(feito=feito, total=total)
        try:
            achado = versao.conferir()  # de novo: o número e a conferência do arquivo têm que ser do mesmo lançamento
            if not achado or not achado["versao"] or not achado["sha256"]:
                raise OSError("não há versão nova para baixar")
            instalador = atualizacao.baixar(versao.arquivo(achado["versao"]), achado["sha256"], DADOS / "atualizacao", andar,
                                            lambda: self.atualizacao is not pedido)
            if contar(fase="instalando"):
                atualizacao.instalar(instalador, self.config["meuIdioma"])
                self.fechar()
        except atualizacao.Cancelou:
            pass
        except Exception as erro:
            print(f"Não consegui atualizar: {type(erro).__name__}: {erro}")
            contar(fase="erro")

    def vigiar(self):
        """De vez em quando: solta o limite do dia na hora em que ele zera, desliga se fecharam o painel e procura versão nova."""
        def rodar():
            while True:
                try:
                    self.soltar_limite()
                    self.desligar_sem_painel()
                    self.conferir_versao()
                except Exception as erro:
                    print(f"Erro inesperado no vigia: {type(erro).__name__}")
                time.sleep(20)
        threading.Thread(target=rodar, daemon=True).start()

    def desligar_sem_painel(self):
        """Sem painel, ninguém vê o que está sendo ouvido e enviado. Duas voltas, porque recarregar a página também passa por zero."""
        self.sem_painel = 0 if self.clientes else self.sem_painel + 1
        if self.sem_painel > 1 and self.ouvinte.ligado:
            self.ouvinte.desligar()
        if self.sem_painel > 2 and self.sair:
            self.sair(0)

    def soltar_limite(self):
        with self.trava:
            if self.parada and self.parada["volta"] and datetime.now(timezone.utc) >= self.parada["volta"]:
                self.parada = None
                self.emitir("parada", valor=None)


def pagina():
    """O painel com os textos de todos os idiomas dentro. O '<' vai escapado para nada ali virar HTML."""
    dados = {"versao": versao.VERSAO, "textos": {
        meu: {**t, "prontas": {deles: [{**p, "pronuncia": p.get("pronuncia") or pronunciar(p["texto"], meu)} for p in frases]
                               for deles, frases in t["prontas"].items()}}
        for meu, t in textos.TODOS.items()}}
    miolo = json.dumps(dados, ensure_ascii=False).replace("<", "\\u003c")
    return (PAINEL / "index.html").read_text(encoding="utf-8").replace("{{dados}}", miolo).encode()


class Pedido(BaseHTTPRequestHandler):
    app = None

    def log_message(self, *_):
        pass

    def _enviar(self, codigo, corpo, tipo="application/json", guardar="no-store"):
        if not isinstance(corpo, bytes):
            corpo = json.dumps(corpo, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo if tipo.startswith(("font", "image", "audio")) else f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", guardar)
        for nome, valor in SEGURANCA.items():
            self.send_header(nome, valor)
        self.end_headers()
        self.wfile.write(corpo)

    def _permitido(self):
        """Impede que um site aberto no navegador use o painel."""
        local = f"127.0.0.1:{self.server.server_port}"
        origem = self.headers.get("Origin")
        if self.headers.get("Host") == local and origem in (None, f"http://{local}") and self.headers.get("Sec-Fetch-Site") in (None, "same-origin", "none"):
            return True
        self._enviar(403, {"erro": "Acesso negado."})
        return False

    def do_GET(self):
        if not self._permitido():
            return
        nome = self.path.removeprefix("/arquivos/")
        if self.path == "/":
            self._enviar(200, pagina(), "text/html")
        elif self.path == "/eventos":
            self._eventos()
        elif self.path.startswith("/arquivos/") and nome in ARQUIVOS:
            self._enviar(200, ARQUIVOS[nome].read_bytes(), TIPOS[ARQUIVOS[nome].suffix])
        else:
            self._enviar(404, {"erro": "Página não encontrada."})

    def _eventos(self):
        fila = queue.Queue()
        with self.app.trava:
            self.app.clientes.add(fila)
            evento = {"tipo": "inicio", **self.app.resumo()}
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            while True:
                linha = f"data: {json.dumps(evento, ensure_ascii=False)}\n\n" if evento else ": \n\n"
                self.wfile.write(linha.encode())
                self.wfile.flush()
                try:
                    evento = fila.get(timeout=15)
                except queue.Empty:
                    evento = None
        except OSError:
            pass  # o painel foi fechado
        finally:
            with self.app.trava:
                self.app.clientes.discard(fila)

    def _texto(self, dados, limite=200):
        texto = str(dados.get("texto", "")).strip()[:limite]
        if not texto:
            raise ValueError("Falta o texto.")
        return texto

    def _atender(self, dados):
        """Resposta da rota, ou None se ela não existe."""
        app = self.app
        if self.path == "/alternar":
            ligar = dados.get("ligar")
            app.alternar(ligar if isinstance(ligar, bool) else None)
        elif self.path == "/limpar":
            app.limpar()
        elif self.path == "/config":
            app.configurar(dados)
            return app.resumo()
        elif self.path == "/chave":
            return app.definir_chave(str(dados.get("chave", "")), str(dados.get("quem", "")))
        elif self.path == "/chave/remover":
            app.remover_chave(str(dados.get("quem", "")))
            return app.resumo()
        elif self.path == "/quem":
            app.trocar_quem(str(dados.get("quem", "")))
            return app.resumo()
        elif self.path == "/responder":
            return app.responder(self._texto(dados))
        elif self.path == "/escolher":
            app.escolher(self._texto(dados))
        elif self.path == "/conferir":
            return app.conferir(self._texto(dados, 600), str(dados.get("idioma", "")))
        elif self.path == "/refazer":
            app.refazer(dados.get("id"), dados.get("oQue"))
        elif self.path == "/abrir":
            app.abrir(str(dados.get("pagina", "")))
        elif self.path == "/recado":
            app.ler_recado()
        elif self.path == "/atualizar":
            app.atualizar()
        elif self.path == "/atualizar/cancelar":
            app.cancelar_atualizacao()
        elif self.path == "/credito":
            app.conferir_credito()
        elif self.path == "/preparar":
            app.ouvinte.preparar()
        else:
            return None
        return {}

    def do_POST(self):
        if not self._permitido():
            return
        try:
            tamanho = min(int(self.headers.get("Content-Length", 0)), 100_000)
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
            if not isinstance(dados, dict):
                raise ValueError("Pedido em formato desconhecido.")
            resposta = self._atender(dados)
            self._enviar(*(404, {"erro": "Página não encontrada."}) if resposta is None else (200, resposta))
        except ErroTraducao as erro:
            self._enviar(400 if erro.codigo in ("naochave", "outroservico") else 502, self.app._erro(erro))
        except (ValueError, KeyError, TypeError) as erro:
            self._enviar(400, {"erro": str(erro), "codigo": "invalido"})
        except OSError:
            self._enviar(500, self.app._erro(ErroTraducao(codigo="disco")))


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32  # o navegador abre várias conexões de uma vez; com as 5 de fábrica, o Windows recusa algumas
    allow_reuse_address = False  # no Windows, reutilizar deixaria abrir duas cópias

    def handle_error(self, pedido, endereco):
        if not isinstance(sys.exc_info()[1], ConnectionError):  # painel que fechou no meio não é erro: encheria o registro à toa
            super().handle_error(pedido, endereco)


def ja_aberto():
    """Quem responde na porta é o Comparsa, ou outro programa?"""
    conexao = http.client.HTTPConnection("127.0.0.1", PORTA, timeout=30)  # a outra cópia ainda pode estar carregando
    try:
        conexao.request("GET", "/")
        return b"<title>Comparsa</title>" in conexao.getresponse().read(4000)
    except (OSError, http.client.HTTPException):
        return False
    finally:
        conexao.close()


def sair_com_o_painel(app, painel, sair=os._exit):
    """Sem a janela preta, fechar o painel é o que fecha o programa."""
    if painel and painel.wait() == 0:  # FECHOU, em moldura.py
        sair(0)
    app.sem_painel = 0
    app.sair = sair  # a janela não é nossa filha: quem percebe que ela fechou é o vigia


def fechar_tudo(url, sair=os._exit, espera=3):
    """Fecha a janela, que guarda o lugar dela, e depois o programa. O instalador só começa a trocar os arquivos quando os dois saem."""
    janela.fechar_painel(url)
    time.sleep(espera)
    sair(0)


def main(sem_terminal=False):
    url = f"http://127.0.0.1:{PORTA}"
    DADOS.mkdir(parents=True, exist_ok=True)
    try:
        servidor = Servidor(("127.0.0.1", PORTA), Pedido)
    except OSError:
        if not ja_aberto():
            raise SystemExit(textos.TODOS[janela.idioma_inicial()]["abrir"]["porta"].replace("{porta}", str(PORTA))) from None
        print("O Comparsa já está aberto. Mostrando o painel.")
        janela.abrir_painel(url, DADOS)
        return
    if sem_terminal:  # os avisos de erro que apareceriam na janela preta; nenhuma fala entra aqui
        sys.stdout = sys.stderr = open(DADOS / "registro.txt", "w", encoding="utf-8", buffering=1)
        faulthandler.enable()
    # A janela abre já, e a página dela espera o programa carregar: na primeira vez, isso leva alguns segundos.
    painel = janela.abrir_painel(url, DADOS) if os.environ.get("TRADUTOR_SEM_JANELA") != "1" else None
    try:
        app = Pedido.app = App(antigo=PASTA / "config.json")
    except Exception:
        if painel:
            painel.terminate()
        raise
    app.fechar = lambda: fechar_tudo(url)
    atualizacao.limpar(DADOS / "atualizacao")
    app.atalho_livre = janela.escutar_atalho(app.alternar)
    app.ouvinte.preparar()
    app.vigiar()
    print(f"Comparsa {versao.VERSAO} pronto em {url}\n{janela.ATALHO} liga e desliga. Feche esta janela para sair.")
    if sem_terminal:
        threading.Thread(target=sair_com_o_painel, args=(app, painel), daemon=True).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
