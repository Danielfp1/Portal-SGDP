# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script MENSAL para atualizar a tabela SGDP_SISTEMA_DE_FCS_SERVIDORES
   com dados do mês atual, incluindo ocorrências ativas E finalizadas no mês atual.
   VERSÃO COMPLETA: Coleta dados com data_de_termino NULL e com término no mês atual."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import pandas as pd
from datetime import datetime, date
from sqlalchemy import text

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Funções de Identificação do Mês Atual
# =================================================================================================================================================================

def obter_referencia_mes_atual():
    """
    Obtém a referencia_id do mês atual baseado na tabela SGDP_REFERENCIAS.
    """
    try:
        print(f"\n=== IDENTIFICANDO REFERÊNCIA DO MÊS ATUAL ===")
        
        # Obtém mês e ano atuais
        data_atual = datetime.now()
        mes_atual = data_atual.month
        ano_atual = data_atual.year
        
        print(f"Data atual: {data_atual.strftime('%d/%m/%Y')}")
        print(f"Mês atual: {mes_atual}")
        print(f"Ano atual: {ano_atual}")
        
        # Busca a referência na tabela SGDP_REFERENCIAS
        query_referencia = text("""
            SELECT 
                id as referencia_id,
                mes,
                ano
            FROM SGDP_REFERENCIAS
            WHERE mes = :mes_atual
            AND ano = :ano_atual
        """)
        
        resultado = db.session.execute(query_referencia, {
            'mes_atual': mes_atual,
            'ano_atual': ano_atual
        }).first()
        
        if resultado:
            referencia_id = resultado.referencia_id
            print(f"Referência encontrada: ID {referencia_id} (mês {resultado.mes}/{resultado.ano})")
            return referencia_id, mes_atual, ano_atual
        else:
            print(f"Nenhuma referência encontrada para {mes_atual}/{ano_atual}")
            
            # Mostra referências disponíveis
            query_disponiveis = text("""
                SELECT TOP 10
                    id as referencia_id,
                    mes,
                    ano
                FROM SGDP_REFERENCIAS
                ORDER BY ano DESC, mes DESC
            """)
            
            disponiveis = db.session.execute(query_disponiveis).fetchall()
            
            print(f"\nReferências disponíveis (últimas 10):")
            for ref in disponiveis:
                print(f"  ID {ref.referencia_id}: {ref.mes}/{ref.ano}")
            
            return None, mes_atual, ano_atual
        
    except Exception as e:
        print(f"Erro ao obter referência do mês atual: {e}")
        import traceback
        traceback.print_exc()
        return None, None, None

def calcular_periodo_mes_atual(mes_atual, ano_atual):
    """
    Calcula o período do mês atual (primeiro e último dia).
    """
    try:
        from calendar import monthrange
        
        # Primeiro dia do mês
        primeiro_dia = date(ano_atual, mes_atual, 1)
        
        # Último dia do mês
        ultimo_dia_numero = monthrange(ano_atual, mes_atual)[1]
        ultimo_dia = date(ano_atual, mes_atual, ultimo_dia_numero)
        
        print(f"Período do mês atual: {primeiro_dia} a {ultimo_dia}")
        
        return primeiro_dia, ultimo_dia
        
    except Exception as e:
        print(f"Erro ao calcular período do mês: {e}")
        return None, None

