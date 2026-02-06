# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular valores nulos/vazios de cod_tipo_ocorrencia na tabela SGDP_SISTEMA_DE_FCS_GERAL 
   usando dados do arquivo sgdp_ocorrencias_detalhes.xlsx."""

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

caminho_arquivo = r"C:\Users\70462036103\Documents\dados_fcs\sgdp_ocorrencias_detalhes.xlsx"
planilha = "Dados_Completos"

# =================================================================================================================================================================
# Funções de Normalização
# =================================================================================================================================================================

def normalizar_valor(valor):
    """
    Normaliza valores para comparação consistente.
    """
    if valor is None or valor == '' or str(valor).lower() in ['nan', 'none']:
        return None
    
    try:
        # Se é um número, normaliza removendo .0 desnecessário
        valor_float = float(valor)
        if valor_float.is_integer():
            return str(int(valor_float))
        else:
            return str(valor_float)
    except (ValueError, TypeError):
        # Se não é número, retorna como string limpa
        return str(valor).strip()

# =================================================================================================================================================================
# Funções de Análise
# =================================================================================================================================================================

def analisar_tabela_geral():
    """
    Analisa a tabela SGDP_SISTEMA_DE_FCS_GERAL para entender os dados.
    """
    try:
        print("=== ANÁLISE: TABELA SGDP_SISTEMA_DE_FCS_GERAL ===")
        
        # 1. Estatísticas gerais (corrigidas para tratar '' como nulo)
        query_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(CASE WHEN cod_tipo_ocorrencia IS NOT NULL AND cod_tipo_ocorrencia != '' THEN 1 END) as cod_tipo_preenchidos,
                COUNT(CASE WHEN cod_tipo_ocorrencia IS NULL OR cod_tipo_ocorrencia = '' THEN 1 END) as cod_tipo_vazios,
                COUNT(DISTINCT CASE WHEN cod_tipo_ocorrencia IS NOT NULL AND cod_tipo_ocorrencia != '' THEN cod_tipo_ocorrencia END) as cod_tipo_unicos
            FROM SGDP_SISTEMA_DE_FCS_GERAL
        """)
        
        stats = db.session.execute(query_stats).first()
        
        print(f"Estatísticas gerais:")
        print(f"  - Total de registros: {stats.total_registros}")
        print(f"  - cod_tipo_ocorrencia preenchidos: {stats.cod_tipo_preenchidos}")
        print(f"  - cod_tipo_ocorrencia vazios (NULL ou ''): {stats.cod_tipo_vazios}")
        print(f"  - cod_tipo_ocorrencia únicos: {stats.cod_tipo_unicos}")
        print(f"  - Percentual vazio: {(stats.cod_tipo_vazios / stats.total_registros * 100):.1f}%")
        
        # 2. Verificar tipos específicos de valores vazios
        query_tipos_vazios = text("""
            SELECT 
                COUNT(CASE WHEN cod_tipo_ocorrencia IS NULL THEN 1 END) as nulls,
                COUNT(CASE WHEN cod_tipo_ocorrencia = '' THEN 1 END) as strings_vazias,
                COUNT(CASE WHEN cod_tipo_ocorrencia = ' ' THEN 1 END) as espacos
            FROM SGDP_SISTEMA_DE_FCS_GERAL
        """)
        
        tipos_vazios = db.session.execute(query_tipos_vazios).first()
        print(f"\nTipos de valores vazios:")
        print(f"  - NULL: {tipos_vazios.nulls}")
        print(f"  - String vazia (''): {tipos_vazios.strings_vazias}")
        print(f"  - Apenas espaços (' '): {tipos_vazios.espacos}")
        
        # 3. Estrutura da tabela (colunas relevantes)
        query_colunas = text("""
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = 'SGDP_SISTEMA_DE_FCS_GERAL'
            ORDER BY ORDINAL_POSITION
        """)
        
        colunas = db.session.execute(query_colunas).fetchall()
        print(f"\nColunas da tabela ({len(colunas)}):")
        for coluna in colunas:
            print(f"  - {coluna.COLUMN_NAME}: {coluna.DATA_TYPE} (NULL: {coluna.IS_NULLABLE})")
        
        # 4. Exemplos de registros com cod_tipo_ocorrencia vazio
        query_vazios = text("""
            SELECT TOP 10 
                id, descricao, lotacao, simbolo, tabela_origem, cod_tipo_ocorrencia,
                LEN(ISNULL(cod_tipo_ocorrencia, '')) as tamanho_cod_tipo
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE cod_tipo_ocorrencia IS NULL OR cod_tipo_ocorrencia = '' OR LTRIM(RTRIM(cod_tipo_ocorrencia)) = ''
            ORDER BY id
        """)
        
        registros_vazios = db.session.execute(query_vazios).fetchall()
        print(f"\nExemplos de registros com cod_tipo_ocorrencia vazio (primeiros 10):")
        for i, reg in enumerate(registros_vazios):
            cod_tipo_repr = repr(reg.cod_tipo_ocorrencia)
            print(f"  {i+1:2d}. ID:{reg.id} | Desc:{reg.descricao[:40]}... | cod_tipo:{cod_tipo_repr} (len:{reg.tamanho_cod_tipo})")
        
        # 5. Exemplos de registros com cod_tipo_ocorrencia preenchido
        query_preenchidos = text("""
            SELECT TOP 10 
                id, descricao, simbolo, cod_tipo_ocorrencia
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE cod_tipo_ocorrencia IS NOT NULL AND cod_tipo_ocorrencia != '' AND LTRIM(RTRIM(cod_tipo_ocorrencia)) != ''
            ORDER BY id
        """)
        
        registros_preenchidos = db.session.execute(query_preenchidos).fetchall()
        print(f"\nExemplos de registros com cod_tipo_ocorrencia preenchido (primeiros 10):")
        for i, reg in enumerate(registros_preenchidos):
            print(f"  {i+1:2d}. ID:{reg.id} | Desc:{reg.descricao[:30]}... | cod_tipo:{reg.cod_tipo_ocorrencia}")
        
        return {
            'total_registros': stats.total_registros,
            'cod_tipo_vazios': stats.cod_tipo_vazios,
            'cod_tipo_preenchidos': stats.cod_tipo_preenchidos
        }
        
    except Exception as e:
        print(f"Erro ao analisar tabela geral: {e}")
        import traceback
        traceback.print_exc()
        return None

