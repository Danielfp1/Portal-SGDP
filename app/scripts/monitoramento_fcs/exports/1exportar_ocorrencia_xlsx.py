# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para extrair e processar dados da tabela SGDP_OCORRENCIAS, 
   transformando o campo 'detalhes' em colunas separadas e exportando para Excel.
   Inclui funcionalidade para preencher cod_fc usando arquivo de categorização."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import re
import codecs
import json
import pandas as pd
from datetime import datetime, date
from sqlalchemy import text
from calendar import monthrange


try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Funções de Decodificação e Parsing
# =================================================================================================================================================================

def decodificar_unicode(texto):
    """
    Decodifica caracteres unicode de forma simplificada.
    """
    if not texto or not isinstance(texto, str):
        return str(texto) if texto else ""
    
    try:
        return codecs.decode(texto, 'unicode_escape')
    except:
        # Fallback manual se der erro
        substituicoes = {
            '\u00e7': 'ç', '\u00e3': 'ã', '\u00e1': 'á', '\u00e9': 'é',
            '\u00ed': 'í', '\u00f3': 'ó', '\u00fa': 'ú', '\u00e0': 'à',
            '\u00ea': 'ê', '\u00f4': 'ô', '\u00e2': 'â', '\u00fc': 'ü',
            '\u00c7': 'Ç', '\u00c3': 'Ã', '\u00c1': 'Á', '\u00c9': 'É',
            '\u00cd': 'Í', '\u00d3': 'Ó', '\u00da': 'Ú', '\u00f5': 'õ',
            '\u00d5': 'Õ', '\u00f1': 'ñ', '\u00d1': 'Ñ'
        }
        
        texto_resultado = texto
        for unicode_char, char_normal in substituicoes.items():
            texto_resultado = texto_resultado.replace(unicode_char, char_normal)
        
        return texto_resultado

def extrair_dados_detalhes(detalhes_texto):
    """
    Extrai dados estruturados da string de detalhes.
    """
    if not detalhes_texto:
        return {}
    
    # Remove aspas externas se existirem
    detalhes_limpo = detalhes_texto.strip()
    if detalhes_limpo.startswith('"') and detalhes_limpo.endswith('"'):
        detalhes_limpo = detalhes_limpo[1:-1]
    
    # Decodifica unicode
    detalhes_decodificado = decodificar_unicode(detalhes_limpo)
    
    dados = {}
    
    try:
        # Divide por | e processa cada campo
        campos = detalhes_decodificado.split('|')
        
        for campo in campos:
            campo = campo.strip()
            if ':' in campo:
                chave, valor = campo.split(':', 1)
                chave = chave.strip()
                valor = valor.strip()
                
                # Remove aspas do valor se existirem
                if valor.startswith('"') and valor.endswith('"'):
                    valor = valor[1:-1]
                
                dados[chave] = valor
        
        return dados
        
    except Exception as e:
        print(f"Erro ao extrair dados de '{detalhes_texto[:100]}...': {e}")
        return {}

def limpar_valor(valor):
    """
    Limpa e padroniza valores extraídos.
    """
    if valor is None:
        return ""
    
    valor_str = str(valor).strip()
    
    # Remove aspas extras
    if valor_str.startswith('"') and valor_str.endswith('"'):
        valor_str = valor_str[1:-1]
    
    return valor_str

# =================================================================================================================================================================
# Função para Carregar Arquivo de Categorização
# =================================================================================================================================================================

