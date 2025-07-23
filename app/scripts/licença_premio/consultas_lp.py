# Imports de terceiros
import pyodbc
import pandas as pd
from flask import jsonify
from datetime import date
from datetime import datetime
from sqlalchemy import create_engine, or_
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Cargo import Cargo
from app.config.config import create_context

def con_access():
    """Conecta ao MS Access"""
    access_path = r"Z:\SUPGDP\SISTEMA_SGDP\Samuel\ALTERADOS\CÁLCULO LICENÇA PRÊMIO.accdb"


    try:
        conn_string = (
            f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};"
            f"DBQ={access_path};"
        )
        
        conn_access = pyodbc.connect(conn_string)
        print(" Conectado ao MS Access com sucesso!")
        return conn_access

    except Exception as e:
        print(f" Erro ao conectar MS Access: {e}")

def consulta_inativados():
    """
    Buscar CPFs de servidores que estão no Access, mas estão inativos no SQLServer.
    Atualizar o campo 'obs' na tabela LICENCA_PREMIO do Access
    """
    # Conecta ao Access
    conn_access = con_access()

    # Consulta os CPFs no Access
    licencas_premio_access = pd.read_sql("select CPF from LICENCA_PREMIO WHERE [HISTORICO] = '1' group by (CPF)", conn_access) #dframe

    # Consulta os CPFs no SQLServer
    query_sqlserver = db.session.query(Servidor.cpf)\
        .join(Vinculo, Vinculo.servidor_id==Servidor.id)\
        .filter(Vinculo.data_fim <= datetime.now().date() )\
        .group_by(Servidor.cpf)
    
    cpfs_inativos = pd.read_sql(query_sqlserver.statement, db.engine)

    # Limpa CPFs
    licencas_premio_access['CPF'] = licencas_premio_access['CPF'].str.strip()
    cpfs_inativos['cpf'] = cpfs_inativos['cpf'].str.strip()

    # MERGE - Junta os DataFrames baseado nas colunas
    matches = pd.merge(
        licencas_premio_access,
        cpfs_inativos,
        left_on=['CPF'],
        right_on=['cpf'],
        how='inner',  # Só registros que existem em ambos
        suffixes=('_access', '_sqlserver')
    )

    # Verifica se encontrou CPFs inativos
    if len(matches) > 0:
        cursor = conn_access.cursor()

        # Percorre CPFs inativos
        for index, match in matches.iterrows():
            try:
                cpf = match['CPF']
                # Atualiza o campo 'obs' na tabela LICENCA_PREMIO do Access
                cursor.execute(
                    "UPDATE LICENCA_PREMIO SET obs = 'Servidor Inativo' WHERE CPF = ?", (cpf)
                )
            
            except Exception as e:
                print(f"Erro ao atualizar CPF {cpf}: {e}")

        # Confirma as alterações
        conn_access.commit()
    else:
        print("Nenhum Servidor Aposentado encontrado.")

