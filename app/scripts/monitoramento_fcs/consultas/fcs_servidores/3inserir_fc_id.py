# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para identificar e atualizar o fc_id correto na tabela SGDP_SISTEMA_DE_FCS_SERVIDORES
   baseado na correspondência entre rubrica, cod_fc, valor e cod_tipo_ocorrencia das ocorrências.
   VERSÃO ADAPTADA: cod_fc = 0 recebe automaticamente fc_id = 3228."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import pandas as pd
from datetime import datetime, date
from sqlalchemy import text
import re

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Configurações
# =================================================================================================================================================================

# Caminho do arquivo Excel com detalhes das ocorrências
ARQUIVO_DETALHES_EXCEL = r"C:\Users\70462036103\Documents\dados_fcs\sgdp_ocorrencias_detalhes.xlsx"

# MUDANÇA: FC_ID fixo para cod_fc = 0
FC_ID_PARA_COD_FC_ZERO = 3228

# =================================================================================================================================================================
# Funções de Carregamento de Dados
# =================================================================================================================================================================

def carregar_detalhes_ocorrencias_excel():
    """
    Carrega os detalhes das ocorrências do arquivo Excel.
    """
    try:
        print("=== CARREGANDO DETALHES DAS OCORRÊNCIAS ===")
        
        # Tenta carregar o arquivo
        if not os.path.exists(ARQUIVO_DETALHES_EXCEL):
            print(f"Arquivo não encontrado: {ARQUIVO_DETALHES_EXCEL}")
            return None
        
        df_detalhes = pd.read_excel(ARQUIVO_DETALHES_EXCEL)
        print(f"Arquivo carregado: {len(df_detalhes)} registros")
        print(f"Colunas disponíveis: {list(df_detalhes.columns)}")
        
        # Verifica se tem as colunas necessárias
        colunas_necessarias = ['identificador', 'cod_fc', 'cod_tipo_ocorrencia']
        colunas_faltantes = [col for col in colunas_necessarias if col not in df_detalhes.columns]
        
        if colunas_faltantes:
            print(f"Colunas faltantes: {colunas_faltantes}")
            print("Tentando encontrar colunas similares...")
            
            # Busca por variações de nomes
            for col_faltante in colunas_faltantes:
                for col_disponivel in df_detalhes.columns:
                    if col_faltante.lower() in col_disponivel.lower():
                        print(f"  Encontrada coluna similar: '{col_disponivel}' para '{col_faltante}'")
                        df_detalhes = df_detalhes.rename(columns={col_disponivel: col_faltante})
                        break
        
        # Verifica novamente após renomeação
        colunas_faltantes = [col for col in colunas_necessarias if col not in df_detalhes.columns]
        if colunas_faltantes:
            print(f"Colunas ainda faltantes: {colunas_faltantes}")
            return None
        
        # Filtra apenas registros com cod_fc válido
        df_com_cod_fc = df_detalhes[
            df_detalhes['cod_fc'].notna() & 
            (df_detalhes['cod_fc'] != '') &
            (df_detalhes['cod_fc'] != 'null')
        ]
        print(f"Registros com cod_fc válido: {len(df_com_cod_fc)}")
        
        return df_com_cod_fc
        
    except Exception as e:
        print(f"Erro ao carregar arquivo Excel: {e}")
        import traceback
        traceback.print_exc()
        return None

