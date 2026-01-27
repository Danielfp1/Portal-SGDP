# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular a tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO com novos FCs
   baseado em arquivo Excel com colunas: simbolo, categoria, data, nivel, valor, vagas."""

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

caminho_arquivo = r"C:\Users\70462036103\Documents\dados_fcs\secaf_fixo_variavel.xlsx"
planilha = "Planilha1"

# =================================================================================================================================================================
# Funções de Análise
# =================================================================================================================================================================

def analisar_arquivo_excel():
    """
    Analisa o arquivo Excel com os novos FCs.
    """
    try:
        print("=== ANÁLISE: ARQUIVO EXCEL NOVOS FCS ===")
        print(f"Arquivo: {caminho_arquivo}")
        
        if not os.path.exists(caminho_arquivo):
            print(f"ERRO: Arquivo não encontrado!")
            return None
        
        df = pd.read_excel(caminho_arquivo, sheet_name=planilha)
        print(f"Arquivo lido: {len(df)} registros, {len(df.columns)} colunas")
        
        # Verifica colunas obrigatórias
        colunas_obrigatorias = ['simbolo', 'categoria', 'data', 'nivel', 'valor', 'vagas']
        colunas_faltantes = [col for col in colunas_obrigatorias if col not in df.columns]
        
        if colunas_faltantes:
            print(f"ERRO: Colunas faltantes: {colunas_faltantes}")
            print(f"Colunas disponíveis: {list(df.columns)}")
            return None
        
        print(f"\nColunas obrigatórias encontradas: ✓")
        
        # Estatísticas das colunas
        print(f"\nEstatísticas das colunas:")
        for col in colunas_obrigatorias:
            valores_nao_nulos = df[col].notna().sum()
            valores_unicos = df[col].nunique()
            print(f"  - {col}: {valores_nao_nulos} não nulos, {valores_unicos} únicos")
        
        # Análise específica por coluna
        print(f"\n=== ANÁLISE DETALHADA ===")
        
        # Símbolos únicos
        simbolos_unicos = df['simbolo'].dropna().unique()
        print(f"\nSímbolos únicos ({len(simbolos_unicos)}):")
        for i, simbolo in enumerate(simbolos_unicos[:10]):
            print(f"  {i+1:2d}. {simbolo}")
        if len(simbolos_unicos) > 10:
            print(f"  ... e mais {len(simbolos_unicos) - 10}")
        
        # Categorias únicas
        categorias_unicas = df['categoria'].dropna().unique()
        print(f"\nCategorias únicas ({len(categorias_unicas)}):")
        for i, categoria in enumerate(categorias_unicas):
            quantidade = df[df['categoria'] == categoria].shape[0]
            print(f"  {i+1:2d}. {categoria}: {quantidade} registros")
        
        # Níveis únicos
        niveis_unicos = df['nivel'].dropna().unique()
        print(f"\nNíveis únicos ({len(niveis_unicos)}):")
        for i, nivel in enumerate(niveis_unicos[:15]):
            print(f"  {i+1:2d}. {nivel}")
        if len(niveis_unicos) > 15:
            print(f"  ... e mais {len(niveis_unicos) - 15}")
        
        # Valores - estatísticas
        if df['valor'].dtype in ['int64', 'float64']:
            print(f"\nEstatísticas de valor:")
            print(f"  - Mínimo: {df['valor'].min()}")
            print(f"  - Máximo: {df['valor'].max()}")
            print(f"  - Média: {df['valor'].mean():.2f}")

        # Vagas - estatísticas (CORRIGIDO)
        if df['vagas'].dtype in ['int64', 'float64']:
            print(f"\nEstatísticas de vagas:")
            print(f"  - Mínimo: {df['vagas'].min()}")
            print(f"  - Máximo: {df['vagas'].max()}")
            print(f"  - Média: {df['vagas'].mean():.2f}")
        
        # Exemplos de registros
        print(f"\nExemplos de registros (primeiros 5):")
        for i, (_, row) in enumerate(df.head(5).iterrows()):
            print(f"  {i+1}. {row['simbolo']} | {row['categoria']} | {row['nivel']} | Valor: {row['valor']} | Vagas: {row['vagas']}")
        
        return df
        
    except Exception as e:
        print(f"Erro ao analisar arquivo Excel: {e}")
        import traceback
        traceback.print_exc()
        return None

def analisar_tabela_geral():
    """
    Analisa a tabela SGDP_SISTEMA_DE_FCS_GERAL para entender os símbolos existentes.
    """
    try:
        print(f"\n=== ANÁLISE: TABELA SGDP_SISTEMA_DE_FCS_GERAL ===")
        
        # Estatísticas gerais
        query_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(DISTINCT simbolo) as simbolos_unicos,
                COUNT(DISTINCT SUBSTRING(simbolo, 1, CHARINDEX(' -', simbolo + ' -') - 1)) as simbolos_base_unicos
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE simbolo IS NOT NULL AND simbolo != ''
        """)
        
        stats = db.session.execute(query_stats).first()
        
        print(f"Estatísticas gerais:")
        print(f"  - Total de registros: {stats.total_registros}")
        print(f"  - Símbolos únicos: {stats.simbolos_unicos}")
        print(f"  - Símbolos base únicos: {stats.simbolos_base_unicos}")
        
        # Exemplos de símbolos com números baixos (CORRIGIDO para mostrar padrão)
        query_simbolos_baixos = text("""
            SELECT TOP 30
                id,
                simbolo,
                descricao
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE simbolo IS NOT NULL AND simbolo != ''
              AND (simbolo LIKE '% - 1' OR simbolo LIKE '% - 2' OR simbolo LIKE '% - 3' 
                   OR simbolo LIKE '% - 4' OR simbolo LIKE '% - 5' OR simbolo LIKE '% - 6'
                   OR simbolo LIKE '% - 7' OR simbolo LIKE '% - 8' OR simbolo LIKE '% - 9')
            ORDER BY simbolo
        """)
        
        simbolos_baixos = db.session.execute(query_simbolos_baixos).fetchall()
        
        print(f"\nExemplos de símbolos com números baixos (1-9):")
        for i, reg in enumerate(simbolos_baixos[:15]):
            print(f"  {i+1:2d}. ID:{reg.id} | {reg.simbolo}")
        
        # Análise de padrões de símbolos
        query_padroes = text("""
            SELECT 
                SUBSTRING(simbolo, 1, CHARINDEX(' -', simbolo + ' -') - 1) as simbolo_base,
                COUNT(*) as quantidade,
                MIN(simbolo) as exemplo_min,
                MAX(simbolo) as exemplo_max
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE simbolo IS NOT NULL AND simbolo != ''
            GROUP BY SUBSTRING(simbolo, 1, CHARINDEX(' -', simbolo + ' -') - 1)
            HAVING COUNT(*) > 1
            ORDER BY quantidade DESC
        """)
        
        padroes = db.session.execute(query_padroes).fetchall()
        
        print(f"\nPadrões de símbolos (símbolos com variações):")
        for i, padrao in enumerate(padroes[:10]):
            print(f"  {i+1:2d}. {padrao.simbolo_base}: {padrao.quantidade} variações ({padrao.exemplo_min} a {padrao.exemplo_max})")
        
        return simbolos_baixos, padroes
        
    except Exception as e:
        print(f"Erro ao analisar tabela geral: {e}")
        import traceback
        traceback.print_exc()
        return [], []

