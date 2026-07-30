# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging

# Imports de terceiros
import pandas as pd
import numpy as np
from sqlalchemy import or_, text

# Imports locais
from app.config.db import db
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.base.Cargo import Cargo
from app.models.sistema_de_atualizacao_do_banco.SistemaAtualizacaoBancoLogVinculo import SistemaAtualizacaoBancoLogVinculo
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_VINCULOS_ANALITICO, PATH_VINCULOS_FOLHA, PATH_CONTRATOS_SEM_VINCULOS_FOLHA
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""

    # Cria a query
    query = (Vinculo.query
        .with_entities(
            Vinculo.vinculo,
            Servidor.cpf,
            Vinculo.situacao_vinculo,
            Vinculo.data_inicio,
            Vinculo.data_fim,
            Vinculo.cargo_id,
            Vinculo.ch_mensal,
            Vinculo.nivel_salarial,
            Unidade.mdl)
        .outerjoin(Servidor, Servidor.id == Vinculo.servidor_id)
        .outerjoin(Unidade, Unidade.id == Vinculo.unidade_id)
        .filter(Vinculo.vinculo.is_not(None), or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > datetime.now().date())))
    
    # Converte a query para um DataFrame
    df = pd.read_sql(query.statement, con=db.engine, dtype="str")
    
    # Adiciona a fonte dos dados
    df['source'] = 'banco'

    # Retorna o DataFrame
    return df


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df_folha = pd.read_excel(PATH_VINCULOS_FOLHA, dtype="str")
    df_analitico = pd.read_excel(PATH_VINCULOS_ANALITICO, dtype="str")

    # Verificando os servidores modulados que não estão na folha
    apenas_no_analitico = df_analitico[df_analitico['vinculo'].isin(set(df_analitico['vinculo']) - set(df_folha['vinculo']))]

    # Concatenando os DataFrames
    df_folha = pd.concat([df_folha, apenas_no_analitico], ignore_index=True)

    # Retornando o DataFrame
    return df_folha


def _formatar_dados(df):
    """Formata os dados para serem comparados."""

    # Remove as casas decimais de colunas numéricas inteiras tratadas como string
    df["vinculo"] = df["vinculo"].str.split('.').str[0]
    df["cargo_id"] = df["cargo_id"].str.split('.').str[0]
    df["mdl"] = df["mdl"].str.split('.').str[0]
    df["ch_mensal"] = df["ch_mensal"].replace({None: 0, 'None': 0, pd.NA: 0, '': 0, '-': 0, np.nan: 0, 'nan': 0})
    df["ch_mensal"] = pd.to_numeric(df["ch_mensal"]).map("{:.2f}".format)

    # Retorna o DataFrame
    return df


