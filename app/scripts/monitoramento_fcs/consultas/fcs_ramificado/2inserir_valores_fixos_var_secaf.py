# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para atualizar valor_unitario na tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO
   baseado em correspondência de simbolo + categoria + nivel com caracteristica.
   Inclui tratamento de duplicatas FCESECAF/GRATSECAF."""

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

caminho_arquivo = r"C:\Users\70462036103\Documents\dados_fcs\gratsecaf_fixo_variavel.xlsx"

# Mapeamento de duplicatas
DUPLICATAS_MAPPING = {
    'FCESECAF': ['FCESECAF', 'GRATSECAF'],
    'GRATSECAF': ['FCESECAF', 'GRATSECAF'],
    'FCESECAF-CEPI': ['FCESECAF-CEPI', 'GRATSECAF-CEPI'],
    'GRATSECAF-CEPI': ['FCESECAF-CEPI', 'GRATSECAF-CEPI']
}

# =================================================================================================================================================================
# Funções de Processamento
# =================================================================================================================================================================

def analisar_estrutura_atual():
    """
    Analisa a estrutura atual da tabela RAMIFICADO.
    """
    try:
        print("=== ANÁLISE DA ESTRUTURA ATUAL ===\n")
        
        # Análise da tabela RAMIFICADO
        query_ramificado_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(CASE WHEN valor_unitario IS NOT NULL THEN 1 END) as com_valor_unitario,
                COUNT(CASE WHEN valor_unitario IS NULL THEN 1 END) as sem_valor_unitario,
                COUNT(DISTINCT caracteristica) as caracteristicas_unicas
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
        """)
        
        stats = db.session.execute(query_ramificado_stats).first()
        
        print(f"SGDP_SISTEMA_DE_FCS_RAMIFICADO:")
        print(f"  - Total de registros: {stats.total_registros}")
        print(f"  - Com valor_unitario: {stats.com_valor_unitario}")
        print(f"  - Sem valor_unitario: {stats.sem_valor_unitario}")
        print(f"  - Características únicas: {stats.caracteristicas_unicas}")
        
        # Exemplos de características
        query_exemplos = text("""
            SELECT TOP 10 caracteristica, valor_unitario
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            WHERE caracteristica IS NOT NULL
            ORDER BY caracteristica
        """)
        
        exemplos = db.session.execute(query_exemplos).fetchall()
        
        print(f"\nExemplos de características:")
        for exemplo in exemplos:
            print(f"  - {exemplo.caracteristica} | Valor: {exemplo.valor_unitario}")
        
        return True
        
    except Exception as e:
        print(f"Erro ao analisar estrutura: {e}")
        import traceback
        traceback.print_exc()
        return False

def carregar_dados_planilha():
    """
    Carrega dados da planilha Excel com valores unitários.
    """
    try:
        print(f"\n=== CARREGANDO DADOS DA PLANILHA ===")
        print(f"Arquivo: {caminho_arquivo}")
        
        # Carrega planilha
        df = pd.read_excel(caminho_arquivo)
        
        print(f"  - Linhas: {len(df)}")
        print(f"  - Colunas: {list(df.columns)}")
        
        # Mapeia colunas da planilha
        mapeamento_colunas = {}
        for col in df.columns:
            col_lower = col.lower().strip()
            if 'símbolo' in col_lower or 'simbolo' in col_lower:
                mapeamento_colunas['simbolo'] = col
            elif 'categoria' in col_lower:
                mapeamento_colunas['categoria'] = col
            elif 'nivel' in col_lower:
                mapeamento_colunas['nivel'] = col
            elif 'valor' in col_lower:
                mapeamento_colunas['valor'] = col
        
        print(f"  - Mapeamento de colunas: {mapeamento_colunas}")
        
        # Verifica se todas as colunas necessárias estão presentes
        colunas_necessarias = ['simbolo', 'categoria', 'valor']
        for col in colunas_necessarias:
            if col not in mapeamento_colunas:
                print(f"ERRO: Coluna '{col}' não encontrada na planilha")
                return None
        
        # Renomeia colunas
        df = df.rename(columns=mapeamento_colunas)
        
        # Limpa dados
        print("\nLimpando dados...")
        df = df.dropna(subset=['simbolo', 'categoria', 'valor'])
        df = df[df['simbolo'].astype(str).str.strip() != '']
        df = df[df['categoria'].astype(str).str.strip() != '']
        
        # Preenche nivel se não existir
        if 'nivel' not in df.columns:
            df['nivel'] = None
        
        print(f"Dados limpos: {len(df)} registros")
        
        # Mostra amostras
        print(f"\nAmostra dos dados (primeiros 5):")
        for i, row in df.head(5).iterrows():
            simbolo = row['simbolo']
            categoria = row['categoria']
            nivel = row.get('nivel', 'N/A')
            valor = row['valor']
            print(f"  {i+1}. {simbolo} | {categoria} | {nivel} | {valor}")
        
        return df
        
    except Exception as e:
        print(f"Erro ao carregar planilha: {e}")
        import traceback
        traceback.print_exc()
        return None

