"""
Apostila do fluxo retificado do SUAP.

O texto parte do modelo apostila_suap.html, em Z:, preenchido com os dados da linha da tela. O usuário completa
e edita no modal da tela (o Despacho dos retificados não permite extrair Portaria e Diário), e o texto editado
vai para o SEI no passo da apostila do gerar_docs_retificados.
"""
import html
import logging
import os
import re

from app.config.requests import requests_session
from app.services.sistema_de_cadastro_de_processos.suap.apostila import enviar_apostila_sei
from app.services.sistema_de_cadastro_de_processos.suap.referencia_sei import ReferenciaSeiErro, consultar_referencia_sei
from app.services.sistema_de_licenca_premio.cargo_ficha import formatar_cargo_ficha
from app.utils.formatacoes_utils import formatar_cpf

# ======================================================================
# Constantes
# ======================================================================
CAMINHO_MODELO = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\apostila_suap.html"

# Seções que vão para o SEI, na ordem do documento: (chave que a tela usa, nome da seção no SEI)
SECOES_SEI = (
    ("corpo", "Corpo do Texto"),
    ("data", "Data do documento"),
    ("rodape", "Rodapé"),
)

# O cabeçalho é só prévia no modal: no SEI ele vem do tipo Apostila, numa seção só leitura
SECAO_CABECALHO = "Cabeçalho"

# Rótulos dos campos que o usuário preenche no modal; um campo novo no modelo aparece com o próprio nome
ROTULOS_PENDENTES = {
    "portaria": "nº e data da Portaria",
    "evento_portaria": "evento SEI da Portaria",
    "data_diario": "data do Diário Oficial",
    "letra": "letra do Nível/Referência",
    "quadro": "quadro",
}

# Quadro do cargo: Professor e Professor Assistente são do Magistério; os demais, dos Administrativos
QUADRO_MAGISTERIO = "Quadro Permanente do Magistério Público Estadual"
QUADRO_ADMINISTRATIVO = "Quadro Permanente dos Servidores Administrativos da Secretaria de Estado da Educação"

# ======================================================================
# Auxiliares gerais
# ======================================================================
def _ler_modelo():
    """Lê o modelo em Z:, onde a equipe ajusta o texto sem passar por deploy."""
    try:
        with open(CAMINHO_MODELO, encoding="utf-8") as arquivo:
            return arquivo.read()

    except FileNotFoundError as erro:
        raise RuntimeError(
            "Modelo da apostila não encontrado em Z:. Verifique o arquivo templates-sei\\apostila_suap.html."
        ) from erro

    except OSError as erro:
        raise RuntimeError(f"Não foi possível ler o modelo da apostila em Z:: {erro}") from erro


def _separar_secoes(documento):
    """Separa o modelo pelas marcas <!-- Nome da seção --> e devolve {nome: html}."""
    partes = re.split(r"<!--\s*(.*?)\s*-->", documento)
    return {nome: conteudo.strip() for nome, conteudo in zip(partes[1::2], partes[2::2])}


def _buscar_letra_vinculo(numero_vinculo):
    """
    Letra de salário do vínculo (SGDP_VINCULOS.nivel_salarial), pela rota que o Promove já usa na API.
    Sem resposta ou sem letra, devolve "": a letra fica como campo pendente no modal.
    """
    try:
        resposta = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_progressao_promove/read_servidor_nivel_salarial",
            params={"vinculo_servidor": numero_vinculo},
            timeout=30
        )
        if resposta.ok and resposta.json().get("status") == "success":
            return str(resposta.json().get("data") or "").strip()
        logging.warning(f"Letra do vínculo {numero_vinculo} não encontrada: {resposta.text}")
    except Exception as erro:
        logging.warning(f"Letra do vínculo {numero_vinculo} não encontrada: {erro}")
    return ""


def _cargo_e_quadro(nome_cargo, letra):
    """
    Cargo com classe, nível e referência pela regra do LP (formatar_cargo_ficha) e o quadro do cargo.
    Sem letra, o @letra@ fica no texto e vira campo pendente; sem cargo, cargo e quadro ficam pendentes.
    """
    if not nome_cargo:
        return "", ""

    cargo = formatar_cargo_ficha(nome_cargo, letra or "@letra@")
    quadro = QUADRO_MAGISTERIO if cargo.startswith("Professor") else QUADRO_ADMINISTRATIVO
    return cargo, quadro


def _marcar_pendentes(conteudo):
    """
    Cada @campo@ que o Portal não preencheu vira um destaque que o usuário completa no modal.
    O data-rotulo guarda o texto original: quando o texto muda, o JS sabe que o campo foi preenchido.
    """
    def destacar(match):
        campo = match.group(1)
        rotulo = html.escape(f"[{ROTULOS_PENDENTES.get(campo, campo.replace('_', ' '))}]")
        return f'<span class="apostila-pendente" data-campo="{campo}" data-rotulo="{rotulo}">{rotulo}</span>'

    return re.sub(r"@(\w+)@", destacar, conteudo)


def _ancora_referencia(referencia):
    """Link do SEI como o editor do modal grava (o JS tira class, contenteditable e title ao enviar)."""
    return (
        f'<a class="apostila-ref" contenteditable="false" href="{html.escape(referencia["href"])}" '
        f'target="_blank" rel="noopener noreferrer" title="{html.escape(referencia["descricao"])}">'
        f'<u>{html.escape(referencia["texto"])}</u></a>'
    )


