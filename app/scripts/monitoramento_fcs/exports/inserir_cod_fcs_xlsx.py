# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script simplificado para extrair dados do arquivo sgdp_ocorrencias_detalhes.xlsx
   gerando arquivo com 3 colunas: COD_FC, tipo_ocorrencia, detalhe_nome_fc."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import pandas as pd
import os
from datetime import datetime

# =================================================================================================================================================================
# Configurações
# =================================================================================================================================================================

ARQUIVO_EXCEL = r"C:\Users\70462036103\Documents\dados_fcs\sgdp_ocorrencias_detalhes.xlsx"

# =================================================================================================================================================================
# Funções Simplificadas
# =================================================================================================================================================================

def carregar_dados_excel():
    """
    Carrega os dados do arquivo Excel.
    """
    try:
        print("=== CARREGANDO DADOS DO EXCEL ===")
        
        if not os.path.exists(ARQUIVO_EXCEL):
            print(f"Arquivo não encontrado: {ARQUIVO_EXCEL}")
            return None
        
        df = pd.read_excel(ARQUIVO_EXCEL)
        print(f"Arquivo carregado: {len(df)} registros")
        print(f"Colunas disponíveis: {list(df.columns)}")
        
        # Verifica se tem as colunas necessárias
        colunas_necessarias = ['cod_fc', 'tipo_de_ocorrencia', 'detalhe_nome_fc']
        colunas_faltantes = []
        
        for coluna in colunas_necessarias:
            if coluna not in df.columns:
                # Tenta encontrar coluna similar
                coluna_encontrada = None
                for col_disponivel in df.columns:
                    if coluna.lower() in col_disponivel.lower():
                        coluna_encontrada = col_disponivel
                        break
                
                if coluna_encontrada:
                    print(f"Renomeando '{coluna_encontrada}' para '{coluna}'")
                    df = df.rename(columns={coluna_encontrada: coluna})
                else:
                    colunas_faltantes.append(coluna)
        
        if colunas_faltantes:
            print(f"Colunas faltantes: {colunas_faltantes}")
            return None
        
        # Filtra apenas registros válidos
        df_valido = df[
            df['cod_fc'].notna() & 
            (df['cod_fc'] != '') &
            (df['cod_fc'] != 'null') &
            df['tipo_de_ocorrencia'].notna() &
            (df['tipo_de_ocorrencia'] != '')
        ].copy()
        
        print(f"Registros válidos: {len(df_valido)}")
        
        return df_valido
        
    except Exception as e:
        print(f"Erro ao carregar Excel: {e}")
        import traceback
        traceback.print_exc()
        return None

def processar_dados(df):
    """
    Processa os dados mantendo apenas as 3 colunas necessárias.
    """
    try:
        print("\n=== PROCESSANDO DADOS ===")
        
        # Seleciona apenas as 3 colunas necessárias
        df_processado = df[['cod_fc', 'tipo_de_ocorrencia', 'detalhe_nome_fc']].copy()
        
        # Limpa os dados
        df_processado['cod_fc'] = df_processado['cod_fc'].astype(str).str.strip()
        df_processado['tipo_de_ocorrencia'] = df_processado['tipo_de_ocorrencia'].astype(str).str.strip()
        df_processado['detalhe_nome_fc'] = df_processado['detalhe_nome_fc'].fillna('').astype(str).str.strip()
        
        # Remove duplicatas
        df_processado = df_processado.drop_duplicates()
        
        # Ordena por cod_fc
        df_processado = df_processado.sort_values('cod_fc')
        
        print(f"Registros processados: {len(df_processado)}")
        
        return df_processado
        
    except Exception as e:
        print(f"Erro no processamento: {e}")
        import traceback
        traceback.print_exc()
        return None

def exportar_resultado(df):
    """
    Exporta o resultado para arquivo Excel simples.
    """
    try:
        print(f"\n=== EXPORTANDO RESULTADO ===")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        nome_arquivo = f"dados_fcs_simples_{timestamp}.xlsx"
        
        # Exporta apenas uma aba com as 3 colunas
        df.to_excel(nome_arquivo, index=False, sheet_name='Dados_FCS')
        
        print(f"Arquivo exportado: {nome_arquivo}")
        
        # Mostra preview do resultado
        print(f"\nPreview do resultado (primeiros 10 registros):")
        print(df.head(10).to_string(index=False))
        
        print(f"\nÚltimos 5 registros:")
        print(df.tail(5).to_string(index=False))
        
        return nome_arquivo
        
    except Exception as e:
        print(f"Erro ao exportar: {e}")
        return None

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_extracao_simples():
    """
    Executa o processo simplificado de extração.
    """
    try:
        print("=== EXTRAÇÃO SIMPLES DE DADOS FCS ===\n")
        
        # 1. Carrega dados do Excel
        print("1. Carregando dados do Excel...")
        df_original = carregar_dados_excel()
        
        if df_original is None:
            print("Falha ao carregar dados!")
            return False
        
        # 2. Processa os dados
        print("\n2. Processando dados...")
        df_processado = processar_dados(df_original)
        
        if df_processado is None:
            print("Falha no processamento!")
            return False
        
        # 4. Exporta resultado
        print("\n4. Exportando resultado...")
        arquivo_exportado = exportar_resultado(df_processado)
        
        if arquivo_exportado:
            print(f"\n=== PROCESSO CONCLUÍDO COM SUCESSO ===")
            print(f"Arquivo gerado: {arquivo_exportado}")
            print(f"Colunas: COD_FC, tipo_de_ocorrencia, detalhe_nome_fc")
            return True
        else:
            print(f"\n=== PROCESSO CONCLUÍDO COM ERROS ===")
            return False
        
    except Exception as e:
        print(f"Erro geral no processo: {e}")
        import traceback
        traceback.print_exc()
        return False

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    executar_extracao_simples()