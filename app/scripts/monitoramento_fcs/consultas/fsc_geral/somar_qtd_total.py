# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para consolidar tabelas FCS:
   - Tabela 5 + 14: Soma qtd_total, mantém registros da tabela 5, remove da 14
   - Tabela 7 + 13: Soma qtd_total, mantém registros da tabela 7, remove da 13"""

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

# Mapeamento das consolidações
CONSOLIDACOES = {
    'tabela_5_14': {
        'esquerda': 'tabela 5',
        'direita': 'tabela 14',
        'novo_nome': 'tabela 5 + 14'
    },
    'tabela_7_13': {
        'esquerda': 'tabela 7',
        'direita': 'tabela 13',
        'novo_nome': 'tabela 7 + 13'
    }
}

# =================================================================================================================================================================
# Funções de Análise
# =================================================================================================================================================================

def analisar_estrutura_consolidacao():
    """
    Analisa a estrutura atual para identificar registros a serem consolidados.
    """
    try:
        print("=== ANÁLISE PARA CONSOLIDAÇÃO DE TABELAS ===\n")
        
        for consolidacao_nome, config in CONSOLIDACOES.items():
            print(f"--- {consolidacao_nome.upper()} ---")
            
            # Conta registros da tabela esquerda
            query_esquerda = text("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(DISTINCT simbolo) as simbolos_unicos,
                    SUM(CASE WHEN qtd_total IS NOT NULL THEN qtd_total ELSE 0 END) as soma_qtd
                FROM SGDP_SISTEMA_DE_FCS_GERAL
                WHERE LOWER(tabela_origem) LIKE :tabela_esquerda
            """)
            
            stats_esquerda = db.session.execute(query_esquerda, {
                'tabela_esquerda': f"%{config['esquerda'].lower()}%"
            }).first()
            
            # Conta registros da tabela direita
            query_direita = text("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(DISTINCT simbolo) as simbolos_unicos,
                    SUM(CASE WHEN qtd_total IS NOT NULL THEN qtd_total ELSE 0 END) as soma_qtd
                FROM SGDP_SISTEMA_DE_FCS_GERAL
                WHERE LOWER(tabela_origem) LIKE :tabela_direita
            """)
            
            stats_direita = db.session.execute(query_direita, {
                'tabela_direita': f"%{config['direita'].lower()}%"
            }).first()
            
            print(f"{config['esquerda']} (manter):")
            print(f"  - Registros: {stats_esquerda.total}")
            print(f"  - Símbolos únicos: {stats_esquerda.simbolos_unicos}")
            print(f"  - Soma qtd_total: {stats_esquerda.soma_qtd}")
            
            print(f"{config['direita']} (remover):")
            print(f"  - Registros: {stats_direita.total}")
            print(f"  - Símbolos únicos: {stats_direita.simbolos_unicos}")
            print(f"  - Soma qtd_total: {stats_direita.soma_qtd}")
            
            # Verifica símbolos em comum
            query_comuns = text("""
                SELECT 
                    e.simbolo,
                    e.qtd_total as qtd_esquerda,
                    d.qtd_total as qtd_direita,
                    (ISNULL(e.qtd_total, 0) + ISNULL(d.qtd_total, 0)) as qtd_total_consolidada
                FROM SGDP_SISTEMA_DE_FCS_GERAL e
                INNER JOIN SGDP_SISTEMA_DE_FCS_GERAL d ON e.simbolo = d.simbolo
                WHERE LOWER(e.tabela_origem) LIKE :tabela_esquerda
                AND LOWER(d.tabela_origem) LIKE :tabela_direita
            """)
            
            simbolos_comuns = db.session.execute(query_comuns, {
                'tabela_esquerda': f"%{config['esquerda'].lower()}%",
                'tabela_direita': f"%{config['direita'].lower()}%"
            }).fetchall()
            
            print(f"Símbolos em comum para consolidação: {len(simbolos_comuns)}")
            
            if simbolos_comuns:
                print(f"Exemplos (primeiros 5):")
                for i, comum in enumerate(simbolos_comuns[:5]):
                    print(f"  {i+1}. {comum.simbolo}: {comum.qtd_esquerda} + {comum.qtd_direita} = {comum.qtd_total_consolidada}")
            
            print()
        
        return True
        
    except Exception as e:
        print(f"Erro ao analisar estrutura: {e}")
        import traceback
        traceback.print_exc()
        return False

def carregar_dados_planilha_consolidacao():
    """
    Carrega dados da planilha para validação.
    """
    try:
        print(f"\n=== CARREGANDO DADOS DA PLANILHA PARA VALIDAÇÃO ===")
        print(f"Arquivo: {caminho_arquivo}")
        
        # Carrega aba 1 (lado esquerdo)
        print("\nCarregando Sheet 1 (Lado Esquerdo)...")
        df_esquerdo = pd.read_excel(caminho_arquivo, sheet_name=0)
        
        # Carrega aba 2 (lado direito)
        print("Carregando Sheet 2 (Lado Direito)...")
        df_direito = pd.read_excel(caminho_arquivo, sheet_name=1)
        
        # Mapeia colunas
        def mapear_colunas(df):
            mapeamento = {}
            for col in df.columns:
                col_lower = col.lower().strip()
                if 'símbolo' in col_lower:
                    mapeamento['simbolo'] = col
                elif 'qtde' in col_lower or 'quantidade' in col_lower:
                    mapeamento['qtde'] = col
                elif 'valor' in col_lower:
                    mapeamento['valor'] = col
            return mapeamento
        
        # Renomeia colunas
        mapeamento_esq = mapear_colunas(df_esquerdo)
        mapeamento_dir = mapear_colunas(df_direito)
        
        df_esquerdo = df_esquerdo.rename(columns=mapeamento_esq)
        df_direito = df_direito.rename(columns=mapeamento_dir)
        
        # Limpa dados
        df_esquerdo = df_esquerdo.dropna(subset=['Símbolo'])
        df_direito = df_direito.dropna(subset=['Símbolo'])
        
        print(f"Dados carregados:")
        print(f"  - Lado esquerdo: {len(df_esquerdo)} registros")
        print(f"  - Lado direito: {len(df_direito)} registros")
        
        return df_esquerdo, df_direito
        
    except Exception as e:
        print(f"Erro ao carregar planilha: {e}")
        import traceback
        traceback.print_exc()
        return None, None

def consolidar_tabelas(consolidacao_nome, config, df_esquerdo=None, df_direito=None):
    """
    Executa a consolidação de uma tabela específica.
    """
    try:
        print(f"\n=== CONSOLIDANDO {consolidacao_nome.upper()} ===")
        print(f"Mantendo: {config['esquerda']}")
        print(f"Removendo: {config['direita']}")
        print(f"Novo nome: {config['novo_nome']}")
        
        # 1. Busca registros para consolidação
        query_consolidacao = text("""
            SELECT 
                e.id as id_esquerda,
                e.simbolo,
                e.qtd_total as qtd_esquerda,
                d.id as id_direita,
                d.qtd_total as qtd_direita,
                (ISNULL(e.qtd_total, 0) + ISNULL(d.qtd_total, 0)) as qtd_total_consolidada
            FROM SGDP_SISTEMA_DE_FCS_GERAL e
            INNER JOIN SGDP_SISTEMA_DE_FCS_GERAL d ON e.simbolo = d.simbolo
            WHERE LOWER(e.tabela_origem) LIKE :tabela_esquerda
            AND LOWER(d.tabela_origem) LIKE :tabela_direita
            ORDER BY e.simbolo
        """)
        
        registros_consolidacao = db.session.execute(query_consolidacao, {
            'tabela_esquerda': f"%{config['esquerda'].lower()}%",
            'tabela_direita': f"%{config['direita'].lower()}%"
        }).fetchall()
        
        if not registros_consolidacao:
            print("Nenhum registro encontrado para consolidação.")
            return True
        
        print(f"Registros encontrados para consolidação: {len(registros_consolidacao)}")
        
        # 2. Atualiza registros da esquerda
        atualizados = 0
        removidos = 0
        erros = 0
        
        for registro in registros_consolidacao:
            try:
                print(f"\nProcessando símbolo: {registro.simbolo}")
                print(f"  Qtd esquerda: {registro.qtd_esquerda}")
                print(f"  Qtd direita: {registro.qtd_direita}")
                print(f"  Qtd consolidada: {registro.qtd_total_consolidada}")
                
                # Atualiza registro da esquerda
                query_update = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_GERAL
                    SET 
                        qtd_total = :qtd_total_consolidada,
                        tabela_origem = :novo_nome,
                        atualizado_em = :atualizado_em
                    WHERE id = :id_esquerda
                """)
                
                resultado_update = db.session.execute(query_update, {
                    'qtd_total_consolidada': registro.qtd_total_consolidada,
                    'novo_nome': config['novo_nome'],
                    'atualizado_em': datetime.now(),
                    'id_esquerda': registro.id_esquerda
                })
                
                if resultado_update.rowcount > 0:
                    atualizados += 1
                    print(f"  ✅ ATUALIZADO: ID {registro.id_esquerda}")
                else:
                    erros += 1
                    print(f"  ❌ ERRO na atualização: ID {registro.id_esquerda}")
                    continue
                
                # Remove registro da direita
                # query_delete = text("""
                #     DELETE FROM SGDP_SISTEMA_DE_FCS_GERAL
                #     WHERE id = :id_direita
                # """)
                
                # resultado_delete = db.session.execute(query_delete, {
                #     'id_direita': registro.id_direita
                # })
                
                # if resultado_delete.rowcount > 0:
                #     removidos += 1
                #     print(f"  🗑️ REMOVIDO: ID {registro.id_direita}")
                # else:
                #     erros += 1
                #     print(f"  ❌ ERRO na remoção: ID {registro.id_direita}")
                
                # Commit a cada 10 registros
                if (atualizados + removidos + erros) % 10 == 0:
                    db.session.commit()
                    print(f"  💾 COMMIT após {atualizados + removidos + erros} operações")
                
            except Exception as e:
                print(f"  ❌ ERRO: {e}")
                erros += 1
                continue
        
        # 3. Atualiza registros restantes da esquerda (sem par na direita)
        query_update_restantes = text("""
            UPDATE SGDP_SISTEMA_DE_FCS_GERAL
            SET 
                tabela_origem = :novo_nome,
                atualizado_em = :atualizado_em
            WHERE LOWER(tabela_origem) LIKE :tabela_esquerda
            AND simbolo NOT IN (
                SELECT DISTINCT e.simbolo
                FROM SGDP_SISTEMA_DE_FCS_GERAL e
                INNER JOIN SGDP_SISTEMA_DE_FCS_GERAL d ON e.simbolo = d.simbolo
                WHERE LOWER(e.tabela_origem) LIKE :tabela_esquerda
                AND LOWER(d.tabela_origem) LIKE :tabela_direita
            )
        """)
        
        resultado_restantes = db.session.execute(query_update_restantes, {
            'novo_nome': config['novo_nome'],
            'atualizado_em': datetime.now(),
            'tabela_esquerda': f"%{config['esquerda'].lower()}%",
            'tabela_direita': f"%{config['direita'].lower()}%"
        })
        
        restantes_atualizados = resultado_restantes.rowcount
        
        # 4. Remove registros restantes da direita (sem par na esquerda)
        query_delete_restantes = text("""
            DELETE FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE LOWER(tabela_origem) LIKE :tabela_direita
            AND simbolo NOT IN (
                SELECT DISTINCT e.simbolo
                FROM SGDP_SISTEMA_DE_FCS_GERAL e
                WHERE LOWER(e.tabela_origem) LIKE :tabela_esquerda
            )
        """)
        
        resultado_delete_restantes = db.session.execute(query_delete_restantes, {
            'tabela_direita': f"%{config['direita'].lower()}%",
            'tabela_esquerda': f"%{config['esquerda'].lower()}%"
        })
        
        restantes_removidos = resultado_delete_restantes.rowcount
        
        # Commit final
        db.session.commit()
        
        print(f"\n--- RESUMO CONSOLIDAÇÃO {consolidacao_nome.upper()} ---")
        print(f"Registros consolidados (atualizados): {atualizados}")
        print(f"Registros removidos (pares): {removidos}")
        print(f"Registros restantes atualizados: {restantes_atualizados}")
        print(f"Registros restantes removidos: {restantes_removidos}")
        print(f"Erros: {erros}")
        print(f"Taxa de sucesso: {((atualizados + removidos) / (len(registros_consolidacao) * 2) * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro ao consolidar {consolidacao_nome}: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

def gerar_relatorio_pos_consolidacao():
    """
    Gera relatório após as consolidações.
    """
    try:
        print(f"\n=== RELATÓRIO PÓS-CONSOLIDAÇÃO ===")
        
        for consolidacao_nome, config in CONSOLIDACOES.items():
            print(f"\n--- {config['novo_nome'].upper()} ---")
            
            # Verifica registros consolidados
            query_consolidados = text("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(DISTINCT simbolo) as simbolos_unicos,
                    SUM(CASE WHEN qtd_total IS NOT NULL THEN qtd_total ELSE 0 END) as soma_qtd
                FROM SGDP_SISTEMA_DE_FCS_GERAL
                WHERE LOWER(tabela_origem) LIKE :novo_nome
            """)
            
            stats_consolidados = db.session.execute(query_consolidados, {
                'novo_nome': f"%{config['novo_nome'].lower()}%"
            }).first()
            
            print(f"Registros consolidados:")
            print(f"  - Total: {stats_consolidados.total}")
            print(f"  - Símbolos únicos: {stats_consolidados.simbolos_unicos}")
            print(f"  - Soma qtd_total: {stats_consolidados.soma_qtd}")
            
            # Verifica se ainda existem registros das tabelas originais
            query_restantes_esquerda = text("""
                SELECT COUNT(*) as total
                FROM SGDP_SISTEMA_DE_FCS_GERAL
                WHERE LOWER(tabela_origem) LIKE :tabela_esquerda
                AND LOWER(tabela_origem) NOT LIKE :novo_nome
            """)
            
            query_restantes_direita = text("""
                SELECT COUNT(*) as total
                FROM SGDP_SISTEMA_DE_FCS_GERAL
                WHERE LOWER(tabela_origem) LIKE :tabela_direita
            """)
            
            restantes_esquerda = db.session.execute(query_restantes_esquerda, {
                'tabela_esquerda': f"%{config['esquerda'].lower()}%",
                'novo_nome': f"%{config['novo_nome'].lower()}%"
            }).first()
            
            restantes_direita = db.session.execute(query_restantes_direita, {
                'tabela_direita': f"%{config['direita'].lower()}%"
            }).first()
            
            print(f"Registros restantes:")
            print(f"  - {config['esquerda']}: {restantes_esquerda.total}")
            print(f"  - {config['direita']}: {restantes_direita.total}")
            
            if restantes_direita.total == 0:
                print(f"  ✅ {config['direita']} completamente removida")
            else:
                print(f"  ⚠️ Ainda existem registros de {config['direita']}")
        
        return True
        
    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_consolidacao_tabelas():
    """
    Função principal para executar a consolidação das tabelas.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== CONSOLIDAÇÃO DE TABELAS FCS ===\n")
        print("Consolidações a serem executadas:")
        for nome, config in CONSOLIDACOES.items():
            print(f"  - {config['esquerda']} + {config['direita']} → {config['novo_nome']}")
        
        # 1. Análise inicial
        print("\nETAPA 1: Analisando estrutura atual...")
        if not analisar_estrutura_consolidacao():
            print("Falha na análise inicial!")
            return False
        
        # 2. Carregamento da planilha (opcional, para validação)
        print(f"\nETAPA 2: Carregando dados da planilha (validação)...")
        df_esquerdo, df_direito = carregar_dados_planilha_consolidacao()
        
        # 3. Confirmação
        print(f"\n--- CONFIRMAÇÃO ---")
        print("Esta operação irá:")
        print("  1. Somar qtd_total das tabelas correspondentes")
        print("  2. Atualizar registros das tabelas da esquerda")
        print("  3. Remover registros das tabelas da direita")
        print("  4. Renomear tabela_origem para os novos nomes")
        
        resposta = input("\nDeseja prosseguir com a consolidação? (s/n): ").strip().lower()
        
        if resposta != 's':
            print("Operação cancelada pelo usuário.")
            return False
        
        # 4. Executa consolidações
        sucesso_total = True
        
        for consolidacao_nome, config in CONSOLIDACOES.items():
            print(f"\nETAPA 3.{list(CONSOLIDACOES.keys()).index(consolidacao_nome) + 1}: Consolidando {consolidacao_nome}...")
            
            if not consolidar_tabelas(consolidacao_nome, config, df_esquerdo, df_direito):
                print(f"Falha na consolidação de {consolidacao_nome}!")
                sucesso_total = False
                # Continua com as outras consolidações
        
        # 5. Relatório final
        print(f"\nETAPA 4: Gerando relatório final...")
        gerar_relatorio_pos_consolidacao()
        
        if sucesso_total:
            print(f"\n=== CONSOLIDAÇÃO CONCLUÍDA COM SUCESSO ===")
        else:
            print(f"\n=== CONSOLIDAÇÃO CONCLUÍDA COM ALGUNS ERROS ===")
        
        return sucesso_total

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    try:
        executar_consolidacao_tabelas()
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
        import traceback
        traceback.print_exc()