def analisar_arquivo_excel():
    """
    Analisa o arquivo Excel para entender os dados disponíveis.
    """
    try:
        print(f"\n=== ANÁLISE: ARQUIVO EXCEL ===")
        print(f"Arquivo: {caminho_arquivo}")
        
        if not os.path.exists(caminho_arquivo):
            print(f"ERRO: Arquivo não encontrado!")
            return None
        
        df = pd.read_excel(caminho_arquivo, sheet_name=planilha)
        print(f"Arquivo lido: {len(df)} registros, {len(df.columns)} colunas")
        
        # Colunas relevantes para mapeamento
        colunas_relevantes = [col for col in df.columns if any(palavra in col.lower() for palavra in 
                             ['tipo_ocorrencia', 'cod_tipo', 'vinculo', 'identificador', 'rubrica', 'fc', 'nome', 'simbolo'])]
        
        print(f"\nColunas relevantes encontradas ({len(colunas_relevantes)}):")
        for col in sorted(colunas_relevantes):
            valores_nao_nulos = df[col].notna().sum()
            valores_unicos = df[col].nunique()
            print(f"  - {col}: {valores_nao_nulos} não nulos, {valores_unicos} únicos")
        
        # Análise específica de tipo_de_ocorrencia
        if 'tipo_de_ocorrencia' in df.columns:
            print(f"\n=== ANÁLISE: tipo_de_ocorrencia ===")
            tipos_unicos = df['tipo_de_ocorrencia'].value_counts()
            print(f"Tipos de ocorrência únicos: {len(tipos_unicos)}")
            print(f"\nTipos mais comuns (top 15):")
            for tipo, quantidade in tipos_unicos.head(15).items():
                print(f"  - {tipo}: {quantidade} ocorrências")
        
        # Análise de colunas de identificação
        colunas_id = ['vinculo_id', 'identificador', 'detalhe_nome_fc', 'detalhe_simbolo']
        for col in colunas_id:
            if col in df.columns:
                print(f"\n=== ANÁLISE: {col} ===")
                valores_nao_nulos = df[col].notna().sum()
                valores_unicos = df[col].nunique()
                print(f"  - Total não nulos: {valores_nao_nulos}")
                print(f"  - Valores únicos: {valores_unicos}")
                
                if valores_nao_nulos > 0:
                    print(f"  - Exemplos (primeiros 5):")
                    exemplos = df[col].dropna().head(5)
                    for i, exemplo in enumerate(exemplos):
                        print(f"    {i+1}. {exemplo}")
        
        return df
        
    except Exception as e:
        print(f"Erro ao analisar arquivo Excel: {e}")
        import traceback
        traceback.print_exc()
        return None

# =================================================================================================================================================================
# Funções de Mapeamento
# =================================================================================================================================================================

