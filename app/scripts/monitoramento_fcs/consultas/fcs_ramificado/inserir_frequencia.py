# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular a coluna frequencia na tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO
   baseado no conteúdo da coluna caracteristica."""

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

def analisar_tabela_ramificado():
    """
    Analisa a estrutura e dados da tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO.
    """
    try:
        print(f"\n=== ANÁLISE DA TABELA SGDP_SISTEMA_DE_FCS_RAMIFICADO ===")
        
        # Estrutura da tabela
        query_colunas = text("""
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = 'SGDP_SISTEMA_DE_FCS_RAMIFICADO'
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
                COUNT(caracteristica) as com_caracteristica,
                COUNT(frequencia) as com_frequencia,
                COUNT(*) - COUNT(frequencia) as sem_frequencia
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
        """)
        
        stats = db.session.execute(query_stats).first()
        
        print(f"\nEstatísticas:")
        print(f"  - Total de registros: {stats.total_registros}")
        print(f"  - Com característica: {stats.com_caracteristica}")
        print(f"  - Com frequência: {stats.com_frequencia}")
        print(f"  - Sem frequência: {stats.sem_frequencia}")
        
        # Análise das características
        query_caracteristicas = text("""
            SELECT 
                CASE 
                    WHEN caracteristica LIKE '%var1%' THEN 'VAR1'
                    WHEN caracteristica LIKE '%var2%' THEN 'VAR2'
                    WHEN caracteristica LIKE '%var3%' THEN 'VAR3'
                    WHEN caracteristica LIKE '%FIXO%' THEN 'FIXO'
                    ELSE 'OUTROS'
                END as tipo_caracteristica,
                COUNT(*) as quantidade
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            WHERE caracteristica IS NOT NULL
            GROUP BY 
                CASE 
                    WHEN caracteristica LIKE '%var1%' THEN 'VAR1'
                    WHEN caracteristica LIKE '%var2%' THEN 'VAR2'
                    WHEN caracteristica LIKE '%var3%' THEN 'VAR3'
                    WHEN caracteristica LIKE '%FIXO%' THEN 'FIXO'
                    ELSE 'OUTROS'
                END
            ORDER BY quantidade DESC
        """)
        
        caracteristicas = db.session.execute(query_caracteristicas).fetchall()
        
        print(f"\nDistribuição por tipo de característica:")
        for carac in caracteristicas:
            print(f"  - {carac.tipo_caracteristica}: {carac.quantidade} registros")
        
        # Exemplos de cada tipo
        print(f"\nExemplos de características:")
        
        tipos_exemplo = ['%var1%', '%var2%', '%var3%', '%FIXO%']
        nomes_tipos = ['VAR1', 'VAR2', 'VAR3', 'FIXO']
        
        for tipo, nome in zip(tipos_exemplo, nomes_tipos):
            query_exemplo = text(f"""
                SELECT TOP 3 id, caracteristica, frequencia
                FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
                WHERE caracteristica LIKE :tipo
                ORDER BY id
            """)
            
            exemplos = db.session.execute(query_exemplo, {'tipo': tipo}).fetchall()
            
            if exemplos:
                print(f"\n  {nome}:")
                for exemplo in exemplos:
                    freq_atual = exemplo.frequencia if exemplo.frequencia else 'NULL'
                    print(f"    ID: {exemplo.id} | Freq: {freq_atual} | Característica: {exemplo.caracteristica[:80]}...")
        
        return True
        
    except Exception as e:
        print(f"Erro ao analisar tabela: {e}")
        import traceback
        traceback.print_exc()
        return False

def identificar_registros_para_atualizacao():
    """
    Identifica os registros que precisam ser atualizados baseado nas regras.
    """
    try:
        print(f"\n=== IDENTIFICANDO REGISTROS PARA ATUALIZAÇÃO ===")
        
        # Query para identificar registros que serão atualizados
        query_identificacao = text("""
            SELECT 
                id,
                caracteristica,
                frequencia,
                CASE 
                    WHEN caracteristica LIKE '%var1%' THEN '>= 80 <= 85'
                    WHEN caracteristica LIKE '%var2%' THEN '>= 85 <= 90'
                    WHEN caracteristica LIKE '%var3%' THEN '>= 90'
                    WHEN caracteristica LIKE '%FIXO%' THEN '>= 80%'
                    ELSE NULL
                END as nova_frequencia,
                CASE 
                    WHEN caracteristica LIKE '%var1%' THEN 'VAR1'
                    WHEN caracteristica LIKE '%var2%' THEN 'VAR2'
                    WHEN caracteristica LIKE '%var3%' THEN 'VAR3'
                    WHEN caracteristica LIKE '%FIXO%' THEN 'FIXO'
                    ELSE 'OUTROS'
                END as tipo
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            WHERE caracteristica IS NOT NULL
              AND (
                    caracteristica LIKE '%var1%' OR
                    caracteristica LIKE '%var2%' OR
                    caracteristica LIKE '%var3%' OR
                    caracteristica LIKE '%FIXO%'
                )
            ORDER BY tipo, id
        """)
        
        registros = db.session.execute(query_identificacao).fetchall()
        
        print(f"Registros identificados para atualização: {len(registros)}")
        
        # Agrupa por tipo
        por_tipo = {}
        for registro in registros:
            tipo = registro.tipo
            if tipo not in por_tipo:
                por_tipo[tipo] = []
            por_tipo[tipo].append(registro)
        
        print(f"\nDistribuição por tipo:")
        for tipo, lista in por_tipo.items():
            print(f"  - {tipo}: {len(lista)} registros")
            
            # Mostra alguns exemplos
            print(f"    Exemplos (primeiros 3):")
            for i, reg in enumerate(lista[:3]):
                freq_atual = reg.frequencia if reg.frequencia else 'NULL'
                print(f"      {i+1}. ID: {reg.id}")
                print(f"         Freq atual: {freq_atual}")
                print(f"         Nova freq: {reg.nova_frequencia}")
                print(f"         Característica: {reg.caracteristica[:60]}...")
        
        return registros
        
    except Exception as e:
        print(f"Erro ao identificar registros: {e}")
        import traceback
        traceback.print_exc()
        return []

# =================================================================================================================================================================
# Função de Atualização
# =================================================================================================================================================================

def atualizar_frequencia_ramificado(registros):
    """
    Atualiza a coluna frequencia na tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO.
    """
    try:
        print(f"\n=== ATUALIZANDO FREQUÊNCIA ===")
        
        if not registros:
            print("Nenhum registro para atualizar!")
            return False
        
        total_atualizacoes = len(registros)
        atualizados = 0
        erros = 0
        pulos = 0
        
        print(f"Atualizando {total_atualizacoes} registros...")
        print("="*80)
        
        for i, registro in enumerate(registros):
            try:
                print(f"\n[{i+1:4d}/{total_atualizacoes}] Processando:")
                print(f"  ID: {registro.id}")
                print(f"  Tipo: {registro.tipo}")
                print(f"  Frequência atual: {registro.frequencia if registro.frequencia else 'NULL'}")
                print(f"  Nova frequência: {registro.nova_frequencia}")
                print(f"  Característica: {registro.caracteristica[:60]}...")
                
                # Verifica se já tem frequência preenchida
                if registro.frequencia is not None and registro.frequencia.strip():
                    print(f"  RESULTADO: PULADO (já tem frequência)")
                    pulos += 1
                    continue
                
                # Query de atualização
                query_update = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_RAMIFICADO 
                    SET frequencia = :frequencia,
                        atualizado_em = :atualizado_em
                    WHERE id = :id
                """)
                
                resultado = db.session.execute(query_update, {
                    'frequencia': registro.nova_frequencia,
                    'atualizado_em': datetime.now(),
                    'id': registro.id
                })
                
                if resultado.rowcount > 0:
                    atualizados += 1
                    print(f"  RESULTADO: ATUALIZADO")
                else:
                    erros += 1
                    print(f"  RESULTADO: ERRO - Nenhuma linha afetada")
                
                # Commit a cada 100 registros
                if (i + 1) % 100 == 0:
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
        print(f"Registros pulados (já preenchidos): {pulos}")
        print(f"Erros encontrados: {erros}")
        print(f"Taxa de sucesso: {((atualizados + pulos) / total_atualizacoes * 100):.1f}%")
        
        # Verifica resultado final por tipo
        query_final_stats = text("""
            SELECT 
                CASE 
                    WHEN caracteristica LIKE '%var1%' THEN 'VAR1'
                    WHEN caracteristica LIKE '%var2%' THEN 'VAR2'
                    WHEN caracteristica LIKE '%var3%' THEN 'VAR3'
                    WHEN caracteristica LIKE '%FIXO%' THEN 'FIXO'
                    ELSE 'OUTROS'
                END as tipo,
                COUNT(*) as total,
                COUNT(frequencia) as com_frequencia
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            WHERE caracteristica IS NOT NULL
              AND (
                    caracteristica LIKE '%var1%' OR
                    caracteristica LIKE '%var2%' OR
                    caracteristica LIKE '%var3%' OR
                    caracteristica LIKE '%FIXO%'
                )
            GROUP BY 
                CASE 
                    WHEN caracteristica LIKE '%var1%' THEN 'VAR1'
                    WHEN caracteristica LIKE '%var2%' THEN 'VAR2'
                    WHEN caracteristica LIKE '%var3%' THEN 'VAR3'
                    WHEN caracteristica LIKE '%FIXO%' THEN 'FIXO'
                    ELSE 'OUTROS'
                END
            ORDER BY tipo
        """)
        
        stats_finais = db.session.execute(query_final_stats).fetchall()
        
        print(f"\nEstatísticas finais por tipo:")
        for stat in stats_finais:
            percentual = (stat.com_frequencia / stat.total * 100) if stat.total > 0 else 0
            print(f"  - {stat.tipo}: {stat.com_frequencia}/{stat.total} ({percentual:.1f}%) com frequência")
        
        return True
        
    except Exception as e:
        print(f"Erro geral na atualização: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

# =================================================================================================================================================================
# Função de Validação
# =================================================================================================================================================================

def validar_atualizacao():
    """
    Valida se as atualizações foram aplicadas corretamente.
    """
    try:
        print(f"\n=== VALIDAÇÃO DA ATUALIZAÇÃO ===")
        
        # Verifica se as regras foram aplicadas corretamente
        query_validacao = text("""
            SELECT 
                CASE 
                    WHEN caracteristica LIKE '%var1%' THEN 'VAR1'
                    WHEN caracteristica LIKE '%var2%' THEN 'VAR2'
                    WHEN caracteristica LIKE '%var3%' THEN 'VAR3'
                    WHEN caracteristica LIKE '%FIXO%' THEN 'FIXO'
                    ELSE 'OUTROS'
                END as tipo,
                frequencia,
                COUNT(*) as quantidade
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            WHERE caracteristica IS NOT NULL
              AND frequencia IS NOT NULL
              AND (
                    caracteristica LIKE '%var1%' OR
                    caracteristica LIKE '%var2%' OR
                    caracteristica LIKE '%var3%' OR
                    caracteristica LIKE '%FIXO%'
                )
            GROUP BY 
                CASE 
                    WHEN caracteristica LIKE '%var1%' THEN 'VAR1'
                    WHEN caracteristica LIKE '%var2%' THEN 'VAR2'
                    WHEN caracteristica LIKE '%var3%' THEN 'VAR3'
                    WHEN caracteristica LIKE '%FIXO%' THEN 'FIXO'
                    ELSE 'OUTROS'
                END,
                frequencia
            ORDER BY tipo, frequencia
        """)
        
        validacao = db.session.execute(query_validacao).fetchall()
        
        print(f"Validação das regras aplicadas:")
        
        regras_esperadas = {
            'VAR1': '>= 80 <= 85',
            'VAR2': '>= 85 <= 90',
            'VAR3': '>= 90',
            'FIXO': '>= 80'
        }
        
        for tipo, regra_esperada in regras_esperadas.items():
            print(f"\n  {tipo} (esperado: {regra_esperada}):")
            
            registros_tipo = [v for v in validacao if v.tipo == tipo]
            
            if registros_tipo:
                for reg in registros_tipo:
                    status = "✅" if reg.frequencia == regra_esperada else "❌"
                    print(f"    {status} {reg.frequencia}: {reg.quantidade} registros")
            else:
                print(f"    ⚠️  Nenhum registro encontrado")
        
        return True
        
    except Exception as e:
        print(f"Erro na validação: {e}")
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_processo_completo():
    """
    Executa o processo completo de atualização da frequência.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO DE ATUALIZAÇÃO FREQUÊNCIA ===\n")
        print("Regras de atualização:")
        print("  - VAR1: '>= 80 <= 85'")
        print("  - VAR2: '>= 85 <= 90'")
        print("  - VAR3: '>= 90'")
        print("  - FIXO: '>= 80%'")
        print("  - Outros: NULL (não atualiza)")
        
        # 1. Analisa tabela atual
        print("\nETAPA 1: Analisando tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO...")
        if not analisar_tabela_ramificado():
            print("Falha na análise da tabela!")
            return False
        
        # 2. Identifica registros para atualização
        print("\nETAPA 2: Identificando registros para atualização...")
        registros = identificar_registros_para_atualizacao()
        
        if not registros:
            print("Nenhum registro encontrado para atualização!")
            return False
        
        # 3. Confirma atualização
        print(f"\n--- CONFIRMAÇÃO ---")
        print(f"Registros prontos para atualização: {len(registros)}")
        
        # Mostra resumo por tipo
        tipos_count = {}
        for reg in registros:
            tipos_count[reg.tipo] = tipos_count.get(reg.tipo, 0) + 1
        
        print(f"\nResumo por tipo:")
        for tipo, count in tipos_count.items():
            print(f"  - {tipo}: {count} registros")
        
        resposta = input(f"\nDeseja atualizar {len(registros)} registros na tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO? (s/n): ").strip().lower()
        
        if resposta == 's':
            print("\nETAPA 3: Atualizando registros...")
            sucesso = atualizar_frequencia_ramificado(registros)
            
            if sucesso:
                print("\nETAPA 4: Validando atualização...")
                validar_atualizacao()
                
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
    print("=== SCRIPT DE ATUALIZAÇÃO FREQUÊNCIA RAMIFICADO ===\n")
    
    try:
        executar_processo_completo()
            
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
        import traceback
        traceback.print_exc()