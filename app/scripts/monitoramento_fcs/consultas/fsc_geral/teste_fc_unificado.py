# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para atualizar a coluna fc_unificada_id na tabela SGDP_SISTEMA_DE_FCS_GERAL
   baseado no matching de símbolos da tabela SGDP_SISTEMA_DE_FCS_UNIFICADO."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import re
from datetime import datetime
from sqlalchemy import text

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Funções de Matching de Símbolos
# =================================================================================================================================================================

def normalizar_simbolo_unificado(simbolo):
    """
    Normaliza o símbolo da tabela unificado para matching.
    Remove espaços, hífens e caracteres especiais.
    """
    if not simbolo:
        return ""
    
    # Remove espaços, hífens e converte para maiúsculo
    simbolo_normalizado = re.sub(r'[\s\-]', '', str(simbolo).upper())
    
    return simbolo_normalizado

def extrair_simbolo_base_geral(simbolo_geral):
    """
    Extrai o símbolo base do símbolo da tabela geral.
    Remove prefixos FCE-, GRAT-, FC, GRAT.
    """
    if not simbolo_geral:
        return ""
    
    simbolo = str(simbolo_geral).upper()
    
    # Padrões para remoção de prefixos
    padroes_remocao = [
        r'^FCE[\-]?',      # FCE- ou FCE
        r'^GRAT[\-]?',     # GRAT- ou GRAT
        r'^FC(?!E)',        # FC (mas não FCE)
    ]
    
    simbolo_base = simbolo
    for padrao in padroes_remocao:
        simbolo_base = re.sub(padrao, '', simbolo_base)
    
    # Remove espaços, hífens e outros caracteres especiais
    simbolo_base = re.sub(r'[\s\-]', '', simbolo_base)
    
    return simbolo_base

