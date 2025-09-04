# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script simplificado para buscar o nome_analitico de cada vínculo do Excel
   nas tabelas SGDP_VINCULOS e SGDP_UNIDADES."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import pandas as pd
from datetime import datetime
from sqlalchemy import text

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Configurações
# =================================================================================================================================================================

# Configuração do arquivo Excel de entrada
ARQUIVO_EXCEL_ENTRADA = "vinculos_lotacoes.xlsx"
PLANILHA_ENTRADA = "Planilha1"

# =================================================================================================================================================================
# Funções Auxiliares
# =================================================================================================================================================================

def padronizar_vinculo(valor):
    """
    Padroniza o valor do vínculo para string, removendo espaços e tratando valores nulos.
    """
    if pd.isna(valor) or valor is None:
        return ""
    
    # Converte para string e remove espaços
    valor_str = str(valor).strip()
    
    # Remove .0 se for um número inteiro convertido para string
    if valor_str.endswith('.0'):
        valor_str = valor_str[:-2]
    
    return valor_str

def normalizar_colunas_vinculo(df, nome_coluna='vinculo'):
    """
    Normaliza a coluna vínculo em um DataFrame.
    """
    if nome_coluna in df.columns:
        df[nome_coluna] = df[nome_coluna].apply(padronizar_vinculo)
        # Remove vínculos vazios
        df = df[df[nome_coluna] != '']
    
    return df

# =================================================================================================================================================================
# Funções de Carregamento de Dados
# =================================================================================================================================================================

def carregar_dados_excel(caminho_arquivo, nome_planilha=None):
    """
    Carrega dados do arquivo Excel com a coluna vinculo.
    """
    try:
        print("=== CARREGANDO DADOS DO EXCEL ===")
        
        # Tenta diferentes localizações para o arquivo
        caminhos_possiveis = [
            r"C:\Users\70462036103\Documents\vinculos_lotacoes.xlsx",
            caminho_arquivo,
            os.path.join(os.getcwd(), caminho_arquivo),
            os.path.join(os.path.expanduser("~"), "Desktop", caminho_arquivo),
            os.path.join(os.path.expanduser("~"), "Documents", caminho_arquivo)
        ]
        
        df_excel = None
        caminho_usado = None
        
        for caminho in caminhos_possiveis:
            try:
                if os.path.exists(caminho):
                    if nome_planilha:
                        df_excel = pd.read_excel(caminho, sheet_name=nome_planilha)
                    else:
                        df_excel = pd.read_excel(caminho)
                    caminho_usado = caminho
                    break
            except Exception as e:
                print(f"Erro ao tentar ler {caminho}: {e}")
                continue
        
        if df_excel is None:
            print(f"Arquivo {caminho_arquivo} não encontrado nos caminhos:")
            for caminho in caminhos_possiveis:
                print(f"  - {caminho}")
            return None
        
        print(f"Arquivo carregado: {caminho_usado}")
        print(f"Registros encontrados: {len(df_excel)}")
        print(f"Colunas disponíveis: {list(df_excel.columns)}")
        
        # Busca pela coluna vínculo (aceita variações)
        coluna_vinculo = None
        for col in df_excel.columns:
            if 'vinculo' in col.lower() or 'vínculo' in col.lower():
                coluna_vinculo = col
                break
        
        if coluna_vinculo is None:
            print("Coluna 'vinculo' não encontrada!")
            print("Colunas disponíveis no Excel:")
            for i, col in enumerate(df_excel.columns, 1):
                print(f"  {i:2d}. {col}")
            return None
        
        # Renomeia para padronizar
        if coluna_vinculo != 'vinculo':
            print(f"Coluna 'vinculo' encontrada como '{coluna_vinculo}'")
            df_excel = df_excel.rename(columns={coluna_vinculo: 'vinculo'})
        
        # Remove registros com valores nulos na coluna vínculo
        df_limpo = df_excel.dropna(subset=['vinculo'])
        print(f"Registros válidos após limpeza: {len(df_limpo)}")
        
        # Padroniza a coluna vínculo
        print("Padronizando coluna vínculo...")
        df_limpo = normalizar_colunas_vinculo(df_limpo, 'vinculo')
        print(f"Registros após padronização: {len(df_limpo)}")
        
        # Mostra vínculos únicos
        vinculos_unicos = df_limpo['vinculo'].nunique()
        print(f"Vínculos únicos: {vinculos_unicos}")
        
        # Mostra amostra dos dados
        print(f"\nAmostra dos vínculos (primeiros 10):")
        for i, vinculo in enumerate(df_limpo['vinculo'].head(10)):
            print(f"  {i+1:2d}. '{vinculo}' (tipo: {type(vinculo)})")
        
        return df_limpo
        
    except Exception as e:
        print(f"Erro ao carregar dados do Excel: {e}")
        import traceback
        traceback.print_exc()
        return None