def buscar_registros_sem_cod_tipo():
    """
    Busca registros da tabela geral que não têm cod_tipo_ocorrencia (NULL ou string vazia).
    """
    try:
        print(f"\n=== BUSCANDO REGISTROS SEM COD_TIPO_OCORRENCIA ===")
        
        query = text("""
            SELECT 
                id,
                descricao,
                lotacao,
                simbolo,
                tabela_origem,
                qtd_total,
                valor_unitario,
                valor_total,
                cod_tipo_ocorrencia
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE cod_tipo_ocorrencia IS NULL 
               OR cod_tipo_ocorrencia = '' 
               OR LTRIM(RTRIM(cod_tipo_ocorrencia)) = ''
            ORDER BY id
        """)
        
        registros = db.session.execute(query).fetchall()
        
        print(f"Encontrados {len(registros)} registros sem cod_tipo_ocorrencia")
        
        # Converte para lista de dicionários para facilitar o uso
        registros_dict = []
        for reg in registros:
            registros_dict.append({
                'id': reg.id,
                'descricao': reg.descricao,
                'lotacao': reg.lotacao,
                'simbolo': reg.simbolo,
                'tabela_origem': reg.tabela_origem,
                'qtd_total': reg.qtd_total,
                'valor_unitario': reg.valor_unitario,
                'valor_total': reg.valor_total,
                'cod_tipo_atual': reg.cod_tipo_ocorrencia
            })
        
        # Mostra alguns exemplos
        print(f"\nExemplos de registros sem cod_tipo_ocorrencia (primeiros 10):")
        for i, reg in enumerate(registros_dict[:10]):
            cod_tipo_repr = repr(reg['cod_tipo_atual'])
            print(f"  {i+1:2d}. ID:{reg['id']} | Desc:{reg['descricao'][:40]}... | Símbolo:{reg['simbolo']} | cod_tipo:{cod_tipo_repr}")
        
        return registros_dict
        
    except Exception as e:
        print(f"Erro ao buscar registros sem cod_tipo: {e}")
        import traceback
        traceback.print_exc()
        return []

def criar_mapeamento_excel_para_cod_tipo(df):
    """
    Cria mapeamento baseado nos dados do Excel para encontrar cod_tipo_ocorrencia.
    """
    try:
        print(f"\n=== CRIANDO MAPEAMENTO EXCEL -> COD_TIPO_OCORRENCIA ===")
        
        # Verifica colunas necessárias
        if 'tipo_de_ocorrencia' not in df.columns:
            print(f"ERRO: Coluna 'tipo_de_ocorrencia' não encontrada no Excel!")
            return {}
        
        # Filtra registros válidos
        df_valido = df[df['tipo_de_ocorrencia'].notna()].copy()
        print(f"Registros válidos no Excel: {len(df_valido)}")
        
        # Estratégias de mapeamento
        mapeamentos = {
            'por_simbolo': {},
            'por_nome': {},
            'por_descricao_parcial': {},
            'por_palavras_chave': {}
        }
        
        print("\n=== CRIANDO MAPEAMENTOS ===")
        
        # Estratégia 1: Mapeamento por símbolo exato
        if 'detalhe_simbolo' in df.columns:
            print("ESTRATÉGIA 1: Mapeamento por símbolo")
            for _, row in df_valido.iterrows():
                if pd.notna(row['detalhe_simbolo']):
                    simbolo = str(row['detalhe_simbolo']).strip()
                    tipo_ocorrencia = str(row['tipo_de_ocorrencia']).strip()
                    
                    if simbolo not in mapeamentos['por_simbolo']:
                        mapeamentos['por_simbolo'][simbolo] = {}
                    
                    if tipo_ocorrencia not in mapeamentos['por_simbolo'][simbolo]:
                        mapeamentos['por_simbolo'][simbolo][tipo_ocorrencia] = 0
                    mapeamentos['por_simbolo'][simbolo][tipo_ocorrencia] += 1
            
            print(f"  - Símbolos mapeados: {len(mapeamentos['por_simbolo'])}")
        
        # Estratégia 2: Mapeamento por nome/descrição
        if 'detalhe_nome_fc' in df.columns:
            print("ESTRATÉGIA 2: Mapeamento por nome")
            for _, row in df_valido.iterrows():
                if pd.notna(row['detalhe_nome_fc']):
                    nome = str(row['detalhe_nome_fc']).strip().lower()
                    tipo_ocorrencia = str(row['tipo_de_ocorrencia']).strip()
                    
                    if nome not in mapeamentos['por_nome']:
                        mapeamentos['por_nome'][nome] = {}
                    
                    if tipo_ocorrencia not in mapeamentos['por_nome'][nome]:
                        mapeamentos['por_nome'][nome][tipo_ocorrencia] = 0
                    mapeamentos['por_nome'][nome][tipo_ocorrencia] += 1
            
            print(f"  - Nomes mapeados: {len(mapeamentos['por_nome'])}")
        
        # Estratégia 3: Mapeamento por palavras-chave
        print("ESTRATÉGIA 3: Mapeamento por palavras-chave")
        for _, row in df_valido.iterrows():
            tipo_ocorrencia = str(row['tipo_de_ocorrencia']).strip()
            
            # Extrai palavras-chave do tipo de ocorrência
            palavras_chave = tipo_ocorrencia.lower().split()
            
            for palavra in palavras_chave:
                if len(palavra) > 3:  # Ignora palavras muito pequenas
                    if palavra not in mapeamentos['por_palavras_chave']:
                        mapeamentos['por_palavras_chave'][palavra] = {}
                    
                    if tipo_ocorrencia not in mapeamentos['por_palavras_chave'][palavra]:
                        mapeamentos['por_palavras_chave'][palavra][tipo_ocorrencia] = 0
                    mapeamentos['por_palavras_chave'][palavra][tipo_ocorrencia] += 1
        
        print(f"  - Palavras-chave mapeadas: {len(mapeamentos['por_palavras_chave'])}")
        
        # Mostra estatísticas dos mapeamentos
        print(f"\n=== ESTATÍSTICAS DOS MAPEAMENTOS ===")
        for estrategia, mapa in mapeamentos.items():
            print(f"  - {estrategia}: {len(mapa)} entradas")
        
        # Mostra alguns exemplos
        if mapeamentos['por_simbolo']:
            print(f"\nExemplos de mapeamento por símbolo (primeiros 5):")
            for i, (simbolo, tipos) in enumerate(list(mapeamentos['por_simbolo'].items())[:5]):
                tipo_mais_comum = max(tipos, key=tipos.get)
                print(f"  {i+1}. '{simbolo}' -> {tipo_mais_comum} ({tipos[tipo_mais_comum]} ocorrências)")
        
        if mapeamentos['por_palavras_chave']:
            print(f"\nPalavras-chave mais comuns (primeiros 10):")
            palavras_ordenadas = sorted(mapeamentos['por_palavras_chave'].items(), 
                                       key=lambda x: sum(x[1].values()), reverse=True)
            for i, (palavra, tipos) in enumerate(palavras_ordenadas[:10]):
                tipo_mais_comum = max(tipos, key=tipos.get)
                total_ocorrencias = sum(tipos.values())
                print(f"  {i+1:2d}. '{palavra}' -> {tipo_mais_comum} ({total_ocorrencias} total)")
        
        return {
            'mapeamentos': mapeamentos,
            'df_excel': df_valido
        }
        
    except Exception as e:
        print(f"Erro ao criar mapeamento: {e}")
        import traceback
        traceback.print_exc()
        return {}