def carregar_arquivo_categorizacao(caminho_arquivo=r"C:\Users\70462036103\Documents\dados_fcs\fc_categorizado.xlsx"):
    """
    Carrega o arquivo de categorização de funções comissionadas.
    
    Args:
        caminho_arquivo (str): Caminho para o arquivo fc_categorizado.xlsx
        
    Returns:
        dict: Dicionário mapeando tipo_de_ocorrencia -> cod_fc
    """
    try:
        print(f"Carregando arquivo de categorização: {caminho_arquivo}")
        
        # Verifica se o arquivo existe
        if not os.path.exists(caminho_arquivo):
            print(f"AVISO: Arquivo {caminho_arquivo} não encontrado!")
            print("Continuando sem preenchimento automático de cod_fc...")
            return {}
        
        # Carrega o arquivo Excel
        df_categorizacao = pd.read_excel(caminho_arquivo)
        
        # Verifica se as colunas necessárias existem
        colunas_necessarias = ['tipo_de_ocorrencia', 'cod_fc']
        colunas_faltantes = [col for col in colunas_necessarias if col not in df_categorizacao.columns]
        
        if colunas_faltantes:
            print(f"ERRO: Colunas faltantes no arquivo: {colunas_faltantes}")
            print(f"Colunas disponíveis: {list(df_categorizacao.columns)}")
            return {}
        
        # Remove linhas com valores nulos nas colunas chave
        df_categorizacao = df_categorizacao.dropna(subset=['tipo_de_ocorrencia', 'cod_fc'])
        
        # Cria o dicionário de mapeamento
        mapeamento = {}
        for _, row in df_categorizacao.iterrows():
            tipo_ocorrencia = str(row['tipo_de_ocorrencia']).strip()
            cod_fc = str(row['cod_fc']).strip()
            
            if tipo_ocorrencia and cod_fc:
                mapeamento[tipo_ocorrencia] = cod_fc
        
        print(f"Arquivo carregado com sucesso!")
        print(f"  - Total de registros: {len(df_categorizacao)}")
        print(f"  - Mapeamentos válidos: {len(mapeamento)}")
        print(f"  - Tipos de ocorrência mapeados:")
        
        for tipo_ocorrencia in sorted(mapeamento.keys())[:10]:  # Mostra apenas os primeiros 10
            print(f"    - {tipo_ocorrencia} -> {mapeamento[tipo_ocorrencia]}")
        
        if len(mapeamento) > 10:
            print(f"    ... e mais {len(mapeamento) - 10} mapeamentos")
        
        return mapeamento
        
    except Exception as e:
        print(f"Erro ao carregar arquivo de categorização: {e}")
        return {}