def buscar_nomes_analiticos_vinculos(vinculos_lista):
    """
    Busca os nomes analíticos dos vínculos na base de dados.
    """
    try:
        print(f"\n=== BUSCANDO NOMES ANALÍTICOS DOS VÍNCULOS ===")
        print(f"Total de vínculos para buscar: {len(vinculos_lista)}")
        
        if not vinculos_lista:
            return pd.DataFrame()
        
        # Padroniza e remove duplicatas
        vinculos_padronizados = [padronizar_vinculo(v) for v in vinculos_lista]
        vinculos_unicos = list(set(v for v in vinculos_padronizados if v != ''))
        
        print(f"Vínculos únicos para buscar: {len(vinculos_unicos)}")
        
        if not vinculos_unicos:
            print("Nenhum vínculo válido para buscar!")
            return pd.DataFrame()
        
        # Mostra alguns exemplos dos vínculos que serão buscados
        print("Exemplos de vínculos que serão buscados:")
        for i, vinculo in enumerate(vinculos_unicos[:5]):
            print(f"  {i+1:2d}. '{vinculo}'")
        
        # Cria lista de parâmetros para a query IN
        vinculos_str = "', '".join(vinculos_unicos)
        
        query_nomes = text(f"""
            SELECT 
                v.id as vinculo_id,
                v.vinculo,
                v.unidade_id,
                u.nome_analitico,
                u.nome_folha
            FROM SGDP_VINCULOS v
            LEFT JOIN SGDP_UNIDADES u ON v.unidade_id = u.id
            WHERE v.vinculo IN ('{vinculos_str}')
            ORDER BY v.vinculo
        """)
        
        print("Executando query no banco de dados...")
        resultados = db.session.execute(query_nomes).fetchall()
        
        # Converte para DataFrame
        dados_vinculos = []
        for resultado in resultados:
            # Padroniza o vínculo do banco também
            vinculo_padronizado = padronizar_vinculo(resultado.vinculo)
            
            dados_vinculos.append({
                'vinculo': vinculo_padronizado,
                'vinculo_id': resultado.vinculo_id,
                'unidade_id': resultado.unidade_id,
                'nome_analitico': resultado.nome_analitico,
                'nome_folha': resultado.nome_folha
            })
        
        df_vinculos = pd.DataFrame(dados_vinculos)
        
        print(f"Vínculos encontrados no banco: {len(df_vinculos)}")
        
        # Estatísticas
        if not df_vinculos.empty:
            vinculos_com_unidade = df_vinculos['unidade_id'].notna().sum()
            vinculos_sem_unidade = df_vinculos['unidade_id'].isna().sum()
            vinculos_com_nome_analitico = df_vinculos['nome_analitico'].notna().sum()
            
            print(f"Vínculos com unidade_id: {vinculos_com_unidade}")
            print(f"Vínculos sem unidade_id: {vinculos_sem_unidade}")
            print(f"Vínculos com nome_analitico: {vinculos_com_nome_analitico}")
            
            # Mostra tipos de dados
            print(f"Tipo da coluna vínculo no banco: {df_vinculos['vinculo'].dtype}")
        
        # Mostra vínculos não encontrados
        vinculos_encontrados = set(df_vinculos['vinculo'].astype(str))
        vinculos_nao_encontrados = set(vinculos_unicos) - vinculos_encontrados
        
        if vinculos_nao_encontrados:
            print(f"\nVínculos não encontrados no banco ({len(vinculos_nao_encontrados)}):")
            for i, vinculo in enumerate(sorted(vinculos_nao_encontrados)[:10]):
                print(f"  {i+1:2d}. '{vinculo}'")
            if len(vinculos_nao_encontrados) > 10:
                print(f"  ... e mais {len(vinculos_nao_encontrados) - 10} vínculos")
        
        # Mostra amostra dos dados encontrados
        if not df_vinculos.empty:
            print(f"\nAmostra dos dados encontrados (primeiros 5):")
            for i, (_, row) in enumerate(df_vinculos.head().iterrows()):
                print(f"  {i+1:2d}. Vínculo: '{row['vinculo']}' -> Nome: '{row['nome_analitico']}'")
        
        return df_vinculos
        
    except Exception as e:
        print(f"Erro ao buscar nomes analíticos: {e}")
        import traceback
        traceback.print_exc()
        return pd.DataFrame()