def consulta_lp_invalidadas():
    """
    Buscar licenças-prêmio de servidores que estão no Access, no SQLServer.
    """
    try:

        # Conecta ao Access
        conn_access = con_access()

        # Consulta os CPFs no Access
        licencas_premio_access = pd.read_sql("select [CPF], [DATA_INICIO], [ckDataFim] from LICENCA_PREMIO WHERE [id_vinculo] = 0 AND (obs <> 'Servidor aposentado' and obs <> 'Servidor Inativo' or obs is null) and ([HISTORICO] = '1' or [HISTORICO] = '2') group by [CPF], [DATA_INICIO], [ckDataFim]", conn_access) #dframe
        
        # Criar query de consulta no SQLServer
        query_licencas_premio_sqlserver = db.session\
            .query(Servidor.cpf, Ocorrencia.data_de_inicio, Ocorrencia.data_de_termino)\
            .join(Vinculo, Vinculo.servidor_id==Servidor.id)\
            .join(Ocorrencia, Ocorrencia.vinculo_id==Vinculo.id)\
            .filter(
                or_(
                    Vinculo.data_fim >= datetime.now().date(),
                    Vinculo.data_fim.is_(None)
                ),
                Ocorrencia.grupo_de_ocorrencia == 'Afastamento',
                Ocorrencia.tipo_de_ocorrencia.ilike('Licença-Prêmio'),
                Ocorrencia.data_de_invalidacao <= datetime.now().date(),
            ).group_by(Servidor.cpf, Ocorrencia.data_de_inicio, Ocorrencia.data_de_termino)
        
        # Executa a consulta no SQLServer
        dados_sqlserver = pd.read_sql(query_licencas_premio_sqlserver.statement, db.engine)

        # Limpa CPFs
        licencas_premio_access['CPF'] = licencas_premio_access['CPF'].str.strip()
        licencas_premio_access['DATA_INICIO'] = pd.to_datetime(licencas_premio_access['DATA_INICIO']).dt.date
        licencas_premio_access['ckDataFim'] = pd.to_datetime(licencas_premio_access['ckDataFim']).dt.date

        dados_sqlserver['cpf'] = dados_sqlserver['cpf'].str.strip()
        dados_sqlserver['data_de_inicio'] = pd.to_datetime(dados_sqlserver['data_de_inicio']).dt.date
        dados_sqlserver['data_de_termino'] = pd.to_datetime(dados_sqlserver['data_de_termino']).dt.date

        # MERGE - Junta os DataFrames baseado nas colunas
        matches = pd.merge(
            licencas_premio_access,
            dados_sqlserver,
            left_on=['CPF', 'DATA_INICIO', 'ckDataFim'],
            right_on=['cpf', 'data_de_inicio', 'data_de_termino'],
            how='inner',  # Só registros que existem em ambos
            suffixes=('_access', '_sqlserver')
        )
    # Fim do bloco try
    except Exception as e:
        print(f"Erro ao consultar ocorrencia: {e}")

    finally:
        # Encerra a conexão com o MS Access
        encerrar_conexao(conn_access)

def consulta_aposentados():
    """
    Buscar CPFs de servidores que estão no Access, mas estão com ocorrencia em "tipos_aposentadoria_invalidez" no SQLServer.
    Atualizar o campo 'obs' na tabela LICENCA_PREMIO do Access
    """
    tipos_aposentadoria_invalidez = [
        "Afastamento - Servidor Aposentado por Invalidez Definitiva ou por Tempo Determinado",
        "Aposentadoria por Invalidez - Integral - Com paridade",
        "Aposentadoria por Invalidez - Integral - Sem paridade",
        "Aposentadoria por Invalidez - Proporcional - Com paridade",
        "Aposentadoria por Invalidez - Proporcional - Sem paridade",
        "Previdência Complementar do Estado de Goiás - PREVCOM - Cobertura Adicional por Invalidez"
    ]
    # Conecta ao Access
    conn_access = con_access()

    # Consulta os CPFs no Access
    licencas_premio_access = pd.read_sql("select CPF from LICENCA_PREMIO group by (CPF)", conn_access) #dframe

    # Consulta os CPFs no SQLServer
    query_sqlserver = db.session.query(Servidor.cpf)\
        .join(Vinculo, Vinculo.servidor_id==Servidor.id)\
        .join(Ocorrencia, Ocorrencia.vinculo_id==Vinculo.id)\
        .filter(
            Ocorrencia.tipo_de_ocorrencia.in_(tipos_aposentadoria_invalidez),
            (Ocorrencia.data_de_invalidacao.is_(None))
        ).group_by(Servidor.cpf)
    
    cpfs_aposentados = pd.read_sql(query_sqlserver.statement, db.engine)

    # Limpa CPFs
    licencas_premio_access['CPF'] = licencas_premio_access['CPF'].str.strip()
    cpfs_aposentados['cpf'] = cpfs_aposentados['cpf'].str.strip()

    # MERGE - Junta os DataFrames baseado nas colunas
    matches = pd.merge(
        licencas_premio_access,
        cpfs_aposentados,
        left_on=['CPF'],
        right_on=['cpf'],
        how='inner',  # Só registros que existem em ambos
        suffixes=('_access', '_sqlserver')
    )

    # Verifica se encontrou CPFs inativos
    if len(matches) > 0:
        cursor = conn_access.cursor()

        # Percorre CPFs inativos
        for index, match in matches.iterrows():
            try:
                cpf = match['CPF']
                # Atualiza o campo 'obs' na tabela LICENCA_PREMIO do Access
                cursor.execute(
                    "UPDATE LICENCA_PREMIO SET obs = 'Servidor Aposentado' WHERE CPF = ?", (cpf)
                )
            
            except Exception as e:
                print(f"Erro ao atualizar CPF {cpf}: {e}")

        # Confirma as alterações
        conn_access.commit()
    else:
        print("Nenhum Servidor Aposentado encontrado.")

