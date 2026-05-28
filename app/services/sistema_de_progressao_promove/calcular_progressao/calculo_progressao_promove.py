import logging

from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from flask import session

from ._mapping_calculo_progressao import *


def calcular_pontuacao(dados_form: dict):
    req_nao_atingidos = list()
    pontuacao_total = 0
    minimo = None
    logs = dict()

    try:
        ################################################################################################################
        ########################################## EFETIVO EXERCÍCIO ###################################################
        ################################################################################################################
        pontuacao_unica, pontuacao_unica_afastamentos, minimo = calcular_pontuacao_efetivo_exercicio(dt_inicio_pontos=dados_form["dt_inicio_pontos"], afastamentos=dados_form["afastamentos"])
        if minimo is not None:
            req_nao_atingidos.append({"requisito": "Efetivo exercício", "minimo": minimo})
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["efetivo_exercicio"] = {"dt_inicio_pontos": dados_form["dt_inicio_pontos"], "pontuacao_total": pontuacao_unica}
        logs["afastamentos_nao_considerados_efetivo_exercicio"] = {"pontuacao_total": pontuacao_unica, "afastamentos": dados_form["afastamentos"]}
        minimo = None

        # Busca as datas
        dt_inicio_pontos = datetime.strptime(dados_form["dt_inicio_pontos"], "%Y-%m-%d").date()
        dia_atual = datetime.today().date()
        periodo_exercicio = relativedelta(dia_atual, dt_inicio_pontos)
        periodo_exercicio = ((periodo_exercicio.years * 12) + periodo_exercicio.months)

        ################################################################################################################
        ##################################### DESEMPENHO DE ATRIBUIÇÕES ################################################
        ################################################################################################################
        # pontuacao = calcular_pontuacao_desempenho_atribuicoes()
        # if not minimo:
            # req_nao_atingidos.append(pontuacao_unica)
        # pontuacao_total = pontuacao_total + pontuacao_unica

        ################################################################################################################
        ######################################### APERFEIÇOAMENTOS #####################################################
        ################################################################################################################
        pontuacao_unica, minimo = calcular_pontuacao_aperfeicoamento(pontuacao=pontuacao_total, aperfeicoamentos=dados_form["aperfeicoamentos"])
        if minimo is not None:
            req_nao_atingidos.append({"requisito": "Aperfeiçoamento", "minimo": minimo})
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["aperfeicoamentos"] = {"pontuacao_total": pontuacao_unica, "aperfeicoamentos": dados_form["aperfeicoamentos"]}

        ################################################################################################################
        ###################################### Titulações Acadêmicas ###################################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_titulacoes(pontuacao=pontuacao_total, titulacoes=dados_form["titulacoes"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["titulacoes_academicas"] = {"pontuacao_total": pontuacao_unica, "titulacoes": dados_form["titulacoes"]}

        ################################################################################################################
        ################################## Exercício de Cargo em Comissão ##############################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_cargo_comissao(pontuacao=pontuacao_total, cargos_comissao=dados_form["cargo_comissao"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["cargo_em_comissao"] = {"pontuacao_total": pontuacao_unica, "cargos_em_comissao": dados_form["cargo_comissao"]}

        ################################################################################################################
        ########################### Exercício de Função Comissionada / Gratificada #####################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_fcs_grats(pontuacao=pontuacao_total, fcs_grats=dados_form["fcs_grats"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["fc_grat"] = {"pontuacao_total": pontuacao_unica, "fcs_grats": dados_form["fcs_grats"]}

        ################################################################################################################
        ################################ Exercício de Função Designada #################################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_funcao_designada(pontuacao=pontuacao_total, funcoes_designadas=dados_form["funcao_designada"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["funcao_designada"] = {"pontuacao_total": pontuacao_unica, "funcoes_designada": dados_form["funcao_designada"]}

        ################################################################################################################
        ################################## Atuação como Agente de Contratação ##########################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_agente(pontuacao=pontuacao_total, agentes=dados_form["agente"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["agente_contratacao"] = {"pontuacao_total": pontuacao_unica, "atuacoes": dados_form["agente"]}

        ################################################################################################################
        ########################## Atuação como Gestor ou Fiscal de Contratos ou Convênios #############################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_agente(pontuacao=pontuacao_total, agentes=dados_form["gestor"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["gestor_fiscal"] = {"pontuacao_total": pontuacao_unica, "atuacoes": dados_form["gestor"]}

        ################################################################################################################
        ############## Atuação em Conselho, Comitê, Cãmara tècnica, Comissão ou Grupo de Trabalho ######################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_conselho(pontuacao=pontuacao_total, conselhos=dados_form["conselho"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["conselho_comite"] = {"pontuacao_total": pontuacao_unica, "atuacoes": dados_form["conselho"]}

        ################################################################################################################
        ############################# Exercício em Atuação Prioritária #################################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_prioritaria(pontuacao=pontuacao_total, prioritarias=dados_form["prioritaria"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["prioritaria"] = {"pontuacao_total": pontuacao_unica, "atuacoes": dados_form["prioritaria"]}

        ################################################################################################################
        ##################### Publicação de Artigos ou Pesquisas Científicos com ISSN ##################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_issn(pontuacao=pontuacao_total, issns=dados_form["issn"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["publicacoes_issn"] = {"pontuacao_total": pontuacao_unica, "publicacoes": dados_form["issn"]}

        ################################################################################################################
        ######################## Publicação de Livros com Corpo Editorial e ISBN #######################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_isbn(pontuacao=pontuacao_total, isbns=dados_form["isbn"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["publicacoes_isbn"] = {"pontuacao_total": pontuacao_unica, "publicacoes": dados_form["isbn"]}

        ################################################################################################################
        ############# Publicações de Artigos ou Pesquisas Científicas Aprovadas em Eventos Científicos #################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_eventos(pontuacao=pontuacao_total, eventos=dados_form["eventos"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["publicacoes_eventos"] = {"pontuacao_total": pontuacao_unica, "publicacoes": dados_form["eventos"]}

        ################################################################################################################
        ################################## Registro de Patente ou Cultivar #############################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_cultivar(pontuacao=pontuacao_total, cultivars=dados_form["cultivar"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["publicacoes_patente_cultivar"] = {"pontuacao_total": pontuacao_unica, "publicacoes": dados_form["cultivar"]}

        ################################################################################################################
        ############################# Estágio Pós-doutoral Desenvolvido no Órgão #######################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_doutoral(pontuacao=pontuacao_total, doutorals=dados_form["doutoral"])
        pontuacao_total = pontuacao_total + pontuacao_unica
        logs["estagio_pos_doutoral"] = {"pontuacao_total": pontuacao_unica, "atuacoes": dados_form["doutoral"]}

        ################################################################################################################
        ######################################## ADICIONA PRÓXIMO NÍVEL ################################################
        ################################################################################################################
        _niveis = [nivel for nivel in NIVEIS.keys()]
        dados_form["proximo_nivel"] = _niveis[_niveis.index(dados_form["nivel_atual"]) + 1]

        ################################################################################################################
        pontuacao_total = round(pontuacao_total, 3)

        ################################################################################################################
        # Verificações de pontuações e período em efetivo exercício
        if dados_form["aposentadoria_especial"].casefold() == "sim".casefold():
            if periodo_exercicio < 15:
                req_nao_atingidos.append({"requisito": "Efetivo Exercício", "minimo": f"Apenas \"{periodo_exercicio} meses\" em efetivo exercício dos \"15 meses\" exigidos para a progressão."})
        elif dados_form["aposentadoria_especial"].casefold() == "não".casefold():
            if pontuacao_total < 96 and periodo_exercicio < 18:
                req_nao_atingidos.append({"requisito": "Efetivo Exercício", "minimo": f"Apenas \"{pontuacao_total} pontos\" e \"{periodo_exercicio} meses\" em efetivo exercício realizados dos mínimos de: A)- \"12 meses e 96 pontos\"; OU B) - \"15 meses e 48 pontos\"."})
            elif pontuacao_total >= 96 and periodo_exercicio < 12:
                req_nao_atingidos.append({"requisito": "Efetivo Exercício", "minimo": f"Apenas \"{pontuacao_total} pontos\" e \"{periodo_exercicio} meses\" em efetivo exercício realizados dos mínimos de: A)- \"12 meses e 96 pontos\"; OU B) - \"15 meses e 48 pontos\"."})
        else:
            raise KeyError("Chave da aposentadoria especial inválida ou não encontrada.")

        if pontuacao_total < 48:
                req_nao_atingidos.append({"requisito": "Pontuação", "minimo": f"Apenas \"{pontuacao_total} pontos\" realizados do mínimo de \"48 pontos\""})

        ################################################################################################################

        dados_form["pontuacao_total"] = pontuacao_total
        logs["progressao"] = {
            "nivel_atual": dados_form["nivel_atual"],
            "proximo_nivel": dados_form["proximo_nivel"],
            "pontuacao_total": pontuacao_total
        }

    except Exception as e:
        logging.error(f"Erro na execução de cálculo da pontuação. Erro: {e}")
        raise ArithmeticError("Falha no cálculo da pontuação do servidor.")
    else:
        # session["calcular_pontuacao_logs"] = logs
        return pontuacao_total, req_nao_atingidos, logs


