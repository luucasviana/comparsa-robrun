"""Preferências do jogador: padrão, conferência, conversão do arquivo antigo e gravação."""
import copy
import json
import re
import shutil

import textos

IDIOMAS = (*textos.DELES, "auto")
SUGESTOES = ("auto", "sempre", "nunca")
QUALIDADES = ("melhor", "economica")
SERVICOS = ("google", "claude", "gpt")
PADRAO = {
    "meuIdioma": "pt",
    "idioma": "en",
    "delesEscolhido": False,  # o idioma deles foi escolhido, não é só o de fábrica
    "sugestoes": "auto",
    "qualidade": "melhor",
    "quemTraduz": "",
    "semChave": False,       # escolheu usar sem tradução
    "configurado": False,    # já passou pela primeira vez
    "persona": 0,
    "personas": textos.tons("pt"),
    "transcricao": "small",
    "googleHoje": {"dia": "", "falas": 0},
    "versao": {},            # última resposta do repositório e o recado já lido
}


def _opcao(valores, nome):
    def conferir(valor):
        if valor not in valores:
            raise ValueError(f"{nome} desconhecido: {str(valor)[:40]}")
        return valor
    return conferir


def _sim_ou_nao(valor):
    if not isinstance(valor, bool):
        raise ValueError("Esperava sim ou não.")
    return valor


def _personas(valor):
    if not isinstance(valor, list) or not valor:
        raise ValueError("Deixe pelo menos um tom.")
    personas = [{"nome": str(p["nome"]).strip()[:40], "descricao": str(p["descricao"]).strip()[:600]} for p in valor[:30]]
    if not all(p["nome"] and p["descricao"] for p in personas):
        raise ValueError("Todo tom precisa de nome e descrição.")
    return personas


def _numero(valor):
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError("Esperava um número.")
    return max(0, valor)


def _transcricao(valor):
    if not isinstance(valor, str) or not re.fullmatch(r"[\w.-]{1,60}(/[\w.-]{1,60})?", valor):
        raise ValueError("Modelo de transcrição desconhecido.")
    return valor


def _google(valor):
    return {"dia": str(valor["dia"])[:10], "falas": _numero(valor["falas"])}


def _objeto(valor):
    if not isinstance(valor, dict):
        raise ValueError("Esperava um objeto.")
    return valor


CONFERIR = {
    "meuIdioma": _opcao(textos.IDIOMAS, "Idioma"),
    "idioma": _opcao(IDIOMAS, "Idioma"),
    "sugestoes": _opcao(SUGESTOES, "Ajuste"),
    "qualidade": _opcao(QUALIDADES, "Ajuste"),
    "quemTraduz": _opcao(("", *SERVICOS), "Serviço"),
    "delesEscolhido": _sim_ou_nao,
    "semChave": _sim_ou_nao,
    "configurado": _sim_ou_nao,
    "persona": _numero,
    "personas": _personas,
    "transcricao": _transcricao,
    "googleHoje": _google,
    "versao": _objeto,
}
DO_PAINEL = ("meuIdioma", "idioma", "sugestoes", "qualidade", "semChave", "configurado", "persona", "personas")


def validar(dados):
    """O que veio do painel: devolve só os campos conhecidos, ou levanta ValueError."""
    try:
        return {campo: CONFERIR[campo](dados[campo]) for campo in DO_PAINEL if campo in dados}
    except (KeyError, TypeError, AttributeError):
        raise ValueError("Não entendi esse ajuste.") from None


def juntar(config, novo):
    """Aplica a mudança e mantém o tom escolhido dentro da lista. O que é de fábrica acompanha o idioma do jogador."""
    junto = {**config, **novo}
    antes, meu = config["meuIdioma"], junto["meuIdioma"]
    if meu != antes and "personas" not in novo:
        de, para = textos.tons(antes), textos.tons(meu)
        junto["personas"] = [para[de.index(p)] if p in de else p for p in junto["personas"]]
    escolhido = "idioma" in novo or config["delesEscolhido"] or config["idioma"] != textos.deles_de_fabrica(antes)
    if junto["idioma"] == meu or meu != antes and not escolhido:  # ninguém precisa de tradução do próprio idioma
        junto["idioma"], escolhido = textos.deles_de_fabrica(meu), False
    junto["delesEscolhido"] = escolhido
    junto["persona"] = max(0, min(junto["persona"], len(junto["personas"]) - 1))
    return junto


def _do_antigo(dados):
    """O arquivo da primeira versão guardava `sugestoes` como sim ou não e o nome do modelo da Claude."""
    dados = dict(dados)
    if isinstance(dados.get("sugestoes"), bool):
        dados["sugestoes"] = "auto" if dados["sugestoes"] else "nunca"
    if "modelo" in dados:
        dados.setdefault("qualidade", "economica" if "haiku" in str(dados["modelo"]) else "melhor")
    return dados


def carregar(arquivo, antigo=None, guardadas=(), meu_idioma="pt"):
    """Lê as preferências. Campo estragado volta ao padrão; arquivo estragado é guardado ao lado antes de ser refeito."""
    config = copy.deepcopy(PADRAO)
    config.update(meuIdioma=meu_idioma, idioma=textos.deles_de_fabrica(meu_idioma), personas=textos.tons(meu_idioma))
    if guardadas:  # quem já tem chave não passa pela primeira vez; com mais de uma, o painel pergunta qual usar
        config["quemTraduz"], config["configurado"] = guardadas[0] if len(guardadas) == 1 else "", True
    origem = arquivo if arquivo.exists() else antigo if antigo and antigo.exists() else None
    if origem is None:
        return config
    try:
        dados = json.loads(origem.read_text(encoding="utf-8-sig"))
        if not isinstance(dados, dict):
            raise ValueError
    except (OSError, ValueError):
        try:
            shutil.copy(origem, arquivo.with_name("config.estragado.json"))
        except OSError:
            pass
        if origem is arquivo:
            config["quemTraduz"] = ""  # não dá para saber quem estava em uso: melhor perguntar do que gastar na conta errada
        return config
    if origem is antigo:
        dados = _do_antigo(dados)
        dados.pop("meuIdioma", None)
        config.update(meuIdioma="pt", idioma="en", personas=textos.tons("pt"))  # a primeira versão só existia em português
    for campo, conferir in CONFERIR.items():
        if campo in dados:
            try:
                config[campo] = conferir(dados[campo])
            except (ValueError, KeyError, TypeError, AttributeError):
                pass
    return juntar(config, {})


def salvar(arquivo, config):
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    temporario = arquivo.with_suffix(".tmp")
    temporario.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    temporario.replace(arquivo)