# =================================================================================================================================================================
# Função de Combinação de Dados
# =================================================================================================================================================================

def combinar_dados_excel_banco(df_excel, df_banco):
    """
    Combina os dados do Excel com os dados do banco.
    """
    try:
        print(f"\n=== COMBINANDO DADOS ===")
        
        print(f"Dados do Excel: {len(df_excel)} registros")
        print(f"Dados do banco: {len(df_banco)} registros")
        
        # Verifica os tipos das colunas antes do merge
        print(f"Tipo da coluna 'vinculo' no Excel: {df_excel['vinculo'].dtype}")
        if not df_banco.empty:
            print(f"Tipo da coluna 'vinculo' no banco: {df_banco['vinculo'].dtype}")
        
        # Garante que ambas as colunas sejam string
        df_excel_copy = df_excel.copy()
        df_excel_copy['vinculo'] = df_excel_copy['vinculo'].astype(str)
        
        if not df_banco.empty:
            df_banco_copy = df_banco.copy()
            df_banco_copy['vinculo'] = df_banco_copy['vinculo'].astype(str)
            
            # Mostra alguns exemplos para debug
            print("\nExemplos de vínculos para merge:")
            print("Do Excel:")
            for i, vinculo in enumerate(df_excel_copy['vinculo'].head(3)):
                print(f"  '{vinculo}'")
            print("Do banco:")
            for i, vinculo in enumerate(df_banco_copy['vinculo'].head(3)):
                print(f"  '{vinculo}'")
        else:
            df_banco_copy = pd.DataFrame(columns=['vinculo', 'vinculo_id', 'unidade_id', 'nome_analitico', 'nome_folha'])
            df_banco_copy['vinculo'] = df_banco_copy['vinculo'].astype(str)
            print("Banco de dados vazio - criando DataFrame vazio para merge")
        
        # Merge dos dados (LEFT JOIN para manter todos os vínculos do Excel)
        print("Executando merge...")
        df_resultado = pd.merge(
            df_excel_copy,
            df_banco_copy[['vinculo', 'vinculo_id', 'unidade_id', 'nome_analitico', 'nome_folha']],
            on='vinculo',
            how='left'
        )
        
        print(f"Total de registros após combinação: {len(df_resultado)}")
        
        # Estatísticas
        total_registros = len(df_resultado)
        com_nome_analitico = df_resultado['nome_analitico'].notna().sum()
        sem_nome_analitico = total_registros - com_nome_analitico
        
        print(f"Registros com nome_analitico: {com_nome_analitico}")
        print(f"Registros sem nome_analitico: {sem_nome_analitico}")
        
        if total_registros > 0:
            taxa_encontrados = (com_nome_analitico / total_registros) * 100
            print(f"Taxa de vínculos encontrados: {taxa_encontrados:.1f}%")
        
        # Mostra alguns exemplos do resultado
        print(f"\nExemplos do resultado (primeiros 3):")
        for i, (_, row) in enumerate(df_resultado.head(3).iterrows()):
            nome = row.get('nome_analitico', 'N/A')
            print(f"  {i+1:2d}. Vínculo: '{row['vinculo']}' -> Nome: '{nome}'")
        
        return df_resultado
        
    except Exception as e:
        print(f"Erro ao combinar dados: {e}")
        import traceback
        traceback.print_exc()
        return None