def calcular_pontuacao_mensal(mapping: dict = {}, lista: list = [], keyword: str = "") -> float:
    try:
        if not keyword:
            raise KeyError(f"Keyword da ocorrência para a validação dos pontos não especificado ou inválido. Keyword: {keyword}")
        elif not mapping:
            raise KeyError(f"Mapping da ocorrência para a validação dos pontos não especificado ou inválido. Mapping: {mapping}")

        pontuacao_item = 0
        for item in lista:
            if not item["dt_fim"] and item["sem_dt_fim"] == "Marcado Sem Data Fim":
                # Busca as datas
                dt_inicio_item = datetime.strptime(item["dt_inicio"], "%d/%m/%Y").date()
                dia_atual = datetime.today().date()
                periodo_item = relativedelta(dia_atual, dt_inicio_item)

                # Calcula os pontos
                _pontuacao = ((periodo_item.years * 12) + periodo_item.months) * mapping[item[keyword]]
                item["pontuacao"] = _pontuacao
                pontuacao_item = pontuacao_item + _pontuacao
            elif not item["sem_dt_fim"] and item["dt_fim"]:
                # Busca as datas
                dt_inicio_item = datetime.strptime(item["dt_inicio"], "%d/%m/%Y").date()
                dt_fim_designada = datetime.strptime(item["dt_fim"], "%d/%m/%Y").date()
                periodo_item = relativedelta(dt_fim_designada, dt_inicio_item)

                # Calcula os pontos
                _pontuacao = ((periodo_item.years * 12) + periodo_item.months) * mapping[item[keyword]]
                item["pontuacao"] = _pontuacao
                pontuacao_item = pontuacao_item + _pontuacao
    except Exception:
        raise
    else:
        return pontuacao_item


