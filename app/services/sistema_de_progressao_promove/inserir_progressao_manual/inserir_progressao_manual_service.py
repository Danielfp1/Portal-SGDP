import os
import copy
import time
import logging
import datetime

from flask import session

from ....config.requests import requests_session
from ..calcular_progressao.calcular_progressao_page import read_servidor_nivel_salarial, read_progressao_recente
from ..calcular_progressao.mapping_calculo_progressao import NIVEIS, ULTIMO_NIVEL_SALARIAL
from ..controle_progressao.controle_progressao_service import calcular_pontuacao_validados_service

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


def salvar_progressao_realizada_manual(form_chefia, form_servidor, form_inserir_manual_titulacoes, form_inserir_manual_mensais_geral, form_inserir_manual_atuacoes_unicas, form_inserir_manual_aperfeicoamentos, form_efetivo_exercicio, status="AGUARDANDO ANÁLISE - COMISSÃO", nivel_atual_solicitacao=None, manter_validacoes=False, dados_aceleradores=None, verificar_progressao_recente=True):
    """
    Grava no banco (via API) uma progressão preenchida na tela de inserção manual.

    Os parâmetros opcionais são usados pela importação a partir do SEI:
    - status: status inicial da solicitação;
    - nivel_atual_solicitacao: nível atual da solicitação; quando informado, é usado no lugar do nível salarial da API;
    - manter_validacoes: grava as validações (chefia/CSEF) como marcadas no formulário, em vez de sempre "True";
    - dados_aceleradores: {tipo do acelerador: {"evento_servidor", "evento_chefia", "evento_comissao", "assinatura_servidor", "assinatura_chefia", "assinatura_comissao"}};
    - verificar_progressao_recente: faz a verificação de progressão existente para o nível (a importação faz a própria verificação antes).
    """
    try:
        datetime_now = datetime.datetime.now()
        vinculo = int(form_servidor["vinculo_servidor"])
        processo = int(form_efetivo_exercicio.get("processo"))
        usuario_id = int(session.get("usuario").get("id"))

        response = verificar_processo_service(processo=processo)
        if not response:
            processo_payload = estruturar_payload_processo(datetime=datetime_now, efetivo_exercicio_form_data=form_efetivo_exercicio, vinculo=vinculo)
            response = inserir_processo_db_service(processo_payload=processo_payload)
        processo_id = int(response.get("id"))

        progressao_payload = estruturar_payload_progressoes(processo_id=processo_id, vinculo=vinculo, usuario_id=usuario_id, form_servidor=form_servidor, form_chefia=form_chefia, status=status, nivel_atual=nivel_atual_solicitacao)

        if verificar_progressao_recente:
            _niveis = [nivel for nivel in NIVEIS.keys()]
            nivel_atual = form_servidor["nivel_atual"]
            proximo_nivel = _niveis[_niveis.index(form_servidor["nivel_atual"]) + 1]
            response = read_progressao_recente(vinculo=vinculo, nivel_atual=nivel_atual, proximo_nivel=proximo_nivel, ultima_concluida=False)
            if response.get("status") != "success" or response.get("data"):
                raise ConnectionError("Não foi possível validar que não exista uma progressão para o nível requisitado ou uma progressão para o nível já existe.")

        tentativa = 0
        while tentativa < 5:
            try:
                response = inserir_progressoes_db_service(progressao_payload=progressao_payload)
            
            except Exception as e:
                logging.error(f"Não foi possível inserir os dados da progressão no banco de dados. Tentativa: {tentativa + 1}")
                tentativa = tentativa + 1
                if tentativa >= 5:
                    raise
                time.sleep(1)
            else:
                tentativa = 5
                progressao_id = response.get("id")

    except Exception as e:
        logging.error("Service error: salvar_progressao_realizada_manual - 01. Erro: %s", e)
        return {"status": "error", "message": "Não foi possível registrar a progressão requisitada no banco de dados.", "data": "error"}
    else:
        try:
            aceleradores_inclusao = []
            validacoes = ("validacao_csef", "validacao_chefia")
            # O motivo das validações usar "True" e "False", ao invés do correspondente json usando json.dumps,
            # é porque já estava sendo usado assim anteriormente, para não refatoras, continuou assim.
            # Alterar ou remover essas linhas fará os aceleradores falhar no recálculo, que verifica as validações.

            # ---- Aperfeiçoamento ---- #
            del form_inserir_manual_aperfeicoamentos["csrf_token"]
            entry_key = next(iter(form_inserir_manual_aperfeicoamentos))
            copy_aperfeicoamentos = copy.deepcopy(form_inserir_manual_aperfeicoamentos)
            for ui, entry in enumerate(copy_aperfeicoamentos["aperfeicoamentos"]):
                for k, v in entry.items():
                    if k == "csrf_token":
                        del form_inserir_manual_aperfeicoamentos[entry_key][ui][k]
                        continue
                    elif k == "id":
                        form_inserir_manual_aperfeicoamentos[entry_key][ui][k] = ui
                    elif k in validacoes:
                        form_inserir_manual_aperfeicoamentos[entry_key][ui][k] = ("True" if v in (True, "True") else "False") if manter_validacoes else "True"
                    elif v is None:
                        form_inserir_manual_aperfeicoamentos[entry_key][ui][k] = ""
                    elif isinstance(v, datetime.date) or isinstance(v, datetime.datetime):
                        form_inserir_manual_aperfeicoamentos[entry_key][ui][k] = str(v)
            aperfeicoamentos = {"aperfeicoamentos": {"pontuacao_total": 0, "aperfeicoamentos": form_inserir_manual_aperfeicoamentos["aperfeicoamentos"]}}
            aceleradores_inclusao.append({"Aperfeiçoamento": aperfeicoamentos})
            del form_inserir_manual_aperfeicoamentos
            del copy_aperfeicoamentos

            # ---- Titulação Acadêmica ---- #
            del form_inserir_manual_titulacoes["csrf_token"]
            entry_key = next(iter(form_inserir_manual_titulacoes))
            copy_titulacoes = copy.deepcopy(form_inserir_manual_titulacoes)
            for ui, entry in enumerate(copy_titulacoes["titulacoes"]):
                for k, v in entry.items():
                    if k == "csrf_token":
                        del form_inserir_manual_titulacoes[entry_key][ui][k]
                        continue
                    elif k == "id":
                        form_inserir_manual_titulacoes[entry_key][ui][k] = ui
                    elif k in validacoes:
                        form_inserir_manual_titulacoes[entry_key][ui][k] = ("True" if v in (True, "True") else "False") if manter_validacoes else "True"
                    elif v is None:
                        form_inserir_manual_titulacoes[entry_key][ui][k] = ""
                    elif isinstance(v, datetime.date) or isinstance(v, datetime.datetime):
                        form_inserir_manual_titulacoes[entry_key][ui][k] = str(v)

            titulacoes_academicas = {"titulacoes_academicas": {"pontuacao_total": 0, "titulacoes": form_inserir_manual_titulacoes["titulacoes"]}}
            titulacoes_academicas = {} if not titulacoes_academicas["titulacoes_academicas"]["titulacoes"] else titulacoes_academicas
            aceleradores_inclusao.append({"Titulação Acadêmica": titulacoes_academicas})
            del form_inserir_manual_titulacoes
            del copy_titulacoes

            # ---- Mensais - Geral ---- #
            del form_inserir_manual_mensais_geral["csrf_token"]
            mensais_geral = copy.deepcopy(form_inserir_manual_mensais_geral)
            for k, v in form_inserir_manual_mensais_geral.items():
                if not v:
                    del mensais_geral[k]
                else:
                    for ui, entry in enumerate(v):
                        for key, value in entry.items():
                            if key == "csrf_token":
                                del mensais_geral[k][ui][key]
                                continue
                            elif key == "id":
                                mensais_geral[k][ui][key] = ui
                            elif key in validacoes:
                                mensais_geral[k][ui][key] = ("True" if value in (True, "True") else "False") if manter_validacoes else "True"
                            elif value is None:
                                mensais_geral[k][ui][key] = ""
                            elif isinstance(value, datetime.date) or isinstance(value, datetime.datetime):
                                mensais_geral[k][ui][key] = str(value)

                    keywords_mappings = {"cargo_em_comissao": "cargos_em_comissao", "fcs_grats": "fcs_grats", "funcao_designada": "funcoes_designada", "prioritarias": "atuacoes", "conselhos_comites": "atuacoes"}
                    mensais_geral[k] = {"pontuacao_total": 0, keywords_mappings[k]: mensais_geral[k]}
            aceleradores_inclusao.append({"Mensais - Geral": mensais_geral})
            del form_inserir_manual_mensais_geral
            del mensais_geral

            # ---- Atuações Únicas ---- #
            del form_inserir_manual_atuacoes_unicas["csrf_token"]
            atuacoes_unicas = copy.deepcopy(form_inserir_manual_atuacoes_unicas)
            for k, v in form_inserir_manual_atuacoes_unicas.items():
                if not v:
                    del atuacoes_unicas[k]
                else:
                    for ui, entry in enumerate(v):
                        for key, value in entry.items():
                            if key == "csrf_token":
                                del atuacoes_unicas[k][ui][key]
                                continue
                            elif key == "id":
                                atuacoes_unicas[k][ui][key] = ui
                            elif key in validacoes:
                                atuacoes_unicas[k][ui][key] = ("True" if value in (True, "True") else "False") if manter_validacoes else "True"
                            elif value is None:
                                atuacoes_unicas[k][ui][key] = ""
                            elif isinstance(value, datetime.date) or isinstance(value, datetime.datetime):
                                atuacoes_unicas[k][ui][key] = str(value)

                    keywords_mappings = {"publicacoes_issn": "publicacoes", "publicacoes_isbn": "publicacoes", "publicacoes_eventos": "publicacoes", "publicacoes_patente_cultivar": "publicacoes", "estagio_pos_doutoral": "atuacoes"}
                    atuacoes_unicas[k] = {"pontuacao_total": 0, keywords_mappings[k]: atuacoes_unicas[k]}
            aceleradores_inclusao.append({"Atuações Únicas": atuacoes_unicas})
            del form_inserir_manual_atuacoes_unicas
            del atuacoes_unicas

            # ---- Contratos e Convênios ---- #
            del form_inserir_manual_contratos_convenios["csrf_token"]
            contratos_convenios = copy.deepcopy(form_inserir_manual_contratos_convenios)
            for k, v in form_inserir_manual_contratos_convenios.items():
                if not v:
                    del contratos_convenios[k]
                else:
                    for ui, entry in enumerate(v):
                        for key, value in entry.items():
                            if key == "csrf_token":
                                del contratos_convenios[k][ui][key]
                                continue
                            elif key == "id":
                                contratos_convenios[k][ui][key] = ui
                            elif key in validacoes:
                                contratos_convenios[k][ui][key] = "True" if True else "False"
                            elif value is None:
                                contratos_convenios[k][ui][key] = ""
                            elif isinstance(value, datetime.date) or isinstance(value, datetime.datetime):
                                contratos_convenios[k][ui][key] = str(value)
                            elif key == "processos_atuados":
                                for i, processo in enumerate(value):
                                    for chave, valor in processo.items():
                                        if chave == "csrf_token":
                                            del contratos_convenios[k][ui][key][i][chave]
                                        elif chave in validacoes:
                                            contratos_convenios[k][ui][key][i][chave] == "True" if True else "False"
                                        elif isinstance(valor, datetime.date) or isinstance(valor, datetime.datetime):
                                            contratos_convenios[k][ui][key][i][chave] = str(valor)
            if "agente_contratacao" in contratos_convenios.keys() and "gestor_fiscal" in contratos_convenios.keys():
                aceleradores_inclusao.append({"Mensais - Contratos": {"agente_contratacao": {"pontuacao_total": 0, "atuacoes": contratos_convenios["agente_contratacao"]}, "gestor_fiscal": {"pontuacao_total": 0, "atuacoes": contratos_convenios["gestor_fiscal"]}}})
            elif "agente_contratacao" in contratos_convenios.keys():
                aceleradores_inclusao.append({"Mensais - Contratos": {"agente_contratacao": {"pontuacao_total": 0, "atuacoes": contratos_convenios["agente_contratacao"]}}})
            else:
                aceleradores_inclusao.append({"Mensais - Contratos": {"gestor_fiscal": {"pontuacao_total": 0, "atuacoes": contratos_convenios["gestor_fiscal"]}}})
            del form_inserir_manual_contratos_convenios
            del contratos_convenios


            for acelerador in aceleradores_inclusao:
                tipo_acelerador = next(iter(acelerador))
                if not acelerador[tipo_acelerador]:
                    continue

                tentativa = 0
                while tentativa < 5:
                    try:
                        acelerador_payload = {"progressao_id": progressao_id, "pontuacao": 0, "tipo": tipo_acelerador, "dados_documento": acelerador[tipo_acelerador], "dados_banco": {}, "evento_servidor": "", "evento_chefia": "", "evento_comissao": ""}
                        if dados_aceleradores and tipo_acelerador in dados_aceleradores:
                            # Eventos e datas de assinatura dos documentos importados do SEI
                            for chave, valor in dados_aceleradores[tipo_acelerador].items():
                                acelerador_payload[chave] = (valor or None) if chave.startswith("assinatura") else (valor or "")

                        incluir_aceleradores_service(acelerador_payload=acelerador_payload)

                    except Exception as e:
                        logging.error(f"Não foi possível inserir os dados da progressão no banco de dados. Tentativa: {tentativa + 1}")
                        tentativa = tentativa + 1
                        if tentativa >= 5:
                            raise
                        time.sleep(1)
                    else:
                        tentativa = 5

        except Exception as e:
            logging.error("Service error: salvar_progressao_realizado_manual - 02. Erro: %s", e)
            return {"status": "error", "message": "Não foi possível registrar a progressão requisitada no banco de dados.", "data": "error"}
        else:
            try:
                tentativa = 0
                while tentativa < 5:
                    try:
                        efetivo_exercicio_desempenho = estruturar_payload_desempenho(efetivo_exercicio_form_data=form_efetivo_exercicio)
                        incluir_desempenho_service(progressao_id=progressao_id, efetivo_exercicio_desempenho=efetivo_exercicio_desempenho)

                    except Exception as e:
                        logging.error(f"Não foi possível inserir os dados do desempenho no banco de dados. Tentativa: {tentativa + 1}")
                        tentativa = tentativa + 1
                        if tentativa >= 5:
                            raise
                        time.sleep(1)
                    else:
                        tentativa = 5

                response = calcular_pontuacao_validados_service(nro_processo=processo)
                if response.get("status") != "success":
                    return {"status": "success", "message": "Não foi possível recalcular a pontuação da solicitação recém-criada. Porém, a progressão foi registrada com sucesso no banco de dados!", "data": "success"}
            
            except Exception as e:
                logging.error("Service error: salvar_progressao_realizado_manual - 03. Erro: %s", e)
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
            # "atualizado_em": datetime,
            # "criado_em": datetime,
            "processo": processo,
            "vinculo_id": vinculo_id
        }

    except Exception as e:
        logging.error("Service error: estruturar_dados_insercao_processo_db. Erro: %s", e)
        raise
    else:
        return processo_payload


