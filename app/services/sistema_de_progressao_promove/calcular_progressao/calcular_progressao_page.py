import os
import time
import logging
import asyncio
import calendar

from itertools import groupby
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
from flask import session, render_template

from .calculo_progressao_promove import calcular_progressao, validar_datas
from ....config.requests import requests_session
from .mapping_calculo_progressao import DT_ENQUADRAMENTO, PONTUACAO_CARREIRA_LIMITE_TITULACOES, PONTUACAO_CARREIRA_LIMITE_ASSUNCOES, DESEMPENHO_ATRIBUICOES
from ....services.sistema_de_licenca_premio.pdf_builder import _html_para_pdf



def detalhar_servidor_service(servidor_cpf: str, dt_inicio_pontos: str = "", dt_enquadramento: str = "") -> dict:
    tentativa = 0
    while tentativa < 8:
        # Tentar novamente em caso do erro ser devido a deadlock
        try:
            # Vinculo
            response = buscar_servidor_service(servidor_cpf)
            if response["status"] == "error":
                return {"status": "error", "message": response["message"], "data": "error"}
            data = response["data"]
            if not data:
                servidor = dict()
                servidor["vinculo_vinculo"] = "Não possui vínculo ativo."
                servidor["servidor_cpf"] = servidor_cpf

                # Desempenho
                servidor["desempenho_diario"] = DESEMPENHO_ATRIBUICOES["diaria"]
                servidor["desempenho_mensal"] = DESEMPENHO_ATRIBUICOES["mensal"]
                servidor["desempenho_ciclo_evolucao"] = DESEMPENHO_ATRIBUICOES["ciclo"]
            else:
                # if len(data) > 1:
                    # vinculos = [vinculo["vinculo_vinculo"] for vinculo in data]
                    # servidor = data[0]
                    # servidor["vinculo_vinculo"] = vinculos
                    # return # Fazer a página avisar que houve mais de um vínculo e buscar novamente
                # else:
                servidor = data[0]

                response = read_servidor_nivel_salarial(vinculo=int(servidor["vinculo_vinculo"]))
                servidor["nivel_atual"] = response

                # Dt. Enquadramento, Dt. Início dos Pontos, Pontuação Excedente
                response = read_progressao_recente(vinculo=servidor["vinculo_vinculo"], ultima_concluida=True)
                if response["status"] == "error":
                    return {"status": "error", "message": response["message"], "data": "error"}
                data = response["data"]
                
                if data.get("dt_fim_pontos"):
                    dt_inicio_pontos = str(datetime.strptime(data.get("dt_fim_pontos"), "%Y-%m-%d").date() + timedelta(days=1))
                elif not dt_inicio_pontos:
                    return {"status": "error", "message": "Por favor, preencha o campo de \"Data de início dos pontos\". Atente-se de que servidores no último nível da carreira anterior (C-II) possuem a data de início dos pontos em \"01/01/2024\" (Decreto nº 10.802/2025, art. 68, § 3º) para a primeira evolução.", "data": "error"}

                servidor["dt_inicio_pontos"] = dt_inicio_pontos
                servidor["dt_enquadramento"] = DT_ENQUADRAMENTO if not dt_enquadramento else dt_enquadramento

                # pontuacao_ultima_evolucao = data.get("pontos") if data.get("pontos") else 0
                # response = read_intersticio_ultima_evolucao(vinculo=servidor["vinculo_vinculo"])
                # match response:
                    # case 18:
                        # servidor["pontos_excedentes"] = max(0, round((pontuacao_ultima_evolucao - 48), 4))
                    # case 15:
                        # servidor["pontos_excedentes"] = max(0, round((pontuacao_ultima_evolucao - 48), 4))
                    # case 12:
                        # servidor["pontos_excedentes"] = max(0, round((pontuacao_ultima_evolucao - 96), 4))
                    # case _:
                        # servidor["pontos_excedentes"] = 0
                servidor["pontos_excedentes"] = read_pontuacao_excedente_service(vinculo_servidor=servidor["vinculo_vinculo"])

                # Pontuações realizadas em aceleradores
                pontuacao_carreira_titulacoes, pontuacao_carreira_assuncoes = buscar_pontuacoes_titulacoes_assuncoes_service(int(servidor["vinculo_vinculo"]))
                servidor["pontuacao_carreira_titulacoes"] = f"{str(pontuacao_carreira_titulacoes).replace(".", ",")} / {PONTUACAO_CARREIRA_LIMITE_TITULACOES}"
                servidor["pontuacao_carreira_assuncoes"] = f"{str(pontuacao_carreira_assuncoes).replace(".", ",")} / {PONTUACAO_CARREIRA_LIMITE_ASSUNCOES}"

                # Afastamentos
                response = buscar_afastamentos_servidor_service(int(servidor["vinculo_id"]), dt_inicio_pontos)
                if response["status"] == "error":
                    return {"status": "error", "message": response["message"], "data": "error"}
                servidor["afastamentos"] = response["data"]

                # Desempenho
                servidor["desempenho_diario"] = DESEMPENHO_ATRIBUICOES["diaria"]
                servidor["desempenho_mensal"] = DESEMPENHO_ATRIBUICOES["mensal"]
                servidor["desempenho_ciclo_evolucao"] = DESEMPENHO_ATRIBUICOES["ciclo"]

                # Aperfeiçoamentos
                response = buscar_aperfeicoamento_servidor_service(int(servidor["servidor_cpf"].replace(".", "").replace("-", "")), dt_inicio_pontos)
                if response["status"] == "error":
                    return {"status": "error", "message": response["message"], "data": "error"}
                servidor["aperfeicoamentos"] = response["data"]

                # Formações
                response = buscar_formacao_servidor_service(cpf_servidor=servidor.get("servidor_cpf"))
                if response["status"] == "error":
                    return {"status": "error", "message": response["message"], "data": "error"}
                servidor["titulacoes_academicas"] = response["data"]

                # FCs e GRATs
                response = buscar_fcs_grats_service(cpf_servidor=servidor.get("servidor_cpf"), dt_inicio_pontos=dt_inicio_pontos, start=True)
                if response["status"] == "error":
                    return {"status": "error", "message": response["message"], "data": "error"}
                servidor["FCs_GRATs"] = response["data"]

                # Cargos em comissão
                response = buscar_cargos_comissao_service(servidor_id=servidor["servidor_id"], dt_inicio_pontos=dt_inicio_pontos)
                if response["status"] == "error":
                    return {"status": "error", "message": response["message"], "data": "error"}
                response = response["data"]
                for cargo in response:
                    if validar_datas(cargo["data_inicio"]) < validar_datas(dt_inicio_pontos):
                        cargo["data_inicio"] = dt_inicio_pontos
                servidor["cargos_comissao"] = response

                tentativa = 8

        except Exception as e:
            if tentativa < 8:
                logging.error(f"Erro Service: detalhar_servidor_service. Erro: Erro no detalhamento dos dados do servidor. Tentativa: {tentativa + 1}")
                tentativa = tentativa + 1
                time.sleep(1)
            else:
                logging.error(f"Erro Service: detalhar_servidor_service. Erro: Erro no detalhamento dos dados do servidor. Tentativa: {tentativa + 1}. Erro: {e}")
                return {"status": "error", "message": "Erro inesperado no detalhamento do servidor.", "data": "error"}
        else:
            return {"status": "success", "message": "success", "data": servidor}


