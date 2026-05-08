# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para limpar detalhes de ocorrências baseado em critérios de data específicos."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
from datetime import datetime, date
from sqlalchemy import text

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Configurações
# =================================================================================================================================================================

# Data de corte: 01/07/2025
DATA_CORTE = date(2025, 7, 1)

# =================================================================================================================================================================
# Funções de Limpeza
# =================================================================================================================================================================

def buscar_ocorrencias_para_limpeza():
    """
    Busca ocorrências que devem ter os detalhes limpos baseado nos critérios de data.
    """
    try:
        print("=== BUSCANDO OCORRÊNCIAS PARA LIMPEZA ===")
        
        # Query para buscar ocorrências que atendem aos critérios
        # query_limpeza = text("""
        #     SELECT 
        #         id,
        #         identificador,
        #         vinculo_id,
        #         tipo_de_ocorrencia,
        #         data_de_inicio,
        #         data_de_termino,
        #         data_de_invalidacao,
        #         detalhes,
        #         CASE 
        #             WHEN data_de_inicio < :data_corte THEN 'data_inicio_antiga'
        #             WHEN data_de_invalidacao < :data_corte THEN 'data_invalidacao_antiga'
        #             WHEN data_de_inicio IS NOT NULL 
        #                  AND data_de_termino IS NULL 
        #                  AND data_de_invalidacao IS NULL THEN 'ativa_sem_termino'
        #             ELSE 'outros'
        #         END as motivo_limpeza
        #     FROM SGDP_OCORRENCIAS 
        #     WHERE detalhes IS NOT NULL 
        #     AND detalhes != ''
        #     AND detalhes != 'null'
        #     AND (
        #         -- Critério 1: data_de_inicio < 01/07/2025
        #         data_de_inicio < :data_corte
        #         OR 
        #         -- Critério 2: data_de_invalidacao < 01/07/2025
        #         data_de_invalidacao < :data_corte
        #         OR 
        #         -- Critério 3: tem data_de_inicio, mas não tem data_de_termino nem data_de_invalidacao (ocorrências ativas)
        #         (data_de_inicio IS NOT NULL 
        #          AND data_de_termino IS NULL 
        #          AND data_de_invalidacao IS NULL)
        #     )
        #     ORDER BY data_de_inicio DESC, identificador
        # """)
        
        # query_limpeza = text("""
        #     SELECT 
        #         id,
        #         identificador,
        #         vinculo_id,
        #         tipo_de_ocorrencia,
        #         data_de_inicio,
        #         data_de_termino,
        #         data_de_invalidacao,
        #         detalhes
        #     FROM SGDP_OCORRENCIAS 
        #     WHERE tipo_de_ocorrencia = 'Gratificação de Dedicação Plena e Integral - GDPI - Lei 21.316/2022'
        #     AND (
        #         vinculo_id = '48263'
        #         OR vinculo_id = '53313'
        #         OR vinculo_id = '37827'
        #         OR vinculo_id = '48197'
        #         OR vinculo_id = '48307'
        #         OR vinculo_id = '43087'
        #         OR vinculo_id = '58861'
        #         OR vinculo_id = '53334'
        #         OR vinculo_id = '48376'
        #         OR vinculo_id = '43133'
        #         OR vinculo_id = '59089'
        #         OR vinculo_id = '53863'
        #         OR vinculo_id = '59275'
        #         OR vinculo_id = '59224'
        #         OR vinculo_id = '59297'
        #         OR vinculo_id = '54048'
        #         OR vinculo_id = '38388'
        #         OR vinculo_id = '43765'
        #         OR vinculo_id = '43767'
        #         OR vinculo_id = '59455'
        #         OR vinculo_id = '59395'
        #         OR vinculo_id = '38784'
        #         OR vinculo_id = '59764'
        #         OR vinculo_id = '49202'
        #         OR vinculo_id = '59634'
        #         OR vinculo_id = '38724'
        #         OR vinculo_id = '39070'
        #         OR vinculo_id = '39029'
        #         OR vinculo_id = '60053'
        #         OR vinculo_id = '44410'
        #         OR vinculo_id = '60099'
        #         OR vinculo_id = '39184'
        #         OR vinculo_id = '49748'
        #         OR vinculo_id = '60387'
        #         OR vinculo_id = '60388'
        #         OR vinculo_id = '44818'
        #         OR vinculo_id = '49955'
        #         OR vinculo_id = '44921'
        #         OR vinculo_id = '60749'
        #         OR vinculo_id = '39807'
        #         OR vinculo_id = '50295'
        #         OR vinculo_id = '60968'
        #         OR vinculo_id = '60934'
        #         OR vinculo_id = '50465'
        #         OR vinculo_id = '60901'
        #         OR vinculo_id = '36749'
        #         OR vinculo_id = '45973'
        #         OR vinculo_id = '61953'
        #         OR vinculo_id = '45590'
        #         OR vinculo_id = '41829'
        #         OR vinculo_id = '46273'
        #         OR vinculo_id = '42031'
        #         OR vinculo_id = '41706'
        #         OR vinculo_id = '37221'
        #         OR vinculo_id = '47147'
        #         OR vinculo_id = '37474'
        #         OR vinculo_id = '36742'
        #         OR vinculo_id = '47320'
        #         OR vinculo_id = '41185'
        #         OR vinculo_id = '62092'
        #         OR vinculo_id = '45444'
        #         OR vinculo_id = '37013'
        #         OR vinculo_id = '46462'
        #         OR vinculo_id = '45930'
        #         OR vinculo_id = '52911'
        #         OR vinculo_id = '45689'
        #         OR vinculo_id = '62301'
        #         OR vinculo_id = '36465'
        #         OR vinculo_id = '40626'
        #         OR vinculo_id = '46023'
        #         OR vinculo_id = '62843'
        #         OR vinculo_id = '41960'
        #         OR vinculo_id = '50743'
        #         OR vinculo_id = '37458'
        #         OR vinculo_id = '40019'
        #         OR vinculo_id = '40734'
        #         OR vinculo_id = '46167'
        #         OR vinculo_id = '52133'
        #         OR vinculo_id = '47564'
        #         OR vinculo_id = '42106'
        #         OR vinculo_id = '58778'
        #         OR vinculo_id = '63934'
        #         OR vinculo_id = '63712'
        #         OR vinculo_id = '61490'
        #         OR vinculo_id = '66332'
        #         OR vinculo_id = '37987'
        #         OR vinculo_id = '75069'
        #         OR vinculo_id = '59258'
        #         OR vinculo_id = '87911'
        #         OR vinculo_id = '77513'
        #     )
        #     AND detalhes IS NOT NULL
        # """)

        query_limpeza = text("""
            SELECT 
                id,
                identificador,
                vinculo_id,
                tipo_de_ocorrencia,
                data_de_inicio,
                data_de_termino,
                data_de_invalidacao,
                detalhes
            FROM SGDP_OCORRENCIAS 
            WHERE tipo_de_ocorrencia = 'Gratificação de Dedicação Plena e Integral - GDPI - Lei 21.316/2022'
            AND vinculo_id = '51271'
            AND identificador = '28595359'
            AND detalhes IS NOT NULL
        """)

        print(f"Executando busca com data de corte: {DATA_CORTE.strftime('%d/%m/%Y')}")
        
        # resultados = db.session.execute(query_limpeza, {"data_corte": DATA_CORTE}).fetchall()
        resultados = db.session.execute(query_limpeza).fetchall()
        print(f"Encontradas {len(resultados)} ocorrências para análise")
        
        # Agrupa por motivo de limpeza
        motivos_contagem = {}
        ocorrencias_dados = []
        
        for resultado in resultados:
            # motivo = resultado.motivo_limpeza
            # motivos_contagem[motivo] = motivos_contagem.get(motivo, 0) + 1
            
            ocorrencias_dados.append({
                'id': resultado.id,
                'identificador': resultado.identificador,
                'vinculo_id': resultado.vinculo_id,
                'tipo_de_ocorrencia': resultado.tipo_de_ocorrencia,
                'data_de_inicio': resultado.data_de_inicio,
                'data_de_termino': resultado.data_de_termino,
                'data_de_invalidacao': resultado.data_de_invalidacao,
                'detalhes': resultado.detalhes
                # 'motivo_limpeza': motivo
            })
        
        print(f"\nDistribuição por motivo de limpeza:")
        for motivo, count in motivos_contagem.items():
            print(f"  - {motivo}: {count} ocorrências")
        
        return ocorrencias_dados
        
    except Exception as e:
        print(f"Erro ao buscar ocorrências para limpeza: {e}")
        import traceback
        traceback.print_exc()
        return []