def inserir_processo_db_service(processo_payload: dict) -> dict:
    try:
        if not isinstance(processo_payload, dict):
            raise ValueError("Parâmetros passado para a inserção de processo no banco de dados inválidos.")

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/create_processo_promove",
                                json={
                                    "processo_payload": processo_payload
                                },
                                timeout=300
                            )
        response = response.json()

        if response.get("status") != "success":
            raise ConnectionError("Não foi possível consultar o id do vínculo solicitado.")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: inserir_processo_db_service. Erro: %s", e)
        raise
    else:
        return data


def estruturar_payload_progressoes(processo_id: int, vinculo: int, usuario_id: int, form_servidor: dict, form_chefia: dict, status: str = "AGUARDANDO ANÁLISE - COMISSÃO", nivel_atual: str = None) -> dict:
    try:
        processo_id = int(processo_id)
        vinculo = int(vinculo)
        usuario_id = int(usuario_id)
        if not isinstance(form_servidor, dict) or not isinstance(form_chefia, dict):
            raise ValueError("Dados para a estruturação do payload da progressões inválido.")

        nivel_atual = nivel_atual or read_servidor_nivel_salarial(vinculo=vinculo)
        if nivel_atual == ULTIMO_NIVEL_SALARIAL:
            raise ValueError("Servidor já encontra-se no último nível salarial, uma progressão não é possível.")
        _niveis = [nivel for nivel in NIVEIS.keys()]
        proximo_nivel = _niveis[_niveis.index(nivel_atual) + 1]

        form_servidor.pop("csrf_token")
        form_servidor["vinculo_servidor"] = int(form_servidor["vinculo_servidor"])
        form_servidor["vinculo_efetivo"] = int(form_servidor["vinculo_servidor"])
        form_servidor["nivel_atual"] = nivel_atual

        form_chefia.pop("csrf_token")

        payload_progressoes = {
            "processo_id": processo_id,
            "nivel_atual": nivel_atual,
            "proximo_nivel": proximo_nivel,
            "status": status,
            "pontos": 0,
            "portaria": None,
            "usuario_id": usuario_id,
            "dados_pessoais": {
                "servidor": form_servidor,
                "chefia": form_chefia
            },
            "unidade_geradora_id": None,
            "unidade_encaminhamento_id": None,
            "intersticio": 0
        }

    except Exception as e:
        logging.error("Service error: estruturar_payload_progressao. Erro: %s", e)
        raise
    else:
        return payload_progressoes


