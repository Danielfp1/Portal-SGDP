# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime, timedelta
import logging
import os
import shutil

# Imports de terceiros
import pandas as pd
import numpy as np
from sqlalchemy import or_
from sqlalchemy.orm.attributes import flag_modified

# Imports locais
from app.config.db import db
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_diff, diff_to_return_updates, diff_updates_to_html
from app.utils.selenium_utils import iniciar_chrome
from app.utils.mdl_utils import consultar_modulacao_servidor, realizar_login
from sqlalchemy import cast, Date
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import (
    PATH_MODULACOES_ANALITICO
)

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def _calcular_diferencas(df_atual, df_antigo):
    """Calcula as diferenças entre os DataFrames."""

    # Remove registros iguais
    diff = return_diff(df_antigo, df_atual, ["vinculo", "funcao_id", "mdl", "carga_horaria", "data_inicio", "data_fim"], ("antigo", "atual"))

    # Retorna as diferenças
    diff = diff_to_return_updates(diff, ["vinculo", "funcao_id", "mdl"], ("antigo", "atual"), ["_antigo", "_atual"])

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Formata as datas em %d/%m/%Y
    diff['data_inicio_antigo'] = pd.to_datetime(diff['data_inicio_antigo'], errors='coerce').dt.strftime('%d/%m/%Y')
    diff['data_fim_antigo'] = pd.to_datetime(diff['data_fim_antigo'], errors='coerce').dt.strftime('%d/%m/%Y')
    diff['data_inicio_atual'] = pd.to_datetime(diff['data_inicio_atual'], errors='coerce').dt.strftime('%d/%m/%Y')
    diff['data_fim_atual'] = pd.to_datetime(diff['data_fim_atual'], errors='coerce').dt.strftime('%d/%m/%Y')

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

    # Retorna as diferenças
    return diff


def _obter_dados():

    # Ordena os arquivos da modulação pela data de modificação mais recente
    directory_path = r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\documentos\Sistema de Frequência\Analítico"
    files = [os.path.join(directory_path, name) for name in os.listdir(directory_path)]
    files.sort(key=os.path.getctime)

    # Calcula as diferenças entre o arquivo mais recente e o anterior
    atual = pd.read_excel(files[-1])
    antigo = pd.read_excel(files[-2])
    diff = _calcular_diferencas(atual, antigo)

    return diff


