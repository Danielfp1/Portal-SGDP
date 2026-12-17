# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrão (stdlib)
import asyncio
import base64
import logging
import os
import io
import re
import traceback
import unicodedata

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib import response

from io import BytesIO
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from flask import send_file,  jsonify, request


from reportlab.lib import colors
from reportlab.lib.enums import (TA_CENTER, TA_LEFT,TA_RIGHT,)
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,)


# Imports de terceiros
# import matplotlib.pyplot as plt
import requests
from flask import (Blueprint, current_app, flash, jsonify, make_response, redirect, render_template, request,session, url_for,)
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from playwright.sync_api import sync_playwright
from webview import token


# Imports locais
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.Ferias import Ferias
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_ressarcimentos.DadosCessao import DadosCessao
from app.models.sistema_de_ressarcimentos.VinculosExternos import VinculosExternos
from app.utils.acessos_utils import (acesso_requerido, get_nivel_acesso_usuario,login_requerido,)
from app.utils.log_utils import registrar_log

# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

def buscar_filtros_cessoes_service():
    """
    Busca na API os anos e meses disponíveis
    para os filtros da consulta de cessões.
    """

    response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_ressarcimentos/filtros_cessoes",
        timeout=300
    )

    data = response.json()

    if data["status"] != "success":
        raise Exception(data["message"])

    return data["data"]

def consultar_cessao_service(ano: str, mes: str, query: str, page:int=1, per_page:int=10, tipo_cessao: str=None, onus: str=None) -> dict:

    """
    Consulta cessões cadastradas na API do Sistema de Ressarcimentos.

    Realiza uma requisição HTTP para a API externa aplicando filtros
    opcionais por ano, mês, tipo de cessão, ônus e texto pesquisado.

    Args:
        ano (str):
            Ano para filtro. Caso seja "Todos os anos", o filtro é removido.

        mes (str):
            Mês para filtro. Caso seja "Todos os meses", o filtro é removido.

        query (str):
            Texto pesquisado.

        page (int, optional):
            Página atual da paginação.

        per_page (int, optional):
            Quantidade de itens por página.

        tipo_cessao (str, optional):
            "Saída" ou "Entrada". Vazio traz as duas.

        onus (str, optional):
            "RESSARCIMENTO" ou "REQUISITANTE". Vazio traz todos.

    Returns:
        dict:
            Estrutura contendo:

            items (list):
                Lista de cessões.

            total_pages (int):
                Quantidade total de páginas.

    Raises:
        Exception:
            Caso a API retorne erro.
    """
    
    ano = None if ano in ("0", "Todos os anos") else ano
    mes = None if mes in ("0", "Todos os meses") else mes

    response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_ressarcimentos/buscar_cessoes",
                                    params={
                                        "filtro_ano": ano,
                                        "filtro_mes": mes,
                                        "filtro_tipo_cessao": tipo_cessao or None,
                                        "filtro_onus": onus or None,
                                        "query": query,
                                        "page": page,
                                        "per_page": per_page
                                    }, timeout=300)
    data = response.json()

    if data["status"] != "success":
        raise Exception(data["message"])
    return data["data"]


def consultar_cessao_ById_service(id_cessao: int) -> dict:
    
    """
    Busca uma cessão específica pelo ID.

    Args:
        id_cessao (int):
            ID da cessão.

    Returns:
        dict:
            Dados completos da cessão.

    Raises:
        Exception:
            Caso a API retorne erro.
    """
    
    response = requests_session.get(
        f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_cessao/{id_cessao}',
        headers={"Content-Type": "application/json"},
        timeout=300
    )
    data = response.json()

    if data["status"] != "success":
        raise Exception(data["message"])
    return data["data"]
# =================================================================================================================================================================
# BUSCAR DADOS DO SERVIDOR
# =================================================================================================================================================================

# Situações do vínculo que NÃO podem ser cedidas na Saída.
SITUACOES_VINCULO_BLOQUEADAS = (
    "Nomeado em Comissão sem Vínculo Efetivo",
    "Contratado Temporário",
    "Cedido para Órgão do Sistema",
)

MENSAGEM_NAO_EFETIVO = (
    "O servidor pesquisado não tem vínculo ativo que possa ser cedido. Tente outro CPF."
)


def normalizar_situacao(situacao) -> str:
    """Remove acentos, espaços e diferença de maiúsculas para comparar."""

    texto = unicodedata.normalize("NFD", str(situacao or ""))
    texto = "".join(letra for letra in texto if not unicodedata.combining(letra))

    return "".join(texto.casefold().split())


def situacao_permitida_saida(situacao) -> bool:
    """Indica se a situação do vínculo permite cessão de Saída."""

    return normalizar_situacao(situacao) not in {
        normalizar_situacao(bloqueada)
        for bloqueada in SITUACOES_VINCULO_BLOQUEADAS
    }


def buscar_vinculos_servidor(cpf) -> list:
    """
    Busca os vínculos do servidor na tabela Vinculo (somente leitura).

    Parte do id da tabela Servidor e procura em Vinculo.servidor_id.
    Quem mudou de situação tem mais de um vínculo: o ativo é o que
    não tem data_fim ou tem data_fim maior que a data atual.

    Returns:
        list: linhas com id, situacao_vinculo e data_fim.
    """

    numeros = re.sub(r"\D", "", str(cpf or ""))
    formatado = re.sub(
        r"^(\d{3})(\d{3})(\d{3})(\d{2})$", r"\1.\2.\3-\4", numeros
    )

    return db.session.execute(
        db.select(Vinculo.id, Vinculo.situacao_vinculo, Vinculo.data_fim)
        .join(Servidor, Servidor.id == Vinculo.servidor_id)
        .where(Servidor.cpf.in_([numeros, formatado]))
    ).all()


def buscar_ids_vinculos_saida(cpf) -> tuple:
    """
    Separa os vínculos do servidor que podem ir para a Saída:
    ativos (sem data_fim ou com data_fim maior que a data atual)
    e fora das situações bloqueadas.

    Returns:
        tuple:
            tem_vinculo (bool): o servidor tem algum vínculo no banco.
            ids_permitidos (set): ids (texto) dos vínculos permitidos.
    """

    hoje = datetime.now().date()
    vinculos = buscar_vinculos_servidor(cpf)

    ids_permitidos = {
        str(vinculo.id)
        for vinculo in vinculos
        if (vinculo.data_fim is None or vinculo.data_fim > hoje)
        and situacao_permitida_saida(vinculo.situacao_vinculo)
    }

    return bool(vinculos), ids_permitidos


def buscar_dados_servidor_service(cpf, tipo_cessao):
    
    """
    Consulta dados do servidor na API externa.

    Args:
        cpf (str):
            CPF do servidor.

        tipo_cessao (str):
            Tipo de cessão selecionada.

    Returns:
        dict:
            sucesso (bool)
            dados (dict)
            erro (str)
    """

    payload = {
        "cpf": cpf,
        "tipo_cessao": tipo_cessao
    }

    try:
        # Saída: só servidor com vínculo ativo (sem data_fim ou com
        # data_fim maior que a data atual) e em situação permitida.
        # CPF sem vínculo no banco segue para a API, que avisa
        # quando o servidor não foi encontrado.
        if tipo_cessao == "Saída":
            tem_vinculo, ids_permitidos = buscar_ids_vinculos_saida(cpf)

            if tem_vinculo and not ids_permitidos:
                return {
                    "sucesso": True,
                    "dados": {
                        "status": "nao_efetivo",
                        "message": MENSAGEM_NAO_EFETIVO
                    }
                }

        response = requests_session.post(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_servidor',
            headers={"Content-Type": "application/json"},
            json={
                "cpf": cpf,
                "tipo_cessao": tipo_cessao
            },
            timeout=30
        )

        if not response.ok:
            return {
                "sucesso": False,
                "erro": "Erro na API externa",
                "status": response.status_code,
                "resposta": response.text
            }

        dados = response.json()

        # Garante que só ficam os vínculos ativos e permitidos.
        # Se sobrar mais de um, o usuário escolhe na tela.
        if tipo_cessao == "Saída" and dados.get("vinculos"):
            dados["vinculos"] = [
                v for v in dados["vinculos"]
                if str(v.get("id_vinculo")) in ids_permitidos
            ]
            dados["quantidade_vinculos"] = len(dados["vinculos"])

        return {
            "sucesso": True,
            "dados": dados
        }

    except Exception as e:
        return {
            "sucesso": False,
            "erro": str(e)
        }
        

def buscar_servidor_por_vinculo_service(vinculo, tipo_cessao):
    """
    Consulta nome e CPF do servidor pelo número do vínculo na API.

    Returns:
        dict:
            sucesso (bool)
            dados (dict)
            erro (str)
    """
    try:
        response = requests_session.post(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_servidor_por_vinculo',
            headers={"Content-Type": "application/json"},
            json={
                "vinculo": vinculo,
                "tipo_cessao": tipo_cessao
            },
            timeout=30
        )

        if not response.ok:
            return {
                "sucesso": False,
                "erro": "Erro na API externa",
                "status": response.status_code,
                "resposta": response.text
            }

        return {
            "sucesso": True,
            "dados": response.json()
        }

    except Exception as e:
        return {
            "sucesso": False,
            "erro": str(e)
        }


def sugestoes_cargo_lotacao_service(campo: str, termo: str, limite: int = 50) -> list:
    """
    Busca cargos ou lotações já gravados no banco (somente leitura).

    "cargo" e "lotacao" vêm da DadosCessao. "cargo_origem" e
    "lotacao_origem" vêm da VinculosExternos (cessão de Entrada).

    Args:
        campo (str): "cargo", "lotacao", "cargo_origem" ou "lotacao_origem".
        termo (str): Texto digitado pelo usuário.
        limite (int): Quantidade máxima de sugestões.

    Returns:
        list: Textos do jeito que estão no banco, sem repetição.
    """

    coluna = {
        "cargo": DadosCessao.cargo_cadastro,
        "lotacao": DadosCessao.lotacao_cadastro,
        "cargo_origem": VinculosExternos.cargo,
        "lotacao_origem": VinculosExternos.lotacao,
    }.get(campo)

    termo = (termo or "").strip()

    if coluna is None or len(termo) < 2:
        return []

    consulta = (
        db.select(coluna)
        .where(coluna.icontains(termo, autoescape=True))
        .distinct()
        .order_by(coluna)
        .limit(limite)
    )

    sugestoes = {}

    for valor in db.session.scalars(consulta):
        texto = (valor or "").strip()

        # Mesmo texto com letras diferentes aparece uma vez só.
        if texto:
            sugestoes.setdefault(texto.upper(), texto)

    return sorted(sugestoes.values(), key=str.upper)


def autocomplete_service(termo: str, tipo: str, tipo_cessao: str):

    params = {
        "q": termo,
        "tipo": tipo,
        "tipo_cessao": tipo_cessao
    }

    response = requests_session.get(
        f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/autocomplete',
        params=params,
        timeout=5
    )

    response.raise_for_status()

    return response.json()



# =================================================================================================================================================================
# CADASTRAR CESSÃO
# =================================================================================================================================================================

def cadastrar_cessao_service(data):
    
    """
    Envia os dados do formulário para cadastro de cessão.

    Converte os nomes do front-end para o formato esperado
    pela API externa.

    Args:
        data (dict):
            Dados recebidos do formulário.

    Returns:
        dict:
            sucesso (bool)
            dados (dict)
            erro (str)
    """

    payload = {
        "tipo_cessao_cadastrado": data.get("tipoCessao"),
        "cpf": data.get("cpf"),
        "nome": data.get("nome"),
        "vinculo_origem": data.get("vinculoOrigem"),
        "vinculo_cadastrado": data.get("vinculoCadastrado"),
        # ID do vínculo escolhido (Saída): o cadastro é por vínculo
        "id_vinculo": data.get("idVinculo"),

        "cargo_origem": data.get("cargoOrigem"),
        "lotacao_origem": data.get("lotacaoOrigem"),

        "cessionario": data.get("cessionario"),
        "cedente": data.get("cedente"),

        "cargo_cessao": data.get("cargoCessao"),
        "lotacao_cessao": data.get("lotacaoCessao"),

        "modalidade_pagamento": data.get("modalidadePagamento"),
        "numero_processo_cessao": data.get("numeroProcesso"),

        "data_inicio": data.get("dataInicio"),
        "data_fim": data.get("dataFim"),

        "ato": data.get("ato"),
        "ato_numero": data.get("atoNumero"),
        "ato_data": data.get("atoData"),

        "numero_diario_oficial": data.get("numeroDiarioOficial"),
        "data_diario_oficial": data.get("dataDiarioOficial"),

        # Casa Civil é opcional: string vazia vira None
        "num_casa_civil": data.get("numCasaCivil") or None,
        "data_casa_civil": data.get("dataCasaCivil") or None,

        "observacao": data.get("observacao"),
        "tipo_publicacao_cadastro": data.get("tipoPublicacao"),
    }

    try:
        # Saída: confere de novo se o vínculo escolhido está ativo
        # e em situação permitida.
        if data.get("tipoCessao") == "Saída":
            _, ids_permitidos = buscar_ids_vinculos_saida(data.get("cpf"))

            if str(data.get("idVinculo")) not in ids_permitidos:
                return {
                    "sucesso": False,
                    "codigo": "nao_efetivo",
                    "message": MENSAGEM_NAO_EFETIVO
                }

        response = requests_session.post(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/cadastrar_cessao_route',
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=30
        )

        # Tenta interpretar a resposta da API como JSON,
        # mesmo quando o status HTTP for 400, 404 etc.
        try:
            dados_api = response.json()

        except Exception:
            return {
                "sucesso": False,
                "status_code": response.status_code,
                "message": response.text or "Resposta inválida da API."
            }

        # ==========================================
        # ERRO RETORNADO PELA API
        # ==========================================

        if not response.ok:
            return {
                "sucesso": False,
                "status_code": response.status_code,
                "message": dados_api.get("message"),
                "erro": dados_api.get("message"),
                "traceback": dados_api.get("traceback")
            }

        # ==========================================
        # API RETORNOU STATUS DE ERRO
        # ==========================================

        if dados_api.get("status") in ["error", "erro"]:
            return {
                "sucesso": False,
                "status_code": response.status_code,
                "message": dados_api.get("message"),
                "erro": dados_api.get("message"),
                "traceback": dados_api.get("traceback")
            }

        # ==========================================
        # SUCESSO
        # ==========================================

        return {
            "sucesso": True,
            "dados": dados_api
        }

    except Exception as e:
        return {
            "sucesso": False,
            "status_code": 500,
            "message": str(e),
            "erro": str(e)
        }

