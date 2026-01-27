# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para identificar e atualizar o fc_id correto na tabela SGDP_SISTEMA_DE_FCS_SERVIDORES
   baseado na correspondência entre rubrica, cod_fc, valor e cod_tipo_ocorrencia das ocorrências.
   VERSÃO ADAPTADA: Identifica fc_id através da tabela Detalhes com lógica especial para casos específicos."""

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

# Códigos FC especiais que requerem lógica adicional
CODIGOS_FC_ESPECIAIS = {
    'FCESECAF': ['330', '331', '332', '333'],
    'GRATSECAF': ['438', '439', '440', '441'],
    'FCESECAF-CEPI': ['338', '339', '340', '341'],
    'GRATSECAF-CEPI': ['442', '443', '444', '445'],
    'FCEGE': ['326', '327', '328', '329'],
    'FCEGE-CEPI': ['334', '335', '336', '337'],
}

# Códigos FC para FCCRE's
CODIGOS_FCCRE = {
    '240': 'FC-APED',
    '241': 'FC-AFIN',
    '242': 'FC-IESC',
    '243': 'FC-SAE',
    '244': 'FC-SAD',
}

# =================================================================================================================================================================
# Funções de Carregamento de Dados
# =================================================================================================================================================================

def carregar_detalhes_ocorrencias_excel():
    """
    Carrega os detalhes das ocorrências do arquivo Excel.
    """
    try:
        print("=== CARREGANDO DETALHES DAS OCORRÊNCIAS ===")
        
        if not os.path.exists(ARQUIVO_DETALHES_EXCEL):
            print(f"Arquivo não encontrado: {ARQUIVO_DETALHES_EXCEL}")
            return None
        
        df_detalhes = pd.read_excel(ARQUIVO_DETALHES_EXCEL)
        print(f"Arquivo carregado: {len(df_detalhes)} registros")
        print(f"Colunas disponíveis: {list(df_detalhes.columns)}")
        
        colunas_necessarias = ['identificador', 'cod_fc', 'cod_tipo_ocorrencia']
        colunas_faltantes = [col for col in colunas_necessarias if col not in df_detalhes.columns]
        
        if colunas_faltantes:
            print(f"Colunas faltantes: {colunas_faltantes}")
            print("Tentando encontrar colunas similares...")
            
            for col_faltante in colunas_faltantes:
                for col_disponivel in df_detalhes.columns:
                    if col_faltante.lower() in col_disponivel.lower():
                        print(f"  Encontrada coluna similar: '{col_disponivel}' para '{col_faltante}'")
                        df_detalhes = df_detalhes.rename(columns={col_disponivel: col_faltante})
                        break
        
        colunas_faltantes = [col for col in colunas_necessarias if col not in df_detalhes.columns]
        if colunas_faltantes:
            print(f"Colunas ainda faltantes: {colunas_faltantes}")
            return None
        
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

def buscar_detalhes_da_base(mes_atual, ano_atual):
    """
    Busca os detalhes diretamente da tabela SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_DETALHES.
    """
    try:
        print("\n=== BUSCANDO DETALHES DA BASE DE DADOS ===")
        
        # Formato da referência: "102025" para outubro/2025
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
        
        referencia_id = resultado.referencia_id
        
        query_detalhes = text("""
            SELECT 
                d.id,
                d.ocorrencia_id,
                d.referencia_id,
                d.cod_fc,
                d.detalhe_cod_rubrica,
                d.detalhe_nivel_fc,
                o.vinculo_id,
                o.identificador
            FROM SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_DETALHES d
            INNER JOIN SGDP_OCORRENCIAS o ON o.id = d.ocorrencia_id
            WHERE d.referencia_id = :referencia_id
            ORDER BY o.vinculo_id
        """)
        
        resultados = db.session.execute(query_detalhes, {'referencia_id': referencia_id}).fetchall()
        
        print(f"Detalhes encontrados: {len(resultados)}")
        
        dados_detalhes = []
        for resultado in resultados:
            dados_detalhes.append({
                'detalhe_id': resultado.id,
                'ocorrencia_id': resultado.ocorrencia_id,
                'referencia_id': resultado.referencia_id,
                'cod_fc': resultado.cod_fc,
                'detalhe_cod_rubrica': resultado.detalhe_cod_rubrica,
                'detalhe_nivel_fc': resultado.detalhe_nivel_fc,
                'vinculo_id': resultado.vinculo_id,
                'identificador': resultado.identificador
            })
        
        df_detalhes = pd.DataFrame(dados_detalhes)
        
        return df_detalhes
        
    except Exception as e:
        print(f"Erro ao buscar detalhes da base: {e}")
        import traceback
        traceback.print_exc()
        return None

def buscar_base_fcs(mes_atual, ano_atual):
    """
    Busca dados da tabela SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_BASE para casos especiais.
    """
    try:
        print("\n=== BUSCANDO BASE FCS ===")
        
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
        
        referencia_id = resultado.referencia_id
        
        query_base = text("""
            SELECT 
                b.id,
                b.referencia_id,
                b.modulacao_id,
                b.tipologia,
                m.vinculo_id
            FROM SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_BASE b
            INNER JOIN SGDP_MODULACOES m ON m.id = b.modulacao_id
            WHERE b.referencia_id = :referencia_id
            ORDER BY m.vinculo_id
        """)
        
        resultados = db.session.execute(query_base, {'referencia_id': referencia_id}).fetchall()
        
        print(f"Registros Base encontrados: {len(resultados)}")
        
        dados_base = []
        for resultado in resultados:
            dados_base.append({
                'base_id': resultado.id,
                'referencia_id': resultado.referencia_id,
                'modulacao_id': resultado.modulacao_id,
                'tipologia': resultado.tipologia,
                'vinculo_id': resultado.vinculo_id
            })
        
        df_base = pd.DataFrame(dados_base)
        
        return df_base
        
    except Exception as e:
        print(f"Erro ao buscar base FCs: {e}")
        import traceback
        traceback.print_exc()
        return None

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
        
        data_atual = datetime.now()
        mes_atual = data_atual.month
        ano_atual = data_atual.year

        return mes_atual, ano_atual
        
    except Exception as e:
        print(f"Erro ao obter referência do mês atual: {e}")
        import traceback
        traceback.print_exc()
        return None, None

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
            ORDER BY cod_fc, caracteristica
        """)
        
        resultados = db.session.execute(query_fcs).fetchall()
        
        print(f"FCs encontradas: {len(resultados)}")
        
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
        
        cod_fcs_unicos = df_fcs['cod_fc'].nunique()
        rubricas_unicas = df_fcs['rubrica'].nunique()
        
        print(f"Códigos FC únicos: {cod_fcs_unicos}")
        print(f"Rubricas únicas: {rubricas_unicas}")
        return df_fcs
        
    except Exception as e:
        print(f"Erro ao buscar FCs ramificado: {e}")
        import traceback
        traceback.print_exc()
        return None

