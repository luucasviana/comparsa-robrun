"""Google, Claude e GPT contra um servidor de mentira, com as respostas e os erros da documentação deles.

Rodar: python -m unittest test_servicos
"""
import json
import os
import socket
import threading
import unittest
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import anthropic

import servicos
from servicos import ErroTraducao, Claude, Google, Gpt, reconhecer

FORMATO = {"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"], "additionalProperties": False}


class Mentira(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        corpo = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.pedidos.append((self.path, {k.title(): v for k, v in self.headers.items()}, json.loads(corpo)))
        status, dados = self.server.resposta
        saida = dados if isinstance(dados, bytes) else json.dumps(dados).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(saida)))
        self.end_headers()
        self.wfile.write(saida)


class ComServidor(unittest.TestCase):
    def setUp(self):
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Mentira)
        self.http.pedidos, self.http.resposta = [], (200, {})
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)
        self.url = f"http://127.0.0.1:{self.http.server_port}"

    def falha(self, servico, status, dados):
        self.http.resposta = (status, dados)
        with self.assertRaises(ErroTraducao) as caso:
            servico.pedir("i", "t", FORMATO)
        return caso.exception.codigo


class TestEndereco(ComServidor):
    def test_a_chave_do_claude_so_vai_para_a_anthropic(self):
        """Quem usa o Claude Code por outro serviço tem ANTHROPIC_BASE_URL no PC: o Comparsa não pode obedecer."""
        antes = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(antes)))
        os.environ["ANTHROPIC_BASE_URL"], os.environ["ANTHROPIC_AUTH_TOKEN"] = self.url, "de-outro"
        cliente = Claude("sk-ant-x")._cliente
        self.assertEqual(str(cliente.base_url).rstrip("/"), "https://api.anthropic.com")
        self.assertIsNone(cliente.auth_token)

    def test_a_senha_de_outro_servico_nao_vai_no_lugar_da_chave(self):
        antes = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(antes)))
        os.environ["ANTHROPIC_CUSTOM_HEADERS"] = "Authorization: Bearer DE-OUTRO\nx-api-key: DE-OUTRO"
        original, Claude.BASE = Claude.BASE, self.url
        self.addCleanup(setattr, Claude, "BASE", original)
        self.falha(Claude("sk-ant-minha"), 500, {})
        cabecalhos = self.http.pedidos[-1][1]
        self.assertNotIn("DE-OUTRO", str(cabecalhos))
        self.assertIn("sk-ant-minha", str(cabecalhos))


class TestReconhecer(unittest.TestCase):
    def test_cada_chave_no_seu_servico(self):
        casos = {"sk-ant-api03-x": "claude", "AIzaSy" + "x" * 33: "google", "AQ.Ab8": "google", "sk-proj-x": "gpt", "sk-svcacct-x": "gpt",
                 # Escrito inteiro, o GitHub acha que é chave de verdade e recusa o envio.
                 "sk-abc" + "T3BlbkFJ" + "xyz": "gpt", "sk-0123456789": "talvez-gpt", "sk-or-v1-x": "outro", "gsk_x": "outro",
                 "xai-x": "outro", "qualquer coisa": "", "olá": "", "": "", "abc": ""}
        for chave, quem in casos.items():
            self.assertEqual(reconhecer(chave), quem, chave)
        self.assertEqual(reconhecer("AIza" + "x" * 30), "")  # veio cortada


class TestLimiteDoGoogle(unittest.TestCase):
    def test_zera_a_meia_noite_da_california(self):
        def volta(*data):
            return servicos.volta_do_limite(datetime(*data, tzinfo=timezone.utc))
        self.assertEqual(volta(2026, 12, 21, 23), datetime(2026, 12, 22, 8, tzinfo=timezone.utc))  # 5h em Brasília
        self.assertEqual(volta(2026, 7, 10, 3), datetime(2026, 7, 10, 7, tzinfo=timezone.utc))     # 4h em Brasília
        self.assertEqual(servicos.dia_do_google(datetime(2026, 12, 22, 7, 59, tzinfo=timezone.utc)), "2026-12-21")
        self.assertEqual(servicos.dia_do_google(datetime(2026, 12, 22, 8, 1, tzinfo=timezone.utc)), "2026-12-22")

    def test_dias_em_que_o_relogio_muda(self):
        # 2026: começa em 8 de março e termina em 1º de novembro.
        self.assertEqual(servicos.volta_do_limite(datetime(2026, 3, 8, 12, tzinfo=timezone.utc)),
                         datetime(2026, 3, 9, 7, tzinfo=timezone.utc))
        self.assertEqual(servicos.volta_do_limite(datetime(2026, 11, 1, 12, tzinfo=timezone.utc)),
                         datetime(2026, 11, 2, 8, tzinfo=timezone.utc))