def calcular_pontuacao_unica(mapping: dict = {}, lista: list = [], keyword: str = ""):
    try:
        if not keyword:
            raise KeyError(f"Keyword da ocorrência para a validação dos pontos não especificado ou inválido. Keyword: {keyword}")
        elif not mapping:
            raise KeyError(f"Mapping da ocorrência para a validação dos pontos não especificado ou inválido. Mapping: {mapping}")

        pontuacao_item = 0
        for item in lista:
            _pontuacao = mapping[item[keyword]] * float(item["qt"])
            item["pontuacao"] = _pontuacao
            pontuacao_item = pontuacao_item + _pontuacao
    except Exception:
        raise
    else:
        return pontuacao_item

################################################################################################################
################################################################################################################

def calcular_pontuacao_efetivo_exercicio(mapping: dict = EFETIVO_EXERCICIO, req_obrigatorios: dict | float = REQ_OBRIGATORIOS, pontuacao: float = 0, dt_inicio_pontos: datetime.date = None, afastamentos = None) -> float:
    try:
        pontuacao_efetivo_exercicio = 0
        pontuacao_afastamentos = 0

        # Busca as datas
        dt_inicio_pontos = datetime.strptime(dt_inicio_pontos, "%Y-%m-%d").date()
        dia_atual = datetime.today().date()
        periodo_exercicio = relativedelta(dia_atual, dt_inicio_pontos)

        # Calcula os pontos
        pontuacao_efetivo_exercicio = ((periodo_exercicio.years * 12) + periodo_exercicio.months) * mapping["mensal"]
        pontuacao_efetivo_exercicio = pontuacao_efetivo_exercicio + (periodo_exercicio.days * mapping["diario"])

        if afastamentos:
            for afastamento in afastamentos:
                _pontuacao = 0 - (float(afastamento["total_dias"]) * mapping["diario"])
                pontuacao_afastamentos = pontuacao_afastamentos + _pontuacao
                afastamento["pontuacao"] = _pontuacao

        pontuacao_efetivo_exercicio = pontuacao_efetivo_exercicio + pontuacao_afastamentos

        # Checa se atingiu os requisitos mínimos por ciclo
        if isinstance(req_obrigatorios, dict):
            if pontuacao_efetivo_exercicio < req_obrigatorios["pontuacao"]["pontuacao_efetivo_exercicio_minima"]:
                return pontuacao_efetivo_exercicio,  pontuacao_afastamentos, f"Apenas \"{pontuacao_efetivo_exercicio}\" pontos realizados da pontuação mínima de \"{req_obrigatorios["pontuacao"]["pontuacao_efetivo_exercicio_minima"]}\" pontos de \"Efetivo exercício\"."
        else:
            if pontuacao_efetivo_exercicio < req_obrigatorios:
                return pontuacao_efetivo_exercicio, pontuacao_afastamentos, f"Apenas \"{pontuacao_efetivo_exercicio}\" pontos realizados da pontuação mínima de \"{req_obrigatorios["pontuacao"]["pontuacao_efetivo_exercicio_minima"]}\" pontos de \"Efetivo exercício\"."

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_efetivo_exercicio\". Erro: ", e)
        raise

    else:
        # Retorno
        return pontuacao_efetivo_exercicio, pontuacao_afastamentos, None


