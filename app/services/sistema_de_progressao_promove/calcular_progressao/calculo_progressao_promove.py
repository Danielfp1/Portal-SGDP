import re
import copy
import logging
import calendar

from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from .mapping_calculo_progressao import *


def calcular_progressao(dados_form: dict):
    from .calcular_progressao_page import buscar_pontuacoes_titulacoes_assuncoes_service

    try:
        soma_titulacoes_carreira = 0
        soma_assuncoes_carreira = 0
        pontuacao_total = 0
        pontos_nivel = NIVEIS[dados_form["nivel_atual"]]

        pontuacao_carreira_titulacoes, pontuacao_carreira_assuncoes = buscar_pontuacoes_titulacoes_assuncoes_service(vinculo=dados_form["vinculo_servidor"])
        pontuacoes_excedentes_carreira = {"titulacoes_carreira": [], "assunsoes_carreira": []}

        req_nao_atingidos = list()
        minimo = None
        logs = dict()
        substituicao = [afastamento for afastamento in dados_form["afastamentos"] if afastamento.get("tipo_afastamento") == "Período de indicação de substituto (considerado apenas para as assunções de responsabilidades)"]
        dados_form["afastamentos"] = [afastamento for afastamento in dados_form["afastamentos"] if afastamento.get("tipo_afastamento") != "Período de indicação de substituto (considerado apenas para as assunções de responsabilidades)"]

        ################################################################################################################
        ########################################## EFETIVO EXERCÍCIO ###################################################
        ################################################################################################################

        # Busca as datas
        dt_inicio_pontos = validar_datas(dados_form["dt_inicio_pontos"])
        dt_fim_pontos = validar_datas()
        # Desconta os afastamentos registrados
        dias_descontados_afastamento = validar_efetivo_exercicio(dt_inicio_item=dt_inicio_pontos, dt_fim_item=dt_fim_pontos, afastamentos=dados_form["afastamentos"])
        _dt_fim_pontos = dt_fim_pontos + timedelta(days=1) if relativedelta((dt_fim_pontos + timedelta(days=1)), dt_inicio_pontos).days == 0 else dt_fim_pontos
        dt_fim_pontos_afastamentos_descontados = _dt_fim_pontos - timedelta(days=dias_descontados_afastamento)
        periodo_exercicio = relativedelta(dt_fim_pontos_afastamentos_descontados, dt_inicio_pontos)
        periodo_progressao = relativedelta(_dt_fim_pontos, dt_inicio_pontos)

        pontuacao_unica, pontuacao_unica_afastamentos, minimo = calcular_pontuacao_efetivo_exercicio(periodo_exercicio=periodo_exercicio, afastamentos=dados_form["afastamentos"])
        if minimo is not None:
            req_nao_atingidos.append({"requisito": "Efetivo exercício", "minimo": minimo})
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["efetivo_exercicio"] = {"dt_inicio_pontos": dados_form["dt_inicio_pontos"], "dt_fim_pontos": str(dt_fim_pontos), "periodo_progressao_anos": f"{periodo_progressao.years}", "periodo_progressao_meses": f"{periodo_progressao.months}", "periodo_progressao_dias": f"{periodo_progressao.days}", "periodo_efetivo_exercicio_anos": f"{periodo_exercicio.years}", "periodo_efetivo_exercicio_meses": f"{periodo_exercicio.months}", "periodo_efetivo_exercicio_dias": f"{periodo_exercicio.days}", "pontuacao_total": pontuacao_unica, "afastamentos_nao_considerados_efetivo_exercicio": dados_form.get("afastamentos", []), "periodos_substituido": substituicao}
        minimo = None

        ################################################################################################################
        ##################################### DESEMPENHO DE ATRIBUIÇÕES ################################################
        ################################################################################################################

        pontuacao_unica, detalhes, minimo = calcular_pontuacao_desempenho_atribuicoes(dt_inicio_pontos=dt_inicio_pontos, dt_fim_pontos=dt_fim_pontos, afastamentos=dados_form["afastamentos"])
        if minimo is not None:
            req_nao_atingidos.append({"requisito": "Desempenho", "minimo": minimo})
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["desempenho"] = {"pontuacao_total": pontuacao_unica, "detalhes_por_semestre": detalhes}

        ################################################################################################################
        ######################################### APERFEIÇOAMENTOS #####################################################
        ################################################################################################################

        pontuacao_unica, minimo = calcular_pontuacao_aperfeicoamento(pontuacao=pontuacao_total, aperfeicoamentos=dados_form["aperfeicoamentos"])
        if minimo is not None:
            req_nao_atingidos.append({"requisito": "Aperfeiçoamento", "minimo": minimo})
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["aperfeicoamentos"] = {"pontuacao_total": pontuacao_unica, "aperfeicoamentos": dados_form["aperfeicoamentos"]}

        ################################################################################################################
        ######################################## Titulações Acadêmicas #################################################
        ################################################################################################################
        pontuacao_unica = calcular_pontuacao_titulacoes(pontuacao=pontuacao_total, titulacoes=dados_form["titulacoes"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_titulacoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_TITULACOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["titulacoes_academicas"] = {"pontuacao_total": pontuacao_unica, "titulacoes": dados_form["titulacoes"]}
        pontuacoes_excedentes_carreira["titulacoes_carreira"].append({"titulacao_academica": pontuacao_excesso})
        soma_titulacoes_carreira = pontuacao_carreira_titulacoes + pontuacao_unica

        ################################################################################################################
        ########################################## ASSUNÇÕES MENSAIS ###################################################
        ################################################################################################################
        afastamentos = [*dados_form["afastamentos"], *substituicao]

        #=================================== Exercício de Cargo em Comissão ===========================================#
        pontuacao_unica = calcular_pontuacao_cargo_comissao(pontuacao=pontuacao_total, cargos_comissao=dados_form["cargo_comissao"], afastamentos=afastamentos, dt_inicio_pontos=dados_form["dt_inicio_pontos"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["cargo_em_comissao"] = {"pontuacao_total": pontuacao_unica, "cargos_em_comissao": dados_form["cargo_comissao"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"cargo_em_comissao": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        #============================ Exercício de Função Comissionada / Gratificada ==================================#
        pontuacao_unica = calcular_pontuacao_fcs_grats(pontuacao=pontuacao_total, fcs_grats=dados_form["fcs_grats"], afastamentos=afastamentos, dt_inicio_pontos=dados_form["dt_inicio_pontos"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["fcs_grats"] = {"pontuacao_total": pontuacao_unica, "fcs_grats": dados_form["fcs_grats"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"fcs_grats": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        #=================================== Exercício de Função Designada ============================================#
        pontuacao_unica = calcular_pontuacao_funcao_designada(pontuacao=pontuacao_total, funcoes_designadas=dados_form["funcao_designada"], afastamentos=afastamentos, dt_inicio_pontos=dados_form["dt_inicio_pontos"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["funcao_designada"] = {"pontuacao_total": pontuacao_unica, "funcoes_designada": dados_form["funcao_designada"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"funcao_designada": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        #================================ Atuação como Agente de Contratação ==========================================#
        pontuacao_unica = calcular_pontuacao_agente(pontuacao=pontuacao_total, agentes=dados_form["agente"], afastamentos=afastamentos, agentes_contratos = True, dt_inicio_pontos=dados_form["dt_inicio_pontos"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["agente_contratacao"] = {"pontuacao_total": pontuacao_unica, "atuacoes": dados_form["agente"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"agente_contratacao": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        #========================= Atuação como Gestor ou Fiscal de Contratos ou Convênios ============================#
        pontuacao_unica = calcular_pontuacao_agente(pontuacao=pontuacao_total, agentes=dados_form["gestor"], afastamentos=afastamentos, dt_inicio_pontos=dados_form["dt_inicio_pontos"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["gestor_fiscal"] = {"pontuacao_total": pontuacao_unica, "atuacoes": dados_form["gestor"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"gestor_fiscal": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        #=============== Atuação em Conselho, Comitê, Cãmara tècnica, Comissão ou Grupo de Trabalho ===================#
        pontuacao_unica = calcular_pontuacao_conselho(pontuacao=pontuacao_total, conselhos=dados_form["conselho"], afastamentos=afastamentos, dt_inicio_pontos=dados_form["dt_inicio_pontos"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["conselhos_comites"] = {"pontuacao_total": pontuacao_unica, "atuacoes": dados_form["conselho"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"conselhos_comites": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        #================================ Exercício em Atuação Prioritária ============================================#
        pontuacao_unica = calcular_pontuacao_prioritaria(pontuacao=pontuacao_total, prioritarias=dados_form["prioritarias"], afastamentos=afastamentos, dt_inicio_pontos=dados_form["dt_inicio_pontos"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["prioritarias"] = {"pontuacao_total": pontuacao_unica, "atuacoes": dados_form["prioritarias"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"prioritarias": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        ################################################################################################################
        ########################################## ASSUNÇÕES ÚNICAS ####################################################
        ################################################################################################################

        #======================== Publicação de Artigos ou Pesquisas Científicos com ISSN =============================#
        pontuacao_unica = calcular_pontuacao_issn(pontuacao=pontuacao_total, issns=dados_form["issn"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["publicacoes_issn"] = {"pontuacao_total": pontuacao_unica, "publicacoes": dados_form["issn"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"publicacoes_issn": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        #============================ Publicação de Livros com Corpo Editorial e ISBN =================================#
        pontuacao_unica = calcular_pontuacao_isbn(pontuacao=pontuacao_total, isbns=dados_form["isbn"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["publicacoes_isbn"] = {"pontuacao_total": pontuacao_unica, "publicacoes": dados_form["isbn"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"publicacoes_isbn": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        #============ Publicações de Artigos ou Pesquisas Científicas Aprovadas em Eventos Científicos ================#
        pontuacao_unica = calcular_pontuacao_eventos(pontuacao=pontuacao_total, eventos=dados_form["eventos"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["publicacoes_eventos"] = {"pontuacao_total": pontuacao_unica, "publicacoes": dados_form["eventos"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"publicacoes_eventos": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        #================================== Registro de Patente ou Cultivar ===========================================#
        pontuacao_unica = calcular_pontuacao_cultivar(pontuacao=pontuacao_total, cultivars=dados_form["cultivar"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["publicacoes_patente_cultivar"] = {"pontuacao_total": pontuacao_unica, "publicacoes": dados_form["cultivar"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"publicacoes_patente_cultivar": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        #============================= Estágio Pós-doutoral Desenvolvido no Órgão =====================================#
        pontuacao_unica = calcular_pontuacao_doutoral(pontuacao=pontuacao_total, doutorals=dados_form["doutoral"])
        pontuacao_unica, pontuacao_excesso = checar_pontuacao_carreira(pontuacao_unica=pontuacao_unica, pontuacao_carreira=pontuacao_carreira_assuncoes, pontuacao_carreira_limite=PONTUACAO_CARREIRA_LIMITE_ASSUNCOES)
        pontuacao_total = round(pontuacao_total + pontuacao_unica, 4)
        logs["estagio_pos_doutoral"] = {"pontuacao_total": pontuacao_unica, "atuacoes": dados_form["doutoral"]}
        pontuacoes_excedentes_carreira["assunsoes_carreira"].append({"estagio_pos_doutoral": pontuacao_excesso})
        soma_assuncoes_carreira = soma_assuncoes_carreira + pontuacao_unica

        ################################################################################################################
        ######################################## ADICIONA PRÓXIMO NÍVEL ################################################
        ################################################################################################################
        _niveis = [nivel for nivel in NIVEIS.keys()]
        dados_form["proximo_nivel"] = _niveis[_niveis.index(dados_form["nivel_atual"]) + 1] if dados_form["nivel_atual"] != "S" else dados_form["nivel_atual"]

        ################################################################################################################
        ################################# PONTUAÇÃO TOTAL E APOSENTADORIA ESPECIAL #####################################
        ################################################################################################################
        if dados_form.get("aposentadoria_especial") and (dados_form.get("aposentadoria_especial").lower() == "Possui direito".lower() or dados_form.get("aposentadoria_especial").lower() == "Não possui direito".lower()):
            dados_form["aposentadoria_especial"] = True if dados_form.get("aposentadoria_especial").lower() == "Possui direito".lower() else "Não possui direito"
        else:
            raise KeyError("Chave de \"Aposentadoria Especial\" enviada incorreta ou inválida.")

        ################################################################################################################
        ###################################### VALIDAÇÃO DA CONCOMITANTES ##############################################
        ################################################################################################################
        validar_assuncoes_concomitantes(
            cargo_em_comissao=logs.get("cargo_em_comissao"),
            fcs_grats=logs.get("fcs_grats"),
            funcao_designada=logs.get("funcao_designada"),
            agente_contratacao=logs.get("agente_contratacao"),
            gestor_fiscal=logs.get("gestor_fiscal"),
            conselhos_comites=logs.get("conselhos_comites")
        )

        ################################################################################################################
        ####################################### VALIDAÇÃO DA PROGRESSÃO ################################################
        ################################################################################################################
        soma_assuncoes_carreira = round(soma_assuncoes_carreira, 4) + pontuacao_carreira_assuncoes
        soma_titulacoes_carreira = round(soma_titulacoes_carreira, 4)

        meses_em_efetivo_exercicio = (periodo_exercicio.years * 12) + periodo_exercicio.months
        validacao = validar_progressao(pontuacao_total=pontuacao_total, meses_em_efetivo_exercicio=meses_em_efetivo_exercicio, aposentadoria_especial=dados_form["aposentadoria_especial"])

        if not validacao:
            # O break é para quebrar a linha no modal de avisos da página
            req_nao_atingidos.append({"requisito": "Pontuação / Tempo em Efetivo Exercício", "minimo": f"Apenas \"{meses_em_efetivo_exercicio} meses\" e \"{pontuacao_total} pontos\" realizados no ciclo de pelo menos:<br>A) {REQ_OBRIGATORIOS["intervalo"]["regular"]} meses e {REQ_OBRIGATORIOS["pontos"]["regular"]} pontos; ou<br>B) {REQ_OBRIGATORIOS["intervalo"]["aposentadoria_especial"]} meses e {REQ_OBRIGATORIOS["pontos"]["regular"]} pontos (Aposentadoria Especial); ou<br>C) {REQ_OBRIGATORIOS["intervalo"]["acumulo"]} meses e {REQ_OBRIGATORIOS["pontos"]["acumulo"]} pontos"})

        ################################################################################################################

        dados_form["pontuacao_total"] = pontuacao_total
        logs["progressao"] = {
            "nivel_atual": dados_form["nivel_atual"],
            "proximo_nivel": dados_form["proximo_nivel"],
            "pontuacao_total": pontuacao_total
        }

    except Exception as e:
        logging.error(f"Erro na execução de cálculo da pontuação. Erro: {e}")
        raise ArithmeticError(f"{e}")
    else:
        return pontuacao_total, req_nao_atingidos, logs, soma_titulacoes_carreira, soma_assuncoes_carreira, pontos_nivel


################################################################################################################
############################################## CALCULOS ########################################################
################################################################################################################


def calcular_pontuacao_efetivo_exercicio(mapping: dict = EFETIVO_EXERCICIO, req_obrigatorios: dict | float = REQ_OBRIGATORIOS, pontuacao: float = 0, periodo_exercicio: relativedelta = None, afastamentos = None) -> float:
    try:
        pontuacao_efetivo_exercicio = 0
        pontuacao_afastamentos = 0

        # Calcula os pontos
        pontuacao_mensal = ((periodo_exercicio.years * 12) + periodo_exercicio.months)
        pontuacao_mensal = round(pontuacao_mensal * mapping["mensal"], 4) if pontuacao_mensal > 0 else 0
        pontuacao_diaria = round(periodo_exercicio.days * mapping["diario"], 4) if periodo_exercicio.days > 0 else 0
        pontuacao_diaria = pontuacao_diaria if pontuacao_diaria < mapping["mensal"] else mapping["mensal"]

        pontuacao_efetivo_exercicio = round(max(0, pontuacao_mensal + pontuacao_diaria), 4)

        # Checa se atingiu os requisitos mínimos por ciclo
        if isinstance(req_obrigatorios, dict):
            if pontuacao_efetivo_exercicio < req_obrigatorios["pontuacao"]["pontuacao_efetivo_exercicio_minima"]:
                return pontuacao_efetivo_exercicio,  pontuacao_afastamentos, f"Apenas \"{round(pontuacao_efetivo_exercicio, 4)}\" pontos realizados da pontuação mínima de \"{req_obrigatorios["pontuacao"]["pontuacao_efetivo_exercicio_minima"]}\" pontos de \"Efetivo exercício\"."
        else:
            if pontuacao_efetivo_exercicio < req_obrigatorios:
                return pontuacao_efetivo_exercicio, pontuacao_afastamentos, f"Apenas \"{round(pontuacao_efetivo_exercicio, 4)}\" pontos realizados da pontuação mínima de \"{req_obrigatorios["pontuacao"]["pontuacao_efetivo_exercicio_minima"]}\" pontos de \"Efetivo exercício\"."

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_efetivo_exercicio\". Erro: ", e)
        raise

    else:
        # Retorno
        return pontuacao_efetivo_exercicio, pontuacao_afastamentos, None


def calcular_pontuacao_desempenho_atribuicoes(mapping: dict = DESEMPENHO_ATRIBUICOES, req_obrigatorios: dict | float = REQ_OBRIGATORIOS, pontuacao: float = 0, dt_inicio_pontos: relativedelta = None, dt_fim_pontos: relativedelta = None, afastamentos = None) -> float:
    try:
        semestres = dividir_em_semestres(dt_inicio=dt_inicio_pontos, dt_fim=dt_fim_pontos)
        pontuacao_desempenho = 0.0
        dados_desempenho = []
        minimo = ""
        n_semestre = 0

        if not semestres:
            return pontuacao_desempenho, dados_desempenho, None

        for semestre in semestres:
            desempenho = {"dt_inicio_semestre": semestre[0], "dt_fim_semestre": semestre[1]}
            dt_inicio_semestre = validar_datas(semestre[0])
            dt_fim_semestre = validar_datas(semestre[1])
            dias_descontados_afastamento = validar_efetivo_exercicio(dt_inicio_item=dt_inicio_semestre, dt_fim_item=dt_fim_semestre, item=desempenho, afastamentos=afastamentos)
            # dt_fim_semestre_descontado = dt_fim_semestre - timedelta(days=dias_descontados_afastamento)
            _dt_fim_semestre = dt_fim_semestre + timedelta(days=1) if relativedelta((dt_fim_semestre + timedelta(days=1)), dt_inicio_semestre).days == 0 else dt_fim_semestre

            # Calcula os pontos
            periodo_exercicio = relativedelta(_dt_fim_semestre, dt_inicio_semestre)
            pontuacao_mensal = (periodo_exercicio.years * 12) + periodo_exercicio.months
            pontuacao_mensal = round(max(0, pontuacao_mensal) * mapping["mensal"], 4)
            pontuacao_diaria = round(max(0, periodo_exercicio.days) * mapping["diaria"], 4)
            pontuacao_semestre = round(pontuacao_mensal + pontuacao_diaria, 4) if round(pontuacao_mensal + pontuacao_diaria, 4) <= 9.0 else 9.0

            # Temporário — pontuação padrão por semestre
            pontuacao_descontada = 0
            if dias_descontados_afastamento != 0:
                pontuacao_descontada = round(dias_descontados_afastamento * mapping["diaria"], 4)
                pontuacao_semestre = round(max(0, pontuacao_semestre - pontuacao_descontada), 4)
            # ==========================================
            # Caso passe da pontuação máxima por semestre seta a pontuação máxima
            if pontuacao_semestre > req_obrigatorios["pontuacao"]["pontuacao_desempenho_atribuicoes_maxima"]:
                pontuacao_semestre = 10.7
            desempenho["pontuacao"] = max(0, pontuacao_semestre)
            desempenho["dias_descontados_afastamento"] = dias_descontados_afastamento
            desempenho["pontuacao_descontada_afastamento"] = pontuacao_descontada
            dados_desempenho.append(desempenho)
            n_semestre = n_semestre + 1
            pontuacao_desempenho = round(pontuacao_desempenho + pontuacao_semestre, 4)

        if pontuacao_desempenho < req_obrigatorios["pontuacao"]["pontuacao_desempenho_atribuicoes_minima"]:
            minimo = minimo + f"Apenas \"{pontuacao_desempenho} pontos\" realizados no semestre de pelo menos \"{req_obrigatorios["pontuacao"]["pontuacao_desempenho_atribuicoes_minima"]} pontos.\" "
        if minimo:
            return pontuacao_desempenho, dados_desempenho, minimo

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_aperfeicoamento\". Erro: ", e)
        raise

    else:
        # Retorno
        return pontuacao_desempenho, dados_desempenho, None


def calcular_pontuacao_aperfeicoamento(mapping: dict = APERFEICOAMENTOS, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, aperfeicoamentos = []):
    try:
        pontuacao_aperfeicoamento = 0
        minimo = str()

        # Separa apenas os aperfeiçoamentos com a carga horária mínima (por aperfeiçoamento)
        aperfeicoamentos = [aperfeicoamento for aperfeicoamento in aperfeicoamentos if float(aperfeicoamento["carga_horaria"]) >= req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_unico_minima"]]
        ch_total_aperfeicoamentos = sum(float(aperfeicoamento.get("carga_horaria")) for aperfeicoamento in aperfeicoamentos if float(aperfeicoamento.get("carga_horaria")) >= req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_unico_minima"])

        dt_validacao_max = validar_datas()
        for aperfeicoamento in aperfeicoamentos:
            if not aperfeicoamento.get("dt_conclusao"):
                logging.error("Não encontrada a data de validação do aperfeiçoamento. Aperfeiçoamento: %s", aperfeicoamento)
                raise ValueError("Não encontrada a data de validação do aperfeiçoamento.")

            aperfeicoamento_dt_validacao = datetime.strptime(aperfeicoamento["dt_conclusao"], "%Y-%m-%d").date()
            if aperfeicoamento_dt_validacao > dt_validacao_max:
                aperfeicoamento["pontuacao"] = "Invalidado: Dt. validação maior que a data máxima da simulação."
                continue
            if float(aperfeicoamento["carga_horaria"]) >= req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_unico_minima"]:
                _pontuacao = max(0, round(float(aperfeicoamento["carga_horaria"]) * mapping["pontos"], 4))

                if round((pontuacao_aperfeicoamento + _pontuacao), 4) > req_obrigatorios["pontuacao"]["pontuacao_aperfeicoamentos_maxima"]:
                    _pontuacao = round(_pontuacao - (round(round((pontuacao_aperfeicoamento + _pontuacao), 4) - req_obrigatorios["pontuacao"]["pontuacao_aperfeicoamentos_maxima"], 4)), 4)

                aperfeicoamento["pontuacao"] = _pontuacao
                pontuacao_aperfeicoamento = round((pontuacao_aperfeicoamento + _pontuacao), 4)

        if ch_total_aperfeicoamentos < req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_ciclo_minima"]:
            minimo = minimo + f"Apenas \"{ch_total_aperfeicoamentos}\" horas cumpridas das \"{req_obrigatorios["aperfeicoamentos"]["ch_aperfeicoamentos_ciclo_minima"]}\" horas exigidas. "

        match pontuacao_aperfeicoamento:
            case p if p < req_obrigatorios["pontuacao"]["pontuacao_aperfeicoamentos_minima"]:
                minimo = minimo + f"Apenas \"{round(pontuacao_aperfeicoamento, 4)}\" pontos realizados dos \"{req_obrigatorios["pontuacao"]["pontuacao_aperfeicoamentos_minima"]}\" pontos exigidos."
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

        dt_validacao_max = validar_datas()
        for titulacao in titulacoes:
            if not titulacao.get("dt_conclusao"):
                logging.error("Não encontrada a data de validação da titulação. Titulação: %s", titulacao)
                raise ValueError("Não encontrada a data de validação do titulação.")

            titulacao["dt_conclusao"] = datetime.strptime(titulacao["dt_conclusao"], "%d/%m/%Y").date()
            if titulacao["dt_conclusao"] > dt_validacao_max:
                titulacao["pontuacao"] = "Invalidado: Dt. validação maior que a data máxima da simulação."
                continue

            # Calcula os pontos
            _pontuacao = mapping[titulacao["tipo_titulacao"]]
            titulacao["dt_conclusao"] = str(titulacao["dt_conclusao"])
            titulacao["pontuacao"] = _pontuacao
            pontuacao_titulacao = pontuacao_titulacao + _pontuacao

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_titulacoes\". Erro: ", e)

    else:
        return pontuacao_titulacao


################################################################################################################
############################################# PONTUAÇÃO MENSAL #################################################
################################################################################################################


def calcular_pontuacao_cargo_comissao(mapping: dict = CARGO_EM_COMISSAO, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, cargos_comissao: list = [], afastamentos: list = [], dt_inicio_pontos: str = ""):
    try:
        if not dt_inicio_pontos:
            logging.error(f"Erro Service: calcular_pontuacao_cargo_comissao. Erro: Não foi possível identificar a data de ínicio dos pontos do acelerador. Data de ínicio: {dt_inicio_pontos}")
            raise ValueError("Não foi possível identificar a data de ínicio dos pontos do acelerador.")

        pontuacao_cargo_comissao = 0

        if cargos_comissao:
            cargos_comissao = [cargo for cargo in cargos_comissao if cargo["situacao"] == "Incluso"]
            pontuacao_cargo_comissao = calcular_pontuacao_mensal(mapping=mapping, lista=cargos_comissao, keyword="simbolo", afastamentos=afastamentos, dt_inicio_pontos=dt_inicio_pontos, tipo_validacao="comissionada")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_cargo_comissao\". Erro: ", e)
        raise

    else:
        return pontuacao_cargo_comissao


def calcular_pontuacao_fcs_grats(mapping: dict = FCS_GRATS, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, fcs_grats = [], afastamentos: list = [], dt_inicio_pontos: str = ""):
    try:
        if not dt_inicio_pontos:
            logging.error(f"Erro Service: calcular_pontuacao_cargo_comissao. Erro: Não foi possível identificar a data de ínicio dos pontos do acelerador. Data de ínicio: {dt_inicio_pontos}")
            raise ValueError("Não foi possível identificar a data de ínicio dos pontos do acelerador.")

        pontuacao_fcs_grats = 0

        if fcs_grats:
            fcs_grats = [fc_grat for fc_grat in fcs_grats if fc_grat["situacao"] == "Incluso"]
            pontuacao_fcs_grats = calcular_pontuacao_mensal(mapping=mapping, lista=fcs_grats, keyword="valor", afastamentos=afastamentos, dt_inicio_pontos=dt_inicio_pontos, tipo_validacao="comissionada")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_fcs_grats\". Erro: ", e)

    else:
        return pontuacao_fcs_grats


def calcular_pontuacao_funcao_designada(mapping: dict = FUNCAO_DESIGNADA, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, funcoes_designadas = [], afastamentos: list = [], dt_inicio_pontos: str = ""):
    try:
        if not dt_inicio_pontos:
            logging.error(f"Erro Service: calcular_pontuacao_cargo_comissao. Erro: Não foi possível identificar a data de ínicio dos pontos do acelerador. Data de ínicio: {dt_inicio_pontos}")
            raise ValueError("Não foi possível identificar a data de ínicio dos pontos do acelerador.")

        pontuacao_funcao_designada = 0

        if funcoes_designadas:
            funcoes_designadas = [designada for designada in funcoes_designadas if designada["situacao"] == "Incluso"]
            pontuacao_funcao_designada = calcular_pontuacao_mensal(mapping=mapping, lista=funcoes_designadas, keyword="selecione", afastamentos=afastamentos, dt_inicio_pontos=dt_inicio_pontos)

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_funcao_designada\". Erro: ", e)

    else:
        return pontuacao_funcao_designada


def calcular_pontuacao_agente(mapping: dict = AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, agentes = [], afastamentos: list = [], agentes_contratos: bool = False, dt_inicio_pontos: str = ""):
    try:
        if not dt_inicio_pontos:
            logging.error(f"Erro Service: calcular_pontuacao_cargo_comissao. Erro: Não foi possível identificar a data de ínicio dos pontos do acelerador. Data de ínicio: {dt_inicio_pontos}")
            raise ValueError("Não foi possível identificar a data de ínicio dos pontos do acelerador.")

        pontuacao_agente = 0
        dt_inicio_pontos = converter_dt_str_date(data=dt_inicio_pontos)
        if agentes:
            agentes = [agente for agente in agentes if agente["situacao"] == "Incluso"]

            for index, item in enumerate(agentes):
                if agentes_contratos:
                    agentes[index]["qt_processos"] = int(agentes[index]["qt_processos"])
                    if agentes[index]["qt_processos"] <= 0:
                        continue
                    agentes[index]["faixa"] = FAIXAS[item["qt_processos"]] if item["qt_processos"] in FAIXAS.keys() else "I"
                if not item["dt_fim"] and item["sem_dt_fim"] == "Marcado Sem Data Fim":
                    # Busca as datas
                    dt_inicio_item = validar_datas(item["dt_inicio"])
                    dt_inicio_item = validar_dt_inicio(dt_inicio_item=dt_inicio_item)
                    dt_fim_item = validar_datas()
                    agentes[index]["dt_fim"] = datetime.strftime(dt_fim_item, "%Y-%m-%d")

                    # Desconta os afastamentos registrados
                    dias_descontados_afastamento = validar_efetivo_exercicio(dt_inicio_item=dt_inicio_item, dt_fim_item=dt_fim_item, afastamentos=afastamentos, item=item)
                    if relativedelta((dt_fim_item + timedelta(days=1)), dt_inicio_item).days == 0:
                        dt_fim_item = dt_fim_item + timedelta(days=1)
                        inclusive = 0
                    else:
                        inclusive = 1
                    dt_fim_item = dt_fim_item - timedelta(days=dias_descontados_afastamento)
                    periodo_item = relativedelta(dt_fim_item, dt_inicio_item)

                    # Calcula os pontos
                    pontuacao_mensal = ((periodo_item.years * 12) + periodo_item.months)
                    pontuacao_mensal = round(pontuacao_mensal * mapping[item["faixa"]], 4) if pontuacao_mensal > 0 else 0
                    if periodo_item.days + inclusive >= 15:
                        pontuacao_mensal = round(pontuacao_mensal + mapping[item["faixa"]], 4)
                    item["pontuacao"] = pontuacao_mensal
                    pontuacao_agente = round(pontuacao_agente + pontuacao_mensal, 4)
                elif item["dt_inicio"] and item["dt_fim"]:
                    # Busca as datas
                    dt_inicio_item = validar_datas(item["dt_inicio"])
                    dt_inicio_item = validar_dt_inicio(dt_inicio_item=dt_inicio_item)
                    dt_fim_item = validar_datas(item["dt_fim"])

                    # Desconta os afastamentos registrados
                    dias_descontados_afastamento = validar_efetivo_exercicio(dt_inicio_item=dt_inicio_item, dt_fim_item=dt_fim_item, afastamentos=afastamentos, item=item)
                    if relativedelta((dt_fim_item + timedelta(days=1)), dt_inicio_item).days == 0:
                        dt_fim_item = dt_fim_item + timedelta(days=1)
                        inclusive = 0
                    else: 
                        inclusive = 1
                    dt_fim_item = dt_fim_item - timedelta(days=dias_descontados_afastamento)
                    periodo_item = relativedelta(dt_fim_item, dt_inicio_item)

                    # Calcula os pontos
                    pontuacao_mensal = ((periodo_item.years * 12) + periodo_item.months)
                    pontuacao_mensal = round(pontuacao_mensal * mapping[item["faixa"]], 4) if pontuacao_mensal > 0 else 0
                    if periodo_item.days + inclusive >= 15:
                        pontuacao_mensal = round(pontuacao_mensal + mapping[item["faixa"]], 4)
                    item["pontuacao"] = pontuacao_mensal
                    pontuacao_agente = round(pontuacao_agente + pontuacao_mensal, 4)

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_agente\". Erro: ", e)

    else:
        return pontuacao_agente


def calcular_pontuacao_conselho(mapping: dict = CONSELHO_COMITE_CAMARA_COMISSAO_GRUPO, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, conselhos = [], afastamentos: list = [], dt_inicio_pontos: str = ""):
    try:
        if not dt_inicio_pontos:
            logging.error(f"Erro Service: calcular_pontuacao_cargo_comissao. Erro: Não foi possível identificar a data de ínicio dos pontos do acelerador. Data de ínicio: {dt_inicio_pontos}")
            raise ValueError("Não foi possível identificar a data de ínicio dos pontos do acelerador.")

        pontuacao_conselho = 0

        if conselhos:
            conselhos = [conselho for conselho in conselhos if conselho["situacao"] == "Incluso"]
            pontuacao_conselho = calcular_pontuacao_mensal(mapping=mapping, lista=conselhos, keyword="selecione", afastamentos=afastamentos, dt_inicio_pontos=dt_inicio_pontos, tipo_validacao="conselho_prioritaria")

    except Exception as e:
        logging.error("Erro \"calcular_pontuacao_conselho\". Erro: ", e)

    else:
        return pontuacao_conselho


def calcular_pontuacao_prioritaria(mapping: dict = PRIORITARIA, req_obrigatorios: dict = REQ_OBRIGATORIOS, pontuacao: float = 0, prioritarias = [], afastamentos: list = [], dt_inicio_pontos: str = ""):
    try:
        if not dt_inicio_pontos:
            logging.error(f"Erro Service: calcular_pontuacao_cargo_comissao. Erro: Não foi possível identificar a data de ínicio dos pontos do acelerador. Data de ínicio: {dt_inicio_pontos}")
            raise ValueError("Não foi possível identificar a data de ínicio dos pontos do acelerador.")

        pontuacao_prioritaria = 0

        if prioritarias:
            prioritarias = [prioritaria for prioritaria in prioritarias if prioritaria["situacao"] == "Incluso"]
            pontuacao_prioritaria = calcular_pontuacao_mensal(mapping=mapping, lista=prioritarias, keyword="selecione", afastamentos=afastamentos, dt_inicio_pontos=dt_inicio_pontos, tipo_validacao="conselho_prioritaria")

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


################################################################################################################
################################################# UTILS ########################################################
################################################################################################################


def validar_datas(data: str = None) -> datetime.date:
    dia_atual = datetime.today().date()

    if data is None:
        return dia_atual.replace(day=1) - relativedelta(days=1)
    else:
        data = converter_dt_str_date(data=data)

        if data > dia_atual:
            logging.error("Dado de \"Data Fim\" inserido inválido ou incorreto. Data inserida: \"%s\"; Data atual: \"%s\"", data, dia_atual)
            raise KeyError("Dado de \"Data Fim\" inserido inválido ou incorreto.")

        if data.year == dia_atual.year and data.month == dia_atual.month:
            return data.replace(day=1) - relativedelta(days=1)
    return data


def converter_dt_str_date(data: str) -> datetime.date:
    try:
        data = data.replace("/", "-")
        try:
            data = datetime.strptime(data, "%d-%m-%Y").date()

        except Exception as e:
            if isinstance(e, ValueError):
                data = datetime.strptime(data, "%Y-%m-%d").date()
            else: raise
        return data
    except Exception as e:
        logging.error(f"Erro Service: converter_dt_str_date. Erro na conversão de datas de string para datetime.date. Data inserida: {data}")
        raise TypeError("Não foi possível determinar a data para a conversão.")


def calcular_pontuacao_mensal(mapping: dict = {}, lista: list = [], keyword: str = "", afastamentos: list = [], dt_inicio_pontos: str = "", tipo_validacao: str = None) -> float:
    try:
        if not keyword:
            raise ValueError(f"Keyword da ocorrência para a validação dos pontos não especificado ou inválido. Keyword: {keyword}.")
        elif not mapping:
            raise ValueError(f"Mapping da ocorrência para a validação dos pontos não especificado ou inválido. Mapping: {mapping}.")
        elif not dt_inicio_pontos:
            raise ValueError(f"Não foi possível identificar a data de ínicio dos pontos do acelerador para o cálculo da pontuação mensal. Data informada: {dt_inicio_pontos}.")

        pontuacao_item = 0
        dt_inicio_pontos = converter_dt_str_date(data=dt_inicio_pontos)
        for index, item in enumerate(lista):
            if (not item.get("dt_fim") or not item.get("dt_fim_calc")) and item.get("sem_dt_fim") == "Marcado Sem Data Fim":
                # Busca as datas
                dt_inicio_item = validar_datas(item["dt_inicio"])
                dt_inicio_ajustado = validar_dt_inicio(dt_inicio_item=dt_inicio_item, tipo_validacao=tipo_validacao)
                dt_fim_item = validar_datas()
                if "dt_fim_calc" in item.keys():
                    lista[index]["dt_fim_calc"] = datetime.strftime(dt_fim_item, "%Y-%m-%d")
                else:
                    lista[index]["dt_fim"] = datetime.strftime(dt_fim_item, "%Y-%m-%d")

                # Desconta os afastamentos registrados
                dias_descontados_afastamento = validar_efetivo_exercicio(dt_inicio_item=dt_inicio_ajustado, dt_fim_item=dt_fim_item, afastamentos=afastamentos, item=item)
                if relativedelta((dt_fim_item + timedelta(days=1)), dt_inicio_ajustado).days == 0:
                    dt_fim_item = dt_fim_item + timedelta(days=1)
                    inclusive = 0
                else:
                    inclusive = 1
                dt_fim_item = dt_fim_item - timedelta(days=dias_descontados_afastamento)
                periodo_item = relativedelta(dt_fim_item, dt_inicio_ajustado)

                # Calcula os pontos
                pontuacao_mensal = ((periodo_item.years * 12) + periodo_item.months)
                pontuacao_mensal = round(pontuacao_mensal * mapping[item[keyword]], 4) if pontuacao_mensal > 0 else 0
                pontuacao_diaria = round((periodo_item.days + inclusive) * round((mapping[item[keyword]] / 30), 4), 4) if periodo_item.days > 0 else 0
                pontuacao_diaria = pontuacao_diaria if pontuacao_diaria < mapping[item[keyword]] else mapping[item[keyword]]
                pontuacao_total_item = round(max(0, pontuacao_mensal + pontuacao_diaria), 4)
                item["pontuacao"] = pontuacao_total_item
                item["dt_inicio_considerada"] = str(dt_inicio_ajustado)
                pontuacao_item = round(pontuacao_item + pontuacao_total_item, 4)

            elif not item.get("sem_dt_fim") and (item.get("dt_fim") or item.get("dt_fim_calc")):
                # Busca as datas
                dt_inicio_item = validar_datas(item["dt_inicio"])
                dt_inicio_ajustado = validar_dt_inicio(dt_inicio_item=dt_inicio_item, tipo_validacao=tipo_validacao)
                dt_fim_item = validar_datas(item["dt_fim_calc"]) if item.get("dt_fim_calc") else validar_datas(item["dt_fim"])

                # Desconta os afastamentos registrados
                dias_descontados_afastamento = validar_efetivo_exercicio(dt_inicio_item=dt_inicio_ajustado, dt_fim_item=dt_fim_item, afastamentos=afastamentos, item=item)
                if relativedelta((dt_fim_item + timedelta(days=1)), dt_inicio_ajustado).days == 0:
                    dt_fim_item = dt_fim_item + timedelta(days=1)
                    inclusive = 0
                else:
                    inclusive = 1
                dt_fim_item = dt_fim_item - timedelta(days=dias_descontados_afastamento)
                periodo_item = relativedelta(dt_fim_item, dt_inicio_ajustado)

                # Calcula os pontos
                pontuacao_mensal = ((periodo_item.years * 12) + periodo_item.months)
                pontuacao_mensal = round(pontuacao_mensal * mapping[item[keyword]], 4) if pontuacao_mensal > 0 else 0
                pontuacao_diaria = round((periodo_item.days + inclusive) * round((mapping[item[keyword]] / 30), 4), 4) if periodo_item.days > 0 else 0
                pontuacao_diaria = pontuacao_diaria if pontuacao_diaria < mapping[item[keyword]] else mapping[item[keyword]]
                pontuacao_total_item = round(max(0, pontuacao_mensal + pontuacao_diaria), 4)
                item["pontuacao"] = pontuacao_total_item
                item["dt_inicio_considerada"] = str(dt_inicio_ajustado)
                pontuacao_item = round(pontuacao_item + pontuacao_total_item, 4)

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

        # dt_validacao_max = validar_datas()
        for item in lista:
            # if not item.get("dt_validacao"):
                # logging.error("Não encontrada a data de validação. Item com erro: %s", item)
                # raise ValueError("Não encontrada a data de validação do item.")

            # if datetime.strptime(item["dt_validacao"], "%Y-%m-%d").date() > dt_validacao_max:
                # item["pontuacao"] = "Invalidado: Dt. validação maior que a data máxima da simulação."
                # continue

            pontuacao = mapping[item[keyword]]
            item["pontuacao"] = pontuacao
            pontuacao_item = round(pontuacao_item + pontuacao, 4)

    except Exception:
        raise
    else:
        return pontuacao_item


def validar_progressao(pontuacao_total: float, meses_em_efetivo_exercicio: int, aposentadoria_especial: bool) -> bool:
    # Aconta por acumulo de pontos de 2 niveis; pelo menos 12 meses
    if pontuacao_total >= REQ_OBRIGATORIOS["pontos"]["acumulo"] and meses_em_efetivo_exercicio >= REQ_OBRIGATORIOS["intervalo"]["acumulo"]:
        return True
    # Aconta por aposentadoria especial; pelo menos 15 meses e 48 pontos
    if aposentadoria_especial:
        if meses_em_efetivo_exercicio >= REQ_OBRIGATORIOS["intervalo"]["aposentadoria_especial"] and pontuacao_total >= REQ_OBRIGATORIOS["pontos"]["regular"]:
            return True
    # Aconta por casos regulares; pelo menos 18 meses e 48 pontos
    else: 
        if meses_em_efetivo_exercicio >= REQ_OBRIGATORIOS["intervalo"]["regular"] and pontuacao_total >= REQ_OBRIGATORIOS["pontos"]["regular"]:
            return True
    return False


def dividir_em_semestres(dt_inicio, dt_fim):
    # start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
    # end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
    
    semestres = []
    inicio_atual = dt_inicio
    
    while inicio_atual < dt_fim:
        fim_atual = inicio_atual + relativedelta(months=6) + relativedelta(days=-1)
        
        if fim_atual > dt_fim:
            fim_atual = dt_fim
            
        semestres.append([inicio_atual.strftime("%d-%m-%Y"), fim_atual.strftime("%d-%m-%Y")])
        
        inicio_atual = inicio_atual + relativedelta(months=6)

    return semestres


def checar_pontuacao_carreira(pontuacao_unica: float, pontuacao_carreira: float, pontuacao_carreira_limite: float | int):
    pontuacao_excesso = 0
    pontuacao_unica = round(pontuacao_unica, 4)
    sum_unica_carreira = round(pontuacao_unica + pontuacao_carreira, 4) 
    if sum_unica_carreira > pontuacao_carreira_limite:
        pontuacao_excesso = max(0, sum_unica_carreira - pontuacao_carreira_limite)
        pontuacao_unica = max(0, pontuacao_unica - pontuacao_excesso)
    return pontuacao_unica, pontuacao_excesso


def validar_dt_inicio(dt_inicio_item: datetime.date, tipo_validacao: str = None) -> datetime.date:
    match tipo_validacao:
        case "comissionada":
            DATA_COMISSIONADAS = datetime.strptime("01-01-2019", "%d-%m-%Y").date()
            if dt_inicio_item < DATA_COMISSIONADAS:
                return DATA_COMISSIONADAS
            else: return dt_inicio_item
        case "conselho_prioritaria":
            DATA_CONSELHOS = datetime.strptime("22-10-2025", "%d-%m-%Y").date()
            if dt_inicio_item < DATA_CONSELHOS:
                return DATA_CONSELHOS
            else: return dt_inicio_item
        case _:
            return dt_inicio_item


def validar_efetivo_exercicio(dt_inicio_item: datetime.date, dt_fim_item: datetime.date, afastamentos: list, item = None, inclusivo: bool = True, key_afastamentos: bool = True):
    dias_descontados = 0

    for afastamento in afastamentos:
        dt_inicio_afastamento = validar_datas(afastamento["dt_inicio"])
        dt_fim_afastamento = validar_datas(afastamento["dt_fim"])
        if dt_fim_afastamento < dt_inicio_item or dt_inicio_afastamento > dt_fim_item:
            continue

        overlap_inicio = max(dt_inicio_item, dt_inicio_afastamento)
        overlap_fim = min(dt_fim_item, dt_fim_afastamento)
        dias_descontados = dias_descontados + (overlap_fim - overlap_inicio).days

        if inclusivo:
            dias_descontados = dias_descontados + 1
            if item:
                if key_afastamentos:
                    item["afastamentos"] = {"afastamento": afastamento, "dias_descontados": dias_descontados}
                else:
                    item["pontuacao_invalidada"] = {"concomitante": afastamento, "dias_descontados": dias_descontados}

    return dias_descontados


def validar_assuncoes_concomitantes(cargo_em_comissao: dict, fcs_grats: dict, funcao_designada: dict, agente_contratacao: dict, gestor_fiscal: dict, conselhos_comites: dict):
    try:
        # ========================================================================== #
        # cargo_em_comissao, fcs_grats, funcao_designada -> nenhum concomitante
        # ========================================================================== #
        nenhuma_concomitancia_shared(atuacoes_01=cargo_em_comissao.get("cargos_em_comissao"), tipo_atuacoes_01="simbolo", atuacoes_02=fcs_grats.get("fcs_grats"), tipo_atuacoes_02="valor", atuacoes_03=funcao_designada.get("funcoes_designada"), tipo_atuacoes_03="selecione")

        # =========================================================================================================== #
        # fcs_grats da REDECON -> nenhum concomitante com agente_contratacao, gestor_fiscal
        # =========================================================================================================== #
        redecon = list()
        for fc_redecon in fcs_grats.get("fcs_grats"):
            if fc_redecon.get("fcrg_grg_redecon") == "Sim":
                item = fc_redecon
                item["rate"] = FCS_GRATS[item["valor"]]
                redecon.append(item)

        agente_contratacao_copy = copy.deepcopy(agente_contratacao.get("atuacoes"))
        for atuacao in agente_contratacao_copy:
            atuacao["rate"] = AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS[atuacao["faixa"]]

        gestor_fiscal_copy = copy.deepcopy(gestor_fiscal.get("atuacoes"))
        for atuacao in gestor_fiscal_copy:
            atuacao["rate"] = AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS[atuacao["faixa"]]

        response = nenhuma_concomitancia_redecon(fcs_grats_redecon=redecon, agente_contratacao=agente_contratacao_copy, gestor_fiscal=gestor_fiscal_copy)

        redecon = {item["id"]: item for item in redecon}
        for ui, _ in enumerate(fcs_grats.get("fcs_grats")):
            if fcs_grats.get("fcs_grats")[ui]["id"] not in redecon.keys():
                continue
            fcs_grats.get("fcs_grats")[ui]["pontuacao"] = redecon[fcs_grats.get("fcs_grats")[ui]["id"]]["pontuacao_final"]

        agente_contratacao_copy = {item["id"]: item for item in agente_contratacao_copy}
        for ui, _ in enumerate(agente_contratacao.get("atuacoes")):
            if agente_contratacao.get("atuacoes")[ui]["id"] not in agente_contratacao_copy.keys():
                continue
            agente_contratacao.get("atuacoes")[ui]["pontuacao"] = agente_contratacao_copy[agente_contratacao.get("atuacoes")[ui]["id"]]["pontuacao_final"]

        gestor_fiscal_copy = {item["id"]: item for item in gestor_fiscal_copy}
        for ui, _ in enumerate(gestor_fiscal.get("atuacoes")):
            if gestor_fiscal.get("atuacoes")[ui]["id"] not in gestor_fiscal_copy.keys():
                continue
            gestor_fiscal.get("atuacoes")[ui]["pontuacao"] = gestor_fiscal_copy[gestor_fiscal.get("atuacoes")[ui]["id"]]["pontuacao_final"]

        # ===================================================================================== #
        # agente_contratacao, gestor_fiscal -> Apenas uma concomitante com conselhos_comites
        # ===================================================================================== #

    except Exception as e:
        logging.error("Erro Service: validar_assuncoes_concomitantes. Erro: Não foi possível validar as pontuações de assunções mensais com possíveis casos de concomitância. Erro: %s", e)
        raise
    else:
        # Exercício de cargo em comissão
        count = 0
        for cargo in cargo_em_comissao.get("cargos_em_comissao"):
            count = round((count + cargo.get("pontuacao")), 4)
        cargo_em_comissao["pontuacao_total"] = count
        count = 0

        # Exercício de função comissionada / gratificada
        for fc_grat in fcs_grats.get("fcs_grats"):
            count = round((count + fc_grat.get("pontuacao")), 4)
        fcs_grats["pontuacao_total"] = count
        count = 0

        # Exercício de função designada
        for designada in funcao_designada.get("funcoes_designada"):
            count = round((count + designada.get("pontuacao")), 4)
        funcao_designada["pontuacao_total"] = count
        count = 0

        # Atuação como agente de contratação
        for atuacao in agente_contratacao.get("atuacoes"):
            count = round((count + atuacao.get("pontuacao")), 4)
        agente_contratacao["pontuacao_total"] = count
        count = 0

        # Atuação como gestor ou fiscal de contratos ou convênios
        for atuacao in gestor_fiscal.get("atuacoes"):
            count = round((count + atuacao.get("pontuacao")), 4)
        gestor_fiscal["pontuacao_total"] = count
        count = 0

        print()


def calcular_pontuacao_periodo(start_date: datetime.date, end_date: datetime.date, monthly_rate: float, agente_gestor: dict = None):
    try:
        if agente_gestor and relativedelta(validar_datas(agente_gestor.get("dt_fim")), validar_datas(agente_gestor.get("dt_inicio"))).days < 14:
            return 0

        if relativedelta(end_date + timedelta(days=1), start_date).days == 0:
            delta = relativedelta(end_date + timedelta(days=1), start_date)  
            inclusive = 0
        else:
            delta = relativedelta(end_date, start_date)
            inclusive = 1

        # Calcula os pontos
        pontuacao_mensal = ((delta.years * 12) + delta.months)
        pontuacao_mensal = round(pontuacao_mensal * monthly_rate, 4) if pontuacao_mensal > 0 else 0
        pontuacao_diaria = round((delta.days + inclusive) * round((monthly_rate / 30), 4), 4) if delta.days > 0 else 0
        pontuacao_diaria = pontuacao_diaria if pontuacao_diaria < monthly_rate else monthly_rate
        pontuacao_total = round(max(0, pontuacao_mensal + pontuacao_diaria), 4)
    
    except Exception as e:
        logging.error("Erro Service: calcular_pontuacao_periodo. Erro: Não foi possível calcular a pontuação mensal do período inserido do overlap. Erro: %s", e)
        raise
    else:
        return pontuacao_total


def nenhuma_concomitancia_shared(atuacoes_01: dict, tipo_atuacoes_01: str, atuacoes_02: str, tipo_atuacoes_02: str, atuacoes_03: str, tipo_atuacoes_03: str):
    try:
        copy_atuacoes_01 = copy.deepcopy(atuacoes_01)
        copy_atuacoes_02 = copy.deepcopy(atuacoes_02)
        copy_atuacoes_03 = copy.deepcopy(atuacoes_03)
        lista_checar_concomitantes_shared = list()

        for item in copy_atuacoes_01:
            # Caso o item já tenha sido zerado por concomitância não permite zerar a atuação
            if not item.get("pontuacao"):
                continue
            item["id"] = str(item["id"]) + f"_{tipo_atuacoes_01}"
            lista_checar_concomitantes_shared.append(item)

        for item in copy_atuacoes_02:
            if not item.get("pontuacao"):
                continue
            item["id"] = str(item["id"]) + f"_{tipo_atuacoes_02}"
            lista_checar_concomitantes_shared.append(item)

        for item in copy_atuacoes_03:
            if not item.get("pontuacao"):
                continue
            item["id"] = str(item["id"]) + f"_{tipo_atuacoes_03}"
            lista_checar_concomitantes_shared.append(item)

        response = nenhuma_concomitancia_self(raw_items=lista_checar_concomitantes_shared, mapping_tipo="", mapping="", self=False)
        for i, item in enumerate(lista_checar_concomitantes_shared):
            _tipo = re.search(r"_(.*)", item["id"]).group().replace("_", "")
            if _tipo == tipo_atuacoes_01:
                for ui, atuacao in enumerate(atuacoes_01):
                    if atuacao.get("id") == int(re.match(r"^(\d+)_", item["id"]).group(1)):
                        atuacoes_01[ui]["pontuacao"] = response[i]
            elif _tipo == tipo_atuacoes_02:
                for ui, atuacao in enumerate(atuacoes_02):
                    if atuacao.get("id") == int(re.match(r"^(\d+)_", item["id"]).group(1)):
                        atuacoes_02[ui]["pontuacao"] = response[i]
            elif _tipo == tipo_atuacoes_03:
                for ui, atuacao in enumerate(atuacoes_03):
                    if atuacao.get("id") == int(re.match(r"^(\d+)_", item["id"]).group(1)):
                        atuacoes_03[ui]["pontuacao"] = response[i]

    except Exception as e:
        logging.error("Erro Service: nenhuma_concomitancia_shared. Erro: Não foi possível discriminar os períodos de concomitância. Erro: %s", e)
        raise


def nenhuma_concomitancia_self(raw_items, mapping_tipo, mapping, self = True):
    items = []
    for idx, item in enumerate(raw_items):
        rate = None
        _tipo = mapping_tipo if self else re.search(r"_(.*)", item["id"]).group(1)
        match _tipo:
            case "simbolo":
                mapping = CARGO_EM_COMISSAO
            case "valor":
                mapping = FCS_GRATS
            case "selecione":
                mapping = FUNCAO_DESIGNADA
            case x if x in ("gestor", "agente"):
                rate = AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS[item["faixa"]]
                _tipo = "faixa"

        tipo = item[_tipo]
        dt_inicio = validar_datas(item["dt_inicio_considerada"]) if item.get("dt_inicio_considerada") else validar_datas(item["dt_inicio"])
        dt_fim = validar_datas(item["dt_fim_calc"]) if item.get("dt_fim_calc") else validar_datas(item["dt_fim"])
        rate = mapping[tipo] if rate is None else rate
        base_points = calcular_pontuacao_periodo(dt_inicio, dt_fim, rate)
        
        items.append({
            "id": idx,
            "tipo": tipo,
            "dt_inicio": dt_inicio,
            "dt_fim": dt_fim,
            "rate": rate,
            "score": rate, # Priority criteria (highest score chosen)
            "total_points": base_points,
            "pontuacao_final": 0.0
        })

    # Sort items by score descending (highest priority first)
    # If scores match, longer duration or original order can break ties
    sorted_items = sorted(items, key=lambda x: (x["score"], x["total_points"]), reverse=True)

    claimed_intervals = []

    for item in sorted_items:
        _dt_inicio = item["dt_inicio_considerada"] if item.get("dt_inicio_considerada") else item["dt_inicio"]
        _dt_fim = item["dt_fim_calc"] if item.get("dt_fim_calc") else item["dt_fim"]
        current_ranges = [(_dt_inicio, _dt_fim)]
        
        # Subtract already claimed periods belonging to higher-priority items
        for claimed_start, claimed_end in claimed_intervals:
            next_ranges = []
            for start, end in current_ranges:
                overlap_start = max(start, claimed_start)
                overlap_end = min(end, claimed_end)
                
                if overlap_start <= overlap_end:
                    # Split the range into non-overlapping pieces remainder parts
                    if start < overlap_start:
                        next_ranges.append((start, overlap_start - timedelta(days=1)))
                    if end > overlap_end:
                        next_ranges.append((overlap_end + timedelta(days=1), end))
                else:
                    next_ranges.append((start, end))
            current_ranges = next_ranges

        # Calculate points for the remaining valid (non-overlapping) periods
        item_final_points = 0.0
        for start, end in current_ranges:
            if start <= end:
                item_final_points += calcular_pontuacao_periodo(start, end, item["rate"])
                # Maintain a registry of claimed timeline intervals
                claimed_intervals.append((start, end))
                
        item["pontuacao_final"] = round(item_final_points, 4)

    # Reorder back to original input sequence
    original_order_items = sorted(items, key=lambda x: x["id"])
    pontuacoes_finais = dict()
    for index, item in enumerate(original_order_items):
        pontuacoes_finais[index] = item["pontuacao_final"]
    return pontuacoes_finais

# ================================================================================================================================================= #

def merge_intervals(intervals):
    """Faz a união de intervalos sobrepostos/adjacentes."""
    if not intervals:
        return []
    sorted_int = sorted(intervals, key=lambda x: x[0])
    merged = [sorted_int[0]]
    for start, end in sorted_int[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end + timedelta(days=1):
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def subtract_intervals(original, to_subtract):
    """Subtrai uma lista de intervalos (já merged) de um intervalo original."""
    current = [original]
    for sub_start, sub_end in to_subtract:
        next_ranges = []
        for start, end in current:
            overlap_start = max(start, sub_start)
            overlap_end = min(end, sub_end)
            if overlap_start <= overlap_end:
                if start < overlap_start:
                    next_ranges.append((start, overlap_start - timedelta(days=1)))
                if end > overlap_end:
                    next_ranges.append((overlap_end + timedelta(days=1), end))
            else:
                next_ranges.append((start, end))
        current = next_ranges
        current = [(s, e) for s, e in current if s <= e]
    return current


def get_overlap(item1, item2):
    """Retorna (start, end) do overlap entre dois itens, ou None."""
    item1_inicio = validar_datas(item1["dt_inicio_considerada"]) if item1.get("dt_inicio_considerada") else validar_datas(item1["dt_inicio"])
    item1_fim = validar_datas(item1["dt_fim_calc"]) if item1.get("dt_fim_calc") else validar_datas(item1["dt_fim"])
    item2_inicio = validar_datas(item2["dt_inicio_considerada"]) if item2.get("dt_inicio_considerada") else validar_datas(item2["dt_inicio"])
    item2_fim = validar_datas(item2["dt_fim_calc"]) if item2.get("dt_fim_calc") else validar_datas(item2["dt_fim"])

    start = max(item1_inicio, item2_inicio)
    end = min(item1_fim, item2_fim)
    return (start, end) if start <= end else None


def nenhuma_concomitancia_redecon(fcs_grats_redecon: list[dict], agente_contratacao: list[dict], gestor_fiscal: list[dict]):
    """
    fcs_grats_redecon, agente_contratacao, gestor_fiscal: listas de dicts com chaves
        dt_inicio, dt_fim, rate (e metadados extras).

    Regras:
      - A compete com B e C (maior rate vence o período sobreposto).
      - B e C NUNCA competem entre si.
      - Quando B e C ambos reduzem A no mesmo período, A é reduzido apenas uma vez.
    """
    # ──────────────────────────────────────────────
    # 1) Processar A: reduzido pela UNIÃO de B e C (onde rate de B/C > rate de A)
    # ──────────────────────────────────────────────
    try:
        for a in fcs_grats_redecon:
            reducing = []
            for b in agente_contratacao:
                if b["rate"] > a["rate"]:
                    ov = get_overlap(a, b)
                    if ov:
                        reducing.append(ov)
            for c in gestor_fiscal:
                if c["rate"] > a["rate"]:
                    ov = get_overlap(a, c)
                    if ov:
                        reducing.append(ov)

            _dt_inicio = validar_datas(a["dt_inicio_considerada"]) if a.get("dt_inicio_considerada") else validar_datas(a["dt_inicio"])
            _dt_fim = validar_datas(a["dt_fim_calc"]) if a.get("dt_fim_calc") else validar_datas(a["dt_fim"])
            merged = merge_intervals(reducing)
            remaining = subtract_intervals((_dt_inicio, _dt_fim), merged)

            points = sum(
                calcular_pontuacao_periodo(s, e, a["rate"]) for s, e in remaining
            )
            a["pontuacao_final"] = round(points, 4)

        # ──────────────────────────────────────────────
        # 2) Processar B: reduzido APENAS por A (onde rate de A > rate de B)
        # ──────────────────────────────────────────────
        for b in agente_contratacao:
            reducing = []
            for a in fcs_grats_redecon:
                if a["rate"] > b["rate"]:
                    ov = get_overlap(b, a)
                    if ov:
                        reducing.append(ov)

            merged = merge_intervals(reducing)
            _dt_inicio = validar_datas(b["dt_inicio_considerada"]) if b.get("dt_inicio_considerada") else validar_datas(b["dt_inicio"])
            _dt_fim = validar_datas(b["dt_fim_calc"]) if b.get("dt_fim_calc") else validar_datas(b["dt_fim"])
            remaining = subtract_intervals((_dt_inicio, _dt_fim), merged)

            points = sum(
                calcular_pontuacao_periodo(start_date=s, end_date=e, monthly_rate=b["rate"], agente_gestor=b) for s, e in remaining
            )
            b["pontuacao_final"] = round(points, 4)

        # ──────────────────────────────────────────────
        # 3) Processar C: reduzido APENAS por A (onde rate de A > rate de C)
        # ──────────────────────────────────────────────
        for c in gestor_fiscal:
            reducing = []
            for a in fcs_grats_redecon:
                if a["rate"] > c["rate"]:
                    ov = get_overlap(c, a)
                    if ov:
                        reducing.append(ov)

            merged = merge_intervals(reducing)
            _dt_inicio = validar_datas(c["dt_inicio_considerada"]) if c.get("dt_inicio_considerada") else validar_datas(c["dt_inicio"])
            _dt_fim = validar_datas(c["dt_fim_calc"]) if c.get("dt_fim_calc") else validar_datas(c["dt_fim"])
            remaining = subtract_intervals((_dt_inicio, _dt_fim), merged)

            points = sum(
                calcular_pontuacao_periodo(start_date=s, end_date=e, monthly_rate=c["rate"], agente_gestor=c) for s, e in remaining
            )
            c["pontuacao_final"] = round(points, 4)

        # Retornar resultados na ordem original
        pontuacoes = {}
        idx = 0
        for item in (*fcs_grats_redecon, *agente_contratacao, *gestor_fiscal):
            pontuacoes[idx] = item["pontuacao_final"]
            idx += 1

    except Exception as e:
        logging.error("Erro Service: nenhuma_concomitancia_redecon. Erro: Não foi possível calcular a discriminação de atuações concomitantes. Erro: %s", e)
        raise
    else:
        return pontuacoes