def _sugerir_dados_para_insercao_no_sfr(modulacoes: dict = None, pendencia: PendenciaSFR = None) -> dict:
    """
    Sugere os dados para inserção no SFR com base nos dados coletados do MDL.

    Argumentos:
        modulacoes (list): Lista de dicionários com os dados coletados do MDL pela função consultar_modulacao_servidor.

    Retorna:
        dict: Dicionário com os dados sugeridos para inserção no SFR.
    """

    # Inicializa as modulações
    if pendencia:
        modulacoes = pendencia.dados["modulacoes"]

    # Percorre as modulações dos diferentes vínculos, se houver múltiplos vínculos, para verificar qual deve registrar frequência
    for vinculo, modulacao in modulacoes.items():

        # Inicializa a sugestão
        sugestao = {}

        # Sugestões genéricas
        sugestao["situacao_funcional"] = "Ativo"
        sugestao["regime"] = "Estatutário"
        sugestao["tipo"] = "Civil Efetivo"
        sugestao["carga_horaria_diaria"] = "08:00"
        sugestao["carga_horaria_semanal"] = "40"
        sugestao["carga_horaria_semanal_flag"] = 0 # campo de controle para comparação de múltiplos vínculos
        sugestao["tabela_de_horarios"] = "3698"
        sugestao["nivel_de_acesso"] = "Somente próprios dados"
        sugestao["perfil_para_ocorrencia"] = "Servidor"
        sugestao["dispensa_de_ponto"] = False
        sugestao["buscar_maquinas_especificas"] = False
        sugestao["modulado"] = True

        # Verifica se o servidor está modulado
        if not modulacao.get("resumo"):
            sugestao["modulado"] = False
            modulacao["sugestao"] = sugestao
            continue

        # Verifica o cargo
        sugestao["cargo"] = modulacao["cargo"]["vinculo"] if modulacao.get("cargo") else ""

        # Verifica a lotação principal
        if modulacao.get("lotacoes"):
            for lotacao in modulacao.get("lotacoes"):
                if lotacao["tipo_lotacao"] == "Principal":
                    sugestao["lotacao"] = lotacao["unidade"]
                    sugestao["data_de_inicio"] = lotacao["data_inicial"] # começa considerando a data de início da lotação
                    sugestao["maquinas_de_ponto"] = lotacao["inep"] # começa considerando apenas o inep da lotação principal para definir as máquinas de ponto
                    tipo_unidade = lotacao["tipo_unidade"]
                    break

        # Verifica a carga horária
        if modulacao.get("resumo"):
            for modulacao_resumo in modulacao.get("resumo"):

                # Verifica se se trata de um professor em unidade de tempo integral
                if modulacao_resumo["modulacao"] == "Regência" and modulacao_resumo["integral"] != '-':
                    sugestao["data_de_inicio"] = max(datetime.strptime(funcao["data_inicial"], "%d/%m/%Y").strftime("%d/%m/%Y") for funcao in modulacao["funcoes_regencia"])
                    if tipo_unidade == "Tempo Integral Misto - 7h e parcial" or tipo_unidade == "Tempo Integral - 7h":
                        sugestao["carga_horaria_semanal"] = "30"
                        sugestao["carga_horaria_semanal_flag"] = 30
                        sugestao["carga_horaria_diaria"] = "06:00"
                        sugestao["tabela_de_horarios"] = "3863" if any(d.get('turno') == 'MAT.' for d in modulacao["funcoes_regencia"]) else "3864"
                        
                        # Especificidades dessas unidades
                        if sugestao["lotacao"] == "22476 - CENTRO DE ENSINO EM PERÍODO INTEGRAL DO ESPORTE / CRE-GOIÂNIA":
                            sugestao["tabela_de_horarios"] = "3901"
                        elif sugestao["lotacao"] == "13505 - COL EST VALPARAIZO / CRE-NOVO GAMA":
                            sugestao["tabela_de_horarios"] = "3902"

                    elif tipo_unidade == "Tempo Integral - 9h":
                        sugestao["carga_horaria_semanal"] = "40"
                        sugestao["carga_horaria_semanal_flag"] = 40
                        sugestao["carga_horaria_diaria"] = "08:00"
                        sugestao["tabela_de_horarios"] = "3744"
                    elif tipo_unidade == "Tempo Integral - duplo 7h":
                        sugestao["carga_horaria_semanal"] = "40"
                        sugestao["carga_horaria_semanal_flag"] = 40
                        sugestao["carga_horaria_diaria"] = "08:00"
                        sugestao["tabela_de_horarios"] = "3698"
                    break

                # Verifica a carga horária das funções administrativas e de magistério
                if modulacao_resumo["modulacao"] == "ADM/MAG":
                    sugestao["carga_horaria_semanal"] = modulacao_resumo["total"]
                    sugestao["carga_horaria_diaria"] = "08:00" if modulacao_resumo["total"] == "40" else "06:00" if modulacao_resumo["total"] == "30" else "04:00" if modulacao_resumo["total"] == "20" else "08:00"
                    sugestao["carga_horaria_semanal_flag"] = int(modulacao_resumo["total"])
                    sugestao["tabela_de_horarios"] = "3698" if sugestao["carga_horaria_diaria"] == "08:00" else "3279" if sugestao["carga_horaria_diaria"] == "06:00" else "3623"
                    sugestao["data_de_inicio"] = modulacao["funcoes_adm_mag"][0]["data_inicial"] if modulacao.get("funcoes_adm_mag") else sugestao["data_de_inicio"]
                    break
                
                # Adiciona dispensa de ponto para os professores que não possuem aulas em turmas integrais
                modulacao['funcoes_programas'] = [funcao for funcao in modulacao.get('funcoes_programas', []) if funcao['funcao'] != '366 - COMPLEMENTO DE REDUÇÃO DE CARGA HORÁRIA AUTORIZADO'] # Filtra a função 366 - Complemento de Carga Horária, que não deve ser considerada para a regência de classe ou carga horária
                if modulacao_resumo["modulacao"] == "Regência":
                    
                    # Verifica se o servidor não possui outra função de adm/mag ou programas antes de adicionar uma dispensa
                    if not any(d for d in modulacao.get("funcoes_adm_mag", []) + modulacao.get("funcoes_programas", [])):
                        sugestao["dispensa_de_ponto"] = False if any(d.get('tipo_turma') == 'Integral' or d.get('tipo_turma') == 'Não possui aulas cadastradas.' for d in modulacao.get("funcoes_regencia", [{'tipo_turma': 'Não possui aulas cadastradas.'}])) else True
                        sugestao["data_de_inicio"] = max(datetime.strptime(funcao["data_inicial"], "%d/%m/%Y").strftime("%d/%m/%Y") for funcao in modulacao["funcoes_regencia"])

                    # Os programas aparecem como Regência no resumo, mas não são regência
                    if modulacao.get("funcoes_programas", []):
                        sugestao["dispensa_de_ponto"] = False
                        sugestao["carga_horaria_semanal"] = modulacao["funcoes_programas"][0]['ch_semanal']
                        sugestao["carga_horaria_diaria"] = "08:00" if modulacao_resumo["total"] == "40" else "06:00" if modulacao_resumo["total"] == "30" else "04:00" if modulacao_resumo["total"] == "20" else "08:00"
                        sugestao["carga_horaria_semanal_flag"] = int(modulacao_resumo["total"])
                        sugestao["data_de_inicio"] = max(datetime.strptime(sugestao["data_de_inicio"], "%d/%m/%Y"), max(datetime.strptime(funcao["data_inicial"], "%d/%m/%Y") for funcao in modulacao["funcoes_programas"])).strftime("%d/%m/%Y")

        # Verifica peculariadades de cada função
        if modulacao.get("funcoes_adm_mag") or modulacao.get("funcoes_regencia") or modulacao.get("funcoes_reagrupamento") or modulacao.get("funcoes_programas"):
            funcoes = modulacao.get("funcoes_adm_mag", []) + modulacao.get("funcoes_regencia", []) + modulacao.get("funcoes_reagrupamento", []) + modulacao.get("funcoes_programas", [])
            for funcao in funcoes:
                
                # Extrai o número da função
                numero_funcao = funcao['funcao'].split(' - ')[0]

                # Verifica por funções de vigia
                if numero_funcao in ["029", "667", "735", "668", "721", "338", "335"]:
                    sugestao["carga_horaria_diaria"] = "12:00"
                    sugestao["carga_horaria_semanal"] = "40"
                    sugestao["carga_horaria_semanal_flag"] = 40
                    sugestao["tabela_de_horarios"] = "1290"
                    sugestao["data_de_inicio"] = funcao["data_inicial"]
                    return sugestao

                # Motoristas
                if numero_funcao in ["023", "736"]:
                    sugestao["dispensa_de_ponto"] = True
                    sugestao["data_de_inicio"] = funcao["data_inicial"]
                    return sugestao

                # Projetos arte educa, projeto hoje, professor de atendimento hospitalar, go english
                if numero_funcao in ["709", "708", "686", "747", "396", "353"]:
                    sugestao["dispensa_de_ponto"] = True
                    sugestao["data_de_inicio"] = funcao["data_inicial"]
                    return sugestao

                # Coordenador regional e tutores
                if numero_funcao in ["581", "738"]:
                    sugestao["data_de_inicio"] = funcao["data_inicial"]
                    sugestao["buscar_maquinas_especificas"] = True

        # Adiciona a sugestão na modulação
        modulacao["sugestao"] = sugestao

    # Verifica qual vínculo deve registrar frequência
    if len(modulacoes) > 1:
        for vinculo, modulacao in modulacoes.items():

            # Busca a sugestão atual
            sugestao_atual = modulacao.get("sugestao", {})

            # Prioriza o vínculo que não possui dispensa de ponto
            if sugestao_atual["dispensa_de_ponto"] == True:
                continue

            # Prioriza o vínculo com maior carga horária
            if int(sugestao_atual["carga_horaria_semanal_flag"]) > int(sugestao["carga_horaria_semanal_flag"]):
                sugestao = sugestao_atual

    # Verifica por data de exclusão
    if pendencia and pendencia.tipo == "Exclusão" and not sugestao["modulado"]:
        sugestao["situacao_funcional"] = "Inativo"

        # Verifica se o servidor possui vínculos ativos
        vinculo = Vinculo.query.filter(Vinculo.vinculo == pendencia.dados["vinculo"]).first()
        if vinculo.data_fim:
            sugestao["data_de_termino"] = vinculo.data_fim.strftime("%d/%m/%Y")
            sugestao["motivo"] = "Rescisão"
            return sugestao

        # Verifica se o servidor possui aposentadoria
        aposentadoria = next((ocorrencia 
                for ocorrencia in pendencia.dados["modulacoes"][str(pendencia.dados["vinculo"])]["ocorrencias"]
                if "Aposent" in ocorrencia["ocorrencia"]),None)
        sugestao["data_de_termino"] = (datetime.strptime(aposentadoria["inicio"], "%d/%m/%Y") - timedelta(days=1)).strftime("%d/%m/%Y") # subtrai 1 dia no caso da aposentadoria para não gerar falta
        sugestao["motivo"] = "Aposentadoria"

    # Ajusta a data de início para o primeiro dia do mês passado quando a data de início for menor que isso
    if "data_de_inicio" in sugestao:
        primeiro_dia_mes_passado = (date.today().replace(day=1) - timedelta(days=1)).replace(day=1)
        if datetime.strptime(sugestao["data_de_inicio"], "%d/%m/%Y").date() < primeiro_dia_mes_passado:
            sugestao["data_de_inicio"] = primeiro_dia_mes_passado.strftime("%d/%m/%Y")

    return sugestao