# =================================================================================================================================================================
# Funções de Matching com Nova Lógica
# =================================================================================================================================================================

def verificar_cod_fc_especial(cod_fc):
    """
    Verifica se o cod_fc pertence aos casos especiais.
    """
    for nome_grupo, codigos in CODIGOS_FC_ESPECIAIS.items():
        if str(cod_fc) in codigos:
            return nome_grupo
    return None

def verificar_cod_fc_fccre(cod_fc):
    """
    Verifica se o cod_fc pertence aos FCCRE's.
    """
    return CODIGOS_FCCRE.get(str(cod_fc))

def encontrar_fc_por_tipologia(df_fcs, cod_fc, tipologia, df_base, vinculo_id):
    """
    Encontra FC usando tipologia da tabela BASE para casos especiais.
    """
    try:
        print(f"      Buscando FC por tipologia: cod_fc={cod_fc}, tipologia={tipologia}")
        
        # Busca FCs com o cod_fc
        fcs_candidatos = df_fcs[df_fcs['cod_fc'].astype(str) == str(cod_fc)]
        
        if fcs_candidatos.empty:
            print(f"        Nenhuma FC encontrada com cod_fc={cod_fc}")
            return None
        
        print(f"        {len(fcs_candidatos)} FCs encontradas com cod_fc={cod_fc}")
        
        # Filtra por tipologia na característica
        # Exemplo: "FCEGE - FIXO - 1" onde tipologia = 1
        for _, fc in fcs_candidatos.iterrows():
            caracteristica = str(fc['caracteristica'])
            
            # Extrai o número final da característica
            match = re.search(r'(\d+)$', caracteristica.strip())
            if match:
                numero_caracteristica = int(match.group(1))
                if numero_caracteristica == tipologia:
                    print(f"        MATCH por tipologia: {caracteristica}")
                    return fc
        
        print(f"        Nenhuma FC encontrada com tipologia={tipologia}")
        return None
        
    except Exception as e:
        print(f"        Erro ao buscar por tipologia: {e}")
        return None

