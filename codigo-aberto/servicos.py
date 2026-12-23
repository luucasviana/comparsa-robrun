"""Quem traduz: Google, Claude ou GPT.

Os três têm a mesma cara: recebem a instrução, o texto e o formato, e devolvem o JSON pronto e quanto custou em dólar.
Só o texto sai do computador, e cada chave só é enviada ao serviço dela.
"""
import json
import os
import time
from collections import deque
from datetime import datetime, timedelta, timezone

import httpx2

ESPERA = 10.0  # segundos por resposta
NOMES = {"google": "Google", "claude": "Claude", "gpt": "GPT"}
PAGINAS = {
    "google-chave": "https://aistudio.google.com/apikey",
    "claude-chave": "https://platform.claude.com/keys/api-keys",
    "claude-credito": "https://platform.claude.com/spending/billing",
    "gpt-chave": "https://platform.openai.com/api-keys",
    "gpt-credito": "https://platform.openai.com/settings/organization/billing/overview",
}


class ErroTraducao(Exception):
    """`codigo` diz o que houve e a tela escolhe o texto. `mensagem` só é usada quando não há código.

    Param a tradução: chave, credito, gasto, limite. Valem só para aquele pedido: muitos, internet, demora, fora,
    recusa, falha. Só ao conectar: escopo.
    """

    def __init__(self, mensagem="", codigo="", volta=None):
        super().__init__(mensagem or codigo)
        self.mensagem, self.codigo, self.volta = mensagem, codigo, volta


def reconhecer(chave):
    """De quem é a chave, pelo começo: google, claude, gpt, talvez-gpt, outro (serviço que não atendemos) ou ""."""
    if not chave.isascii() or len(chave.split()) != 1:
        return ""
    if chave.startswith("sk-ant-"):
        return "claude"
    if chave.startswith("AIza"):
        return "google" if len(chave) == 39 else ""  # sempre 39 letras: com menos, veio cortada
    if chave.startswith("AQ."):
        return "google"
    if chave.startswith(("sk-or-", "gsk_", "xai-", "sk-admin-")):
        return "outro"
    if chave.startswith(("sk-proj-", "sk-svcacct-")) or chave.startswith("sk-") and "T3BlbkFJ" in chave:
        return "gpt"
    return "talvez-gpt" if chave.startswith("sk-") else ""


def _domingo(ano, mes, ordem):
    primeiro = datetime(ano, mes, 1, tzinfo=timezone.utc)
    return primeiro + timedelta(days=(6 - primeiro.weekday()) % 7 + 7 * (ordem - 1))


def _fuso_da_california(agora):
    """-7 no horário de verão dos EUA (2º domingo de março ao 1º de novembro), -8 no resto do ano."""
    inicio = _domingo(agora.year, 3, 2) + timedelta(hours=10)
    fim = _domingo(agora.year, 11, 1) + timedelta(hours=9)
    return timedelta(hours=-7 if inicio <= agora < fim else -8)


def dia_do_google(agora=None):
    """O limite grátis conta por dia da Califórnia."""
    agora = agora or datetime.now(timezone.utc)
    return (agora + _fuso_da_california(agora)).date().isoformat()


def volta_do_limite(agora=None):
    """Quando o limite grátis zera: a próxima meia-noite da Califórnia."""
    agora = agora or datetime.now(timezone.utc)
    amanha = datetime.fromisoformat(dia_do_google(agora)).replace(tzinfo=timezone.utc) + timedelta(days=1)
    return amanha - _fuso_da_california(amanha + timedelta(hours=8))


def _ler_json(texto):
    try:
        dados = json.loads(texto)
    except ValueError:
        raise ErroTraducao(codigo="falha") from None
    if not isinstance(dados, dict):
        raise ErroTraducao(codigo="falha")
    return dados