# =================================================================================================================================================================
# BUSCAR DADOS RESSARCIMENTO
# =================================================================================================================================================================

def buscar_dados_ressarcimento_service(id):
    
    """
    Busca dados de ressarcimento pelo ID.

    Args:
        id (int):
            Identificador do ressarcimento.

    Returns:
        dict:
            Dados retornados pela API.
    """

    try:
        response = requests_session.get(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_ressarcimento/{id}',
            headers={"Content-Type": "application/json"},
            timeout=30
        )

        if not response.ok:
            return {
                "sucesso": False,
                "status_code": response.status_code,
                "erro": response.text
            }

        return {
            "sucesso": True,
            "dados": response.json()
        }

    except Exception as e:
        return {
            "sucesso": False,
            "erro": str(e)
        }


# =================================================================================================================================================================
# BUSCAR DADOS CESSÃO
# =================================================================================================================================================================
#Busca os dados do cadastro
def buscar_dados_cessao_service(id):
    
    """
    Busca dados detalhados da cessão.

    Args:
        id (int):
            ID da cessão.

    Returns:
        dict:
            Dados completos da cessão.
    """

    try:
        response = requests_session.get(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_cessao/{id}',
            headers={"Content-Type": "application/json"},
            timeout=30
        )

        if not response.ok:
            return {
                "sucesso": False,
                "status_code": response.status_code,
                "erro": response.text
            }

        return {
            "sucesso": True,
            "dados": response.json()
        }

    except Exception as e:
        return {
            "sucesso": False,
            "erro": str(e)
        }


def consultar_cessao_modal_service(id_cessao):
    """
    Busca os dados de uma cessão para exibição no modal.

    Consulta a API e retorna somente os dados da cessão,
    sem manter o envelope externo da resposta.
    """

    try:
        response = requests_session.get(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_dados_cessao_modal/',
            params={"id_cessao": id_cessao},
            headers={"Content-Type": "application/json"},
            timeout=30
        )

        # Converte a resposta da API para JSON.
        resultado = response.json()

        # Verifica se a API retornou algum erro.
        if not response.ok or resultado.get("status") != "success":
            return {
                "sucesso": False,
                "status_code": response.status_code,
                "erro": resultado.get(
                    "message",
                    "Não foi possível consultar os dados da cessão."
                )
            }

        # Extrai somente os dados da cessão.
        dados = resultado.get("data")

        if not dados:
            return {
                "sucesso": False,
                "status_code": 404,
                "erro": "Dados da cessão não encontrados."
            }

        return {
            "sucesso": True,
            "dados": dados
        }

    except Exception as e:
        logging.exception("Erro ao consultar dados da cessão na API.")

        return {
            "sucesso": False,
            "status_code": 500,
            "erro": str(e)
        }

def salvar_alteracao_cessao_service(data):
    
    try:
        
        response = requests_session.patch(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/salvar_alteracao_modal',
            json=data,
            headers={"Content-Type": "application/json"},
        )
        
        if not response.ok:
            return{
                "sucesso": False,
                "status_code": response.status_code,
                "erro": response.text
            }
            
        return{
            "sucesso": True,
            "dados": response.json()
        }
    except Exception as e:
        return{
            "sucesso": False,
            "erro": str(e)
        }




