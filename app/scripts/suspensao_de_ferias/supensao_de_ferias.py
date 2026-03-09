# Imports padrões
import os
import sys
from datetime import datetime, timedelta
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais


# Imports de terceiros
import pyodbc
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db

    
def con_access(access_path): 
    """Conecta ao MS Access"""
    # Aqui serve para conectar um programa python a um banco de dados Microsoft Access
    # criando uma string de conexão informando ao sistema qual drive usar para se comunicar
    try:
        conn_string = (
            f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};"
            f"DBQ={access_path};"
        )
        # Conectar ao banco de dados Access usando os parâmetros definidos na string de 
        # conexão e guardar a conexão na variável conn_access
        conn_access = pyodbc.connect(conn_string)
        print(" Conectado ao MS Access com sucesso!")
        return conn_access

    except Exception as e: #Aqui vai interromper o fluxo normal evitando crash
        print(f" Erro ao conectar MS Access: {e}")
        return None #Valor que a função retorna após a execuçao


def consulta_ferias_licenca():
    """
    Analisa e emite um relatório de férias com sobreposição de licenças médicas
    """
    try:
        tipos_licenca = [
            'Licença para Tratamento de Saúde',
            'Licença para Tratamento de Saúde - RGPS (INSS)',
            'Licença Paternidade - 20 Dias',
            'Licença Paternidade - 5 Dias - CLT',
            'Licença à Gestante - Lei 13.909',
            'Licença à Gestante - Lei 13.909 - Prorrogação por Decisão Judicial',
            'Licença Maternidade',
            'Licença Maternidade Lei nº 16.677',
            'Licença Maternidade - Decisão Judicial',
            'Licença Maternidade - RGPS - Regime Geral de Previdência Social (INSS)',
            'Licença Maternidade - Prorrogação por Decisão Judicial Contrato Temporário',
            'Prorrogação de Licença para Tratamento de Saúde',
            'Prorrogação de Licença para Tratamento de Saúde - RGPS (INSS)',
            'Prorrogação de Licença para Tratamento de Saúde - Decisão Judicial',
            'Prorrogação por Acidente em Serviço (INSS)',
            'Prorrogação Licença Paternidade - 15 Dias - Servidor Requisitado CLT'
        ]

        # Transformar a lista em uma string SQL válida
        tipos_licenca_sql = ", ".join(f"'{tipo}'" for tipo in tipos_licenca)
        
        tipos_ferias = ['Férias', 'Férias - Estatutário', 'Gozo de Férias Suspensas']
        
        # Transformar a lista em uma string SQL válida
        tipos_ferias_sql = ", ".join(f"'{tipo}'" for tipo in tipos_ferias)
        
        tipos_aposentadoria = ['Aposentadoria Voluntária - Integral - Com paridade', 
                               'Aposentadoria por Invalidez',
                               ]
        
        tipos_aposentadoria_sql = ", ".join(f"'{tipo}'" for tipo in tipos_aposentadoria)
        
        # Busca todos os vinculos que tiveram férias sobrepostas no ultimo ano
        consulta1 = f"""
                SELECT
                    ocorrencias1.id AS ocorrencias_id,
                    ocorrencias1.vinculo_id,
                    servidor.cpf,
                    servidor.nome,
                    vinculo.vinculo,
                    modulacao.unidade_id,
                    regional.nome AS regional_nome
                FROM SGDP_OCORRENCIAS ocorrencias1
                JOIN SGDP_OCORRENCIAS ocorrencias2 
                    ON ocorrencias1.vinculo_id = ocorrencias2.vinculo_id
                    AND ocorrencias1.id <> ocorrencias2.id
                JOIN SGDP_VINCULOS vinculo 
                    ON vinculo.id = ocorrencias1.vinculo_id
                JOIN SGDP_SERVIDORES servidor 
                    ON servidor.id = vinculo.servidor_id
                JOIN SGDP_MODULACOES modulacao ON modulacao.vinculo_id = vinculo.id
                    AND modulacao.data_inicio = (
                        SELECT MAX(modulacao2.data_inicio)
                        FROM SGDP_MODULACOES modulacao2
                        WHERE modulacao2.vinculo_id = vinculo.id
                        AND (modulacao2.data_fim > GETDATE() OR modulacao2.data_fim IS NULL)
                        AND modulacao2.data_retirada IS NULL
                    )
                JOIN SGDP_UNIDADES unidade
                    ON unidade.id = modulacao.unidade_id
                JOIN SGDP_COORDENACOES_REGIONAIS regional
                    ON regional.id = unidade.coordenacao_regional_id
                WHERE UPPER(ocorrencias1.tipo_de_ocorrencia) IN ({tipos_ferias_sql})
                AND UPPER(ocorrencias2.tipo_de_ocorrencia) IN ({tipos_licenca_sql})
                AND ocorrencias2.data_de_invalidacao IS NULL 
                AND ocorrencias1.data_de_invalidacao IS NULL
                AND ocorrencias1.data_de_termino >= ocorrencias2.data_de_inicio
                AND ocorrencias2.data_de_termino >= ocorrencias1.data_de_inicio
                AND ocorrencias1.data_de_inicio >= DATEADD(YEAR, -1, CAST(GETDATE() AS DATE))
                AND vinculo.data_fim IS NULL
                AND ocorrencias1.vinculo_id NOT IN (
                    SELECT vinculo_id
                        FROM SGDP_OCORRENCIAS
                        WHERE UPPER(tipo_de_ocorrencia) IN ({tipos_aposentadoria_sql})
                        AND data_de_invalidacao IS NULL
                    )
                    GROUP BY servidor.cpf, ocorrencias1.vinculo_id, ocorrencias1.id, 
                    vinculo.vinculo, modulacao.unidade_id, servidor.nome, regional.nome
                """
        
        # Coloca em um DF
        df_ocorrencias1 = pd.read_sql(consulta1, db.engine)
      
        # Verifica se está vazio
        if df_ocorrencias1.empty:
                print("Não há ocorencias")
                return None
        
        # Cria uma lista de servidores que possuem direito ao gozo suspenso de férias
        ferias_com_gozo_suspenso = []
        
        # Começa a percorrer os vinculos
        for row_f in df_ocorrencias1.itertuples():
            tem_direito = True # Variável de controle para saber se tem direito
            vinculo_servidor = row_f.vinculo_id  # Vinculo do servidor
            cpf_servidor = row_f.cpf
            vinculo_cargo = row_f.vinculo
            unidade_id = row_f.unidade_id
            nome_servidor = row_f.nome
            regional_servidor = row_f.regional_nome
            # Busca as ocorrências de férias do vínculo
            consulta2 = f"""
                    SELECT
                        ocorrencias2.vinculo_id,
                        servidor.cpf,
                        vinculo.vinculo,
                        ocorrencias2.id AS ocorrencias_id,
                        ocorrencias2.tipo_de_ocorrencia,
                        ocorrencias2.data_de_inicio,
                        ocorrencias2.data_de_termino,
                        ocorrencias2.data_de_invalidacao
                    FROM SGDP_OCORRENCIAS ocorrencias2
                    JOIN SGDP_VINCULOS vinculo 
                        ON vinculo.id = ocorrencias2.vinculo_id
                    JOIN SGDP_SERVIDORES servidor 
                        ON servidor.id = vinculo.servidor_id
                    WHERE ocorrencias2.tipo_de_ocorrencia IN ('Férias', 'Férias - Estatutário', 'Gozo de Férias Suspensas')
                    AND ocorrencias2.data_de_inicio BETWEEN DATEADD(YEAR, -1, CAST(GETDATE() AS DATE)) AND CAST(GETDATE() AS DATE)
                    AND vinculo.vinculo = {vinculo_cargo}
                    AND ocorrencias2.vinculo_id = {vinculo_servidor}
                    AND ocorrencias2.data_de_invalidacao IS NULL
                    ORDER BY servidor.cpf, ocorrencias2.data_de_inicio;
                """
            # Coloca em um DF
            df_ocorrencias2 = pd.read_sql(consulta2, db.engine)   
            
            # Ordena pela data mais antiga até a mais recente
            df_ocorrencias2 = df_ocorrencias2.sort_values(by='data_de_inicio', ascending=True)
                            
            # Busca todas ocorrências de afastamento médico
            consulta3 = f"""
                        SELECT
                            servidor.cpf,
                            ocorrencias3.id AS ocorrencias_id,
                            ocorrencias3.tipo_de_ocorrencia,
                            ocorrencias3.data_de_inicio,
                            ocorrencias3.data_de_termino,
                            ocorrencias3.data_de_invalidacao
                        FROM SGDP_OCORRENCIAS ocorrencias3
                        JOIN SGDP_VINCULOS vinculo 
                            ON vinculo.id = ocorrencias3.vinculo_id
                        JOIN SGDP_SERVIDORES servidor 
                            ON servidor.id = vinculo.servidor_id
                        WHERE ocorrencias3.tipo_de_ocorrencia IN (
                            'Licença para Tratamento de Saúde',
                            'Licença para Tratamento de Saúde - RGPS (INSS)',
                            'Licença Paternidade - 20 Dias',
                            'Licença Paternidade - 5 Dias - CLT',
                            'Licença à Gestante - Lei 13.909',
                            'Licença à Gestante - Lei 13.909 - Prorrogação por Decisão Judicial',
                            'Licença Maternidade',
                            'Licença Maternidade Lei nº 16.677',
                            'Licença Maternidade - Decisão Judicial',
                            'Licença Maternidade - RGPS - Regime Geral de Previdência Social (INSS)',
                            'Licença Maternidade - Prorrogação por Decisão Judicial Contrato Temporário',
                            'Prorrogação de Licença para Tratamento de Saúde',
                            'Prorrogação de Licença para Tratamento de Saúde - RGPS (INSS)',
                            'Prorrogação de Licença para Tratamento de Saúde - Decisão Judicial',
                            'Prorrogação por Acidente em Serviço (INSS)',
                            'Prorrogação Licença Paternidade - 15 Dias - Servidor Requisitado CLT'
                        )
                        AND ocorrencias3.data_de_invalidacao IS NULL
                        AND ocorrencias3.data_de_inicio BETWEEN DATEADD(YEAR, -1, CAST(GETDATE() AS DATE)) AND CAST(GETDATE() AS DATE)
                        AND ocorrencias3.vinculo_id = ?
                    """
            
            # Coloca em um DF
            df_ocorrencias3 = pd.read_sql(consulta3, db.engine, params=(vinculo_servidor,))
            
            # Ordena as licenças por data de início
            df_ocorrencias3 = df_ocorrencias3.sort_values(by='data_de_inicio').reset_index(drop=True)

            # Inicia uma lista para guardar as licenças agrupadas pelosdias consecutivos
            licencas_agrupadas = []

            # Caso exista pelo menos uma licença
            if not df_ocorrencias3.empty:
                inicio_seq = df_ocorrencias3.loc[0, 'data_de_inicio']
                fim_seq = df_ocorrencias3.loc[0, 'data_de_termino']

                # Percorre as licenças buscando as consecutivas
                for index in range(1, len(df_ocorrencias3)):
                    inicio_atual = df_ocorrencias3.loc[index, 'data_de_inicio']
                    fim_atual = df_ocorrencias3.loc[index, 'data_de_termino']

                    # Verifica se a data de inicio da licença é um dia posterior a licença anterior
                    if(inicio_atual - fim_seq).days <= 1:
                        fim_seq = max(fim_seq, fim_atual)
                    else:
                        # Fecha a sequência anterior
                        licencas_agrupadas.append((inicio_seq, fim_seq))
                        inicio_seq = inicio_atual
                        fim_seq = fim_atual

                # Adiciona a última sequência
                licencas_agrupadas.append((inicio_seq, fim_seq))

            # Filtra apenas as licenças que somam 4 dias consecutivos ou mais
            licencas_validas = []
            for inicio_seq, fim_seq in licencas_agrupadas:
                dias_seq = (fim_seq - inicio_seq).days + 1
                if dias_seq >= 4:
                    licencas_validas.append((inicio_seq, fim_seq))

            # Atualiza o DataFrame com as sequências válidas
            df_ocorrencias3 = pd.DataFrame(licencas_validas, columns=['data_de_inicio', 'data_de_termino'])

            # Começa a percorrer
            for index_f, row_ferias in df_ocorrencias2.iterrows():
                inicio_ferias = row_ferias['data_de_inicio']
                fim_ferias = row_ferias['data_de_termino']
                dias_ferias = (fim_ferias - inicio_ferias).days + 1
                dias_intersecao_ferias = 0
                
                for index_l, row_licenca in df_ocorrencias3.iterrows():
                    # Verifica se no período de suspensão de gozo tem conflito
                    if(row_licenca['data_de_inicio'] > fim_ferias) and dias_intersecao_ferias > 0:
                        dias_intersecao_ferias, inicio_suspensao_gozo, fim_suspensao_gozo, inicio_licenca, fim_licenca = calcular_conflito(inicio_suspensao_gozo, fim_suspensao_gozo, row_licenca['data_de_inicio'], row_licenca['data_de_termino'], dias_intersecao_ferias, inicio_licenca, fim_licenca)
                        continue
                    
                    inicio_licenca = row_licenca['data_de_inicio']
                    fim_licenca = row_licenca['data_de_termino']
                    
                    # Calcular sobreposição com férias
                    inicio_intersecao = max(inicio_ferias, inicio_licenca)
                    fim_intersecao = min(fim_ferias, fim_licenca)
                    dias_intersecao = max((fim_intersecao - inicio_intersecao).days + 1, 0)
                    dias_intersecao_ferias += dias_intersecao
                    
                    # Define o dia de inicio do gozo de suspensão
                    if dias_intersecao > 0:
                        if fim_licenca == fim_intersecao:
                            inicio_suspensao_gozo = fim_ferias + timedelta(days=1)
                        else:
                            inicio_suspensao_gozo = fim_licenca + timedelta(days=1)
                
                        # Define o fim de gozo de suspensão de férias
                        fim_suspensao_gozo = inicio_suspensao_gozo + timedelta(days=dias_intersecao_ferias - 1)

                if dias_intersecao_ferias == 0: 
                    tem_direito = False
            
            if tem_direito:
                ferias_com_gozo_suspenso.append(
                    {
                        "nome": nome_servidor,
                        "cpf": cpf_servidor,
                        "vinculo_cargo": vinculo_cargo,
                        "unidade_id": unidade_id,
                        "cre_servidor": regional_servidor,
                        "inicio_ferias": inicio_ferias,
                        "fim_ferias": fim_ferias,
                        "dias_intersecao": dias_intersecao_ferias,
                        "inicio_licenca": inicio_licenca,
                        "fim_licenca": fim_licenca,
                        "inicio_gozo_suspenso": inicio_suspensao_gozo,
                        "fim_gozo_suspenso": fim_suspensao_gozo
                    }
                )
                
        df_ferias = pd.DataFrame(ferias_com_gozo_suspenso)
        
        df_ferias = df_ferias.rename(columns={
            "nome": "Nome do Servidor",
            "cpf": "CPF",
             "vinculo_cargo": "Cargo/Vínculo",
            "unidade_id": "ID Unidade",
            "inicio_ferias": "Início das Férias",
            "fim_ferias": "Fim das Férias",
            "dias_intersecao": "Dias em Conflito",
            "inicio_licenca": "Início da Licença",
            "fim_licenca": "Fim da Licença",
            "cre_servidor": "CRE Servidor",
            "inicio_gozo_suspenso": "Novo Início Ferias",
            "fim_gozo_suspenso": "Novo Fim das Ferias"
        })

        # Remove duplicados 
        df_ferias = df_ferias.drop_duplicates(subset=[
         "CPF", "Início das Férias", "Fim das Férias",
        "Novo Início Ferias", "Novo Fim das Ferias"
        ])
        
        colunas_datas = [
            "Início das Férias", "Fim das Férias",
            "Início da Licença", "Fim da Licença",
            "Novo Início Ferias", "Novo Fim das Ferias"
        ]
        
        for col in colunas_datas:
            if col in df_ferias.columns:
                df_ferias[col] = pd.to_datetime(df_ferias[col], errors='coerce').dt.strftime("%d-%m-%Y")
        
        if df_ferias.empty:
            print("não existe ferias para suspender")
        else:
            download_path = r"C:\Users\70382902157\Downloads"
            os.makedirs(download_path, exist_ok=True)

            # Nome do arquivo com data e hora atual
            agora = datetime.now().strftime("%Y-%m-%d_%H-%M")
            arquivo_original= os.path.join(download_path, f"Relatorio_de_conflitos(Ferias-Licencas){agora}.xlsx")
                
            df_ferias.to_excel(arquivo_original, index=False) # index=False evita salvar a coluna de índices
            # index=False evita salvar a coluna de índices
            
            print(f"Planilhas salvas em:{arquivo_original}")
          
        return
    
    except Exception as e:
        print(f"ocorreu um erro{e}")
        