def analisar_tabela_ramificada():
    """
    Analisa a tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO para entender a estrutura.
    """
    try:
        print(f"\n=== ANÁLISE: TABELA SGDP_SISTEMA_DE_FCS_RAMIFICADO ===")
        
        # Estatísticas gerais
        query_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(DISTINCT fc_id) as fc_ids_unicos,
                COUNT(DISTINCT caracteristica) as caracteristicas_unicas
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
        """)
        
        stats = db.session.execute(query_stats).first()
        
        print(f"Estatísticas gerais:")
        print(f"  - Total de registros: {stats.total_registros}")
        print(f"  - FC IDs únicos: {stats.fc_ids_unicos}")
        print(f"  - Características únicas: {stats.caracteristicas_unicas}")
        
        # Estrutura da tabela
        query_colunas = text("""
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = 'SGDP_SISTEMA_DE_FCS_RAMIFICADO'
            ORDER BY ORDINAL_POSITION
        """)
        
        colunas = db.session.execute(query_colunas).fetchall()
        print(f"\nEstrutura da tabela ({len(colunas)} colunas):")
        for coluna in colunas:
            print(f"  - {coluna.COLUMN_NAME}: {coluna.DATA_TYPE} (NULL: {coluna.IS_NULLABLE})")
        
        # Exemplos de registros existentes
        query_exemplos = text("""
            SELECT TOP 10
                r.id,
                r.fc_id,
                r.caracteristica,
                r.valor_unitario,
                r.qtd_total,
                r.fixa,
                g.simbolo,
                g.descricao
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO r
            INNER JOIN SGDP_SISTEMA_DE_FCS_GERAL g ON r.fc_id = g.id
            ORDER BY r.id DESC
        """)
        
        exemplos = db.session.execute(query_exemplos).fetchall()
        
        print(f"\nExemplos de registros existentes (últimos 10):")
        for i, reg in enumerate(exemplos):
            print(f"  {i+1:2d}. ID:{reg.id} | fc_id:{reg.fc_id} | {reg.caracteristica}")
            print(f"      Valor:{reg.valor_unitario} | Qtd:{reg.qtd_total} | Fixa:{reg.fixa} | Símbolo:{reg.simbolo}")
        
        return True
        
    except Exception as e:
        print(f"Erro ao analisar tabela ramificada: {e}")
        import traceback
        traceback.print_exc()
        return False

# =================================================================================================================================================================
# Funções de Mapeamento (CORRIGIDAS)
# =================================================================================================================================================================

def extrair_numero_nivel(nivel_str):
    """
    Extrai o número do nível da string SEM zero à esquerda.
    Ex: 'Tipologia: 03' -> '3', 'Tipologia: 09' -> '9'
    """
    try:
        if pd.isna(nivel_str):
            return None
        
        nivel_str = str(nivel_str).strip()
        
        # Procura por padrões como 'Tipologia: 03', 'Nivel: 27', etc.
        import re
        
        # Padrão para capturar números após ':'
        match = re.search(r':\s*(\d+)', nivel_str)
        if match:
            numero = match.group(1)
            return str(int(numero))  # Remove zeros à esquerda convertendo para int e depois string
        
        # Padrão para capturar apenas números
        match = re.search(r'(\d+)', nivel_str)
        if match:
            numero = match.group(1)
            return str(int(numero))  # Remove zeros à esquerda
        
        return None
        
    except Exception as e:
        print(f"Erro ao extrair número do nível '{nivel_str}': {e}")
        return None

def criar_mapeamento_simbolos(df_excel):
    """
    Cria mapeamento dos símbolos do Excel com seus níveis.
    """
    try:
        print(f"\n=== CRIANDO MAPEAMENTO SÍMBOLOS ===")
        
        # Filtra registros válidos
        df_valido = df_excel[
            (df_excel['simbolo'].notna()) & 
            (df_excel['categoria'].notna()) & 
            (df_excel['nivel'].notna()) & 
            (df_excel['valor'].notna()) &
            (df_excel['vagas'].notna())  # Adiciona validação para vagas
        ].copy()
        
        print(f"Registros válidos no Excel: {len(df_valido)}")
        
        # Extrai números dos níveis (SEM zero à esquerda)
        df_valido['nivel_numero'] = df_valido['nivel'].apply(extrair_numero_nivel)
        
        # Remove registros onde não conseguiu extrair o número
        df_valido = df_valido[df_valido['nivel_numero'].notna()]
        
        print(f"Registros com nível válido: {len(df_valido)}")
        
        # Debug: mostra alguns exemplos de extração de nível
        print(f"\nExemplos de extração de nível:")
        for i, (_, row) in enumerate(df_valido.head(10).iterrows()):
            print(f"  {i+1:2d}. '{row['nivel']}' -> '{row['nivel_numero']}'")
        
        # Cria mapeamento
        mapeamento = {}
        
        for _, row in df_valido.iterrows():
            simbolo_base = str(row['simbolo']).strip()
            categoria = str(row['categoria']).strip().upper()
            nivel_numero = row['nivel_numero']
            valor = row['valor']
            vagas = row['vagas']  # Adiciona vagas
            data = row['data']
            
            # Cria chave de busca
            chave = f"{simbolo_base}_{nivel_numero}"
            
            if chave not in mapeamento:
                mapeamento[chave] = []
            
            mapeamento[chave].append({
                'simbolo_base': simbolo_base,
                'categoria': categoria,
                'nivel_numero': nivel_numero,
                'valor': valor,
                'vagas': vagas,  # Adiciona vagas
                'data': data,
                'caracteristica': f"{simbolo_base} - {categoria} - {nivel_numero}"  # Remove nível da característica
            })
        
        print(f"Mapeamento criado: {len(mapeamento)} chaves")
        
        # Mostra alguns exemplos
        print(f"\nExemplos do mapeamento (primeiros 10):")
        for i, (chave, registros) in enumerate(list(mapeamento.items())[:10]):
            print(f"  {i+1:2d}. {chave}: {len(registros)} registros")
            for j, reg in enumerate(registros[:2]):  # Mostra até 2 registros por chave
                print(f"      {j+1}. {reg['caracteristica']} | Valor: {reg['valor']} | Vagas: {reg['vagas']}")
        
        return mapeamento, df_valido
        
    except Exception as e:
        print(f"Erro ao criar mapeamento: {e}")
        import traceback
        traceback.print_exc()
        return {}, pd.DataFrame()

def buscar_fc_ids_correspondentes(mapeamento):
    """
    Busca os fc_ids na tabela geral que correspondem aos símbolos do mapeamento.
    """
    try:
        print(f"\n=== BUSCANDO FC_IDS CORRESPONDENTES ===")
        
        # Extrai símbolos base únicos do mapeamento
        simbolos_base = set()
        niveis_procurados = set()
        for chave, registros in mapeamento.items():
            for registro in registros:
                simbolos_base.add(registro['simbolo_base'])
                niveis_procurados.add(registro['nivel_numero'])
        
        print(f"Símbolos base únicos: {len(simbolos_base)}")
        print(f"Níveis procurados: {sorted(niveis_procurados)}")
        
        # Busca na tabela geral
        simbolos_encontrados = {}
        simbolos_nao_encontrados = []
        
        for simbolo_base in simbolos_base:
            print(f"\nBuscando: {simbolo_base}")
            
            # Busca símbolos que começam com o símbolo base
            query_busca = text("""
                SELECT 
                    id,
                    simbolo,
                    descricao
                FROM SGDP_SISTEMA_DE_FCS_GERAL
                WHERE simbolo LIKE :simbolo_pattern
                ORDER BY simbolo
            """)
            
            resultados = db.session.execute(query_busca, {
                'simbolo_pattern': f"{simbolo_base}%"
            }).fetchall()
            
            if resultados:
                simbolos_encontrados[simbolo_base] = []
                print(f"  Encontrados {len(resultados)} registros:")
                
                for resultado in resultados:
                    simbolos_encontrados[simbolo_base].append({
                        'id': resultado.id,
                        'simbolo': resultado.simbolo,
                        'descricao': resultado.descricao
                    })
                    print(f"    ID:{resultado.id} | {resultado.simbolo}")
            else:
                simbolos_nao_encontrados.append(simbolo_base)
                print(f"  NÃO ENCONTRADO")
        
        print(f"\n=== RESUMO DA BUSCA ===")
        print(f"Símbolos encontrados: {len(simbolos_encontrados)}")
        print(f"Símbolos não encontrados: {len(simbolos_nao_encontrados)}")
        
        if simbolos_nao_encontrados:
            print(f"\nSímbolos não encontrados:")
            for simbolo in simbolos_nao_encontrados:
                print(f"  - {simbolo}")
        
        return simbolos_encontrados, simbolos_nao_encontrados
        
    except Exception as e:
        print(f"Erro ao buscar fc_ids: {e}")
        import traceback
        traceback.print_exc()
        return {}, []

def criar_registros_para_insercao(mapeamento, simbolos_encontrados):
    """
    Cria os registros que serão inseridos na tabela ramificada.
    """
    try:
        print(f"\n=== CRIANDO REGISTROS PARA INSERÇÃO ===")
        
        registros_insercao = []
        
        for chave, registros_excel in mapeamento.items():
            simbolo_base = registros_excel[0]['simbolo_base']
            nivel_numero = registros_excel[0]['nivel_numero']
            
            print(f"\nProcessando: {simbolo_base} - Nível {nivel_numero}")
            
            if simbolo_base not in simbolos_encontrados:
                print(f"  SKIP: Símbolo base não encontrado na tabela geral")
                continue
            
            # Busca o símbolo específico com o nível (CORRIGIDO - sem zero à esquerda)
            simbolo_especifico = None
            for simbolo_info in simbolos_encontrados[simbolo_base]:
                simbolo_completo = simbolo_info['simbolo']
                
                # Verifica múltiplos padrões possíveis
                padroes_busca = [
                    f" - {nivel_numero}",      # Ex: FCESECAF - 9
                    f"-{nivel_numero}",       # Ex: FCESECAF-9
                    f" {nivel_numero}",       # Ex: FCESECAF 9
                ]
                
                for padrao in padroes_busca:
                    if simbolo_completo.endswith(padrao):
                        simbolo_especifico = simbolo_info
                        print(f"  MATCH encontrado: {simbolo_completo} (padrão: '{padrao}')")
                        break
                
                if simbolo_especifico:
                    break
            
            if not simbolo_especifico:
                print(f"  SKIP: Símbolo específico com nível {nivel_numero} não encontrado")
                print(f"    Símbolos disponíveis:")
                for simbolo_info in simbolos_encontrados[simbolo_base][:5]:
                    print(f"      - {simbolo_info['simbolo']}")
                continue
            
            print(f"  MATCH: {simbolo_especifico['simbolo']} (ID: {simbolo_especifico['id']})")
            
            # Cria registros para cada categoria
            for registro_excel in registros_excel:
                categoria = registro_excel['categoria']
                valor = registro_excel['valor']
                vagas = registro_excel['vagas']  # Adiciona vagas
                caracteristica = registro_excel['caracteristica']
                
                # Determina se é fixa
                fixa = '1' if categoria.upper() == 'FIXO' else '0'
                
                registro_novo = {
                    'fc_id': simbolo_especifico['id'],
                    'caracteristica': caracteristica,
                    'valor_unitario': valor,
                    'qtd_total': vagas,  # Mapeia vagas para qtd_total
                    'fixa': fixa,
                    'simbolo_original': simbolo_especifico['simbolo'],
                    'categoria': categoria,
                    'nivel': nivel_numero
                }
                
                registros_insercao.append(registro_novo)
                print(f"    Registro: {caracteristica} | Valor: {valor} | Vagas: {vagas} | Fixa: {fixa}")
        
        print(f"\n=== RESUMO DOS REGISTROS ===")
        print(f"Total de registros para inserção: {len(registros_insercao)}")
        
        # Agrupa por categoria
        categorias = {}
        for registro in registros_insercao:
            cat = registro['categoria']
            if cat not in categorias:
                categorias[cat] = 0
            categorias[cat] += 1
        
        print(f"\nDistribuição por categoria:")
        for categoria, quantidade in categorias.items():
            print(f"  - {categoria}: {quantidade} registros")
        
        return registros_insercao
        
    except Exception as e:
        print(f"Erro ao criar registros: {e}")
        import traceback
        traceback.print_exc()
        return []

# =================================================================================================================================================================
# Função de Inserção (CORRIGIDA)
# =================================================================================================================================================================

def inserir_registros_ramificados(registros_insercao):
    """
    Insere os registros na tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO.
    """
    try:
        print(f"\n=== INSERINDO REGISTROS NA TABELA RAMIFICADA ===")
        
        if not registros_insercao:
            print("Nenhum registro para inserir!")
            return False
        
        total_registros = len(registros_insercao)
        inseridos = 0
        erros = 0
        
        print(f"Inserindo {total_registros} registros...")
        print("="*80)
        
        for i, registro in enumerate(registros_insercao):
            try:
                print(f"\n[{i+1:4d}/{total_registros}] Inserindo:")
                print(f"  fc_id: {registro['fc_id']}")
                print(f"  caracteristica: {registro['caracteristica']}")
                print(f"  valor_unitario: {registro['valor_unitario']}")
                print(f"  qtd_total: {registro['qtd_total']}")  # Adiciona qtd_total
                print(f"  fixa: {registro['fixa']}")
                
                # Query de inserção (CORRIGIDA com qtd_total)
                query_insert = text("""
                    INSERT INTO SGDP_SISTEMA_DE_FCS_RAMIFICADO 
                    (fc_id, caracteristica, cod_fc, valor_unitario, movimentacao_qtd, qtd_total, fixa, criado_em, atualizado_em)
                    VALUES (:fc_id, :caracteristica, :cod_fc, :valor_unitario, :movimentacao_qtd, :qtd_total, :fixa, :criado_em, :atualizado_em)
                """)
                
                resultado = db.session.execute(query_insert, {
                    'fc_id': registro['fc_id'],
                    'cod_fc': '',
                    'caracteristica': registro['caracteristica'],
                    'valor_unitario': registro['valor_unitario'],
                    'movimentacao_qtd': '',
                    'qtd_total': registro['qtd_total'],  # Adiciona qtd_total
                    'fixa': registro['fixa'],
                    'criado_em': datetime.now(),
                    'atualizado_em': datetime.now()
                })
                
                if resultado.rowcount > 0:
                    inseridos += 1
                    print(f"  RESULTADO: INSERIDO")
                else:
                    erros += 1
                    print(f"  RESULTADO: ERRO na inserção")
                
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
        print("=== RESUMO DA INSERÇÃO ===")
        print(f"Total de registros processados: {total_registros}")
        print(f"Registros inseridos: {inseridos}")
        print(f"Erros encontrados: {erros}")
        print(f"Taxa de sucesso: {(inseridos / total_registros * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro geral na inserção: {e}")
        db.session.rollback()
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_processo_completo():
    """
    Executa o processo completo de população da tabela ramificada.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO DE POPULAÇÃO SGDP_SISTEMA_DE_FCS_RAMIFICADO ===\n")
        
        # 1. Analisa arquivo Excel
        print("ETAPA 1: Analisando arquivo Excel...")
        df_excel = analisar_arquivo_excel()
        
        if df_excel is None:
            print("Falha ao ler arquivo Excel!")
            return False
        
        # 2. Analisa tabelas existentes
        print("\nETAPA 2: Analisando tabelas existentes...")
        analisar_tabela_geral()
        analisar_tabela_ramificada()
        
        # 3. Cria mapeamento
        print("\nETAPA 3: Criando mapeamento dos símbolos...")
        mapeamento, df_valido = criar_mapeamento_simbolos(df_excel)
        
        if not mapeamento:
            print("Falha ao criar mapeamento!")
            return False
        
        # 4. Busca fc_ids correspondentes
        print("\nETAPA 4: Buscando fc_ids correspondentes...")
        simbolos_encontrados, simbolos_nao_encontrados = buscar_fc_ids_correspondentes(mapeamento)
        
        if not simbolos_encontrados:
            print("Nenhum símbolo correspondente encontrado!")
            return False
        
        # 5. Cria registros para inserção
        print("\nETAPA 5: Criando registros para inserção...")
        registros_insercao = criar_registros_para_insercao(mapeamento, simbolos_encontrados)
        
        if not registros_insercao:
            print("Nenhum registro para inserir!")
            return False
        
        # 6. Confirma inserção
        resposta = input(f"\nDeseja inserir {len(registros_insercao)} registros na tabela ramificada? (s/n): ").strip().lower()
        
        if resposta == 's':
            print("\nETAPA 6: Inserindo registros...")
            sucesso = inserir_registros_ramificados(registros_insercao)
            
            if sucesso:
                print("\n=== PROCESSO CONCLUÍDO COM SUCESSO ===")
                return True
            else:
                print("\n=== PROCESSO CONCLUÍDO COM ERROS ===")
                return False
        else:
            print("\nInserção cancelada pelo usuário.")
            return False