def renovar_cessao_service(data):
    """
    Encaminha os dados da renovação para a API.

    Recebe os dados enviados pelo formulário do modal,
    organiza os nomes dos campos e envia a requisição.
    """

    try:
        payload = {
            # Identificação da cessão original
            "id_cessao_original": data.get("id_cessao_original"),

            # Dados da nova cessão
            "tipo_cessao_cadastrado": data.get("tipo_cessao"),
            "cessionario": data.get("cessionario"),
            "cedente": data.get("cedente"),
            "cargo_cessao": data.get("cargo_cessao"),
            "lotacao_cessao": data.get("lotacao_cessao"),

            "modalidade_pagamento": data.get("modalidade_pagamento"),

            "numero_processo_cessao": data.get("numero_processo"),

            "data_inicio": data.get("data_inicio"),
            "data_fim": data.get("data_fim"),

            # Ato de publicação
            "ato": data.get("tipo_ato"),
            "ato_numero": data.get("numero_ato"),
            "ato_data": data.get("data_ato"),

            # Diário Oficial
            "numero_diario_oficial": data.get("numero_diario"),
            "data_diario_oficial": data.get("data_diario"),

            # Casa Civil (opcional: vazio vira None)
            "num_casa_civil": data.get("numero_casa_civil") or None,
            "data_casa_civil": data.get("data_casa_civil") or None,

            # Demais informações
            "tipo_publicacao_cadastro": data.get("tipo_publicacao"),
            "observacao": data.get("observacao")
        }

        response = requests_session.post((f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/renovar_cessao_route'),
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=30
        )

        try:
            dados_api = response.json()
        except ValueError:
            dados_api = {}

        if not response.ok or dados_api.get("status") != "success":
            return {
                "sucesso": False,
                "status_code": response.status_code,
                "message": (
                    dados_api.get("message")
                    or dados_api.get("mensagem")
                    or "Não foi possível renovar a cessão."
                )
            }

        return {
            "sucesso": True,
            "status_code": response.status_code,
            "dados": dados_api
        }

    except Exception:
        logging.exception(
            "Erro no service do frontend ao renovar a cessão."
        )

        return {
            "sucesso": False,
            "status_code": 500,
            "message": "Erro ao comunicar com a API de renovação."
        }



# =================================================================================================================================================================
# FINALIZAR CESSÃO
# =================================================================================================================================================================

def finalizar_cessao_service(
    id_cessao,
    data_retorno,
    processo_ato_retorno=None,
    numero_ato_retorno=None,
    ato_retorno=None,
    data_publicacao_retorno=None,
    tipo_publicacao_retorno=None,
    numero_diario_oficial_retorno=None
):
    """Envia a solicitação de finalização para a API."""

    try:
        response = requests_session.patch(
            (f'{os.getenv("API_BASE_URL")}''/api/sistema_de_ressarcimentos/finalizar_cessao'),
            json={
                "id_cessao": id_cessao,
                "data_retorno": data_retorno,
                "processo_retorno": processo_ato_retorno,
                "numero_ato_retorno": numero_ato_retorno,
                "ato_retorno": ato_retorno,
                "data_publicacao_retorno": data_publicacao_retorno,
                "tipo_publicacao_retorno": tipo_publicacao_retorno,
                "numero_diario_oficial_retorno": (
                    numero_diario_oficial_retorno
                )
            }
        )

        try:
            dados_resposta = response.json()
        except ValueError:
            dados_resposta = {}

        if not response.ok:
            return {
                "status": "error",
                "message": dados_resposta.get(
                    "message",
                    "Não foi possível finalizar a cessão."
                )
            }

        return dados_resposta

    except Exception:
        logging.exception("Erro ao chamar a API para finalizar a cessão %s", id_cessao)

        return {
            "status": "error",
            "message": "Erro de comunicação com a API."
        }
        
def editar_dados_retorno_front_service(
    id_cessao,
    data_retorno=None,
    processo_ato_retorno=None,
    numero_ato_retorno=None,
    ato_retorno=None,
    data_publicacao_retorno=None,
    tipo_publicacao_retorno=None,
    numero_diario_oficial_retorno=None
):
    """Envia os dados corrigidos do retorno para a API."""

    try:
        response = requests_session.patch((f'{os.getenv("API_BASE_URL")}''/api/sistema_de_ressarcimentos/editar_dados_retorno'),
            json={
                "id_cessao": id_cessao,
                "data_retorno": data_retorno,
                "processo_retorno": processo_ato_retorno,
                "numero_ato_retorno": numero_ato_retorno,
                "ato_retorno": ato_retorno,
                "data_publicacao_retorno": (data_publicacao_retorno),
                "tipo_publicacao_retorno": (tipo_publicacao_retorno),
                "numero_diario_oficial_retorno": (numero_diario_oficial_retorno)
            }
        )

        try:
            dados_resposta = response.json()
        except ValueError:
            dados_resposta = {}

        if not response.ok:
            return {
                "status": "error",
                "message": dados_resposta.get(
                    "message",
                    "Não foi possível editar os dados do retorno."
                )
            }

        return dados_resposta

    except Exception:
        logging.exception("Erro ao comunicar com a API para editar a cessão %s", id_cessao)

        return {
            "status": "error",
            "message": "Erro de comunicação com a API."
        }


# =================================================================================================================================================================
# NOMES DISPONÍVEIS
# =================================================================================================================================================================

def nomes_disponiveis_service(ano=None):
    """
    Busca nomes e anos disponíveis para cálculo.

    Utilizado para alimentar os selects da tela
    de cálculo de ressarcimento.
    """

    try:

        api_url = (f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/nomes_anos')

        response = requests_session.get(api_url, params={"ano": ano} if ano else {})

        # print("========================================")
        # print("SERVICE FRONT - /nomes_anos")
        # print("URL:", api_url)
        # print("Ano:", ano)
        # print("Status:", response.status_code)
        # print("Resposta:", response.text)
        # print("========================================")

        if response.status_code != 200:

            try:
                erro_api = response.json()
            except Exception:
                erro_api = {}

            return {
                "sucesso": False,
                "erro": erro_api.get(
                    "erro",
                    "Falha ao consultar nomes"
                ),
                "status_code": response.status_code
            }

        data = response.json()

        if not isinstance(data, list):

            return {
                "sucesso": False,
                "erro": "A API não retornou uma lista de servidores.",
                "status_code": response.status_code
            }

        return {
            "sucesso": True,
            "dados": data
        }

    except Exception as e:

        import traceback

        traceback.print_exc()

        return {
            "sucesso": False,
            "erro": str(e)
        }
        
def nomes_disponiveis_cpf_service(cpf, ano):
    try:
        api_url = f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/consultar_por_cpf'
        
        response = requests_session.get(api_url, params={"cpf": cpf, "ano": ano}, timeout=10)
        
        if response.status_code != 200:
            return {
                "sucesso": False,
                "erro": "Falha ao consultar nomes por CPF",
                "status_code": response.status_code
            }
        return{
            "sucesso": True,
            "dados": response.json()
        }
    except Exception as e:
        return {
            "sucesso": False,
            "erro": str(e)
        }


# =================================================================================================================================================================
# ATUALIZAR CESSÃO
# =================================================================================================================================================================

def atualizar_cessao_service(data):
    
    """
    Atualiza os dados de uma cessão.

    Args:
        data (dict):
            Dados alterados pelo usuário.

    Returns:
        dict:
            Resultado da atualização.
    """

    try:
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/atualizar_cessao',
            headers={"Content-Type": "application/json"},
            json=data
        )

        retorno = response.json()

        if not response.ok:
            return {
                "status": "error",
                "message": retorno.get("erro", "Erro ao atualizar."),
                "status_code": response.status_code,
                "response": retorno
            }

        return {
            "status": "success",
            "data": retorno
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "status_code": 500
        }


# =================================================================================================================================================================
# CALCULAR RESSARCIMENTO
# =================================================================================================================================================================

def calcular_ressarcimento_servidor(data):
    
    """
    Solicita cálculo de ressarcimento à API externa.

    Args:
        data (dict):
            Dados do vínculo, período e filtros.

    Returns:
        dict:
            Dados calculados contendo:

            referencia
            proventos
            descontos
            total_geral
    """

    try:
        response = requests_session.post(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/calcular_ressarcimento_servidor',
            headers={"Content-Type": "application/json"},
            json=data
        )
        
        try:
            resultado = response.json()
        except ValueError:
            resultado = {
                "erro": "Resposta inválida da API externa."
            }

        return resultado, response.status_code

        # if not response.ok:
        #     return {
        #         "sucesso": False,
        #         "erro": "Erro na API externa",
        #         "status": response.status_code,
        #         "resposta": response.text
        #     }

        # return {
        #     "sucesso": True,
        #     "dados": response.json()
        # }

    except Exception as e:
        return {
            "erro": str(e)
        }, 500


def excluir_calculo_mes_service(id_ressarcimento, cpf, vinculo):
    """
    Pede à API a exclusão do cálculo de um mês
    (Ressarcimento + RessarcimentoValores), para ser recalculado.

    Returns:
        tuple (dict, status_http)
    """
    try:
        response = requests_session.delete(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/excluir_calculo_mes',
            headers={"Content-Type": "application/json"},
            json={
                "id_ressarcimento": id_ressarcimento,
                "cpf": cpf,
                "vinculo": vinculo
            },
            timeout=30
        )

        try:
            resultado = response.json()
        except ValueError:
            resultado = {
                "status": "error",
                "message": "Resposta inválida da API externa."
            }

        return resultado, response.status_code

    except Exception as e:
        return {"status": "error", "message": str(e)}, 500


# =================================================================================================================================================================
# GERAR PDF
# =================================================================================================================================================================


def buscar_ferias_relatorio(vinculo_id, data_inicio, data_fim) -> list:
    """
    Busca as férias do vínculo para o relatório de cálculo (somente leitura).

    Traz os gozos e as indenizações que caem no período da cessão.
    Indenização não tem gozo, então vale o período aquisitivo.
    A linha "inativo" da tabela de férias fica de fora.

    Args:
        vinculo_id (int): ID da tabela Vinculo. Vínculo externo não tem.
        data_inicio (str): Início da cessão (AAAA-MM-DD).
        data_fim (str): Fim da cessão (AAAA-MM-DD). Vazio = até hoje.

    Returns:
        list: dicts com aquisitivo, gozo, parcela, dias, tipo e processo.
    """

    if not vinculo_id:
        return []

    try:
        inicio = datetime.strptime(str(data_inicio)[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        inicio = None

    try:
        fim = datetime.strptime(str(data_fim)[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        fim = datetime.now().date()

    consulta = (
        db.select(Ferias)
        .where(Ferias.vinculo_id == vinculo_id)
        .order_by(Ferias.inicio_aquisitivo, Ferias.parcela)
    )

    ferias = []

    for linha in db.session.scalars(consulta):

        if (linha.tipo or "").strip().lower() == "inativo":
            continue

        comeco = linha.inicio_gozo or linha.inicio_aquisitivo
        termino = linha.fim_gozo or linha.fim_aquisitivo or comeco

        if not comeco:
            continue

        # Fora do período da cessão
        if (inicio and termino < inicio) or comeco > fim:
            continue

        ferias.append({
            "inicio_aquisitivo": linha.inicio_aquisitivo,
            "fim_aquisitivo": linha.fim_aquisitivo,
            "inicio_gozo": linha.inicio_gozo,
            "fim_gozo": linha.fim_gozo,
            "parcela": linha.parcela,
            "dias": linha.dias,
            "tipo": linha.tipo,
            "processo": linha.processo,
        })

    return ferias


def gerar_pdf_service(data):
    """
    Gera PDF do relatório de cálculo de ressarcimento.

    Fluxo:
        1. Recebe do front-end os dados já calculados.
        2. Organiza os valores recebidos.
        3. Monta o PDF diretamente com ReportLab.
    """

    try:

        # ============================================================
        # 1. DADOS JÁ CALCULADOS
        # ============================================================

        dados_limpos = data.get("valores") or []
        total_geral = data.get("total_geral") or 0

        if not isinstance(dados_limpos, list):
            return {
                "sucesso": False,
                "erro": "Formato inválido: valores não é lista"
            }

        # ============================================================
        # 2. DADOS DO SERVIDOR
        # ============================================================

        servidor = {
            "nome": data.get("nome"),
            "cpf": data.get("cpf"),
            "vinculo": data.get("vinculo"),
            "cargo": data.get("cargo"),
            "lotacao": data.get("lotacao"),
            "origem": data.get("origem"),
            "cessionario": data.get("cessionario"),
            "data_inicio": data.get("data_inicio"),
            "data_fim": data.get("data_fim"),
            "ferias": data.get("ferias"),
            "diario_oficial": data.get("diario_oficial"),
        }

        # Férias do vínculo no período da cessão
        ferias_periodo = buscar_ferias_relatorio(
            data.get("vinculo_id"),
            data.get("data_inicio"),
            data.get("data_fim")
        )

        tipo = data.get("tipo")

        # ============================================================
        # 3. LOGO
        # ============================================================

        caminho_logo = (Path(current_app.root_path)/ "app"/ "static"/ "logos"/ "images.png")

        # ============================================================
        # 4. CRIA PDF
        # ============================================================

        buffer = BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            rightMargin=15 * mm,
            leftMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
        )

        # ============================================================
        # 5. ESTILOS
        # ============================================================

        estilos = getSampleStyleSheet()

        estilo_titulo = ParagraphStyle(
            "Titulo",
            parent=estilos["Title"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1b4f72"),
            spaceAfter=8,
        )

        estilo_normal = ParagraphStyle(
            "NormalCustom",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=10,
        )

        estilo_centralizado = ParagraphStyle(
            "Centralizado",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=8,
            alignment=TA_CENTER,
        )

        estilo_direita = ParagraphStyle(
            "Direita",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=7,
            alignment=TA_RIGHT,
        )

        estilo_cabecalho = ParagraphStyle(
            "Cabecalho",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7,
            alignment=TA_CENTER,
            textColor=colors.white,
        )

        estilo_grupo = ParagraphStyle(
            "Grupo",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            alignment=TA_CENTER,
            textColor=colors.white,
        )

        elementos = []

        # ============================================================
        # 6. CABEÇALHO
        # ============================================================

        if caminho_logo.exists():
            logo = Image(str(caminho_logo))
            logo.drawHeight = 15 * mm
            logo.drawWidth = 24 * mm
        else:
            logo = ""

        cabecalho_texto = [
            Paragraph(
                "<b>SECRETARIA DE ESTADO DA EDUCAÇÃO DE GOIÁS</b>",
                ParagraphStyle("CabecalhoTitulo",
                    parent=estilos["Normal"],
                    fontName="Helvetica-Bold",
                    fontSize=11,
                    textColor=colors.HexColor("#1b4f72"),
                )
            ),
            Paragraph(
                "Sistema de Controle de Ressarcimento",
                ParagraphStyle("CabecalhoSubtitulo",
                    parent=estilos["Normal"],
                    fontSize=8,
                    textColor=colors.HexColor("#666666"),
                )
            ),
        ]

        if logo:
            tabela_cabecalho = Table(
                [[logo, cabecalho_texto]],
                colWidths=[
                    25 * mm,
                    230 * mm
                ]
            )
        else:
            tabela_cabecalho = Table(
                [["", cabecalho_texto]],
                colWidths=[
                    25 * mm,
                    230 * mm
                ]
            )

        tabela_cabecalho.setStyle(
            TableStyle([
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE"
                ),
                (
                    "LINEBELOW",
                    (0, 0),
                    (-1, -1),
                    1.5,
                    colors.HexColor("#1b4f72")
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    1
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    1
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    2
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    2
                ),
            ])
        )

        elementos.append(tabela_cabecalho)
        elementos.append(Spacer(1, 8))

        # ============================================================
        # 7. TÍTULO
        # ============================================================

        elementos.append(
            Paragraph(
                f"RELATÓRIO DE CÁLCULO - {str(tipo or '').upper()}",
                estilo_titulo
            )
        )

        # ============================================================
        # 8. FUNÇÕES AUXILIARES
        # ============================================================

        def moeda(valor):
            try:
                valor = float(valor or 0)
            except (TypeError, ValueError):
                valor = 0
                
            if valor == 0:
                return "-"

            return (
                f"R$ {valor:,.2f}"
                .replace(",", "X")
                .replace(".", ",")
                .replace("X", ".")
            )

        def formatar_data(valor):
            if not valor:
                return ""

            valor = str(valor)

            if len(valor) >= 10 and valor[4] == "-":
                return (
                    f"{valor[8:10]}/"
                    f"{valor[5:7]}/"
                    f"{valor[0:4]}"
                )

            return valor

        # ============================================================
        # 9. INFORMAÇÕES DO SERVIDOR
        # ============================================================

        dados_servidor = [
            [
                Paragraph(f"<b>Nome:</b> {servidor.get('nome') or ''}", estilo_normal),
                Paragraph(f"<b>CPF:</b> {servidor.get('cpf') or ''}",estilo_normal),
                Paragraph(f"<b>Vínculo:</b> {servidor.get('vinculo') or ''}", estilo_normal),
            ],
            [
                Paragraph(f"<b>Cargo:</b> {servidor.get('cargo') or ''}", estilo_normal),
                Paragraph(f"<b>Lotação:</b> {servidor.get('lotacao') or ''}", estilo_normal),
                Paragraph(f"<b>Admissão:</b> "
                        f"{formatar_data(servidor.get('data_inicio'))}", estilo_normal),
            ],
            [
                Paragraph(f"<b>Origem:</b> {servidor.get('origem') or ''}", estilo_normal),
                Paragraph(f"<b>Cessionário:</b> "
                            f"{servidor.get('cessionario') or ''}", estilo_normal),
                Paragraph(f"<b>Término:</b> "
                          f"{formatar_data(servidor.get('data_fim'))}", estilo_normal),
            ],
            [
                Paragraph(f"<b>Férias disponíveis:</b> "
                          f"{servidor.get('ferias') or '0 dias'}", estilo_normal),
                "",
                "",
            ],
        ]

        tabela_servidor = Table(
            dados_servidor,
            colWidths=[
                100 * mm,
                100 * mm,
                78 * mm,
            ],
        )

        tabela_servidor.setStyle(
            TableStyle([
                (
                    "BOX",
                    (0, 0),
                    (-1, -1),
                    0.7,
                    colors.HexColor("#cccccc")
                ),
                (
                    "INNERGRID",
                    (0, 0),
                    (-1, -1),
                    0.3,
                    colors.HexColor("#dddddd")
                ),
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, -1),
                    colors.HexColor("#fafafa")
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE"
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    7
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    7
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    5
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    5
                ),
            ])
        )

        elementos.append(tabela_servidor)
        elementos.append(Spacer(1, 10))

        # ============================================================
        # 10. TABELA DE PROVENTOS
        # ============================================================

        if tipo == "proventos":

            dados_proventos = [
                [
                    Paragraph("Ref", estilo_cabecalho),
                    Paragraph("Bruto", estilo_cabecalho),
                    Paragraph("Férias", estilo_cabecalho),
                    Paragraph("13º", estilo_cabecalho),
                    Paragraph("Patronal", estilo_cabecalho),
                    Paragraph("Pat. 13º", estilo_cabecalho),
                    Paragraph("Total", estilo_cabecalho),
                ]
            ]

            for item in dados_limpos:

                referencia = item.get("referencia") or {}

                mes = referencia.get("mes", "")
                ano = referencia.get("ano", "")

                dados_proventos.append([
                    Paragraph(f"{mes}/{ano}", estilo_centralizado),
                    Paragraph(moeda(item.get("valor")), estilo_direita),
                    Paragraph(moeda(item.get("ferias")), estilo_direita),
                    Paragraph(moeda(item.get("decimo_bruto")), estilo_direita),
                    Paragraph(moeda(item.get("patronal")), estilo_direita),
                    Paragraph(moeda(item.get("patronal_13")), estilo_direita),
                    Paragraph(moeda(item.get("total")), estilo_direita),
                ])

            tabela = Table(
                dados_proventos,
                colWidths=[
                    27 * mm,
                    37 * mm,
                    32 * mm,
                    32 * mm,
                    37 * mm,
                    37 * mm,
                    37 * mm,
                ],
                repeatRows=1,
            )

            tabela.setStyle(
                TableStyle([
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#666666")
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.HexColor("#cccccc")
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE"
                    ),
                    (
                        "ALIGN",
                        (0, 0),
                        (0, -1),
                        "CENTER"
                    ),
                    (
                        "FONTNAME",
                        (0, 0),
                        (-1, 0),
                        "Helvetica-Bold"
                    ),
                    (
                        "FONTSIZE",
                        (0, 0),
                        (-1, -1),
                        8
                    ),
                    (
                        "BACKGROUND",
                        (0, 1),
                        (-1, -1),
                        colors.white
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        4
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        4
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        4
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        4
                    ),
                ])
            )

            elementos.append(tabela)

        # ============================================================
        # 11. DESCONTOS
        # ============================================================

        elif tipo == "descontos":

            # --------------------------------------------------------
            # PROVENTOS
            # --------------------------------------------------------

            tabela_proventos = [
                [
                    Paragraph("Ref", estilo_cabecalho),
                    Paragraph("Líquido", estilo_cabecalho),
                    Paragraph("Férias", estilo_cabecalho),
                    Paragraph("13º", estilo_cabecalho),
                    Paragraph("Total", estilo_cabecalho),
                ]
            ]

            for item in dados_limpos:

                referencia = item.get("referencia") or {}

                mes = referencia.get("mes", "")
                ano = referencia.get("ano", "")

                tabela_proventos.append([
                    Paragraph(f"{mes}/{ano}", estilo_centralizado),
                    Paragraph(moeda(item.get("liquido")), estilo_direita),
                    Paragraph(moeda(item.get("ferias")), estilo_direita),
                    Paragraph(moeda(item.get("decimo_liquido")), estilo_direita),
                    Paragraph(moeda(item.get("total_proventos_desc")), estilo_direita),
                ])

            tabela_proventos_obj = Table(
                tabela_proventos,
                colWidths=[
                    12 * mm,
                    16 * mm,
                    13 * mm,
                    13 * mm,
                    16 * mm,
                ],
                repeatRows=1,
            )

            # --------------------------------------------------------
            # PREVIDÊNCIA
            # --------------------------------------------------------

            tabela_previdencia = [
                [
                    Paragraph("Civil Prev.", estilo_cabecalho),
                    Paragraph("Civil 13º", estilo_cabecalho),
                    Paragraph("Patronal", estilo_cabecalho),
                    Paragraph("Pat. 13º", estilo_cabecalho),
                    Paragraph("Total", estilo_cabecalho),
                ]
            ]

            for item in dados_limpos:

                tabela_previdencia.append([
                    Paragraph(moeda(item.get("civil_prev")), estilo_direita),
                    Paragraph(moeda(item.get("civil_prev_13")), estilo_direita),
                    Paragraph(moeda(item.get("patronal")), estilo_direita),
                    Paragraph(moeda(item.get("patronal_13")), estilo_direita),
                    Paragraph(moeda(item.get("total_previdencia")), estilo_direita),
                ])

            tabela_previdencia_obj = Table(
                tabela_previdencia,
                colWidths=[
                    15 * mm,
                    13 * mm,
                    15 * mm,
                    13 * mm,
                    16 * mm,
                ],
                repeatRows=1,
            )

            # --------------------------------------------------------
            # IRRF
            # --------------------------------------------------------

            tabela_irrf = [
                [
                    Paragraph("IRRF", estilo_cabecalho),
                    Paragraph("IRRF 13º", estilo_cabecalho),
                    Paragraph("Total", estilo_cabecalho),
                ]
            ]

            for item in dados_limpos:

                tabela_irrf.append([
                    Paragraph(moeda(item.get("irrf")), estilo_direita),
                    Paragraph(moeda(item.get("irrf_13")), estilo_direita),
                    Paragraph(moeda(item.get("total_irrf")), estilo_direita
                    ),
                ])

            tabela_irrf_obj = Table(
                tabela_irrf,
                colWidths=[
                    15 * mm,
                    13 * mm,
                    17 * mm,
                ],
                repeatRows=1,
            )

            # --------------------------------------------------------
            # DESCONTOS DIVERSOS
            # --------------------------------------------------------

            tabela_diversos = [
                [
                    Paragraph("Ipasgo", estilo_cabecalho),
                    Paragraph("Sintego", estilo_cabecalho),
                    Paragraph("Empre.", estilo_cabecalho),
                    Paragraph("Seguro", estilo_cabecalho),
                    Paragraph("Total", estilo_cabecalho),
                ]
            ]

            for item in dados_limpos:

                tabela_diversos.append([
                    Paragraph(moeda(item.get("ipasgo")), estilo_direita),
                    Paragraph(moeda(item.get("sintego")), estilo_direita),
                    Paragraph(moeda(item.get("emprestimo")), estilo_direita),
                    Paragraph(moeda(item.get("seguro")), estilo_direita),
                    Paragraph(moeda(item.get("total_diversos")), estilo_direita),
                ])

            tabela_diversos_obj = Table(
                tabela_diversos,
                colWidths=[
                    15 * mm,
                    13 * mm,
                    15 * mm,
                    13 * mm,
                    16 * mm,
                ],
                repeatRows=1,
            )

            # --------------------------------------------------------
            # TOTAL MÊS
            # --------------------------------------------------------

            tabela_total = [
                [
                    Paragraph(
                        "Total Mês",
                        estilo_cabecalho
                    )
                ]
            ]

            for item in dados_limpos:

                tabela_total.append([Paragraph(moeda(item.get("total_mes")), estilo_direita)])

            tabela_total_obj = Table(
                tabela_total,
                colWidths=[
                    20 * mm
                ],
                repeatRows=1,
            )

            # --------------------------------------------------------
            # TABELA PRINCIPAL COM AS 5 TABELAS
            # --------------------------------------------------------

            tabela_descontos = Table(
                [[
                    tabela_proventos_obj,
                    tabela_previdencia_obj,
                    tabela_irrf_obj,
                    tabela_diversos_obj,
                    tabela_total_obj,
                ]],
                colWidths=[
                    70 * mm,
                    72 * mm,
                    45 * mm,
                    72 * mm,
                    19 * mm,
                ],
            )

            tabela_descontos.setStyle(
                TableStyle([
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "TOP"
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        2
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        2
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        0
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        0
                    ),
                ])
            )

            # --------------------------------------------------------
            # ESTILOS DAS TABELAS INTERNAS
            # --------------------------------------------------------

            for tabela in [
                tabela_proventos_obj,
                tabela_previdencia_obj,
                tabela_irrf_obj,
                tabela_diversos_obj,
                tabela_total_obj,
            ]:

                tabela.setStyle(
                    TableStyle([
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.HexColor("#666666")
                        ),
                        (
                            "GRID",
                            (0, 0),
                            (-1, -1),
                            0.4,
                            colors.HexColor("#cccccc")
                        ),
                        (
                            "VALIGN",
                            (0, 0),
                            (-1, -1),
                            "MIDDLE"
                        ),
                        (
                            "FONTNAME",
                            (0, 0),
                            (-1, 0),
                            "Helvetica-Bold"
                        ),
                        (
                            "LEFTPADDING",
                            (0, 0),
                            (-1, -1),
                            2
                        ),
                        (
                            "RIGHTPADDING",
                            (0, 0),
                            (-1, -1),
                            2
                        ),
                        (
                            "TOPPADDING",
                            (0, 0),
                            (-1, -1),
                            3
                        ),
                        (
                            "BOTTOMPADDING",
                            (0, 0),
                            (-1, -1),
                            3
                        ),
                    ])
                )

            elementos.append(tabela_descontos)

        # ============================================================
        # 12. TOTAL GERAL
        # ============================================================

        elementos.append(Spacer(1, 10))

        total_geral_tabela = Table(
            [[
                Paragraph(
                    f"<b>TOTAL GERAL: {moeda(total_geral)}</b>",
                    ParagraphStyle(
                        "TotalGeral",
                        parent=estilos["Normal"],
                        fontName="Helvetica-Bold",
                        fontSize=11,
                        alignment=TA_RIGHT,
                        textColor=colors.HexColor("#1b4f72"),
                    )
                )
            ]],
            colWidths=[
                275 * mm
            ]
        )

        total_geral_tabela.setStyle(
            TableStyle([
                (
                    "LINEABOVE",
                    (0, 0),
                    (-1, -1),
                    1,
                    colors.HexColor("#1b4f72")
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    6
                ),
            ])
        )

        elementos.append(total_geral_tabela)

        # ============================================================
        # 13. FÉRIAS NO PERÍODO DA CESSÃO
        # Só vínculo interno: o externo não tem férias no banco.
        # ============================================================

        if data.get("vinculo_id"):

            elementos.append(Spacer(1, 14))

            titulo_ferias = Paragraph(
                "FÉRIAS NO PERÍODO DA CESSÃO",
                ParagraphStyle(
                    "TituloFerias",
                    parent=estilos["Normal"],
                    fontName="Helvetica-Bold",
                    fontSize=10,
                    textColor=colors.HexColor("#1b4f72"),
                    spaceAfter=4,
                )
            )

            def periodo(inicio, fim):
                if not inicio:
                    return "-"

                return f"{formatar_data(inicio)} a {formatar_data(fim)}"

            dados_ferias = [
                [
                    Paragraph("Período Aquisitivo", estilo_cabecalho),
                    Paragraph("Período de Gozo", estilo_cabecalho),
                    Paragraph("Parcela", estilo_cabecalho),
                    Paragraph("Dias", estilo_cabecalho),
                    Paragraph("Tipo", estilo_cabecalho),
                    Paragraph("Processo", estilo_cabecalho),
                ]
            ]

            for item in ferias_periodo:

                dados_ferias.append([
                    Paragraph(periodo(item.get("inicio_aquisitivo"), item.get("fim_aquisitivo")), estilo_centralizado),
                    Paragraph(periodo(item.get("inicio_gozo"), item.get("fim_gozo")), estilo_centralizado),
                    Paragraph(str(item.get("parcela") or "-"), estilo_centralizado),
                    Paragraph(str(item.get("dias") or "-"), estilo_centralizado),
                    Paragraph(item.get("tipo") or "-", estilo_centralizado),
                    Paragraph(item.get("processo") or "-", estilo_centralizado),
                ])

            if not ferias_periodo:
                dados_ferias.append([
                    Paragraph("Nenhuma férias registrada no período da cessão.", estilo_centralizado),
                    "", "", "", "", "",
                ])

            tabela_ferias = Table(
                dados_ferias,
                colWidths=[
                    62 * mm,
                    62 * mm,
                    22 * mm,
                    22 * mm,
                    40 * mm,
                    59 * mm,
                ],
                repeatRows=1,
            )

            estilo_tabela_ferias = [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#666666")
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.HexColor("#cccccc")
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE"
                ),
                (
                    "BACKGROUND",
                    (0, 1),
                    (-1, -1),
                    colors.white
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    4
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    4
                ),
            ]

            # Sem férias: a mensagem ocupa a linha inteira
            if not ferias_periodo:
                estilo_tabela_ferias.append(("SPAN", (0, 1), (-1, 1)))

            tabela_ferias.setStyle(TableStyle(estilo_tabela_ferias))

            # Título e tabela juntos: o título não fica sozinho no fim da página
            elementos.append(KeepTogether([titulo_ferias, tabela_ferias]))

        # ============================================================
        # 14. GERA PDF
        # ============================================================

        doc.build(elementos)

        pdf = buffer.getvalue()

        buffer.close()

        return {
            "sucesso": True,
            "pdf": pdf
        }

    except Exception as e:

        traceback.print_exc()

        return {
            "sucesso": False,
            "erro": str(e)
        }