def criar_mapeamento_simbolos():
    """
    Cria o mapeamento entre símbolos unificado e geral.
    """
    try:
        print("=== CRIANDO MAPEAMENTO DE SÍMBOLOS ===\n")
        
        # 1. Busca símbolos da tabela unificado
        print("1. Buscando símbolos da tabela SGDP_SISTEMA_DE_FCS_UNIFICADO...")
        
        query_unificado = text("""
            SELECT 
                id as fc_unificada_id,
                simbolo
            FROM SGDP_SISTEMA_DE_FCS_UNIFICADO
            WHERE simbolo IS NOT NULL
            AND simbolo != ''
            ORDER BY simbolo
        """)
        
        resultados_unificado = db.session.execute(query_unificado).fetchall()
        
        print(f"Símbolos unificado encontrados: {len(resultados_unificado)}")
        
        # 2. Busca símbolos da tabela geral
        print("\n2. Buscando símbolos da tabela SGDP_SISTEMA_DE_FCS_GERAL...")
        
        query_geral = text("""
            SELECT 
                id,
                simbolo,
                fc_unificada_id
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE simbolo IS NOT NULL
            AND simbolo != ''
            ORDER BY simbolo
        """)
        
        resultados_geral = db.session.execute(query_geral).fetchall()
        
        print(f"Símbolos geral encontrados: {len(resultados_geral)}")
        
        # 3. Cria dicionário de símbolos unificado normalizados
        simbolos_unificado = {}
        for resultado in resultados_unificado:
            simbolo_normalizado = normalizar_simbolo_unificado(resultado.simbolo)
            if simbolo_normalizado:
                simbolos_unificado[simbolo_normalizado] = {
                    'fc_unificada_id': resultado.fc_unificada_id,
                    'simbolo_original': resultado.simbolo
                }
        
        print(f"Símbolos unificado normalizados: {len(simbolos_unificado)}")
        
        # 4. Processa símbolos da tabela geral
        matches_encontrados = []
        sem_match = []
        ja_preenchidos = []
        
        print("\n3. Processando matching de símbolos...")
        
        for resultado in resultados_geral:
            simbolo_geral = resultado.simbolo
            simbolo_base = extrair_simbolo_base_geral(simbolo_geral)
            
            # Verifica se já tem fc_unificada_id preenchido
            if resultado.fc_unificada_id:
                ja_preenchidos.append({
                    'id': resultado.id,
                    'simbolo_geral': simbolo_geral,
                    'fc_unificada_id_atual': resultado.fc_unificada_id
                })
                continue
            
            # Procura match no dicionário unificado
            if simbolo_base in simbolos_unificado:
                match_info = simbolos_unificado[simbolo_base]
                
                matches_encontrados.append({
                    'id': resultado.id,
                    'simbolo_geral': simbolo_geral,
                    'simbolo_base': simbolo_base,
                    'simbolo_unificado': match_info['simbolo_original'],
                    'fc_unificada_id': match_info['fc_unificada_id']
                })
            else:
                sem_match.append({
                    'id': resultado.id,
                    'simbolo_geral': simbolo_geral,
                    'simbolo_base': simbolo_base
                })
        
        # 5. Relatório do matching
        print(f"\n=== RESULTADO DO MATCHING ===")
        print(f"Matches encontrados: {len(matches_encontrados)}")
        print(f"Sem match: {len(sem_match)}")
        print(f"Já preenchidos: {len(ja_preenchidos)}")
        
        # Mostra exemplos de matches
        if matches_encontrados:
            print(f"\nExemplos de matches encontrados (primeiros 10):")
            for i, match in enumerate(matches_encontrados[:10]):
                print(f"  {i+1:2d}. Geral: '{match['simbolo_geral']}' → Unificado: '{match['simbolo_unificado']}' (ID: {match['fc_unificada_id']})")
        
        # Mostra exemplos sem match
        if sem_match:
            print(f"\nExemplos sem match (primeiros 10):")
            for i, item in enumerate(sem_match[:10]):
                print(f"  {i+1:2d}. Geral: '{item['simbolo_geral']}' → Base: '{item['simbolo_base']}' (SEM MATCH)")
        
        return matches_encontrados, sem_match, ja_preenchidos
        
    except Exception as e:
        print(f"Erro ao criar mapeamento de símbolos: {e}")
        import traceback
        traceback.print_exc()
        return [], [], []

# =================================================================================================================================================================
# Função de Atualização
# =================================================================================================================================================================

