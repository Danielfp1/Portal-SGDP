# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular a coluna qtd_alunos na tabela SGDP_SISTEMA_DE_FCS_GERAL
   baseado no arquivo Excel fcs_geral.xlsx com duas planilhas."""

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
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Configurações
# =================================================================================================================================================================

caminho_arquivo = r"C:\Users\70462036103\Documents\dados_fcs\fcs_geral.xlsx"
planilha_esquerda = "Planilha1"  # Ajuste conforme necessário
planilha_direita = "Planilha2"   # Ajuste conforme necessário

# =================================================================================================================================================================
# Funções de Carregamento Excel
# =================================================================================================================================================================

def carregar_dados_excel():
    """
    Carrega os dados das duas planilhas do arquivo Excel.
    """
    try:
        print(f"\n=== CARREGANDO DADOS DO EXCEL ===")
        print(f"Arquivo: {caminho_arquivo}")
        
        # Verifica se o arquivo existe
        if not os.path.exists(caminho_arquivo):
            print(f"ERRO: Arquivo não encontrado: {caminho_arquivo}")
            return None
        
        dados_combinados = []
        
        # Carrega planilha esquerda (Sheet1)
        try:
            print(f"\nCarregando planilha esquerda: {planilha_esquerda}")
            df_esquerda = pd.read_excel(caminho_arquivo, sheet_name=planilha_esquerda)
            
            print(f"Registros na planilha esquerda: {len(df_esquerda)}")
            print(f"Colunas encontradas: {list(df_esquerda.columns)}")
            
            # Verifica se as colunas necessárias existem
            if 'Qtd Alunos' in df_esquerda.columns and 'Símbolo' in df_esquerda.columns:
                # Remove registros com valores nulos
                df_esquerda_limpo = df_esquerda.dropna(subset=['Qtd Alunos', 'Símbolo'])
                print(f"Registros válidos na planilha esquerda: {len(df_esquerda_limpo)}")
                
                for _, row in df_esquerda_limpo.iterrows():
                    dados_combinados.append({
                        'simbolo': str(row['Símbolo']).strip(),
                        'qtd_alunos': row['Qtd Alunos'],
                        'origem': 'planilha_esquerda'
                    })
            else:
                print(f"AVISO: Colunas 'Qtd Alunos' ou 'Símbolo' não encontradas na planilha esquerda")
                
        except Exception as e:
            print(f"ERRO ao carregar planilha esquerda: {e}")
        
        # Carrega planilha direita (Sheet2)
        try:
            print(f"\nCarregando planilha direita: {planilha_direita}")
            df_direita = pd.read_excel(caminho_arquivo, sheet_name=planilha_direita)
            
            print(f"Registros na planilha direita: {len(df_direita)}")
            print(f"Colunas encontradas: {list(df_direita.columns)}")
            
            # Verifica se as colunas necessárias existem
            if 'Qtd Alunos' in df_direita.columns and 'Símbolo' in df_direita.columns:
                # Remove registros com valores nulos
                df_direita_limpo = df_direita.dropna(subset=['Qtd Alunos', 'Símbolo'])
                print(f"Registros válidos na planilha direita: {len(df_direita_limpo)}")
                
                for _, row in df_direita_limpo.iterrows():
                    dados_combinados.append({
                        'simbolo': str(row['Símbolo']).strip(),
                        'qtd_alunos': row['Qtd Alunos'],
                        'origem': 'planilha_direita'
                    })
            else:
                print(f"AVISO: Colunas 'Qtd Alunos' ou 'Símbolo' não encontradas na planilha direita")
                
        except Exception as e:
            print(f"ERRO ao carregar planilha direita: {e}")
        
        print(f"\n=== RESUMO DO CARREGAMENTO ===")
        print(f"Total de registros combinados: {len(dados_combinados)}")
        
        # Mostra alguns exemplos
        if dados_combinados:
            print(f"\nExemplos (primeiros 5):")
            for i, dados in enumerate(dados_combinados[:5]):
                print(f"  {i+1}. Símbolo: {dados['simbolo']} | Qtd Alunos: {dados['qtd_alunos']} | Origem: {dados['origem']}")
        
        # Verifica duplicatas por símbolo
        simbolos = [d['simbolo'] for d in dados_combinados]
        simbolos_unicos = set(simbolos)
        
        if len(simbolos) != len(simbolos_unicos):
            print(f"\nAVISO: Encontradas duplicatas!")
            print(f"Total de registros: {len(simbolos)}")
            print(f"Símbolos únicos: {len(simbolos_unicos)}")
            
            # Mostra duplicatas
            from collections import Counter
            contador = Counter(simbolos)
            duplicatas = {k: v for k, v in contador.items() if v > 1}
            
            if duplicatas:
                print(f"Símbolos duplicados:")
                for simbolo, count in duplicatas.items():
                    print(f"  - {simbolo}: {count} ocorrências")
        
        return dados_combinados
        
    except Exception as e:
        print(f"Erro ao carregar arquivo Excel: {e}")
        import traceback
        traceback.print_exc()
        return None

# =================================================================================================================================================================
# Funções de Análise da Base
# =================================================================================================================================================================

def analisar_tabela_fcs_geral():
    """
    Analisa a estrutura e dados da tabela SGDP_SISTEMA_DE_FCS_GERAL.
    """
    try:
        print(f"\n=== ANÁLISE DA TABELA SGDP_SISTEMA_DE_FCS_GERAL ===")
        
        # Estrutura da tabela
        query_colunas = text("""
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = 'SGDP_SISTEMA_DE_FCS_GERAL'
            ORDER BY ORDINAL_POSITION
        """)
        
        colunas = db.session.execute(query_colunas).fetchall()
        
        print(f"Estrutura da tabela:")
        for coluna in colunas:
            print(f"  - {coluna.COLUMN_NAME}: {coluna.DATA_TYPE} (NULL: {coluna.IS_NULLABLE})")
        
        # Estatísticas gerais
        query_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(DISTINCT simbolo) as simbolos_unicos,
                COUNT(qtd_alunos) as com_qtd_alunos,
                COUNT(*) - COUNT(qtd_alunos) as sem_qtd_alunos
            FROM SGDP_SISTEMA_DE_FCS_GERAL
        """)
        
        stats = db.session.execute(query_stats).first()
        
        print(f"\nEstatísticas:")
        print(f"  - Total de registros: {stats.total_registros}")
        print(f"  - Símbolos únicos: {stats.simbolos_unicos}")
        print(f"  - Com qtd_alunos: {stats.com_qtd_alunos}")
        print(f"  - Sem qtd_alunos: {stats.sem_qtd_alunos}")
        
        # Exemplos de registros
        query_exemplos = text("""
            SELECT TOP 10 
                id, simbolo, descricao, qtd_alunos
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            ORDER BY id
        """)
        
        exemplos = db.session.execute(query_exemplos).fetchall()
        
        print(f"\nExemplos de registros:")
        for exemplo in exemplos:
            print(f"  - ID: {exemplo.id} | Símbolo: {exemplo.simbolo} | Qtd Alunos: {exemplo.qtd_alunos} | Descrição: {exemplo.descricao[:50]}...")
        
        return True
        
    except Exception as e:
        print(f"Erro ao analisar tabela: {e}")
        return False

