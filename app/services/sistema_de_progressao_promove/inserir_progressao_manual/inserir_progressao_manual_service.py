import os
import logging
import datetime

from ....config.requests import requests_session
from ..calcular_progressao.calcular_progressao_page import read_servidor_nivel_salarial

        # form_chefia = Chefia()
        # form_servidor = Servidor()
        # form_quantia_acelerador = Quantia_acelerador()
        # form_inserir_manual_titulacoes = Lista_titulacoes()
        # form_inserir_manual_mensais_geral = Mensais_geral()
        # form_inserir_manual_atuacoes_unicas = Atuacoes_unicas()
        # form_inserir_manual_aperfeicoamentos = Lista_aperfeicoamentos()
        # form_efetivo_exercicio = Efetivo_exercicio()

        # ==== PROGRESSOES ==== #

        # ---- dados_pessoais ---- #
        # dados_servidor = form_servidor.data
        # dados_chefia = form_chefia.data
        # dados_servidor.pop("csrf_token", None)
        # dados_servidor["aposentadoria_especial"] = "Possui direito" if dados_servidor["aposentadoria_especial"] else "Não possui direito"
        # dados_chefia.pop("csrf_token", None)
        # dados_pessoais = {"servidor": dados_servidor, "chefia": dados_chefia}


def salvar_progressao_realizada_manual(form_chefia, form_servidor, form_quantia_acelerador, form_inserir_manual_titulacoes, form_inserir_manual_mensais_geral, form_inserir_manual_atuacoes_unicas, form_inserir_manual_aperfeicoamentos, form_efetivo_exercicio):
    try:
        datetime_now = datetime.datetime.now()
        vinculo = int(form_servidor.data["vinculo_servidor"])

        processo_payload = estruturar_payload_processo(datetime=datetime_now, efetivo_exercicio_form_data=form_efetivo_exercicio.data, vinculo=vinculo)
        progressao_payload = estruturar_payload_progressoes()

    except Exception as e:
        logging.error("Service error: salvar_progressao_realizada_manual. Erro: %s", e)
        return {"status": "error", "message": "Não foi possível registrar a progressão requisitada no banco de dados.", "data": "error"}
    else:
        return {"status": "success", "message": "Progressão registrada com sucesso no banco de dados!", "data": "success"}


def estruturar_payload_processo(datetime: datetime.datetime, efetivo_exercicio_form_data: dict, vinculo: int) -> dict:
    try:
        processo = int(efetivo_exercicio_form_data["processo"])
        vinculo = int(vinculo)

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/read_vinculo_id",
                                json={
                                    "vinculo": vinculo
                                },
                                timeout=300
                            )
        response = response.json()

        if response.get("status") != "success":
            raise ConnectionError("Não foi possível consultar o id do vínculo solicitado.")

        vinculo_id = response.get("data")

        processo_payload = {
            "processo": processo,
            "vinculo_id": vinculo_id,
            "atualizado_em": datetime,
            "criado_em": datetime
        }

    except Exception as e:
        logging.error("Service error: estruturar_dados_insercao_processo_db. Erro: %s", e)
        raise
    else:
        return processo_payload


def estruturar_payload_progressoes(processo_id: int, vinculo: int) -> dict:
    try:
        processo_id = ""
        nivel_atual = read_servidor_nivel_salarial(vinculo=vinculo)

        payload_progressoes = ""

    except Exception as e:
        logging.error("Service error: estruturar_payload_progressao. Erro: %s", e)
        raise
    else:
        return payload_progressoes
