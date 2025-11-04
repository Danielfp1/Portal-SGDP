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
from app.models.sistema_de_frequencia.DadosServidor import DadosServidor
from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_diff, diff_to_return_updates, diff_updates_to_html
from app.utils.selenium_utils import iniciar_chrome
from app.utils.mdl_utils import consultar_modulacao_servidor, realizar_login
from sqlalchemy import cast, Date
from app.utils.sfr_utils import sugerir_dados_para_insercao_no_sfr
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

        # Sugere os dados para inserção no SFR
        sugestao = sugerir_dados_para_insercao_no_sfr(modulacoes=modulacoes)

        # Ignora as alterações de carga horária dos servidores com dispensa de ponto
        if tipo == "Alteração de carga horária" and sugestao["dispensa_de_ponto"]:
            continue

        # Altera o tipo para inclusão caso o servidor possua alguma modulação ativa
        if sugestao.get("modulado") and sugestao.get("situacao_funcional") == "Ativo" and tipo == "Exclusão":
            tipo = "Inclusão"

        # Verifica se o servidor só foi desmodulado ou teve exclusão de vínculo
        aposentadoria = False
        if modulacoes[numero_vinculo].get("ocorrencias"):
            aposentadoria = True if any("Aposent" in ocorrencia["ocorrencia"] for ocorrencia in modulacoes[numero_vinculo]["ocorrencias"]) else False
        
        status = "Pendente"
        if (tipo == "Exclusão" and servidor.vinculos_ativos and not aposentadoria) or not sugestao.get("modulado"):
            status = "Ocultado"

        # Prepara o diff em HTML
        diff_html = diff_updates_to_html(df_servidor_vinculos, ["vinculo", "funcao_id", "mdl"], ["vinculo", "funcao_id", "mdl", "carga_horaria", "data_inicio", "data_fim"], ("_antigo", "_atual"), "merge")
        diff_html = f'<h1 class="fs-5 text-center">{datetime.now().strftime("%d/%m/%Y")}</h1>{diff_html}'

        # Verifica se já existe uma pendência para o servidor e atualiza os dados caso exista
        pendencia_existente = PendenciaSFR.query.filter(PendenciaSFR.servidor_id==servidor.id, or_(PendenciaSFR.status=="Pendente", PendenciaSFR.status=="Ocultado")).first()
        pendencia_de_afin = True if pendencia_existente and pendencia_existente.usuario_id else False
        if pendencia_existente and not pendencia_de_afin and pendencia_existente.tipo == tipo:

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

    # Checa os registros ocultados
    pendencias_ocultadas = PendenciaSFR.query.filter(PendenciaSFR.status=="Ocultado", cast(PendenciaSFR.atualizado_em, Date) != datetime.now().date()).all()
    for pendencia in pendencias_ocultadas:

        # Verifica se o vínculo da pendência de exclusão ainda está ativo
        if pendencia.tipo == "Exclusão":

            # Verifica se o vínculo foi informado
            if pendencia.dados.get("vinculo"):
                vinculo = Vinculo.query.filter(Vinculo.vinculo == pendencia.dados["vinculo"]).first()
                if not vinculo.esta_ativo:
                    pendencia.status = "Pendente"
                    pendencia.save()

            # Caso contrário busca o vínculo do SFR
            else:
                sfr = DadosServidor.query.filter(DadosServidor.servidor_id == pendencia.servidor_id).first()
                if sfr and sfr.ultimo_cargo:
                    vinculo_sfr = sfr.ultimo_cargo.split("(")[1].split("-")[0].strip() if sfr.ultimo_cargo else None
                    if vinculo_sfr:
                        vinculo = Vinculo.query.filter(Vinculo.vinculo == vinculo_sfr).first()
                        if vinculo and not vinculo.esta_ativo:
                            pendencia.status = "Pendente"
                            pendencia.save()
                    else:
                        pendencia.status = "Pendente"
                        pendencia.save()

        # Busca as modulações atuais do servidor
        else:

            # Percorre os vínculos ativos do servidor
            modulacoes = {}
            modulado = False
            for vinculo in pendencia.servidor.vinculos_ativos:
                dados_mdl = consultar_modulacao_servidor(driver, pendencia.servidor.cpf, vinculo.vinculo)
                modulacoes[vinculo.vinculo] = dados_mdl
                
                # Verifica se o servidor está modulado
                if any(dados_mdl['funcoes_adm_mag'] + dados_mdl['funcoes_regencia'] + dados_mdl['funcoes_programas']):
                    modulado = True
                    break

            # Verifica se o servidor voltou a ser modulado
            if modulado:
                pendencia.dados["modulacoes"] = modulacoes
                flag_modified(pendencia, "dados")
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
    