class Claude:
    quem = "claude"
    MODELOS = {"melhor": "claude-opus-5-5", "economica": "claude-haiku-5-5"}
    BASE = "https://api.anthropic.com"  # sem isto, vale o ANTHROPIC_BASE_URL do PC, e a chave iria para outro endereço
    # Dólar por milhão de tokens (entrada, saída). O modelo que responde pode ser o reserva.
    PRECOS = {"claude-opus": (4, 20), "claude-haiku": (0.10, 0.50), "claude-sonnet": (2, 10), "claude-fable": (8, 40)}

    def __init__(self, chave=None, cliente=None):
        import anthropic  # só aqui: é a biblioteca que mais atrasa a abertura, e quem usa Google ou GPT não precisa dela
        os.environ.pop("ANTHROPIC_CUSTOM_HEADERS", None)  # é de outro programa: levaria a senha de outro serviço no lugar da chave
        self._sdk = anthropic
        self._cliente = cliente or anthropic.Anthropic(api_key=chave, base_url=self.BASE, timeout=ESPERA, max_retries=0)

    def _chamar(self, **pedido):
        for tentativa in (1, 2):
            try:
                return self._cliente.beta.messages.create(**pedido)
            except self._sdk.APITimeoutError:
                raise ErroTraducao(codigo="demora") from None
            except self._sdk.APIConnectionError:
                if tentativa == 2:
                    raise ErroTraducao(codigo="internet") from None
            except self._sdk.APIStatusError as erro:
                raise ErroTraducao(codigo=self._codigo(erro)) from None
            except self._sdk.AnthropicError:
                raise ErroTraducao(codigo="falha") from None

    @staticmethod
    def _codigo(erro):
        corpo = erro.body if isinstance(erro.body, dict) else {}
        detalhe = corpo.get("error") if isinstance(corpo.get("error"), dict) else corpo
        texto = str(detalhe.get("message", "")).lower()
        codigo = (detalhe.get("details") or {}).get("error_code") if isinstance(detalhe.get("details"), dict) else None
        if erro.status_code in (401, 403):
            return "chave"
        if erro.status_code == 402 or "credit balance" in texto:
            return "credito"
        if codigo == "enforced_spend_limit_reached" or "api usage limits" in texto:
            return "gasto"
        if "not scoped to a workspace" in texto:
            return "escopo"
        if erro.status_code == 429:
            return "muitos"
        return "fora" if erro.status_code >= 500 else "falha"

    def _preco(self, resposta):
        familia = "-".join(str(getattr(resposta, "model", "")).split("-")[:2])
        entrada, saida = self.PRECOS.get(familia, self.PRECOS["claude-opus"])
        uso = getattr(resposta, "usage", None)
        return (getattr(uso, "input_tokens", 0) * entrada + getattr(uso, "output_tokens", 0) * saida) / 1e6

    def pedir(self, instrucao, texto, formato, qualidade="melhor", urgente=True):
        modelo = self.MODELOS[qualidade]
        if modelo.startswith("claude-haiku"):  # sem pensar antes, sugere em 3 s em vez de 4; e não tem modelo reserva
            extra = {"thinking": {"type": "disabled"}}
        else:
            extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
        resposta = self._chamar(
            model=modelo, max_tokens=4000, system=instrucao,
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": formato}},
            messages=[{"role": "user", "content": texto}], **extra)
        if resposta.stop_reason == "refusal":
            raise ErroTraducao(codigo="recusa")
        return _ler_json("".join(b.text for b in resposta.content if b.type == "text")), self._preco(resposta)

    def conferir(self):
        """O menor pedido possível. Consultar os modelos seria grátis, mas não percebe conta sem crédito."""
        return self._preco(self._chamar(
            model=self.MODELOS["economica"], max_tokens=1, thinking={"type": "disabled"},
            messages=[{"role": "user", "content": "oi"}]))


class _PelaRede:
    """O que Google e GPT têm em comum: um POST com JSON, 10 segundos e uma repetição se a conexão cair."""

    def __init__(self, chave, base=None):
        self._chave = chave
        self._base = (base or self.BASE).rstrip("/")
        self._rede = httpx2.Client(timeout=ESPERA)

    def _postar(self, caminho, corpo):
        for tentativa in (1, 2):
            try:
                resposta = self._rede.post(self._base + caminho, json=corpo, headers=self._cabecalhos())
                break
            except httpx2.TimeoutException:
                raise ErroTraducao(codigo="demora") from None
            except httpx2.TransportError:
                if tentativa == 2:
                    raise ErroTraducao(codigo="internet") from None
        try:
            dados = resposta.json()
        except ValueError:
            dados = {}
        dados = dados if isinstance(dados, dict) else {}
        if resposta.status_code >= 400:
            erro = dados.get("error")
            raise self._erro(resposta.status_code, erro if isinstance(erro, dict) else {})
        return dados