def calcular_pontuacao_desempenho_atribuicoes():
    ... # To-do: Verificar como será realizada a pontuação do desempenho
        # Adicionar a pontuação no formulário (page), mapping e método


def calcular_pontuacao_aperfeicoamento(mapping: dict = APERFEICOAMENTOS, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, aperfeicoamentos = []):
    try:
        pontuacao_aperfeicoamento = 0
        minimo = str()

        # Separa apenas os aperfeiçoamentos com a carga horária mínima (por aperfeiçoamento)
        aperfeicoamentos = [aperfeicoamento for aperfeicoamento in aperfeicoamentos if float(aperfeicoamento["carga_horaria"]) >= req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_unico_minima"]]
        ch_total_aperfeicoamentos = sum(float(aperfeicoamento.get("carga_horaria")) for aperfeicoamento in aperfeicoamentos if float(aperfeicoamento.get("carga_horaria")) >= req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_unico_minima"])

        for aperfeicoamento in aperfeicoamentos:
            if float(aperfeicoamento["carga_horaria"]) >= req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_unico_minima"]:
                _pontuacao = float(aperfeicoamento["carga_horaria"]) * mapping["pontos"]
                aperfeicoamento["pontuacao"] = _pontuacao
                pontuacao_aperfeicoamento = pontuacao_aperfeicoamento + _pontuacao

        if ch_total_aperfeicoamentos < req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_ciclo_minima"]:
            minimo = minimo + f"Apenas \"{ch_total_aperfeicoamentos}\" horas cumpridas das \"{req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_ciclo_minima"]}\" horas exigidas. Cada \"Aperfeiçoamento\" deve possuir a carga horária mínima de \"{req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_unico_minima"]}\" horas para ser computado.<br>"

        match pontuacao_aperfeicoamento:
            case p if p < req_obrigatorios["pontuacao"]["pontuacao_aperfeicoamentos_minima"]:
                minimo = minimo + f"Apenas \"{pontuacao_aperfeicoamento}\" pontos realizados dos \"{req_obrigatorios["pontuacao"]["pontuacao_aperfeicoamentos_minima"]}\" pontos exigidos. Cada \"Aperfeiçoamento\" deve possuir a carga horária mínima de \"{req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_unico_minima"]}\" horas para ser computado."
            case p if p >= req_obrigatorios["pontuacao"]["pontuacao_aperfeicoamentos_maxima"]:
                return req_obrigatorios["pontuacao"]["pontuacao_aperfeicoamentos_maxima"], None if not minimo else minimo

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_aperfeicoamento\". Erro: ", e)
        raise

    else:
        # Retorno
        return pontuacao_aperfeicoamento, None if not minimo else minimo


def calcular_pontuacao_titulacoes(mapping: dict = TITULACOES, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, titulacoes = []):
    try:
        pontuacao_titulacao = 0

        for titulacao in titulacoes:
            # Calcula os pontos
            _pontuacao = mapping[titulacao["tipo_titulacao"]]
            titulacao["pontuacao"] = _pontuacao
            pontuacao_titulacao = pontuacao_titulacao + _pontuacao

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_titulacoes\". Erro: ", e)

    else:
        return pontuacao_titulacao

################################################################################################################
############################################# PONTUAÇÃO MENSAL #################################################
################################################################################################################

def calcular_pontuacao_cargo_comissao(mapping: dict = CARGO_EM_COMISSAO, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, cargos_comissao = []):
    try:
        pontuacao_cargo_comissao = 0

        if cargos_comissao:
            cargos_comissao = [cargo for cargo in cargos_comissao if cargo["situacao"] == "Incluso"]
            pontuacao_cargo_comissao = calcular_pontuacao_mensal(mapping=mapping, lista=cargos_comissao, keyword="simbolo")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_cargo_comissao\". Erro: ", e)
        raise

    else:
        return pontuacao_cargo_comissao


def calcular_pontuacao_fcs_grats(mapping: dict = FCS_GRATS, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, fcs_grats = []):
    try:
        pontuacao_fcs_grats = 0

        if fcs_grats:
            fcs_grats = [fc_grat for fc_grat in fcs_grats if fc_grat["situacao"] == "Incluso"]
            pontuacao_fcs_grats = calcular_pontuacao_mensal(mapping=mapping, lista=fcs_grats, keyword="valor")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_fcs_grats\". Erro: ", e)

    else:
        return pontuacao_fcs_grats


def calcular_pontuacao_funcao_designada(mapping: dict = FUNCAO_DESIGNADA, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, funcoes_designadas = []):
    try:
        pontuacao_funcao_designada = 0

        if funcoes_designadas:
            funcoes_designadas = [designada for designada in funcoes_designadas if designada["situacao"] == "Incluso"]
            pontuacao_funcao_designada = calcular_pontuacao_mensal(mapping=mapping, lista=funcoes_designadas, keyword="selecione")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_funcao_designada\". Erro: ", e)

    else:
        return pontuacao_funcao_designada