def atualizar_vinculo_id():
    try:
        # Conecta ao MS Access
        conn_access = con_access()

        # Cria um cursor para executar comandos SQL
        cursor = conn_access.cursor()

        # Consulta as licenças-prêmio no Access
        licencas_premio_access = pd.read_sql("select [Identificação] as ID, [CPF], [VINCULO], [DATA_INICIO], [ckDataFim], [id_vinculo], [obs] from LICENCA_PREMIO WHERE obs = 'Dados BI'", conn_access)

        # Criar query de consulta no SQLServer
        query_licencas_premio_sqlserver = (
                Ocorrencia.query
                .join(Vinculo, Ocorrencia.vinculo_id == Vinculo.id)
                .join(Servidor, Vinculo.servidor_id == Servidor.id)
                .outerjoin(Cargo, Vinculo.cargo_id == Cargo.id)
                .with_entities(
                    Vinculo.id.label('vinculo_id'),
                    Servidor.cpf,
                    Vinculo.vinculo,
                    Vinculo.data_inicio,
                    Vinculo.data_fim,
                    Ocorrencia.tipo_de_ocorrencia,
                    Ocorrencia.data_de_inicio,
                    Ocorrencia.data_de_termino,
                    Ocorrencia.data_de_invalidacao,
                )
                .filter(
                    Ocorrencia.grupo_de_ocorrencia == 'Afastamento',
                    Ocorrencia.tipo_de_ocorrencia.ilike('Licença-Prêmio'),
                    Ocorrencia.data_de_invalidacao.is_(None)  # ← MANTIDO: Apenas licenças-prêmio válidas
                )
            )
        
        # Executa a consulta no SQLServer
        licencas_premio_sqlserver = pd.read_sql(query_licencas_premio_sqlserver.statement, db.engine)

        # Criar lista dos CPFs não encontrados 
        registros_nao_encontrados = []

        # Percorrer dataframe do Access
        for index, row_access in licencas_premio_access.iterrows():
            # Definir variáveis da tabela do Access
            id_access = row_access.get('ID')
            cpf_access = row_access.get('CPF').strip()
            vinculo_access = row_access.get('VINCULO')
            id_vinculo_access = row_access.get('id_vinculo')
            data_inicio_access = row_access.get('DATA_INICIO')
            data_fim_access = row_access.get('ckDataFim')
            observacao_access = row_access.get('obs')

            # Verificar se os valores da coluna do access são nulos
            precisa_atualizar = (
                pd.isna(id_vinculo_access) or      # ← Verifica se é NaN/NULL
                id_vinculo_access == '' or         # ← Verifica se é string vazia
                id_vinculo_access is None or      # ← Verifica se é None (Python)
                id_vinculo_access == 0
            )

            # Verificar se precisa atualizar
            if precisa_atualizar and data_fim_access:

                # Verificar se os dados do Access coincidem com os do SQLServer
                match_sqlserver = licencas_premio_sqlserver[
                    (licencas_premio_sqlserver['cpf'].str.strip() == cpf_access) &
                    (licencas_premio_sqlserver['data_de_inicio'] == data_inicio_access.date()) &
                    (licencas_premio_sqlserver['data_de_termino'] == data_fim_access.date())
                ]

                # Verificar se os dados do Access coincidiram com algum registro do SQLServer
                if not match_sqlserver.empty:
                    if len(match_sqlserver) > 1:
                        obs = observacao_access + " Dois Vínculos OK" 
                        cursor.execute(
                            """
                            UPDATE LICENCA_PREMIO
                            SET [obs] = ?
                            WHERE [Identificação] = ?
                            """,
                            (obs, id_access)
                        )
                        continue

                    # Pegar o primeiro registro que coincidir (match)
                    primeiro_match = match_sqlserver.iloc[0]
                    vinculo_id_novo = int(primeiro_match['vinculo_id'])
                    vinculo_novo = int(primeiro_match['vinculo'])

                    # Atualizar o id_vinculo e vinculo na tabela LICENCA_PREMIO do Access
                    cursor.execute(
                        """
                        UPDATE LICENCA_PREMIO
                        SET id_vinculo = ?, VINCULO = ?
                        WHERE [Identificação] = ?
                        """,
                        (vinculo_id_novo, vinculo_novo, id_access)
                    )

                    # Guardar valor substituído no campo vinculo
                    if vinculo_access:
                        cursor.execute(
                            """
                            UPDATE LICENCA_PREMIO
                            SET vinculo_substituido = ?
                            WHERE [Identificação] = ?
                            """,
                            (vinculo_access, id_access)
                        )

                # Caso não encontre o registro correspondente no SQLServer
                else:
                    registros_nao_encontrados.append({
                        'cpf': cpf_access,
                        'data_inicio': data_inicio_access,
                        'data_fim': data_fim_access,
                    })

        # Confirma as alterações no Access
        conn_access.commit()

    # Fim do bloco try
    except Exception as e:
        print(f"Erro ao atualizar vinculo-id: {e}")

    finally:
        # Encerra a conexão com o MS Access
        encerrar_conexao(conn_access)