def processar_detalhes_excel(df_detalhes):
    """
    Processa o DataFrame de detalhes usando cod_fc e cod_tipo_ocorrencia diretamente do Excel.
    """
    try:
        print("\n=== PROCESSANDO DETALHES DO EXCEL ===")
        
        df_processado = df_detalhes.copy()
        
        # Padroniza identificador
        df_processado['identificador'] = df_processado['identificador'].astype(str).str.strip()
        
        # Usa cod_fc diretamente do Excel
        print("Processando cod_fc do Excel...")
        df_processado['cod_fc_extraido'] = df_processado['cod_fc'].astype(str).str.strip()
        
        # Processa cod_tipo_ocorrencia do Excel
        print("Processando cod_tipo_ocorrencia do Excel...")
        df_processado['cod_tipo_ocorrencia_extraido'] = df_processado['cod_tipo_ocorrencia'].astype(str).str.strip()
        
        # Valor será buscado na tabela SGDP_RUBRICAS_VINCULOS
        print("Valor será buscado na tabela SGDP_RUBRICAS_VINCULOS...")
        df_processado['valor_extraido'] = None  # Placeholder
        
        # Estatísticas
        total_registros = len(df_processado)
        com_cod_fc = df_processado['cod_fc_extraido'].notna().sum()
        com_cod_tipo = df_processado['cod_tipo_ocorrencia_extraido'].notna().sum()
        
        print(f"\nEstatísticas do processamento:")
        print(f"  Total de registros: {total_registros}")
        print(f"  Com cod_fc válido: {com_cod_fc} ({com_cod_fc/total_registros*100:.1f}%)")
        print(f"  Com cod_tipo_ocorrencia válido: {com_cod_tipo} ({com_cod_tipo/total_registros*100:.1f}%)")
        
        # MUDANÇA: Mostra estatísticas especiais para cod_fc = 0
        cod_fc_zero = (df_processado['cod_fc_extraido'] == '0').sum()
        print(f"  Com cod_fc = 0: {cod_fc_zero} (receberão automaticamente fc_id = {FC_ID_PARA_COD_FC_ZERO})")
        
        # Mostra alguns exemplos
        print(f"\nExemplos (primeiros 10):")
        exemplos = df_processado[df_processado['cod_fc_extraido'].notna()].head(10)
        
        for i, (_, row) in enumerate(exemplos.iterrows()):
            print(f"  {i+1:2d}. ID: {row['identificador']} | cod_fc: {row['cod_fc_extraido']} | cod_tipo: {row['cod_tipo_ocorrencia_extraido']}")
        
        return df_processado
        
    except Exception as e:
        print(f"Erro ao processar detalhes: {e}")
        import traceback
        traceback.print_exc()
        return None

# =================================================================================================================================================================
# Funções de Busca na Base de Dados
# =================================================================================================================================================================

def buscar_dados_sistema_fcs_servidores():
    """
    Busca os dados atuais da tabela SGDP_SISTEMA_DE_FCS_SERVIDORES.
    """
    try:
        print("\n=== BUSCANDO DADOS SISTEMA FCS SERVIDORES ===")
        
        query_servidores = text("""
            SELECT 
                sfs.id,
                sfs.fc_id,
                sfs.vinculo_id,
                sfs.rubrica_id,
                sfs.data_inicio,
                sfs.data_fim,
                rv.rubrica_id as cod_rubrica,
                rv.valor as valor_rubrica_vinculo,
                rv.referencia_id,
                r.nome_abreviado as nome_rubrica
            FROM SGDP_SISTEMA_DE_FCS_SERVIDORES sfs
            INNER JOIN SGDP_RUBRICAS_VINCULOS rv ON sfs.rubrica_id = rv.id
            LEFT JOIN SGDP_RUBRICAS r ON rv.rubrica_id = r.id
            WHERE sfs.fc_id IS NULL
            ORDER BY sfs.vinculo_id, sfs.id
        """)
        
        resultados = db.session.execute(query_servidores).fetchall()
        
        print(f"Registros encontrados: {len(resultados)}")
        
        # Converte para DataFrame
        dados_servidores = []
        for resultado in resultados:
            dados_servidores.append({
                'id': resultado.id,
                'fc_id': resultado.fc_id,
                'vinculo_id': resultado.vinculo_id,
                'rubrica_id': resultado.rubrica_id,
                'data_inicio': resultado.data_inicio,
                'data_fim': resultado.data_fim,
                'cod_rubrica': resultado.cod_rubrica,
                'valor_rubrica_vinculo': float(resultado.valor_rubrica_vinculo) if resultado.valor_rubrica_vinculo else None,
                'referencia_id': resultado.referencia_id,
                'nome_rubrica': resultado.nome_rubrica
            })
        
        df_servidores = pd.DataFrame(dados_servidores)
        
        # Estatísticas
        vinculos_unicos = df_servidores['vinculo_id'].nunique()
        rubricas_unicas = df_servidores['cod_rubrica'].nunique()
        
        print(f"Vínculos únicos: {vinculos_unicos}")
        print(f"Rubricas únicas: {rubricas_unicas}")
        
        return df_servidores
        
    except Exception as e:
        print(f"Erro ao buscar dados sistema FCS servidores: {e}")
        import traceback
        traceback.print_exc()
        return None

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

        return mes_atual, ano_atual
        
    except Exception as e:
        print(f"Erro ao obter referência do mês atual: {e}")
        import traceback
        traceback.print_exc()
        return None, None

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