def analisar_ocorrencias_antes_limpeza(ocorrencias_dados):
    """
    Analisa as ocorrências antes da limpeza para relatório.
    """
    try:
        print(f"\n=== ANÁLISE PRE-LIMPEZA ===")
        
        if not ocorrencias_dados:
            print("Nenhuma ocorrência para analisar")
            return {}
        
        total = len(ocorrencias_dados)
        
        # Análise por tipo de ocorrência
        tipos_ocorrencia = {}
        for ocorrencia in ocorrencias_dados:
            tipo = ocorrencia['tipo_de_ocorrencia']
            tipos_ocorrencia[tipo] = tipos_ocorrencia.get(tipo, 0) + 1
        
        # Análise por motivo de limpeza
        # motivos = {}
        # for ocorrencia in ocorrencias_dados:
        #     motivo = ocorrencia['motivo_limpeza']
        #     motivos[motivo] = motivos.get(motivo, 0) + 1
        
        # Análise temporal
        com_data_inicio = sum(1 for o in ocorrencias_dados if o['data_de_inicio'])
        com_data_termino = sum(1 for o in ocorrencias_dados if o['data_de_termino'])
        com_data_invalidacao = sum(1 for o in ocorrencias_dados if o['data_de_invalidacao'])
        
        estatisticas = {
            'total_ocorrencias': total,
            'tipos_ocorrencia': tipos_ocorrencia,
            # 'motivos_limpeza': motivos,
            'com_data_inicio': com_data_inicio,
            'com_data_termino': com_data_termino,
            'com_data_invalidacao': com_data_invalidacao
        }
        
        print(f"Total de ocorrências: {total}")
        print(f"Com data de início: {com_data_inicio}")
        print(f"Com data de término: {com_data_termino}")
        print(f"Com data de invalidação: {com_data_invalidacao}")
        
        print(f"\nTipos de ocorrência mais comuns:")
        tipos_ordenados = sorted(tipos_ocorrencia.items(), key=lambda x: x[1], reverse=True)
        for i, (tipo, count) in enumerate(tipos_ordenados[:10]):
            print(f"  {i+1:2d}. {tipo}: {count}")
        
        return estatisticas
        
    except Exception as e:
        print(f"Erro na análise pré-limpeza: {e}")
        return {}