def encerrar_conexao(conn_access):
    """
    Encerra a conexão com o MS Access
    """
    if conn_access:
        conn_access.close()
        print("Conexão com o MS Access encerrada.")

def parear_bi_access():
    """
    Encontrar dados que coincidem com a tabela do Power BI e Access
    """
    # Conecta ao MS Access
    conn_access = con_access()

    diretorio_bi = r"Z:\\SUPGDP\\SISTEMA_SGDP\\Gabriel\\LicencaPremio\\LICENÇA-PRÊMIO_BI_tratada.xlsx"

    # Cria um cursor para executar comandos SQL
    cursor = conn_access.cursor()

    # Consulta as licenças-prêmio no Access

    dados_bi = pd.read_excel(diretorio_bi)

    licencas_premio_access = pd.read_sql("select [Identificação] as ID, [CPF], [VINCULO], [DATA_INICIO], [ckDataFim], [id_vinculo] from LICENCA_PREMIO WHERE (HISTORICO = '1' or HISTORICO = '2')", conn_access)

    # Converte para sets(conjuntos) para facilitar a comparação
    bi_set = set(
        dados_bi['CPF'].astype(str).str.strip() + '|' +
        dados_bi['Data Início Ocorrência'].astype(str).str.strip() + '|' +
        dados_bi['Data Fim Ocorrencia'].astype(str).str.strip() + '|'
        )
    
    access_set = set(
        licencas_premio_access['CPF'].astype(str).str.strip() + '|' +
        licencas_premio_access['DATA_INICIO'].astype(str).str.strip() + '|' +
        licencas_premio_access['ckDataFim'].astype(str).str.strip() + '|'
        )
    
    # Encontra Dados que estão no Bi, mas não estão no Access
    dados_para_acrescentar = bi_set - access_set

    # Verifica se encontrou Dados para acrescentar
    if dados_para_acrescentar:
        cursor = conn_access.cursor()

        # Percorre os dados
        for dado in dados_para_acrescentar:
            try:
                dados = dado.split('|')
                cpf = dados[0]
                data_inicio = pd.to_datetime(dados[1]).strftime('%d/%m/%Y')
                data_fim = pd.to_datetime(dados[2]).strftime('%d/%m/%Y')

                # Atualiza o campo 'obs' na tabela LICENCA_PREMIO do Access
                cursor.execute(
                    "INSERT INTO LICENCA_PREMIO ([CPF], [DATA_INICIO], [ckDataFim], [Cod_Ocor], [obs] ) VALUES (?, ?, ?, '65 - Licença-Prêmio', 'Dados BI')", (cpf, data_inicio, data_fim)
                )
            
            except Exception as e:
                print(f"Erro ao inserir Licença-Prêmio {cpf} | {data_inicio} | {data_fim}: {e}")

        # Confirma as alterações
        conn_access.commit()
    else:
        print("Nenhuma Licença-Prêmio nova para acrescentar.")

def converter_para_date(data):
    """Converte qualquer formato de data para date"""
    if pd.isna(data) or data is None:
        return None
    
    try:
        if hasattr(data, 'date'):
            return data.date()
        elif isinstance(data, str):
            return pd.to_datetime(data).date()
        else:
            return pd.to_datetime(data).date()
    except:
        return None

if __name__ == "__main__":

    # Inicialização
    driver = None
    app = create_context()

    # Cria o contexto do app
    with app.app_context():
        consulta_lp_invalidadas()