def buscar_dados_ocorrencias_com_detalhes(primeiro_dia, ultimo_dia):
    """
    Busca as ocorrências que têm detalhes e são de função comissionada.
    """
    try:
        print("\n=== BUSCANDO OCORRÊNCIAS COM DETALHES ===")
        
        # Só Julho e Agosto
        query_ocorrencias = text("""
            SELECT 
                o.id as ocorrencia_id,
                o.identificador,
                o.vinculo_id,
                o.rubrica,
                o.tipo_de_ocorrencia,
                o.data_de_inicio,
                o.data_de_termino,
                o.detalhes,
                r.nome_abreviado as nome_rubrica
            FROM SGDP_OCORRENCIAS o
            LEFT JOIN SGDP_RUBRICAS r ON o.rubrica = r.id
            WHERE o.grupo_de_ocorrencia = 'Pagamentos e Deduções Especiais'
            AND (
                o.tipo_de_ocorrencia LIKE 'Função Comissionada %'
                OR o.tipo_de_ocorrencia LIKE 'Complemento de Vencimento %'
                OR tipo_de_ocorrencia LIKE 'Gratificação Educacional %'
                OR tipo_de_ocorrencia LIKE 'Gratificação do Centro %'
                OR tipo_de_ocorrencia LIKE 'Gratificação de Tutor %'
                OR tipo_de_ocorrencia LIKE 'Gratificação de Supervisor %'
                OR tipo_de_ocorrencia LIKE 'Gratificação de Inspetor %'
                OR tipo_de_ocorrencia LIKE 'Gratificação de Assessor %'
                OR tipo_de_ocorrencia LIKE 'Gratificação Administrativa %'
                OR tipo_de_ocorrencia LIKE 'Gratificação de Dedicação Plena e Integral - GDPI%'
                OR tipo_de_ocorrencia LIKE 'Gratificação do Sistema Estruturador das Redes de Gestão%'
                )
            AND (
                data_de_termino IS NULL 
                OR data_de_termino > :primeiro_dia
                )
            AND data_de_inicio <= :ultimo_dia
            AND o.data_de_invalidacao IS NULL
            AND o.detalhes IS NOT NULL
            ORDER BY o.vinculo_id, o.data_de_inicio DESC
        """)

        resultados = db.session.execute(query_ocorrencias, {
            'primeiro_dia': primeiro_dia,
            'ultimo_dia': ultimo_dia
        }).fetchall()
        print(f"Ocorrências encontradas: {len(resultados)}")

        # Converte para DataFrame
        dados_ocorrencias = []
        for resultado in resultados:
            dados_ocorrencias.append({
                'ocorrencia_id': resultado.ocorrencia_id,
                'identificador': resultado.identificador,
                'vinculo_id': resultado.vinculo_id,
                'rubrica': resultado.rubrica,
                'tipo_de_ocorrencia': resultado.tipo_de_ocorrencia,
                'data_de_inicio': resultado.data_de_inicio,
                'data_de_termino': resultado.data_de_termino,
                'detalhes': resultado.detalhes,
                'nome_rubrica': resultado.nome_rubrica
            })
        
        df_ocorrencias = pd.DataFrame(dados_ocorrencias)
        
        return df_ocorrencias
        
    except Exception as e:
        print(f"Erro ao buscar ocorrências: {e}")
        import traceback
        traceback.print_exc()
        return None