class TestGoogle(ComServidor):
    def setUp(self):
        super().setUp()
        self.google = Google("AIza-segredo", self.url)

    def test_pedido_e_resposta(self):
        self.http.resposta = (200, {"candidates": [{"content": {"parts": [{"text": "{\"a\": \"olá\"}"}]}, "finishReason": "STOP"}]})
        self.assertEqual(self.google.pedir("instrução", "texto", FORMATO), ({"a": "olá"}, 0.0))
        caminho, cabecalhos, corpo = self.http.pedidos[0]
        self.assertEqual(caminho, "/models/gemini-3.5-flash-lite:generateContent")
        self.assertEqual(cabecalhos["X-Goog-Api-Key"], "AIza-segredo")
        self.assertNotIn("segredo", caminho + json.dumps(corpo))
        self.assertEqual(corpo["generationConfig"]["responseJsonSchema"], FORMATO)

    def test_erros(self):
        def cota(nome):
            return {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "quota", "details": [
                {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{"quotaId": nome}]}]}}
        casos = [
            (400, {"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT"}}, "chave"),
            (401, {"error": {"code": "authentication", "message": "x"}}, "chave"),
            (403, {"error": {"code": 403, "status": "PERMISSION_DENIED"}}, "chave"),
            (429, cota("GenerateRequestsPerMinutePerProjectPerModel-FreeTier"), "muitos"),
            (429, cota("GenerateRequestsPerDayPerProjectPerModel-FreeTier"), "limite"),
            (429, {"error": {"code": "quota_exceeded", "message": "x"}}, "limite"),
            (503, {"error": {"code": 503, "status": "UNAVAILABLE"}}, "fora"),
            (500, b"<html>", "fora"),
            (400, {"error": {"code": 400, "message": "Invalid JSON"}}, "falha"),
        ]
        for status, dados, codigo in casos:
            self.assertEqual(self.falha(self.google, status, dados), codigo, dados)

    def test_dois_minutos_de_recusa_viram_limite_do_dia(self):
        sem_motivo = (429, {"error": {"code": 429, "message": "quota"}})
        self.assertEqual(self.falha(self.google, *sem_motivo), "muitos")
        self.google._barrado_desde -= 121
        self.assertEqual(self.falha(self.google, *sem_motivo), "limite")

    def test_recusa_e_resposta_quebrada(self):
        self.assertEqual(self.falha(self.google, 200, {"promptFeedback": {"blockReason": "SAFETY"}}), "recusa")
        self.assertEqual(self.falha(self.google, 200, {"candidates": [{"finishReason": "SAFETY"}]}), "recusa")
        self.assertEqual(self.falha(self.google, 200, {"candidates": [{"content": {"parts": [{"text": "{\"a\""}]}}]}), "falha")

    def test_perto_do_limite_por_minuto_so_a_traducao_passa(self):
        self.http.resposta = (200, {"candidates": [{"content": {"parts": [{"text": "{\"a\": \"x\"}"}]}}]})
        for _ in range(Google.POR_MINUTO):
            self.google.pedir("i", "t", FORMATO)
        self.google.pedir("i", "t", FORMATO)  # urgente: passa
        dormiu = []
        original, servicos.time.sleep = servicos.time.sleep, dormiu.append
        self.addCleanup(setattr, servicos.time, "sleep", original)
        with self.assertRaises(ErroTraducao):
            self.google.pedir("i", "t", FORMATO, urgente=False)
        self.assertTrue(dormiu)


class TestGpt(ComServidor):
    def setUp(self):
        super().setUp()
        self.gpt = Gpt("sk-proj-segredo", self.url)

    def test_pedido_resposta_e_preco(self):
        self.http.resposta = (200, {"output": [{"type": "reasoning"}, {"type": "message", "content": [
            {"type": "output_text", "text": "{\"a\": \"oi\"}"}]}], "usage": {"input_tokens": 500_000, "output_tokens": 100_000}})
        self.assertEqual(self.gpt.pedir("i", "t", FORMATO), ({"a": "oi"}, 2.0))
        caminho, cabecalhos, corpo = self.http.pedidos[0]
        self.assertEqual((caminho, cabecalhos["Authorization"]), ("/responses", "Bearer sk-proj-segredo"))
        self.assertEqual((corpo["store"], corpo["text"]["format"]["strict"], corpo["reasoning"]), (False, True, {"effort": "low"}))
        self.assertAlmostEqual(self.gpt.pedir("i", "t", FORMATO, "economica")[1], 0.1)

    def test_erros(self):
        def erro(codigo=None, tipo=None):
            return {"error": {"code": codigo, "type": tipo, "message": "x"}}
        casos = [(401, erro("invalid_api_key"), "chave"), (429, erro("credit_balance_exhausted", "insufficient_quota"), "credito"),
                 (429, erro(None, "insufficient_quota"), "credito"), (429, erro("project_spend_limit_exceeded"), "gasto"),
                 (429, erro("organization_spend_limit_exceeded"), "gasto"), (429, erro("rate_limit_exceeded"), "muitos"),
                 (503, erro("server_is_overloaded"), "fora"), (400, erro("bad"), "falha")]
        for status, dados, codigo in casos:
            self.assertEqual(self.falha(self.gpt, status, dados), codigo, dados)

    def test_recusa(self):
        self.assertEqual(self.falha(self.gpt, 200, {"output": [{"type": "message", "content": [
            {"type": "refusal", "refusal": "não"}]}]}), "recusa")