def atualizar_fc_unificada_id_por_simbolo(matches_encontrados, confirmar=True):
    """
    Atualiza a coluna fc_unificada_id baseado no matching de símbolos.
    """
    try:
        print(f"\n=== ATUALIZANDO FC_UNIFICADA_ID POR SÍMBOLO ===")
        
        if not matches_encontrados:
            print("Nenhum match para atualizar!")
            return False
        
        total_updates = len(matches_encontrados)
        print(f"Total de atualizações: {total_updates}")
        
        if confirmar:
            print(f"\nExemplos de atualizações que serão feitas:")
            for i, match in enumerate(matches_encontrados[:5]):
                print(f"  {i+1}. ID {match['id']}: '{match['simbolo_geral']}' → fc_unificada_id = {match['fc_unificada_id']}")
            
            if total_updates > 5:
                print(f"  ... e mais {total_updates - 5} registros")
            
            resposta = input(f"\nConfirma a atualização de {total_updates} registros? (s/N): ")
            if resposta.lower() not in ['s', 'sim', 'y', 'yes']:
                print("Atualização cancelada pelo usuário")
                return False
        
        # Executa atualizações
        atualizados = 0
        erros = 0
        
        print(f"\nIniciando atualizações...")
        
        for i, match in enumerate(matches_encontrados):
            try:
                if i % 50 == 0:
                    print(f"  Atualizando {i+1}/{total_updates}...")
                
                # Converte tipos se necessário
                fc_unificada_id = match['fc_unificada_id']
                id_registro = match['id']
                
                if hasattr(fc_unificada_id, 'item'):
                    fc_unificada_id = fc_unificada_id.item()
                else:
                    fc_unificada_id = int(fc_unificada_id)
                
                if hasattr(id_registro, 'item'):
                    id_registro = id_registro.item()
                else:
                    id_registro = int(id_registro)
                
                # Query de update
                query_update = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_GERAL
                    SET fc_unificada_id = :fc_unificada_id,
                        atualizado_em = :atualizado_em
                    WHERE id = :id
                """)
                
                resultado = db.session.execute(query_update, {
                    'fc_unificada_id': fc_unificada_id,
                    'atualizado_em': datetime.now(),
                    'id': id_registro
                })
                
                if resultado.rowcount > 0:
                    atualizados += 1
                else:
                    erros += 1
                    print(f"    Erro: Nenhuma linha afetada para ID {id_registro}")
                
                # Commit a cada 100 registros
                if (i + 1) % 100 == 0:
                    db.session.commit()
                    print(f"    Commit realizado após {i+1} atualizações")
                
            except Exception as e:
                erros += 1
                print(f"    Erro ao atualizar ID {match.get('id', 'N/A')}: {e}")
                continue
        
        # Commit final
        db.session.commit()
        
        print(f"\n=== RESULTADO DA ATUALIZAÇÃO ===")
        print(f"Total processado: {total_updates}")
        print(f"Atualizados com sucesso: {atualizados}")
        print(f"Erros: {erros}")
        
        if atualizados > 0:
            taxa_sucesso = (atualizados / total_updates) * 100
            print(f"Taxa de sucesso: {taxa_sucesso:.1f}%")
        
        return atualizados > 0
        
    except Exception as e:
        print(f"Erro durante atualização: {e}")
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_atualizacao_por_simbolo():
    """
    Executa todo o processo de atualização baseado em símbolos.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== ATUALIZAÇÃO FC_UNIFICADA_ID POR SÍMBOLOS ===\n")
        print("Padrões de matching:")
        print("  Unificado: CENT1 → Geral: FCE-CENT1, GRAT-CENT1")
        print("  Unificado: SECAF-CEPI-3 → Geral: FCESECAF-3, GRATSECAF-3")
        print("  Unificado: GP → Geral: FCGP, GRATGP")
        print("=" * 60)
        
        try:
            # 1. Cria mapeamento de símbolos
            print("\nETAPA 1: Criando mapeamento de símbolos...")
            matches_encontrados, sem_match, ja_preenchidos = criar_mapeamento_simbolos()
            
            if not matches_encontrados and not sem_match:
                print("Falha ao criar mapeamento de símbolos!")
                return False
            
            # 2. Confirma atualização
            if matches_encontrados:
                print(f"\nETAPA 2: Confirmação de atualização...")
                print(f"Matches encontrados: {len(matches_encontrados)}")
                print(f"Registros sem match: {len(sem_match)}")
                print(f"Registros já preenchidos: {len(ja_preenchidos)}")
                
                # 3. Atualiza registros
                print("\nETAPA 3: Atualizando registros...")
                sucesso = atualizar_fc_unificada_id_por_simbolo(matches_encontrados, confirmar=True)
                
                if sucesso:
                    print("\nATUALIZAÇÃO CONCLUÍDA COM SUCESSO!")
                    return True
                else:
                    print("\nFALHA NA ATUALIZAÇÃO!")
                    return False
            else:
                print("\nNenhum match encontrado para atualizar!")
                return True
            
        except Exception as e:
            print(f"ERRO GERAL: {e}")
            import traceback
            traceback.print_exc()
            return False

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    print("=== SCRIPT DE ATUALIZAÇÃO POR SÍMBOLOS ===\n")
    
    try:
        executar_atualizacao_por_simbolo()
            
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
        import traceback
        traceback.print_exc()