def buscar_fcs_ramificado():
    """
    Busca os dados da tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO.
    """
    try:
        print("\n=== BUSCANDO FCS RAMIFICADO ===")
        
        query_fcs = text("""
            SELECT 
                id as fc_id,
                rubrica,
                valor_unitario,
                cod_fc,
                caracteristica,
                cod_tipo_ocorrencia
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            ORDER BY cod_fc, valor_unitario
        """)
        
        resultados = db.session.execute(query_fcs).fetchall()
        
        print(f"FCs encontradas: {len(resultados)}")
        
        # Converte para DataFrame
        dados_fcs = []
        for resultado in resultados:
            dados_fcs.append({
                'fc_id': resultado.fc_id,
                'rubrica': resultado.rubrica,
                'valor_unitario': float(resultado.valor_unitario) if resultado.valor_unitario else None,
                'cod_fc': resultado.cod_fc,
                'caracteristica': resultado.caracteristica,
                'cod_tipo_ocorrencia': resultado.cod_tipo_ocorrencia
            })
        
        df_fcs = pd.DataFrame(dados_fcs)
        
        # Estatísticas
        cod_fcs_unicos = df_fcs['cod_fc'].nunique()
        rubricas_unicas = df_fcs['rubrica'].nunique()
        
        print(f"Códigos FC únicos: {cod_fcs_unicos}")
        print(f"Rubricas únicas: {rubricas_unicas}")
        
        # Verifica se fc_id 3228 existe
        fc_3228_existe = (df_fcs['fc_id'] == FC_ID_PARA_COD_FC_ZERO).any()
        print(f"FC ID {FC_ID_PARA_COD_FC_ZERO} existe na tabela: {fc_3228_existe}")
        
        if fc_3228_existe:
            fc_3228_info = df_fcs[df_fcs['fc_id'] == FC_ID_PARA_COD_FC_ZERO].iloc[0]
            print(f"  Detalhes do FC {FC_ID_PARA_COD_FC_ZERO}:")
            print(f"    Rubrica: {fc_3228_info['rubrica']}")
            print(f"    Valor: {fc_3228_info['valor_unitario']}")
            print(f"    cod_fc: {fc_3228_info['cod_fc']}")
            print(f"    Característica: {fc_3228_info['caracteristica']}")
        
        return df_fcs
        
    except Exception as e:
        print(f"Erro ao buscar FCs ramificado: {e}")
        import traceback
        traceback.print_exc()
        return None

# =================================================================================================================================================================
# Funções de Matching Adaptadas
# =================================================================================================================================================================

def calcular_tolerancia_valor(valor_base, percentual=10):
    """
    Calcula a tolerância para comparação de valores (para lidar com valores proporcionais).
    """
    if not valor_base or valor_base == 0:
        return 0
    
    return abs(valor_base * percentual / 100)

def verificar_periodo_completo(data_inicio, data_termino):
    """
    Verifica se o período da ocorrência representa um mês completo.
    """
    if not data_inicio:
        return False
    
    if not data_termino:
        # Se não tem data de término, considera como período incompleto
        return False
    
    try:
        # Calcula diferença em dias
        diferenca = (data_termino - data_inicio).days + 1
        
        # Considera completo se tem mais de 25 dias (aproximadamente um mês)
        return diferenca >= 25
        
    except Exception:
        return False

