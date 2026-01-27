# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular a tabela SGDP_SISTEMA_DE_FCS_VAGAS baseado na quantidade total
   de cada FC na tabela SGDP_SISTEMA_DE_FCS_UNIFICADO.
   Cria uma linha para cada unidade da qtd_total usando fc_unificado_id."""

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
# Funções de Análise e Busca
# =================================================================================================================================================================

def analisar_tabela_vagas_atual():
    """
    Analisa a situação atual da tabela SGDP_SISTEMA_DE_FCS_VAGAS.
    """
    try:
        print(f"\n=== ANÁLISE: SITUAÇÃO ATUAL DA TABELA VAGAS ===")
        
        query_vagas_atual = text("""
            SELECT 
                COUNT(*) as total_vagas,
                COUNT(DISTINCT fc_unificado_id) as fcs_unificados_unicos,
                MIN(id) as menor_id,
                MAX(id) as maior_id
            FROM SGDP_SISTEMA_DE_FCS_VAGAS
        """)
        
        resultado = db.session.execute(query_vagas_atual).first()
        
        print(f"Situação atual da tabela SGDP_SISTEMA_DE_FCS_VAGAS:")
        print(f"  - Total de vagas: {resultado.total_vagas}")
        print(f"  - FCs Unificados únicos: {resultado.fcs_unificados_unicos}")
        print(f"  - ID mínimo: {resultado.menor_id}")
        print(f"  - ID máximo: {resultado.maior_id}")
        
        # Verifica distribuição por FC Unificado
        if resultado.total_vagas > 0:
            query_distribuicao = text("""
                SELECT TOP 10
                    v.fc_unificado_id,
                    u.simbolo,
                    COUNT(*) as quantidade_vagas
                FROM SGDP_SISTEMA_DE_FCS_VAGAS v
                LEFT JOIN SGDP_SISTEMA_DE_FCS_UNIFICADO u ON v.fc_unificado_id = u.id
                GROUP BY v.fc_unificado_id, u.simbolo
                ORDER BY quantidade_vagas DESC
            """)
            
            distribuicao = db.session.execute(query_distribuicao).fetchall()
            
            print(f"\nDistribuição atual (top 10 FCs Unificados com mais vagas):")
            for dist in distribuicao:
                simbolo = dist.simbolo or 'N/A'
                print(f"  FC Unificado {dist.fc_unificado_id} ({simbolo}): {dist.quantidade_vagas} vagas")
        
        return resultado.total_vagas
        
    except Exception as e:
        print(f"Erro ao analisar tabela de vagas: {e}")
        return 0

def buscar_fcs_unificado_com_qtd():
    """
    Busca todos os FCs da tabela SGDP_SISTEMA_DE_FCS_UNIFICADO com suas quantidades.
    """
    try:
        print(f"\n=== BUSCANDO FCS UNIFICADO COM QUANTIDADES ===")
        
        query_fcs = text("""
            SELECT 
                id,
                simbolo,
                qtd_total
            FROM SGDP_SISTEMA_DE_FCS_UNIFICADO
            WHERE qtd_total IS NOT NULL 
            AND qtd_total > 0
            ORDER BY id
        """)
        
        resultados = db.session.execute(query_fcs).fetchall()
        
        print(f"FCs Unificados encontrados com qtd_total válida: {len(resultados)}")
        
        # Converte para lista de dicionários
        fcs_dados = []
        total_vagas_necessarias = 0
        
        for resultado in resultados:
            qtd_total = int(resultado.qtd_total) if resultado.qtd_total else 0
            total_vagas_necessarias += qtd_total
            
            fc_info = {
                'id': resultado.id,
                'simbolo': resultado.simbolo,
                'qtd_total': qtd_total
            }
            
            fcs_dados.append(fc_info)
        
        print(f"Total de vagas necessárias: {total_vagas_necessarias}")
        
        # Estatísticas
        if fcs_dados:
            qtd_maxima = max(fc['qtd_total'] for fc in fcs_dados)
            qtd_minima = min(fc['qtd_total'] for fc in fcs_dados)
            qtd_media = sum(fc['qtd_total'] for fc in fcs_dados) / len(fcs_dados)
            
            print(f"Estatísticas de quantidade:")
            print(f"  - Quantidade máxima: {qtd_maxima}")
            print(f"  - Quantidade mínima: {qtd_minima}")
            print(f"  - Quantidade média: {qtd_media:.1f}")
        
        # Mostra alguns exemplos
        print(f"\nExemplos (primeiros 10 FCs Unificados):")
        for i, fc in enumerate(fcs_dados[:10]):
            simbolo = fc['simbolo'] or 'N/A'
            print(f"  {i+1:2d}. FC Unificado ID: {fc['id']} | Símbolo: {simbolo} | qtd_total: {fc['qtd_total']}")
        
        return fcs_dados, total_vagas_necessarias
        
    except Exception as e:
        print(f"Erro ao buscar FCs unificado: {e}")
        import traceback
        traceback.print_exc()
        return [], 0

def verificar_vagas_existentes(fcs_dados):
    """
    Verifica quais FCs Unificados já possuem vagas na tabela e quantas.
    """
    try:
        print(f"\n=== VERIFICANDO VAGAS EXISTENTES ===")
        
        if not fcs_dados:
            print("Nenhum FC Unificado para verificar.")
            return {}
        
        # Busca vagas existentes para os FCs Unificados
        fc_ids = [fc['id'] for fc in fcs_dados]
        fc_ids_str = ','.join(map(str, fc_ids))
        
        query_vagas_existentes = text(f"""
            SELECT 
                fc_unificado_id,
                COUNT(*) as vagas_existentes
            FROM SGDP_SISTEMA_DE_FCS_VAGAS
            WHERE fc_unificado_id IN ({fc_ids_str})
            GROUP BY fc_unificado_id
        """)
        
        resultados = db.session.execute(query_vagas_existentes).fetchall()
        
        # Cria dicionário com vagas existentes
        vagas_existentes = {}
        for resultado in resultados:
            vagas_existentes[resultado.fc_unificado_id] = resultado.vagas_existentes
        
        print(f"FCs Unificados com vagas existentes: {len(vagas_existentes)}")
        
        # Analisa diferenças
        fcs_para_criar = []
        fcs_para_ajustar = []
        fcs_corretos = []
        
        for fc in fcs_dados:
            fc_id = fc['id']
            qtd_necessaria = fc['qtd_total']
            qtd_existente = vagas_existentes.get(fc_id, 0)
            simbolo = fc['simbolo'] or 'N/A'
            
            if qtd_existente == 0:
                fcs_para_criar.append({
                    'fc_id': fc_id,
                    'simbolo': simbolo,
                    'qtd_necessaria': qtd_necessaria,
                    'qtd_existente': qtd_existente,
                    'diferenca': qtd_necessaria,
                    'acao': 'CRIAR',
                })
            elif qtd_existente != qtd_necessaria:
                fcs_para_ajustar.append({
                    'fc_id': fc_id,
                    'simbolo': simbolo,
                    'qtd_necessaria': qtd_necessaria,
                    'qtd_existente': qtd_existente,
                    'diferenca': qtd_necessaria - qtd_existente,
                    'acao': 'ADICIONAR' if qtd_necessaria > qtd_existente else 'REMOVER',
                })
            else:
                fcs_corretos.append({
                    'fc_id': fc_id,
                    'simbolo': simbolo,
                    'qtd_necessaria': qtd_necessaria,
                    'qtd_existente': qtd_existente,
                    'diferenca': 0,
                    'acao': 'OK',
                })
        
        print(f"\nAnálise das vagas:")
        print(f"  - FCs Unificados para criar vagas: {len(fcs_para_criar)}")
        print(f"  - FCs Unificados para ajustar vagas: {len(fcs_para_ajustar)}")
        print(f"  - FCs Unificados com vagas corretas: {len(fcs_corretos)}")
        
        # Mostra alguns exemplos de cada categoria
        if fcs_para_criar:
            print(f"\nExemplos de FCs Unificados para criar (primeiros 5):")
            for i, fc in enumerate(fcs_para_criar[:5]):
                print(f"  {i+1}. FC {fc['fc_id']} ({fc['simbolo']}): criar {fc['qtd_necessaria']} vagas")
        
        if fcs_para_ajustar:
            print(f"\nExemplos de FCs Unificados para ajustar (primeiros 5):")
            for i, fc in enumerate(fcs_para_ajustar[:5]):
                acao_desc = f"adicionar {fc['diferenca']}" if fc['diferenca'] > 0 else f"remover {abs(fc['diferenca'])}"
                print(f"  {i+1}. FC {fc['fc_id']} ({fc['simbolo']}): {acao_desc} vagas (tem {fc['qtd_existente']}, precisa {fc['qtd_necessaria']})")
        
        return {
            'para_criar': fcs_para_criar,
            'para_ajustar': fcs_para_ajustar,
            'corretos': fcs_corretos,
            'vagas_existentes': vagas_existentes
        }
        
    except Exception as e:
        print(f"Erro ao verificar vagas existentes: {e}")
        import traceback
        traceback.print_exc()
        return {}

# =================================================================================================================================================================
# Funções de Criação de Vagas
# =================================================================================================================================================================

def gerar_vagas_para_insercao(analise_vagas):
    """
    Gera a lista de vagas que precisam ser inseridas.
    """
    try:
        print(f"\n=== GERANDO VAGAS PARA INSERÇÃO ===")
        
        vagas_para_inserir = []
        
        # Processa FCs Unificados que precisam de novas vagas
        fcs_para_criar = analise_vagas.get('para_criar', [])
        fcs_para_ajustar = analise_vagas.get('para_ajustar', [])
        
        # FCs Unificados que precisam de vagas criadas do zero
        for fc_info in fcs_para_criar:
            fc_id = fc_info['fc_id']
            qtd_necessaria = fc_info['qtd_necessaria']
            simbolo = fc_info['simbolo']
            
            print(f"  Gerando {qtd_necessaria} vagas para FC Unificado {fc_id} ({simbolo})")
            
            for i in range(qtd_necessaria):
                vaga = {
                    'fc_unificado_id': fc_id,
                    'coordenacao_regional_id': None,
                    'unidade_id': None,
                    'cargo_id': None,
                    'observacao': f'Vaga {i+1} do FC Unificado {simbolo} (ID: {fc_id})',
                    'extinta': False,
                    'criado_em': datetime.now(),
                    'atualizado_em': datetime.now()
                }
                vagas_para_inserir.append(vaga)
        
        # FCs Unificados que precisam de vagas adicionais
        for fc_info in fcs_para_ajustar:
            if fc_info['diferenca'] > 0:  # Só adiciona se diferença for positiva
                fc_id = fc_info['fc_id']
                qtd_adicional = fc_info['diferenca']
                qtd_existente = fc_info['qtd_existente']
                simbolo = fc_info['simbolo']
                
                print(f"  Gerando {qtd_adicional} vagas adicionais para FC Unificado {fc_id} ({simbolo})")
                
                for i in range(qtd_adicional):
                    vaga = {
                        'fc_unificado_id': fc_id,
                        'coordenacao_regional_id': None,
                        'unidade_id': None,
                        'cargo_id': None,
                        'observacao': f'Vaga {qtd_existente + i + 1} do FC Unificado {simbolo} (ID: {fc_id})',
                        'extinta': False,
                        'criado_em': datetime.now(),
                        'atualizado_em': datetime.now()
                    }
                    vagas_para_inserir.append(vaga)
        
        print(f"\nTotal de vagas geradas para inserção: {len(vagas_para_inserir)}")
        
        # Estatísticas por FC Unificado
        vagas_por_fc = {}
        for vaga in vagas_para_inserir:
            fc_id = vaga['fc_unificado_id']
            vagas_por_fc[fc_id] = vagas_por_fc.get(fc_id, 0) + 1
        
        print(f"Distribuição de vagas por FC Unificado:")
        for fc_id, quantidade in sorted(vagas_por_fc.items()):
            print(f"  FC Unificado {fc_id}: {quantidade} vagas")
        
        return vagas_para_inserir
        
    except Exception as e:
        print(f"Erro ao gerar vagas para inserção: {e}")
        import traceback
        traceback.print_exc()
        return []

def remover_vagas_excedentes(analise_vagas):
    """
    Remove vagas excedentes quando qtd_total é menor que vagas existentes.
    """
    try:
        print(f"\n=== REMOVENDO VAGAS EXCEDENTES ===")
        
        fcs_para_ajustar = analise_vagas.get('para_ajustar', [])
        fcs_para_remover = [fc for fc in fcs_para_ajustar if fc['diferenca'] < 0]
        
        if not fcs_para_remover:
            print("Nenhuma vaga excedente para remover.")
            return True
        
        total_removidas = 0
        
        for fc_info in fcs_para_remover:
            fc_id = fc_info['fc_id']
            qtd_para_remover = abs(fc_info['diferenca'])
            simbolo = fc_info['simbolo']
            
            print(f"  Removendo {qtd_para_remover} vagas excedentes do FC Unificado {fc_id} ({simbolo})")
            
            # Remove as vagas mais recentes primeiro (que não estão ocupadas)
            query_remover = text("""
                DELETE FROM SGDP_SISTEMA_DE_FCS_VAGAS
                WHERE id IN (
                    SELECT TOP (:qtd_para_remover) v.id
                    FROM SGDP_SISTEMA_DE_FCS_VAGAS v
                    LEFT JOIN SGDP_SISTEMA_DE_FCS_SERVIDORES s ON s.vaga_id = v.id 
                        AND (s.data_fim IS NULL OR s.data_fim > GETDATE())
                    WHERE v.fc_unificado_id = :fc_id
                    AND s.id IS NULL  -- Apenas vagas não ocupadas
                    ORDER BY v.id DESC
                )
            """)
            
            resultado = db.session.execute(query_remover, {
                'qtd_para_remover': qtd_para_remover,
                'fc_id': fc_id
            })
            
            removidas = resultado.rowcount
            total_removidas += removidas
            
            print(f"    Removidas: {removidas} vagas")
            
            if removidas < qtd_para_remover:
                print(f"    Aviso: Só foi possível remover {removidas} de {qtd_para_remover} vagas (outras podem estar ocupadas)")
        
        # Commit das remoções
        db.session.commit()
        
        print(f"\nTotal de vagas removidas: {total_removidas}")
        return True
        
    except Exception as e:
        print(f"Erro ao remover vagas excedentes: {e}")
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return False

def inserir_vagas(vagas_para_inserir):
    """
    Insere as vagas na tabela SGDP_SISTEMA_DE_FCS_VAGAS.
    """
    try:
        print(f"\n=== INSERINDO VAGAS ===")
        
        if not vagas_para_inserir:
            print("Nenhuma vaga para inserir!")
            return True
        
        total_vagas = len(vagas_para_inserir)
        inseridas = 0
        erros = 0
        
        print(f"Inserindo {total_vagas} vagas...")
        print("="*80)
        
        for i, vaga in enumerate(vagas_para_inserir):
            try:
                if i % 100 == 0:
                    print(f"\n[{i+1:4d}/{total_vagas}] Progresso: {((i+1)/total_vagas*100):.1f}%")
                
                # Converte tipos numpy para Python nativos se necessário
                fc_unificado_id = vaga['fc_unificado_id']
                if hasattr(fc_unificado_id, 'item'):
                    fc_unificado_id = fc_unificado_id.item()
                else:
                    fc_unificado_id = int(fc_unificado_id)
                
                # Query de inserção
                # query_insert = text("""
                #     INSERT INTO SGDP_SISTEMA_DE_FCS_VAGAS 
                #     (fc_unificado_id, coordenacao_regional_id, unidade_id, cargo_id, observacao, extinta, criado_em, atualizado_em)
                #     VALUES (:fc_unificado_id, :coordenacao_regional_id, :unidade_id, :cargo_id, :observacao, :extinta, :criado_em, :atualizado_em)
                # """)
                
                # resultado = db.session.execute(query_insert, {
                #     'fc_unificado_id': fc_unificado_id,
                #     'coordenacao_regional_id': vaga['coordenacao_regional_id'],
                #     'unidade_id': vaga['unidade_id'],
                #     'cargo_id': vaga['cargo_id'],
                #     'observacao': vaga['observacao'],
                #     'extinta': vaga['extinta'],
                #     'criado_em': vaga['criado_em'],
                #     'atualizado_em': vaga['atualizado_em']
                # })

                query_insert = text("""
                    INSERT INTO SGDP_SISTEMA_DE_FCS_VAGAS 
                    (fc_unificado_id, coordenacao_regional_id, unidade_id, cargo_id, extinta, criado_em, atualizado_em)
                    VALUES (:fc_unificado_id, :coordenacao_regional_id, :unidade_id, :cargo_id, :extinta, :criado_em, :atualizado_em)
                """)
                
                resultado = db.session.execute(query_insert, {
                    'fc_unificado_id': fc_unificado_id,
                    'coordenacao_regional_id': vaga['coordenacao_regional_id'],
                    'unidade_id': vaga['unidade_id'],
                    'cargo_id': vaga['cargo_id'],
                    'extinta': vaga['extinta'],
                    'criado_em': vaga['criado_em'],
                    'atualizado_em': vaga['atualizado_em']
                })
                
                if resultado.rowcount > 0:
                    inseridas += 1
                else:
                    erros += 1
                
                # Commit a cada 100 registros
                if (i + 1) % 100 == 0:
                    db.session.commit()
                    print(f"  COMMIT realizado após {i+1} inserções")
                
            except Exception as e:
                erros += 1
                print(f"  ERRO na vaga {i+1}: {e}")
                continue
        
        # Commit final
        db.session.commit()
        
        # Relatório final
        print("\n" + "="*80)
        print("=== RESUMO DA INSERÇÃO DE VAGAS ===")
        print(f"Total de vagas processadas: {total_vagas}")
        print(f"Vagas inseridas: {inseridas}")
        print(f"Erros encontrados: {erros}")
        
        if total_vagas > 0:
            print(f"Taxa de sucesso: {(inseridas / total_vagas * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro geral na inserção de vagas: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_populacao_vagas_unificado():
    """
    Executa todo o processo de população da tabela de vagas baseado em FCs Unificados.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== POPULAÇÃO DA TABELA SGDP_SISTEMA_DE_FCS_VAGAS (BASEADO EM UNIFICADO) ===\n")
        
        try:
            # 1. Analisa situação atual da tabela de vagas
            print("ETAPA 1: Analisando situação atual da tabela de vagas...")
            vagas_atuais = analisar_tabela_vagas_atual()
            
            # 2. Busca FCs unificado com quantidades
            print("\nETAPA 2: Buscando FCs unificado com quantidades...")
            fcs_dados, total_vagas_necessarias = buscar_fcs_unificado_com_qtd()
            
            if not fcs_dados:
                print("Nenhum FC Unificado encontrado com qtd_total válida!")
                return False
            
            # 3. Verifica vagas existentes
            print("\nETAPA 3: Verificando vagas existentes...")
            analise_vagas = verificar_vagas_existentes(fcs_dados)
            
            if not analise_vagas:
                print("Falha na análise de vagas existentes!")
                return False
            
            # 4. Gera vagas para inserção
            print("\nETAPA 4: Gerando vagas para inserção...")
            vagas_para_inserir = gerar_vagas_para_insercao(analise_vagas)
            
            # 5. Remove vagas excedentes se necessário
            # print("\nETAPA 5: Verificando vagas excedentes...")
            # if not remover_vagas_excedentes(analise_vagas):
            #     print("Falha ao remover vagas excedentes!")
            #     return False
            
            # 6. Confirma inserção
            if vagas_para_inserir:
                
                resposta = input(f"\nDeseja inserir {len(vagas_para_inserir)} novas vagas? (s/n): ").strip().lower()
                
                if resposta not in ['s', 'sim', 'y', 'yes']:
                    print("Operação cancelada pelo usuário.")
                    return False
                
                # 7. Insere vagas
                print("\nETAPA 6: Inserindo vagas...")
                if not inserir_vagas(vagas_para_inserir):
                    print("Falha ao inserir vagas!")
                    return False
            else:
                print("\nNenhuma vaga nova para inserir!")
            
            # 8. Análise final
            print("\nETAPA 7: Análise final...")
            analisar_tabela_vagas_atual()
            
            print("\nPROCESSO CONCLUÍDO COM SUCESSO!")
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
    executar_populacao_vagas_unificado()
