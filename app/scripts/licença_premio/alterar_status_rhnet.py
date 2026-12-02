import os
import sys
import re
from datetime import datetime

import pandas as pd
from sqlalchemy import select, distinct, func, update

# Adiciona o path para importar módulos locais
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

from app.config.config import create_context
from copy import deepcopy
from app.config.db import db
from app.config.requests import requests_session
from app.utils.sei_API_utils import requisicao_consultar_bloco, requisicao_consultar_documento, requisicao_retirar_documento_bloco, requisicao_enviar_processo

# Imports dos modelos
from app.models.base.ProcessosSEI import ProcessosSEI
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
from app.models.sistema_de_licenca_premio.RankingLp import RankingLP
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor


BLOCO_7 = 1954806
BLOCO_5 = 1954785


BLOCO_6 = 1954786
BLOCO_8 = 1954788

def buscar_documentos_assinados(bloco):
    """
    Busca dentro do bloco todos os documentos que estão com as três assinaturas.
    """
    processos_assinados = []
    documentos_assinados = []
    registros = []  # Uma linha por documento que teve o status alterado, usada na planilha.

    consulta = requisicao_consultar_bloco("12479", bloco, "S")

    dados = consulta.json()
    for documento in dados["data"]["Protocolos"]:
        try:
            if not len(documento["Assinaturas"]) == 3:
                continue
            
            documento_sei = documento["ProtocoloFormatado"]

            dados_documento = requisicao_consultar_documento("12479", documento_sei)
            dados_processo = dados_documento.json()
            processo = dados_processo["data"]["ProcedimentoFormatado"]

            # Altera o status no banco para ser incluidos no RHNET
            processos_lp = ProcessoLP.query.filter(ProcessoLP.processo == processo
                                                  ,ProcessoLP.invalidado == 0
                                                  ).all()

            if not processos_lp:
                print("Não existe esse processo no sistema")
                continue

            if not len(documento["Assinaturas"]) == 3:
                print(f"Processo {processo} não contém todas as assinaturas!")
                continue
            
            for processo_lp in processos_lp:

                eventos_json = deepcopy(processo_lp.eventos_json)
                if not eventos_json.get("evento_despacho_concessorio") == documento_sei:
                    continue

                if not eventos_json.get("rhnet"):
                    eventos_json["rhnet"] = {
                        "lancado_em": None,
                        "resposta_lancamento": None,
                        "resultado": None,
                        "usuario": None,
                        "prints": []
                    }
                if not eventos_json.get("conclusivo"):
                    eventos_json["conclusivo"] = {
                        "gerado_em": None,
                        "evento": None,
                        "resposta_lancamento": None,
                        "resultado": None,
                        "usuario": None,
                        "link": None,
                        "bloco": None,
                        "assinatura": {}
                    }

                status_anterior = processo_lp.status_id

                processo_lp.status_id=9
                processo_lp.eventos_json=eventos_json
                db.session.commit()

                processos_assinados.append(processo)
                documentos_assinados.append(documento_sei)
                registros.append({
                    "processo_lp_id": processo_lp.id,
                    "processo": processo,
                    "documento_sei": documento_sei,
                    "assinaturas": len(documento["Assinaturas"]),
                    "status_anterior": status_anterior,
                    "status_novo": 9,
                    "status_alterado_em": datetime.now(),
                })
        except Exception as e:
            print(f"Erro ao analisar o processo: {processo} - {str(e)}")
            continue 

    return processos_assinados, documentos_assinados, registros


def retirar_documentos_bloco(bloco: str, documentos: list):
    """
    Percorre a lista de documentos e retira do bloco.
    Devolve, por documento, a mensagem da retirada.
    """
    resultados = {}

    for doc in documentos:
        try:
            retirada = requisicao_retirar_documento_bloco("12479", bloco, doc)
            dados_retirada = retirada.json()
            mensagem = dados_retirada.get("message")
        except Exception as e:
            mensagem = f"Erro ao retirar do bloco: {str(e)}"

        resultados[doc] = mensagem
        print(f"{mensagem} - {doc}")

    return resultados


def enviar_processos_gefop(processos: list):
    """
    Percorre a lista de processos e encaminha para a unidade GEFOP.
    Devolve, por processo, a mensagem do envio.
    """
    resultados = {}

    for processo in processos:
        if processo in resultados:
            continue

        try:
            envio = requisicao_enviar_processo("12479", processo, ["11159"], "N")
            dados_envio = envio.json()
            mensagem = dados_envio.get("message")
        except Exception as e:
            mensagem = f"Erro ao enviar para a GEFOP: {str(e)}"

        resultados[processo] = mensagem
        print(f"{mensagem} - {processo}")

    return resultados


def exportar_planilha(bloco, registros: list, resultados_retirada: dict, resultados_envio: dict):
    """
    Gera a planilha com os processos assinados, com status alterado, retirados do bloco
    e encaminhados para a GEFOP.
    O arquivo fica ao lado deste script.
    """
    if not registros:
        print("Nenhum processo para exportar.")
        return None

    for registro in registros:
        registro["bloco"] = bloco
        registro["retirada_do_bloco"] = resultados_retirada.get(registro["documento_sei"])
        registro["envio_gefop"] = resultados_envio.get(registro["processo"])

    colunas = [
        "processo_lp_id", "processo", "documento_sei", "bloco", "assinaturas",
        "status_anterior", "status_novo", "status_alterado_em", "retirada_do_bloco",
        "envio_gefop",
    ]
    df = pd.DataFrame(registros, columns=colunas)

    nome_arquivo = f"processos_rhnet_bloco_{bloco}_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), nome_arquivo)
    df.to_excel(caminho, index=False)

    print(f"Planilha gerada: {caminho} ({len(df)} processos)")
    return caminho


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        # O SEI recusa a API local. As chamadas deste script vão para a produção.
        os.environ["API_BASE_URL"] = "https://sgdp.educacao.go.gov.br"

        # Busca os processos e documentos assinados
        processos, documentos, registros = buscar_documentos_assinados(BLOCO_8)

        # Retira o documento do bloco
        resultados_retirada = retirar_documentos_bloco(BLOCO_8, documentos)

        # Encaminha o processo para a GEFOP
        resultados_envio = enviar_processos_gefop(processos)

        # Exporta a planilha com o que foi feito
        exportar_planilha(BLOCO_8, registros, resultados_retirada, resultados_envio)