def executar_limpeza_detalhes(ocorrencias_dados, confirmar=True):
    """
    Executa a limpeza dos detalhes das ocorrências.
    """
    try:
        print(f"\n=== EXECUTANDO LIMPEZA ===")
        
        if not ocorrencias_dados:
            print("Nenhuma ocorrência para limpar")
            return False
        
        total_para_limpar = len(ocorrencias_dados)
        print(f"Total de ocorrências para limpar: {total_para_limpar}")
        
        if confirmar:
            resposta = input(f"\nConfirma a limpeza de {total_para_limpar} ocorrências? (s/N): ")
            if resposta.lower() not in ['s', 'sim', 'y', 'yes']:
                print("Limpeza cancelada pelo usuário")
                return False
        
        # Executa a limpeza em lotes
        lote_size = 100
        total_limpos = 0
        total_erros = 0
        
        for i in range(0, len(ocorrencias_dados), lote_size):
            lote = ocorrencias_dados[i:i + lote_size]
            
            try:
                # Monta lista de IDs para o lote
                ids_lote = [str(ocorrencia['id']) for ocorrencia in lote]
                ids_str = ','.join(ids_lote)
                
                # Query de update para limpar detalhes
                query_update = text(f"""
                    UPDATE SGDP_OCORRENCIAS 
                    SET detalhes = NULL
                    WHERE id IN ({ids_str})
                """)
                
                resultado = db.session.execute(query_update)
                db.session.commit()
                
                linhas_afetadas = resultado.rowcount
                total_limpos += linhas_afetadas
                
                print(f"Lote {i//lote_size + 1}: {linhas_afetadas} ocorrências limpas")
                
            except Exception as e:
                print(f"Erro no lote {i//lote_size + 1}: {e}")
                total_erros += len(lote)
                db.session.rollback()
                continue
        
        print(f"\n=== RESULTADO DA LIMPEZA ===")
        print(f"Total processado: {total_para_limpar}")
        print(f"Total limpo com sucesso: {total_limpos}")
        print(f"Total com erro: {total_erros}")
        
        if total_limpos > 0:
            taxa_sucesso = (total_limpos / total_para_limpar) * 100
            print(f"Taxa de sucesso: {taxa_sucesso:.1f}%")
        
        return total_limpos > 0
        
    except Exception as e:
        print(f"Erro durante a limpeza: {e}")
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return False