def preencher_cod_fc_faltantes(dados_processados, mapeamento_fc):
    """
    Preenche valores em branco da coluna detalhes_cod_fc usando o mapeamento.
    
    Args:
        dados_processados (list): Lista de dicionários com os dados processados
        mapeamento_fc (dict): Dicionário mapeando tipo_de_ocorrencia -> cod_fc
        
    Returns:
        tuple: (dados_atualizados, estatisticas_preenchimento)
    """
    if not mapeamento_fc:
        print("Nenhum mapeamento de categorização disponível.")
        return dados_processados, {}
    
    print("\n=== PREENCHENDO CÓDIGOS FC FALTANTES ===")
    
    total_registros = len(dados_processados)
    registros_com_cod_fc_original = 0
    registros_sem_cod_fc = 0
    registros_preenchidos = 0
    registros_nao_encontrados = 0
    
    # Verifica se a coluna detalhe_cod_fc existe
    coluna_cod_fc = 'detalhe_cod_fc'
    tem_coluna_cod_fc = any(coluna_cod_fc in registro for registro in dados_processados)
    
    if not tem_coluna_cod_fc:
        print(f"Coluna '{coluna_cod_fc}' não encontrada nos dados. Criando coluna...")
        for registro in dados_processados:
            registro[coluna_cod_fc] = ""
    
    tipos_nao_encontrados = set()
    
    for i, registro in enumerate(dados_processados):
        if i % 1000 == 0 and i > 0:
            print(f"  Processando registro {i}/{total_registros}")
        
        cod_fc_atual = registro.get(coluna_cod_fc, "")
        tipo_ocorrencia = registro.get('tipo_de_ocorrencia', "")
        
        # Conta registros que já têm cod_fc
        if cod_fc_atual and cod_fc_atual.strip():
            registros_com_cod_fc_original += 1
            continue
        
        # Registros sem cod_fc
        registros_sem_cod_fc += 1
        
        # Tenta encontrar no mapeamento
        if tipo_ocorrencia and tipo_ocorrencia.strip():
            tipo_ocorrencia_limpo = tipo_ocorrencia.strip()
            
            # Busca exata primeiro
            if tipo_ocorrencia_limpo in mapeamento_fc:
                registro[coluna_cod_fc] = mapeamento_fc[tipo_ocorrencia_limpo]
                registros_preenchidos += 1
                continue
            
            # Busca parcial (case-insensitive)
            encontrado = False
            for tipo_mapeado, cod_fc in mapeamento_fc.items():
                if (tipo_ocorrencia_limpo.lower() in tipo_mapeado.lower() or 
                    tipo_mapeado.lower() in tipo_ocorrencia_limpo.lower()):
                    registro[coluna_cod_fc] = cod_fc
                    registros_preenchidos += 1
                    encontrado = True
                    break
            
            if not encontrado:
                tipos_nao_encontrados.add(tipo_ocorrencia_limpo)
                registros_nao_encontrados += 1
        else:
            registros_nao_encontrados += 1
    
    # Estatísticas do preenchimento
    estatisticas = {
        'total_registros': total_registros,
        'registros_com_cod_fc_original': registros_com_cod_fc_original,
        'registros_sem_cod_fc': registros_sem_cod_fc,
        'registros_preenchidos': registros_preenchidos,
        'registros_nao_encontrados': registros_nao_encontrados,
        'tipos_nao_encontrados': list(tipos_nao_encontrados)
    }
    
    # Relatório
    print(f"\n=== RELATÓRIO DE PREENCHIMENTO ===")
    print(f"Total de registros: {total_registros}")
    print(f"Registros com cod_fc original: {registros_com_cod_fc_original}")
    print(f"Registros sem cod_fc: {registros_sem_cod_fc}")
    print(f"Registros preenchidos: {registros_preenchidos}")
    print(f"Registros não encontrados: {registros_nao_encontrados}")
    
    if registros_sem_cod_fc > 0:
        percentual_preenchido = (registros_preenchidos / registros_sem_cod_fc) * 100
        print(f"Percentual de preenchimento: {percentual_preenchido:.1f}%")
    
    if tipos_nao_encontrados:
        print(f"\nTipos de ocorrência não encontrados no mapeamento ({len(tipos_nao_encontrados)}):")
        for tipo in sorted(tipos_nao_encontrados)[:10]:  # Mostra apenas os primeiros 10
            print(f"  - {tipo}")
        if len(tipos_nao_encontrados) > 10:
            print(f"  ... e mais {len(tipos_nao_encontrados) - 10} tipos")
    
    return dados_processados, estatisticas

# =================================================================================================================================================================
# Função Principal de Extração (Atualizada)
# =================================================================================================================================================================