def _link_processo(processo):
    """Nº do processo com o link do SEI; sem resposta do SEI, fica só o número."""
    try:
        return _ancora_referencia(consultar_referencia_sei(processo))
    except ReferenciaSeiErro as erro:
        logging.warning(f"Apostila retificada do processo {processo} sem link do processo: {erro}")
        return html.escape(processo)

# ======================================================================
# Modelo do editor
# ======================================================================
def montar_modelo_apostila_retificada(processo, cpf, vinculo, nome_servidor, nome_sgdp, cargo_sgdp):
    """
    Devolve as seções do modelo ({cabecalho, corpo, data, rodape}) com os dados que o Portal já tem.
    `vinculo` é o texto da tela ("dd/mm/aaaa - CARGO [123456]"). Dado que falta fica como campo pendente.
    """
    secoes = _separar_secoes(_ler_modelo())

    faltando = [nome for _, nome in SECOES_SEI if nome not in secoes]
    if faltando:
        raise RuntimeError(f"O modelo da apostila em Z: está sem a seção {', '.join(faltando)}.")

    match_vinculo = re.search(r"\[(\d+)\]", vinculo or "")
    match_cargo = re.search(r" - (.*?)\s*\[", vinculo or "")
    numero_vinculo = match_vinculo.group(1) if match_vinculo else ""
    nome_cargo = match_cargo.group(1).strip() if match_cargo else ""

    # A letra custa uma chamada à API: só é buscada se o modelo usa o cargo
    letra = ""
    if numero_vinculo and nome_cargo and any("@cargo@" in conteudo for conteudo in secoes.values()):
        letra = _buscar_letra_vinculo(numero_vinculo)
    cargo, quadro = _cargo_e_quadro(nome_cargo, letra)

    valores = {
        "nome_servidor": str(nome_servidor or "").strip().upper(),
        "cpf": formatar_cpf(cpf) if re.sub(r"\D", "", str(cpf or "")) else "",
        "vinculo": numero_vinculo,
        "cargo": cargo,
        "quadro": quadro,
        "nome_sgdp": str(nome_sgdp or "").strip(),
        "cargo_sgdp": str(cargo_sgdp or "").strip(),
    }

    # O link do processo custa uma consulta ao SEI: só é feito se o modelo usa o campo
    link_processo = None
    if any("@processo@" in conteudo for conteudo in secoes.values()):
        link_processo = _link_processo(processo)

    resultado = {}
    for chave, nome in (("cabecalho", SECAO_CABECALHO),) + SECOES_SEI:
        conteudo = secoes.get(nome, "")
        if link_processo:
            conteudo = conteudo.replace("@processo@", link_processo)
        for campo, valor in valores.items():
            if valor:
                conteudo = conteudo.replace(f"@{campo}@", html.escape(valor, quote=False))
        resultado[chave] = _marcar_pendentes(conteudo)

    return resultado


def apostila_ja_gerada(processo):
    """
    Diz se a Apostila que o SUAP gerou neste processo continua no SEI (nesse caso o fluxo não gera outra).
    Se a API não responder, devolve False: a mesma conferência roda de novo no começo do fluxo e para ele ali.
    """
    try:
        resposta = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_cadastro_de_processos/verificar_documentos_suap",
            json={"processo": processo},
            timeout=60
        )
        if resposta.ok:
            return "Apostila" in (resposta.json().get("data") or [])
        logging.warning(f"verificar_documentos_suap falhou para o processo {processo}: {resposta.text}")
    except Exception as erro:
        logging.warning(f"verificar_documentos_suap falhou para o processo {processo}: {erro}")
    return False

# ======================================================================
# Envio para o SEI
# ======================================================================
def validar_apostila_retificada(apostila):
    """Devolve o motivo pelo qual a apostila editada não pode ir para o SEI, ou None se ela está pronta."""
    if not isinstance(apostila, dict):
        return "A apostila editada não chegou. Abra o editor da apostila de novo."

    for chave, nome in SECOES_SEI:
        if not isinstance(apostila.get(chave), str):
            return f"A seção {nome} da apostila não chegou. Abra o editor da apostila de novo."

    if not re.sub(r"<[^>]*>|&nbsp;|\s", "", apostila["corpo"]):
        return "O corpo da apostila está vazio."

    conteudo = "".join(apostila[chave] for chave, _ in SECOES_SEI)
    if "apostila-pendente" in conteudo or re.search(r"@\w+@", conteudo):
        return "A apostila ainda tem campos para preencher."

    if re.search(r"<\s*(script|iframe|object|embed|style)\b|\son\w+\s*=", conteudo, re.IGNORECASE):
        return "A apostila tem um conteúdo que o SEI não aceita. Restaure o modelo e edite de novo."

    return None


def incluir_apostila_retificada(process_number, apostila, idUnidade, bloco_interno, bloco_assinatura):
    """Cria a apostila editada no SEI, registra no log como "Apostila" e põe no bloco de assinatura."""
    secoes = [{"Nome": nome, "Conteudo": apostila[chave]} for chave, nome in SECOES_SEI]
    return enviar_apostila_sei(process_number, secoes, apostila["corpo"], idUnidade, bloco_interno, bloco_assinatura)
