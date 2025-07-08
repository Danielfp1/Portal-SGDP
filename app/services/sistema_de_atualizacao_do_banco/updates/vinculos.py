# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging

# Imports de terceiros
import pandas as pd
import numpy as np
from sqlalchemy import or_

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

    # Retorna o DataFrame
    return df


def _calcular_diferencas(df_banco, df_folha):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_folha, "vinculo", ["cpf", "situacao_vinculo", "data_inicio", "data_fim", "cargo_id", "mdl"], ("_banco", "_folha"))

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

        # Verifica se o vínculo ainda não existe no banco de dados
        if row.merge == "right_only":

            # Adiciona o registro à lista de vínculos a serem adicionados
            novos_vinculos.append(_adicionar_novo_registro(row, diff))

        # Verifica se o vínculo já existe no banco de dados, mas foi modificada
        elif row.merge == "both" and row.source_folha != "analitico":

            # Atualiza o registro
            _atualizar_registro(row)

        elif row.merge == "both" and row.source_folha == "analitico":
                
            # Remove o registro do DataFrame para não aparecer na tabela de diferenças. Os vínculos do analítico são utilizados apenas para inclusão, pois não possuem data fim.
            diff.drop(row.Index, inplace=True)

        # Verifica se o vínculo está ativo no banco de dados, mas não apareceu na folha
        else:

            # Salva um log para verificar o registro posteriormente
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

        # Verifica se já possui data de exclusão
        if vinculo.data_fim:
                
            # Remove o registro do DataFrame para não aparecer na tabela de diferenças
            df.drop(row.Index, inplace=True)

        else:

            # Adiciona um log para verificar o registro
            _verificar_registro(row, df, "Verificar por data de exclusão.")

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
                      unidade_id=unidade.id if unidade else None)

    # Verifica se o registro possui data de início
    if not row.data_inicio_folha:

        # Salva um log para verificar o registro posteriormente
        vinculo.logs_vinculo.append(SistemaAtualizacaoBancoLogVinculo(mensagem="Verificar dados do vínculo."))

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

    # Busca uma ocorrência de suspende remuneração e remove o registro do DataFrame para não aparecer na tabela de diferenças e retorna
    if Ocorrencia.query\
    .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)\
    .filter(Vinculo.vinculo == row.vinculo, Ocorrencia.tipo_de_ocorrencia == "Suspende Remuneração").first():
        
        # Apenas ignora
        df.drop(row.Index, inplace=True)
        return
    
    # Busca uma ocorrência de aposentadoria e finaliza o vínculo
    aposentadoria = Ocorrencia.query\
    .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)\
    .filter(Vinculo.vinculo == row.vinculo, Ocorrencia.grupo_de_ocorrencia == "Aposentadoria e Reforma").first()
    if aposentadoria:
        vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()
        vinculo.data_fim = aposentadoria.data_de_inicio
        df.loc[row.Index, "data_fim_folha"] = aposentadoria.data_de_inicio
        return
        
    # Verifica se está cedido para outro órgão
    if row.situacao_vinculo_banco == 'Cedido para Órgão do Sistema':

        # Apenas ignora
        df.drop(row.Index, inplace=True)
        return
    
    # Verifica por exclusão e funções comissionadas
    exclusoes = Ocorrencia.query\
        .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)\
        .filter(Vinculo.vinculo == row.vinculo, Ocorrencia.grupo_de_ocorrencia == "Exclusao")\
        .order_by(Ocorrencia.data_de_inicio.asc())\
        .all()
    inclusoes = Ocorrencia.query\
        .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)\
        .filter(Vinculo.vinculo == row.vinculo, Ocorrencia.grupo_de_ocorrencia == "Inclusao").all()
    if inclusoes and len(inclusoes) == len(exclusoes):
        vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()
        vinculo.data_fim = exclusoes[-1].data_de_inicio
        df.loc[row.Index, "data_fim_folha"] = exclusoes[-1].data_de_inicio
        return
    
    afastamento = Ocorrencia.query\
        .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)\
        .filter(Vinculo.vinculo == row.vinculo, 
                or_(Ocorrencia.tipo_de_ocorrencia == "Licença por Motivo de Afastamento do Cônjuge", Ocorrencia.tipo_de_ocorrencia == "Afastamento para Exercício de Mandato Eletivo Sem Opção pela Remuneração do Cargo Efetivo", Ocorrencia.tipo_de_ocorrencia == "Licença para Tratar de Interesses Particulares", Ocorrencia.tipo_de_ocorrencia == "Licença para Tratar de Interesses Particulares - Decisão Judicial"),
                Ocorrencia.data_de_termino > datetime.now().date())\
        .first()
    if afastamento:

        # Apenas ignora
        df.drop(row.Index, inplace=True)
        return

    # Verifica se o registro já possui um log relacionado
    log_vinculo = SistemaAtualizacaoBancoLogVinculo.query.join(Vinculo).filter(Vinculo.vinculo == row.vinculo and SistemaAtualizacaoBancoLogVinculo.mensagem == "Verificar por data de exclusão.").first()

    # Se o log já existir, remove o registro do DataFrame para não aparecer na tabela de diferenças
    if log_vinculo:

        # Apenas ignora
        df.drop(row.Index, inplace=True) 
        return

    # Adiciona um log para verificar o registro
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()
    vinculo.logs_vinculo.append(SistemaAtualizacaoBancoLogVinculo(mensagem=mensagem))

    # Copia os dados do banco para mostrar na tabela de diferenças
    df.loc[row.Index, "cpf_folha"] = row.cpf_banco
    df.loc[row.Index, "cargo_id_folha"] = row.cargo_id_banco
    df.loc[row.Index, "situacao_vinculo_folha"] = row.situacao_vinculo_banco
    df.loc[row.Index, "data_inicio_folha"] = row.data_inicio_banco
    df.loc[row.Index, "data_fim_folha"] = row.data_fim_banco


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_vinculos():
    """
    Função para atualizar os vínculos no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados.")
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
        "html": update_to_html(diff, "vinculo", ("_banco", "_folha"), ["cpf", "mdl", "situacao_vinculo", "data_inicio", "data_fim", "cargo_id"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }