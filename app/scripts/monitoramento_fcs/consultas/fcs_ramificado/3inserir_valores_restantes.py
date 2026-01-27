# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular valor_unitario restante na tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO
   baseado nos valores da tabela SGDP_SISTEMA_DE_FCS_GERAL através da correspondência fc_id → id."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
from datetime import datetime
from sqlalchemy import text

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Funções de Análise
# =================================================================================================================================================================

def analisar_estrutura_atual():
    """
    Analisa a estrutura atual das tabelas para identificar registros sem valor_unitario.
    """
    try:
        print("=== ANÁLISE DA ESTRUTURA ATUAL ===\n")
        
        # Análise da tabela RAMIFICADO
        print("--- SGDP_SISTEMA_DE_FCS_RAMIFICADO ---")
        
        query_ramificado_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(CASE WHEN valor_unitario IS NOT NULL THEN 1 END) as com_valor_unitario,
                COUNT(CASE WHEN valor_unitario IS NULL THEN 1 END) as sem_valor_unitario,
                COUNT(DISTINCT fc_id) as fcs_unicos
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
        """)
        
        stats_ramificado = db.session.execute(query_ramificado_stats).first()
        
        print(f"Total de registros: {stats_ramificado.total_registros}")
        print(f"Com valor_unitario: {stats_ramificado.com_valor_unitario}")
        print(f"Sem valor_unitario: {stats_ramificado.sem_valor_unitario}")
        print(f"FCs únicos: {stats_ramificado.fcs_unicos}")
        
        # Análise da tabela GERAL
        print(f"\n--- SGDP_SISTEMA_DE_FCS_GERAL ---")
        
        query_geral_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(CASE WHEN valor_unitario IS NOT NULL THEN 1 END) as com_valor_unitario,
                COUNT(CASE WHEN valor_unitario IS NULL THEN 1 END) as sem_valor_unitario,
                COUNT(DISTINCT id) as ids_unicos
            FROM SGDP_SISTEMA_DE_FCS_GERAL
        """)
        
        stats_geral = db.session.execute(query_geral_stats).first()
        
        print(f"Total de registros: {stats_geral.total_registros}")
        print(f"Com valor_unitario: {stats_geral.com_valor_unitario}")
        print(f"Sem valor_unitario: {stats_geral.sem_valor_unitario}")
        print(f"IDs únicos: {stats_geral.ids_unicos}")
        
        # Análise de correspondência
        print(f"\n--- ANÁLISE DE CORRESPONDÊNCIA ---")
        
        query_correspondencia = text("""
            SELECT 
                COUNT(*) as registros_correspondentes,
                COUNT(CASE WHEN g.valor_unitario IS NOT NULL AND r.valor_unitario IS NULL THEN 1 END) as podem_ser_populados,
                COUNT(CASE WHEN g.valor_unitario IS NULL THEN 1 END) as geral_sem_valor,
                COUNT(CASE WHEN r.valor_unitario IS NOT NULL THEN 1 END) as ramificado_ja_tem_valor
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO r
            INNER JOIN SGDP_SISTEMA_DE_FCS_GERAL g ON r.fc_id = g.id
        """)
        
        stats_corresp = db.session.execute(query_correspondencia).first()
        
        print(f"Registros com correspondência fc_id → id: {stats_corresp.registros_correspondentes}")
        print(f"Podem ser populados (GERAL tem valor, RAMIFICADO não): {stats_corresp.podem_ser_populados}")
        print(f"GERAL sem valor: {stats_corresp.geral_sem_valor}")
        print(f"RAMIFICADO já tem valor: {stats_corresp.ramificado_ja_tem_valor}")
        
        # Verifica registros órfãos
        query_orfaos = text("""
            SELECT COUNT(*) as registros_orfaos
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO r
            LEFT JOIN SGDP_SISTEMA_DE_FCS_GERAL g ON r.fc_id = g.id
            WHERE g.id IS NULL
        """)
        
        orfaos = db.session.execute(query_orfaos).first()
        print(f"Registros órfãos (fc_id sem correspondência): {orfaos.registros_orfaos}")
        
        return True
        
    except Exception as e:
        print(f"Erro ao analisar estrutura: {e}")
        import traceback
        traceback.print_exc()
        return False

