# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para importar dados do arquivo Excel fcs_geral.xlsx e inserir na tabela SGDP_SISTEMA_DE_FCS_GERAL."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import sys
import os
import pandas as pd
from datetime import datetime

# Imports de terceiros
from sqlalchemy import text
from flask import has_app_context
import xlwings as xw
import numpy as np

# Imports locais
try:
    from app.config.db import db
    from app.models.sistema_de_fcs.sistema_de_fcs_geral import FCsGeral
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Configurações globais
# =================================================================================================================================================================

# Caminho do arquivo
CAMINHO_ARQUIVO = r"C:\Users\70462036103\Documents\fcs_geral.xlsx"

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def validar_arquivo_excel(caminho_arquivo):
    """
    Valida se o arquivo Excel existe e pode ser lido.
    """
    if not os.path.exists(caminho_arquivo):
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_arquivo}")

    if not caminho_arquivo.endswith('.xlsx'):
        raise ValueError("Arquivo deve ter extensão .xlsx")

    return True

def limpar_dados(valor):
    """
    Limpa e formata os dados vindos do Excel.
    Trata valores nulos, '-', strings vazias e Series do pandas.
    """
    # Se for um pandas Series, pega o primeiro valor
    if isinstance(valor, pd.Series):
        if valor.empty:
            return None
        valor = valor.iloc[0]

    # Verifica valores nulos ou vazios
    if pd.isna(valor) or valor is None:
        return None

    # Se for string, verifica valores especiais
    if isinstance(valor, str):
        valor_limpo = valor.strip()
        # Trata '-' como valor nulo
        if valor_limpo == '' or valor_limpo == '-' or valor_limpo.lower() == 'nan':
            return None
        return valor_limpo

    # Se for número, verifica se é válido
    if isinstance(valor, (int, float, np.number)):
        if pd.isna(valor) or np.isnan(valor):
            return None
        # Se for float mas é um número inteiro, converte
        if isinstance(valor, (float, np.floating)) and valor == int(valor):
            return int(valor)
        return valor

    # Para outros tipos, converte para string e limpa
    return str(valor).strip() if valor else None

def mapear_colunas_excel(df):
    """
    Mapeia as colunas do Excel para os campos da tabela baseado na estrutura real do arquivo.
    """
    print(f"Colunas disponíveis no Excel: {list(df.columns)}")

    # Mapeamento direto baseado na estrutura esperada do arquivo fcs_geral.xlsx
    mapeamento = {}
    
    for col in df.columns:
        col_str = str(col).strip().lower()
        
        # Mapeia baseado no nome exato ou similar das colunas
        if 'denominação' in col_str or 'tipologia' in col_str or ('denominacao' in col_str and 'tipologia' in col_str):
            mapeamento['descricao'] = col
            print(f"Mapeado descrição: {col}")
        elif 'símbolo' in col_str or 'simbolo' in col_str:
            mapeamento['simbolo'] = col
            print(f"Mapeado símbolo: {col}")
        elif 'valor' in col_str and 'unitario' not in col_str and 'mensal' not in col_str and 'encargos' not in col_str:
            mapeamento['valor_unitario'] = col
            print(f"Mapeado valor: {col}")
        elif 'qtd' in col_str or 'quantidade' in col_str:
            mapeamento['qtd_total'] = col
            print(f"Mapeado quantidade: {col}")
        elif 'origem' in col_str:
            mapeamento['tabela_origem'] = col
            print(f"Mapeado origem: {col}")

    # Se não encontrou mapeamento automático, tenta por posição/índice
    if not mapeamento and len(df.columns) >= 4:
        print("Tentando mapeamento por posição das colunas...")
        colunas_list = list(df.columns)
        
        # Baseado na estrutura mostrada: Denominação/Tipologia, Símbolo, Valor, Qtde, ..., Origem
        mapeamento = {
            'descricao': colunas_list[0],      # Denominação/ Tipologia
            'simbolo': colunas_list[1],        # Símbolo
            'valor_unitario': colunas_list[2], # Valor
            'qtd_total': colunas_list[3],      # Qtde
        }
        
        # Procura pela coluna Origem (geralmente é a última)
        for i, col in enumerate(colunas_list):
            if 'origem' in str(col).lower():
                mapeamento['tabela_origem'] = col
                break
        
        # Se não encontrou origem, assume que é a última coluna
        if 'tabela_origem' not in mapeamento and len(colunas_list) > 4:
            mapeamento['tabela_origem'] = colunas_list[-1]
        
        print(f"Mapeamento por posição: {mapeamento}")

    return mapeamento