def encontrar_cod_tipo_para_registro(registro, mapeamento_info):
    """
    Encontra cod_tipo_ocorrencia para um registro específico usando várias estratégias.
    """
    try:
        descricao = registro.get('descricao', '').lower()
        simbolo = registro.get('simbolo', '').strip()
        
        mapeamentos = mapeamento_info.get('mapeamentos', {})
        df_excel = mapeamento_info.get('df_excel')
        
        candidatos = {}  # {tipo_ocorrencia: score}
        
        # Estratégia 1: Busca direta por símbolo (peso máximo)
        if simbolo and simbolo in mapeamentos.get('por_simbolo', {}):
            print(f"    Match por símbolo: {simbolo}")
            for tipo, score in mapeamentos['por_simbolo'][simbolo].items():
                candidatos[tipo] = candidatos.get(tipo, 0) + score * 10  # Peso muito alto
        
        # Estratégia 2: Busca por nome/descrição exata
        if descricao and descricao in mapeamentos.get('por_nome', {}):
            print(f"    Match por nome exato")
            for tipo, score in mapeamentos['por_nome'][descricao].items():
                candidatos[tipo] = candidatos.get(tipo, 0) + score * 8  # Peso alto
        
        # Estratégia 3: Busca por palavras-chave na descrição
        palavras_descricao = descricao.split()
        for palavra in palavras_descricao:
            if len(palavra) > 3 and palavra in mapeamentos.get('por_palavras_chave', {}):
                print(f"    Match por palavra-chave: {palavra}")
                for tipo, score in mapeamentos['por_palavras_chave'][palavra].items():
                    candidatos[tipo] = candidatos.get(tipo, 0) + score * 2  # Peso médio
        
        # Estratégia 4: Busca por similaridade de texto (se não encontrou nada ainda)
        if len(candidatos) == 0 and df_excel is not None:
            print(f"    Tentando busca por similaridade...")
            for _, row_excel in df_excel.iterrows():
                # Verifica similaridade com nome_fc
                if 'detalhe_nome_fc' in row_excel and pd.notna(row_excel['detalhe_nome_fc']):
                    nome_excel = str(row_excel['detalhe_nome_fc']).lower()
                    
                    # Verifica se há palavras em comum
                    palavras_excel = set(nome_excel.split())
                    palavras_registro = set(descricao.split())
                    palavras_comuns = palavras_excel.intersection(palavras_registro)
                    
                    if len(palavras_comuns) >= 2:  # Pelo menos 2 palavras em comum
                        tipo = str(row_excel['tipo_de_ocorrencia']).strip()
                        score = len(palavras_comuns)
                        candidatos[tipo] = candidatos.get(tipo, 0) + score
                        print(f"    Similaridade encontrada: {len(palavras_comuns)} palavras comuns")
        
        # Retorna o candidato com maior score
        if candidatos:
            melhor_tipo = max(candidatos, key=candidatos.get)
            score = candidatos[melhor_tipo]
            return melhor_tipo, score
        
        return None, 0
        
    except Exception as e:
        print(f"Erro ao encontrar cod_tipo para registro: {e}")
        return None, 0

# =================================================================================================================================================================
# Função de Atualização
# =================================================================================================================================================================