def extrair_dados_ocorrencias(usar_categorizacao=True, caminho_categorizacao=r"C:\Users\70462036103\Documents\dados_fcs\fc_categorizado.xlsx"):
    """
    Extrai dados da tabela SGDP_OCORRENCIAS e processa os detalhes.
    
    Args:
        usar_categorizacao (bool): Se deve usar o arquivo de categorização
        caminho_categorizacao (str): Caminho para o arquivo de categorização
    """
    print("=== EXTRAINDO DADOS DA TABELA SGDP_OCORRENCIAS ===")
    
    try:

        data_atual = datetime.now()
        mes_atual = data_atual.month
        ano_atual = data_atual.year

        # Primeiro dia do mês
        primeiro_dia = date(ano_atual, mes_atual, 1)
        
        # Último dia do mês
        ultimo_dia_numero = monthrange(ano_atual, mes_atual)[1]
        ultimo_dia = date(ano_atual, mes_atual, ultimo_dia_numero)
        # Carrega arquivo de categorização se solicitado
        mapeamento_fc = {}
        if usar_categorizacao:
            mapeamento_fc = carregar_arquivo_categorizacao(caminho_categorizacao)
        
        # Query principal para buscar os dados
        query_ocorrencias = text("""
            SELECT 
                vinculo_id,
                identificador,
                rubrica,
                tipo_de_ocorrencia,
                data_de_inicio,
                data_de_termino,
                data_de_invalidacao,
                detalhes
            FROM SGDP_OCORRENCIAS 
            WHERE detalhes IS NOT NULL
            AND (
                data_de_termino IS NULL
                OR (
                    data_de_termino >= :primeiro_dia
                )
            )
            AND data_de_inicio <= :ultimo_dia
            AND data_de_invalidacao IS NULL
            ORDER BY vinculo_id, identificador
        """)
        
        print("Executando query para buscar ocorrências...")
        resultados = db.session.execute(query_ocorrencias, {
            'primeiro_dia': primeiro_dia,
            'ultimo_dia': ultimo_dia
        }).fetchall()
        print(f"Encontrados {len(resultados)} registros com detalhes")
        
        if not resultados:
            print("Nenhum registro encontrado!")
            return None, {}
        
        # Lista para armazenar os dados processados
        dados_processados = []
        
        # Conjunto para coletar todas as chaves únicas dos detalhes
        todas_chaves_detalhes = set()
        
        print("\nProcessando registros...")
        
        # Primeira passada: coletar todas as chaves possíveis
        print("Primeira passada: coletando chaves dos detalhes...")
        for i, registro in enumerate(resultados):
            if i % 1000 == 0:
                print(f"  Analisando registro {i+1}/{len(resultados)}")
            
            dados_detalhes = extrair_dados_detalhes(registro.detalhes)
            todas_chaves_detalhes.update(dados_detalhes.keys())
        
        print(f"Encontradas {len(todas_chaves_detalhes)} chaves únicas nos detalhes:")
        for chave in sorted(todas_chaves_detalhes):
            print(f"  - {chave}")
        
        # Segunda passada: processar todos os registros
        print("\nSegunda passada: processando todos os registros...")
        for i, registro in enumerate(resultados):
            if i % 1000 == 0:
                print(f"  Processando registro {i+1}/{len(resultados)}")
            
            # Dados básicos da tabela
            linha_dados = {
                'vinculo_id': registro.vinculo_id,
                'identificador': registro.identificador,
                'rubrica': registro.rubrica,
                'tipo_de_ocorrencia': registro.tipo_de_ocorrencia,
                'data_de_inicio': registro.data_de_inicio,
                'data_de_termino': registro.data_de_termino,
                'data_de_invalidacao': registro.data_de_invalidacao
            }
            
            # Extrai dados dos detalhes
            dados_detalhes = extrair_dados_detalhes(registro.detalhes)
            
            # Adiciona todas as chaves dos detalhes como colunas
            for chave in todas_chaves_detalhes:
                valor = dados_detalhes.get(chave, "")
                linha_dados[f"detalhe_{chave}"] = limpar_valor(valor)
            
            # Adiciona o campo detalhes original para referência
            linha_dados['detalhes_original'] = registro.detalhes
            
            dados_processados.append(linha_dados)
        
        print(f"Processamento concluído! {len(dados_processados)} registros processados")
        
        # Preenche códigos FC faltantes se solicitado
        estatisticas_preenchimento = {}
        if usar_categorizacao and mapeamento_fc:
            dados_processados, estatisticas_preenchimento = preencher_cod_fc_faltantes(
                dados_processados, mapeamento_fc
            )
        
        return dados_processados, estatisticas_preenchimento
        
    except Exception as e:
        print(f"Erro ao extrair dados: {e}")
        return None, {}