# =================================================================================================================================================================
# RELATÓRIO CESSÕES
# =================================================================================================================================================================

def relatorio_cessoes_service():
    
    """
    Monta estrutura do relatório agrupado de cessões.

    Organiza os registros:

    - agrupados por órgão
    - agrupados por mês/ano de retorno

    Returns:
        dict:

            grupos:
                Dados agrupados por órgão.

            retornos:
                Dados agrupados por previsão de retorno.
    """

    try:
        dados = [
            {
                "nome": "João Silva",
                "cpf": "123",
                "cargo": "Professor",
                "orgao": "SEDUC",
                "tipo_ato": "Portaria",
                "numero": "123",
                "data_inicio": "2024-01-01",
                "data_fim": "2026-01-10"
            },
            {
                "nome": "Maria Souza",
                "cpf": "456",
                "cargo": "Coordenador",
                "orgao": "SEDUC",
                "tipo_ato": "Decreto",
                "numero": "456",
                "data_inicio": "2023-05-01",
                "data_fim": "2026-02-15"
            }
        ]

        grupos_orgao = defaultdict(list)
        grupos_retorno = defaultdict(list)

        meses = {
            "01": "JANEIRO", "02": "FEVEREIRO", "03": "MARÇO",
            "04": "ABRIL", "05": "MAIO", "06": "JUNHO",
            "07": "JULHO", "08": "AGOSTO", "09": "SETEMBRO",
            "10": "OUTUBRO", "11": "NOVEMBRO", "12": "DEZEMBRO"
        }

        for d in dados:
            grupos_orgao[d["orgao"]].append(d)

            if d.get("data_fim"):
                mes = d["data_fim"][5:7]
                ano = d["data_fim"][0:4]
                chave = f"{meses[mes]}/{ano}"
                grupos_retorno[chave].append(d)

        return {
            "sucesso": True,
            "grupos": grupos_orgao,
            "retornos": grupos_retorno
        }

    except Exception as e:
        return {
            "sucesso": False,
            "erro": str(e)
        }
        
def atualizar_dados_ressarcimento_service(cpf, vinculo, dados):
    
    """ Atualiza dados digitado pelo usuario
    status:
    Data pagamento:
    Observação:
    
    """
    
    try:
        response =  requests_session.patch(
                    f'{os.getenv("API_BASE_URL").rstrip("/")}/api/sistema_de_ressarcimentos/atualizar_dados_ressarcimento',
                    headers={"Content-Type": "application/json"},
                    json = {
                        "cpf": cpf,
                        "vinculo": vinculo,
                        "dados": dados
                    }
        )
        
        #Tratar erro http
        if not response.ok:
            return {
                "sucesso": False,
                "status_code": response.status_code,
                "erro": response.text
            }
        
        return{
            "sucesso": True,
            "dados": response.json()
        }
             
    except Exception as e:
        return{
            "sucesso": False,
            "erro": str(e)
        }
    


def gerar_grafico_processos(dados_meses):

    # proteção caso venha vazio
    if not dados_meses:
        return None

    meses = list(dados_meses.keys())
    valores = list(dados_meses.values())

    plt.figure(figsize=(6, 3))
    plt.bar(meses, valores, color="#08830e")

    plt.title("Novos processos por mês")
    plt.tight_layout()

    buffer = io.BytesIO()
    plt.savefig(buffer, format="png", dpi=150)
    buffer.seek(0)

    img_base64 = base64.b64encode(buffer.read()).decode("utf-8")

    plt.close()

    return img_base64
    


def relatorio_ressarcimentos_service():
    """
    Busca os dados da API
    """

    try:

        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/relatorio_ressarcimentos')

        response.raise_for_status()

        return response.json()

    except Exception:

        logging.exception("Erro ao buscar relatório de ressarcimentos")

        return []


