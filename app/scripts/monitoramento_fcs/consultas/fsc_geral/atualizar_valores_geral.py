# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para ler planilha Excel e inserir dados baseado na coluna 'simbolo' em comum."""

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
# Função Principal
# =================================================================================================================================================================

caminho_arquivo = r"C:\Users\70462036103\Documents\dados_fcs\fcs_valores.xlsx"
planilha = "fcs_valores"

def processar_planilha_simbolos():
    """
    Lê planilha Excel e insere dados baseado na coluna 'simbolo'.
    
    Args:
        caminho_arquivo (str): Caminho para o arquivo .xlsx
        nome_tabela_destino (str): Nome da tabela onde inserir os dados
    """
    try:
        print(f"=== PROCESSAMENTO DE PLANILHA: {caminho_arquivo} ===\n")
        
        # 1. Lê a planilha Excel
        print("ETAPA 1: Lendo planilha Excel...")
        df = pd.read_excel(caminho_arquivo)
        
        print(f"Planilha carregada com sucesso!")
        print(f"  - Linhas: {len(df)}")
        print(f"  - Colunas: {len(df.columns)}")
        print(f"  - Colunas disponíveis: {list(df.columns)}")
        
        # 2. Verifica se as colunas necessárias existem
        if 'simbolo' not in df.columns:
            print("ERRO: Coluna 'simbolo' não encontrada na planilha!")
            return False
        
        if 'valor_unitario' not in df.columns:
            print("ERRO: Coluna 'valor_unitario' não encontrada na planilha!")
            return False
        
        # 3. Remove linhas com simbolo ou valor vazios
        print("\nETAPA 2: Limpando dados...")
        df_original = len(df)
        df = df.dropna(subset=['simbolo', 'valor_unitario'])
        df = df[df['simbolo'].str.strip() != '']
        df_limpo = len(df)
        
        print(f"Dados limpos: {df_original} → {df_limpo} linhas")
        
        # 4. Mostra amostra dos dados
        print(f"\nAmostra dos dados (primeiras 5 linhas):")
        for i, row in df.head().iterrows():
            print(f"  {i+1}. Símbolo: '{row['simbolo']}' | Valor: {row['valor_unitario']}")
        
        # 5. Verifica quais símbolos existem na tabela destino
        print(f"\nETAPA 3: Verificando símbolos na tabela SGDP_SISTEMA_DE_FCS_GERAL...")
        
        simbolos_planilha = df['simbolo'].unique()
        print(f"Símbolos únicos na planilha: {len(simbolos_planilha)}")
        
        # Query para verificar símbolos existentes
        simbolos_str = "', '".join(simbolos_planilha)
        query_verificacao = text(f"""
            SELECT simbolo, COUNT(*) as count
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE simbolo IN ('{simbolos_str}')
            GROUP BY simbolo
        """)
        
        simbolos_existentes = db.session.execute(query_verificacao).fetchall()
        simbolos_existentes_dict = {row.simbolo: row.count for row in simbolos_existentes}
        
        print(f"Símbolos encontrados na tabela: {len(simbolos_existentes_dict)}")
        
        # 6. Processa cada linha da planilha
        print(f"\nETAPA 4: Processando inserções...")
        
        inseridos = 0
        atualizados = 0
        nao_encontrados = 0
        erros = 0
        
        for index, row in df.iterrows():
            simbolo = row['simbolo'].strip()
            valor_unitario = row['valor_unitario']
            
            print(f"\n[{index+1}/{len(df)}] Processando: '{simbolo}' = {valor_unitario}")
            
            try:
                if simbolo in simbolos_existentes_dict:
                    # Símbolo existe, atualiza o valor
                    query_update = text(f"""
                        UPDATE SGDP_SISTEMA_DE_FCS_GERAL
                        SET valor_unitario = :valor_unitario,
                            atualizado_em = :atualizado_em
                        WHERE simbolo = :simbolo
                    """)
                    
                    resultado = db.session.execute(query_update, {
                        'valor_unitario': valor_unitario,
                        'simbolo': simbolo,
                        'atualizado_em': datetime.now()
                    })
                    
                    if resultado.rowcount > 0:
                        atualizados += 1
                        print(f"  RESULTADO: ATUALIZADO ({resultado.rowcount} registro(s))")
                    else:
                        erros += 1
                        print(f"  RESULTADO: ERRO na atualização")
                else:
                    # Símbolo não existe, insere novo registro
                    query_insert = text(f"""
                        UPDATE SGDP_SISTEMA_DE_FCS_GERAL
                        (simbolo, valor_unitario, criado_em, atualizado_em)
                        VALUES (:simbolo, :valor_unitario, :criado_em, :atualizado_em)
                    """)
                    
                    resultado = db.session.execute(query_insert, {
                        'simbolo': simbolo,
                        'valor_unitario': valor_unitario,
                        'criado_em': datetime.now(),
                        'atualizado_em': datetime.now()
                    })
                    
                    if resultado.rowcount > 0:
                        inseridos += 1
                        print(f"  RESULTADO: INSERIDO")
                    else:
                        erros += 1
                        print(f"  RESULTADO: ERRO na inserção")
                
                # Commit a cada 50 registros
                if (index + 1) % 50 == 0:
                    db.session.commit()
                    print(f"  COMMIT realizado após {index+1} registros")
                
            except Exception as e:
                print(f"  ERRO: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        # 7. Relatório final
        print("\n" + "="*80)
        print("=== RESUMO DO PROCESSAMENTO ===")
        print(f"Total de registros processados: {len(df)}")
        print(f"Registros inseridos: {inseridos}")
        print(f"Registros atualizados: {atualizados}")
        print(f"Símbolos não encontrados: {nao_encontrados}")
        print(f"Erros encontrados: {erros}")
        print(f"Taxa de sucesso: {((inseridos + atualizados) / len(df) * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro geral no processamento: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

# =================================================================================================================================================================
# Versão Avançada com Mais Opções
# =================================================================================================================================================================

def processar_planilha_avancada(opcoes=None):
    """
    Versão avançada com mais opções de configuração.
    
    Args:
        caminho_arquivo (str): Caminho para o arquivo .xlsx
        nome_tabela_destino (str): Nome da tabela onde inserir os dados
        opcoes (dict): Opções adicionais
    """
    if opcoes is None:
        opcoes = {}
    
    # Configurações padrão
    config = {
        'coluna_chave': opcoes.get('coluna_chave', 'simbolo'),
        'coluna_valor_unitario': opcoes.get('coluna_valor_unitario', 'valor_unitario'),
        'aba_planilha': opcoes.get('aba_planilha', 0),  # Primeira aba
        'modo': opcoes.get('modo', 'upsert'),  # 'insert', 'update', 'upsert'
        'batch_size': opcoes.get('batch_size', 50),
        'colunas_extras': opcoes.get('colunas_extras', []),  # Outras colunas para inserir
        'filtros': opcoes.get('filtros', {}),  # Filtros para aplicar nos dados
    }
    
    try:
        print(f"=== PROCESSAMENTO AVANÇADO: {caminho_arquivo} ===\n")
        print(f"Configurações:")
        for key, value in config.items():
            print(f"  - {key}: {value}")
        
        # 1. Lê a planilha Excel
        print(f"\nETAPA 1: Lendo planilha Excel (aba: {config['aba_planilha']})...")
        df = pd.read_excel(caminho_arquivo, sheet_name=config['aba_planilha'])
        
        print(f"Planilha carregada com sucesso!")
        print(f"  - Linhas: {len(df)}")
        print(f"  - Colunas: {list(df.columns)}")
        
        # 2. Verifica colunas necessárias
        colunas_necessarias = [config['coluna_chave'], config['coluna_valor_unitario']] + config['colunas_extras']
        colunas_faltando = [col for col in colunas_necessarias if col not in df.columns]
        
        if colunas_faltando:
            print(f"ERRO: Colunas não encontradas: {colunas_faltando}")
            return False
        
        # 3. Aplica filtros se especificados
        if config['filtros']:
            print(f"\nETAPA 2: Aplicando filtros...")
            df_original = len(df)
            
            for coluna, filtro in config['filtros'].items():
                if coluna in df.columns:
                    if isinstance(filtro, list):
                        df = df[df[coluna].isin(filtro)]
                    else:
                        df = df[df[coluna] == filtro]
                    print(f"  Filtro {coluna} = {filtro}: {len(df)} linhas restantes")
            
            print(f"Dados após filtros: {df_original} → {len(df)} linhas")
        
        # 4. Limpa dados
        print(f"\nETAPA 3: Limpando dados...")
        df_antes = len(df)
        df = df.dropna(subset=[config['coluna_chave'], config['coluna_valor_unitario']])
        df = df[df[config['coluna_chave']].astype(str).str.strip() != '']
        df_depois = len(df)
        
        print(f"Dados limpos: {df_antes} → {df_depois} linhas")
        
        # 5. Prepara dados para inserção
        colunas_para_inserir = [config['coluna_chave'], config['coluna_valor_unitario']] + config['colunas_extras']
        df_final = df[colunas_para_inserir].copy()
        
        # 6. Processa baseado no modo
        if config['modo'] in ['update', 'upsert']:
            print(f"\nETAPA 4: Verificando registros existentes...")
            
            chaves_planilha = df_final[config['coluna_chave']].unique()
            chaves_str = "', '".join(chaves_planilha.astype(str))
            
            query_existentes = text(f"""
                SELECT {config['coluna_chave']}
                FROM SGDP_SISTEMA_DE_FCS_GERAL
                WHERE {config['coluna_chave']} IN ('{chaves_str}')
            """)
            
            existentes = db.session.execute(query_existentes).fetchall()
            chaves_existentes = set(row[0] for row in existentes)
            
            print(f"Chaves existentes na tabela: {len(chaves_existentes)}")
        
        # 7. Executa inserções/atualizações
        print(f"\nETAPA 5: Executando operações...")
        
        inseridos = 0
        atualizados = 0
        erros = 0
        
        for index, row in df_final.iterrows():
            chave = row[config['coluna_chave']]
            
            try:
                if config['modo'] == 'insert' or (config['modo'] == 'upsert' and chave not in chaves_existentes):
                    # Inserção
                    colunas = list(row.index) + ['criado_em', 'atualizado_em']
                    valores = list(row.values) + [datetime.now(), datetime.now()]
                    
                    placeholders = ', '.join([':' + col for col in colunas])
                    colunas_str = ', '.join(colunas)
                    
                    query = text(f"""
                        UPDATE SGDP_SISTEMA_DE_FCS_GERAL ({colunas_str})
                        VALUES ({placeholders})
                    """)
                    
                    params = dict(zip(colunas, valores))
                    db.session.execute(query, params)
                    inseridos += 1
                    
                elif config['modo'] in ['update', 'upsert'] and chave in chaves_existentes:
                    # Atualização
                    set_clause = ', '.join([f"{col} = :{col}" for col in row.index if col != config['coluna_chave']])
                    set_clause += ', atualizado_em = :atualizado_em'
                    
                    query = text(f"""
                        UPDATE SGDP_SISTEMA_DE_FCS_GERAL
                        SET {set_clause}
                        WHERE {config['coluna_chave']} = :{config['coluna_chave']}
                    """)
                    
                    params = row.to_dict()
                    params['atualizado_em'] = datetime.now()
                    
                    db.session.execute(query, params)
                    atualizados += 1
                
                # Commit em lotes
                if (index + 1) % config['batch_size'] == 0:
                    db.session.commit()
                    print(f"  Processados {index + 1} registros...")
                
            except Exception as e:
                print(f"  Erro no registro {index + 1}: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        # 8. Relatório final
        print("\n" + "="*80)
        print("=== RESUMO DO PROCESSAMENTO AVANÇADO ===")
        print(f"Modo de operação: {config['modo']}")
        print(f"Total de registros processados: {len(df_final)}")
        print(f"Registros inseridos: {inseridos}")
        print(f"Registros atualizados: {atualizados}")
        print(f"Erros encontrados: {erros}")
        print(f"Taxa de sucesso: {((inseridos + atualizados) / len(df_final) * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro geral no processamento avançado: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

# =================================================================================================================================================================
# Função de Execução
# =================================================================================================================================================================

def executar_processamento():
    """
    Função principal para executar o processamento.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSAMENTO DE PLANILHA EXCEL ===\n")

        
        if not os.path.exists(caminho_arquivo):
            print(f"ERRO: Arquivo não encontrado: {caminho_arquivo}")
            return False
        
        # Menu de opções
        print("\nEscolha o modo de processamento:")
        print("1. Básico (simbolo → valor_unitario)")
        print("2. Avançado (configurável)")
        
        opcao = input("Opção (1-2): ").strip()
        
        if opcao == "1":
            return processar_planilha_simbolos()
        
        elif opcao == "2":
            # Configurações avançadas
            opcoes = {}
            
            opcoes['coluna_chave'] = input("Coluna chave (padrão: simbolo): ").strip() or 'simbolo'
            opcoes['coluna_valor_unitario'] = input("Coluna valor_unitario (padrão: valor_unitario): ").strip() or 'valor_unitario'
            
            modo = input("Modo (insert/update/upsert, padrão: upsert): ").strip() or 'upsert'
            opcoes['modo'] = modo
            
            colunas_extras = input("Colunas extras (separadas por vírgula): ").strip()
            if colunas_extras:
                opcoes['colunas_extras'] = [col.strip() for col in colunas_extras.split(',')]
            
            return processar_planilha_avancada(caminho_arquivo, opcoes)
        
        else:
            print("Opção inválida!")
            return False

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    try:
        executar_processamento()
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")