def encontrar_fc_por_nivel(df_fcs, cod_fc, detalhe_nivel_fc, nome_fccre):
    """
    Encontra FC usando detalhe_nivel_fc para FCCRE's.
    """
    try:
        print(f"      Buscando FC por nível: cod_fc={cod_fc}, nivel={detalhe_nivel_fc}")
        
        # Busca FCs com o cod_fc
        fcs_candidatos = df_fcs[df_fcs['cod_fc'].astype(str) == str(cod_fc)]
        
        if fcs_candidatos.empty:
            print(f"        Nenhuma FC encontrada com cod_fc={cod_fc}")
            return None
        
        print(f"        {len(fcs_candidatos)} FCs encontradas com cod_fc={cod_fc}")
        
        nome_fc_esperado = nome_fccre + detalhe_nivel_fc
        # Filtra por nível na característica
        # Exemplo: "Assessor Financeiro - FC-AFIN1" onde detalhe_nivel_fc = 1
        for _, fc in fcs_candidatos.iterrows():
            caracteristica = str(fc['caracteristica']).strip()
            if nome_fc_esperado in caracteristica:
                return fc
        
        print(f"        Nenhuma FC encontrada com nível={nome_fc_esperado}")
        return None
        
    except Exception as e:
        print(f"        Erro ao buscar por nível: {e}")
        return None

