# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script simplificado para atualizar fc_id como NULL para registros sem match na tabela SGDP_SISTEMA_DE_FCS_SERVIDORES."""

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

ARQUIVO_DETALHES_EXCEL = r"C:\Users\70462036103\Documents\dados_fcs\sgdp_ocorrencias_detalhes.xlsx"

# =================================================================================================================================================================
# Funções Simplificadas
# =================================================================================================================================================================

def carregar_cod_fc_excel():
    """
    Carrega apenas identificador e cod_fc do Excel.
    """
    try:
        print("=== CARREGANDO COD_FC DO EXCEL ===")
        
        if not os.path.exists(ARQUIVO_DETALHES_EXCEL):
            print(f"Arquivo não encontrado: {ARQUIVO_DETALHES_EXCEL}")
            return None
        
        df_detalhes = pd.read_excel(ARQUIVO_DETALHES_EXCEL)
        print(f"Arquivo carregado: {len(df_detalhes)} registros")
        
        # Verifica colunas necessárias
        if 'identificador' not in df_detalhes.columns or 'cod_fc' not in df_detalhes.columns:
            print(f"Colunas necessárias não encontradas. Disponíveis: {list(df_detalhes.columns)}")
            return None
        
        # Filtra apenas registros com cod_fc válido
        df_valido = df_detalhes[
            df_detalhes['cod_fc'].notna() & 
            (df_detalhes['cod_fc'] != '') &
            (df_detalhes['cod_fc'] != 'null')
        ][['identificador', 'cod_fc']].copy()
        
        # Padroniza tipos
        df_valido['identificador'] = df_valido['identificador'].astype(str).str.strip()
        df_valido['cod_fc'] = df_valido['cod_fc'].astype(str).str.strip()
        
        print(f"Registros válidos: {len(df_valido)}")
        return df_valido
        
    except Exception as e:
        print(f"Erro ao carregar Excel: {e}")
        return None

def buscar_registros_sistema_fcs():
    """
    Busca registros da tabela SGDP_SISTEMA_DE_FCS_SERVIDORES que precisam ser atualizados.
    """
    try:
        print("\n=== BUSCANDO REGISTROS SISTEMA FCS ===")
        
        query = text("""
            SELECT 
                sfs.id,
                sfs.fc_id,
                sfs.vinculo_id,
                o.identificador,
                rv.rubrica_id as cod_rubrica
            FROM SGDP_SISTEMA_DE_FCS_SERVIDORES sfs
            INNER JOIN SGDP_RUBRICAS_VINCULOS rv ON sfs.rubrica_id = rv.id
            INNER JOIN SGDP_OCORRENCIAS o ON o.vinculo_id = sfs.vinculo_id AND o.rubrica = rv.rubrica_id
            WHERE (
                o.tipo_de_ocorrencia LIKE 'Função Comissionada %'
                OR o.tipo_de_ocorrencia LIKE 'Complemento de Vencimento %'
            )
            AND o.detalhes IS NOT NULL
            AND o.detalhes != ''
            AND o.detalhes != 'null'
            AND o.data_de_invalidacao IS NULL
            ORDER BY sfs.id
        """)
        
        resultados = db.session.execute(query).fetchall()
        print(f"Registros encontrados: {len(resultados)}")
        
        # Converte para DataFrame
        dados = []
        for resultado in resultados:
            dados.append({
                'id': resultado.id,
                'fc_id': resultado.fc_id,
                'vinculo_id': resultado.vinculo_id,
                'identificador': str(resultado.identificador).strip(),
                'cod_rubrica': resultado.cod_rubrica
            })
        
        return pd.DataFrame(dados)
        
    except Exception as e:
        print(f"Erro ao buscar registros: {e}")
        return None

def buscar_fcs_disponiveis():
    """
    Busca FCs disponíveis na tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO.
    """
    try:
        print("\n=== BUSCANDO FCS DISPONÍVEIS ===")
        
        query = text("""
            SELECT 
                id as fc_id,
                rubrica,
                cod_fc
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            ORDER BY cod_fc, rubrica
        """)
        
        resultados = db.session.execute(query).fetchall()
        print(f"FCs disponíveis: {len(resultados)}")
        
        dados = []
        for resultado in resultados:
            dados.append({
                'fc_id': resultado.fc_id,
                'rubrica': resultado.rubrica,
                'cod_fc': str(resultado.cod_fc).strip()
            })
        
        return pd.DataFrame(dados)
        
    except Exception as e:
        print(f"Erro ao buscar FCs: {e}")
        return None