def inserir_progressoes_db_service(progressao_payload: dict) -> dict:
    try:
        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/inserir_progressoes",
                                json={
                                    "progressao_payload": progressao_payload
                                },
                                timeout=300
                            )
        response = response.json()

        if response.get("status") != "success":
            raise ConnectionError(f"Não foi possível inserir a progressão requisitada.")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: verificar_processo_service. Erro: %s", e)
        raise
    else:
        return data


def verificar_processo_service(processo: int) -> bool:
    try:
        processo = int(processo)

        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/verificar_processo_nro_processo",
                                params={
                                    "nro_processo": processo
                                },
                                timeout=300
                            )
        response = response.json()

        if response.get("status") != "success":
            raise ConnectionError(f"Não foi possível realizar a verificação do processo requisitado. Processo requisitado: {processo}")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: verificar_processo_service. Erro: %s", e)
        raise
    else:
        return data


def incluir_aceleradores_service(acelerador_payload: dict) -> dict:
    try:
        if not isinstance(acelerador_payload, dict):
            raise ValueError("Dados de acelerador enviados inválidos. Acelerador não corresponde a uma estrutura JSON.")

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/create_acelerador_promove",
                                json={
                                    "acelerador_payload": acelerador_payload
                                },
                                timeout=300
                            )
        response = response.json()

        if response.get("status") != "success":
            raise ConnectionError(f"Não foi possível realizar a inserção do acelerador requisitado.")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: incluir_aceleradores_service. Erro: %s", e)
        raise
    else:
        return data