def gerar_pdf_relatorio_ressarcimentos_service(servidores):
    """
    Gera o relatório de ressarcimentos em PDF utilizando ReportLab.
    """

    try:
        # ==========================================================================================
        # IMPORTS DO REPORTLAB
        # ==========================================================================================

        from io import BytesIO
        from pathlib import Path

        from flask import current_app

        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ( ParagraphStyle, getSampleStyleSheet,)
        from reportlab.lib.units import mm
        from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,)

        # ==========================================================================================
        # DADOS
        # ==========================================================================================

        servidores = servidores or []

        hoje = datetime.now().date()

        processos_ativos = []
        processos_finalizados = []

        servidores_agrupados = defaultdict(list)

        # ==========================================================================================
        # PROCESSAMENTO DOS SERVIDORES
        # ==========================================================================================

        for servidor in servidores:

            orgao = (servidor.get("orgao_destino") or "Sem Órgão")
            servidores_agrupados[orgao].append(servidor)
            data_fim = servidor.get("data_fim_cessao")
            data_retorno = servidor.get("data_retorno")

            # Garante que o campo exista no objeto.
            servidor["orgao_destino"] = (servidor.get("orgao_destino") or "Não informado")

            # ------------------------------------------------------------------
            # Converte data final
            if data_fim:

                try:
                    data_fim = datetime.strptime(data_fim, "%d/%m/%Y").date()

                except (ValueError, TypeError):

                    data_fim = None

            # ------------------------------------------------------------------
            # Converte data de retorno
            # ------------------------------------------------------------------

            if data_retorno:

                try:
                    data_retorno = datetime.strptime(data_retorno, "%d/%m/%Y").date()

                except (ValueError, TypeError):

                    data_retorno = None

            # ------------------------------------------------------------------
            # Data de referência
            # Retorno tem prioridade sobre fim.
            # ------------------------------------------------------------------

            data_ref = (data_retorno
                if data_retorno
                else data_fim
            )

            # ------------------------------------------------------------------
            # Classificação
            # ------------------------------------------------------------------

            if data_ref and data_ref < hoje:

                processos_finalizados.append(servidor)

            elif data_ref and data_ref >= hoje:

                processos_ativos.append(servidor)

        # ==========================================================================================
        # PDF
        # ==========================================================================================

        arquivo = BytesIO()

        documento = SimpleDocTemplate(
            arquivo,
            pagesize=A4,
            rightMargin=12 * mm,
            leftMargin=12 * mm,
            topMargin=10 * mm,
            bottomMargin=10 * mm,
            title="Relatório de Ressarcimentos",
            author="Sistema SGDP",
        )

        # ==========================================================================================
        # CORES
        # ==========================================================================================

        verde = colors.HexColor("#08830E")
        verde_claro = colors.HexColor("#f1f8f2")

        cinza_fundo = colors.HexColor("#f6f8f7")
        cinza_borda = colors.HexColor("#e3e7e4")

        cinza_texto = colors.HexColor("#555555")
        cinza_escuro = colors.HexColor("#252525")

        vermelho = colors.HexColor("#b42318")

        branco = colors.white

        # ==========================================================================================
        # ESTILOS
        # ==========================================================================================

        estilos = getSampleStyleSheet()

        estilo_titulo = ParagraphStyle(
            "TituloRelatorio",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            textColor=cinza_escuro,
            alignment=TA_LEFT,
        )

        estilo_subtitulo = ParagraphStyle("SubtituloRelatorio",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=cinza_texto,
        )

        estilo_codigo = ParagraphStyle("CodigoRelatorio",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7,
            leading=9,
            textColor=verde,
            alignment=TA_RIGHT,
        )

        estilo_data = ParagraphStyle("DataRelatorio",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=cinza_texto,
            alignment=TA_RIGHT,
        )

        estilo_secao = ParagraphStyle("SecaoRelatorio",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=13,
            textColor=cinza_escuro,
        )

        estilo_texto = ParagraphStyle("TextoRelatorio",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=cinza_escuro,
        )

        estilo_centro = ParagraphStyle("TextoCentro",
            parent=estilo_texto,
            alignment=TA_CENTER,
        )

        estilo_tabela = ParagraphStyle("TextoTabela",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9,
            textColor=cinza_escuro,
        )

        estilo_tabela_cabecalho = ParagraphStyle("CabecalhoTabela",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9,
            textColor=branco,
            alignment=TA_CENTER,
        )

        estilo_grupo = ParagraphStyle("GrupoTabela",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=verde,
        )
        
        estilo_numero = ParagraphStyle("NumeroCard",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=18,
            textColor=cinza_escuro,
            alignment=TA_CENTER,
        )

        elementos = []

        # ==========================================================================================
        # LOGO
        # ==========================================================================================

        caminhos_logo = [(Path(current_app.root_path)/ "app"/ "static"/ "logos"/ "images.png"),]

        caminho_logo = None

        for caminho in caminhos_logo:

            if caminho.exists():
                caminho_logo = caminho
                break

        if caminho_logo:

            logo = Image(
                str(caminho_logo),
                width=35 * mm,
                height=13 * mm,
                kind="proportional",
            )

        else:

            logo = Paragraph("<b>SGDP</b>",
                ParagraphStyle("LogoFallback",
                    parent=estilo_titulo,
                    fontSize=16,
                    textColor=verde,
                ),
            )

        # ==========================================================================================
        # CABEÇALHO
        # ==========================================================================================

        cabecalho = Table(
            [
                [
                    logo,

                    [
                        Paragraph("RELATÓRIO DE RESSARCIMENTOS", estilo_titulo,),
                        Paragraph("Sistema SGDP • Secretaria de Estado da Educação", estilo_subtitulo,),
                    ],

                    [
                        Paragraph("REF-SGDP-001", estilo_codigo,),
                        Spacer(1, 2 * mm),
                        Paragraph("<b>Data de emissão</b>", estilo_data,),
                        Paragraph(datetime.now().strftime("%d/%m/%Y"), estilo_data,
                        ),
                    ],
                ]
            ],
            colWidths=[
                40 * mm,
                100 * mm,
                44 * mm,
            ],
        )

        cabecalho.setStyle(
            TableStyle(
                [
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE",
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        0,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        0,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        0,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        0,
                    ),
                ]
            )
        )

        elementos.append(cabecalho)
        elementos.append(Spacer(1, 3 * mm))

        # Linha verde.

        linha = Table(
            [[""]],
            colWidths=[184 * mm],
            rowHeights=[1.2 * mm],
        )

        linha.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, -1),
                        verde,
                    ),
                ]
            )
        )

        elementos.append(linha)
        elementos.append(Spacer(1, 5 * mm))

        # ==========================================================================================
        # INFORMAÇÕES DO DOCUMENTO
        # ==========================================================================================

        informacoes = Table(
            [
                [
                    Paragraph("<b>Sistema</b><br/>SGDP", estilo_texto,),
                    Paragraph("<b>Módulo</b><br/>Ressarcimentos", estilo_texto,),
                    Paragraph("<b>Órgão</b><br/>SEDUC", estilo_texto,),
                    Paragraph("<b>Emissão</b><br/>" + datetime.now().strftime("%d/%m/%Y"), estilo_texto,),
                ]
            ],
            colWidths=[
                46 * mm,
                46 * mm,
                46 * mm,
                46 * mm,
            ],
        )

        informacoes.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, -1),
                        cinza_fundo,
                    ),
                    (
                        "BOX",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "LINEBEFORE",
                        (0, 0),
                        (0, 0),
                        3,
                        verde,
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                ]
            )
        )

        elementos.append(informacoes)
        elementos.append(Spacer(1, 5 * mm))

        # ==========================================================================================
        # CARDS
        # ==========================================================================================

        cards = Table(
            [
                [
                    Paragraph(
                        f"<b>Servidores</b><br/><br/>"
                        f"<font size='16'><b>"
                        f"{len(servidores)}"
                        f"</b></font>",
                        estilo_texto,
                    ),

                    Paragraph(
                        f"<b>Cessões Ativas</b><br/><br/>"
                        f"<font size='16'><b>"
                        f"{len(processos_ativos)}"
                        f"</b></font>",
                        estilo_texto,
                    ),

                    Paragraph(
                        f"<b>Cessões Encerradas</b><br/><br/>"
                        f"<font color='#b42318' size='16'>"
                        f"<b>{len(processos_finalizados)}</b>"
                        f"</font>",
                        estilo_texto,
                    ),

                    Paragraph(
                        "<b>Órgão SEDUC</b><br/><br/>"
                        "<font size='11'>SEDUC</font>",
                        estilo_texto,
                    ),
                ]
            ],
            colWidths=[
                46 * mm,
                46 * mm,
                46 * mm,
                46 * mm,
            ],
        )

        cards.setStyle(
            TableStyle(
                [
                    (
                        "BOX",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "INNERGRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE",
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                ]
            )
        )

        elementos.append(cards)
        elementos.append(Spacer(1, 5 * mm))

        # ==========================================================================================
        # RESUMO
        # ==========================================================================================

        resumo = Table(
            [
                [
                    Paragraph(
                        "<b>Resumo executivo</b><br/>"
                        "Consolidação dos dados de servidores "
                        "em cessão com ressarcimento no Sistema SGDP.",
                        estilo_texto,
                    )
                ]
            ],
            colWidths=[184 * mm],
        )

        resumo.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, -1),
                        verde_claro,
                    ),
                    (
                        "LINEBEFORE",
                        (0, 0),
                        (0, 0),
                        3,
                        verde,
                    ),
                    (
                        "BOX",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        10,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        10,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                ]
            )
        )

        elementos.append(resumo)
        elementos.append(Spacer(1, 6 * mm))

        # ==========================================================================================
        # VISÃO GERAL
        # ==========================================================================================

        elementos.append(Paragraph("Visão Geral",estilo_secao,))
        
        visao_geral = Table(
            [
                [
                    Paragraph("<b>Origem</b><br/>" "Secretaria de Estado da Educação - Centralizada", estilo_texto,),
                    Paragraph("<b>Data de geração</b><br/>" + datetime.now().strftime("%d/%m/%Y"), estilo_texto,),
                ]
            ],
            colWidths=[
                92 * mm,
                92 * mm,
            ],
        )

        visao_geral.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, -1),
                        cinza_fundo,
                    ),
                    (
                        "BOX",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "INNERGRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                ]
            )
        )

        elementos.append(visao_geral)
        elementos.append(Spacer(1, 6 * mm))

        # ==========================================================================================
        # TABELA
        # ==========================================================================================

        elementos.append(Paragraph("Processos Encontrados", estilo_secao,))
        elementos.append(Paragraph("Relação de servidores e períodos de cessão",estilo_subtitulo,))
        elementos.append(Spacer(1, 3 * mm))

        dados_tabela = [
            [
                Paragraph("Processo", estilo_tabela_cabecalho,),
                Paragraph("Servidor", estilo_tabela_cabecalho,),
                Paragraph("Início", estilo_tabela_cabecalho,),
                Paragraph("Fim", estilo_tabela_cabecalho,),
                Paragraph("Retorno", estilo_tabela_cabecalho,),
            ]
        ]

        linhas_grupo = []

        for orgao, lista_servidores in servidores_agrupados.items():

            # Guarda a linha do agrupamento.

            linhas_grupo.append(len(dados_tabela))

            dados_tabela.append(
                [
                    Paragraph(f"<b>Órgão de Cessão: {orgao}</b>", estilo_grupo,),
                    "",
                    "",
                    "",
                    "",
                ]
            )

            for servidor in lista_servidores:

                processo = (servidor.get("processo_cessao")or "—")
                nome = (servidor.get("nome")or "—")
                data_inicio = (servidor.get("data_inicio_cessao")or "—")
                data_fim = (servidor.get("data_fim_cessao")or "—")
                data_retorno = (servidor.get("data_retorno")or "—")
                dados_tabela.append(
                    [
                        Paragraph(str(processo), estilo_tabela,),
                        Paragraph(str(nome), estilo_tabela,),
                        Paragraph(str(data_inicio), estilo_centro,),
                        Paragraph(str(data_fim), estilo_centro,),
                        Paragraph(str(data_retorno), estilo_centro,),
                    ]
                )

        if len(dados_tabela) == 1:

            dados_tabela.append(
                [
                    Paragraph("Nenhum registro encontrado.", estilo_tabela,),
                    "",
                    "",
                    "",
                    "",
                ]
            )

        tabela = Table(dados_tabela,
            colWidths=[
                40 * mm,
                57 * mm,
                29 * mm,
                29 * mm,
                29 * mm,
            ],
            repeatRows=1,
        )

        estilos_tabela = [
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                verde,
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                branco,
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.5,
                cinza_borda,
            ),
            (
                "INNERGRID",
                (0, 0),
                (-1, -1),
                0.35,
                cinza_borda,
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE",
            ),
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                5,
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                5,
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                5,
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                5,
            ),
        ]

        # Formata as linhas de agrupamento.

        for linha in linhas_grupo:

            estilos_tabela.extend(
                [
                    (
                        "SPAN",
                        (0, linha),
                        (-1, linha),
                    ),
                    (
                        "BACKGROUND",
                        (0, linha),
                        (-1, linha),
                        verde_claro,
                    ),
                ]
            )

        tabela.setStyle(TableStyle(estilos_tabela))

        elementos.append(tabela)

        elementos.append(
            Spacer(1, 8 * mm)
        )

        # ==========================================================================================
        # RODAPÉ
        # ==========================================================================================

        elementos.append(
            Paragraph("Relatório gerado automaticamente pelo "
                "Sistema SGDP • Secretaria de Estado da Educação",
                ParagraphStyle(
                    "Rodape",
                    parent=estilo_subtitulo,
                    alignment=TA_CENTER,
                    fontSize=7,
                ),
            )
        )

        # ==========================================================================================
        # GERA O PDF
        # ==========================================================================================

        documento.build(elementos)

        arquivo.seek(0)

        return {
            "sucesso": True,
            "pdf": arquivo.getvalue(),
        }

    except Exception as e:

        logging.exception(
            "Erro ao gerar PDF de ressarcimentos"
        )

        return {
            "sucesso": False,
            "erro": str(e),
        }
        