def processar_matching_simplificado(df_sistema, df_excel, df_fcs):
    """
    Processa matching de forma simplificada.
    """
    try:
        print("\n=== PROCESSANDO MATCHING SIMPLIFICADO ===")
        
        # Merge sistema com excel para pegar cod_fc
        df_merged = pd.merge(
            df_sistema,
            df_excel,
            on='identificador',
            how='left'
        )
        
        print(f"Registros após merge: {len(df_merged)}")
        
        # Separa em grupos
        com_cod_fc = df_merged[df_merged['cod_fc'].notna()]
        sem_cod_fc = df_merged[df_merged['cod_fc'].isna()]
        
        print(f"Com cod_fc: {len(com_cod_fc)}")
        print(f"Sem cod_fc: {len(sem_cod_fc)}")
        
        # Processa matches
        matches = []
        sem_match = []
        
        for _, row in com_cod_fc.iterrows():
            # Busca FC correspondente
            fc_match = df_fcs[
                (df_fcs['rubrica'] == row['cod_rubrica']) & 
                (df_fcs['cod_fc'] == row['cod_fc'])
            ]
            
            if not fc_match.empty:
                # Encontrou match
                fc_escolhida = fc_match.iloc[0]
                matches.append({
                    'id': row['id'],
                    'fc_id_atual': row['fc_id'],
                    'fc_id_novo': fc_escolhida['fc_id'],
                    'cod_fc': row['cod_fc'],
                    'rubrica': row['cod_rubrica']
                })
            else:
                # Não encontrou match
                sem_match.append({
                    'id': row['id'],
                    'fc_id_atual': row['fc_id'],
                    'cod_fc': row['cod_fc'],
                    'rubrica': row['cod_rubrica']
                })
        
        # Adiciona registros sem cod_fc aos sem match
        for _, row in sem_cod_fc.iterrows():
            sem_match.append({
                'id': row['id'],
                'fc_id_atual': row['fc_id'],
                'cod_fc': None,
                'rubrica': row['cod_rubrica']
            })
        
        print(f"\nResultados:")
        print(f"  Matches encontrados: {len(matches)}")
        print(f"  Sem match: {len(sem_match)}")
        
        return matches, sem_match
        
    except Exception as e:
        print(f"Erro no matching: {e}")
        return [], []

def atualizar_matches(matches):
    """
    Atualiza registros que fizeram match.
    """
    try:
        print(f"\n=== ATUALIZANDO MATCHES ===")
        
        if not matches:
            print("Nenhum match para atualizar")
            return 0
        
        atualizados = 0
        
        for match in matches:
            try:
                query = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_SERVIDORES
                    SET fc_id = :fc_id_novo,
                        atualizado_em = :atualizado_em
                    WHERE id = :id
                """)
                
                resultado = db.session.execute(query, {
                    'fc_id_novo': match['fc_id_novo'],
                    'atualizado_em': datetime.now(),
                    'id': match['id']
                })
                
                if resultado.rowcount > 0:
                    atualizados += 1
                
            except Exception as e:
                print(f"Erro ao atualizar ID {match['id']}: {e}")
                continue
        
        db.session.commit()
        print(f"Matches atualizados: {atualizados}")
        return atualizados
        
    except Exception as e:
        print(f"Erro geral na atualização de matches: {e}")
        db.session.rollback()
        return 0

def atualizar_sem_match(sem_match):
    """
    Atualiza registros sem match definindo fc_id como NULL.
    """
    try:
        print(f"\n=== ATUALIZANDO REGISTROS SEM MATCH ===")
        
        if not sem_match:
            print("Nenhum registro sem match para atualizar")
            return 0
        
        print(f"Registros para definir fc_id como NULL: {len(sem_match)}")
        
        atualizados = 0
        
        for item in sem_match:
            try:
                query = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_SERVIDORES
                    SET fc_id = NULL,
                        atualizado_em = :atualizado_em
                    WHERE id = :id
                """)
                
                resultado = db.session.execute(query, {
                    'atualizado_em': datetime.now(),
                    'id': item['id']
                })
                
                if resultado.rowcount > 0:
                    atualizados += 1
                    if atualizados <= 10:  # Mostra apenas os primeiros 10
                        print(f"  ID {item['id']}: fc_id definido como NULL")
                
            except Exception as e:
                print(f"Erro ao atualizar ID {item['id']}: {e}")
                continue
        
        db.session.commit()
        print(f"Registros sem match atualizados: {atualizados}")
        return atualizados
        
    except Exception as e:
        print(f"Erro geral na atualização sem match: {e}")
        db.session.rollback()
        return 0

# =================================================================================================================================================================
# Função Principal Simplificada
# =================================================================================================================================================================

def executar_atualizacao_simplificada():
    """
    Executa processo simplificado de atualização de fc_id.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO SIMPLIFICADO DE ATUALIZAÇÃO FC_ID ===\n")
        
        # 1. Carrega cod_fc do Excel
        print("1. Carregando cod_fc do Excel...")
        df_excel = carregar_cod_fc_excel()
        
        if df_excel is None:
            print("Falha ao carregar Excel!")
            return False
        
        # 2. Busca registros do sistema
        print("\n2. Buscando registros do sistema...")
        df_sistema = buscar_registros_sistema_fcs()
        
        if df_sistema is None or df_sistema.empty:
            print("Falha ao buscar registros do sistema!")
            return False
        
        # 3. Busca FCs disponíveis
        print("\n3. Buscando FCs disponíveis...")
        df_fcs = buscar_fcs_disponiveis()
        
        if df_fcs is None or df_fcs.empty:
            print("Falha ao buscar FCs!")
            return False
        
        # 4. Processa matching
        print("\n4. Processando matching...")
        matches, sem_match = processar_matching_simplificado(df_sistema, df_excel, df_fcs)
        
        # 5. Mostra resumo
        print(f"\n=== RESUMO ===")
        print(f"Total de registros processados: {len(df_sistema)}")
        print(f"Matches encontrados: {len(matches)}")
        print(f"Sem match (fc_id será NULL): {len(sem_match)}")
        
        # 6. Confirma operações
        if matches:
            resposta = input(f"\nDeseja atualizar {len(matches)} registros com match? (s/n): ").strip().lower()
            if resposta == 's':
                atualizar_matches(matches)
        
        if sem_match:
            resposta = input(f"\nDeseja definir fc_id como NULL para {len(sem_match)} registros sem match? (s/n): ").strip().lower()
            if resposta == 's':
                atualizar_sem_match(sem_match)
        
        print("\n=== PROCESSO CONCLUÍDO ===")
        return True

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    executar_atualizacao_simplificada()