class TestClaude(ComServidor):
    def setUp(self):
        super().setUp()
        self.claude = Claude(cliente=anthropic.Anthropic(api_key="sk-ant-x", base_url=self.url, max_retries=0))
        self.http.resposta = (200, {"id": "m", "type": "message", "role": "assistant", "model": "claude-haiku-5-5", "stop_reason": "end_turn",
                                    "stop_sequence": None, "content": [{"type": "text", "text": "{\"a\": \"oi\"}"}],
                                    "usage": {"input_tokens": 1_000_000, "output_tokens": 1_000_000}})

    def test_preco_do_modelo_que_respondeu(self):
        self.assertEqual(self.claude.pedir("i", "t", FORMATO), ({"a": "oi"}, 0.6))
        self.assertAlmostEqual(self.claude.conferir(), 0.6)

    def test_so_o_melhor_tem_modelo_reserva(self):
        self.claude.pedir("i", "t", FORMATO)
        self.claude.pedir("i", "t", FORMATO, "economica")
        melhor, economica = [corpo for _, _, corpo in self.http.pedidos]
        self.assertEqual((melhor["fallbacks"], melhor.get("thinking")), ("default", None))
        self.assertEqual((economica.get("fallbacks"), economica["thinking"]), (None, {"type": "disabled"}))

    def test_erros(self):
        def erro(tipo, mensagem="x", **extra):
            return {"type": "error", "error": {"type": tipo, "message": mensagem, **extra}}
        casos = [
            (401, erro("authentication_error"), "chave"), (403, erro("permission_error"), "chave"),
            (402, erro("billing_error"), "credito"),
            (400, erro("invalid_request_error", "Your credit balance is too low to access the Anthropic API."), "credito"),
            (400, erro("invalid_request_error", "You have reached your specified API usage limits. You will regain access"), "gasto"),
            (429, erro("rate_limit_error", details={"error_code": "enforced_spend_limit_reached"}), "gasto"),
            (400, erro("invalid_request_error", "This API key is not scoped to a workspace, so this request must include"), "escopo"),
            (429, erro("rate_limit_error"), "muitos"), (529, erro("overloaded_error"), "fora"), (500, erro("api_error"), "fora"),
            (400, erro("invalid_request_error", "outra coisa"), "falha"),
        ]
        for status, dados, codigo in casos:
            self.assertEqual(self.falha(self.claude, status, dados), codigo, dados)


class TestSemRede(unittest.TestCase):
    def setUp(self):  # aceita e desliga na cara: mais rápido que esperar uma porta fechada
        porta = socket.create_server(("127.0.0.1", 0))
        self.tentativas = []

        def desligar():
            while True:
                try:
                    conexao, _ = porta.accept()
                except OSError:
                    return
                self.tentativas.append(1)
                conexao.close()
        threading.Thread(target=desligar, daemon=True).start()
        self.addCleanup(porta.close)
        self.url = f"http://127.0.0.1:{porta.getsockname()[1]}"

    def test_conexao_que_cai_vira_sem_internet(self):
        for servico in (Google("AIza", self.url), Gpt("sk-proj-x", self.url),
                        Claude(cliente=anthropic.Anthropic(api_key="x", base_url=self.url, max_retries=0))):
            self.tentativas.clear()
            with self.assertRaises(ErroTraducao) as caso:
                servico.pedir("i", "t", FORMATO)
            self.assertEqual(caso.exception.codigo, "internet", servico.quem)
            self.assertEqual(len(self.tentativas), 2, servico.quem)  # uma repetição só

    def test_a_chave_nao_aparece_no_erro(self):
        with self.assertRaises(ErroTraducao) as caso:
            Google("AIza-segredo", self.url).pedir("i", "t", FORMATO)
        self.assertNotIn("segredo", repr(caso.exception) + str(caso.exception.__context__))


if __name__ == "__main__":
    unittest.main()