def verificar_correspondencias(dados_excel):
    """
    Verifica correspondências entre dados do Excel e a tabela.
    """
    try:
        print(f"\n=== VERIFICAÇÃO DE CORRESPONDÊNCIAS ===")
        
        if not dados_excel:
            print("Nenhum dado do Excel para verificar")
            return {}
        
        # Busca todos os símbolos da tabela
        query_simbolos_bd = text("""
            SELECT id, simbolo, qtd_alunos
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            ORDER BY simbolo
        """)
        
        simbolos_bd = db.session.execute(query_simbolos_bd).fetchall()
        
        print(f"Símbolos na base de dados: {len(simbolos_bd)}")
        
        # Cria dicionário para busca rápida
        simbolos_bd_dict = {str(row.simbolo).strip(): row for row in simbolos_bd}
        
        correspondencias = {}
        nao_encontrados = []
        ja_preenchidos = []
        
        for dados in dados_excel:
            simbolo_excel = dados['simbolo']
            qtd_alunos_excel = dados['qtd_alunos']
            
            if simbolo_excel in simbolos_bd_dict:
                registro_bd = simbolos_bd_dict[simbolo_excel]
                
                if registro_bd.qtd_alunos is not None:
                    ja_preenchidos.append({
                        'simbolo': simbolo_excel,
                        'qtd_atual': registro_bd.qtd_alunos,
                        'qtd_nova': qtd_alunos_excel,
                        'id': registro_bd.id
                    })
                else:
                    correspondencias[simbolo_excel] = {
                        'id': registro_bd.id,
                        'qtd_alunos': qtd_alunos_excel,
                        'origem': dados['origem']
                    }
            else:
                nao_encontrados.append(simbolo_excel)
        
        print(f"\n=== RESULTADOS DA VERIFICAÇÃO ===")
        print(f"Correspondências encontradas (para atualizar): {len(correspondencias)}")
        print(f"Já preenchidos na base: {len(ja_preenchidos)}")
        print(f"Não encontrados na base: {len(nao_encontrados)}")
        
        # Mostra alguns exemplos
        if correspondencias:
            print(f"\nExemplos de correspondências (primeiros 5):")
            for i, (simbolo, dados) in enumerate(list(correspondencias.items())[:5]):
                print(f"  {i+1}. Símbolo: {simbolo} | ID: {dados['id']} | Qtd Alunos: {dados['qtd_alunos']}")
        
        if ja_preenchidos:
            print(f"\nExemplos já preenchidos (primeiros 5):")
            for i, dados in enumerate(ja_preenchidos[:5]):
                print(f"  {i+1}. Símbolo: {dados['simbolo']} | Atual: {dados['qtd_atual']} | Nova: {dados['qtd_nova']}")
        
        if nao_encontrados:
            print(f"\nSímbolos não encontrados (primeiros 10):")
            for i, simbolo in enumerate(nao_encontrados[:10]):
                print(f"  {i+1}. {simbolo}")
        
        return correspondencias
        
    except Exception as e:
        print(f"Erro ao verificar correspondências: {e}")
        import traceback
        traceback.print_exc()
        return {}