class Google(_PelaRede):
    quem = "google"
    BASE = "https://generativelanguage.googleapis.com/v1beta"
    MODELO = "gemini-3.5-flash-lite"
    POR_MINUTO = 12  # medições de terceiros falam em 15; a folga fica para a tradução

    def __init__(self, chave, base=None):
        super().__init__(chave, base)
        self._pedidos = deque()
        self._barrado_desde = None

    def _cabecalhos(self):
        return {"x-goog-api-key": self._chave}

    def _erro(self, status, erro):
        texto = str(erro.get("message", "")).lower()
        detalhes = [d for d in erro.get("details") or [] if isinstance(d, dict)]
        cotas = json.dumps(detalhes)
        if status in (401, 403) or status == 400 and ("api key" in texto or "API_KEY" in cotas):
            return ErroTraducao(codigo="chave")
        if status == 429:
            agora = time.monotonic()
            self._barrado_desde = self._barrado_desde or agora
            # O limite por minuto passa sozinho. Dois minutos seguidos de recusa só podem ser o do dia.
            if erro.get("code") == "quota_exceeded" or "PerDay" in cotas or agora - self._barrado_desde > 120:
                return ErroTraducao(codigo="limite", volta=volta_do_limite())
            return ErroTraducao(codigo="muitos")
        return ErroTraducao(codigo="fora" if status >= 500 else "falha")

    def _esperar_a_vez(self, urgente):
        for _ in range(16):
            agora = time.monotonic()
            while self._pedidos and agora - self._pedidos[0] > 60:
                self._pedidos.popleft()
            if urgente or len(self._pedidos) < self.POR_MINUTO:
                self._pedidos.append(agora)
                return
            time.sleep(0.5)
        raise ErroTraducao(codigo="muitos")

    def pedir(self, instrucao, texto, formato, qualidade="melhor", urgente=True):
        self._esperar_a_vez(urgente)
        dados = self._postar(f"/models/{self.MODELO}:generateContent", {
            "systemInstruction": {"parts": [{"text": instrucao}]},
            "contents": [{"role": "user", "parts": [{"text": texto}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": formato,
                                 "maxOutputTokens": 4000, "thinkingConfig": {"thinkingLevel": "minimal"}}})
        self._barrado_desde = None
        candidato = (dados.get("candidates") or [{}])[0]
        if (dados.get("promptFeedback") or {}).get("blockReason") or not candidato or candidato.get("finishReason") in (
                "SAFETY", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "RECITATION"):
            raise ErroTraducao(codigo="recusa")
        partes = (candidato.get("content") or {}).get("parts") or []
        return _ler_json("".join(p.get("text", "") for p in partes if not p.get("thought"))), 0.0

    def conferir(self):
        self.pedir("Responda ok.", "oi", {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]})
        return 0.0


class Gpt(_PelaRede):
    quem = "gpt"
    BASE = "https://api.openai.com/v1"
    MODELOS = {"melhor": "gpt-6.2-sol", "economica": "gpt-6-luna"}
    PRECOS = {"gpt-6.2-sol": (2, 10), "gpt-6-luna": (0.10, 0.50)}
    RACIOCINIO = {"gpt-6.2-sol": "low", "gpt-6-luna": "none"}  # o mínimo que cada um aceita

    def _cabecalhos(self):
        return {"Authorization": f"Bearer {self._chave}"}

    def _erro(self, status, erro):
        codigo, tipo = str(erro.get("code") or ""), str(erro.get("type") or "")
        if status in (401, 403):
            return ErroTraducao(codigo="chave")
        if status == 429:
            if codigo.endswith(("_spend_limit_exceeded", "_usage_limit_exceeded")):
                return ErroTraducao(codigo="gasto")
            if codigo in ("credit_balance_exhausted", "insufficient_quota") or tipo == "insufficient_quota":
                return ErroTraducao(codigo="credito")
            return ErroTraducao(codigo="muitos")
        return ErroTraducao(codigo="fora" if status >= 500 else "falha")

    def _preco(self, modelo, dados):
        entrada, saida = self.PRECOS[modelo]
        uso = dados.get("usage") or {}
        return (uso.get("input_tokens", 0) * entrada + uso.get("output_tokens", 0) * saida) / 1e6

    def pedir(self, instrucao, texto, formato, qualidade="melhor", urgente=True):
        modelo = self.MODELOS[qualidade]
        dados = self._postar("/responses", {
            "model": modelo, "instructions": instrucao, "input": texto, "store": False, "max_output_tokens": 4000,
            "reasoning": {"effort": self.RACIOCINIO[modelo]},
            "text": {"format": {"type": "json_schema", "name": "resposta", "schema": formato, "strict": True}}})
        pecas = [p for item in dados.get("output") or [] if item.get("type") == "message" for p in item.get("content") or []]
        parou = (dados.get("incomplete_details") or {}).get("reason")
        if parou == "content_filter" or any(p.get("type") == "refusal" for p in pecas):
            raise ErroTraducao(codigo="recusa")
        return (_ler_json("".join(p.get("text", "") for p in pecas if p.get("type") == "output_text")),
                self._preco(modelo, dados))

    def conferir(self):
        modelo = self.MODELOS["economica"]
        dados = self._postar("/responses", {"model": modelo, "input": "oi", "store": False, "max_output_tokens": 16,
                                            "reasoning": {"effort": self.RACIOCINIO[modelo]}})
        return self._preco(modelo, dados)


def criar(quem, chave):
    return {"google": Google, "claude": Claude, "gpt": Gpt}[quem](chave)