def encontrar_fc_id_por_matching(df_servidores, df_detalhes_processado, df_ocorrencias, df_fcs):
    """
    Encontra o fc_id correto através de matching.
    MUDANÇA: cod_fc = 0 recebe automaticamente fc_id = 3228.
    """
    try:
        print("\n=== EXECUTANDO MATCHING PARA ENCONTRAR FC_ID ===")
        print(f"REGRA ESPECIAL: cod_fc = 0 → fc_id = {FC_ID_PARA_COD_FC_ZERO} (automático)")
        
        # Merge dos dados
        print("Fazendo merge dos dados...")
        
        # Padroniza tipos das colunas identificador antes do merge
        print("Padronizando tipos de dados...")
        
        # Converte identificador para string em ambos DataFrames
        df_ocorrencias['identificador'] = df_ocorrencias['identificador'].astype(str).str.strip()
        df_detalhes_processado['identificador'] = df_detalhes_processado['identificador'].astype(str).str.strip()
        
        # 1. Merge ocorrências com detalhes (para pegar cod_fc e cod_tipo_ocorrencia)
        print("Executando merge para obter cod_fc e cod_tipo_ocorrencia...")
        df_ocorr_detalhes = pd.merge(
            df_ocorrencias,
            df_detalhes_processado[['identificador', 'cod_fc_extraido', 'cod_tipo_ocorrencia_extraido']],
            on='identificador',
            how='left'
        )
        
        print(f"Ocorrências após merge: {len(df_ocorr_detalhes)}")
        
        # Verifica quantos matches foram encontrados
        com_cod_fc = df_ocorr_detalhes['cod_fc_extraido'].notna().sum()
        com_cod_tipo = df_ocorr_detalhes['cod_tipo_ocorrencia_extraido'].notna().sum()
        print(f"Ocorrências com cod_fc: {com_cod_fc}")
        print(f"Ocorrências com cod_tipo_ocorrencia: {com_cod_tipo}")
        
        # 2. Merge servidores com ocorrências (para pegar valor da rubrica)
        print("Fazendo merge com dados de servidores...")
        
        # Garante que as colunas de merge tenham o mesmo tipo
        df_servidores['vinculo_id'] = df_servidores['vinculo_id'].astype(int)
        df_servidores['cod_rubrica'] = df_servidores['cod_rubrica'].astype(int)
        
        df_ocorr_detalhes['vinculo_id'] = df_ocorr_detalhes['vinculo_id'].astype(int)
        df_ocorr_detalhes['rubrica'] = df_ocorr_detalhes['rubrica'].astype(int)
        
        df_completo = pd.merge(
            df_servidores,
            df_ocorr_detalhes,
            left_on=['vinculo_id', 'cod_rubrica'],
            right_on=['vinculo_id', 'rubrica'],
            how='inner',
            suffixes=('_servidor', '_ocorrencia')
        )
        
        print(f"Registros após merge completo: {len(df_completo)}")
        
        # 3. Encontra matches
        matches_encontrados = []
        sem_match = []
        
        print("\nProcessando matches...")
        
        for i, row in df_completo.iterrows():
            if i % 100 == 0:
                print(f"  Processando {i+1}/{len(df_completo)}...")
            
            # Verifica se tem dados necessários
            if pd.isna(row['cod_fc_extraido']):
                sem_match.append({
                    'id': row['id'],
                    'motivo': 'Sem cod_fc nos detalhes'
                })
                continue
            
            # Extrai dados do registro
            vinculo_id = str(row['vinculo_id']).strip()
            cod_fc = str(row['cod_fc_extraido']).strip()
            cod_tipo_ocorrencia = str(row['cod_tipo_ocorrencia_extraido']).strip() if pd.notna(row['cod_tipo_ocorrencia_extraido']) else None
            rubrica = row['cod_rubrica']
            valor_rubrica_vinculo = row['valor_rubrica_vinculo']
            
            print(f"    Processando: cod_fc={cod_fc}, cod_tipo_ocorrencia={cod_tipo_ocorrencia}, rubrica={rubrica}, valor={valor_rubrica_vinculo}")
            
            # MUDANÇA: Tratamento automático para cod_fc = 0
            if cod_fc == '0':
                print(f"    CASO ESPECIAL: cod_fc = 0 → fc_id = {FC_ID_PARA_COD_FC_ZERO} (AUTOMÁTICO)")
                
                # Busca informações do FC 3228 para o relatório
                fc_3228_info = df_fcs[df_fcs['fc_id'] == FC_ID_PARA_COD_FC_ZERO]
                
                if not fc_3228_info.empty:
                    fc_info = fc_3228_info.iloc[0]
                    caracteristica = fc_info['caracteristica']
                    valor_fc = fc_info['valor_unitario']
                else:
                    caracteristica = 'N/A'
                    valor_fc = None
                
                matches_encontrados.append({
                    'id': row['id'],
                    'fc_id_atual': row['fc_id'],
                    'fc_id_novo': FC_ID_PARA_COD_FC_ZERO,  # MUDANÇA: FC fixo
                    'cod_fc': cod_fc,
                    'cod_tipo_ocorrencia': cod_tipo_ocorrencia,
                    'rubrica': rubrica,
                    'valor_rubrica_vinculo': valor_rubrica_vinculo,
                    'valor_fc': valor_fc,
                    'caracteristica': caracteristica,
                    'periodo_completo': verificar_periodo_completo(row['data_de_inicio'], row['data_de_termino']),
                    'identificador': row['identificador'],
                    'diferenca_valor': 0,  # Não verifica valor para cod_fc = 0
                    'tipo_match': 'COD_FC_ZERO_AUTOMATICO'  # MUDANÇA: Novo tipo
                })
                print(f"        MATCH AUTOMÁTICO: FC {FC_ID_PARA_COD_FC_ZERO}")
                continue
            
            # Matching normal para cod_fc != 0
            # Primeiro tenta por rubrica + cod_fc + cod_tipo_ocorrencia
            fcs_candidatos = df_fcs[
                (df_fcs['rubrica'] == rubrica) & 
                (df_fcs['cod_fc'].astype(str).str.strip() == cod_fc)
            ]
            
            # Se tem cod_tipo_ocorrencia, filtra também por ele
            if cod_tipo_ocorrencia and not fcs_candidatos.empty:
                fcs_com_tipo = fcs_candidatos[
                    fcs_candidatos['cod_tipo_ocorrencia'].astype(str).str.strip() == cod_tipo_ocorrencia
                ]
                if not fcs_com_tipo.empty:
                    fcs_candidatos = fcs_com_tipo
                    print(f"      Filtrado por cod_tipo_ocorrencia: {len(fcs_candidatos)} candidatos")
            
            print(f"      FCs candidatos por rubrica+cod_fc: {len(fcs_candidatos)}")
            
            if fcs_candidatos.empty:
                # Tenta apenas por cod_fc
                fcs_candidatos = df_fcs[df_fcs['cod_fc'].astype(str).str.strip() == cod_fc]
                print(f"      FCs candidatos apenas por cod_fc: {len(fcs_candidatos)}")
                
                # Se tem cod_tipo_ocorrencia, filtra também
                if cod_tipo_ocorrencia and not fcs_candidatos.empty:
                    fcs_com_tipo = fcs_candidatos[
                        fcs_candidatos['cod_tipo_ocorrencia'].astype(str).str.strip() == cod_tipo_ocorrencia
                    ]
                    if not fcs_com_tipo.empty:
                        fcs_candidatos = fcs_com_tipo
                        print(f"      Filtrado por cod_tipo_ocorrencia: {len(fcs_candidatos)} candidatos")
            
            if fcs_candidatos.empty:
                sem_match.append({
                    'id': row['id'],
                    'motivo': f'Nenhuma FC encontrada para cod_fc={cod_fc}, rubrica={rubrica}, cod_tipo_ocorrencia={cod_tipo_ocorrencia}'
                })
                continue
            
            # Verifica período da ocorrência
            periodo_completo = verificar_periodo_completo(row['data_de_inicio'], row['data_de_termino'])
            
            # Escolhe FC baseada no valor
            fc_escolhida = None
            melhor_diferenca = float('inf')
            
            for _, fc in fcs_candidatos.iterrows():
                if fc['valor_unitario'] and valor_rubrica_vinculo:
                    diferenca = abs(fc['valor_unitario'] - valor_rubrica_vinculo)
                    tolerancia = calcular_tolerancia_valor(fc['valor_unitario'], 15 if not periodo_completo else 5)
                    
                    print(f"        FC {fc['fc_id']}: valor_fc={fc['valor_unitario']}, diferenca={diferenca}, tolerancia={tolerancia}")
                    
                    if diferenca <= tolerancia and diferenca < melhor_diferenca:
                        fc_escolhida = fc
                        melhor_diferenca = diferenca
            
            # Se não encontrou por valor, pega a primeira
            if fc_escolhida is None and not fcs_candidatos.empty:
                fc_escolhida = fcs_candidatos.iloc[0]
                print(f"        Usando primeira FC disponível: {fc_escolhida['fc_id']}")
            
            if fc_escolhida is not None:
                matches_encontrados.append({
                    'id': row['id'],
                    'fc_id_atual': row['fc_id'],
                    'fc_id_novo': fc_escolhida['fc_id'],
                    'cod_fc': cod_fc,
                    'cod_tipo_ocorrencia': cod_tipo_ocorrencia,
                    'rubrica': rubrica,
                    'valor_rubrica_vinculo': valor_rubrica_vinculo,
                    'valor_fc': fc_escolhida['valor_unitario'],
                    'caracteristica': fc_escolhida['caracteristica'],
                    'periodo_completo': periodo_completo,
                    'identificador': row['identificador'],
                    'diferenca_valor': melhor_diferenca,
                    'tipo_match': 'NORMAL'
                })
                print(f"        MATCH encontrado: FC {fc_escolhida['fc_id']}")
            else:
                sem_match.append({
                    'id': row['id'],
                    'motivo': f'Nenhuma FC compatível encontrada (cod_fc={cod_fc}, rubrica={rubrica})'
                })
                print(f"        SEM MATCH")
        
        print(f"\n=== RESULTADO DO MATCHING ===")
        print(f"Matches encontrados: {len(matches_encontrados)}")
        print(f"Sem match: {len(sem_match)}")
        
        if matches_encontrados:
            taxa_sucesso = len(matches_encontrados) / len(df_completo) * 100
            print(f"Taxa de sucesso: {taxa_sucesso:.1f}%")
            
            # Estatísticas por tipo de match
            tipos_match = {}
            for match in matches_encontrados:
                tipo = match['tipo_match']
                tipos_match[tipo] = tipos_match.get(tipo, 0) + 1
            
            print(f"\nDistribuição por tipo de match:")
            for tipo, count in tipos_match.items():
                print(f"  {tipo}: {count} matches")
            
            # Mostra alguns exemplos
            print(f"\nExemplos de matches (primeiros 5):")
            for i, match in enumerate(matches_encontrados[:5]):
                print(f"  {i+1}. ID: {match['id']} | Tipo: {match['tipo_match']}")
                print(f"     FC atual: {match['fc_id_atual']} -> FC novo: {match['fc_id_novo']}")
                print(f"     cod_fc: {match['cod_fc']} | cod_tipo_ocorrencia: {match['cod_tipo_ocorrencia']}")
                print(f"     rubrica: {match['rubrica']}")
                print(f"     valor_rubrica_vinculo: {match['valor_rubrica_vinculo']}")
                print(f"     valor_fc: {match['valor_fc']}")
                print(f"     diferença: {match['diferenca_valor']}")
                print(f"     caracteristica: {match['caracteristica']}")
                print()
        
        return matches_encontrados, sem_match
        
    except Exception as e:
        print(f"Erro no matching: {e}")
        import traceback
        traceback.print_exc()
        return [], []

