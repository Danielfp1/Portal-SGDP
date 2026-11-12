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
from app.models.base.Referencia import Referencia
from app.models.sistema_de_aposentadoria.CargaHorariaReferencia import CargaHorariaReferencia
from app.models.sistema_de_atualizacao_do_banco.SistemaAtualizacaoBancoLogVinculo import SistemaAtualizacaoBancoLogVinculo
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CARGAS_HORARIAS_FOLHA
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

referencia = None

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco() -> pd.DataFrame:
    """Obtém as funções do banco de dados."""

    global referencia

    # Cria a query
    # DICA: Use with_hint(CargaHorariaReferencia, 'NOLOCK') se estiver usando SQL Server para leitura suja (opcional)
    query = (CargaHorariaReferencia.query
        .with_entities(
            Vinculo.vinculo,
            CargaHorariaReferencia.ch,
            CargaHorariaReferencia.letra,
            CargaHorariaReferencia.vencimento,
            Cargo.descricao.label("cargo_efetivo"),
            Referencia.ano,
            Referencia.mes)
        .join(Vinculo, CargaHorariaReferencia.vinculo_id == Vinculo.id)
        .join(Referencia, Referencia.id == CargaHorariaReferencia.referencia_id)
        .join(Cargo, Cargo.id == CargaHorariaReferencia.cargo_id)
        .filter(Referencia.id == referencia.id))
    
    # Converte a query para um DataFrame
    df = pd.read_sql(query.statement, con=db.engine, dtype="str")
    
    # Formata as colunas numéricas
    # df['ch'] = pd.to_numeric(df['ch'], errors='raise')
    df['ch'] = df['ch'].replace({'nan': pd.NA, 'None': pd.NA})
    df['ch'] = pd.to_numeric(df['ch'], errors='coerce')

    df['vencimento'] = df['vencimento'].replace({'nan': pd.NA, 'None': pd.NA})
    # df['vencimento'] = pd.to_numeric(df['vencimento'], errors='raise')
    df['vencimento'] = pd.to_numeric(df['vencimento'], errors='coerce')
    # Adiciona a fonte dos dados
    df['source'] = 'banco'

    # Retorna o DataFrame
    return df


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    global referencia
    
    # Carregando os DataFrames
    df = pd.read_excel(PATH_CARGAS_HORARIAS_FOLHA, dtype="str")

    # Adiciona a fonte dos dados
    df['source'] = 'folha'
    
    # Renomeia as colunas para facilitar o merge
    df = df.rename(columns={
        'ch_mensal': 'ch',
    })
    
    # Formata as colunas numéricas
    df['ch'] = pd.to_numeric(df['ch'], errors='raise')
    df['vencimento'] = df['vencimento'].str.replace('.', '').str.replace(',', '.')
    df['vencimento'] = pd.to_numeric(df['vencimento'], errors='raise')
    
    # Define o mês e o ano para comparação com o banco de dados
    mes = int(df['mes'].iloc[0])
    ano = int(df['ano'].iloc[0])
    referencia = Referencia.query.filter(Referencia.mes == mes, Referencia.ano == ano).first()
    if not referencia:
        referencia = Referencia(mes=mes, ano=ano)
        db.session.add(referencia)
        db.session.commit() # Commit imediato para garantir que a referência exista
        
    # Retornando o DataFrame
    return df