# =================================================================================================================================================================
# Função de Atualização
# =================================================================================================================================================================

def atualizar_qtd_alunos(correspondencias):
    """
    Atualiza a coluna qtd_alunos na tabela SGDP_SISTEMA_DE_FCS_GERAL.
    """
    try:
        print(f"\n=== ATUALIZANDO QTD_ALUNOS ===")
        
        if not correspondencias:
            print("Nenhuma correspondência para atualizar!")
            return False
        
        total_atualizacoes = len(correspondencias)
        atualizados = 0
        erros = 0
        
        print(f"Atualizando {total_atualizacoes} registros...")
        print("="*80)
        
        for i, (simbolo, dados) in enumerate(correspondencias.items()):
            try:
                print(f"\n[{i+1:4d}/{total_atualizacoes}] Atualizando:")
                print(f"  Símbolo: {simbolo}")
                print(f"  ID: {dados['id']}")
                print(f"  Qtd Alunos: {dados['qtd_alunos']}")
                print(f"  Origem: {dados['origem']}")
                
                # Query de atualização
                query_update = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_GERAL 
                    SET qtd_alunos = :qtd_alunos,
                        atualizado_em = :atualizado_em
                    WHERE id = :id
                """)
                
                resultado = db.session.execute(query_update, {
                    'qtd_alunos': dados['qtd_alunos'],
                    'atualizado_em': datetime.now(),
                    'id': dados['id']
                })
                
                if resultado.rowcount > 0:
                    atualizados += 1
                    print(f"  RESULTADO: ATUALIZADO")
                else:
                    erros += 1
                    print(f"  RESULTADO: ERRO - Nenhuma linha afetada")
                
                # Commit a cada 50 registros
                if (i + 1) % 50 == 0:
                    db.session.commit()
                    print(f"\n  COMMIT realizado após {i+1} registros")
                    print(f"  Progresso: {((i+1)/total_atualizacoes*100):.1f}%")
                
            except Exception as e:
                print(f"  ERRO: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        # Relatório final
        print("\n" + "="*80)
        print("=== RESUMO DA ATUALIZAÇÃO ===")
        print(f"Total de registros processados: {total_atualizacoes}")
        print(f"Registros atualizados: {atualizados}")
        print(f"Erros encontrados: {erros}")
        print(f"Taxa de sucesso: {(atualizados / total_atualizacoes * 100):.1f}%")
        
        # Verifica resultado final
        query_final_count = text("""
            SELECT COUNT(*) as com_qtd_alunos
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE qtd_alunos IS NOT NULL
        """)
        
        total_final = db.session.execute(query_final_count).first()
        print(f"\nTotal de registros com qtd_alunos após atualização: {total_final.com_qtd_alunos}")
        
        return True
        
    except Exception as e:
        print(f"Erro geral na atualização: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_processo_completo():
    """
    Executa o processo completo de atualização da qtd_alunos.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO DE ATUALIZAÇÃO QTD_ALUNOS ===\n")
        
        # 1. Analisa tabela atual
        print("ETAPA 1: Analisando tabela SGDP_SISTEMA_DE_FCS_GERAL...")
        if not analisar_tabela_fcs_geral():
            print("Falha na análise da tabela!")
            return False
        
        # 2. Carrega dados do Excel
        print("\nETAPA 2: Carregando dados do Excel...")
        dados_excel = carregar_dados_excel()
        
        if not dados_excel:
            print("Falha ao carregar dados do Excel!")
            return False
        
        # 3. Verifica correspondências
        print("\nETAPA 3: Verificando correspondências...")
        correspondencias = verificar_correspondencias(dados_excel)
        
        if not correspondencias:
            print("Nenhuma correspondência encontrada para atualizar!")
            return False
        
        # 4. Confirma atualização
        print(f"\n--- CONFIRMAÇÃO ---")
        print(f"Registros prontos para atualização: {len(correspondencias)}")
        
        resposta = input(f"\nDeseja atualizar {len(correspondencias)} registros na tabela SGDP_SISTEMA_DE_FCS_GERAL? (s/n): ").strip().lower()
        
        if resposta == 's':
            print("\nETAPA 4: Atualizando registros...")
            sucesso = atualizar_qtd_alunos(correspondencias)
            
            if sucesso:
                print("\n=== PROCESSO CONCLUÍDO COM SUCESSO ===")
                return True
            else:
                print("\n=== PROCESSO CONCLUÍDO COM ERROS ===")
                return False
        else:
            print("\nAtualização cancelada pelo usuário.")
            return False

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    print("=== SCRIPT DE ATUALIZAÇÃO QTD_ALUNOS ===\n")
    
    try:
        executar_processo_completo()
            
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
        import traceback
        traceback.print_exc()