def _verificar_dados(diff: pd.DataFrame):
    """Busca o vínculo relacionado à convocação por meio da inscrição e das datas de convocação e início."""

    # Inicia o navegador
    driver = iniciar_chrome()
    realizar_login(driver)

    # Percorre as diferenças
    for i in diff.index:

        # Checa se o index ainda existe (pode ter sido removido)
        if i not in diff.index:
            continue

        # Ignora os registros em que a única alteração foi a data de início ou fim
        if diff.at[i, "merge"] == 'both' and diff.at[i, "carga_horaria_antigo"] == diff.at[i, "carga_horaria_atual"]:
                continue

        # Busca o servidor 
        numero_vinculo = diff.at[i, "vinculo"].item()
        servidor = Servidor.query\
            .join(Vinculo, Vinculo.servidor_id == Servidor.id)\
            .filter(Vinculo.vinculo == numero_vinculo)\
            .first()
        
        # Busca as informações sobre os vínculos ativos do servidor
        modulacoes = {}
        df_servidor_vinculos = pd.DataFrame()
        for vinculo in servidor.vinculos:

            # Verifica se o vínculo do DataFrame está ativo
            rows = diff[diff["vinculo"] == vinculo.vinculo]
            if rows.empty and not vinculo.esta_ativo:
                continue

            # Consulta a modulação atual do servidor
            dados_mdl = consultar_modulacao_servidor(driver, servidor.cpf, vinculo.vinculo)
            dados_mdl["vinculo"] = vinculo.vinculo
            modulacoes[vinculo.vinculo] = dados_mdl

            # Adiciona ao DataFrame os dados do vínculo ativo que estão no diff e remove do diff os registros já processados
            if not rows.empty:
                df_servidor_vinculos = pd.concat([df_servidor_vinculos, rows], ignore_index=True) 
                diff.drop(rows.index, inplace=True)

        # Classifica o tipo de alteração
        flag_inclusao = False
        flag_alteracao_de_ch = False
        flag_exclusao = False
        for j in df_servidor_vinculos.index:
            if df_servidor_vinculos.at[j, "merge"] == 'right_only':
                flag_inclusao = True
            if df_servidor_vinculos.at[j, "merge"] == 'both':
                flag_alteracao_de_ch = True
            if df_servidor_vinculos.at[j, "merge"] == 'left_only':
                flag_exclusao = True
        
        tipo = None
        if flag_inclusao:
            tipo = "Inclusão"
        elif flag_exclusao:
            tipo = "Exclusão"
        elif flag_alteracao_de_ch:
            tipo = "Alteração de carga horária"

        # Ignora as alterações de carga horária dos servidores com dispensa de ponto
        sugestao = _sugerir_dados_para_insercao_no_sfr(modulacoes)
        if tipo == "Alteração de carga horária" and sugestao["dispensa_de_ponto"]:
            continue

        # Verifica se o servidor só foi desmodulado ou teve exclusão de vínculo
        aposentadoria = False
        if modulacoes[numero_vinculo].get("ocorrencias"):
            aposentadoria = True if any("Aposent" in ocorrencia["ocorrencia"] for ocorrencia in modulacoes[numero_vinculo]["ocorrencias"]) else False
        
        status = "Pendente"
        if tipo == "Exclusão" and servidor.vinculos_ativos and not aposentadoria:
            status = "Ocultado"

        # Prepara o diff em HTML
        diff_html = diff_updates_to_html(df_servidor_vinculos, ["vinculo", "funcao_id", "mdl"], ["vinculo", "funcao_id", "mdl", "carga_horaria", "data_inicio", "data_fim"], ("_antigo", "_atual"), "merge")
        diff_html = f'<h1 class="fs-5 text-center">{datetime.now().strftime("%d/%m/%Y")}</h1>{diff_html}'

        # Verifica se já existe uma pendência para o servidor e atualiza os dados caso exista
        pendencia_existente = PendenciaSFR.query.filter(PendenciaSFR.servidor_id==servidor.id, or_(PendenciaSFR.status=="Pendente", PendenciaSFR.status=="Ocultado")).first()
        if pendencia_existente:

            # Ignora se a pendência já foi atualizada hoje
            if pendencia_existente.atualizado_em.date() == datetime.now().date():
                continue

            # Atualiza o registro na base de dados
            flag_modified(pendencia_existente, "dados")
            pendencia_existente.dados["modulacoes"] = modulacoes
            pendencia_existente.dados["diff_html"].append(diff_html)
            pendencia_existente.tipo = tipo
            pendencia_existente.status = status
            pendencia_existente.save()
            continue

        # Cria o registro na base de dados
        pendencia = PendenciaSFR(
            servidor_id=servidor.id,
            tipo=tipo,
            dados={"modulacoes": modulacoes, "diff_html": [diff_html], "vinculo": numero_vinculo},
            status=status,
            usuario_id=None)
        pendencia.save()

    # Checa se algum registro ocultado foi inativado desde a última verificação
    pendencias_ocultadas = PendenciaSFR.query.filter(PendenciaSFR.status=="Ocultado", cast(PendenciaSFR.atualizado_em, Date) != datetime.now().date()).all()
    for pendencia in pendencias_ocultadas:
        vinculo = Vinculo.query.filter(Vinculo.vinculo == pendencia.dados["vinculo"]).first()
        if not vinculo.esta_ativo:
            pendencia.status = "Pendente"
            pendencia.save()

    # Encerra o navegador
    driver.quit()

# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def verificar_modulacoes_sfr():
    """
    Função para verificar as alterações na modulação que devem ser verificadas no ponto eletrônico.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Carregando dados.")
    diff = _obter_dados()

    logging.info("Corrigindo as inconsistências.")
    _verificar_dados(diff)
    set_ultima_atualizacao("SGDP_SISTEMA_FREQUENCIA_PENDENCIAS_SFR")

    logging.info("Verificação concluída.")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
    