def _calcular_diferencas(df_banco, df_folha):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    # diff = return_updates(df_banco, df_folha, "vinculo", ["cpf", "situacao_vinculo", "data_inicio", "data_fim", "cargo_id", "mdl", "ch_mensal"], ("_banco", "_folha"))
    # Add coluna nivel_salarial
    diff = return_updates(df_banco, df_folha, "vinculo", ["cpf", "situacao_vinculo", "data_inicio", "data_fim", "cargo_id", "mdl", "ch_mensal", "nivel_salarial"], ("_banco", "_folha"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza os vínculos no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos vínculos
    novos_vinculos = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Adiciona o registro à lista de vínculos a serem adicionados
        if row.merge == "right_only":
            novos_vinculos.append(_adicionar_novo_registro(row, diff))

        # Atualiza o registro
        elif row.merge == "both" and row.source_folha != "analitico":
            _atualizar_registro(row)

        # Remove o registro do DataFrame para não aparecer na tabela de diferenças. Os vínculos do analítico são utilizados apenas para inclusão, pois não possuem data fim.
        elif row.merge == "both" and row.source_folha == "analitico":
            pass

        # Verifica porque o vínculo está ativo no banco de dados, mas não apareceu na folha
        else:
            _verificar_registro(row, diff, "Verificar por data de exclusão.")  

        # Envia as alterações para o banco de dados
        db.session.commit()


def _adicionar_novo_registro(row: pd.Series, df: pd.DataFrame) -> Vinculo:
    """
    Adiciona um novo registro ao banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem adicionados.
        df (pd.DataFrame): DataFrame com as diferenças.

    Returns:
        Vinculo: Objeto Vinculo criado.
    """

    # Verifica se o vínculo já existe no banco de dados (pode não ter sido buscado devido à já estar inativo)
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()

    # Verifica se o vínculo já existe no banco de dados
    if vinculo:

        # Adiciona um log para verificar o registro
        _atualizar_registro(row)

        # Retorna None
        return None

    # Busca o servidor no banco de dados
    servidor = Servidor.query.filter(Servidor.cpf == row.cpf_folha).first()

    # Busca a unidade no banco de dados
    unidade = Unidade.query.filter(Unidade.mdl == row.mdl_folha).first() if row.mdl_folha else None

    # Cria o vínculo
    vinculo = Vinculo(vinculo=row.vinculo, 
                      servidor_id=servidor.id, 
                      cargo_id=row.cargo_id_folha, 
                      situacao_vinculo=row.situacao_vinculo_folha, 
                      data_inicio=row.data_inicio_folha, 
                      data_fim=row.data_fim_folha, 
                      unidade_id=unidade.id if unidade else None,
                      ch_mensal=row.ch_mensal_folha,
                      nivel_salarial=row.nivel_salarial_folha,
                      fora_da_folha_pagamento=False)

    # Adiciona o vínculo ao banco de dados
    db.session.add(vinculo)

    # Retorna o servidor
    return vinculo


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    # Procura o vínculo no banco de dados
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()

    # Busca a unidade no banco de dados
    unidade = Unidade.query.filter(Unidade.mdl == row.mdl_folha).first()

    # Atualiza os dados
    vinculo.cargo_id = row.cargo_id_folha
    vinculo.situacao_vinculo = row.situacao_vinculo_folha
    vinculo.data_inicio = row.data_inicio_folha
    vinculo.data_fim = row.data_fim_folha
    vinculo.fora_da_folha_pagamento = False
    vinculo.ch_mensal = row.ch_mensal_folha
    vinculo.nivel_salarial = row.nivel_salarial_folha
    if unidade:
        vinculo.unidade_id = unidade.id


def _verificar_registro(row: pd.Series, df: pd.DataFrame, mensagem: str) -> None:
    """
    Tenta verificar em outras tabelas porque o vínculo não aparece na folha de pagamento e salva um log para verificar um registro no banco de dados se não encontrar o motivo.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem verificados.
        df (pd.DataFrame): DataFrame com as diferenças.
        mensagem (str): Mensagem a ser salva no log.
    """
    
    # Busca uma ocorrência de aposentadoria e finaliza o vínculo
    aposentadoria = db.session.execute(text("""SELECT * 
                                            FROM ocorrencias_servidor 
                                            WHERE codigo_vinculo = :codigo_vinculo
                                            AND dc_ocorrencia LIKE '%Aposent%'"""), {"codigo_vinculo": str(row.vinculo)}).fetchone()
    if aposentadoria:
        vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()
        vinculo.data_fim = (aposentadoria.dt_inicio - timedelta(days=1))
        vinculo.fora_da_folha_pagamento = True
        # logging.info(f"{row.cpf_banco} - {row.vinculo} se encontra aposentado: {aposentadoria.to_dict()}.")
        return
    
    # Verifica por exclusão e funções comissionadas
    exclusoes = Ocorrencia.query\
        .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)\
        .filter(Vinculo.vinculo == row.vinculo, 
                Ocorrencia.grupo_de_ocorrencia == "Exclusao",
                Ocorrencia.data_de_invalidacao.is_(None))\
        .order_by(Ocorrencia.data_de_inicio.asc())\
        .all()
    inclusoes = Ocorrencia.query\
        .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)\
        .filter(Vinculo.vinculo == row.vinculo, 
                Ocorrencia.grupo_de_ocorrencia == "Inclusao",
                Ocorrencia.data_de_invalidacao.is_(None)).all()
    if exclusoes and len(inclusoes) == len(exclusoes):
        vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()
        vinculo.data_fim = exclusoes[-1].data_de_inicio
        vinculo.fora_da_folha_pagamento = True
        # logging.info(f"{row.cpf_banco} - {row.vinculo} finalizado por exclusão: {exclusoes[-1].to_dict()}.")
        return
    
    # Sinaliza o vínculo como fora da folha de pagamento
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()
    vinculo.fora_da_folha_pagamento = True

    # # Ignora servidores cedidos para outro órgão
    # if row.situacao_vinculo_banco == 'Cedido para Órgão do Sistema':
    #     logging.info(f"{row.cpf_banco} - {row.vinculo} está cedido para órgão do sistema.")
    #     return

    # # Busca uma ocorrência de suspende remuneração e remove o registro do DataFrame para não aparecer na tabela de diferenças e retorna
    # suspende = Ocorrencia.query\
    # .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)\
    # .filter(Vinculo.vinculo == row.vinculo, 
    #         Ocorrencia.tipo_de_ocorrencia == "Suspende Remuneração",
    #         or_(Ocorrencia.data_de_invalidacao.is_(None), datetime.now().date() > Ocorrencia.data_de_termino)).first()
    # if suspende:
    #     logging.info(f"{row.cpf_banco} - {row.vinculo} está com remuneração suspensa: {suspende.to_dict()}.")
    #     return

    # # Ignora vínculos com certos tipos de afastamento
    # afastamento = Ocorrencia.query\
    #     .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)\
    #     .filter(Vinculo.vinculo == row.vinculo, 
    #             or_(Ocorrencia.tipo_de_ocorrencia == "Licença por Motivo de Afastamento do Cônjuge", 
    #                 Ocorrencia.tipo_de_ocorrencia == "Afastamento para Exercício de Mandato Eletivo Sem Opção pela Remuneração do Cargo Efetivo", 
    #                 Ocorrencia.tipo_de_ocorrencia == "Licença para Tratar de Interesses Particulares", 
    #                 Ocorrencia.tipo_de_ocorrencia == "Licença para Tratar de Interesses Particulares - Decisão Judicial"),
    #             Ocorrencia.data_de_termino > datetime.now().date(),
    #             Ocorrencia.data_de_invalidacao.is_(None))\
    #     .first()
    # if afastamento:
    #     logging.info(f"{row.cpf_banco} - {row.vinculo} está afastado: {afastamento.to_dict()}.")
    #     return

    # # Loga registro com motivo desconhecido
    # logging.info(f"{row.cpf_banco} - {row.vinculo} não encontrado na folha de pagamento.")


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_vinculos():
    """
    Função para atualizar os vínculos no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de vínculos.")
    df_banco = _obter_dados_banco()
    df_folha = _obter_dados_datasource()

    logging.info("Formatando os dados.")
    df_banco = _formatar_dados(df_banco)

    logging.info("Corrigindo as inconsistências.")
    diff = _calcular_diferencas(df_banco, df_folha)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_VINCULOS")

    logging.info("Atualização de vínculos finalizada.")
    return {
        # "html": update_to_html(diff, "vinculo", ("_banco", "_folha"), ["cpf", "mdl", "situacao_vinculo", "data_inicio", "data_fim", "cargo_id"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }