# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
from datetime import datetime, date

# Imports de terceiros
import pandas as pd

# Imports locais
from app.config.db import db
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_ESTRUTURAS_SALARIAIS
from app.models.sistema_de_aposentadoria.EstruturaSalarial import EstruturaSalarial
from app.models.base.Referencia import Referencia
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_estruturas_salariais_banco():
    """Obtém os cargos do banco de dados."""
    
    # Cria a query
    query = (EstruturaSalarial.query
        .with_entities(
            EstruturaSalarial.cargo_id,
            EstruturaSalarial.letra,
            EstruturaSalarial.vencimento,
            EstruturaSalarial.referencia_id))
    
    # Converte a query para um DataFrame
    df = pd.read_sql(query.statement, con=db.engine, dtype="str")
    
    # Adiciona a fonte dos dados
    df['source'] = 'banco'

    # Retorna o DataFrame
    return df


def _obter_estruturas_salariais_rhnet():
    """Obtém os cargos extraídos do RHNet."""
    
    # Lê o arquivo Excel com os dados do RHNet
    df = pd.read_excel(PATH_ESTRUTURAS_SALARIAIS, dtype="str")
    
    # Formata os dados
    df['vencimento'] = df['vencimento'].str.replace('.', '').str.replace(',', '.')
    df['vencimento'] = pd.to_numeric(df['vencimento'], errors='raise')

    # =========================================================================================
    # Tratamento da letra (ex: "Nível: A" -> "A")
    # Ajuste o split conforme o formato real do seu Excel. Se já vier limpo, remova esta linha.
    # if df['letra'].str.contains(':').any():
    #     df['letra'] = df['letra'].str.split(':').str[1].str.strip()
    # else:
    #     df['letra'] = df['letra'].str.strip()
    # =========================================================================================

    # Tratamento da letra (ex: "Nível:A" -> "A", "Ref:G ; Ref:I" -> "G-I")
    def limpar_letra(valor):
        if pd.isna(valor):
            return None
        
        valor = str(valor).strip()

        # Se não houver ":" (ex: cargos temporários como "C.Temporário - Professor Nível Superior - SEDUC"), define como None
        if ':' not in valor:
            return None
        
        # Se tiver ponto e vírgula, é um caso composto (ex: "Ref:A ; Ref:I" ou "Ref.:A ; Ref.:I")
        if ';' in valor:
            partes = valor.split(';')
            # Para cada parte, divide no ':' e pega o último elemento limpo
            partes_limpas = [p.split(':')[-1].strip() for p in partes if ':' in p]
            return '-'.join(partes_limpas)
        
        # Caso simples (ex: "Nível:A", "Ref:A", "Ref.:A")
        return valor.split(':')[-1].strip()

    # Aplica a função de limpeza na coluna 'letra'
    df['letra'] = df['letra'].apply(limpar_letra)


    # --- RESOLUÇÃO DA REFERÊNCIA ID ---
    # Precisamos converter (mes, ano) do Excel para referencia_id do banco
    # Vamos criar um mapa de cache para evitar queries repetidas
    logging.info("Resolvendo IDs de Referência...")
    
    # Cria colunas temporárias para garantir unicidade na busca
    unique_refs = df[['mes', 'ano']].drop_duplicates()
    
    ref_map = {}
    for _, row in unique_refs.iterrows():
        mes_val = row['mes']
        ano_val = row['ano']
        
        # Busca ou Cria a Referência
        referencia = Referencia.query.filter_by(mes=mes_val, ano=ano_val).first()
        if not referencia:
            logging.info(f"Criando nova referência: {mes_val}/{ano_val}")
            referencia = Referencia(mes=mes_val, ano=ano_val)
            db.session.add(referencia)
            db.session.commit() # Commit necessário para gerar o ID
        
        # Chave composta para o mapa
        key = f"{mes_val}_{ano_val}"
        ref_map[key] = str(referencia.id) # Convertemos para string para bater com dtype do pandas

    # Aplica o mapa ao DataFrame
    # Cria uma coluna auxiliar para mapeamento
    df['ref_key'] = df['mes'].astype(str) + "_" + df['ano'].astype(str)
    df['referencia_id'] = df['ref_key'].map(ref_map)
    
    # Remove colunas auxiliares se não forem mais usadas
    df = df.drop(columns=['ref_key', 'mes', 'ano'])

    # Adiciona a fonte dos dados
    df['source'] = 'rhnet'

    # Retorna o DataFrame
    return df


def _atualizar_dados(diff: pd.DataFrame):
    """
    Atualiza os cargos no banco de dados de acordo com as diferenças.

    Args:
        diff (pd.DataFrame): DataFrame com as diferenças encontradas.
    """

    # Lista para armazenar os novos registros
    novos_registros = []

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se o cargo ainda não existe no banco de dados
        if row.merge == "right_only":

            # Adiciona o novo registro à lista
            novos_registros.append(_adicionar_novo_registro(row))

        # Verifica se o cargo já existe no banco de dados, mas foi modificado
        elif row.merge == "both":
            
            # Atualiza o registro
            _atualizar_registro(row)

        else:

            # Verifica o registro
            _verificar_registro(row, diff)

    # Adiciona os novos registros ao banco de dados
    db.session.add_all(novos_registros)

    # Envia as alterações para o banco de dados
    db.session.commit()


# def _calcular_diferencas(df_banco: pd.DataFrame, df_rhnet: pd.DataFrame):
#     """
#     Calcula as diferenças entre os DataFrames.

#     Args:
#         df_banco (pd.DataFrame): DataFrame com os dados do banco de dados.
#         df_rhnet (pd.DataFrame): DataFrame com os dados extraídos do RHNet.
#     """

#     # Retorna as diferenças entre os DataFrames
#     diff = return_updates(df_banco, df_rhnet, ["cargo_id", "letra"], ["vencimento"], ("_banco", "_rhnet"))

#     # Substitui os valores nulos por None
#     diff = diff.replace({pd.NA: None, '': None, "-": None})

#     # Renomeia a coluna _merge para merge
#     diff = diff.rename(columns={"_merge": "merge"})

#     # Retorna as diferenças
#     return diff

def _calcular_diferencas(df_banco: pd.DataFrame, df_rhnet: pd.DataFrame):
    """
    Calcula as diferenças entre os DataFrames.
    """

    # Normaliza valores nulos/vazios na coluna 'letra' antes do merge para que registros sem letra casem corretamente
    for df in (df_banco, df_rhnet):
        df['letra'] = df['letra'].replace({pd.NA: None, '': None, '-': None, 'None': None, 'nan': None})

    # CORREÇÃO: Adicionado "referencia_id" como chave de comparação.
    # Assim, o sistema entende que meses/anos diferentes são registros novos, e não atualizações.
    diff = return_updates(
        df_banco, 
        df_rhnet, 
        ["cargo_id", "letra", "referencia_id"], # <-- CHAVES AQUI
        ["vencimento"], 
        ("_banco", "_rhnet")
    )

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


# def _adicionar_novo_registro(row: pd.Series) -> EstruturaSalarial:
#     """
#     Adiciona um novo registro ao banco de dados.

#     Args:
#         row (pd.Series): Linha do DataFrame com os dados a serem adicionados.

#     Returns:
#         Cargo: Novo registro adicionado ao banco de dados.
#     """

#     # Cria e retorna o novo registro
#     return EstruturaSalarial(
#         cargo_id=row.cargo_id,
#         letra=row.letra,
#         vencimento=row.vencimento_rhnet,
#         referencia_id=row.referencia_id_rhnet
#         )

def _adicionar_novo_registro(row: pd.Series) -> EstruturaSalarial:
    """
    Adiciona um novo registro ao banco de dados.
    """

    # Cria e retorna o novo registro
    return EstruturaSalarial(
        cargo_id=row.cargo_id,
        letra=row.letra,
        vencimento=row.vencimento_rhnet,
        referencia_id=row.referencia_id # <-- CORREÇÃO: Removido o _rhnet daqui
    )

# def _atualizar_registro(row: pd.Series) -> None:
#     """
#     Atualiza um registro no banco de dados.

#     Args:
#         row (pd.Series): Linha do DataFrame com os dados a serem atualizados.
#     """
    
#     # Procura o registro no banco de dados
#     estrutura_salarial = EstruturaSalarial.query.filter(
#         EstruturaSalarial.cargo_id == row.cargo_id,
#         EstruturaSalarial.letra==row.letra
#     ).first()
    
#     # Atualiza o registro
#     estrutura_salarial.letra = row.letra
#     estrutura_salarial.vencimento = row.vencimento_rhnet
#     estrutura_salarial.referencia_id = row.referencia_id_rhnet 

def _atualizar_registro(row: pd.Series) -> None:
    """
    Atualiza um registro no banco de dados.
    """
    
    # Procura o registro exato no banco de dados (Cargo + Letra + Referência)
    estrutura_salarial = EstruturaSalarial.query.filter(
        EstruturaSalarial.cargo_id == row.cargo_id,
        EstruturaSalarial.letra == row.letra,
        EstruturaSalarial.referencia_id == row.referencia_id # <-- CORREÇÃO: Filtra pela referência também
    ).first()
    
    if estrutura_salarial:
        # Atualiza apenas o vencimento
        estrutura_salarial.vencimento = row.vencimento_rhnet

def _verificar_registro(row: pd.Series, df: pd.DataFrame) -> None:
    """
    Não faz nada.
    """
    
    pass


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_estruturas_salariais():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados das estruturas salariais.")
    df_banco = _obter_estruturas_salariais_banco()
    df_rhnet = _obter_estruturas_salariais_rhnet()

    logging.info("Corrigindo as inconsistências das estruturas salariais.")
    diff = _calcular_diferencas(df_banco, df_rhnet)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_SISTEMA_APOSENTADORIA_ESTRUTURAS_SALARIAIS")
    
    logging.info("Atualização das estruturas salariais finalizada.")
    return {"ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}