# =================================================================================================================================================================
# Função de Exportação para Excel (Atualizada)
# =================================================================================================================================================================

def exportar_para_excel(dados, estatisticas_preenchimento=None, nome_arquivo=None):
    """
    Exporta os dados processados para um arquivo Excel.
    """
    if not dados:
        print("Nenhum dado para exportar!")
        return False
    
    try:
        # Define nome do arquivo se não fornecido
        if not nome_arquivo:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            nome_arquivo = f"sgdp_ocorrencias_detalhes_{timestamp}.xlsx"
        
        print(f"\nExportando dados para: {nome_arquivo}")
        
        # Cria DataFrame
        df = pd.DataFrame(dados)
        
        print(f"DataFrame criado com {len(df)} linhas e {len(df.columns)} colunas")
        print("Colunas disponíveis:")
        for i, col in enumerate(df.columns):
            print(f"  {i+1:2d}. {col}")
        
        # Reordena colunas para colocar as principais primeiro
        colunas_principais = [
            'vinculo_id', 'identificador', 'rubrica', 'tipo_de_ocorrencia',
            'data_de_inicio', 'data_de_termino', 'data_de_invalidacao'
        ]
        
        colunas_detalhes = [col for col in df.columns if col.startswith('detalhe_')]
        colunas_detalhes.sort()  # Ordena alfabeticamente
        
        outras_colunas = [col for col in df.columns 
                         if col not in colunas_principais and not col.startswith('detalhe_')]
        
        ordem_colunas = colunas_principais + colunas_detalhes + outras_colunas
        df = df.reindex(columns=ordem_colunas)
        
        # Cria o arquivo Excel com formatação
        with pd.ExcelWriter(nome_arquivo, engine='openpyxl') as writer:
            # Aba principal com todos os dados
            df.to_excel(writer, sheet_name='Dados_Completos', index=False)
            
            # Aba com resumo das colunas de detalhes
            colunas_info = []
            for col in colunas_detalhes:
                valores_unicos = df[col].dropna().nunique()
                valores_nao_vazios = df[col].notna().sum()
                colunas_info.append({
                    'Coluna': col,
                    'Valores_Nao_Vazios': valores_nao_vazios,
                    'Valores_Unicos': valores_unicos,
                    'Percentual_Preenchido': round((valores_nao_vazios / len(df)) * 100, 2)
                })
            
            df_resumo = pd.DataFrame(colunas_info)
            df_resumo.to_excel(writer, sheet_name='Resumo_Colunas', index=False)
            
            # Aba com estatísticas gerais
            estatisticas = {
                'Métrica': [
                    'Total de Registros',
                    'Total de Colunas',
                    'Colunas de Detalhes',
                    'Registros com Detalhes',
                    'Vínculos Únicos',
                    'Tipos de Ocorrência Únicos'
                ],
                'Valor': [
                    len(df),
                    len(df.columns),
                    len(colunas_detalhes),
                    df['detalhes_original'].notna().sum(),
                    df['vinculo_id'].nunique(),
                    df['tipo_de_ocorrencia'].nunique()
                ]
            }
            
            # Adiciona estatísticas de preenchimento se disponíveis
            if estatisticas_preenchimento:
                estatisticas['Métrica'].extend([
                    '--- PREENCHIMENTO COD_FC ---',
                    'Registros com cod_fc original',
                    'Registros sem cod_fc',
                    'Registros preenchidos automaticamente',
                    'Registros não encontrados',
                    'Percentual de preenchimento'
                ])
                
                total_sem_fc = estatisticas_preenchimento.get('registros_sem_cod_fc', 0)
                preenchidos = estatisticas_preenchimento.get('registros_preenchidos', 0)
                percentual = (preenchidos / total_sem_fc * 100) if total_sem_fc > 0 else 0
                
                estatisticas['Valor'].extend([
                    '---',
                    estatisticas_preenchimento.get('registros_com_cod_fc_original', 0),
                    total_sem_fc,
                    preenchidos,
                    estatisticas_preenchimento.get('registros_nao_encontrados', 0),
                    f"{percentual:.1f}%"
                ])
            
            df_stats = pd.DataFrame(estatisticas)
            df_stats.to_excel(writer, sheet_name='Estatisticas', index=False)
            
            # Aba com tipos não encontrados (se houver)
            if (estatisticas_preenchimento and 
                estatisticas_preenchimento.get('tipos_nao_encontrados')):
                
                tipos_nao_encontrados = estatisticas_preenchimento['tipos_nao_encontrados']
                df_nao_encontrados = pd.DataFrame({
                    'Tipo_de_Ocorrencia_Nao_Encontrado': tipos_nao_encontrados
                })
                df_nao_encontrados.to_excel(writer, sheet_name='Tipos_Nao_Encontrados', index=False)
        
        print(f"Arquivo Excel criado com sucesso: {nome_arquivo}")
        print(f"  - Aba 'Dados_Completos': {len(df)} registros")
        print(f"  - Aba 'Resumo_Colunas': {len(colunas_detalhes)} colunas de detalhes")
        print(f"  - Aba 'Estatisticas': Métricas gerais")
        
        if (estatisticas_preenchimento and 
            estatisticas_preenchimento.get('tipos_nao_encontrados')):
            print(f"  - Aba 'Tipos_Nao_Encontrados': Tipos não mapeados")
        
        return True
        
    except Exception as e:
        print(f"Erro ao exportar para Excel: {e}")
        return False

