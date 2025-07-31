# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para filtrar as ocorrências que devem ser cobradas esse mês."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import pandas as pd
from sqlalchemy import text

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_de_frequencia.Devolucao import Devolucao
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

hoje = datetime.now()
ultima = datetime.now() - timedelta(days=30)
data_fechamento_folha = None
data_fechamento_ultima_folha = None
tipos_de_ocorrencias_ids = None

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_ocorrencias_tabela_ocorrencias():
    """Busca as ocorrências lançadas desde o fechamento da última folha."""
    global hoje, ultima, data_fechamento_folha, data_fechamento_ultima_folha

    data_fechamento_folha = db.session.execute(text(f"""SELECT fechamento_real FROM SGDP_REFERENCIAS WHERE mes = {hoje.month} AND ano = {hoje.year}""")).first().fechamento_real
    data_fechamento_ultima_folha = db.session.execute(text(f"""SELECT fechamento_real FROM SGDP_REFERENCIAS WHERE mes = {ultima.month} AND ano = {ultima.year}""")).first().fechamento_real
    return pd.read_sql(f"""
            SELECT
                *
            FROM SGDP_OCORRENCIAS o
            WHERE
                -- Filtra ocorrências lançadas durante o fechamento da última folha e agora
                o.data_da_transacao > '{data_fechamento_ultima_folha.strftime('%Y-%m-%d')}' AND o.data_da_transacao <= '{data_fechamento_folha.strftime('%Y-%m-%d')}'

                -- Remove ocorrências invalidadas
                AND o.data_de_invalidacao IS NULL
                                    
                -- Filtra as ocorrências de frequência e afastamento
                AND (o.grupo_de_ocorrencia = 'Afastamento' OR o.grupo_de_ocorrencia = 'Frequencia')
            """, con=db.engine)


def _obter_tipos_ocorrencias():
    """Busca as ocorrências lançadas desde o fechamento da última folha."""
    global tipos_de_ocorrencias_ids

    # Busca os tipos na base de dados
    tipos_de_ocorrencias_ids = db.session.execute(text(f"""SELECT * FROM SGDP_SISTEMA_FREQUENCIA_TIPOS_OCORRENCIAS_DEVOLUCOES;""")).fetchall()

    # Transforma em um dicionário com o nome da ocorrência como chave
    tipos_de_ocorrencias_ids = {
        tipo.tipo_de_ocorrencia: {
            "id": tipo.id,
            "grupo_de_ocorrencia": tipo.grupo_de_ocorrencia,
            "devolucao_alimentacao": tipo.devolucao_alimentacao,
            "devolucao_gdpi": tipo.devolucao_gdpi,
            "devolucao_geerc": tipo.devolucao_geerc,
            "devolucao_gratcp": tipo.devolucao_gratcp,
            "devolucao_locomocacao_gestor": tipo.devolucao_locomocao_gestor,
        } for tipo in tipos_de_ocorrencias_ids}


def _obter_ocorrencias_tabela_devolucoes():
    """ Busca as ocorrências já marcadas para devolução. """
    global data_fechamento_folha, data_fechamento_ultima_folha
    
    return pd.read_sql(f"""
            SELECT
                *
            FROM SGDP_SISTEMA_FREQUENCIA_DEVOLUCOES o
            WHERE
                -- Filtra ocorrências lançadas durante o fechamento da última folha e agora
                o.data_da_transacao > '{data_fechamento_ultima_folha.strftime('%Y-%m-%d')}' AND o.data_da_transacao <= '{data_fechamento_folha.strftime('%Y-%m-%d')}'

                -- Remove ocorrências invalidadas
                AND o.data_de_invalidacao IS NULL
            """, con=db.engine)