def buscar_registros_para_popular():
    """
    Busca registros que podem ter valor_unitario populado.
    """
    try:
        print(f"\n=== BUSCANDO REGISTROS PARA POPULAR ===\n")
        
        # Busca registros que podem ser populados
        query_buscar = text("""
            SELECT 
                r.id as ramificado_id,
                r.fc_id,
                r.caracteristica,
                r.valor_unitario as valor_atual_ramificado,
                g.id as geral_id,
                g.simbolo,
                g.valor_unitario as valor_geral,
                g.descricao,
                g.tabela_origem
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO r
            INNER JOIN SGDP_SISTEMA_DE_FCS_GERAL g ON r.fc_id = g.id
            WHERE g.valor_unitario IS NOT NULL 
            AND r.valor_unitario IS NULL
            ORDER BY g.simbolo, r.caracteristica
        """)
        
        registros = db.session.execute(query_buscar).fetchall()
        
        print(f"Registros encontrados para popular: {len(registros)}")
        
        if registros:
            print(f"\nExemplos (primeiros 10):")
            for i, reg in enumerate(registros[:10]):
                print(f"  {i+1}. RAMIFICADO ID {reg.ramificado_id} (FC_ID: {reg.fc_id})")
                print(f"     Símbolo: {reg.simbolo}")
                print(f"     Característica: {reg.caracteristica}")
                print(f"     Valor GERAL: {reg.valor_geral}")
                print(f"     Tabela origem: {reg.tabela_origem}")
                print()
        
        # Estatísticas por tabela_origem
        query_por_origem = text("""
            SELECT 
                g.tabela_origem,
                COUNT(*) as quantidade,
                AVG(g.valor_unitario) as valor_medio,
                MIN(g.valor_unitario) as valor_min,
                MAX(g.valor_unitario) as valor_max
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO r
            INNER JOIN SGDP_SISTEMA_DE_FCS_GERAL g ON r.fc_id = g.id
            WHERE g.valor_unitario IS NOT NULL 
            AND r.valor_unitario IS NULL
            GROUP BY g.tabela_origem
            ORDER BY quantidade DESC
        """)
        
        por_origem = db.session.execute(query_por_origem).fetchall()
        
        if por_origem:
            print(f"Distribuição por tabela_origem:")
            for origem in por_origem:
                print(f"  - {origem.tabela_origem}: {origem.quantidade} registros")
                print(f"    Valor médio: {origem.valor_medio:.2f} | Min: {origem.valor_min} | Max: {origem.valor_max}")
        
        return registros
        
    except Exception as e:
        print(f"Erro ao buscar registros: {e}")
        import traceback
        traceback.print_exc()
        return []

def popular_valores_unitarios(registros):
    """
    Popula os valores unitários na tabela RAMIFICADO.
    """
    try:
        print(f"\n=== POPULANDO VALORES UNITÁRIOS ===\n")
        
        if not registros:
            print("Nenhum registro para popular.")
            return True
        
        populados = 0
        erros = 0
        valores_zerados = 0
        
        for i, registro in enumerate(registros):
            try:
                ramificado_id = registro.ramificado_id
                fc_id = registro.fc_id
                simbolo = registro.simbolo
                caracteristica = registro.caracteristica
                valor_geral = float(registro.valor_geral)
                
                print(f"[{i+1}/{len(registros)}] Populando RAMIFICADO ID {ramificado_id}:")
                print(f"  FC_ID: {fc_id} | Símbolo: {simbolo}")
                print(f"  Característica: {caracteristica}")
                print(f"  Valor a popular: {valor_geral}")
                
                # Verifica se valor é zero
                if valor_geral == 0:
                    valores_zerados += 1
                    print(f"  ⚠️ VALOR ZERO - Populando mesmo assim")
                
                # Executa atualização
                query_update = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_RAMIFICADO
                    SET 
                        valor_unitario = :valor_unitario,
                        atualizado_em = :atualizado_em
                    WHERE id = :ramificado_id
                """)
                
                resultado = db.session.execute(query_update, {
                    'valor_unitario': valor_geral,
                    'atualizado_em': datetime.now(),
                    'ramificado_id': ramificado_id
                })
                
                if resultado.rowcount > 0:
                    populados += 1
                    print(f"  ✅ POPULADO com sucesso")
                else:
                    erros += 1
                    print(f"  ❌ ERRO: Falha na atualização")
                
                # Commit a cada 100 registros
                if (populados + erros) % 100 == 0:
                    db.session.commit()
                    print(f"  💾 COMMIT após {populados + erros} registros processados")
                
                # Mostra progresso a cada 50 registros
                if (i + 1) % 50 == 0:
                    print(f"\n--- PROGRESSO: {i+1}/{len(registros)} ({((i+1)/len(registros)*100):.1f}%) ---")
                    print(f"Populados: {populados} | Erros: {erros} | Valores zero: {valores_zerados}\n")
                
            except Exception as e:
                print(f"  ❌ ERRO: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        print(f"\n--- RESUMO POPULAÇÃO ---")
        print(f"Registros processados: {len(registros)}")
        print(f"Registros populados: {populados}")
        print(f"Valores zerados: {valores_zerados}")
        print(f"Erros: {erros}")
        print(f"Taxa de sucesso: {(populados / len(registros) * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro ao popular valores: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

def verificar_registros_problematicos():
    """
    Verifica registros que podem ter problemas.
    """
    try:
        print(f"\n=== VERIFICAÇÃO DE REGISTROS PROBLEMÁTICOS ===\n")
        
        # Registros órfãos (fc_id sem correspondência)
        query_orfaos = text("""
            SELECT 
                r.id,
                r.fc_id,
                r.caracteristica
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO r
            LEFT JOIN SGDP_SISTEMA_DE_FCS_GERAL g ON r.fc_id = g.id
            WHERE g.id IS NULL
        """)
        
        orfaos = db.session.execute(query_orfaos).fetchall()
        
        if orfaos:
            print(f"⚠️ REGISTROS ÓRFÃOS (fc_id sem correspondência): {len(orfaos)}")
            for i, orfao in enumerate(orfaos[:5]):
                print(f"  {i+1}. RAMIFICADO ID {orfao.id} | FC_ID: {orfao.fc_id} | {orfao.caracteristica}")
            if len(orfaos) > 5:
                print(f"  ... e mais {len(orfaos) - 5} registros")
        else:
            print("✅ Nenhum registro órfão encontrado")
        
        # Registros da GERAL sem valor_unitario
        query_geral_sem_valor = text("""
            SELECT 
                COUNT(*) as total,
                COUNT(DISTINCT r.id) as ramificados_afetados
            FROM SGDP_SISTEMA_DE_FCS_GERAL g
            INNER JOIN SGDP_SISTEMA_DE_FCS_RAMIFICADO r ON g.id = r.fc_id
            WHERE g.valor_unitario IS NULL
            AND r.valor_unitario IS NULL
        """)
        
        sem_valor = db.session.execute(query_geral_sem_valor).first()
        
        if sem_valor.total > 0:
            print(f"\n⚠️ REGISTROS GERAL SEM VALOR_UNITARIO: {sem_valor.total}")
            print(f"   Registros RAMIFICADO afetados: {sem_valor.ramificados_afetados}")
        else:
            print(f"\n✅ Todos os registros GERAL necessários têm valor_unitario")
        
        return True
        
    except Exception as e:
        print(f"Erro ao verificar registros problemáticos: {e}")
        return False

def gerar_relatorio_final():
    """
    Gera relatório final após a população.
    """
    try:
        print(f"\n=== RELATÓRIO FINAL ===\n")
        
        # Estatísticas finais da RAMIFICADO
        query_final_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(CASE WHEN valor_unitario IS NOT NULL THEN 1 END) as com_valor_unitario,
                COUNT(CASE WHEN valor_unitario IS NULL THEN 1 END) as sem_valor_unitario,
                COUNT(CASE WHEN valor_unitario = 0 THEN 1 END) as com_valor_zero,
                AVG(CASE WHEN valor_unitario IS NOT NULL AND valor_unitario > 0 THEN valor_unitario END) as valor_medio,
                MIN(CASE WHEN valor_unitario > 0 THEN valor_unitario END) as valor_min,
                MAX(valor_unitario) as valor_max
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
        """)
        
        stats = db.session.execute(query_final_stats).first()
        
        print(f"SGDP_SISTEMA_DE_FCS_RAMIFICADO (após população):")
        print(f"  - Total de registros: {stats.total_registros}")
        print(f"  - Com valor_unitario: {stats.com_valor_unitario}")
        print(f"  - Sem valor_unitario: {stats.sem_valor_unitario}")
        print(f"  - Com valor zero: {stats.com_valor_zero}")
        
        if stats.valor_medio:
            print(f"  - Valor médio (>0): {stats.valor_medio:.2f}")
            print(f"  - Valor mínimo (>0): {stats.valor_min:.2f}")
            print(f"  - Valor máximo: {stats.valor_max:.2f}")
        
        # Percentual de cobertura
        if stats.total_registros > 0:
            cobertura = (stats.com_valor_unitario / stats.total_registros) * 100
            print(f"  - Cobertura valor_unitario: {cobertura:.1f}%")
        
        # Exemplos de registros populados recentemente
        query_exemplos = text("""
            SELECT TOP 10 
                caracteristica, 
                valor_unitario,
                atualizado_em
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            WHERE valor_unitario IS NOT NULL
            ORDER BY atualizado_em DESC
        """)
        
        exemplos = db.session.execute(query_exemplos).fetchall()
        
        if exemplos:
            print(f"\nExemplos de registros com valor_unitario (mais recentes):")
            for exemplo in exemplos:
                print(f"  - {exemplo.caracteristica} | Valor: {exemplo.valor_unitario} | Atualizado: {exemplo.atualizado_em}")
        
        return True
        
    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_populacao_valores_unitarios():
    """
    Função principal para executar a população dos valores unitários.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== POPULAÇÃO DE VALORES UNITÁRIOS RESTANTES ===\n")
        print("Este script irá popular valor_unitario na tabela RAMIFICADO")
        print("baseado nos valores da tabela GERAL através da correspondência fc_id → id\n")
        
        # 1. Análise inicial
        print("ETAPA 1: Analisando estrutura atual...")
        if not analisar_estrutura_atual():
            print("Falha na análise inicial!")
            return False
        
        # 2. Busca de registros
        print(f"\nETAPA 2: Buscando registros para popular...")
        registros = buscar_registros_para_popular()
        
        if not registros:
            print("Nenhum registro encontrado para popular. Processo finalizado.")
            return True
        
        # 3. Verificação de problemas
        print(f"\nETAPA 3: Verificando registros problemáticos...")
        verificar_registros_problematicos()
        
        # 4. Confirmação
        print(f"\n--- CONFIRMAÇÃO ---")
        print(f"Registros encontrados para popular: {len(registros)}")
        print(f"Esta operação irá:")
        print(f"  1. Copiar valor_unitario da tabela GERAL para RAMIFICADO")
        print(f"  2. Atualizar apenas registros onde RAMIFICADO.valor_unitario é NULL")
        print(f"  3. Usar correspondência fc_id → id entre as tabelas")
        
        resposta = input(f"\nDeseja prosseguir com a população? (s/n): ").strip().lower()
        
        if resposta != 's':
            print("Operação cancelada pelo usuário.")
            return False
        
        # 5. População
        print(f"\nETAPA 4: Populando valores unitários...")
        if not popular_valores_unitarios(registros):
            print("Falha na população!")
            return False
        
        # 6. Relatório final
        print(f"\nETAPA 5: Gerando relatório final...")
        gerar_relatorio_final()
        
        print(f"\n=== POPULAÇÃO CONCLUÍDA COM SUCESSO ===")
        return True

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    try:
        executar_populacao_valores_unitarios()
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
        import traceback
        traceback.print_exc()