def encontrar_fc_id_por_matching_novo(df_servidores, df_detalhes, df_fcs, df_base):
    """
    Encontra o fc_id correto através de matching usando a nova lógica.
    """
    try:
        print("\n=== EXECUTANDO MATCHING PARA ENCONTRAR FC_ID (NOVA LÓGICA) ===")
        
        matches_encontrados = []
        sem_match = []
        
        print("\nProcessando matches...")
        
        # Merge servidores com detalhes
        df_completo = pd.merge(
            df_servidores,
            df_detalhes,
            on='vinculo_id',
            how='inner'
        )
        
        print(f"Registros após merge: {len(df_completo)}")
        
        for i, row in df_completo.iterrows():
            if i % 100 == 0:
                print(f"  Processando {i+1}/{len(df_completo)}...")
            
            vinculo_id = row['vinculo_id']
            cod_fc = str(row['cod_fc']).strip() if pd.notna(row['cod_fc']) else None
            detalhe_nivel_fc = row['detalhe_nivel_fc'] if pd.notna(row['detalhe_nivel_fc']) else None
            rubrica = row['cod_rubrica']
            valor_rubrica_vinculo = row['valor_rubrica_vinculo']
            
            if not cod_fc:
                sem_match.append({
                    'id': row['id'],
                    'motivo': 'Sem cod_fc nos detalhes'
                })
                continue
            
            print(f"    Processando: vinculo_id={vinculo_id}, cod_fc={cod_fc}, nivel={detalhe_nivel_fc}")
            #     continue
            
            if vinculo_id == 11738:
                print(f"    Detalhes do registro: {row.to_dict()}")

            # CASO 1: Códigos FC especiais (FCESECAF, GRATSECAF, etc.)
            grupo_especial = verificar_cod_fc_especial(cod_fc)
            if grupo_especial:
                print(f"      CASO ESPECIAL: {grupo_especial}")
                
                # Busca tipologia na tabela BASE
                base_vinculo = df_base[df_base['vinculo_id'] == vinculo_id]
                
                if not base_vinculo.empty:
                    tipologia = base_vinculo.iloc[0]['tipologia']
                    print(f"        Tipologia encontrada: {tipologia}")
                    
                    fc_escolhida = encontrar_fc_por_tipologia(df_fcs, cod_fc, tipologia, df_base, vinculo_id)
                    
                    if fc_escolhida is not None:
                        matches_encontrados.append({
                            'id': row['id'],
                            'fc_id_atual': row['fc_id'],
                            'fc_id_novo': fc_escolhida['fc_id'],
                            'cod_fc': cod_fc,
                            'rubrica': rubrica,
                            'valor_rubrica_vinculo': valor_rubrica_vinculo,
                            'valor_fc': fc_escolhida['valor_unitario'],
                            'caracteristica': fc_escolhida['caracteristica'],
                            'tipo_match': f'ESPECIAL_{grupo_especial}_TIPOLOGIA'
                        })
                        print(f"        MATCH por tipologia: FC {fc_escolhida['fc_id']}")
                        continue
                
                sem_match.append({
                    'id': row['id'],
                    'motivo': f'Tipologia não encontrada para {grupo_especial}'
                })
                continue
            
            # CASO 2: FCCRE's (240-244)
            nome_fccre = verificar_cod_fc_fccre(cod_fc)
            if nome_fccre:
                print(f"      CASO FCCRE: {nome_fccre}")
                
                if detalhe_nivel_fc:
                    fc_escolhida = encontrar_fc_por_nivel(df_fcs, cod_fc, detalhe_nivel_fc, nome_fccre)
                    
                    if fc_escolhida is not None:
                        matches_encontrados.append({
                            'id': row['id'],
                            'fc_id_atual': row['fc_id'],
                            'fc_id_novo': fc_escolhida['fc_id'],
                            'cod_fc': cod_fc,
                            'rubrica': rubrica,
                            'valor_rubrica_vinculo': valor_rubrica_vinculo,
                            'valor_fc': fc_escolhida['valor_unitario'],
                            'caracteristica': fc_escolhida['caracteristica'],
                            'tipo_match': f'FCCRE_{nome_fccre}_NIVEL'
                        })
                        print(f"        MATCH por nível: FC {fc_escolhida['fc_id']}")
                        continue
                
                sem_match.append({
                    'id': row['id'],
                    'motivo': f'Nível não encontrado para {nome_fccre}'
                })
                continue
            
            # CASO 3: Matching normal (cod_fc direto)
            print(f"      CASO NORMAL: Matching direto por cod_fc")
            
            fcs_candidatos = df_fcs[df_fcs['cod_fc'].astype(str) == cod_fc]
            
            if fcs_candidatos.empty:
                sem_match.append({
                    'id': row['id'],
                    'motivo': f'Nenhuma FC encontrada para cod_fc={cod_fc}'
                })
                continue
            
            # Se tem apenas uma FC, usa ela
            if len(fcs_candidatos) == 1:
                fc_escolhida = fcs_candidatos.iloc[0]
                matches_encontrados.append({
                    'id': row['id'],
                    'fc_id_atual': row['fc_id'],
                    'fc_id_novo': fc_escolhida['fc_id'],
                    'cod_fc': cod_fc,
                    'rubrica': rubrica,
                    'valor_rubrica_vinculo': valor_rubrica_vinculo,
                    'valor_fc': fc_escolhida['valor_unitario'],
                    'caracteristica': fc_escolhida['caracteristica'],
                    'tipo_match': 'NORMAL_UNICO'
                })
                print(f"        MATCH único: FC {fc_escolhida['fc_id']}")
                continue
            
            # Se tem múltiplas, tenta por valor
            melhor_fc = None
            melhor_diferenca = float('inf')
            
            for _, fc in fcs_candidatos.iterrows():
                if fc['valor_unitario'] and valor_rubrica_vinculo:
                    diferenca = abs(fc['valor_unitario'] - valor_rubrica_vinculo)
                    if diferenca < melhor_diferenca:
                        melhor_fc = fc
                        melhor_diferenca = diferenca
            
            if melhor_fc is not None:
                matches_encontrados.append({
                    'id': row['id'],
                    'fc_id_atual': row['fc_id'],
                    'fc_id_novo': melhor_fc['fc_id'],
                    'cod_fc': cod_fc,
                    'rubrica': rubrica,
                    'valor_rubrica_vinculo': valor_rubrica_vinculo,
                    'valor_fc': melhor_fc['valor_unitario'],
                    'caracteristica': melhor_fc['caracteristica'],
                    'tipo_match': 'NORMAL_MULTIPLO_VALOR'
                })
                print(f"        MATCH por valor: FC {melhor_fc['fc_id']}")
            else:
                # Usa a primeira disponível
                fc_escolhida = fcs_candidatos.iloc[0]
                matches_encontrados.append({
                    'id': row['id'],
                    'fc_id_atual': row['fc_id'],
                    'fc_id_novo': fc_escolhida['fc_id'],
                    'cod_fc': cod_fc,
                    'rubrica': rubrica,
                    'valor_rubrica_vinculo': valor_rubrica_vinculo,
                    'valor_fc': fc_escolhida['valor_unitario'],
                    'caracteristica': fc_escolhida['caracteristica'],
                    'tipo_match': 'NORMAL_MULTIPLO_PRIMEIRO'
                })
                print(f"        MATCH primeira opção: FC {fc_escolhida['fc_id']}")
        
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
            for tipo, count in sorted(tipos_match.items()):
                print(f"  {tipo}: {count} matches")
        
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
        
        automaticos = sum(1 for match in matches_encontrados if match['tipo_match'] == 'COD_FC_ZERO_AUTOMATICO')
        normais = total_updates - automaticos
        
        print(f"  Por matching: {normais}")
        
        if confirmar:
            resposta = input(f"\nConfirma a atualização de {total_updates} registros? (s/N): ")
            if resposta.lower() not in ['s', 'sim', 'y', 'yes']:
                print("Atualização cancelada pelo usuário")
                return False
        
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
                
                if (i + 1) % 100 == 0:
                    db.session.commit()
                    print(f"    Commit realizado após {i+1} atualizações")
                
            except Exception as e:
                erros += 1
                print(f"    Erro ao atualizar ID {match['id']}: {e}")
                continue
        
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
        
        print(f"=== SCRIPT DE MATCHING FC_ID (NOVA LÓGICA) ===")
        print("=" * 60)
        
        # 1. Obtém mês/ano atual
        mes_atual, ano_atual = obter_referencia_mes_atual()
        
        if not mes_atual or not ano_atual:
            print("Falha ao obter referência!")
            return False
        
        # 2. Busca detalhes da base
        df_detalhes = buscar_detalhes_da_base(mes_atual, ano_atual)
        
        if df_detalhes is None or df_detalhes.empty:
            print("Falha ao buscar detalhes da base!")
            return False
        
        # 3. Busca base FCs (para casos especiais)
        df_base = buscar_base_fcs(mes_atual, ano_atual)
        
        if df_base is None:
            print("Aviso: Falha ao buscar base FCs (casos especiais podem não funcionar)")
            df_base = pd.DataFrame()
        
        # 4. Busca dados da tabela de servidores
        df_servidores = buscar_dados_sistema_fcs_servidores()
        
        if df_servidores is None:
            print("Falha ao buscar dados servidores!")
            return False
        
        # 5. Busca FCs ramificado
        df_fcs = buscar_fcs_ramificado()
        
        if df_fcs is None:
            print("Falha ao buscar FCs!")
            return False
        
        # 6. Executa matching
        matches_encontrados, sem_match = encontrar_fc_id_por_matching_novo(
            df_servidores, df_detalhes, df_fcs, df_base
        )
        
        if not matches_encontrados:
            print("Nenhum match encontrado!")
            return False

        # 7. Atualiza
        atualizar_fc_ids(matches_encontrados, confirmar=False)

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    executar_identificacao_fc_id()