def gerar_relatorio_limpeza(estatisticas_pre, total_limpos):
    """
    Gera relatório da limpeza executada.
    """
    try:
        print(f"\n=== RELATÓRIO DE LIMPEZA ===")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        nome_arquivo = f"relatorio_limpeza_detalhes_{timestamp}.txt"
        
        with open(nome_arquivo, 'w', encoding='utf-8') as f:
            f.write("RELATÓRIO DE LIMPEZA DE DETALHES\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
            f.write(f"Data de corte utilizada: {DATA_CORTE.strftime('%d/%m/%Y')}\n\n")
            
            f.write("CRITÉRIOS DE LIMPEZA:\n")
            f.write("1. data_de_inicio < 01/07/2025\n")
            f.write("2. data_de_invalidacao < 01/07/2025\n")
            f.write("3. Ocorrências ativas (tem data_de_inicio, mas não tem data_de_termino nem data_de_invalidacao)\n\n")
            
            f.write("ESTATÍSTICAS PRÉ-LIMPEZA:\n")
            f.write(f"Total de ocorrências encontradas: {estatisticas_pre.get('total_ocorrencias', 0)}\n")
            f.write(f"Com data de início: {estatisticas_pre.get('com_data_inicio', 0)}\n")
            f.write(f"Com data de término: {estatisticas_pre.get('com_data_termino', 0)}\n")
            f.write(f"Com data de invalidação: {estatisticas_pre.get('com_data_invalidacao', 0)}\n\n")
            
            if 'motivos_limpeza' in estatisticas_pre:
                f.write("DISTRIBUIÇÃO POR MOTIVO:\n")
                for motivo, count in estatisticas_pre['motivos_limpeza'].items():
                    f.write(f"  - {motivo}: {count}\n")
                f.write("\n")
            
            if 'tipos_ocorrencia' in estatisticas_pre:
                f.write("TIPOS DE OCORRÊNCIA MAIS COMUNS:\n")
                tipos_ordenados = sorted(estatisticas_pre['tipos_ocorrencia'].items(), 
                                       key=lambda x: x[1], reverse=True)
                for i, (tipo, count) in enumerate(tipos_ordenados[:20]):
                    f.write(f"  {i+1:2d}. {tipo}: {count}\n")
                f.write("\n")
            
            f.write("RESULTADO DA LIMPEZA:\n")
            f.write(f"Total de ocorrências limpas: {total_limpos}\n")
            
            if estatisticas_pre.get('total_ocorrencias', 0) > 0:
                taxa = (total_limpos / estatisticas_pre['total_ocorrencias']) * 100
                f.write(f"Taxa de sucesso: {taxa:.1f}%\n")
        
        print(f"Relatório salvo em: {nome_arquivo}")
        return nome_arquivo
        
    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")
        return None

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_limpeza_completa(confirmar_limpeza=True):
    """
    Executa todo o processo de limpeza de detalhes.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO DE LIMPEZA DE DETALHES ===\n")
        print(f"Data de corte: {DATA_CORTE.strftime('%d/%m/%Y')}")
        
        # 1. Busca ocorrências para limpeza
        print("\n1. Buscando ocorrências para limpeza...")
        ocorrencias_dados = buscar_ocorrencias_para_limpeza()
        
        if not ocorrencias_dados:
            print("Nenhuma ocorrência encontrada para limpeza!")
            return False
        
        # 2. Analisa dados antes da limpeza
        print("\n2. Analisando dados antes da limpeza...")
        estatisticas_pre = analisar_ocorrencias_antes_limpeza(ocorrencias_dados)
        
        # 3. Executa a limpeza
        print("\n3. Executando limpeza...")
        sucesso = executar_limpeza_detalhes(ocorrencias_dados, confirmar_limpeza)
        
        if not sucesso:
            print("Falha na limpeza!")
            return False
        
        # 4. Gera relatório
        # print("\n4. Gerando relatório...")
        # total_limpos = len(ocorrencias_dados)  # Assumindo sucesso total
        # gerar_relatorio_limpeza(estatisticas_pre, total_limpos)
        
        print("\n=== PROCESSO CONCLUÍDO COM SUCESSO ===")
        return True

def executar_limpeza_dry_run():
    """
    Executa apenas a análise sem fazer a limpeza (dry run).
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== DRY RUN - ANÁLISE SEM LIMPEZA ===\n")
        
        # Busca e analisa sem limpar
        ocorrencias_dados = buscar_ocorrencias_para_limpeza()
        if ocorrencias_dados:
            analisar_ocorrencias_antes_limpeza(ocorrencias_dados)
            print(f"\nSERIAM LIMPAS: {len(ocorrencias_dados)} ocorrências")
        
        return True

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    # Para executar apenas análise (dry run)
    # executar_limpeza_dry_run()
    
    # Para executar limpeza completa
    executar_limpeza_completa(confirmar_limpeza=True)