def determinar_tabela_origem_por_origem(origem_valor):
    """
    Determina a tabela de origem baseada no valor da coluna origem.
    """
    if not origem_valor:
        return "Não Identificado"

    origem_str = str(origem_valor).upper().strip()
    
    # Se já contém "TABELA", mantém como está
    if 'TABELA' in origem_str:
        return origem_str
    
    # Mapeia valores específicos
    mapeamento_origem = {
        '1': 'TABELA 1', '2': 'TABELA 2', '3': 'TABELA 3', '4': 'TABELA 4',
        '5': 'TABELA 5', '6': 'TABELA 6', '7': 'TABELA 7', '8': 'TABELA 8',
        '9': 'TABELA 9', '10': 'TABELA 10', '11': 'TABELA 11', '12': 'TABELA 12',
        '13': 'TABELA 13', '14': 'TABELA 14'
    }
    
    return mapeamento_origem.get(origem_str, origem_str)

def mapear_lotacao_por_descricao(descricao):
    """
    Mapeia o tipo de lotação baseado na descrição.
    """
    if not descricao:
        return ""

    descricao_lower = str(descricao).lower()

    # Padrões para identificar lotação
    if any(palavra in descricao_lower for palavra in ['escolar', 'escola', 'diretor', 'gestor escolar']):
        return "Escola"
    elif any(palavra in descricao_lower for palavra in ['cre', 'coordenadoria', 'regional']):
        return "CRE"
    elif any(palavra in descricao_lower for palavra in ['central', 'sede', 'secretaria', 'poder executivo', 'centralizada']):
        return "Centralizada"
    else:
        return ""

def filtrar_tabelas_especificas(df, mapeamento):
    """
    Filtra apenas as tabelas conforme solicitado.
    """
    if 'tabela_origem' not in mapeamento:
        print("Coluna de origem não encontrada, processando todos os registros")
        return df
    
    coluna_origem = mapeamento['tabela_origem']
    
    # Filtra apenas as tabelas especificadas
    tabelas_permitidas = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', '13', '14', 'TABELA 1', 'TABELA 2', 'TABELA 3', 'TABELA 4', 'TABELA 5', 'TABELA 6', 'TABELA 7', 'TABELA 8', 'TABELA 9', 'TABELA 10', 'TABELA 11', 'TABELA 12', 'TABELA 13', 'TABELA 14']
    
    def contem_tabela_permitida(valor):
        if pd.isna(valor) or valor is None:
            return False
        valor_str = str(valor).upper()
        return any(tabela in valor_str for tabela in tabelas_permitidas)
    
    df_filtrado = df[df[coluna_origem].apply(contem_tabela_permitida)]
    
    print(f"Registros antes do filtro: {len(df)}")
    print(f"Registros após filtrar tabelas: {len(df_filtrado)}")
    
    return df_filtrado

# =================================================================================================================================================================
# Função principal de importação
# =================================================================================================================================================================

def ler_excel_com_xlwings(caminho_arquivo):
    """
    Lê arquivo Excel usando xlwings SEM abrir visualmente.
    """
    try:
        # Configura xlwings para não mostrar o Excel
        app = xw.App(visible=False, add_book=False)

        # Abre o arquivo Excel
        wb = app.books.open(caminho_arquivo)
        
        # Lista todas as abas
        print(f"Abas disponíveis: {[sheet.name for sheet in wb.sheets]}")
        
        # Lê a primeira aba (ou especifique qual aba quer)
        ws = wb.sheets[1]  # Primeira planilha
        print(f"Lendo aba: {ws.name}")

        # Lê os dados
        dados = ws.used_range.value

        # Fecha o arquivo e o app
        wb.close()
        app.quit()

        # Converte para DataFrame
        if dados and len(dados) > 1:
            # Limpa os cabeçalhos (primeira linha)
            headers = [str(h).strip() if h is not None else f"Col_{i}" for i, h in enumerate(dados[0])]
            
            # Cria o DataFrame
            df = pd.DataFrame(dados[1:], columns=headers)
            print(f"Arquivo lido com sucesso - {len(df)} registros encontrados")
            
            # Remove linhas completamente vazias
            df = df.dropna(how='all')
            print(f"Após remover linhas vazias: {len(df)} registros")
            
            return df
        else:
            print("Arquivo vazio ou sem dados válidos")
            return None

    except Exception as e:
        print(f"Erro ao ler Excel com xlwings: {e}")
        # Tenta fechar o app em caso de erro
        try:
            if 'app' in locals():
                app.quit()
        except:
            pass
        return None

def importar_dados_excel():
    """
    Importa dados do arquivo Excel para a tabela SGDP_SISTEMA_DE_FCS_GERAL.
    """
    print("=== IMPORTAÇÃO DE DADOS DO EXCEL ===")
    print(f"Arquivo: {CAMINHO_ARQUIVO}")

    try:
        # Valida o arquivo
        validar_arquivo_excel(CAMINHO_ARQUIVO)
        print("Arquivo validado com sucesso")

        # Lê o arquivo Excel
        df = ler_excel_com_xlwings(CAMINHO_ARQUIVO)

        if df is None:
            print("Erro ao ler o arquivo Excel")
            return

        # Mostra uma amostra dos dados
        print("\n=== AMOSTRA DOS DADOS ===")
        print(df.head())
        print(f"Shape do DataFrame: {df.shape}")

        # Mapeia as colunas
        mapeamento = mapear_colunas_excel(df)
        print(f"Mapeamento de colunas: {mapeamento}")

        if not mapeamento:
            print("Nenhuma coluna foi mapeada. Verifique os nomes das colunas no Excel.")
            print("Colunas disponíveis:", list(df.columns))
            return

        # Filtra apenas tabelas 
        df_filtrado = filtrar_tabelas_especificas(df, mapeamento)
        
        if len(df_filtrado) == 0:
            print("Nenhum registro encontrado para as tabelas ")
            return

        # Processa cada linha do Excel filtrado
        processados = 0
        erros = 0
        duplicados = 0
        linhas_vazias = 0

        for index, row in df_filtrado.iterrows():
            try:
                # Extrai os dados da linha
                dados = {}

                # Mapeia os campos disponíveis
                for campo_db, coluna_excel in mapeamento.items():
                    if coluna_excel and coluna_excel in row.index:
                        valor_bruto = row[coluna_excel]
                        dados[campo_db] = limpar_dados(valor_bruto)
                    else:
                        dados[campo_db] = None

                # Verifica se a linha tem dados válidos
                descricao = dados.get('descricao')
                simbolo = dados.get('simbolo')
                qtd_total_novo = dados.get('qtd_total')
                valor_unitario_novo = dados.get('valor_unitario')

                if not descricao:
                    linhas_vazias += 1
                    continue

                # Verifica se já existe (por descrição)
                query_existente = text("""
                    SELECT id FROM SGDP_SISTEMA_DE_FCS_GERAL
                    WHERE descricao = :descricao
                """)

                fc_existente = db.session.execute(query_existente, {
                    'descricao': descricao
                }).first()

                if fc_existente:
                    print(f"Registro já existe (linha {index + 2}): {descricao}")
                    duplicados += 1
                    continue

                # Verifica se já existe por símbolo
                if simbolo:
                    query_existente_simbolo = text("""
                        SELECT qtd_total, valor_unitario
                        FROM SGDP_SISTEMA_DE_FCS_GERAL
                        WHERE simbolo = :simbolo
                        ORDER BY criado_em DESC
                    """)

                    ultimo_registro = db.session.execute(query_existente_simbolo, {
                        'simbolo': simbolo
                    }).first()

                    if ultimo_registro:
                        qtd_total_antigo = ultimo_registro.qtd_total
                        valor_unitario_antigo = ultimo_registro.valor_unitario

                        # Skip se não houve mudança de valores
                        if qtd_total_antigo == qtd_total_novo and valor_unitario_antigo == valor_unitario_novo:
                            print(f"Registro com símbolo já existe e não houve mudança")
                            duplicados += 1
                            continue
                        # Simbolo já existe, mas houve mudança de valores
                        print(f"Símbolo já existe, mas valores mudaram)")

                # Determina campos adicionais
                simbolo = dados.get('simbolo', 'A definir')
                tabela_origem_raw = dados.get('tabela_origem')
                tabela_origem = determinar_tabela_origem_por_origem(tabela_origem_raw)
                lotacao = mapear_lotacao_por_descricao(descricao)

                # Prepara os dados para inserção - COD SERÁ NULL
                query_insert = text("""
                    INSERT INTO SGDP_SISTEMA_DE_FCS_GERAL (
                        cod_tipo_ocorrencia, descricao, lotacao, tabela_origem,
                        qtd_total, valor_unitario, simbolo, fixa,
                        movimentacao_qtd, criado_em, atualizado_em
                    ) VALUES (
                        :cod_tipo_ocorrencia, :descricao, :lotacao, :tabela_origem,
                        :qtd_total, :valor_unitario, :simbolo, :fixa,
                        :movimentacao_qtd, :criado_em, :atualizado_em
                    )
                """)

                parametros = {
                    'cod_tipo_ocorrencia': '',
                    'descricao': '',
                    'lotacao': lotacao,
                    'tabela_origem': tabela_origem,
                    'qtd_total': qtd_total_novo,
                    'valor_unitario': valor_unitario_novo,
                    'simbolo': simbolo,
                    'fixa': False,
                    'movimentacao_qtd': '',
                    'criado_em': datetime.now(),
                    'atualizado_em': datetime.now()
                }

                # Debug: mostra dados que serão inseridos
                if processados < 5:  # Mostra apenas os primeiros 5 para debug
                    print(f"Dados para inserção (linha {index + 2}):")
                    print(f"  Descrição: {descricao}")
                    print(f"  Símbolo: {simbolo}")
                    print(f"  Origem: {tabela_origem_raw} -> {tabela_origem}")
                    print(f"  Valor: {dados.get('valor_unitario')}")
                    print(f"  Qtd: {dados.get('qtd_total')}")

                # Executa a inserção
                db.session.execute(query_insert, parametros)
                processados += 1

                print(f"Linha {index + 2}: {descricao[:50]}... (Origem: {tabela_origem})")

                # Commit a cada 50 registros
                if processados % 50 == 0:
                    db.session.commit()
                    print(f"  -> {processados} registros processados...")

            except Exception as e:
                print(f"Erro na linha {index + 2}: {e}")
                print(f"Dados da linha: {dict(row) if hasattr(row, 'to_dict') else row}")
                erros += 1
                db.session.rollback()
                continue

        # Commit final
        db.session.commit()

        # Relatório final
        print(f"\n=== RESUMO DA IMPORTAÇÃO ===")
        print(f"Total de linhas no Excel: {len(df)}")
        print(f"Linhas filtradas: {len(df_filtrado)}")
        print(f"Linhas vazias ignoradas: {linhas_vazias}")
        print(f"Registros importados com sucesso: {processados}")
        print(f"Registros duplicados (ignorados): {duplicados}")
        print(f"Erros encontrados: {erros}")
        print(f"Importação concluída!")

    except Exception as e:
        print(f"Erro geral na importação: {e}")
        db.session.rollback()