def processar_nivel(nivel_raw):
    """
    Processa o campo nivel para extrair o número.
    """
    if pd.isna(nivel_raw) or nivel_raw is None:
        return None
    
    nivel_str = str(nivel_raw).strip()
    
    # Extrai número da nivel (ex: "Tipologia: 03" -> "3")
    match = re.search(r'(\d+)', nivel_str)
    if match:
        return str(int(match.group(1)))  # Remove zeros à esquerda
    
    return None

def criar_caracteristica_busca(simbolo, categoria, nivel):
    """
    Cria string de característica para busca baseada nos dados da planilha.
    """
    caracteristica = f"{simbolo} - {categoria}"
    
    if nivel:
        caracteristica += f" - {nivel}"
    
    return caracteristica.upper()

def buscar_registros_para_atualizar(df_planilha):
    """
    Busca registros na tabela RAMIFICADO que correspondem aos dados da planilha.
    """
    try:
        print(f"\n=== BUSCANDO REGISTROS PARA ATUALIZAR ===")
        
        registros_encontrados = []
        registros_nao_encontrados = []
        
        for index, row in df_planilha.iterrows():
            simbolo = str(row['simbolo']).strip()
            categoria = str(row['categoria']).strip()
            nivel_raw = row.get('nivel')
            valor = float(row['valor'])
            
            # Processa nivel
            nivel = processar_nivel(nivel_raw)
            
            # Cria característica de busca
            caracteristica_busca = criar_caracteristica_busca(simbolo, categoria, nivel)
            
            print(f"\n[{index+1}/{len(df_planilha)}] Processando: {caracteristica_busca}")
            print(f"  Valor a ser atualizado: {valor}")
            
            # Busca registros que correspondem
            query_buscar = text("""
                SELECT id, caracteristica, valor_unitario
                FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
                WHERE UPPER(caracteristica) LIKE :caracteristica_pattern
            """)
            
            # Busca com padrão flexível
            pattern = f"%{caracteristica_busca}%"
            registros_db = db.session.execute(query_buscar, {
                'caracteristica_pattern': pattern
            }).fetchall()
            
            if registros_db:
                print(f"  Encontrados {len(registros_db)} registros:")
                for reg in registros_db:
                    print(f"    - ID {reg.id}: {reg.caracteristica} (atual: {reg.valor_unitario})")
                    registros_encontrados.append({
                        'id': reg.id,
                        'caracteristica': reg.caracteristica,
                        'valor_atual': reg.valor_unitario,
                        'valor_novo': valor,
                        'simbolo_planilha': simbolo,
                        'categoria_planilha': categoria,
                        'nivel_planilha': nivel
                    })
                
                # Busca duplicatas baseadas no mapeamento
                simbolos_duplicatas = DUPLICATAS_MAPPING.get(simbolo, [simbolo])
                
                for simbolo_dup in simbolos_duplicatas:
                    if simbolo_dup != simbolo:  # Evita buscar o mesmo símbolo novamente
                        caracteristica_dup = criar_caracteristica_busca(simbolo_dup, categoria, nivel)
                        pattern_dup = f"%{caracteristica_dup}%"
                        
                        registros_dup = db.session.execute(query_buscar, {
                            'caracteristica_pattern': pattern_dup
                        }).fetchall()
                        
                        if registros_dup:
                            print(f"  Duplicatas encontradas para {simbolo_dup}: {len(registros_dup)}")
                            for reg_dup in registros_dup:
                                print(f"    - ID {reg_dup.id}: {reg_dup.caracteristica} (atual: {reg_dup.valor_unitario})")
                                registros_encontrados.append({
                                    'id': reg_dup.id,
                                    'caracteristica': reg_dup.caracteristica,
                                    'valor_atual': reg_dup.valor_unitario,
                                    'valor_novo': valor,
                                    'simbolo_planilha': simbolo,
                                    'categoria_planilha': categoria,
                                    'nivel_planilha': nivel,
                                    'is_duplicata': True,
                                    'simbolo_original': simbolo,
                                    'simbolo_duplicata': simbolo_dup
                                })
            else:
                print(f"  ❌ Nenhum registro encontrado")
                registros_nao_encontrados.append({
                    'simbolo': simbolo,
                    'categoria': categoria,
                    'nivel': nivel,
                    'caracteristica_busca': caracteristica_busca,
                    'valor': valor
                })
        
        print(f"\n--- RESUMO DA BUSCA ---")
        print(f"Registros encontrados para atualização: {len(registros_encontrados)}")
        print(f"Registros não encontrados: {len(registros_nao_encontrados)}")
        
        if registros_nao_encontrados:
            print(f"\nRegistros não encontrados (primeiros 5):")
            for i, nao_encontrado in enumerate(registros_nao_encontrados[:5]):
                print(f"  {i+1}. {nao_encontrado['caracteristica_busca']} (valor: {nao_encontrado['valor']})")
        
        return registros_encontrados, registros_nao_encontrados
        
    except Exception as e:
        print(f"Erro ao buscar registros: {e}")
        import traceback
        traceback.print_exc()
        return [], []