def relatorio_requisitados_service():

    try:

        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/relatorio_requisitados')

        response.raise_for_status()

        return response.json()

    except Exception:

        logging.exception(
            "Erro ao buscar relatório de requisitados"
        )

        return []


def gerar_pdf_relatorio_requisitados_service(servidores):
    """
    Gera o relatório de requisitantes em PDF utilizando ReportLab.

    O relatório é destinado aos servidores requisitados de origem
    externa, mantendo o mesmo padrão visual do relatório de
    ressarcimentos.
    """

    try:

        # ==========================================================================================
        # IMPORTS
        # ==========================================================================================

        # from io import BytesIO
        # from pathlib import Path

        # from flask import current_app

        # from reportlab.lib import colors
        # from reportlab.lib.enums import (TA_CENTER, TA_LEFT,TA_RIGHT,)
        # from reportlab.lib.pagesizes import A4
        # from reportlab.lib.styles import (ParagraphStyle,getSampleStyleSheet,)
        # from reportlab.lib.units import mm
        # from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,)

        # ==========================================================================================
        # DADOS
        # ==========================================================================================

        servidores = servidores or []

        hoje = datetime.now().date()

        processos_ativos = []
        processos_finalizados = []

        servidores_agrupados = defaultdict(list)

        # ==========================================================================================
        # PROCESSAMENTO DOS SERVIDORES
        # ==========================================================================================

        for servidor in servidores:

            # ------------------------------------------------------------------
            # Órgão de origem
            # ------------------------------------------------------------------

            orgao = (servidor.get("orgao_origem") or "Não informado")

            servidores_agrupados[orgao].append(servidor)

            # ------------------------------------------------------------------
            # Datas
            # ------------------------------------------------------------------

            data_fim = servidor.get("data_fim_cessao")

            data_retorno = servidor.get("data_retorno")

            # ------------------------------------------------------------------
            # Converte data final
            # ------------------------------------------------------------------

            if data_fim:

                try:

                    data_fim = datetime.strptime(data_fim, "%d/%m/%Y",).date()

                except (ValueError, TypeError,):

                    data_fim = None

            # ------------------------------------------------------------------
            # Converte data de retorno
            # ------------------------------------------------------------------

            if data_retorno:

                try:

                    data_retorno = datetime.strptime(data_retorno, "%d/%m/%Y",).date()

                except (ValueError, TypeError,):

                    data_retorno = None

            # ------------------------------------------------------------------
            # Data de referência
            #
            # O retorno possui prioridade sobre a data de fim.
            # ------------------------------------------------------------------

            data_ref = (
                data_retorno
                if data_retorno
                else data_fim
            )

            # ------------------------------------------------------------------
            # Classificação
            # ------------------------------------------------------------------

            if not data_ref:

                processos_ativos.append(servidor)

            elif data_ref < hoje:

                processos_finalizados.append(servidor)

            else:

                processos_ativos.append(servidor)

        # ==========================================================================================
        # PDF
        # ==========================================================================================

        arquivo = BytesIO()

        documento = SimpleDocTemplate(
            arquivo,
            pagesize=A4,
            rightMargin=12 * mm,
            leftMargin=12 * mm,
            topMargin=10 * mm,
            bottomMargin=10 * mm,
            title="Relatório de Requisitantes",
            author="Sistema SGDP",
        )

        # ==========================================================================================
        # CORES
        # ==========================================================================================

        verde = colors.HexColor("#C46A00")

        verde_claro = colors.HexColor("#f1f8f2")

        cinza_fundo = colors.HexColor("#f6f8f7")
        cinza_borda = colors.HexColor("#e3e7e4")
        cinza_texto = colors.HexColor("#555555")
        cinza_escuro = colors.HexColor("#252525")
        vermelho = colors.HexColor("#b42318")
        branco = colors.white

        # ==========================================================================================
        # ESTILOS
        # ==========================================================================================

        estilos = getSampleStyleSheet()

        # ------------------------------------------------------------------
        # Título
        # ------------------------------------------------------------------

        estilo_titulo = ParagraphStyle(
            "TituloRelatorioRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            textColor=cinza_escuro,
            alignment=TA_LEFT,
        )

        # ------------------------------------------------------------------
        # Subtítulo
        # ------------------------------------------------------------------

        estilo_subtitulo = ParagraphStyle(
            "SubtituloRelatorioRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=cinza_texto,
        )

        # ------------------------------------------------------------------
        # Código do relatório
        # ------------------------------------------------------------------

        estilo_codigo = ParagraphStyle(
            "CodigoRelatorioRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7,
            leading=9,
            textColor=verde,
            alignment=TA_RIGHT,
        )

        # ------------------------------------------------------------------
        # Data
        # ------------------------------------------------------------------

        estilo_data = ParagraphStyle(
            "DataRelatorioRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=cinza_texto,
            alignment=TA_RIGHT,
        )

        # ------------------------------------------------------------------
        # Seção
        # ------------------------------------------------------------------

        estilo_secao = ParagraphStyle(
            "SecaoRelatorioRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=13,
            textColor=cinza_escuro,
        )

        # ------------------------------------------------------------------
        # Texto
        # ------------------------------------------------------------------

        estilo_texto = ParagraphStyle(
            "TextoRelatorioRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=cinza_escuro,
        )

        # ------------------------------------------------------------------
        # Texto centralizado
        # ------------------------------------------------------------------

        estilo_centro = ParagraphStyle(
            "TextoCentroRequisitantes",
            parent=estilo_texto,
            alignment=TA_CENTER,
        )

        # ------------------------------------------------------------------
        # Texto pequeno
        # ------------------------------------------------------------------

        estilo_pequeno = ParagraphStyle(
            "TextoPequenoRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=7,
            leading=9,
            textColor=cinza_texto,
        )

        # ------------------------------------------------------------------
        # Tabela
        # ------------------------------------------------------------------

        estilo_tabela = ParagraphStyle(
            "TextoTabelaRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9,
            textColor=cinza_escuro,
        )

        # ------------------------------------------------------------------
        # Cabeçalho da tabela
        # ------------------------------------------------------------------

        estilo_tabela_cabecalho = ParagraphStyle(
            "CabecalhoTabelaRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9,
            textColor=branco,
            alignment=TA_CENTER,
        )

        # ------------------------------------------------------------------
        # Grupo da tabela
        # ------------------------------------------------------------------

        estilo_grupo = ParagraphStyle(
            "GrupoTabelaRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=verde,
        )

        # ------------------------------------------------------------------
        # Número dos cards
        # ------------------------------------------------------------------

        estilo_numero = ParagraphStyle(
            "NumeroCardRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=18,
            textColor=cinza_escuro,
            alignment=TA_CENTER,
        )

        # ------------------------------------------------------------------
        # Número vermelho
        # ------------------------------------------------------------------

        estilo_numero_vermelho = ParagraphStyle(
            "NumeroCardVermelhoRequisitantes",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=18,
            textColor=vermelho,
            alignment=TA_CENTER,
        )

        elementos = []

        # ==========================================================================================
        # LOGO
        # ==========================================================================================

        caminhos_logo = [
            (Path(current_app.root_path)/ "static"/ "logos"/ "images.png"),
            (Path(current_app.root_path)/ "app"/ "static"/ "logos"/ "images.png"),
        ]

        caminho_logo = None

        for caminho in caminhos_logo:

            if caminho.exists():

                caminho_logo = caminho

                break

        if caminho_logo:

            logo = Image(
                str(caminho_logo),
                width=35 * mm,
                height=13 * mm,
                kind="proportional",
            )

        else:

            logo = Paragraph("<b>SGDP</b>", ParagraphStyle("LogoFallbackRequisitantes",
                    parent=estilo_titulo,
                    fontSize=16,
                    textColor=verde,
                ),
            )

        # ==========================================================================================
        # CABEÇALHO
        # ==========================================================================================

        cabecalho = Table(
            [
                [
                    logo,

                    [
                        Paragraph("RELATÓRIO DE REQUISITANTES", estilo_titulo,),
                        Paragraph("Sistema SGDP • Secretaria de Estado da Educação", estilo_subtitulo,),
                    ],

                    [
                        Paragraph("REF-SGDP-REQ-001", estilo_codigo,),
                        Spacer(
                            1,
                            2 * mm,
                        ),
                        Paragraph("<b>Data de emissão</b>", estilo_data,),
                        Paragraph(datetime.now().strftime("%d/%m/%Y"), estilo_data,),
                    ],
                ]
            ],
            colWidths=[
                40 * mm,
                100 * mm,
                44 * mm,
            ],
        )

        cabecalho.setStyle(
            TableStyle(
                [
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE",
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        0,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        0,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        0,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        0,
                    ),
                ]
            )
        )

        elementos.append(cabecalho)

        elementos.append(
            Spacer(
                1,
                3 * mm,
            )
        )

        # ==========================================================================================
        # LINHA VERDE
        # ==========================================================================================

        linha = Table(
            [[""]],
            colWidths=[
                184 * mm
            ],
            rowHeights=[
                1.2 * mm
            ],
        )

        linha.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, -1),
                        verde,
                    ),
                ]
            )
        )

        elementos.append(linha)

        elementos.append(
            Spacer(
                1,
                5 * mm,
            )
        )

        # ==========================================================================================
        # INFORMAÇÕES DO DOCUMENTO
        # ==========================================================================================

        informacoes = Table(
            [
                [
                    Paragraph("<b>Sistema</b><br/>SGDP", estilo_texto,),
                    Paragraph("<b>Módulo</b><br/>Requisitantes", estilo_texto,),
                    Paragraph("<b>Origem</b><br/>Externo", estilo_texto,),
                    Paragraph("<b>Emissão</b><br/>" + datetime.now().strftime("%d/%m/%Y"), estilo_texto,),
                ]
            ],
            colWidths=[
                46 * mm,
                46 * mm,
                46 * mm,
                46 * mm,
            ],
        )

        informacoes.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, -1),
                        cinza_fundo,
                    ),
                    (
                        "BOX",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "LINEBEFORE",
                        (0, 0),
                        (0, 0),
                        3,
                        verde,
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE",
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                ]
            )
        )

        elementos.append(informacoes)

        elementos.append(
            Spacer(
                1,
                5 * mm,
            )
        )

        # ==========================================================================================
        # CARDS
        # ==========================================================================================

        cards = Table(
            [
                [
                    Paragraph(
                        f"<b>Servidores</b><br/><br/>"
                        f"<font size='16'><b>"
                        f"{len(servidores)}"
                        f"</b></font>",
                        estilo_texto,
                    ),

                    Paragraph(
                        f"<b>Processos Ativos</b><br/><br/>"
                        f"<font size='16'><b>"
                        f"{len(processos_ativos)}"
                        f"</b></font>",
                        estilo_texto,
                    ),

                    Paragraph(
                        f"<b>Processos Finalizados</b><br/><br/>"
                        f"<font color='#b42318' size='16'>"
                        f"<b>{len(processos_finalizados)}</b>"
                        f"</font>",
                        estilo_texto,
                    ),

                    Paragraph(
                        "<b>Órgão de Origem</b><br/><br/>"
                        "<font size='11'>EXTERNO</font>",
                        estilo_texto,
                    ),
                ]
            ],
            colWidths=[
                46 * mm,
                46 * mm,
                46 * mm,
                46 * mm,
            ],
        )

        cards.setStyle(
            TableStyle(
                [
                    (
                        "BOX",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "INNERGRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE",
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                ]
            )
        )

        elementos.append(cards)

        elementos.append(
            Spacer(
                1,
                5 * mm,
            )
        )

        # ==========================================================================================
        # RESUMO EXECUTIVO
        # ==========================================================================================

        resumo = Table(
            [
                [
                    Paragraph(
                        "<b>Resumo executivo</b><br/>"
                        "Consolidação dos dados de servidores "
                        "requisitados de origem externa "
                        "no Sistema SGDP.",
                        estilo_texto,
                    )
                ]
            ],
            colWidths=[
                184 * mm
            ],
        )

        resumo.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, -1),
                        verde_claro,
                    ),
                    (
                        "LINEBEFORE",
                        (0, 0),
                        (0, 0),
                        3,
                        verde,
                    ),
                    (
                        "BOX",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        10,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        10,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                ]
            )
        )

        elementos.append(resumo)

        elementos.append(
            Spacer(
                1,
                6 * mm,
            )
        )

        # ==========================================================================================
        # VISÃO GERAL
        # ==========================================================================================

        elementos.append(Paragraph("Visão Geral", estilo_secao,))

        visao_geral = Table(
            [
                [
                    Paragraph("<b>Origem</b><br/>Externo", estilo_texto,),
                    Paragraph("<b>Tipo de pagamento</b><br/>" "Requisitante",estilo_texto,),
                ]
            ],
            colWidths=[
                92 * mm,
                92 * mm,
            ],
        )

        visao_geral.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, -1),
                        cinza_fundo,
                    ),
                    (
                        "BOX",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "INNERGRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        cinza_borda,
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE",
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        8,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                ]
            )
        )

        elementos.append(visao_geral)

        elementos.append(
            Spacer(
                1,
                6 * mm,
            )
        )

        # ==========================================================================================
        # TABELA
        # ==========================================================================================

        elementos.append(Paragraph("Requisitantes Encontrados", estilo_secao,))
        elementos.append(Paragraph("Relação de servidores e períodos de requisição.", estilo_subtitulo,))

        elementos.append(
            Spacer(
                1,
                3 * mm,
            )
        )

        dados_tabela = [
            [
                Paragraph("Processo",estilo_tabela_cabecalho,),
                Paragraph("Servidor",estilo_tabela_cabecalho,),
                Paragraph("Início",estilo_tabela_cabecalho,),
                Paragraph("Fim",estilo_tabela_cabecalho,),
                Paragraph("Retorno",estilo_tabela_cabecalho,),
            ]
        ]

        linhas_grupo = []

        # ==========================================================================================
        # GRUPOS POR ÓRGÃO
        # ==========================================================================================

        for orgao, lista_servidores in servidores_agrupados.items():

            linhas_grupo.append(
                len(dados_tabela)
            )

            dados_tabela.append(
                [
                    Paragraph(f"<b>Órgão de Origem: {orgao}</b>", estilo_grupo,),
                    "",
                    "",
                    "",
                    "",
                ]
            )

            for servidor in lista_servidores:

                processo = (servidor.get("processo_cessao")or "—")
                nome = (servidor.get("nome") or "—")
                data_inicio = (servidor.get("data_inicio_cessao") or "—")
                data_fim = (servidor.get("data_fim_cessao")or "—")
                data_retorno = (servidor.get("data_retorno") or "—")
                dados_tabela.append(
                    [
                        Paragraph(str(processo), estilo_tabela,),
                        Paragraph(str(nome), estilo_tabela,),
                        Paragraph(str(data_inicio), estilo_centro,),
                        Paragraph(str(data_fim), estilo_centro,),
                        Paragraph(str(data_retorno), estilo_centro,),
                    ]
                )

        # ==========================================================================================
        # SEM REGISTROS
        # ==========================================================================================

        if len(dados_tabela) == 1:

            dados_tabela.append(
                [
                    Paragraph("Nenhum registro encontrado.", estilo_tabela,),
                    "",
                    "",
                    "",
                    "",
                ]
            )

        # ==========================================================================================
        # TABELA
        # ==========================================================================================

        tabela = Table(
            dados_tabela,
            colWidths=[
                40 * mm,
                57 * mm,
                29 * mm,
                29 * mm,
                29 * mm,
            ],
            repeatRows=1,
        )

        estilos_tabela = [
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                verde,
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                branco,
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.5,
                cinza_borda,
            ),
            (
                "INNERGRID",
                (0, 0),
                (-1, -1),
                0.35,
                cinza_borda,
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE",
            ),
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                5,
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                5,
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                5,
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                5,
            ),
        ]

        # ==========================================================================================
        # FORMATAÇÃO DOS GRUPOS
        # ==========================================================================================

        for linha in linhas_grupo:

            estilos_tabela.extend(
                [
                    (
                        "SPAN",
                        (0, linha),
                        (-1, linha),
                    ),
                    (
                        "BACKGROUND",
                        (0, linha),
                        (-1, linha),
                        verde_claro,
                    ),
                ]
            )

        tabela.setStyle(TableStyle(estilos_tabela))
        elementos.append(tabela)
        elementos.append(
            Spacer(
                1,
                8 * mm,
            )
        )

        # ==========================================================================================
        # RODAPÉ
        # ==========================================================================================

        def desenhar_rodape(canvas, doc,):

            canvas.saveState()

            # --------------------------------------------------------------
            # Linha
            # --------------------------------------------------------------

            canvas.setStrokeColor(verde)
            canvas.setLineWidth(0.8)

            canvas.line(
                12 * mm,
                10 * mm,
                A4[0] - 12 * mm,
                10 * mm,
            )

            # --------------------------------------------------------------
            # Texto
            # --------------------------------------------------------------

            canvas.setFont("Helvetica", 7,)
            canvas.setFillColor(cinza_texto)
            canvas.drawString(
                12 * mm,
                6 * mm,
                "Relatório gerado automaticamente pelo "
                "Sistema SGDP • Secretaria de Estado da Educação",
            )

            # --------------------------------------------------------------
            # Página
            # --------------------------------------------------------------

            canvas.drawRightString(
                A4[0] - 12 * mm,
                6 * mm,
                f"Página {doc.page}",
            )

            canvas.restoreState()

        # ==========================================================================================
        # GERA O PDF
        # ==========================================================================================

        documento.build(elementos,
            onFirstPage=desenhar_rodape,
            onLaterPages=desenhar_rodape,
        )

        arquivo.seek(0)

        return {
            "sucesso": True,
            "pdf": arquivo.getvalue(),
        }

    except Exception as e:

        logging.exception("Erro ao gerar PDF de requisitantes")

        return {
            "sucesso": False,
            "erro": str(e),
        }
        
  