# =================================================================================================================================================================
# Função Principal (Atualizada)
# =================================================================================================================================================================

def executar_extracao_completa(usar_categorizacao=True, caminho_categorizacao=r"C:\Users\70462036103\Documents\dados_fcs\fc_categorizado.xlsx"):
    """
    Executa todo o processo de extração e exportação.
    
    Args:
        usar_categorizacao (bool): Se deve usar o arquivo de categorização
        caminho_categorizacao (str): Caminho para o arquivo de categorização
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO DE EXTRAÇÃO DE DETALHES SGDP_OCORRENCIAS ===\n")
        
        # Extração dos dados
        print("1. Extraindo dados da tabela...")
        dados, estatisticas_preenchimento = extrair_dados_ocorrencias(
            usar_categorizacao, caminho_categorizacao
        )
        
        if not dados:
            print("Falha na extração dos dados!")
            return False
        
        # Exportação para Excel
        print("\n2. Exportando para Excel...")
        sucesso = exportar_para_excel(dados, estatisticas_preenchimento)
        
        if sucesso:
            print("\n=== PROCESSO CONCLUÍDO COM SUCESSO ===")
            return True
        else:
            print("\n=== PROCESSO CONCLUÍDO COM ERROS ===")
            return False

# =================================================================================================================================================================
# Função para Exportação Customizada (Atualizada)
# =================================================================================================================================================================

def exportar_com_filtros(filtro_tipo_ocorrencia=None, filtro_grupo=None, nome_arquivo=None, 
                        usar_categorizacao=True, caminho_categorizacao=r"C:\Users\70462036103\Documents\dados_fcs\fc_categorizado.xlsx"):
    """
    Exporta dados com filtros específicos.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== EXTRAÇÃO COM FILTROS ===")
        
        try:
            # Carrega arquivo de categorização se solicitado
            mapeamento_fc = {}
            if usar_categorizacao:
                mapeamento_fc = carregar_arquivo_categorizacao(caminho_categorizacao)
            
            # Query com filtros
            where_clauses = ["detalhes IS NOT NULL", "detalhes != ''", "detalhes != 'null'"]
            params = {}
            
            if filtro_tipo_ocorrencia:
                where_clauses.append("tipo_de_ocorrencia LIKE :tipo_ocorrencia")
                params['tipo_ocorrencia'] = f"%{filtro_tipo_ocorrencia}%"
            
            if filtro_grupo:
                where_clauses.append("grupo_de_ocorrencia LIKE :grupo")
                params['grupo'] = f"%{filtro_grupo}%"
            
            where_sql = " AND ".join(where_clauses)
            
            query_filtrada = text(f"""
                SELECT 
                    vinculo_id,
                    identificador,
                    rubrica,
                    tipo_de_ocorrencia,
                    data_de_inicio,
                    data_de_termino,
                    data_de_invalidacao,
                    detalhes
                FROM SGDP_OCORRENCIAS 
                WHERE {where_sql}
                ORDER BY vinculo_id, identificador
            """)
            
            print(f"Aplicando filtros:")
            if filtro_tipo_ocorrencia:
                print(f"  - Tipo de ocorrência contém: '{filtro_tipo_ocorrencia}'")
            if filtro_grupo:
                print(f"  - Grupo contém: '{filtro_grupo}'")
            
            resultados = db.session.execute(query_filtrada, params).fetchall()
            print(f"Encontrados {len(resultados)} registros com os filtros aplicados")
            
            if not resultados:
                print("Nenhum registro encontrado com os filtros!")
                return False
            
            # Processa os dados (mesmo código da função principal)
            dados_processados = []
            todas_chaves_detalhes = set()
            
            # Coleta chaves
            for registro in resultados:
                dados_detalhes = extrair_dados_detalhes(registro.detalhes)
                todas_chaves_detalhes.update(dados_detalhes.keys())
            
            # Processa registros
            for registro in resultados:
                linha_dados = {
                    'vinculo_id': registro.vinculo_id,
                    'identificador': registro.identificador,
                    'rubrica': registro.rubrica,
                    'tipo_de_ocorrencia': registro.tipo_de_ocorrencia,
                    'data_de_inicio': registro.data_de_inicio,
                    'data_de_termino': registro.data_de_termino,
                    'data_de_invalidacao': registro.data_de_invalidacao
                }
                
                dados_detalhes = extrair_dados_detalhes(registro.detalhes)
                
                for chave in todas_chaves_detalhes:
                    valor = dados_detalhes.get(chave, "")
                    linha_dados[f"detalhe_{chave}"] = limpar_valor(valor)
                
                linha_dados['detalhes_original'] = registro.detalhes
                dados_processados.append(linha_dados)
            
            # Preenche códigos FC faltantes se solicitado
            estatisticas_preenchimento = {}
            if usar_categorizacao and mapeamento_fc:
                dados_processados, estatisticas_preenchimento = preencher_cod_fc_faltantes(
                    dados_processados, mapeamento_fc
                )
            
            # Exporta
            if not nome_arquivo:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filtro_nome = ""
                if filtro_tipo_ocorrencia:
                    filtro_nome += f"_{filtro_tipo_ocorrencia.replace(' ', '_')}"
                if filtro_grupo:
                    filtro_nome += f"_{filtro_grupo.replace(' ', '_')}"
                nome_arquivo = f"sgdp_ocorrencias_filtrado{filtro_nome}_{timestamp}.xlsx"
            
            return exportar_para_excel(dados_processados, estatisticas_preenchimento, nome_arquivo)
            
        except Exception as e:
            print(f"Erro na extração com filtros: {e}")
            return False

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    # Execução padrão - todos os registros com categorização
    executar_extracao_completa(usar_categorizacao=True)
    
    # Exemplos de uso:
    # executar_extracao_completa(usar_categorizacao=False)  # Sem categorização
    # executar_extracao_completa(usar_categorizacao=True, caminho_categorizacao="meu_arquivo.xlsx")
    # exportar_com_filtros(filtro_tipo_ocorrencia="Função Comissionada", usar_categorizacao=True)