# =================================================================================================================================================================
# Função de Atualização
# =================================================================================================================================================================

def atualizar_fc_ids(matches_encontrados, confirmar=True):
    """
    Atualiza os fc_ids na tabela SGDP_SISTEMA_DE_FCS_SERVIDORES.
    """
    try:
        print(f"\n=== ATUALIZANDO FC_IDS ===")
        
        if not matches_encontrados:
            print("Nenhum match para atualizar!")
            return False
        
        total_updates = len(matches_encontrados)
        print(f"Total de atualizações: {total_updates}")
        
        # MUDANÇA: Mostra quantos são automáticos (cod_fc = 0)
        automaticos = sum(1 for match in matches_encontrados if match['tipo_match'] == 'COD_FC_ZERO_AUTOMATICO')
        normais = total_updates - automaticos
        
        print(f"  Automáticos (cod_fc = 0 → fc_id = {FC_ID_PARA_COD_FC_ZERO}): {automaticos}")
        print(f"  Por matching normal: {normais}")
        
        if confirmar:
            resposta = input(f"\nConfirma a atualização de {total_updates} registros? (s/N): ")
            if resposta.lower() not in ['s', 'sim', 'y', 'yes']:
                print("Atualização cancelada pelo usuário")
                return False
        
        # Executa atualizações
        atualizados = 0
        erros = 0
        
        for i, match in enumerate(matches_encontrados):
            try:
                if i % 50 == 0:
                    print(f"  Atualizando {i+1}/{total_updates}...")
                
                fc_id_novo = match['fc_id_novo']
                id_registro = match['id']

                if hasattr(fc_id_novo, 'item'):
                    fc_id_novo = fc_id_novo.item()
                else:
                    fc_id_novo = int(fc_id_novo)

                if hasattr(id_registro, 'item'):
                    id_registro = id_registro.item()
                else:
                    id_registro = int(id_registro)

                # Query de update
                query_update = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_SERVIDORES
                    SET fc_id = :fc_id_novo,
                        atualizado_em = :atualizado_em
                    WHERE id = :id
                """)
                
                resultado = db.session.execute(query_update, {
                    'fc_id_novo': fc_id_novo,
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
                print(f"    Erro ao atualizar ID {match['id']}: {e}")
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

def executar_identificacao_fc_id():
    """
    Executa todo o processo de identificação e atualização do fc_id.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print(f"=== SCRIPT DE MATCHING FC_ID ===")
        print(f"REGRA ESPECIAL: cod_fc = 0 → fc_id = {FC_ID_PARA_COD_FC_ZERO} (automático)")
        print("=" * 60)
        
        # 1. Carrega detalhes das ocorrências do Excel
        df_detalhes = carregar_detalhes_ocorrencias_excel()
        
        if df_detalhes is None:
            print("Falha ao carregar detalhes do Excel!")
            return False
        
        # 2. Processa detalhes extraindo cod_fc e cod_tipo_ocorrencia
        df_detalhes_processado = processar_detalhes_excel(df_detalhes)
        
        if df_detalhes_processado is None:
            print("Falha ao processar detalhes!")
            return False
        
        # Buscar data atual
        mes_atual, ano_atual = obter_referencia_mes_atual()
        primeiro_dia, ultimo_dia = calcular_periodo_mes_atual(mes_atual, ano_atual)

        # 3. Busca dados da tabela de servidores
        print("\n3. Buscando dados sistema FCS servidores...")
        df_servidores = buscar_dados_sistema_fcs_servidores()
        
        if df_servidores is None:
            print("Falha ao buscar dados servidores!")
            return False
        
        # 4. Busca ocorrências com detalhes
        print("\n4. Buscando ocorrências...")
        df_ocorrencias = buscar_dados_ocorrencias_com_detalhes(primeiro_dia, ultimo_dia)
        
        if df_ocorrencias is None:
            print("Falha ao buscar ocorrências!")
            return False
        
        # 5. Busca FCs ramificado
        print("\n5. Buscando FCs ramificado...")
        df_fcs = buscar_fcs_ramificado()
        
        if df_fcs is None:
            print("Falha ao buscar FCs!")
            return False
        
        # 6. Executa matching
        print("\n6. Executando matching...")
        matches_encontrados, sem_match = encontrar_fc_id_por_matching(
            df_servidores, df_detalhes_processado, df_ocorrencias, df_fcs
        )
        
        if not matches_encontrados:
            print("Nenhum match encontrado!")
            return False

        # 8. Confirma atualização
        print(f"\n8. Confirmação de atualização...")
        print(f"Matches encontrados: {len(matches_encontrados)}")
        print(f"Registros sem match: {len(sem_match)}")

        # 9. commit
        atualizar_fc_ids(matches_encontrados, confirmar=False)

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    executar_identificacao_fc_id()