def processar_atualizacao_cod_tipo(registros_sem_cod_tipo, mapeamento_info):
    """
    Processa a atualização dos registros sem cod_tipo_ocorrencia.
    """
    try:
        print(f"\n=== PROCESSANDO ATUALIZAÇÃO COD_TIPO_OCORRENCIA ===")
        
        if not registros_sem_cod_tipo:
            print("Nenhum registro para processar!")
            return False
        
        # Contadores
        total_registros = len(registros_sem_cod_tipo)
        encontrados = 0
        nao_encontrados = 0
        atualizados = 0
        erros = 0
        
        print(f"Processando {total_registros} registros...")
        print("="*80)
        
        # Processa cada registro
        for i, registro in enumerate(registros_sem_cod_tipo):
            try:
                print(f"\n[{i+1:4d}/{total_registros}] Processando registro ID: {registro['id']}")
                print(f"  Descrição: {registro['descricao'][:60]}...")
                print(f"  Símbolo: {registro['simbolo']}")
                print(f"  cod_tipo_atual: {repr(registro['cod_tipo_atual'])}")
                
                # Busca cod_tipo_ocorrencia
                tipo_encontrado, score = encontrar_cod_tipo_para_registro(registro, mapeamento_info)
                
                if tipo_encontrado and score > 0:
                    print(f"  ENCONTRADO: {tipo_encontrado} (score: {score})")
                    encontrados += 1
                    
                    # Atualiza no banco
                    query_update = text("""
                        UPDATE SGDP_SISTEMA_DE_FCS_GERAL 
                        SET cod_tipo_ocorrencia = :tipo_ocorrencia,
                            atualizado_em = :atualizado_em
                        WHERE id = :registro_id
                    """)
                    
                    resultado = db.session.execute(query_update, {
                        'tipo_ocorrencia': tipo_encontrado,
                        'atualizado_em': datetime.now(),
                        'registro_id': registro['id']
                    })
                    
                    if resultado.rowcount > 0:
                        atualizados += 1
                        print(f"  RESULTADO: ATUALIZADO")
                    else:
                        erros += 1
                        print(f"  RESULTADO: ERRO na atualização")
                else:
                    nao_encontrados += 1
                    print(f"  RESULTADO: Não encontrado")
                
                # Commit a cada 50 registros
                if (i + 1) % 50 == 0:
                    db.session.commit()
                    print(f"\n  COMMIT realizado após {i+1} registros")
                
            except Exception as e:
                print(f"  ERRO: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        # Relatório final
        print("\n" + "="*80)
        print("=== RESUMO DA ATUALIZAÇÃO ===")
        print(f"Total de registros processados: {total_registros}")
        print(f"Tipos de ocorrência encontrados: {encontrados}")
        print(f"Registros atualizados: {atualizados}")
        print(f"Registros não encontrados: {nao_encontrados}")
        print(f"Erros encontrados: {erros}")
        print(f"Taxa de sucesso: {(atualizados / total_registros * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro geral na atualização: {e}")
        db.session.rollback()
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_processo_completo():
    """
    Executa o processo completo de população de cod_tipo_ocorrencia.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO DE POPULAÇÃO COD_TIPO_OCORRENCIA ===\n")
        
        # 1. Analisa tabela geral
        print("ETAPA 1: Analisando tabela SGDP_SISTEMA_DE_FCS_GERAL...")
        stats_tabela = analisar_tabela_geral()
        
        if not stats_tabela or stats_tabela['cod_tipo_vazios'] == 0:
            print("Nenhum registro com cod_tipo_ocorrencia vazio encontrado!")
            return False
        
        # 2. Analisa arquivo Excel
        print("\nETAPA 2: Analisando arquivo Excel...")
        df = analisar_arquivo_excel()
        
        if df is None:
            print("Falha ao ler arquivo Excel!")
            return False
        
        # 3. Busca registros sem cod_tipo
        print("\nETAPA 3: Buscando registros sem cod_tipo_ocorrencia...")
        registros_sem_cod_tipo = buscar_registros_sem_cod_tipo()
        
        if not registros_sem_cod_tipo:
            print("Nenhum registro sem cod_tipo_ocorrencia encontrado!")
            return False
        
        # 4. Cria mapeamento
        print("\nETAPA 4: Criando mapeamento Excel -> cod_tipo_ocorrencia...")
        mapeamento_info = criar_mapeamento_excel_para_cod_tipo(df)
        
        if not mapeamento_info:
            print("Falha ao criar mapeamento!")
            return False
        
        # 5. Processa atualização
        print("\nETAPA 5: Atualizando registros...")
        sucesso = processar_atualizacao_cod_tipo(registros_sem_cod_tipo, mapeamento_info)
        
        if sucesso:
            print("\n=== PROCESSO CONCLUÍDO COM SUCESSO ===")
            return True
        else:
            print("\n=== PROCESSO CONCLUÍDO COM ERROS ===")
            return False

def validar_processo():
    """
    Valida o processo sem executar atualizações.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== VALIDAÇÃO DO PROCESSO ===\n")
        
        # Analisa dados
        stats_tabela = analisar_tabela_geral()
        df = analisar_arquivo_excel()
        
        if stats_tabela and df is not None:
            registros_sem_cod_tipo = buscar_registros_sem_cod_tipo()
            mapeamento_info = criar_mapeamento_excel_para_cod_tipo(df)
            
            print(f"\n=== RESUMO DA VALIDAÇÃO ===")
            print(f"Registros sem cod_tipo_ocorrencia: {len(registros_sem_cod_tipo)}")
            
            mapeamentos = mapeamento_info.get('mapeamentos', {})
            for estrategia, mapa in mapeamentos.items():
                print(f"  - {estrategia}: {len(mapa)} entradas")
            
            return True
        
        return False

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

# =================================================================================================================================================================
# Função de Diagnóstico para Entender a Estrutura
# =================================================================================================================================================================

def diagnosticar_estrutura_cod_tipo():
    """
    Diagnostica a estrutura dos dados para entender como mapear corretamente.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== DIAGNÓSTICO: ESTRUTURA COD_TIPO_OCORRENCIA ===\n")
        
        # 1. Verificar registros que JÁ TÊM cod_tipo_ocorrencia preenchido
        query_preenchidos = text("""
            SELECT DISTINCT 
                cod_tipo_ocorrencia,
                COUNT(*) as quantidade,
                MIN(descricao) as exemplo_descricao
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE cod_tipo_ocorrencia IS NOT NULL 
              AND cod_tipo_ocorrencia != '' 
              AND LTRIM(RTRIM(cod_tipo_ocorrencia)) != ''
            GROUP BY cod_tipo_ocorrencia
            ORDER BY quantidade DESC
        """)
        
        registros_preenchidos = db.session.execute(query_preenchidos).fetchall()
        
        print(f"CÓDIGOS EXISTENTES NA TABELA ({len(registros_preenchidos)}):")
        for i, reg in enumerate(registros_preenchidos[:15]):
            print(f"  {i+1:2d}. Código: '{reg.cod_tipo_ocorrencia}' | Qtd: {reg.quantidade} | Ex: {reg.exemplo_descricao[:50]}...")
        
        if len(registros_preenchidos) > 15:
            print(f"  ... e mais {len(registros_preenchidos) - 15} códigos")
        
        # 2. Verificar estrutura do Excel
        print(f"\n=== ESTRUTURA DO EXCEL ===")
        
        try:
            df = pd.read_excel(caminho_arquivo, sheet_name=planilha)
            
            # Procurar colunas que podem conter códigos
            colunas_codigo = [col for col in df.columns if 'cod' in col.lower()]
            
            print(f"Colunas com 'cod' no nome ({len(colunas_codigo)}):")
            for col in colunas_codigo:
                valores_unicos = df[col].nunique()
                valores_nao_nulos = df[col].notna().sum()
                print(f"  - {col}: {valores_nao_nulos} não nulos, {valores_unicos} únicos")
                
                # Mostra alguns exemplos
                if valores_nao_nulos > 0:
                    exemplos = df[col].dropna().unique()[:5]
                    print(f"    Exemplos: {list(exemplos)}")
            
            # Verificar relação entre tipo_de_ocorrencia e possíveis códigos
            if 'tipo_de_ocorrencia' in df.columns:
                print(f"\n=== ANÁLISE: tipo_de_ocorrencia ===")
                
                # Pega alguns exemplos para análise
                exemplos_tipos = df[['tipo_de_ocorrencia'] + colunas_codigo].dropna().head(10)
                
                print("Exemplos da relação tipo_de_ocorrencia <-> códigos:")
                for i, (_, row) in enumerate(exemplos_tipos.iterrows()):
                    tipo = row['tipo_de_ocorrencia']
                    print(f"  {i+1:2d}. Tipo: {tipo}")
                    for col_cod in colunas_codigo:
                        if pd.notna(row[col_cod]):
                            print(f"      {col_cod}: {row[col_cod]}")
                    print()
            
            return df, registros_preenchidos
            
        except Exception as e:
            print(f"Erro ao analisar Excel: {e}")
            return None, registros_preenchidos

def criar_mapeamento_correto(df, registros_preenchidos_db):
    """
    Cria mapeamento correto baseado na análise da estrutura.
    """
    try:
        print("=== CRIANDO MAPEAMENTO CORRETO ===\n")
        
        # Converte registros do DB para dict para facilitar busca
        codigos_existentes = {}
        for reg in registros_preenchidos_db:
            codigo = reg.cod_tipo_ocorrencia
            exemplo_desc = reg.exemplo_descricao.lower()
            codigos_existentes[codigo] = exemplo_desc
        
        print(f"Códigos existentes no DB: {len(codigos_existentes)}")
        
        # Estratégias de mapeamento
        mapeamento_final = {}
        
        # Estratégia 1: Se existe coluna cod_tipo_ocorrencia no Excel, usar ela
        if 'cod_tipo_ocorrencia' in df.columns:
            print("ESTRATÉGIA 1: Usando cod_tipo_ocorrencia do Excel")
            
            df_valido = df[
                (df['cod_tipo_ocorrencia'].notna()) & 
                (df['tipo_de_ocorrencia'].notna())
            ].copy()
            
            for _, row in df_valido.iterrows():
                tipo_desc = str(row['tipo_de_ocorrencia']).strip()
                codigo = str(row['cod_tipo_ocorrencia']).strip()
                
                if codigo and codigo != '0' and codigo != 'nan':
                    mapeamento_final[tipo_desc] = codigo
            
            print(f"  Mapeamentos encontrados: {len(mapeamento_final)}")
        
        # Estratégia 2: Mapear por similaridade com descrições existentes
        else:
            print("ESTRATÉGIA 2: Mapeamento por similaridade de descrição")
            
            if 'tipo_de_ocorrencia' in df.columns:
                tipos_excel = df['tipo_de_ocorrencia'].dropna().unique()
                
                for tipo_excel in tipos_excel:
                    tipo_excel_lower = tipo_excel.lower()
                    melhor_codigo = None
                    melhor_score = 0
                    
                    # Compara com descrições existentes no DB
                    for codigo, desc_db in codigos_existentes.items():
                        # Calcula similaridade simples (palavras em comum)
                        palavras_excel = set(tipo_excel_lower.split())
                        palavras_db = set(desc_db.split())
                        palavras_comuns = palavras_excel.intersection(palavras_db)
                        
                        score = len(palavras_comuns)
                        if score > melhor_score and score >= 2:  # Pelo menos 2 palavras em comum
                            melhor_score = score
                            melhor_codigo = codigo
                    
                    if melhor_codigo:
                        mapeamento_final[tipo_excel] = melhor_codigo
                
                print(f"  Mapeamentos por similaridade: {len(mapeamento_final)}")
        
        # Estratégia 3: Mapeamento manual para casos específicos conhecidos
        print("ESTRATÉGIA 3: Mapeamentos manuais específicos")
        
        mapeamentos_manuais = {
            'Função Comissionada de Gestor Escolar - Unidades Parciais - Fixo': '1234',  # Exemplo
            'Função Comissionada Centralizada': '1234',
            'Função Comissionada Administrativa Educacional': '370',
            'Função Comissionada de Coordenador Pedagógico de Mediação Tecnológica': '1147',
            'Função Comissionada de Assessor Pedagógico de Mediação Tecnológica': '1148',
            # Adicione mais conforme necessário
        }
        
        # Atualiza mapeamento com valores manuais
        for tipo_desc, codigo in mapeamentos_manuais.items():
            if codigo in codigos_existentes:  # Só adiciona se o código existe no DB
                mapeamento_final[tipo_desc] = codigo
                print(f"  Mapeamento manual: {tipo_desc} -> {codigo}")
        
        print(f"\nMapeamento final criado: {len(mapeamento_final)} entradas")
        
        # Mostra alguns exemplos
        print("\nExemplos do mapeamento final:")
        for i, (tipo, codigo) in enumerate(list(mapeamento_final.items())[:10]):
            print(f"  {i+1:2d}. '{tipo}' -> '{codigo}'")
        
        return mapeamento_final
        
    except Exception as e:
        print(f"Erro ao criar mapeamento correto: {e}")
        import traceback
        traceback.print_exc()
        return {}

def encontrar_cod_tipo_correto(registro, mapeamento_correto):
    """
    Encontra o código correto (não a descrição) para um registro.
    """
    try:
        descricao = registro.get('descricao', '').strip()
        simbolo = registro.get('simbolo', '').strip()
        
        # Busca direta no mapeamento
        for tipo_desc, codigo in mapeamento_correto.items():
            tipo_desc_lower = tipo_desc.lower()
            descricao_lower = descricao.lower()
            
            # Match exato
            if tipo_desc_lower == descricao_lower:
                return codigo, 10
            
            # Match por palavras-chave (pelo menos 3 palavras em comum)
            palavras_tipo = set(tipo_desc_lower.split())
            palavras_desc = set(descricao_lower.split())
            palavras_comuns = palavras_tipo.intersection(palavras_desc)
            
            if len(palavras_comuns) >= 3:
                score = len(palavras_comuns)
                return codigo, score
        
        return None, 0
        
    except Exception as e:
        print(f"Erro ao encontrar código correto: {e}")
        return None, 0

# =================================================================================================================================================================
# Função Principal Corrigida
# =================================================================================================================================================================

def executar_processo_corrigido():
    """
    Executa o processo corrigido que retorna códigos, não descrições.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO CORRIGIDO - CÓDIGOS CORRETOS ===\n")
        
        # 1. Diagnostica estrutura
        print("ETAPA 1: Diagnosticando estrutura dos dados...")
        df, registros_preenchidos = diagnosticar_estrutura_cod_tipo()
        
        if df is None:
            print("Falha ao analisar dados!")
            return False
        
        # 2. Cria mapeamento correto
        print("\nETAPA 2: Criando mapeamento correto...")
        mapeamento_correto = criar_mapeamento_correto(df, registros_preenchidos)
        
        if not mapeamento_correto:
            print("Falha ao criar mapeamento!")
            return False
        
        # 3. Busca registros sem cod_tipo
        print("\nETAPA 3: Buscando registros sem cod_tipo_ocorrencia...")
        registros_sem_cod_tipo = buscar_registros_sem_cod_tipo()
        
        if not registros_sem_cod_tipo:
            print("Nenhum registro sem cod_tipo_ocorrencia encontrado!")
            return False
        
        # 4. Testa alguns registros
        print("\nETAPA 4: Testando mapeamento (primeiros 5 registros)...")
        for i, registro in enumerate(registros_sem_cod_tipo[:5]):
            print(f"\n[TESTE {i+1}] Registro ID: {registro['id']}")
            print(f"  Descrição: {registro['descricao']}")
            
            codigo_encontrado, score = encontrar_cod_tipo_correto(registro, mapeamento_correto)
            
            if codigo_encontrado:
                print(f"  CÓDIGO ENCONTRADO: '{codigo_encontrado}' (score: {score})")
            else:
                print(f"  CÓDIGO NÃO ENCONTRADO")
        
        # 5. Pergunta se quer continuar com a atualização
        resposta = input("\nDeseja continuar com a atualização completa? (s/n): ").strip().lower()
        
        if resposta == 's':
            print("\nETAPA 5: Executando atualização completa...")
            sucesso = processar_atualizacao_cod_tipo_corrigida(registros_sem_cod_tipo, mapeamento_correto)
            
            if sucesso:
                print("\n=== PROCESSO CONCLUÍDO COM SUCESSO ===")
                return True
            else:
                print("\n=== PROCESSO CONCLUÍDO COM ERROS ===")
                return False
        else:
            print("\nProcesso cancelado pelo usuário.")
            return False

def processar_atualizacao_cod_tipo_corrigida(registros_sem_cod_tipo, mapeamento_correto):
    """
    Atualização corrigida que usa códigos, não descrições.
    """
    try:
        print(f"\n=== ATUALIZAÇÃO CORRIGIDA ===")
        
        total_registros = len(registros_sem_cod_tipo)
        atualizados = 0
        nao_encontrados = 0
        erros = 0
        
        for i, registro in enumerate(registros_sem_cod_tipo):
            try:
                print(f"\n[{i+1:4d}/{total_registros}] ID: {registro['id']}")
                
                codigo_encontrado, score = encontrar_cod_tipo_correto(registro, mapeamento_correto)
                
                if codigo_encontrado and score > 0:
                    print(f"  CÓDIGO: {codigo_encontrado} (score: {score})")
                    
                    # Atualiza no banco
                    query_update = text("""
                        UPDATE SGDP_SISTEMA_DE_FCS_GERAL 
                        SET cod_tipo_ocorrencia = :codigo,
                            atualizado_em = :atualizado_em
                        WHERE id = :registro_id
                    """)
                    
                    resultado = db.session.execute(query_update, {
                        'codigo': codigo_encontrado,
                        'atualizado_em': datetime.now(),
                        'registro_id': registro['id']
                    })
                    
                    if resultado.rowcount > 0:
                        atualizados += 1
                        print(f"  RESULTADO: ATUALIZADO")
                    else:
                        erros += 1
                        print(f"  RESULTADO: ERRO")
                else:
                    nao_encontrados += 1
                    print(f"  RESULTADO: Não encontrado")
                
                # Commit a cada 50 registros
                if (i + 1) % 50 == 0:
                    db.session.commit()
                    print(f"\n  COMMIT após {i+1} registros")
                
            except Exception as e:
                print(f"  ERRO: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        # Relatório final
        print("\n" + "="*80)
        print("=== RESUMO FINAL ===")
        print(f"Total processados: {total_registros}")
        print(f"Atualizados: {atualizados}")
        print(f"Não encontrados: {nao_encontrados}")
        print(f"Erros: {erros}")
        print(f"Taxa de sucesso: {(atualizados / total_registros * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro na atualização: {e}")
        db.session.rollback()
        return False

# =================================================================================================================================================================
# Adicionar ao menu principal
# =================================================================================================================================================================

if __name__ == "__main__":
    print("=== SCRIPT CORRIGIDO - COD_TIPO_OCORRENCIA ===\n")
    
    print("Opções disponíveis:")
    print("1. Diagnosticar estrutura dos dados")
    print("2. Executar processo corrigido")
    print("3. Sair")
    
    try:
        opcao = input("\nEscolha uma opção (1-3): ").strip()
        
        if opcao == "1":
            diagnosticar_estrutura_cod_tipo()
        elif opcao == "2":
            executar_processo_corrigido()
        elif opcao == "3":
            print("Saindo...")
        else:
            print("Opção inválida. Executando diagnóstico...")
            diagnosticar_estrutura_cod_tipo()
            
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")