def calcular_conflito(inicio_ferias, fim_ferias, inicio_licenca, fim_licenca, dias_intersecao_ferias, inicio_licenca_anterior, fim_licenca_anterior):
    """
    Calcula o conflito entre duas ocorrências
    """
    dias_ferias = (fim_ferias - inicio_ferias).days + 1
    
    inicio_suspensao_gozo = inicio_ferias
    fim_suspensao_gozo = fim_ferias

    # Calcular sobreposição com férias
    inicio_intersecao = max(inicio_ferias, inicio_licenca)
    fim_intersecao = min(fim_ferias, fim_licenca)
    dias_intersecao = max((fim_intersecao - inicio_intersecao).days + 1, 0)
    
    # Define o dia de inicio do gozo de suspensão
    if dias_intersecao > 0:
        dias_usufruidos = dias_intersecao_ferias - dias_intersecao    
        dias_intersecao_ferias -= dias_usufruidos
        
        if fim_licenca == fim_intersecao:
            inicio_suspensao_gozo = fim_ferias + timedelta(days=1)
        else:
            inicio_suspensao_gozo = fim_licenca + timedelta(days=1)

        # Define o fim de gozo de suspensão de férias
        fim_suspensao_gozo = inicio_suspensao_gozo + timedelta(days=dias_intersecao_ferias - 1)
    else:
        # Volta o inicio e o fim para a data da licença conflitante
        inicio_licenca = inicio_licenca_anterior
        fim_licenca = fim_licenca_anterior
        
    return dias_intersecao_ferias, inicio_suspensao_gozo, fim_suspensao_gozo, inicio_licenca, fim_licenca
        
if __name__ == "__main__":
    # Cria o contexto do Flask para acessar o banco de dados
    app = create_context()
    with app.app_context():
        # Data de corte inicial
        consulta_ferias_licenca()
        