def read_pontuacao_aceleradores_carreira_service(vinculo: int) -> dict:
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/pontuacao_aceleradores_carreira",
                                        params={
                                            "vinculo": vinculo
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": response.get("message"), "data": response.get("data")}

    except Exception as e:
        logging.error(f"Erro Service: read_pontuacao_aceleradores_carreira_service. Erro: {e}")
        return {"status": "error", "message": "Não foi possível consultar a pontuação total na carreira realizado pelo servidor em aceleradores.", "data": "error"}
    else:
        return response


def buscar_servidor_service(servidor_cpf: str) -> dict:
    try:

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_detalhes_servidor",
                                        json={
                                            "servidor_cpf": servidor_cpf
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": "Erro na busca de detalhes do servidor. Detalhes não consultados.", "data": "error"}

    except Exception as e:
        logging.error(f"Erro na busca de detalhes do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na busca de detalhes do servidor. Detalhes não consultados.", "data": "error"}
    else:
        return response


def buscar_afastamentos_servidor_service(vinculo_id: int, dt_inicio_pontos: str, vinculo_servidor: int = "") -> dict:
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_afastamentos_servidor",
                                        params={
                                            "vinculo_id": vinculo_id,
                                            "dt_inicio_pontos": dt_inicio_pontos,
                                            "vinculo_servidor": vinculo_servidor
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": "Erro na busca de afastamentos do servidor. Afastamentos não consultados.", "data": "error"}

    except Exception as e:
        logging.error(f"Erro na busca de afastamentos do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na busca de afastamentos do servidor. Afastamentos não consultados.", "data": "error"}
    else:
        return response


def buscar_aperfeicoamento_servidor_service(cpf_servidor: int, dt_inicio_pontos: str) -> dict:
    try:
        cpf_servidor = int(cpf_servidor)
        _ = int(dt_inicio_pontos.replace("-", ""))
        del _

        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_aperfeicoamentos_servidor",
                                        params={
                                            "cpf_servidor": cpf_servidor,
                                            "dt_inicio_pontos": dt_inicio_pontos
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": "Erro na busca de aperfeiçoamentos do servidor. Aperfeiçoamentos não consultados.", "data": "error"}

    except Exception as e:
        logging.error(f"Erro na busca de aperfeiçoamentos do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na busca de aperfeiçoamentos do servidor. Aperfeiçoamentos não consultados.", "data": "error"}
    else:
        return response


def buscar_formacao_servidor_service(cpf_servidor: str) -> dict:
    try:
        _cpf = int(cpf_servidor.replace("-", "").replace(".", ""))
        del _cpf

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_formacao_servidor",
                                        json={
                                            "cpf_servidor": cpf_servidor,
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": "Erro na busca de formação do servidor. Formação não consultadas.", "data": "error"}

    except Exception as e:
        logging.error(f"Erro na busca de formação do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na busca de formação do servidor. Formação não consultadas.", "data": "error"}
    else:
        return response


def buscar_cargos_comissao_service(servidor_id: int, dt_inicio_pontos):
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_cargos_comissao",
                                        params={
                                            "servidor_id": servidor_id,
                                            "dt_inicio_pontos": dt_inicio_pontos
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": "Erro na busca de formação do servidor. Formação não consultadas.", "data": "error"}

    except Exception as e:
        logging.error(f"Erro na busca de formação do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na busca de formação do servidor. Formação não consultadas.", "data": "error"}
    else:
        return response


def buscar_fcs_grats_service(cpf_servidor: str, dt_inicio_pontos: datetime, start: bool = False):
    try:
        lista_fcs_grats = list()
        dt_inicio_pontos = datetime.strptime(dt_inicio_pontos, "%Y-%m-%d").year if isinstance(dt_inicio_pontos, str) else dt_inicio_pontos
        if start:
            ano_atual = datetime.now()

            anos_desde_inicio = list(range(dt_inicio_pontos + 1, ano_atual.year + 1))
            for anos in anos_desde_inicio:
                lista_fcs_grats.extend(buscar_fcs_grats_service(cpf_servidor=cpf_servidor, dt_inicio_pontos=anos))

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_fcs_grats",
                                        json={
                                            "cpf_servidor": cpf_servidor,
                                            "ano_consulta": dt_inicio_pontos
                                        },
                                        timeout=300
                                    )
        response = response.json()
        if start:
            lista_fcs_grats.extend(response["data"])

        if response["status"] == "error":
            raise Exception("Erro na requisição das fcs_grats.")

    except Exception as e:
        logging.error(f"Erro buscar_fcs_grats_service. Erro: {e}")
        raise
    else:
        if start:
            # Ordena a lista por datas
            lista_fcs_grats = sorted(lista_fcs_grats, key=lambda i: (i["ano_referencia"], i["mes_referencia"]))
            # Remove as FCs e GRATs que são duplicadas
            lista_fcs_grats = [next(group) for _, group in groupby(lista_fcs_grats, key=lambda item: (item['mes_referencia'], item['ano_referencia']))]
            RANGE_MAPPING = [750.00, 1200.00, 1650.00, 2250.00, float("inf")]

            data = list()
            for i, fcs_grats in enumerate(lista_fcs_grats):
                if i == 0:
                    data.append(fcs_grats)
                else:
                    # Checa se deve considerar como a mesma FC/GRAT
                    # Se considerada altera a data de fim da FC/GRAT anterior já existente em data (lista de retorno)
                        # Condições: possuem o mesmo ano_referencia, mes_referencia + 1
                    if \
                        ((fcs_grats.get("ano_referencia") == lista_fcs_grats[i-1].get("ano_referencia")) and ((fcs_grats.get("mes_referencia") - 1) == lista_fcs_grats[i-1].get("mes_referencia")) or ((fcs_grats.get("ano_referencia") - 1) == lista_fcs_grats[i-1].get("ano_referencia")) and ((fcs_grats.get("mes_referencia") - 1) == 0)) and ((fcs_grats.get("geral_nome") == lista_fcs_grats[i-1].get("geral_nome")) and (fcs_grats.get("tipada_descricao") == lista_fcs_grats[i-1].get("tipada_descricao"))) \
                        and \
                        ((lambda v: next((i for i, b in enumerate(RANGE_MAPPING) if v <= b), len(RANGE_MAPPING)))(fcs_grats.get("valor")) == (lambda v: next((i for i, b in enumerate(RANGE_MAPPING) if v <= b), len(RANGE_MAPPING)))(lista_fcs_grats[i-1].get("valor"))):
                            data[len(data) - 1]["dt_mes_fim"] = fcs_grats.get("mes_referencia")
                            data[len(data) - 1]["dt_ano_fim"] = fcs_grats.get("ano_referencia")
                            data[len(data) - 1]["dt_dia_fim"] = calendar.monthrange(data[len(data) - 1].get("dt_ano_fim"), data[len(data) - 1].get("dt_mes_fim"))[1]
                    else:
                        # Se não for considerado a mesma FC/GRAT adiciona a lista
                        fcs_grats["dt_mes_fim"] = fcs_grats.get("mes_referencia")
                        fcs_grats["dt_dia_fim"] = calendar.monthrange(fcs_grats.get("ano_referencia"), fcs_grats.get("mes_referencia"))[1]
                        data.append(fcs_grats)

            return {"status": "success", "message": "success", "data": data}
        return response["data"]


def calcular_progressao_service(dados_form: dict, logs: bool = False) -> tuple:
    try:
        pontuacao_total, req_nao_atingidos, _logs, soma_titulacoes_carreira, soma_assuncoes_carreira, pontos_nivel = calcular_progressao(dados_form)

    except Exception as e:
        logging.error(f"Erro calcular_progressao_service. Erro: {e}")
        return {"status": "error", "message": f"Erro no cálculo de pontuação; cálculo não realizado. Erro: {e}", "data": "error"}
    else:
        if not logs:
            return {"status": "success", "message": "success", "data": (pontuacao_total, req_nao_atingidos, soma_titulacoes_carreira, soma_assuncoes_carreira, PONTUACAO_CARREIRA_LIMITE_TITULACOES, PONTUACAO_CARREIRA_LIMITE_ASSUNCOES, pontos_nivel)}
        return _logs


def gerar_requisicao_progressao_service(dados_form: dict) -> dict:
    try:
        tentativa = 0
        while tentativa < 8:
            # Tentar novamente em caso do erro ser devido a deadlock
            try:
                # Valida se campos necessários para os dados para logs foram passadas
                if not dados_form.get("cpf_servidor") or not dados_form.get("dt_inicio_pontos") or not dados_form.get("vinculo_servidor") or not dados_form.get("vinculo_id_servidor"):
                    logging.error("Dados necessários para a geração da requisição insuficientes.")
                    return {"status": "error", "message": "Dados necessários para a geração da requisição insuficientes.", "data": "error"}

                # Busca os dados para logs
                dados_banco = detalhar_servidor_service(dados_form["cpf_servidor"], dados_form["dt_inicio_pontos"])
                _logs = calcular_progressao_service(dados_form, True)
                if dados_banco["status"] == "success" and _logs:
                    dados_banco = dados_banco["data"]
                else:
                    logging.error("Erro gerar_requisicao_progressao_service. Erro: Não foi possível recuperar os dados do banco de dados para os logs; ou os logs do cálculo.")
                    return {"status": "error", "message": "Dados necessários para a geração da requisição insuficientes.", "data": "error"}
                if dados_form["pontuacao_total"] < 48:
                    return {"status": "error", "message": "Pontos necessários para a progressão não atingidos.", "data": "error"}

                dados_form["usuario_id"] = int(session["usuario"]["id"])
                tentativa = 8
            except Exception as e:
                if tentativa < 8:
                    logging.error(f"Erro Service: gerar_requisicao_progressao_service. Erro: Falha na busca dos dados necessários para a geração de requisição do servidor. Tentativa: {tentativa + 1}")
                    tentativa = tentativa + 1
                    time.sleep(0.25) # Permitir o deacklock passar
                else:
                    logging.error(f"Erro Service: gerar_requisicao_progressao_service. Erro: Falha na busca dos dados necessários para a geração de requisição do servidor. Tentativa: {tentativa + 1}. Erro: {e}")
                    return {"status": "error", "message": "Dados insuficientes para a geração da requisição de progressão.", "data": "error"}


        # Verifica se já existe uma progressão em aberto para o servidor atual
            # Se existir retorna o número do processo
        response = read_progressao_em_aberto(vinculo=dados_form["vinculo_servidor"])
        if response["data"]:
            return {"status": "error", "message": f"O servidor já possui uma progressão cadastrada em aberto, finalize-a primeiro.", "data": response["data"]}

        # Verifica se já existe uma progressão requisitada para o servidor atual, de nível atual e para o próximo nível
            # Se existir retorna o número do processo
        response = read_progressao_recente(vinculo=dados_form["vinculo_servidor"], nivel_atual=dados_form["nivel_atual"], proximo_nivel=dados_form["proximo_nivel"], ultima_concluida=False)
        if response["data"]:
            return {"status": "error", "message": f"Já existe uma progressão cadastrada para o servidor no nível atual", "data": response["data"]}

            # Se não existir cria uma nova requisição

        acesso_sistema = None
        for acesso in session["acessos"]:
            if acesso["sistema_id"] == 49:
                acesso_sistema = int(acesso["nivel_acesso_id"])
                break
        response = gerar_progressao_requisitada_db(dados_form=dados_form, dados_banco=dados_banco, logs=_logs, acesso_sistema=acesso_sistema)

        return response

    except Exception as e:
        logging.error(f"Erro na geração da requisição do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na geração da requisição do servidor. Requisição não gerada.", "data": "error"}


def read_progressao_recente(vinculo: int, nivel_atual: str = "", proximo_nivel: str = "", ultima_concluida: bool = False) -> bool:
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/read_progressao_recente",
                                        params={
                                            "vinculo": vinculo,
                                            "nivel_atual": nivel_atual,
                                            "proximo_nivel": proximo_nivel,
                                            "ultima_concluida": ultima_concluida
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            raise Exception("Erro na requisição da verificação se a progressão requisitada existe.")

    except Exception as e:
        logging.error(f"Erro verificar_progressao_requisitada_existe. Erro: {e}")
        raise
    else:
        return response


def read_progressao_em_aberto(vinculo: int) -> bool:
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/read_progressao_em_aberto",
                                        params={
                                            "vinculo": vinculo
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            raise Exception("Erro na requisição da verificação se o servidor possui uma progressão em aberto.")

    except Exception as e:
        logging.error(f"Erro read_progressao_em_aberto. Erro: {e}")
        raise
    else:
        return response


def gerar_progressao_requisitada_db(dados_form: dict, dados_banco: dict, logs: dict, acesso_sistema: int):
    try:
        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/gerar_progressao_requisitada_db",
                                        json={
                                            "dados_form": dados_form,
                                            "dados_banco": dados_banco,
                                            "logs": logs,
                                            "acesso_sistema": acesso_sistema
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            raise Exception("Erro na requisição da geração de progressão requisitada no banco de dados.")
    except Exception as e:
        logging.error(f"Erro gerar_progressao_requisitada_db. Erro: {e}")
        raise
    else:
        return response


def buscar_pontuacoes_titulacoes_assuncoes_service(vinculo: int) -> tuple[int, int]:
    try:
        response = read_pontuacao_aceleradores_carreira_service(vinculo=vinculo)
        if response["status"] == "error":
            raise Exception("Erro na consulta da pontuação dos aceleradores realizados na carreira pelo servidor.")
        data = response.get("data")

        sum_aceleradores_titulacoes = sum([d["pontuacao"] for d in data if d["tipo_acelerador"] == "Titulação Acadêmica"])
        sum_aceleradores_assuncoes = sum([d["pontuacao"] for d in data if d["tipo_acelerador"] == "Mensais - Contratos" or d["tipo_acelerador"] == "Mensais - Geral" or d["tipo_acelerador"] == "Atuações Únicas"])

    except Exception as e:
        logging.error("Erro Service: buscar_pontuacoes_realizadas_carreira. Erro: %s", e)
        raise
    else:
        return sum_aceleradores_titulacoes, sum_aceleradores_assuncoes


def read_servidor_nivel_salarial(vinculo: int | str) -> str:
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/read_servidor_nivel_salarial",
                                        params={
                                            "vinculo_servidor": vinculo
                                        },
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            logging.error("Erro Service: read_servidor_nivel_salarial. Erro: Não foi possível consultar o nível salarial do servidor da requisição.")
            raise ValueError("Não foi possível buscar o nível salarial do servidor.")
        data = response.get("data")

    except Exception as e:
        logging.error("Erro Service: read_servidor_nivel_salarial. Erro: %s", e)
        raise
    else:
        return data


def read_intersticio_ultima_evolucao(vinculo: str | int) -> int:
    try:
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/read_intersticio_ultima_evolucao",
                                        params={
                                            "vinculo_servidor": vinculo
                                        },
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            logging.error("Erro Service: read_intersticio_ultima_evolucao. Erro: Não foi possível consultar o interstício da última evolução do servidor da requisição.")
            raise ValueError("Não foi possível buscar o interstício da última evolução do servidor.")
        data = response.get("data")

    except Exception as e:
        logging.error("Erro Service: read_intersticio_ultima_evolucao. Erro: %s", e)
        raise
    else:
        return data


# def gerar_relatorio_calculo_pdf_service(dados_form: dict):
    # try:
        # pontuacao_total, req_nao_atingidos, dados_progressao, soma_titulacoes_carreira, soma_assuncoes_carreira, pontos_nivel = calcular_progressao(dados_form)

        # html = render_template("sistema_de_progressao_promove/pdf/relatorio_calculo.html",
                                # dados_form=dados_form,
                                # dados_progressao=dados_progressao
                            # )
        # response = _html_para_pdf(html=html, mensagem_erro="Erro em converter HTML para PDF.")

        # caminho = r""
        # with open(caminho, "wb") as f:
            # f.write(response)

    # except Exception as e:
        # pass
    # else:
        # pass


def read_pontuacao_excedente_service(vinculo_servidor: int | str) -> float:
    try: 
        response = requests_session.get(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/pontuacao_excedente_progressao",
                                        params={
                                            "vinculo_servidor": vinculo_servidor
                                        },
                                        timeout=300
                                    )
        response = response.json()
        if response.get("status") != "success":
            logging.error("Erro Service: read_intersticio_ultima_evolucao. Erro: Não foi possível consultar o interstício da última evolução do servidor da requisição.")
            raise ValueError("Não foi possível buscar o interstício da última evolução do servidor.")
        data = response.get("data")

    except Exception as e:
        logging.error("Service error: read_pontuacao_excedente_service. Erro: %s", e)
        raise
    else:
        return data
