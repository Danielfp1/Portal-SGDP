# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular cod_tipo_ocorrencia na tabela SGDP_SISTEMA_DE_FCS_GERAL
   baseado na correspondência entre simbolo (tabela) e descricao (Excel) usando filtros LIKE.
   Atualiza apenas registros onde cod_tipo_ocorrencia é NULL."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import pandas as pd
import re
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

caminho_arquivo = r"C:\Users\70462036103\Documents\dados_fcs\cod_tipo_ocorrencia_fcs.xlsx"

# =================================================================================================================================================================
# Funções de Análise
# =================================================================================================================================================================

def analisar_estrutura_atual():
    """
    Analisa a estrutura atual da tabela GERAL para cod_tipo_ocorrencia.
    """
    try:
        print("=== ANÁLISE DA ESTRUTURA ATUAL ===\n")
        
        # Análise da tabela GERAL
        query_geral_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(CASE WHEN cod_tipo_ocorrencia <> '' THEN 1 END) as com_cod_tipo,
                COUNT(CASE WHEN cod_tipo_ocorrencia = '' THEN 1 END) as sem_cod_tipo,
                COUNT(DISTINCT simbolo) as simbolos_unicos,
                COUNT(DISTINCT cod_tipo_ocorrencia) as cod_tipos_unicos
            FROM SGDP_SISTEMA_DE_FCS_GERAL
        """)
        
        stats = db.session.execute(query_geral_stats).first()
        
        print(f"SGDP_SISTEMA_DE_FCS_GERAL:")
        print(f"  - Total de registros: {stats.total_registros}")
        print(f"  - Com cod_tipo_ocorrencia: {stats.com_cod_tipo}")
        print(f"  - Sem cod_tipo_ocorrencia: {stats.sem_cod_tipo}")
        print(f"  - Símbolos únicos: {stats.simbolos_unicos}")
        print(f"  - Códigos tipo únicos: {stats.cod_tipos_unicos}")
        
        # Exemplos de registros sem cod_tipo_ocorrencia
        query_sem_codigo = text("""
            SELECT TOP 10 id, simbolo, descricao
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE cod_tipo_ocorrencia = ''
            ORDER BY simbolo
        """)
        
        sem_codigo = db.session.execute(query_sem_codigo).fetchall()
        
        print(f"\nExemplos de registros SEM cod_tipo_ocorrencia:")
        for i, reg in enumerate(sem_codigo):
            print(f"  {i+1}. ID {reg.id}: {reg.simbolo} | {reg.descricao}")
        
        # Exemplos de registros com cod_tipo_ocorrencia
        query_com_codigo = text("""
            SELECT TOP 5 simbolo, cod_tipo_ocorrencia, COUNT(*) as quantidade
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE cod_tipo_ocorrencia <> ''
            GROUP BY simbolo, cod_tipo_ocorrencia
            ORDER BY quantidade DESC
        """)
        
        com_codigo = db.session.execute(query_com_codigo).fetchall()
        
        print(f"\nExemplos de registros COM cod_tipo_ocorrencia:")
        for i, reg in enumerate(com_codigo):
            print(f"  {i+1}. {reg.simbolo}: código {reg.cod_tipo_ocorrencia} ({reg.quantidade} registros)")
        
        return True
        
    except Exception as e:
        print(f"Erro ao analisar estrutura: {e}")
        import traceback
        traceback.print_exc()
        return False

def carregar_arquivo_tipos_ocorrencia():
    """
    Carrega o arquivo Excel com os tipos de ocorrência.
    """
    try:
        print(f"\n=== CARREGANDO ARQUIVO TIPOS DE OCORRÊNCIA ===")
        print(f"Arquivo: {caminho_arquivo}")
        
        if not os.path.exists(caminho_arquivo):
            print(f"ERRO: Arquivo não encontrado: {caminho_arquivo}")
            return None
        
        # Carrega planilha
        df = pd.read_excel(caminho_arquivo)
        
        print(f"  - Linhas: {len(df)}")
        print(f"  - Colunas: {list(df.columns)}")
        
        # Mapeia colunas da planilha
        mapeamento_colunas = {}
        for col in df.columns:
            col_lower = col.lower().strip()
            if any(term in col_lower for term in ['cod_tipo_ocorrencia', 'codigo', 'cod']):
                mapeamento_colunas['cod_tipo_ocorrencia'] = col
            elif any(term in col_lower for term in ['descricao', 'descrição', 'description']):
                mapeamento_colunas['descricao'] = col
        
        print(f"  - Mapeamento de colunas: {mapeamento_colunas}")
        
        # Verifica se todas as colunas necessárias estão presentes
        colunas_necessarias = ['cod_tipo_ocorrencia', 'descricao']
        for col in colunas_necessarias:
            if col not in mapeamento_colunas:
                print(f"ERRO: Coluna '{col}' não encontrada na planilha")
                print(f"Colunas disponíveis: {list(df.columns)}")
                return None
        
        # Renomeia colunas
        df = df.rename(columns=mapeamento_colunas)
        
        # Limpa dados
        print("\nLimpando dados...")
        df = df.dropna(subset=['cod_tipo_ocorrencia', 'descricao'])
        df = df[df['descricao'].astype(str).str.strip() != '']
        df = df[df['cod_tipo_ocorrencia'].astype(str).str.strip() != '']
        
        # Remove duplicatas
        df = df.drop_duplicates(subset=['cod_tipo_ocorrencia'])
        
        print(f"Dados limpos: {len(df)} registros")
        
        # Mostra amostras
        print(f"\nAmostra dos dados (primeiros 10):")
        for i, row in df.head(10).iterrows():
            cod_tipo = row['cod_tipo_ocorrencia']
            descricao = row['descricao']
            print(f"  {i+1:2d}. {cod_tipo} | {descricao}")
        
        return df
        
    except Exception as e:
        print(f"Erro ao carregar arquivo: {e}")
        import traceback
        traceback.print_exc()
        return None

def extrair_simbolos_base():
    """
    Extrai símbolos únicos da tabela GERAL que não têm cod_tipo_ocorrencia.
    """
    try:
        print(f"\n=== EXTRAINDO SÍMBOLOS SEM COD_TIPO_OCORRENCIA ===")
        
        query_simbolos = text("""
            SELECT DISTINCT simbolo, COUNT(*) as quantidade_registros
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE cod_tipo_ocorrencia = ''
            GROUP BY simbolo
            ORDER BY simbolo
        """)
        
        simbolos = db.session.execute(query_simbolos).fetchall()
        
        print(f"Símbolos únicos sem cod_tipo_ocorrencia: {len(simbolos)}")
        
        # Converte para lista de dicionários
        simbolos_lista = []
        for simbolo in simbolos:
            simbolos_lista.append({
                'simbolo': simbolo.simbolo,
                'quantidade_registros': simbolo.quantidade_registros
            })
        
        # Mostra exemplos
        print(f"\nExemplos de símbolos (primeiros 15):")
        for i, simbolo_info in enumerate(simbolos_lista[:15]):
            simbolo = simbolo_info['simbolo']
            qtd = simbolo_info['quantidade_registros']
            print(f"  {i+1:2d}. {simbolo} ({qtd} registros)")
        
        if len(simbolos_lista) > 15:
            print(f"  ... e mais {len(simbolos_lista) - 15} símbolos")
        
        return simbolos_lista
        
    except Exception as e:
        print(f"Erro ao extrair símbolos: {e}")
        import traceback
        traceback.print_exc()
        return []

def criar_padroes_busca(simbolo):
    """
    Cria padrões de busca baseados no símbolo.
    """
    padroes = []
    
    # Padrão 1: Símbolo exato
    padroes.append(simbolo)
    
    # Padrão 2: Símbolo com % no final (mais comum)
    padroes.append(f"{simbolo}%")
    
    # Padrão 3: Remove sufixos comuns (-DIR, -I, etc.)
    simbolo_base = simbolo
    sufixos_comuns = ['-ACORD', '-CAF', '-COOP', '-SUP', '-DIR', '-I', '-II', '-III', '-CEPI', '-SEC', '-SAD%', '-SAE%', '-IESC%', '-APED%']
    for sufixo in sufixos_comuns:
        if simbolo.endswith(sufixo):
            simbolo_base = simbolo.replace(sufixo, '')
            padroes.append(f"{simbolo_base}%")
            break
    
    # Padrão 4: Apenas a parte principal (antes do primeiro -)
    if '-' in simbolo:
        parte_principal = simbolo.split('-')[0]
        padroes.append(f"{parte_principal}%")
    
    # Remove duplicatas mantendo ordem
    padroes_unicos = []
    for padrao in padroes:
        if padrao not in padroes_unicos:
            padroes_unicos.append(padrao)
    
    return padroes_unicos

def buscar_correspondencias(simbolos_lista, df_tipos):
    """
    Busca correspondências entre símbolos e descrições usando padrões LIKE.
    """
    try:
        print(f"\n=== BUSCANDO CORRESPONDÊNCIAS ===\n")
        
        correspondencias_encontradas = {}
        simbolos_nao_encontrados = []
        
        total_simbolos = len(simbolos_lista)
        
        for i, simbolo_info in enumerate(simbolos_lista):
            simbolo = simbolo_info['simbolo']
            qtd_registros = simbolo_info['quantidade_registros']
            
            print(f"[{i+1:3d}/{total_simbolos}] Buscando: {simbolo} ({qtd_registros} registros)")
            
            # Cria padrões de busca
            padroes = criar_padroes_busca(simbolo)
            print(f"  Padrões de busca: {padroes}")
            
            correspondencia_encontrada = None
            padrao_usado = None
            
            # Testa cada padrão
            for padrao in padroes:
                print(f"  Testando padrão: '{padrao}'")
                
                # Busca no DataFrame usando LIKE (case-insensitive)
                mask = df_tipos['descricao'].str.contains(
                    padrao.replace('%', '.*'), 
                    case=False, 
                    regex=True, 
                    na=False
                )
                
                resultados = df_tipos[mask]
                
                if len(resultados) > 0:
                    print(f"    ✅ Encontrado {len(resultados)} resultado(s)")
                    
                    # Pega o primeiro resultado
                    primeiro_resultado = resultados.iloc[0]
                    cod_tipo = primeiro_resultado['cod_tipo_ocorrencia']
                    descricao = primeiro_resultado['descricao']
                    
                    correspondencia_encontrada = {
                        'simbolo': simbolo,
                        'cod_tipo_ocorrencia': cod_tipo,
                        'descricao_encontrada': descricao,
                        'padrao_usado': padrao,
                        'quantidade_registros': qtd_registros
                    }
                    
                    print(f"    Código: {cod_tipo}")
                    print(f"    Descrição: {descricao}")
                    
                    if len(resultados) > 1:
                        print(f"    AVISO: {len(resultados)} resultados encontrados, usando o primeiro")
                    
                    break
                else:
                    print(f"    ❌ Nenhum resultado")
            
            if correspondencia_encontrada:
                correspondencias_encontradas[simbolo] = correspondencia_encontrada
                print(f"  RESULTADO: SUCESSO")
            else:
                simbolos_nao_encontrados.append(simbolo)
                print(f"  RESULTADO: NÃO ENCONTRADO")
            
            print()  # Linha em branco para separar
        
        # Relatório final
        print("=" * 80)
        print("=== RESUMO DAS CORRESPONDÊNCIAS ===")
        print(f"Total de símbolos processados: {total_simbolos}")
        print(f"Correspondências encontradas: {len(correspondencias_encontradas)}")
        print(f"Símbolos não encontrados: {len(simbolos_nao_encontrados)}")
        print(f"Taxa de sucesso: {(len(correspondencias_encontradas) / total_simbolos * 100):.1f}%")
        
        if correspondencias_encontradas:
            print(f"\nExemplos de correspondências encontradas (primeiros 10):")
            for i, (simbolo, info) in enumerate(list(correspondencias_encontradas.items())[:10]):
                print(f"  {i+1:2d}. {simbolo} -> {info['cod_tipo_ocorrencia']} | {info['descricao_encontrada'][:50]}...")
        
        if simbolos_nao_encontrados:
            print(f"\nSímbolos não encontrados (primeiros 10):")
            for i, simbolo in enumerate(simbolos_nao_encontrados[:10]):
                print(f"  {i+1:2d}. {simbolo}")
            if len(simbolos_nao_encontrados) > 10:
                print(f"  ... e mais {len(simbolos_nao_encontrados) - 10}")
        
        return correspondencias_encontradas
        
    except Exception as e:
        print(f"Erro ao buscar correspondências: {e}")
        import traceback
        traceback.print_exc()
        return {}

def atualizar_cod_tipo_ocorrencia(correspondencias):
    """
    Atualiza a coluna cod_tipo_ocorrencia na tabela GERAL.
    """
    try:
        print(f"\n=== ATUALIZANDO COD_TIPO_OCORRENCIA ===\n")
        
        if not correspondencias:
            print("Nenhuma correspondência para atualizar!")
            return False
        
        atualizados = 0
        erros = 0
        total_registros_afetados = 0
        
        for i, (simbolo, info) in enumerate(correspondencias.items()):
            try:
                cod_tipo = info['cod_tipo_ocorrencia']
                qtd_esperada = info['quantidade_registros']
                
                print(f"[{i+1:3d}/{len(correspondencias)}] Atualizando símbolo: {simbolo}")
                print(f"  Código tipo: {cod_tipo}")
                print(f"  Registros esperados: {qtd_esperada}")
                
                # Executa atualização
                query_update = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_GERAL
                    SET 
                        cod_tipo_ocorrencia = :cod_tipo,
                        atualizado_em = :atualizado_em
                    WHERE simbolo = :simbolo
                    AND cod_tipo_ocorrencia = ''
                """)
                
                resultado = db.session.execute(query_update, {
                    'cod_tipo': cod_tipo,
                    'atualizado_em': datetime.now(),
                    'simbolo': simbolo
                })
                
                registros_atualizados = resultado.rowcount
                
                if registros_atualizados > 0:
                    atualizados += 1
                    total_registros_afetados += registros_atualizados
                    print(f"  ✅ SUCESSO: {registros_atualizados} registros atualizados")
                    
                    if registros_atualizados != qtd_esperada:
                        print(f"  ⚠️ AVISO: Esperado {qtd_esperada}, atualizado {registros_atualizados}")
                else:
                    print(f"  ❌ ERRO: Nenhum registro atualizado")
                    erros += 1
                
                # Commit a cada 20 símbolos
                if (i + 1) % 20 == 0:
                    db.session.commit()
                    print(f"  💾 COMMIT após {i+1} símbolos")
                
            except Exception as e:
                print(f"  ❌ ERRO ao atualizar {simbolo}: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        # Relatório final
        print("\n" + "=" * 80)
        print("=== RESUMO DA ATUALIZAÇÃO ===")
        print(f"Símbolos processados: {len(correspondencias)}")
        print(f"Símbolos atualizados com sucesso: {atualizados}")
        print(f"Total de registros afetados: {total_registros_afetados}")
        print(f"Erros encontrados: {erros}")
        print(f"Taxa de sucesso: {(atualizados / len(correspondencias) * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro geral na atualização: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

def gerar_relatorio_final():
    """
    Gera relatório final após as atualizações.
    """
    try:
        print(f"\n=== RELATÓRIO FINAL ===\n")
        
        # Estatísticas finais
        query_final_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(CASE WHEN cod_tipo_ocorrencia <> '' THEN 1 END) as com_cod_tipo,
                COUNT(CASE WHEN cod_tipo_ocorrencia = '' THEN 1 END) as sem_cod_tipo,
                COUNT(DISTINCT cod_tipo_ocorrencia) as cod_tipos_unicos
            FROM SGDP_SISTEMA_DE_FCS_GERAL
        """)
        
        stats = db.session.execute(query_final_stats).first()
        
        print(f"SGDP_SISTEMA_DE_FCS_GERAL (após atualização):")
        print(f"  - Total de registros: {stats.total_registros}")
        print(f"  - Com cod_tipo_ocorrencia: {stats.com_cod_tipo}")
        print(f"  - Sem cod_tipo_ocorrencia: {stats.sem_cod_tipo}")
        print(f"  - Códigos tipo únicos: {stats.cod_tipos_unicos}")
        
        # Percentual de cobertura
        if stats.total_registros > 0:
            cobertura = (stats.com_cod_tipo / stats.total_registros) * 100
            print(f"  - Cobertura cod_tipo_ocorrencia: {cobertura:.1f}%")
        
        # Exemplos de registros atualizados recentemente
        query_exemplos = text("""
            SELECT TOP 10 simbolo, cod_tipo_ocorrencia, COUNT(*) as quantidade
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            WHERE cod_tipo_ocorrencia IS NOT NULL
            GROUP BY simbolo, cod_tipo_ocorrencia
            ORDER BY MAX(atualizado_em) DESC
        """)
        
        exemplos = db.session.execute(query_exemplos).fetchall()
        
        if exemplos:
            print(f"\nExemplos de registros com cod_tipo_ocorrencia (mais recentes):")
            for exemplo in exemplos:
                print(f"  - {exemplo.simbolo}: código {exemplo.cod_tipo_ocorrencia} ({exemplo.quantidade} registros)")
        
        return True
        
    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_populacao_cod_tipo_ocorrencia():
    """
    Função principal para executar a população de cod_tipo_ocorrencia.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== POPULAÇÃO DE COD_TIPO_OCORRENCIA ===\n")
        print("Este script irá popular cod_tipo_ocorrencia na tabela GERAL")
        print("baseado na correspondência entre simbolo e descricao usando filtros LIKE\n")
        
        # 1. Análise inicial
        print("ETAPA 1: Analisando estrutura atual...")
        if not analisar_estrutura_atual():
            print("Falha na análise inicial!")
            return False
        
        # 2. Carregamento do arquivo
        print(f"\nETAPA 2: Carregando arquivo de tipos de ocorrência...")
        df_tipos = carregar_arquivo_tipos_ocorrencia()
        
        if df_tipos is None:
            print("Falha no carregamento do arquivo!")
            return False
        
        # 3. Extração de símbolos
        print(f"\nETAPA 3: Extraindo símbolos sem cod_tipo_ocorrencia...")
        simbolos_lista = extrair_simbolos_base()
        
        if not simbolos_lista:
            print("Nenhum símbolo sem cod_tipo_ocorrencia encontrado!")
            return True
        
        # 4. Busca de correspondências
        print(f"\nETAPA 4: Buscando correspondências...")
        correspondencias = buscar_correspondencias(simbolos_lista, df_tipos)
        
        if not correspondencias:
            print("Nenhuma correspondência encontrada!")
            return False
        
        # 5. Confirmação
        print(f"\n--- CONFIRMAÇÃO ---")
        print(f"Correspondências encontradas: {len(correspondencias)}")
        total_registros = sum(info['quantidade_registros'] for info in correspondencias.values())
        print(f"Total de registros que serão atualizados: {total_registros}")
        
        resposta = input(f"\nDeseja prosseguir com a atualização? (s/n): ").strip().lower()
        
        if resposta != 's':
            print("Operação cancelada pelo usuário.")
            return False
        
        # 6. Atualização
        print(f"\nETAPA 5: Atualizando cod_tipo_ocorrencia...")
        if not atualizar_cod_tipo_ocorrencia(correspondencias):
            print("Falha na atualização!")
            return False
        
        # 7. Relatório final
        print(f"\nETAPA 6: Gerando relatório final...")
        gerar_relatorio_final()
        
        print(f"\n=== POPULAÇÃO CONCLUÍDA COM SUCESSO ===")
        return True

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    try:
        executar_populacao_cod_tipo_ocorrencia()
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
        import traceback
        traceback.print_exc()