def servidores_disposicao_prazo_service(status=None, pesquisa=None, cessionario=None, onus=None, ano=None, inicio=None, comparar=None):

    try:

        params = {}
        
        if status:
            params["status"] = status
            
        if pesquisa:
            params["pesquisa"] = pesquisa
            
        if cessionario:
            params["cessionario"] = cessionario

        if ano:
            params["ano"] = ano

        if inicio:
            params["inicio"] = inicio

        # Anos do gráfico ("2025,2024"). Vazio = sem comparação,
        # por isso só fica de fora quando não foi informado
        if comparar is not None:
            params["comparar"] = comparar

        response = requests_session.get(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/servidores_com_prazo_route',
            params=params,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        if not response.ok:
            return {
                "sucesso": False,
                "erro": response.text
            }

        dados = response.json()

        # A API não devolve o ônus: busca na DadosCessao pelo id da
        # cessão e, se pedido, deixa só as cessões daquele ônus.
        if isinstance(dados, dict) and dados.get("servidores"):
            dados["servidores"] = adicionar_onus_servidores(
                dados["servidores"],
                onus
            )

        return dados

    except Exception as e:
        return {
            "sucesso": False,
            "erro": str(e)
        }


def chave_onus(valor) -> str:
    """
    Chave do ônus para comparar, sem acento e em maiúsculas
    ("Com Ônus Seduc" -> "COM ONUS SEDUC").
    """

    texto = unicodedata.normalize("NFD", str(valor or ""))
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")

    return " ".join(texto.upper().split())


def adicionar_onus_servidores(servidores, onus=None) -> list:
    """
    Coloca o ônus de cada cessão (campo "onus") na lista de servidores
    da API e, se `onus` vier preenchido, devolve só as cessões dele.

    Args:
        servidores: lista da API (cada item tem "processo_id").
        onus: ônus para filtrar (RESSARCIMENTO, COM ÔNUS SEDUC...).

    Returns:
        list: servidores com o campo "onus".
    """

    onus_cessoes = buscar_onus_cessoes(
        servidor.get("processo_id") for servidor in servidores
    )

    for servidor in servidores:
        servidor["onus"] = onus_cessoes.get(servidor.get("processo_id")) or ""

    if onus:
        filtro = chave_onus(onus)
        servidores = [
            servidor for servidor in servidores
            if chave_onus(servidor["onus"]) == filtro
        ]

    return servidores


def buscar_onus_cessoes(ids_cessao) -> dict:
    """
    Busca o ônus (Ressarcimento, Requisitante ou Com ônus SEDUC)
    das cessões (somente leitura).

    Args:
        ids_cessao: ids da DadosCessao.

    Returns:
        dict: {id da cessão: ônus}.
    """

    ids = list({int(id_cessao) for id_cessao in ids_cessao if id_cessao})
    onus = {}

    # Em partes, porque o SQL Server limita a quantidade de parâmetros.
    for inicio in range(0, len(ids), 1000):
        consulta = (
            db.select(DadosCessao.id, DadosCessao.onus)
            .where(DadosCessao.id.in_(ids[inicio:inicio + 1000]))
        )

        for id_cessao, valor in db.session.execute(consulta):
            onus[id_cessao] = (valor or "").strip().upper()

    return onus


def exportar_servidores_excel_service(
    status=None,
    pesquisa=None,
    cessionario=None,
    onus=None,
    ano=None,
    inicio=None
):
    try:

        params = {}

        if status:
            params["status"] = status

        if pesquisa:
            params["pesquisa"] = pesquisa

        if cessionario:
            params["cessionario"] = cessionario

        if ano:
            params["ano"] = ano

        if inicio:
            params["inicio"] = inicio

        response = requests_session.get(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/servidores_com_prazo_route',
            params=params,
            headers={"Content-Type": "application/json"},
            timeout=30
        )

        if not response.ok:
            return jsonify({
                "sucesso": False,
                "erro": response.text
            }), response.status_code

        dados = response.json()

        # A API do dashboard devolve {"sucesso": True, "servidores": [...]};
        # em erro, {"sucesso": False, "erro": ...}.
        if dados.get("sucesso") is False or "servidores" not in dados:
            return jsonify({
                "sucesso": False,
                "erro": dados.get(
                    "erro",
                    "Erro ao consultar servidores"
                )
            }), 500

        # A API não devolve o ônus: busca na DadosCessao pelo id da
        # cessão e aplica o mesmo filtro de ônus da tela
        servidores = adicionar_onus_servidores(
            dados.get("servidores", []),
            onus
        )

        if not servidores:
            return jsonify({
                "sucesso": False,
                "erro": "Nenhum servidor encontrado."
            }), 404

        # Mesmas informações da tabela do dashboard
        linhas = []

        for servidor in servidores:
            linhas.append({
                "Nome": servidor.get("nome") or "-",
                "CPF": servidor.get("cpf") or "-",
                "Vínculo": servidor.get("vinculo") or "-",
                "Cargo": servidor.get("cargo") or "-",
                "Origem": servidor.get("origem") or "-",
                "Cessionário": servidor.get("cessionario") or "-",
                "Ônus": servidor.get("onus") or "-",
                "Data início": servidor.get("data_inicio_cessao") or "-",
                "Ano de início": servidor.get("ano_inicio") or "-",
                "Data fim": servidor.get("data_fim_cessao") or "-",
                "Data retorno": servidor.get("data_retorno") or "-",
                "Status": servidor.get("status") or "-",
            })

        df = pd.DataFrame(linhas)

        arquivo = io.BytesIO()

        with pd.ExcelWriter(arquivo, engine="openpyxl") as writer:

            df.to_excel(
                writer,
                index=False,
                sheet_name="Servidores"
            )

            # Largura das colunas para leitura
            planilha = writer.sheets["Servidores"]
            for coluna in planilha.columns:
                maior = max(len(str(celula.value or "")) for celula in coluna)
                planilha.column_dimensions[coluna[0].column_letter].width = min(maior + 2, 50)

        arquivo.seek(0)

        return send_file(
            arquivo,
            as_attachment=True,
            download_name="servidores.xlsx",
            mimetype=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )
        )

    except Exception as e:

        return jsonify({
            "sucesso": False,
            "erro": str(e)
        }), 500
        
        
def buscar_servidores_ressarcidos_service(ano, situacao, pesquisa, tipo_cessao=None):
    try:
        response = requests_session.get(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/buscar_servidores_ressarcidos',
            params={
                "ano": ano,
                "situacao": situacao,
                "pesquisa": pesquisa,
                "tipo_cessao": tipo_cessao
            },
            headers={"Content-Type": "application/json"},
        )

        response.raise_for_status()

        return response.json()

    except Exception as e:
        return {
            "sucesso": False,
            "mensagem": str(e)
        }
    
    
def exportar_servidores_ressarcidos_excel_service(ano, situacao, pesquisa, tipo_cessao=None):
    """
    Gera o Excel do Acompanhamento de Ressarcimentos com os MESMOS
    filtros da tela (ano, situação, tipo de cessão e pesquisa).

    Usa a mesma consulta da tabela (buscar_servidores_ressarcidos),
    então o arquivo traz exatamente o que a tela mostra.
    """
    try:
        retorno = buscar_servidores_ressarcidos_service(
            ano=ano,
            situacao=situacao,
            pesquisa=pesquisa,
            tipo_cessao=tipo_cessao
        )

        if not isinstance(retorno, dict) or retorno.get("sucesso") is False:
            return jsonify({
                "sucesso": False,
                "erro": (retorno or {}).get("mensagem", "Erro ao consultar servidores.")
            }), 500

        servidores = retorno.get("servidores") or []

        if not servidores:
            return jsonify({
                "sucesso": False,
                "erro": "Nenhum servidor encontrado com os filtros informados."
            }), 404

        nomes_meses = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
                       "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

        linhas = []

        for servidor in servidores:

            meses = servidor.get("meses") or {}
            aplicaveis = set(int(m) for m in (servidor.get("meses_aplicaveis") or []))

            linha = {
                "Nome": servidor.get("nome") or "-",
                "CPF": servidor.get("cpf") or "-",
                "Vínculo": servidor.get("vinculo") or "-",
                "Tipo de cessão": servidor.get("tipo_cessao") or "-",
                "Situação": (
                    "COMPLETO" if servidor.get("situacao") == "RESSARCIDO"
                    else "PENDENTE"
                ),
                "Cobertura": (servidor.get("cobertura") or {}).get("descricao", "-"),
                "Meses pendentes": servidor.get("meses_pendentes_descricao") or "-",
                "Férias restantes": (servidor.get("ferias") or {}).get("descricao", "-"),
            }

            # Status de cada mês: só os meses em que a cessão estava
            # ativa; os demais ficam "-" (fora do período)
            for numero, nome in enumerate(nomes_meses, start=1):
                status = meses.get(str(numero), meses.get(numero))
                linha[nome] = (status or "PENDENTE") if numero in aplicaveis else "-"

            linhas.append(linha)

        df = pd.DataFrame(linhas)

        arquivo = io.BytesIO()

        with pd.ExcelWriter(arquivo, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Acompanhamento")

            # Largura das colunas para leitura
            planilha = writer.sheets["Acompanhamento"]
            for coluna in planilha.columns:
                maior = max(len(str(celula.value or "")) for celula in coluna)
                planilha.column_dimensions[coluna[0].column_letter].width = min(maior + 2, 50)

        arquivo.seek(0)

        sufixo_ano = ano if ano else "todos"

        return send_file(
            arquivo,
            as_attachment=True,
            download_name=f"acompanhamento_ressarcimentos_{sufixo_ano}.xlsx",
            mimetype=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )
        )

    except Exception as e:
        return jsonify({
            "sucesso": False,
            "erro": str(e)
        }), 500