def _calcular_diferencas(df_banco, df_folha):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_folha, "vinculo", ["mes","ano", "ch", "vencimento", "letra", "cargo_efetivo"], ("_banco", "_folha"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, '-': None, np.nan: None, 'nan': None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})
    
    # Mapeia a descrição do cargo para o ID
    # Otimização: Carregar apenas IDs e Descrições para memória
    cargos_ids = {cargo.descricao: cargo.id for cargo in Cargo.query.with_entities(Cargo.descricao, Cargo.id).all()}
    diff['cargo_id'] = diff['cargo_efetivo_folha'].map(lambda x: cargos_ids.get(x))

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza os vínculos no banco de dados de acordo com as diferenças."""

    # Configuração do Batch
    BATCH_SIZE = 100 
    count = 0

    # Itera sobre as diferenças
    for row in diff.itertuples():
        
        try:
            # Adiciona o registro à lista de novos registros a serem adicionados
            if row.merge == "right_only":
                _adicionar_novo_registro(row, diff)
                count += 1

            # Atualiza o registro
            elif row.merge == "both":
                _atualizar_registro(row)
                count += 1
                
            # Verifica porque o registro está ativo no banco de dados, mas não apareceu na folha
            else:
                _remover_registro(row, diff, "Verificar por data de exclusão.")  
                count += 1

            # Commit parcial a cada X registros para liberar locks
            if count >= BATCH_SIZE:
                db.session.commit()
                count = 0
                
        except Exception as e:
            logging.error(f"Erro ao processar vinculo {row.vinculo}: {str(e)}")
            db.session.rollback() # Rollback apenas do lote atual ou registro atual se possível

    # Commit final para os registros restantes
    if count > 0:
        db.session.commit()


def _adicionar_novo_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Adiciona um novo registro ao banco de dados.
    """
    # Busca o vínculo (Otimização: idealmente buscaríamos todos os IDs antes, mas ok para batch)
    vinculo = Vinculo.query.filter(Vinculo.vinculo == row.vinculo).first()

    if vinculo:
        # Cria o registro
        carga_horaria = CargaHorariaReferencia(
            vinculo_id=vinculo.id,
            referencia_id=referencia.id,
            cargo_id=row.cargo_id,
            ch=row.ch_folha,
            letra=row.letra_folha,
            vencimento=row.vencimento_folha)

        # Adiciona o vínculo ao banco de dados
        db.session.add(carga_horaria)


def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.
    """
    
    # Procura o registro
    # Otimização: Filtrar por IDs diretos é mais rápido que joins se possível, mas mantendo lógica atual:
    carga_horaria = CargaHorariaReferencia.query\
        .join(Vinculo)\
        .filter(Vinculo.vinculo == row.vinculo)\
        .filter(CargaHorariaReferencia.referencia_id == referencia.id).first()
        
    if carga_horaria:
        # Atualiza os dados
        carga_horaria.ch = row.ch_folha
        carga_horaria.letra = row.letra_folha
        carga_horaria.vencimento = row.vencimento_folha
        carga_horaria.cargo_id = row.cargo_id
        # db.session.add(carga_horaria) # Não é estritamente necessário no SQLAlchemy se o objeto já está na sessão, mas não faz mal.


def _remover_registro(row: pd.Series, df: pd.DataFrame, motivo: str) -> None:
    """
    Remove um registro do banco de dados.
    """
    
    # Busca o registro
    carga_horaria = CargaHorariaReferencia.query\
        .join(Vinculo, CargaHorariaReferencia.vinculo_id == Vinculo.id)\
        .filter(Vinculo.vinculo == row.vinculo)\
        .filter(CargaHorariaReferencia.referencia_id == referencia.id).first()
        
    if carga_horaria:
        # Exclui o registro
        db.session.delete(carga_horaria)


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_cargas_horarias():
    """
    Função para atualizar as cargas horárias.
    """

    logging.info("Carregando dados de cargas horárias.")
    
    # DICA: Se possível, use isolamento READ UNCOMMITTED para leituras se o banco permitir
    # db.session.connection().execution_options(isolation_level="READ UNCOMMITTED")
    
    df_folha = _obter_dados_datasource()
    df_banco = _obter_dados_banco()

    logging.info("Corrigindo as inconsistências.")
    diff = _calcular_diferencas(df_banco, df_folha)
    
    # A mágica acontece aqui agora com commits parciais
    _atualizar_dados(diff)
    
    set_ultima_atualizacao("SGDP_SISTEMA_APOSENTADORIA_CARGAS_HORARIAS_REFERENCIAS")

    logging.info("Atualização de cargas horárias finalizada.")
    return {"ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}