def validar_processo():
    """
    Valida o processo sem inserir registros.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== VALIDAÇÃO DO PROCESSO ===\n")
        
        # Executa até a criação dos registros
        df_excel = analisar_arquivo_excel()
        if df_excel is None:
            return False
        
        mapeamento, df_valido = criar_mapeamento_simbolos(df_excel)
        if not mapeamento:
            return False
        
        simbolos_encontrados, simbolos_nao_encontrados = buscar_fc_ids_correspondentes(mapeamento)
        registros_insercao = criar_registros_para_insercao(mapeamento, simbolos_encontrados)
        
        print(f"\n=== RESUMO DA VALIDAÇÃO ===")
        print(f"Registros no Excel: {len(df_excel)}")
        print(f"Registros válidos: {len(df_valido)}")
        print(f"Mapeamentos criados: {len(mapeamento)}")
        print(f"Símbolos encontrados: {len(simbolos_encontrados)}")
        print(f"Símbolos não encontrados: {len(simbolos_nao_encontrados)}")
        print(f"Registros prontos para inserção: {len(registros_insercao)}")
        
        return True

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    print("=== SCRIPT DE POPULAÇÃO SGDP_SISTEMA_DE_FCS_RAMIFICADO (CORRIGIDO) ===\n")
    
    # Menu de opções
    print("Opções disponíveis:")
    print("1. Validar processo (recomendado)")
    print("2. Executar processo completo")
    print("3. Sair")
    
    try:
        opcao = input("\nEscolha uma opção (1-3): ").strip()
        
        if opcao == "1":
            validar_processo()
        elif opcao == "2":
            executar_processo_completo()
        elif opcao == "3":
            print("Saindo...")
        else:
            print("Opção inválida. Executando validação por padrão...")
            validar_processo()
            
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")