def atualizar_valores_unitarios(registros_encontrados):
    """
    Atualiza os valores unitários na tabela RAMIFICADO.
    """
    try:
        print(f"\n=== ATUALIZANDO VALORES UNITÁRIOS ===")
        
        if not registros_encontrados:
            print("Nenhum registro para atualizar.")
            return True
        
        atualizados = 0
        erros = 0
        ja_atualizados = 0
        
        for registro in registros_encontrados:
            try:
                id_registro = registro['id']
                valor_atual = registro['valor_atual']
                valor_novo = registro['valor_novo']
                caracteristica = registro['caracteristica']
                
                # Verifica se já tem o valor correto
                if valor_atual == valor_novo:
                    ja_atualizados += 1
                    print(f"  ✅ ID {id_registro}: Já tem valor correto ({valor_atual})")
                    continue
                
                print(f"\n  Atualizando ID {id_registro}:")
                print(f"    Característica: {caracteristica}")
                print(f"    Valor atual: {valor_atual} → Valor novo: {valor_novo}")
                
                if registro.get('is_duplicata'):
                    print(f"    🔄 Duplicata: {registro['simbolo_original']} → {registro['simbolo_duplicata']}")
                
                # Executa atualização
                query_update = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_RAMIFICADO
                    SET 
                        valor_unitario = :valor_novo,
                        atualizado_em = :atualizado_em
                    WHERE id = :id_registro
                """)
                
                resultado = db.session.execute(query_update, {
                    'valor_novo': valor_novo,
                    'atualizado_em': datetime.now(),
                    'id_registro': id_registro
                })
                
                if resultado.rowcount > 0:
                    atualizados += 1
                    print(f"    ✅ ATUALIZADO com sucesso")
                else:
                    erros += 1
                    print(f"    ❌ ERRO: Falha na atualização")
                
                # Commit a cada 50 registros
                if (atualizados + erros + ja_atualizados) % 50 == 0:
                    db.session.commit()
                    print(f"    💾 COMMIT após {atualizados + erros + ja_atualizados} registros processados")
                
            except Exception as e:
                print(f"    ❌ ERRO: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        print(f"\n--- RESUMO ATUALIZAÇÃO ---")
        print(f"Registros processados: {len(registros_encontrados)}")
        print(f"Registros atualizados: {atualizados}")
        print(f"Já tinham valor correto: {ja_atualizados}")
        print(f"Erros: {erros}")
        print(f"Taxa de sucesso: {((atualizados + ja_atualizados) / len(registros_encontrados) * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro ao atualizar valores: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

def gerar_relatorio_final():
    """
    Gera relatório final após as atualizações.
    """
    try:
        print(f"\n=== RELATÓRIO FINAL ===")
        
        # Estatísticas finais
        query_final_stats = text("""
            SELECT 
                COUNT(*) as total_registros,
                COUNT(CASE WHEN valor_unitario IS NOT NULL THEN 1 END) as com_valor_unitario,
                COUNT(CASE WHEN valor_unitario IS NULL THEN 1 END) as sem_valor_unitario,
                AVG(CASE WHEN valor_unitario IS NOT NULL THEN valor_unitario END) as valor_medio
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
        """)
        
        stats = db.session.execute(query_final_stats).first()
        
        print(f"SGDP_SISTEMA_DE_FCS_RAMIFICADO (após atualização):")
        print(f"  - Total de registros: {stats.total_registros}")
        print(f"  - Com valor_unitario: {stats.com_valor_unitario}")
        print(f"  - Sem valor_unitario: {stats.sem_valor_unitario}")
        print(f"  - Valor médio: {stats.valor_medio:.2f}" if stats.valor_medio else "  - Valor médio: N/A")
        
        # Exemplos de registros atualizados
        query_exemplos_atualizados = text("""
            SELECT TOP 10 caracteristica, valor_unitario
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            WHERE valor_unitario IS NOT NULL
            ORDER BY atualizado_em DESC
        """)
        
        exemplos = db.session.execute(query_exemplos_atualizados).fetchall()
        
        if exemplos:
            print(f"\nExemplos de registros com valor_unitario:")
            for exemplo in exemplos:
                print(f"  - {exemplo.caracteristica} | Valor: {exemplo.valor_unitario}")
        
        return True
        
    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_atualizacao_valores_unitarios():
    """
    Função principal para executar a atualização dos valores unitários.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== ATUALIZAÇÃO DE VALORES UNITÁRIOS ===\n")
        
        # 1. Análise inicial
        print("ETAPA 1: Analisando estrutura atual...")
        if not analisar_estrutura_atual():
            print("Falha na análise inicial!")
            return False
        
        # 2. Carregamento da planilha
        print(f"\nETAPA 2: Carregando dados da planilha...")
        df_planilha = carregar_dados_planilha()
        
        if df_planilha is None:
            print("Falha no carregamento da planilha!")
            return False
        
        # 3. Busca de registros
        print(f"\nETAPA 3: Buscando registros para atualizar...")
        registros_encontrados, registros_nao_encontrados = buscar_registros_para_atualizar(df_planilha)
        
        # 4. Confirmação
        print(f"\n--- CONFIRMAÇÃO ---")
        print(f"Registros encontrados para atualização: {len(registros_encontrados)}")
        print(f"Registros não encontrados: {len(registros_nao_encontrados)}")
        
        if len(registros_encontrados) == 0:
            print("Nenhum registro para atualizar. Processo finalizado.")
            return True
        
        resposta = input(f"\nDeseja prosseguir com a atualização? (s/n): ").strip().lower()
        
        if resposta != 's':
            print("Operação cancelada pelo usuário.")
            return False
        
        # 5. Atualização
        print(f"\nETAPA 4: Atualizando valores unitários...")
        if not atualizar_valores_unitarios(registros_encontrados):
            print("Falha na atualização!")
            return False
        
        # 6. Relatório final
        print(f"\nETAPA 5: Gerando relatório final...")
        gerar_relatorio_final()
        
        print(f"\n=== ATUALIZAÇÃO CONCLUÍDA COM SUCESSO ===")
        return True

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    try:
        executar_atualizacao_valores_unitarios()
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
        import traceback
        traceback.print_exc()