def planilha_ressarcimentos_service(filtros):

    resposta = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/planilha_ressarcimentos_route_api',
        params=filtros
    )

    if resposta.status_code != 200:
        return {
            "sucesso": False,
            "erro": "Erro ao consultar API."
        }

    dados = resposta.json()

    return gerar_pdf_planilha_ressarcimentos_service(dados)



def gerar_pdf_planilha_ressarcimentos_service(dados):

    try:

        # =========================
        # Logo
        # =========================

        caminho_logo = (Path(current_app.root_path)/ "app"/ "static"/ "logos"/ "images.png")


        # print("CAMINHO LOGO:", caminho_logo)
        # print("LOGO EXISTE:", caminho_logo.exists())

        logo_base64 = ""

        if caminho_logo.exists():

            logo_base64 = base64.b64encode(caminho_logo.read_bytes()).decode("utf-8")


        # =========================
        # HTML
        # =========================

        html = render_template(

            "sistema_de_ressarcimentos/"
            "relatorios/"
            "planilha_ressarcimentos/"
            "planilha_ressarcimentos.html",


            servidores=dados.get("servidores", []),

            totais=dados.get("totais",{}),

            ano=datetime.now().year,

            data_geracao=datetime.now().strftime("%d/%m/%Y"),
            current_date=datetime.now().strftime("%d/%m/%Y"),
            current_time=datetime.now().strftime("%H:%M:%S"),


            logo_principal=logo_base64

        )


        # =========================
        # PDF
        # =========================

        with sync_playwright() as p:


            browser = p.chromium.launch(headless=True)
            page = browser.new_page()


            page.set_content(html, wait_until="domcontentloaded", timeout=60000)


            page.wait_for_timeout(1000)


            pdf = page.pdf(
                format="A4",
                landscape=True,
                print_background=True,
                scale=1.10
            )

            browser.close()

        return {
            "sucesso": True,
            "pdf": pdf
        }


    except Exception as e:


        logging.exception("Erro ao gerar PDF da planilha de ressarcimentos")

        return {
            "sucesso": False,
            "erro": str(e)
        }
        


# =================================================================================================================================================================
# PLANILHA ANUAL DE RESSARCIMENTOS
# =================================================================================================================================================================

def buscar_planilha_anual_service(ano, mes=None, tipo_cessao=None, servidores=None) -> dict:
    """
    Busca na API a Planilha Anual de Ressarcimentos: o valor TOTAL de
    cada mês por servidor, agrupado por órgão e processo de
    ressarcimento, com o total do servidor no ano, o total de cada
    órgão e o total geral de cada mês.

    Args:
        ano (str): ano da referência.
        mes (str): mês da referência (vazio = o ano todo).
        tipo_cessao (str): Entrada ou Saída (vazio = as duas).
        servidores (str): CPFs separados por vírgula (vazio = todos).

    Returns:
        dict: sucesso, meses, servidores (para a seleção), grupos,
        totais e anos_disponiveis. Em erro, sucesso False e o erro.
    """

    try:
        response = requests_session.get(
            f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/planilha_anual',
            params={
                "ano": ano,
                "mes": mes,
                "tipo_cessao": tipo_cessao,
                "servidores": servidores
            },
            headers={"Content-Type": "application/json"},
            timeout=30
        )

        # Filtro inválido volta 400, com a mensagem em "erro"
        if response.status_code not in (200, 400):
            return {
                "sucesso": False,
                "erro": f"Erro na API externa ({response.status_code})."
            }

        return response.json()

    except Exception as e:
        logging.exception("Erro ao buscar a planilha anual de ressarcimentos")

        return {
            "sucesso": False,
            "erro": str(e)
        }


def exportar_planilha_anual_excel_service(ano, mes=None, tipo_cessao=None, servidores=None):
    """
    Gera o Excel da planilha anual com os MESMOS filtros da tela
    (ano, mês, tipo de cessão e servidores escolhidos). Os valores
    vêm da mesma rota da API usada pela tela.

    Segue o formato da planilha que era feita à mão: cabeçalho com o
    mês de ressarcimento e o mês de inclusão na folha, servidores
    agrupados por órgão, total de cada órgão e, no final, o total
    geral de cada mês.

    Args:
        ano (str): ano da referência.
        mes (str): mês da referência (vazio = o ano todo).
        tipo_cessao (str): Entrada ou Saída (vazio = as duas).
        servidores (str): CPFs separados por vírgula (vazio = todos).
    """

    try:
        planilha = buscar_planilha_anual_service(ano, mes, tipo_cessao, servidores)

        if planilha.get("sucesso") is False:
            return jsonify({
                "sucesso": False,
                "erro": planilha.get("erro") or "Não foi possível consultar a planilha."
            }), 400

        if not planilha.get("grupos"):
            return jsonify({
                "sucesso": False,
                "erro": "Nenhum ressarcimento encontrado com os filtros informados."
            }), 404

        # Filtros já conferidos pela API
        ano = planilha.get("ano")
        mes = planilha.get("mes")
        tipo_cessao = planilha.get("tipo_cessao")

        meses = planilha["meses"]

        # Servidor, CPF, um mês por coluna e o total
        ultima_coluna = len(meses) + 3

        # Mesmas cores da planilha antiga
        fundo_cabecalho = PatternFill("solid", fgColor="E6A1DB")
        fundo_grupo = PatternFill("solid", fgColor="D9EAD3")
        fundo_valor = PatternFill("solid", fgColor="FFF2CC")

        lado = Side(style="thin", color="000000")
        borda = Border(left=lado, right=lado, top=lado, bottom=lado)

        negrito = Font(bold=True)
        centro = Alignment(horizontal="center", vertical="center", wrap_text=True)
        formato_moeda = '"R$" #,##0.00'

        arquivo_excel = Workbook()
        aba = arquivo_excel.active
        # "Ressarcimentos Saída 2026", "Ressarcimentos Entrada 2026" ou "Ressarcimentos 2026"
        aba.title = f"Ressarcimentos {tipo_cessao} {ano}" if tipo_cessao else f"Ressarcimentos {ano}"

        def formatar_linha(numero_linha, fundo, deixar_negrito=False):
            """Pinta a linha inteira, com borda e valores em reais."""

            for coluna in range(1, ultima_coluna + 1):
                celula = aba.cell(row=numero_linha, column=coluna)
                celula.fill = fundo
                celula.border = borda
                celula.alignment = centro

                if deixar_negrito:
                    celula.font = negrito

                if coluna > 2:
                    celula.number_format = formato_moeda

        # ------------------------------------------------------
        # CABEÇALHO
        # ------------------------------------------------------
        aba.cell(row=1, column=1, value="MÊS DE RESSARCIMENTO")
        aba.cell(row=2, column=1, value="MÊS DE INCLUSÃO NA FOLHA")
        aba.cell(row=1, column=2, value="CPF")
        aba.cell(row=1, column=ultima_coluna, value="TOTAL")

        for coluna, mes_planilha in enumerate(meses, start=3):
            aba.cell(row=1, column=coluna, value=mes_planilha["nome"])
            aba.cell(row=2, column=coluna, value=mes_planilha["folha"])

        formatar_linha(1, fundo_cabecalho, deixar_negrito=True)
        formatar_linha(2, fundo_cabecalho, deixar_negrito=True)

        aba.merge_cells(start_row=1, start_column=2, end_row=2, end_column=2)
        aba.merge_cells(start_row=1, start_column=ultima_coluna, end_row=2, end_column=ultima_coluna)

        # ------------------------------------------------------
        # ÓRGÃOS E SERVIDORES
        # ------------------------------------------------------
        # Uma linha em branco depois do cabeçalho
        numero_linha = 4

        for grupo in planilha["grupos"]:

            # Órgão - processo de ressarcimento
            aba.cell(row=numero_linha, column=1, value=grupo["titulo"])
            formatar_linha(numero_linha, fundo_grupo, deixar_negrito=True)
            numero_linha += 1

            for servidor in grupo["servidores"]:

                aba.cell(row=numero_linha, column=1, value=servidor["nome"])
                aba.cell(row=numero_linha, column=2, value=servidor["cpf_formatado"])
                formatar_linha(numero_linha, fundo_grupo)

                aba.cell(row=numero_linha, column=1).font = negrito
                aba.cell(row=numero_linha, column=2).font = negrito

                for coluna, mes_planilha in enumerate(meses, start=3):
                    valor = servidor["meses"].get(str(mes_planilha["numero"]))

                    # Só os meses com valor ficam amarelos
                    if valor is not None:
                        celula = aba.cell(row=numero_linha, column=coluna, value=valor)
                        celula.fill = fundo_valor

                aba.cell(row=numero_linha, column=ultima_coluna, value=servidor["total"])
                numero_linha += 1

            # Total do órgão
            aba.cell(row=numero_linha, column=1, value="TOTAL")

            # Mês sem nenhum valor fica em branco
            for coluna, mes_planilha in enumerate(meses, start=3):
                aba.cell(row=numero_linha, column=coluna, value=grupo["totais"].get(str(mes_planilha["numero"])))

            aba.cell(row=numero_linha, column=ultima_coluna, value=grupo["total"])
            formatar_linha(numero_linha, fundo_grupo, deixar_negrito=True)

            # Uma linha em branco entre os órgãos
            numero_linha += 2

        # ------------------------------------------------------
        # TOTAL GERAL DE CADA MÊS
        # ------------------------------------------------------
        aba.cell(row=numero_linha, column=1, value="TOTAL GERAL")

        for coluna, mes_planilha in enumerate(meses, start=3):
            aba.cell(row=numero_linha, column=coluna, value=planilha["totais_mes"].get(str(mes_planilha["numero"])))

        aba.cell(row=numero_linha, column=ultima_coluna, value=planilha["total_geral"])
        formatar_linha(numero_linha, fundo_cabecalho, deixar_negrito=True)

        # ------------------------------------------------------
        # LARGURA, CONGELAR CABEÇALHO E IMPRESSÃO
        # ------------------------------------------------------
        aba.column_dimensions["A"].width = 40
        aba.column_dimensions["B"].width = 17

        for coluna in range(3, ultima_coluna + 1):
            aba.column_dimensions[aba.cell(row=1, column=coluna).column_letter].width = 17

        aba.row_dimensions[1].height = 30
        aba.row_dimensions[2].height = 30
        aba.freeze_panes = "C3"

        aba.page_setup.orientation = "landscape"
        aba.page_setup.fitToWidth = 1
        aba.page_setup.fitToHeight = 0
        aba.sheet_properties.pageSetUpPr.fitToPage = True

        arquivo = io.BytesIO()
        arquivo_excel.save(arquivo)
        arquivo.seek(0)

        nome_arquivo = "planilha_ressarcimentos"

        # Sem acento no nome do arquivo
        if tipo_cessao == "Saída":
            nome_arquivo += "_saida"
        elif tipo_cessao == "Entrada":
            nome_arquivo += "_entrada"

        nome_arquivo += f"_{ano}"

        if mes:
            nome_arquivo += f"_{mes:02d}"

        return send_file(
            arquivo,
            as_attachment=True,
            download_name=f"{nome_arquivo}.xlsx",
            mimetype=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )
        )

    except Exception as e:
        logging.exception("Erro ao exportar a planilha anual de ressarcimentos")

        return jsonify({
            "sucesso": False,
            "erro": str(e)
        }), 500


def salvar_vinculo_service(vinculos):
    """
    Envia os vínculos informados no front-end para a API.
    """
    try:
        response = requests_session.post(
            (
                f'{os.getenv("API_BASE_URL")}'
                '/api/sistema_de_ressarcimentos/salvar_vinculo_route'
            ),
            headers={"Content-Type": "application/json"},
            json={"vinculos": vinculos},
            timeout=30
        )

        try:
            dados = response.json()
        except ValueError:
            dados = {}

        if not response.ok:
            return {
                "success": False,
                "message": dados.get(
                    "message",
                    "Não foi possível salvar os vínculos."
                ),
                "status_code": response.status_code
            }, response.status_code

        if not dados.get("success", False):
            return {
                "success": False,
                "message": dados.get(
                    "message",
                    "A API não conseguiu salvar os vínculos."
                )
            }, 400

        return {
            "success": True,
            "message": dados.get(
                "message",
                "Vínculo(s) salvo(s) com sucesso."
            )
        }

    except Exception as e:
        print(f"Erro ao enviar vínculos para a API: {e}")

        return {
            "success": False,
            "message": "Erro de comunicação ao salvar os vínculos."
        }, 500
      
# def salvar_vinculo_service(vinculos):
    
#     try:
        
#         response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_ressarcimentos/salvar_vinculo_route',
#                                          headers= {"Content-Type": "application/json"},
#                                          json= {"vinculos": vinculos},
#                                          timeout = 30)
        
        
#         #Tratar erro http
#         if not response.ok:
#             return {
#                 "sucesso": False,
#                 "status_code": response.status_code,
#                 "erro": response.text
#             }
        
#         return{
#             "sucesso": True,
#             "dados": response.json()
#         }
                
#     except Exception as e:
#         return{
#             "sucesso": False,
#             "erro": str(e)
#         }