def calcular_pontuacao_agente(mapping: dict = AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, agentes = []):
    try:
        pontuacao_agente = 0

        if agentes:
            agentes = [agente for agente in agentes if agente["situacao"] == "Incluso"]
            pontuacao_agente = calcular_pontuacao_mensal(mapping=mapping, lista=agentes, keyword="faixa")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_agente\". Erro: ", e)

    else:
        return pontuacao_agente


def calcular_pontuacao_conselho(mapping: dict = CONSELHO_COMITE_CAMARA_COMISSAO_GRUPO, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, conselhos = []):
    try:
        pontuacao_conselho = 0

        if conselhos:
            conselhos = [conselho for conselho in conselhos if conselho["situacao"] == "Incluso"]
            pontuacao_conselho = calcular_pontuacao_mensal(mapping=mapping, lista=conselhos, keyword="selecione")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_conselho\". Erro: ", e)

    else:
        return pontuacao_conselho


def calcular_pontuacao_prioritaria(mapping: dict = PRIORITARIA, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, prioritarias = []):
    try:
        pontuacao_prioritaria = 0

        if prioritarias:
            prioritarias = [prioritaria for prioritaria in prioritarias if prioritaria["situacao"] == "Incluso"]
            pontuacao_prioritaria = calcular_pontuacao_mensal(mapping=mapping, lista=prioritarias, keyword="selecione")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_prioritaria\". Erro: ", e)

    else:
        return pontuacao_prioritaria

################################################################################################################
############################################ PONTUAÇÃO ÚNICA ###################################################
################################################################################################################

def calcular_pontuacao_issn(mapping: dict = ISSN, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, issns = []):
    try:
        pontuacao_issn = 0

        if issns:
            issns = [issn for issn in issns if issn["situacao"] == "Incluso"]
            pontuacao_issn = calcular_pontuacao_unica(mapping=mapping, lista=issns, keyword="faixa")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_issn\". Erro: ", e)

    else:
        return pontuacao_issn


def calcular_pontuacao_isbn(mapping: dict = ISBN, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, isbns = []):
    try:
        pontuacao_isbn = 0

        if isbns:
            isbns = [isbn for isbn in isbns if isbn["situacao"] == "Incluso"]
            pontuacao_isbn = calcular_pontuacao_unica(mapping=mapping, lista=isbns, keyword="faixa")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_isbn\". Erro: ", e)

    else:
        return pontuacao_isbn


def calcular_pontuacao_eventos(mapping: dict = EVENTOS_CIENTIFICOS, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, eventos = []):
    try:
        pontuacao_evento = 0

        if eventos:
            eventos = [evento for evento in eventos if evento["situacao"] == "Incluso"]
            pontuacao_evento = calcular_pontuacao_unica(mapping=mapping, lista=eventos, keyword="faixa")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_evento\". Erro: ", e)

    else:
        return pontuacao_evento


def calcular_pontuacao_cultivar(mapping: dict = PATENTE_CULTIVAR, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, cultivars = []):
    try:
        pontuacao_cultivar = 0

        if cultivars:
            cultivars = [cultivar for cultivar in cultivars if cultivar["situacao"] == "Incluso"]
            pontuacao_cultivar = calcular_pontuacao_unica(mapping=mapping, lista=cultivars, keyword="faixa")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_cultivar\". Erro: ", e)

    else:
        return pontuacao_cultivar


def calcular_pontuacao_doutoral(mapping: dict = POS_DOUTORAL_NO_ORGAO, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, doutorals = []):
    try:
        pontuacao_doutoral = 0

        if doutorals:
            doutorals = [doutoral for doutoral in doutorals if doutoral["situacao"] == "Incluso"]
            pontuacao_doutoral = calcular_pontuacao_unica(mapping=mapping, lista=doutorals, keyword="faixa")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_doutoral\". Erro: ", e)

    else:
        return pontuacao_doutoral