def gerar_relatorio_importacao():
    """
    Gera um relatório dos dados importados.
    """
    print("\n=== RELATÓRIO PÓS-IMPORTAÇÃO ===")

    try:
        # Total de registros
        query_total = text("SELECT COUNT(*) as total FROM SGDP_SISTEMA_DE_FCS_GERAL")
        total = db.session.execute(query_total).first().total
        print(f"Total de FCs na tabela: {total}")

        # Registros importados hoje
        query_hoje = text("""
            SELECT COUNT(*) as hoje
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE CAST(criado_em AS DATE) = CAST(GETDATE() AS DATE)
            AND movimentacao_qtd = 'Importado via Excel'
        """)
        
        hoje = db.session.execute(query_hoje).first().hoje
        print(f"Registros importados hoje: {hoje}")

        # Por tabela de origem
        query_tabelas = text("""
            SELECT tabela_origem, COUNT(*) as quantidade
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE movimentacao_qtd = 'Importado via Excel'
            GROUP BY tabela_origem
            ORDER BY quantidade DESC
        """)

        print("\nDistribuição por Tabela de Origem:")
        for row in db.session.execute(query_tabelas):
            print(f"  {row.tabela_origem}: {row.quantidade}")

        # Registros com valores
        query_valores = text("""
            SELECT COUNT(*) as com_valor
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE valor_unitario IS NOT NULL
            AND movimentacao_qtd = 'Importado via Excel'
        """)

        com_valor = db.session.execute(query_valores).first().com_valor
        print(f"\nRegistros com valor definido: {com_valor}")

        # Últimos registros importados
        query_ultimos = text("""
            SELECT TOP 10 cod_tipo_ocorrencia, descricao, valor_unitario, simbolo, tabela_origem
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE movimentacao_qtd = 'Importado via Excel'
            ORDER BY criado_em DESC
        """)

        print("\nÚltimos 10 registros importados:")
        for row in db.session.execute(query_ultimos):
            valor_str = f"R {row.valor_unitario}" if row.valor_unitario else "Sem valor"
            cod_str = row.cod_tipo_ocorrencia if row.cod_tipo_ocorrencia else "NULL"
            print(f"  {cod_str} - {row.descricao[:40]}... ({row.simbolo}, {row.tabela_origem}, {valor_str})")

    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")

# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================

def executar_importacao_excel():
    """
    Executa todo o processo de importação do Excel.
    """
    from app.config.config import create_context

    app = create_context()
    with app.app_context():

        print("=== IMPORTAÇÃO DE DADOS DO EXCEL PARA SGDP_SISTEMA_DE_FCS_GERAL ===\n")

        # Importar dados
        importar_dados_excel()

        # Gerar relatório
        gerar_relatorio_importacao()

        print("\n=== PROCESSO CONCLUÍDO ===")

if __name__ == "__main__":
    executar_importacao_excel()