# =================================================================================================================================================================
# Função de Exportação
# =================================================================================================================================================================

def exportar_nomes_analiticos(df_resultado, nome_arquivo=None):
    """
    Exporta os nomes analíticos para um arquivo Excel.
    """
    try:
        print(f"\n=== EXPORTANDO RESULTADO ===")
        
        if df_resultado is None or df_resultado.empty:
            print("Nenhum dado para exportar!")
            return False
        
        # Define nome do arquivo se não fornecido
        if not nome_arquivo:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            nome_arquivo = f"vinculos_nomes_analiticos_{timestamp}.xlsx"
        
        print(f"Criando arquivo: {nome_arquivo}")
        
        # Prepara DataFrame para exportação
        df_export = df_resultado.copy()
        
        # Reordena colunas para melhor visualização
        colunas_principais = ['vinculo', 'nome_analitico', 'nome_folha', 'unidade_id', 'vinculo_id']
        colunas_existentes = [col for col in colunas_principais if col in df_export.columns]
        outras_colunas = [col for col in df_export.columns if col not in colunas_principais]
        
        ordem_colunas = colunas_existentes + outras_colunas
        df_export = df_export.reindex(columns=ordem_colunas)
        
        # Cria estatísticas para exportação
        total_registros = len(df_export)
        com_nome_analitico = df_export['nome_analitico'].notna().sum()
        sem_nome_analitico = total_registros - com_nome_analitico
        vinculos_unicos = df_export['vinculo'].nunique()
        
        df_estatisticas = pd.DataFrame([
            {'Métrica': 'Total de Registros', 'Valor': total_registros},
            {'Métrica': 'Vínculos Únicos', 'Valor': vinculos_unicos},
            {'Métrica': 'Com nome_analitico', 'Valor': com_nome_analitico},
            {'Métrica': 'Sem nome_analitico', 'Valor': sem_nome_analitico},
            {'Métrica': 'Taxa de Sucesso (%)', 'Valor': f"{(com_nome_analitico/total_registros*100):.1f}%" if total_registros > 0 else "0%"}
        ])
        
        # Cria resumo por nome_analitico
        df_resumo_nomes = pd.DataFrame()
        if com_nome_analitico > 0:
            df_resumo_nomes = df_export[df_export['nome_analitico'].notna()]['nome_analitico'].value_counts().reset_index()
            df_resumo_nomes.columns = ['nome_analitico', 'quantidade_vinculos']
        
        # Cria o arquivo Excel
        with pd.ExcelWriter(nome_arquivo, engine='openpyxl') as writer:
            # Aba principal com todos os resultados
            df_export.to_excel(writer, sheet_name='Vinculos_Nomes_Analiticos', index=False)
            
            # Aba apenas com vínculos encontrados
            df_encontrados = df_export[df_export['nome_analitico'].notna()]
            if not df_encontrados.empty:
                df_encontrados.to_excel(writer, sheet_name='Vinculos_Encontrados', index=False)
            
            # Aba apenas com vínculos não encontrados
            df_nao_encontrados = df_export[df_export['nome_analitico'].isna()]
            if not df_nao_encontrados.empty:
                df_nao_encontrados.to_excel(writer, sheet_name='Vinculos_Nao_Encontrados', index=False)
            
            # Aba com estatísticas
            df_estatisticas.to_excel(writer, sheet_name='Estatisticas', index=False)
            
            # Aba com resumo por nome_analitico
            if not df_resumo_nomes.empty:
                df_resumo_nomes.to_excel(writer, sheet_name='Resumo_Nomes_Analiticos', index=False)
        
        print(f"Arquivo Excel criado com sucesso: {nome_arquivo}")
        print(f"Abas criadas:")
        print(f"  - Vinculos_Nomes_Analiticos: {len(df_export)} registros")
        if not df_encontrados.empty:
            print(f"  - Vinculos_Encontrados: {len(df_encontrados)} registros")
        if not df_nao_encontrados.empty:
            print(f"  - Vinculos_Nao_Encontrados: {len(df_nao_encontrados)} registros")
        print(f"  - Estatisticas: {len(df_estatisticas)} métricas")
        if not df_resumo_nomes.empty:
            print(f"  - Resumo_Nomes_Analiticos: {len(df_resumo_nomes)} nomes únicos")
        
        return True
        
    except Exception as e:
        print(f"Erro ao exportar resultado: {e}")
        import traceback
        traceback.print_exc()
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_busca_nomes_analiticos(arquivo_excel=None, planilha=None):
    """
    Executa todo o processo de busca de nomes analíticos.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO DE BUSCA DE NOMES ANALÍTICOS ===\n")
        
        # Define arquivo padrão se não fornecido
        if not arquivo_excel:
            arquivo_excel = ARQUIVO_EXCEL_ENTRADA
        
        if not planilha:
            planilha = PLANILHA_ENTRADA
        
        # 1. Carrega dados do Excel
        print("1. Carregando dados do arquivo Excel...")
        df_excel = carregar_dados_excel(arquivo_excel, planilha)
        
        if df_excel is None or df_excel.empty:
            print("Falha ao carregar dados do Excel!")
            return False
        
        # 2. Busca nomes analíticos no banco
        print("\n2. Buscando nomes analíticos no banco...")
        vinculos_lista = df_excel['vinculo'].tolist()
        df_banco = buscar_nomes_analiticos_vinculos(vinculos_lista)
        
        # 3. Combina dados (mesmo se não encontrar nada no banco)
        print("\n3. Combinando dados...")
        df_resultado = combinar_dados_excel_banco(df_excel, df_banco)
        
        if df_resultado is None:
            print("Falha na combinação de dados!")
            return False
        
        # 4. Exporta resultado
        print("\n4. Exportando resultado...")
        sucesso = exportar_nomes_analiticos(df_resultado)
        
        if sucesso:
            print("\n=== PROCESSO CONCLUÍDO COM SUCESSO ===")
            return True
        else:
            print("\n=== PROCESSO CONCLUÍDO COM ERROS ===")
            return False

# =================================================================================================================================================================
# Função para Execução com Parâmetros Customizados
# =================================================================================================================================================================

def executar_busca_customizada(arquivo_excel, planilha=None, nome_arquivo_saida=None):
    """
    Executa a busca com parâmetros customizados.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print(f"=== BUSCA CUSTOMIZADA ===")
        print(f"Arquivo de entrada: {arquivo_excel}")
        if planilha:
            print(f"Planilha: {planilha}")
        
        # Carrega dados
        df_excel = carregar_dados_excel(arquivo_excel, planilha)
        if df_excel is None or df_excel.empty:
            return False
        
        # Busca nomes analíticos
        vinculos_lista = df_excel['vinculo'].tolist()
        df_banco = buscar_nomes_analiticos_vinculos(vinculos_lista)
        
        # Combina dados
        df_resultado = combinar_dados_excel_banco(df_excel, df_banco)
        if df_resultado is None:
            return False
        
        # Exporta com nome customizado
        return exportar_nomes_analiticos(df_resultado, nome_arquivo_saida)

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    # Execução padrão
    executar_busca_nomes_analiticos()
    
    # Exemplos de uso customizado:
    # executar_busca_customizada("meu_arquivo.xlsx", "Planilha1", "resultado_customizado.xlsx")