def estruturar_payload_desempenho(efetivo_exercicio_form_data: dict) -> dict:
    try:
        _afastamentos = efetivo_exercicio_form_data["afastamentos_nao_considerados_efetivo_exercicio"]
        afastamentos = list()
        substituicao = list()

        for ui, afastamento in enumerate(_afastamentos):
            if ui == 0:
                continue

            for k, v in afastamento.items():
                if isinstance(v, datetime.date) or isinstance(v, datetime.datetime):
                    _afastamentos[ui][k] = str(v)
            if afastamento.get("tipo_afastamento") != "Período de indicação de substituto (considerado apenas para as assunções de responsabilidades)":
                afastamentos.append(afastamento)
            else:
                substituicao.append(afastamento)


        data = {
            "EFETIVO EXERCICIO": {
                "dt_inicio_pontos": str(efetivo_exercicio_form_data["dt_inicio_pontos"]),
                "dt_fim_pontos": str(efetivo_exercicio_form_data["dt_fim_pontos"]),
                "periodo_progressao_anos": "0",
                "periodo_progressao_meses": "0",
                "periodo_progressao_dias": "0",
                "periodo_efetivo_exercicio_anos": "0",
                "periodo_efetivo_exercicio_meses": "0",
                "periodo_efetivo_exercicio_dias": "0",
                "pontuacao_total": 0,
                "afastamentos_nao_considerados_efetivo_exercicio": afastamentos,
                "periodos_substituido": substituicao,
            },
            "DESEMPENHO": {
                "pontuacao_total": 0,
                "detalhes_por_semestre": [],
            }
        }

    except Exception as e:
        logging.error("Service error: estruturar_payload_desempenho. Erro: %s", e)
        raise
    else:
        return data


def incluir_desempenho_service(progressao_id: int, efetivo_exercicio_desempenho: dict) -> dict:
    try:
        if not isinstance(efetivo_exercicio_desempenho, dict):
            raise ValueError("Dados de acelerador enviados inválidos. Acelerador não corresponde a uma estrutura JSON.")

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/create_desempenho_promove",
                                json={
                                    "efetivo_exercicio_desempenho": efetivo_exercicio_desempenho,
                                    "progressao_id": progressao_id
                                },
                                timeout=300
                            )
        response = response.json()

        if response.get("status") != "success":
            raise ConnectionError(f"Não foi possível realizar a inserção do acelerador requisitado.")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: incluir_desempenho_service. Erro: %s", e)
        raise
    else:
        return data
