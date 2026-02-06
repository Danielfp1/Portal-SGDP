# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular apenas SGDP_SISTEMA_DE_FCS_RAMIFICADO
   inserindo apenas lado direito, exceto duplicatas de FCEGE e GRATSECAF."""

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

# =================================================================================================================================================================
# Funções de Análise Atualizadas
# =================================================================================================================================================================

def analisar_estrutura_atual():
    """
    Analisa a estrutura atual das tabelas FCS.
    """
    try:
        print("=== ANÁLISE DA ESTRUTURA ATUAL ===\n")
        
        # Análise SGDP_SISTEMA_DE_FCS_GERAL
        print("--- SGDP_SISTEMA_DE_FCS_GERAL ---")
        
        query_geral_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(DISTINCT simbolo) as simbolos_unicos,
                COUNT(DISTINCT tabela_origem) as tabelas_origem
            FROM SGDP_SISTEMA_DE_FCS_GERAL
        """)
        
        stats_geral = db.session.execute(query_geral_stats).first()
        
        print(f"Total de registros: {stats_geral.total_registros}")
        print(f"Símbolos únicos: {stats_geral.simbolos_unicos}")
        print(f"Tabelas origem: {stats_geral.tabelas_origem}")
        
        # Análise SGDP_SISTEMA_DE_FCS_RAMIFICADO
        print(f"\n--- SGDP_SISTEMA_DE_FCS_RAMIFICADO ---")
        
        query_ramificado_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(DISTINCT fc_id) as fcs_unicos,
                COUNT(CASE WHEN caracteristica IS NOT NULL THEN 1 END) as registros_com_caracteristica
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
        """)
        
        stats_ramificado = db.session.execute(query_ramificado_stats).first()
        
        print(f"Total de registros: {stats_ramificado.total_registros}")
        print(f"FCs únicos: {stats_ramificado.fcs_unicos}")
        print(f"Registros com característica: {stats_ramificado.registros_com_caracteristica}")
        
        # Verifica FCs sem ramificação
        query_sem_ramificacao = text("""
            SELECT COUNT(*) as sem_ramificacao
            FROM SGDP_SISTEMA_DE_FCS_GERAL g
            LEFT JOIN SGDP_SISTEMA_DE_FCS_RAMIFICADO r ON g.id = r.fc_id
            WHERE r.fc_id IS NULL
        """)
        
        sem_ramificacao = db.session.execute(query_sem_ramificacao).first()
        print(f"FCs sem ramificação: {sem_ramificacao.sem_ramificacao}")
        
        return True
        
    except Exception as e:
        print(f"Erro ao analisar estrutura: {e}")
        return False

def carregar_dados_planilha():
    """
    Carrega dados das duas abas da planilha Excel.
    """
    try:
        print(f"\n=== CARREGANDO DADOS DA PLANILHA ===")
        print(f"Arquivo: {caminho_arquivo}")
        
        # Carrega aba 1 (lado esquerdo)
        print("\nCarregando Sheet 1 (Lado Esquerdo)...")
        df_esquerdo = pd.read_excel(caminho_arquivo, sheet_name=0)
        
        print(f"  - Linhas: {len(df_esquerdo)}")
        print(f"  - Colunas: {list(df_esquerdo.columns)}")
        
        # Mapeia colunas da planilha para nomes padrão
        mapeamento_colunas = {}
        for col in df_esquerdo.columns:
            col_lower = col.lower().strip()
            if 'símbolo' in col_lower:
                mapeamento_colunas['simbolo'] = col
            elif 'valor' in col_lower:
                mapeamento_colunas['valor'] = col
            elif 'qtde' in col_lower or 'quantidade' in col_lower:
                mapeamento_colunas['qtde'] = col
        
        print(f"  - Mapeamento de colunas: {mapeamento_colunas}")
        
        if 'simbolo' not in mapeamento_colunas:
            print("ERRO: Sheet 1 deve conter coluna 'símbolo'")
            return None, None
        
        # Renomeia colunas
        df_esquerdo = df_esquerdo.rename(columns=mapeamento_colunas)
        
        # Carrega aba 2 (lado direito)
        print("\nCarregando Sheet 2 (Lado Direito)...")
        df_direito = pd.read_excel(caminho_arquivo, sheet_name=1)
        
        print(f"  - Linhas: {len(df_direito)}")
        print(f"  - Colunas: {list(df_direito.columns)}")
        
        # Mesmo processo para o lado direito
        mapeamento_colunas_dir = {}
        for col in df_direito.columns:
            col_lower = col.lower().strip()
            if 'símbolo' in col_lower:
                mapeamento_colunas_dir['simbolo'] = col
            elif 'valor' in col_lower:
                mapeamento_colunas_dir['valor'] = col
            elif 'qtde' in col_lower or 'quantidade' in col_lower:
                mapeamento_colunas_dir['qtde'] = col
        
        print(f"  - Mapeamento de colunas: {mapeamento_colunas_dir}")
        
        if 'simbolo' not in mapeamento_colunas_dir:
            print("ERRO: Sheet 2 deve conter coluna 'símbolo'")
            return None, None
        
        # Renomeia colunas
        df_direito = df_direito.rename(columns=mapeamento_colunas_dir)
        
        # Limpa dados
        print("\nLimpando dados...")
        
        # Lado esquerdo
        df_esquerdo = df_esquerdo.dropna(subset=['Símbolo'])
        df_esquerdo = df_esquerdo[df_esquerdo['Símbolo'].astype(str).str.strip() != '']
        df_esquerdo['lado'] = 'esquerdo'
        
        # Preenche colunas faltantes com None
        for col in ['Valor', 'Qtde']:
            if col not in df_esquerdo.columns:
                df_esquerdo[col] = None
        
        # Lado direito
        df_direito = df_direito.dropna(subset=['Símbolo'])
        df_direito = df_direito[df_direito['Símbolo'].astype(str).str.strip() != '']
        df_direito['lado'] = 'direito'
        
        # Preenche colunas faltantes com None
        for col in ['Valor', 'Qtde']:
            if col not in df_direito.columns:
                df_direito[col] = None
        
        print(f"Dados limpos:")
        print(f"  - Lado esquerdo: {len(df_esquerdo)} registros")
        print(f"  - Lado direito: {len(df_direito)} registros")
        
        # Mostra amostras
        print(f"\nAmostra lado esquerdo (primeiros 3):")
        for i, row in df_esquerdo.head(3).iterrows():
            print(f"  {i+1}. {row['Símbolo']} | Valor: {row.get('Valor', 'N/A')} | Qtde: {row.get('Qtde', 'N/A')}")
        
        print(f"\nAmostra lado direito (primeiros 3):")
        for i, row in df_direito.head(3).iterrows():
            print(f"  {i+1}. {row['Símbolo']} | Valor: {row.get('Valor', 'N/A')} | Qtde: {row.get('Qtde', 'N/A')}")
        
        return df_esquerdo, df_direito
        
    except Exception as e:
        print(f"Erro ao carregar planilha: {e}")
        import traceback
        traceback.print_exc()
        return None, None

def filtrar_lado_direito_para_insercao(df_esquerdo, df_direito):
    """
    Filtra o lado direito removendo duplicatas de FCEGE e GRATSECAF.
    """
    try:
        print(f"\n=== FILTRANDO LADO DIREITO PARA INSERÇÃO ===")
        
        def criar_chave_duplicata(row):
            """Cria chave para identificar duplicatas FCEGE e GRATSECAF"""
            simbolo = str(row['Símbolo']).strip().upper()
            valor = row.get('Valor', None)
            qtde = row.get('Qtde', None)
            
            # Converte valores para string para comparação
            valor_str = str(valor) if pd.notnull(valor) else 'NULL'
            qtde_str = str(qtde) if pd.notnull(qtde) else 'NULL'
            
            return (simbolo, valor_str, qtde_str)
        
        def verificar_se_excluido(simbolo):
            """Verifica se o símbolo deve ser excluído"""
            simbolo_upper = simbolo.upper().strip()
            
            # Lista de padrões para exclusão
            # excluidos_exatos = ['FCCPMT', 'FCAMT', 'FCEAGRO-DIR', 'FCEFLOR-DIR', 'FCECECA-DIR']
            excluidos_prefixos = ['FCEGE', 'GRATSECAF', 'FCCPMT', 'FCAMT', 'FCEAGRO-DIR', 'FCEFLOR-DIR', 'FCECECA-DIR']
            
            # Verifica padrões exatos
            # if simbolo_upper in excluidos_exatos:
            #     return True
            
            # Verifica prefixos
            for prefixo in excluidos_prefixos:
                if simbolo_upper.startswith(prefixo):
                    return True
            
            return False
        
        # Identifica registros excluídos no lado esquerdo
        fcege_gratsecaf_esquerdo = set()
        
        print("Analisando lado esquerdo para identificar duplicatas...")
        for _, row in df_esquerdo.iterrows():
            simbolo = str(row['Símbolo']).strip()
            
            # Verifica se deve ser excluído
            if verificar_se_excluido(simbolo):
                chave = criar_chave_duplicata(row)
                fcege_gratsecaf_esquerdo.add(chave)
                print(f"  Encontrado no esquerdo: {simbolo}")
        
        print(f"Total de registros excluídos encontrados no lado esquerdo: {len(fcege_gratsecaf_esquerdo)}")
        
        # Filtra lado direito removendo duplicatas
        df_direito_filtrado = []
        removidos = 0
        mantidos = 0
        
        print("\nAnalisando lado direito...")
        for _, row in df_direito.iterrows():
            # ✅ CORRIGIDO: Usar o nome correto da coluna
            simbolo = str(row['Símbolo']).strip()  # Mudou de 'simbolo' para 'Símbolo'
            chave = criar_chave_duplicata(row)
            
            # Se é um dos excluídos e já existe no lado esquerdo, remove
            if verificar_se_excluido(simbolo) and chave in fcege_gratsecaf_esquerdo:
                removidos += 1
                print(f"  REMOVIDO: {simbolo} (duplicata encontrada)")
            else:
                df_direito_filtrado.append(row)
                mantidos += 1
        
        # Converte lista de volta para DataFrame
        if df_direito_filtrado:
            df_direito_final = pd.DataFrame(df_direito_filtrado)
        else:
            df_direito_final = pd.DataFrame(columns=df_direito.columns)
        
        print(f"\nResultado da filtragem:")
        print(f"  - Registros removidos (duplicatas): {removidos}")
        print(f"  - Registros mantidos: {mantidos}")
        print(f"  - Total final para inserção: {len(df_direito_final)}")
        
        # Mostra exemplos do que foi removido
        if removidos > 0:
            print(f"\nExemplos de registros removidos:")
            removidos_mostrados = 0
            for _, row in df_direito.iterrows():
                simbolo = str(row['Símbolo']).strip()
                chave = criar_chave_duplicata(row)
                
                if verificar_se_excluido(simbolo) and chave in fcege_gratsecaf_esquerdo:
                    removidos_mostrados += 1
                    valor = row.get('Valor', 'N/A')
                    qtde = row.get('Qtde', 'N/A')
                    print(f"  {removidos_mostrados}. {simbolo} | Valor: {valor} | Qtde: {qtde}")
                    
                    if removidos_mostrados >= 50:  # Mostra apenas os primeiros 5
                        break
        
        # Mostra exemplos do que será inserido
        if len(df_direito_final) > 0:
            print(f"\nExemplos do que será inserido (primeiros 5):")
            for i, row in df_direito_final.head(5).iterrows():
                simbolo = row['Símbolo']
                valor = row.get('Valor', 'N/A')
                qtde = row.get('Qtde', 'N/A')
                print(f"  {i+1}. {simbolo} | Valor: {valor} | Qtde: {qtde}")
        
        return df_direito_final
        
    except Exception as e:
        print(f"Erro ao filtrar lado direito: {e}")
        import traceback
        traceback.print_exc()
        return None

def processar_tabela_ramificado_lado_direito(df_direito_filtrado):
    """
    Processa e insere apenas registros do lado direito na SGDP_SISTEMA_DE_FCS_RAMIFICADO.
    """
    try:
        print(f"\n=== PROCESSANDO TABELA RAMIFICADO (APENAS LADO DIREITO) ===")
        
        if len(df_direito_filtrado) == 0:
            print("Nenhum registro do lado direito para inserir.")
            return True
        
        # ✅ NOVO: Verifica estrutura da tabela RAMIFICADO
        query_colunas = text("""
            SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = 'SGDP_SISTEMA_DE_FCS_RAMIFICADO'
            ORDER BY ORDINAL_POSITION
        """)
        
        try:
            colunas_ramificado = db.session.execute(query_colunas).fetchall()
            print("Colunas disponíveis na tabela RAMIFICADO:")
            for col in colunas_ramificado:
                print(f"  - {col.COLUMN_NAME} ({col.DATA_TYPE}) - Max: {col.CHARACTER_MAXIMUM_LENGTH}")
        except Exception as e:
            print(f"Aviso: Não foi possível verificar estrutura da tabela: {e}")
        
        inseridos = 0
        erros = 0
        ja_existentes = 0
        
        for index, row in df_direito_filtrado.iterrows():
            try:
                simbolo = str(row['Símbolo']).strip()
                valor = row.get('Valor', None)
                qtde = row.get('Qtde', None)
                
                print(f"\n[{index+1}/{len(df_direito_filtrado)}] Processando: {simbolo}")
                print(f"  Dados da planilha - Valor: {valor}, Qtde: {qtde}")
                
                # Busca o FC na tabela GERAL
                query_buscar_fc = text("""
                    SELECT id, simbolo, valor_unitario, qtd_total, descricao
                    FROM SGDP_SISTEMA_DE_FCS_GERAL
                    WHERE simbolo = :simbolo
                    AND (
                        (valor_unitario = :valor OR (valor_unitario IS NULL AND :valor IS NULL))
                        OR
                        (qtd_total = :qtde OR (qtd_total IS NULL AND :qtde IS NULL))
                        OR
                        (valor_unitario IS NULL AND qtd_total IS NULL)
                    )
                """)
                
                fcs_encontrados = db.session.execute(query_buscar_fc, {
                    'simbolo': simbolo,
                    'valor': valor if pd.notnull(valor) else None,
                    'qtde': qtde if pd.notnull(qtde) else None
                }).fetchall()
                
                if not fcs_encontrados:
                    print(f"  ERRO: FC não encontrado na tabela GERAL")
                    erros += 1
                    continue
                
                # Se encontrou múltiplos, usa o primeiro (ou implementa lógica de escolha)
                fc_escolhido = fcs_encontrados[0]
                fc_id = fc_escolhido.id
                
                print(f"  FC encontrado: ID {fc_id}")
                print(f"  Dados do FC - valor_unitario: {fc_escolhido.valor_unitario}, qtd_total: {fc_escolhido.qtd_total}")
                
                # Verifica se já existe na RAMIFICADO
                query_existe_ramificado = text("""
                    SELECT id FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
                    WHERE fc_id = :fc_id
                """)
                
                existe = db.session.execute(query_existe_ramificado, {
                    'fc_id': fc_id
                }).first()
                
                if existe:
                    ja_existentes += 1
                    print(f"  JÁ EXISTE: FC já tem entrada na RAMIFICADO")
                    continue
                
                # ✅ CORRIGIDO: Prepara valores para inserção
                # Usa valores da planilha se disponíveis, senão usa valores do FC da GERAL
                valor_unitario_final = valor if pd.notnull(valor) else fc_escolhido.valor_unitario
                qtd_total_final = qtde if pd.notnull(qtde) else fc_escolhido.qtd_total
                
                # Cria característica
                caracteristica = f"{simbolo}"
                
                # Adiciona detalhes se disponíveis
                detalhes = []
                if valor_unitario_final is not None:
                    detalhes.append(f"Valor: {valor_unitario_final}")
                if qtd_total_final is not None:
                    detalhes.append(f"Qtde: {qtd_total_final}")
                
                print(f"  Valores finais - valor_unitario: {valor_unitario_final}, qtd_total: {qtd_total_final}")
                print(f"  Característica: {caracteristica}")
                
                # ✅ CORRIGIDO: Query de inserção com valores corretos
                query_insert = text("""
                    INSERT INTO SGDP_SISTEMA_DE_FCS_RAMIFICADO 
                    (fc_id, cod_fc, movimentacao_qtd, qtd_total, valor_unitario, caracteristica, criado_em, atualizado_em)
                    VALUES (:fc_id, :cod_fc, :movimentacao_qtd, :qtd_total, :valor_unitario, :caracteristica, :criado_em, :atualizado_em)
                """)
                
                # ✅ CORRIGIDO: Parâmetros com valores corretos
                parametros = {
                    'fc_id': fc_id,
                    'cod_fc': '',
                    'movimentacao_qtd': '',
                    'qtd_total': float(qtd_total_final) if qtd_total_final is not None and pd.notnull(qtd_total_final) else None,
                    'valor_unitario': float(valor_unitario_final) if valor_unitario_final is not None and pd.notnull(valor_unitario_final) else None,
                    'caracteristica': caracteristica,
                    'criado_em': datetime.now(),
                    'atualizado_em': datetime.now()
                }
                
                print(f"  Parâmetros de inserção: {parametros}")
                
                resultado = db.session.execute(query_insert, parametros)
                
                if resultado.rowcount > 0:
                    inseridos += 1
                    print(f"  ✅ INSERIDO na RAMIFICADO")
                else:
                    erros += 1
                    print(f"  ❌ ERRO: Falha na inserção")
                
                # Commit a cada 50 registros
                if (inseridos + erros + ja_existentes) % 50 == 0:
                    db.session.commit()
                    print(f"  💾 COMMIT após {inseridos + erros + ja_existentes} registros processados")
                
            except Exception as e:
                print(f"  ❌ ERRO: {e}")
                erros += 1
                # Rollback individual em caso de erro
                try:
                    db.session.rollback()
                except:
                    pass
                continue
        
        # Commit final
        db.session.commit()
        
        print(f"\n--- RESUMO INSERÇÃO RAMIFICADO ---")
        print(f"Registros processados: {len(df_direito_filtrado)}")
        print(f"Registros inseridos: {inseridos}")
        print(f"Já existentes: {ja_existentes}")
        print(f"Erros: {erros}")
        print(f"Taxa de sucesso: {((inseridos + ja_existentes) / len(df_direito_filtrado) * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro ao processar tabela RAMIFICADO: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False
    
def gerar_relatorio_final():
    """
    Gera relatório final após o processamento.
    """
    try:
        print(f"\n=== RELATÓRIO FINAL ===")
        
        # Estatísticas finais da RAMIFICADO
        query_ramificado_final = text("""
            SELECT 
                COUNT(*) as total,
                COUNT(DISTINCT fc_id) as fcs_unicos
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
        """)
        
        stats_ramificado = db.session.execute(query_ramificado_final).first()
        
        print(f"SGDP_SISTEMA_DE_FCS_RAMIFICADO:")
        print(f"  - Total de registros: {stats_ramificado.total}")
        print(f"  - FCs únicos: {stats_ramificado.fcs_unicos}")
        
        # Verifica integridade
        query_integridade = text("""
            SELECT COUNT(*) as sem_ramificacao
            FROM SGDP_SISTEMA_DE_FCS_GERAL g
            LEFT JOIN SGDP_SISTEMA_DE_FCS_RAMIFICADO r ON g.id = r.fc_id
            WHERE r.fc_id IS NULL
        """)
        
        sem_ramificacao = db.session.execute(query_integridade).first()
        
        print(f"\nIntegridade:")
        print(f"  - FCs sem ramificação: {sem_ramificacao.sem_ramificacao}")
        
        if sem_ramificacao.sem_ramificacao == 0:
            print("  ✅ Todas as tabelas estão sincronizadas!")
        else:
            print("  ⚠️  Ainda há FCs sem ramificação")
        
        return True
        
    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_processamento_fcs():
    """
    Função principal para executar o processamento apenas do lado direito.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSAMENTO FCS - APENAS LADO DIREITO (SEM DUPLICATAS FCEGE/GRATSECAF) ===\n")
        
        # 1. Análise inicial
        print("ETAPA 1: Analisando estrutura atual...")
        if not analisar_estrutura_atual():
            print("Falha na análise inicial!")
            return False
        
        # 2. Carregamento da planilha
        print(f"\nETAPA 2: Carregando dados da planilha...")
        df_esquerdo, df_direito = carregar_dados_planilha()
        
        if df_esquerdo is None or df_direito is None:
            print("Falha no carregamento da planilha!")
            return False
        
        # 3. Filtragem do lado direito
        print(f"\nETAPA 3: Filtrando lado direito...")
        df_direito_filtrado = filtrar_lado_direito_para_insercao(df_esquerdo, df_direito)
        
        if df_direito_filtrado is None:
            print("Falha na filtragem!")
            return False
        
        # 4. Confirmação
        print(f"\n--- RESUMO PARA CONFIRMAÇÃO ---")
        print(f"Registros do lado direito para inserir: {len(df_direito_filtrado)}")
        
        resposta = input(f"\nDeseja prosseguir com a inserção na RAMIFICADO? (s/n): ").strip().lower()
        
        if resposta != 's':
            print("Operação cancelada pelo usuário.")
            return False
        
        # 5. Processamento da tabela RAMIFICADO
        print(f"\nETAPA 4: Processando tabela RAMIFICADO...")
        if not processar_tabela_ramificado_lado_direito(df_direito_filtrado):
            print("Falha no processamento da tabela RAMIFICADO!")
            return False
        
        # 6. Relatório final
        print(f"\nETAPA 5: Gerando relatório final...")
        gerar_relatorio_final()
        
        print(f"\n=== PROCESSAMENTO CONCLUÍDO COM SUCESSO ===")
        return True

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    try:
        executar_processamento_fcs()
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
        import traceback
        traceback.print_exc()