def verificar_registros_existentes_mes_atual(referencia_id):
    """
    Verifica quantos registros já existem para o mês atual.
    """
    try:
        print(f"\n=== VERIFICANDO REGISTROS EXISTENTES (REF {referencia_id}) ===")
        
        query_existentes = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(DISTINCT sfs.vinculo_id) as vinculos_unicos
            FROM SGDP_SISTEMA_DE_FCS_SERVIDORES sfs
            INNER JOIN SGDP_RUBRICAS_VINCULOS rv ON sfs.rubrica_id = rv.id
            WHERE rv.referencia_id = :referencia_id
        """)
        
        resultado = db.session.execute(query_existentes, {
            'referencia_id': referencia_id
        }).first()
        
        print(f"Registros existentes para referência {referencia_id}:")
        print(f"  - Total de registros: {resultado.total_registros}")
        print(f"  - Vínculos únicos: {resultado.vinculos_unicos}")
        
        return resultado.total_registros, resultado.vinculos_unicos
        
    except Exception as e:
        print(f"Erro ao verificar registros existentes: {e}")
        return 0, 0

# =================================================================================================================================================================
# Funções de Análise Adaptadas para Mês Atual
# =================================================================================================================================================================

def analisar_ocorrencias_mes_atual(primeiro_dia, ultimo_dia):
    """
    Analisa ocorrências para o mês atual: ativas (NULL) + finalizadas no mês atual.
    """
    try:
        print(f"\n=== ANÁLISE: OCORRÊNCIAS PARA MÊS ATUAL ===")
        
        # Query para analisar ocorrências do mês atual
        query_ocorrencias = text("""
            SELECT 
                COUNT(*) as total_ocorrencias,
                COUNT(DISTINCT vinculo_id) as vinculos_unicos,
                COUNT(DISTINCT rubrica) as rubricas_unicas,
                MIN(data_de_inicio) as data_de_inicio_min,
                MAX(data_de_inicio) as data_de_inicio_max,
                COUNT(CASE WHEN data_de_termino IS NULL THEN 1 END) as ativas_sem_termino,
                COUNT(CASE WHEN data_de_termino BETWEEN :primeiro_dia AND :ultimo_dia THEN 1 END) as finalizadas_no_mes
            FROM SGDP_OCORRENCIAS
            WHERE grupo_de_ocorrencia = 'Pagamentos e Deduções Especiais'
            AND (
                o.tipo_de_ocorrencia LIKE 'Função Comissionada %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação Educacional %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação do Centro %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação de Tutor %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação de Supervisor %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação de Inspetor %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação de Assessor %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação Administrativa %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação de Dedicação Plena e Integral - GDPI%'
                tipo_de_ocorrencia LIKE 'Gratificação do Sistema Estruturador das Redes de Gestão%'
            )
            AND (
                data_de_termino IS NULL
                OR (
                    data_de_termino > :primeiro_dia
                )
            )
            AND data_de_inicio <= :ultimo_dia
            AND data_de_invalidacao IS NULL
            AND detalhes IS NOT NULL
        """)

        stats = db.session.execute(query_ocorrencias, {
            'primeiro_dia': primeiro_dia,
            'ultimo_dia': ultimo_dia
        }).first()
        
        print(f"Estatísticas das ocorrências do mês atual:")
        print(f"  - Total de ocorrências: {stats.total_ocorrencias}")
        print(f"  - Vínculos únicos: {stats.vinculos_unicos}")
        print(f"  - Rubricas únicas: {stats.rubricas_unicas}")
        print(f"  - Período: {stats.data_de_inicio_min} a {stats.data_de_inicio_max}")
        print(f"  - Ativas (sem término): {stats.ativas_sem_termino}")
        print(f"  - Finalizadas no mês: {stats.finalizadas_no_mes}")
        
        return stats
        
    except Exception as e:
        print(f"Erro ao analisar ocorrências do mês atual: {e}")
        import traceback
        traceback.print_exc()
        return None

def criar_mapeamento_mes_atual(primeiro_dia, ultimo_dia):
    """
    Cria mapeamento para ocorrências ativas E finalizadas no mês atual.
    """
    try:
        print(f"\n=== CRIANDO MAPEAMENTO PARA MÊS ATUAL ===")
        
        # Query para ocorrências ativas + finalizadas no mês atual
        query_mapeamento = text("""
            SELECT DISTINCT
                v.id as vinculo_id,
                o.id as ocorrencia_id,
                o.rubrica as rubrica_codigo,
                r.id as rubrica_id,
                r.nome_abreviado as rubrica_nome,
                o.tipo_de_ocorrencia,
                o.data_de_inicio,
                o.data_de_termino,
                o.detalhes,
                CASE 
                    WHEN o.data_de_termino IS NULL THEN 'ATIVA'
                    WHEN o.data_de_termino BETWEEN :primeiro_dia AND :ultimo_dia THEN 'FINALIZADA_NO_MES'
                    ELSE 'OUTRO'
                END as tipo_ocorrencia_mes
            FROM SGDP_VINCULOS v
            INNER JOIN SGDP_OCORRENCIAS o ON v.id = o.vinculo_id
            INNER JOIN SGDP_RUBRICAS r ON o.rubrica = r.id
            WHERE o.grupo_de_ocorrencia = 'Pagamentos e Deduções Especiais'
            AND (
                o.tipo_de_ocorrencia LIKE 'Função Comissionada %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação Educacional %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação do Centro %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação de Tutor %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação de Supervisor %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação de Inspetor %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação de Assessor %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação Administrativa %'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação de Dedicação Plena e Integral - GDPI%'
                OR o.tipo_de_ocorrencia LIKE 'Gratificação do Sistema Estruturador das Redes de Gestão%'
            )
            AND (
                o.data_de_termino IS NULL  -- Ocorrências ativas
                OR (
                    data_de_termino > :primeiro_dia
                )
            )
            AND data_de_inicio <= :ultimo_dia
            AND o.data_de_invalidacao IS NULL
            AND o.detalhes IS NOT NULL
            ORDER BY v.id, o.data_de_inicio DESC
        """)
        
        resultados = db.session.execute(query_mapeamento, {
            'primeiro_dia': primeiro_dia,
            'ultimo_dia': ultimo_dia
        }).fetchall()
        
        print(f"Ocorrências encontradas: {len(resultados)}")
        
        # Organiza os dados
        mapeamento = {}
        tipos_count = {'ATIVA': 0, 'FINALIZADA_NO_MES': 0, 'OUTRO': 0}
        
        for resultado in resultados:
            vinculo_id = resultado.vinculo_id
            tipo_mes = resultado.tipo_ocorrencia_mes
            tipos_count[tipo_mes] += 1
            
            if vinculo_id not in mapeamento:
                mapeamento[vinculo_id] = {
                    'ocorrencias': [],
                    'rubricas': set()
                }
            
            # Adiciona ocorrência
            ocorrencia_info = {
                'ocorrencia_id': resultado.ocorrencia_id,
                'rubrica_id': resultado.rubrica_id,
                'rubrica_codigo': resultado.rubrica_codigo,
                'rubrica_nome': resultado.rubrica_nome,
                'tipo_de_ocorrencia': resultado.tipo_de_ocorrencia,
                'data_de_inicio': resultado.data_de_inicio,
                'data_de_termino': resultado.data_de_termino,
                'detalhes': resultado.detalhes,
                'tipo_ocorrencia_mes': tipo_mes
            }
            
            mapeamento[vinculo_id]['ocorrencias'].append(ocorrencia_info)
            mapeamento[vinculo_id]['rubricas'].add(resultado.rubrica_id)
        
        print(f"Vínculos únicos mapeados: {len(mapeamento)}")
        print(f"Distribuição por tipo:")
        print(f"  - Ativas (sem término): {tipos_count['ATIVA']}")
        print(f"  - Finalizadas no mês: {tipos_count['FINALIZADA_NO_MES']}")
        
        # Estatísticas do mapeamento
        total_ocorrencias = sum(len(info['ocorrencias']) for info in mapeamento.values())
        total_rubricas = len(set().union(*[info['rubricas'] for info in mapeamento.values()]))
        
        print(f"Total de ocorrências: {total_ocorrencias}")
        print(f"Rubricas únicas: {total_rubricas}")
        
        return mapeamento
        
    except Exception as e:
        print(f"Erro ao criar mapeamento: {e}")
        import traceback
        traceback.print_exc()
        return {}

# =================================================================================================================================================================
# Funções de Busca Adaptadas para Referência Específica
# =================================================================================================================================================================

def buscar_rubrica_mes_atual(cod_rubrica, vinculo_id, referencia_id):
    """
    Busca rubrica específica para a referência do mês atual.
    """
    try:
        print(f"    Buscando rubrica para referência {referencia_id}")
        print(f"    cod_rubrica: {cod_rubrica} | vinculo_id: {vinculo_id}")
        
        query_rubrica_mes_atual = text("""
            SELECT 
                rv.id as rubrica_vinculo_id,
                rv.referencia_id,
                rv.valor as valor_original
            FROM SGDP_RUBRICAS_VINCULOS rv
            WHERE rv.rubrica_id = :cod_rubrica
            AND rv.vinculo_id = :vinculo_id
            AND rv.referencia_id = :referencia_id
        """)
        
        resultado = db.session.execute(query_rubrica_mes_atual, {
            'cod_rubrica': cod_rubrica,
            'vinculo_id': vinculo_id,
            'referencia_id': referencia_id
        }).first()
        
        if resultado:
            try:
                valor = float(resultado.valor_original)
            except (ValueError, TypeError):
                valor = resultado.valor_original
            
            print(f"      Encontrado: rubrica_id = {resultado.rubrica_vinculo_id}")
            print(f"      Valor: {valor}")
            
            return resultado.rubrica_vinculo_id, resultado.referencia_id, valor
        else:
            print(f"      Não encontrado para referência {referencia_id}")
            
            # Debug: Verifica se existe para outras referências
            query_debug = text("""
                SELECT TOP 3
                    rv.id as rubrica_vinculo_id,
                    rv.referencia_id,
                    rv.valor
                FROM SGDP_RUBRICAS_VINCULOS rv
                WHERE rv.rubrica_id = :cod_rubrica
                AND rv.vinculo_id = :vinculo_id
                ORDER BY rv.referencia_id DESC
            """)
            
            debug_results = db.session.execute(query_debug, {
                'cod_rubrica': cod_rubrica,
                'vinculo_id': vinculo_id
            }).fetchall()
            
            if debug_results:
                print(f"      Referências disponíveis:")
                for debug_row in debug_results:
                    print(f"        Ref {debug_row.referencia_id}: rubrica_id {debug_row.rubrica_vinculo_id}")
            
            return None, None, None
            
    except Exception as e:
        print(f"      Erro ao buscar rubrica do mês atual: {e}")
        return None, None, None

def verificar_registro_ja_existe(vinculo_id, rubrica_id):
    """
    Verifica se já existe registro para este vínculo e rubrica_id.
    """
    try:
        query_existe = text("""
            SELECT COUNT(*) as existe
            FROM SGDP_SISTEMA_DE_FCS_SERVIDORES
            WHERE vinculo_id = :vinculo_id 
            AND rubrica_id = :rubrica_id
        """)
        
        resultado = db.session.execute(query_existe, {
            'vinculo_id': vinculo_id,
            'rubrica_id': rubrica_id
        }).first()
        
        return resultado.existe > 0
        
    except Exception as e:
        print(f"      Erro ao verificar se registro existe: {e}")
        return False

# =================================================================================================================================================================
# Função de Mapeamento para Mês Atual
# =================================================================================================================================================================

def mapear_dados_mes_atual(mapeamento, referencia_id):
    """
    Mapeia dados para o mês atual, incluindo ativas e finalizadas no mês.
    """
    try:
        print(f"\n=== MAPEAMENTO PARA MÊS ATUAL (REF {referencia_id}) ===")
        
        registros_finais = []
        estatisticas = {
            'vinculos_processados': 0,
            'ocorrencias_processadas': 0,
            'ocorrencias_ativas': 0,
            'ocorrencias_finalizadas_mes': 0,
            'registros_criados': 0,
            'registros_duplicados': 0,
            'erros_rubrica_id': 0
        }
        
        # Processa cada vínculo e ocorrência
        for vinculo_id, info_vinculo in mapeamento.items():
            estatisticas['vinculos_processados'] += 1
            
            print(f"\n[{estatisticas['vinculos_processados']}/{len(mapeamento)}] Processando vínculo: {vinculo_id}")
            
            for ocorrencia in info_vinculo['ocorrencias']:
                estatisticas['ocorrencias_processadas'] += 1
                
                print(f"  Processando ocorrência: {ocorrencia['ocorrencia_id']}")
                print(f"    Rubrica: {ocorrencia['rubrica_id']}")
                print(f"    Tipo: {ocorrencia['tipo_ocorrencia_mes']}")
                print(f"    Período: {ocorrencia['data_de_inicio']} a {ocorrencia['data_de_termino']}")
                
                # Conta por tipo
                if ocorrencia['tipo_ocorrencia_mes'] == 'ATIVA':
                    estatisticas['ocorrencias_ativas'] += 1
                elif ocorrencia['tipo_ocorrencia_mes'] == 'FINALIZADA_NO_MES':
                    estatisticas['ocorrencias_finalizadas_mes'] += 1
                
                # Busca rubrica para o mês atual
                rubrica_id, ref_id, valor = buscar_rubrica_mes_atual(
                    ocorrencia['rubrica_codigo'], 
                    vinculo_id,
                    referencia_id
                )
                
                if not rubrica_id:
                    print(f"    Nenhuma rubrica encontrada para ref {referencia_id}")
                    estatisticas['erros_rubrica_id'] += 1
                    continue
                
                # Verifica se já existe registro
                if verificar_registro_ja_existe(vinculo_id, rubrica_id):
                    print(f"    Registro já existe - pulando")
                    estatisticas['registros_duplicados'] += 1
                    continue
                
                # Cria registro final
                registro_final = {
                    'vinculo_id': vinculo_id,
                    'fc_id': None,
                    'rubrica_id': rubrica_id,
                    'data_fim': ocorrencia['data_de_termino'],  # Pode ser NULL ou data específica
                    'data_de_inicio': ocorrencia['data_de_inicio'],
                    'ocorrencia_id': ocorrencia['ocorrencia_id'],
                    'referencia_id': ref_id,
                    'valor_rubrica_vinculo': valor,
                    'tipo_ocorrencia': ocorrencia['tipo_de_ocorrencia'],
                    'rubrica_nome': ocorrencia['rubrica_nome'],
                    'tipo_ocorrencia_mes': ocorrencia['tipo_ocorrencia_mes']
                }
                
                registros_finais.append(registro_final)
                estatisticas['registros_criados'] += 1
                
                print(f"    Registro criado:")
                print(f"      rubrica_id: {rubrica_id}")
                print(f"      referencia_id: {ref_id}")
                print(f"      valor: {valor}")
                print(f"      data_fim: {ocorrencia['data_de_termino']}")
        
        # Relatório final
        print(f"\n=== RESUMO DO MAPEAMENTO MÊS ATUAL ===")
        print(f"Vínculos processados: {estatisticas['vinculos_processados']}")
        print(f"Ocorrências processadas: {estatisticas['ocorrencias_processadas']}")
        print(f"  - Ativas (sem término): {estatisticas['ocorrencias_ativas']}")
        print(f"  - Finalizadas no mês: {estatisticas['ocorrencias_finalizadas_mes']}")
        print(f"Registros criados: {estatisticas['registros_criados']}")
        print(f"Registros duplicados (pulados): {estatisticas['registros_duplicados']}")
        print(f"Erros de rubrica_id: {estatisticas['erros_rubrica_id']}")
        
        taxa_sucesso = (estatisticas['registros_criados'] / estatisticas['ocorrencias_processadas'] * 100) if estatisticas['ocorrencias_processadas'] > 0 else 0
        print(f"Taxa de sucesso: {taxa_sucesso:.1f}%")
        
        return registros_finais
        
    except Exception as e:
        print(f"Erro no mapeamento do mês atual: {e}")
        import traceback
        traceback.print_exc()
        return []

# =================================================================================================================================================================
# Função de Inserção para Mês Atual
# =================================================================================================================================================================

def inserir_registros_mes_atual(registros_insercao):
    """
    Insere registros do mês atual na tabela.
    """
    try:
        print(f"\n=== INSERINDO REGISTROS DO MÊS ATUAL ===")
        
        if not registros_insercao:
            print("Nenhum registro novo para inserir!")
            return True
        
        total_registros = len(registros_insercao)
        inseridos = 0
        erros = 0
        
        print(f"Inserindo {total_registros} registros do mês atual...")
        print("="*80)
        
        for i, registro in enumerate(registros_insercao):
            try:
                if i % 50 == 0:
                    print(f"\n[{i+1:4d}/{total_registros}] Progresso: {((i+1)/total_registros*100):.1f}%")
                    print(f"  Tipo: {registro.get('tipo_ocorrencia_mes', 'N/A')}")
                
                # Validação: Verifica se rubrica_id existe
                query_valida_rubrica = text("""
                    SELECT COUNT(*) as existe_rubrica
                    FROM SGDP_RUBRICAS_VINCULOS
                    WHERE id = :rubrica_id
                """)
                
                existe_rubrica = db.session.execute(query_valida_rubrica, {
                    'rubrica_id': registro['rubrica_id']
                }).first()
                
                if existe_rubrica.existe_rubrica == 0:
                    erros += 1
                    print(f"  ERRO: RUBRICA_ID {registro['rubrica_id']} não existe")
                    continue
                
                # Query de inserção
                query_insert = text("""
                    INSERT INTO SGDP_SISTEMA_DE_FCS_SERVIDORES 
                    (fc_id, vinculo_id, rubrica_id, data_fim, criado_em, atualizado_em, data_inicio)
                    VALUES (:fc_id, :vinculo_id, :rubrica_id, :data_fim, :criado_em, :atualizado_em, :data_inicio)
                """)
                
                resultado = db.session.execute(query_insert, {
                    'fc_id': None,
                    'vinculo_id': registro['vinculo_id'],
                    'rubrica_id': registro['rubrica_id'],
                    'data_fim': registro['data_fim'],
                    'criado_em': datetime.now(),
                    'atualizado_em': datetime.now(),
                    'data_inicio': registro['data_de_inicio']
                })
                
                if resultado.rowcount > 0:
                    inseridos += 1
                else:
                    erros += 1
                
                # Commit a cada 50 registros
                if (i + 1) % 50 == 0:
                    db.session.commit()
                    print(f"  COMMIT realizado após {i+1} registros")
                
            except Exception as e:
                print(f"  ERRO no registro {i+1}: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        # Relatório final
        print("\n" + "="*80)
        print("=== RESUMO DA INSERÇÃO MÊS ATUAL ===")
        print(f"Total de registros processados: {total_registros}")
        print(f"Registros inseridos: {inseridos}")
        print(f"Erros encontrados: {erros}")
        print(f"Taxa de sucesso: {(inseridos / total_registros * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro geral na inserção do mês atual: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

# =================================================================================================================================================================
# Função Principal Mensal
# =================================================================================================================================================================

def executar_atualizacao_mensal():
    """
    Executa a atualização mensal automatizada.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== ATUALIZAÇÃO MENSAL AUTOMATIZADA ===\n")
        
        try:
            # 1. Obtém referência do mês atual
            print("ETAPA 1: Identificando referência do mês atual...")
            referencia_id, mes_atual, ano_atual = obter_referencia_mes_atual()
            
            if not referencia_id:
                print("Não foi possível identificar a referência do mês atual!")
                return False
            
            # 2. Calcula período do mês atual
            print("\nETAPA 2: Calculando período do mês atual...")
            primeiro_dia, ultimo_dia = calcular_periodo_mes_atual(mes_atual, ano_atual)
            
            if not primeiro_dia or not ultimo_dia:
                print("Erro ao calcular período do mês!")
                return False
            
            # 3. Verifica registros existentes
            print("\nETAPA 3: Verificando registros existentes...")
            total_existentes, vinculos_existentes = verificar_registros_existentes_mes_atual(referencia_id)
            
            # 4. Analisa ocorrências do mês atual
            print("\nETAPA 4: Analisando ocorrências do mês atual...")
            stats_ocorr = analisar_ocorrencias_mes_atual(primeiro_dia, ultimo_dia)
            
            if not stats_ocorr or stats_ocorr.total_ocorrencias == 0:
                print("Nenhuma ocorrência encontrada para o mês atual!")
                return False
            
            # 5. Cria mapeamento para mês atual
            print("\nETAPA 5: Criando mapeamento para mês atual...")
            mapeamento = criar_mapeamento_mes_atual(primeiro_dia, ultimo_dia)
            
            if not mapeamento:
                print("Falha ao criar mapeamento!")
                return False
            
            # 6. Mapeia dados para mês atual
            print("\nETAPA 6: Mapeando dados para mês atual...")
            registros_insercao = mapear_dados_mes_atual(mapeamento, referencia_id)
            
            if not registros_insercao:
                print("Nenhum registro novo para inserir!")
                print("   Todos os registros do mês atual já estão na tabela.")
                return True
            
            # 7. Confirma inserção
            print(f"\n--- CONFIRMAÇÃO ---")
            print(f"Mês/Ano: {mes_atual}/{ano_atual}")
            print(f"Período: {primeiro_dia} a {ultimo_dia}")
            print(f"Referência ID: {referencia_id}")
            print(f"Registros existentes: {total_existentes}")
            print(f"Registros novos a inserir: {len(registros_insercao)}")
            
            # Mostra distribuição por tipo
            tipos_count = {}
            for reg in registros_insercao:
                tipo = reg.get('tipo_ocorrencia_mes', 'DESCONHECIDO')
                tipos_count[tipo] = tipos_count.get(tipo, 0) + 1
            
            print(f"Distribuição dos novos registros:")
            for tipo, count in tipos_count.items():
                print(f"  - {tipo}: {count} registros")
            
            inserir_registros_mes_atual(registros_insercao)

        except Exception as e:
            print(f"ERRO GERAL: {e}")
            import traceback
            traceback.print_exc()
            return False

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    print("=== SCRIPT DE ATUALIZAÇÃO MENSAL AUTOMATIZADA ===\n")
    
    executar_atualizacao_mensal()