def _atualizar_dados(diff):
    """Atualiza as ocorrências no banco de dados de acordo com as diferenças."""
    global hoje, ultima, data_fechamento_folha, data_fechamento_ultima_folha

    # Lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se a ocorrência ainda não existe no banco de dados
        if row.merge == "right_only":
            
            # Verifica se está invalidada
            if not row.dados_da_invalidacao_tabela_ocorrencias is None:
                logging.info(f'Ocorrência de {row.tipo_de_ocorrencia} com identificador {row.identificador} está invalidada. Ignorando.')
                continue

            # Verifica se esse tipo de ocorrência de frequência é cobrada
            if not tipos_de_ocorrencias_ids[row.tipo_de_ocorrencia]['devolucao_alimentacao'] and\
            not tipos_de_ocorrencias_ids[row.tipo_de_ocorrencia]['devolucao_gdpi'] and\
            not tipos_de_ocorrencias_ids[row.tipo_de_ocorrencia]['devolucao_geerc'] and\
            not tipos_de_ocorrencias_ids[row.tipo_de_ocorrencia]['devolucao_gratcp'] and\
            not tipos_de_ocorrencias_ids[row.tipo_de_ocorrencia]['devolucao_locomocacao_gestor']:
                logging.info(f'Ocorrência de {row.tipo_de_ocorrencia} (cobrança descenecessária) com identificador {row.identificador} lançada em {row.data_da_transacao_tabela_ocorrencias.strftime('%d/%m/%Y')} com data de início em {row.data_de_inicio_tabela_ocorrencias.strftime('%d/%m/%Y')} e término em {row.data_de_termino_tabela_ocorrencias.strftime('%d/%m/%Y') if row.data_de_termino_tabela_ocorrencias else '-'}. Ignorando.')
                continue

            # Verifica se o afastamento foi lançado com a folha aberta e não é necessário lançar devolução
            if row.data_da_transacao_tabela_ocorrencias < data_fechamento_folha\
            and ((row.data_de_inicio_tabela_ocorrencias.year > hoje.year or \
                (row.data_de_inicio_tabela_ocorrencias.year == hoje.year and row.data_de_inicio_tabela_ocorrencias.month >= hoje.month))):
                
                # Verifica se é de frequência (não é cobrado automaticamente)
                if row.grupo_de_ocorrencia == "Afastamento":
                    logging.info(f'Ocorrência de {row.tipo_de_ocorrencia} com identificador {row.identificador} lançada em {row.data_da_transacao_tabela_ocorrencias.strftime('%d/%m/%Y')} com data de início em {row.data_de_inicio_tabela_ocorrencias.strftime('%d/%m/%Y')} e término em {row.data_de_termino_tabela_ocorrencias.strftime('%d/%m/%Y') if row.data_de_termino_tabela_ocorrencias else '-'} (folha aberta). Ignorando.')
                    continue

            # Adiciona o novo registro à lista
            logging.info(f'Ocorrência de {row.grupo_de_ocorrencia} com identificador {row.identificador} lançada em {row.data_da_transacao_tabela_ocorrencias.strftime('%d/%m/%Y')} com data de início em {row.data_de_inicio_tabela_ocorrencias.strftime('%d/%m/%Y')} e término em {row.data_de_termino_tabela_ocorrencias.strftime('%d/%m/%Y') if row.data_de_termino_tabela_ocorrencias else '-'}. Adicionando nova ocorrência.')
            novos_registros.append(_adicionar_novo_registro(row))

        # Verifica se a ocorrência já existe no banco de dados, mas foi modificada
        elif row.merge == "both":
            
            pass

            # Atualiza o registro
            # _atualizar_registro(row)

        # Verifica se a ocorrência já existe no banco de dados, mas sumiu da modulação
        else:
                
            pass
            
    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _calcular_diferencas(df_tabela_devolucoes, df_tabela_ocorrencias):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_tabela_devolucoes, df_tabela_ocorrencias, "identificador", ["data_da_transacao", "data_de_inicio", "data_de_termino", "data_de_invalidacao", "dados_da_invalidacao"], ("_tabela_devolucoes", "_tabela_ocorrencias"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _adicionar_novo_registro(row: pd.Series) -> Devolucao:
    """
    Adiciona um novo registro ao banco de dados.
    """

    # Cria e retorna o novo registro
    return Devolucao(
        identificador=row.identificador,
        tipo_ocorrencia=tipos_de_ocorrencias_ids[row.tipo_de_ocorrencia]["id"],
        vinculo_id=row.vinculo_id_tabela_ocorrencias,
        rubrica= row.rubrica_tabela_ocorrencias,
        data_da_transacao=row.data_da_transacao_tabela_ocorrencias,
        data_de_inicio=row.data_de_inicio_tabela_ocorrencias,
        data_de_termino=row.data_de_termino_tabela_ocorrencias,
        data_de_invalidacao=row.data_de_invalidacao_tabela_ocorrencias,
        dados_da_invalidacao=row.dados_da_invalidacao_tabela_ocorrencias,
        status="Pendente de cálculo" if tipos_de_ocorrencias_ids[row.tipo_de_ocorrencia]["grupo_de_ocorrencia"] == "Afastamento" else "Pendente de consulta")


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.

    Args:
        row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
    """
    
    pass
    # # Procura o registro no banco de dados
    # ocorrencia = Devolucao.query.filter(Devolucao.identificador == row.identificador)

    # # Atualiza o registro
    # # ocorrencia.tipo_de_ocorrencia=row.tipo_de_ocorrencia_tabela_ocorrencias
    # # ocorrencia.grupo_de_ocorrencia=row.grupo_de_ocorrencia_tabela_ocorrencias
    # # ocorrencia.vinculo_id=row.vinculo_id_tabela_ocorrencias
    # # ocorrencia.rubrica= row.rubrica_tabela_ocorrencias
    # # ocorrencia.data_da_transacao=row.data_da_transacao_tabela_ocorrencias
    # # ocorrencia.data_de_inicio=row.data_de_inicio_tabela_ocorrencias
    # # ocorrencia.data_de_termino=row.data_de_termino_tabela_ocorrencias
    # # ocorrencia.data_de_invalidacao=row.data_de_invalidacao_tabela_ocorrencias
    # # ocorrencia.dados_da_invalidacao=row.dados_da_invalidacao_tabela_ocorrencias
    # ocorrencia.observacao = "Alteração detectada."
    

# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_ocorrencias():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de funções.")
    df_tabela_ocorrencias = _obter_ocorrencias_tabela_ocorrencias()
    df_tabela_devolucoes = _obter_ocorrencias_tabela_devolucoes()
    _obter_tipos_ocorrencias()

    logging.info("Corrigindo as inconsistências de funções.")
    diff = _calcular_diferencas(df_tabela_devolucoes, df_tabela_ocorrencias)
    _atualizar_dados(diff)
    
    logging.info("Atualização das funções finalizada.")
    return {"ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


if __name__ == "__main__":
    """
    Executa a função principal quando o script é executado diretamente.
    """
    app = create_context()
    with app.app_context():
        atualizar_ocorrencias()
