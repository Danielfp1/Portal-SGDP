# =================================================================================================================================================================
# Script Corrigido - Formatação Consistente de cod_fc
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
# Função de Normalização
# =================================================================================================================================================================

# =================================================================================================================================================================
# Funções de Normalização Atualizadas
# =================================================================================================================================================================

def normalizar_cod_fc(valor):
    """
    Normaliza cod_fc para formato consistente (remove .0 e converte para string).
    """
    if valor is None or valor == '' or str(valor).lower() in ['nan', 'none']:
        return None
    
    try:
        # Converte para float primeiro para lidar com strings como "218.0"
        valor_float = float(valor)
        
        # Se é um número inteiro (sem parte decimal), converte para int
        if valor_float.is_integer():
            return str(int(valor_float))
        else:
            # Se tem parte decimal, mantém como float mas formata
            return str(valor_float)
    except (ValueError, TypeError):
        # Se não conseguir converter, retorna como string limpa
        return str(valor).strip()

def normalizar_rubrica(valor):
    """
    Normaliza rubrica para formato inteiro (remove .0 e converte para int).
    """
    if valor is None or valor == '' or str(valor).lower() in ['nan', 'none', '0', '0.0']:
        return None
    
    try:
        # Converte para float primeiro para lidar com strings como "100554.0"
        valor_float = float(valor)
        
        # Se é um número inteiro (sem parte decimal), converte para int
        if valor_float.is_integer():
            return int(valor_float)
        else:
            # Se tem parte decimal, arredonda para int
            return int(round(valor_float))
    except (ValueError, TypeError):
        # Se não conseguir converter, tenta converter string diretamente
        try:
            return int(str(valor).strip().split('.')[0])
        except:
            return None

# =================================================================================================================================================================
# Função Atualizada
# =================================================================================================================================================================

def buscar_rubricas_para_cod_fcs(df, cod_fcs_procurados):
    """
    Busca rubricas no DataFrame para os cod_fc específicos com normalização.
    """
    try:
        print(f"\n=== BUSCANDO RUBRICAS PARA {len(cod_fcs_procurados)} COD_FC ===")
        
        # Verifica se as colunas necessárias existem
        if 'detalhe_cod_fc' not in df.columns:
            print("ERRO: Coluna 'detalhe_cod_fc' não encontrada!")
            return {}
        
        if 'rubrica' not in df.columns:
            print("ERRO: Coluna 'rubrica' não encontrada!")
            return {}
        
        tem_detalhe_cod_rubrica = 'detalhe_cod_rubrica' in df.columns
        print(f"Coluna 'detalhe_cod_rubrica' disponível: {tem_detalhe_cod_rubrica}")
        
        # Filtra DataFrame e normaliza cod_fc
        df_valido = df[df['detalhe_cod_fc'].notna()].copy()
        
        # Adiciona coluna normalizada
        df_valido['cod_fc_normalizado'] = df_valido['detalhe_cod_fc'].apply(normalizar_cod_fc)
        
        # Remove registros onde normalização falhou
        df_valido = df_valido[df_valido['cod_fc_normalizado'].notna()]
        
        print(f"Registros com cod_fc válido no Excel: {len(df_valido)}")
        
        # Mostra alguns exemplos de normalização
        print("\nExemplos de normalização no Excel (original -> normalizado):")
        for i, (_, row) in enumerate(df_valido.head(10).iterrows()):
            original = row['detalhe_cod_fc']
            normalizado = row['cod_fc_normalizado']
            print(f"  {i+1:2d}. {original} -> {normalizado}")
        
        # Busca rubricas para cada cod_fc procurado
        mapeamento_encontrado = {}
        cod_fcs_nao_encontrados = []
        
        print("\nBuscando rubricas...")
        print("="*80)
        
        for i, cod_fc_procurado in enumerate(cod_fcs_procurados.keys()):
            print(f"\n[{i+1:3d}/{len(cod_fcs_procurados)}] Buscando cod_fc: {cod_fc_procurado}")
            
            # Filtra registros para este cod_fc específico (normalizado)
            registros_cod_fc = df_valido[df_valido['cod_fc_normalizado'] == cod_fc_procurado]
            
            if len(registros_cod_fc) == 0:
                print(f"  RESULTADO: Não encontrado no Excel")
                cod_fcs_nao_encontrados.append(cod_fc_procurado)
                continue
            
            print(f"  Encontrados {len(registros_cod_fc)} registros no Excel")
            
            # Busca rubrica usando a lógica: rubrica principal, se 0 então detalhe_cod_rubrica
            rubrica_encontrada = None
            
            for _, row in registros_cod_fc.iterrows():
                rubrica_principal = row['rubrica']
                
                # ✅ CORRIGIDO: Normaliza rubrica principal
                rubrica_normalizada = normalizar_rubrica(rubrica_principal)
                
                # Verifica se rubrica principal é válida
                if rubrica_normalizada is not None and rubrica_normalizada != 0:
                    rubrica_encontrada = rubrica_normalizada
                    print(f"  RUBRICA: {rubrica_encontrada} (da coluna 'rubrica', original: {rubrica_principal})")
                    break
                    
                elif tem_detalhe_cod_rubrica:
                    # Se rubrica principal é 0 ou inválida, tenta detalhe_cod_rubrica
                    rubrica_detalhe = row['detalhe_cod_rubrica']
                    
                    # ✅ CORRIGIDO: Normaliza rubrica detalhe
                    rubrica_detalhe_normalizada = normalizar_rubrica(rubrica_detalhe)
                    
                    if rubrica_detalhe_normalizada is not None and rubrica_detalhe_normalizada != 0:
                        rubrica_encontrada = rubrica_detalhe_normalizada
                        print(f"  RUBRICA: {rubrica_encontrada} (da coluna 'detalhe_cod_rubrica', original: {rubrica_detalhe})")
                        break
            
            if rubrica_encontrada is not None:
                mapeamento_encontrado[cod_fc_procurado] = rubrica_encontrada
                print(f"  RESULTADO: SUCESSO - Rubrica {rubrica_encontrada}")
            else:
                print(f"  RESULTADO: Nenhuma rubrica válida encontrada")
                cod_fcs_nao_encontrados.append(cod_fc_procurado)
        
        # Relatório final
        print("\n" + "="*80)
        print("=== RESUMO DA BUSCA DE RUBRICAS ===")
        print(f"Total de cod_fc procurados: {len(cod_fcs_procurados)}")
        print(f"Rubricas encontradas: {len(mapeamento_encontrado)}")
        print(f"Cod_fc não encontrados: {len(cod_fcs_nao_encontrados)}")
        print(f"Taxa de sucesso: {(len(mapeamento_encontrado) / len(cod_fcs_procurados) * 100):.1f}%")
        
        if mapeamento_encontrado:
            print(f"\nExemplos de rubricas encontradas (primeiros 10):")
            for i, (cod_fc, rubrica) in enumerate(list(mapeamento_encontrado.items())[:10]):
                print(f"  {i+1:2d}. cod_fc: {cod_fc} -> rubrica: {rubrica} (tipo: {type(rubrica).__name__})")
            if len(mapeamento_encontrado) > 10:
                print(f"  ... e mais {len(mapeamento_encontrado) - 10}")
        
        return mapeamento_encontrado
        
    except Exception as e:
        print(f"Erro ao buscar rubricas: {e}")
        import traceback
        traceback.print_exc()
        return {}

def atualizar_rubricas_na_tabela(mapeamento_rubricas, cod_fcs_info):
    """
    Atualiza as rubricas na tabela ramificada usando os valores originais.
    """
    try:
        print(f"\n=== ATUALIZANDO RUBRICAS NA TABELA ===")
        
        if not mapeamento_rubricas:
            print("Nenhuma rubrica para atualizar!")
            return False
        
        # Contadores
        atualizados = 0
        ja_corretos = 0
        erros = 0
        
        print(f"Iniciando atualização de {len(mapeamento_rubricas)} cod_fc...")
        
        # Atualiza cada cod_fc
        for i, (cod_fc_normalizado, nova_rubrica) in enumerate(mapeamento_rubricas.items()):
            try:
                # Pega o valor original do cod_fc da tabela
                cod_fc_original = cod_fcs_info[cod_fc_normalizado]['cod_fc_original']
                
                print(f"\n[{i+1:3d}/{len(mapeamento_rubricas)}] Atualizando cod_fc: {cod_fc_original} (norm: {cod_fc_normalizado})")
                print(f"  Nova rubrica: {nova_rubrica} (tipo: {type(nova_rubrica).__name__})")
                
                # ✅ VALIDAÇÃO: Garante que nova_rubrica é int
                if not isinstance(nova_rubrica, int):
                    print(f"  AVISO: Convertendo rubrica {nova_rubrica} para int")
                    nova_rubrica = int(nova_rubrica)
                
                # Busca registros para atualizar usando o valor original
                query_buscar = text("""
                    SELECT id, fc_id, cod_fc, rubrica, caracteristica
                    FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
                    WHERE cod_fc = :cod_fc_original
                """)
                
                registros = db.session.execute(query_buscar, {'cod_fc_original': cod_fc_original}).fetchall()
                
                print(f"  Encontrados {len(registros)} registros para atualizar")
                
                # Atualiza cada registro
                for j, registro in enumerate(registros):
                    rubrica_atual = registro.rubrica
                    
                    # ✅ CORRIGIDO: Comparação correta (int com int)
                    if rubrica_atual != nova_rubrica:
                        query_update = text("""
                            UPDATE SGDP_SISTEMA_DE_FCS_RAMIFICADO 
                            SET rubrica = :nova_rubrica, atualizado_em = :atualizado_em
                            WHERE id = :registro_id
                        """)
                        
                        resultado = db.session.execute(query_update, {
                            'nova_rubrica': nova_rubrica,  # Agora é int
                            'atualizado_em': datetime.now(),
                            'registro_id': registro.id
                        })
                        
                        if resultado.rowcount > 0:
                            atualizados += 1
                            print(f"    Registro {registro.id}: {rubrica_atual} -> {nova_rubrica} (ATUALIZADO)")
                        else:
                            erros += 1
                            print(f"    Registro {registro.id}: ERRO na atualização")
                    else:
                        ja_corretos += 1
                        print(f"    Registro {registro.id}: Já estava correto ({rubrica_atual})")
                
                # Commit a cada 10 cod_fc
                if (i + 1) % 10 == 0:
                    db.session.commit()
                    print(f"\n  COMMIT realizado após {i+1} cod_fc")
                
            except Exception as e:
                print(f"  ERRO ao processar cod_fc {cod_fc_normalizado}: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        # Relatório final
        print("\n" + "="*80)
        print("=== RESUMO DA ATUALIZAÇÃO ===")
        print(f"Cod_fc processados: {len(mapeamento_rubricas)}")
        print(f"Registros atualizados: {atualizados}")
        print(f"Registros já corretos: {ja_corretos}")
        print(f"Erros encontrados: {erros}")
        
        total_processados = atualizados + ja_corretos + erros
        if total_processados > 0:
            print(f"Taxa de sucesso: {((atualizados + ja_corretos) / total_processados * 100):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"Erro geral na atualização: {e}")
        import traceback
        traceback.print_exc()
        db.session.rollback()
        return False

# =================================================================================================================================================================
# Funções Principais
# =================================================================================================================================================================

def buscar_cod_fcs_tabela_ramificada():
    """
    Busca todos os cod_fc únicos da tabela ramificada com normalização.
    """
    try:
        print("=== BUSCANDO COD_FC NA TABELA RAMIFICADA ===")
        
        query = text("""
            SELECT DISTINCT
                cod_fc,
                COUNT(*) as quantidade_registros,
                MIN(rubrica) as rubrica_atual
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            WHERE cod_fc IS NOT NULL 
            AND cod_fc != ''
            GROUP BY cod_fc
            ORDER BY cod_fc
        """)
        
        resultados = db.session.execute(query).fetchall()
        
        print(f"Encontrados {len(resultados)} cod_fc únicos na tabela ramificada")
        
        # Converte para dicionário com normalização
        cod_fcs_ramificados = {}
        cod_fcs_originais = {}  # Para debug
        
        for resultado in resultados:
            cod_fc_original = resultado.cod_fc
            cod_fc_normalizado = normalizar_cod_fc(cod_fc_original)
            
            if cod_fc_normalizado:
                cod_fcs_ramificados[cod_fc_normalizado] = {
                    'quantidade_registros': resultado.quantidade_registros,
                    'rubrica_atual': resultado.rubrica_atual,
                    'cod_fc_original': cod_fc_original
                }
                cod_fcs_originais[cod_fc_normalizado] = cod_fc_original
        
        # Mostra alguns exemplos com normalização
        print("\nExemplos de cod_fc (original -> normalizado):")
        for i, (cod_fc_norm, info) in enumerate(list(cod_fcs_ramificados.items())[:10]):
            cod_fc_orig = info['cod_fc_original']
            print(f"  {i+1:2d}. {cod_fc_orig} -> {cod_fc_norm} | registros: {info['quantidade_registros']}")
        
        if len(cod_fcs_ramificados) > 10:
            print(f"  ... e mais {len(cod_fcs_ramificados) - 10} cod_fc")
        
        return cod_fcs_ramificados
        
    except Exception as e:
        print(f"Erro ao buscar cod_fc da tabela ramificada: {e}")
        return {}

def ler_arquivo_excel():
    """
    Lê o arquivo Excel e retorna o DataFrame.
    """
    try:
        print(f"\n=== LENDO ARQUIVO EXCEL ===")
        print(f"Arquivo: {caminho_arquivo}")
        print(f"Planilha: {planilha}")
        
        if not os.path.exists(caminho_arquivo):
            print(f"ERRO: Arquivo não encontrado: {caminho_arquivo}")
            return None
        
        df = pd.read_excel(caminho_arquivo, sheet_name=planilha)
        
        print(f"Arquivo lido com sucesso!")
        print(f"  - {len(df)} registros encontrados")
        print(f"  - {len(df.columns)} colunas disponíveis")
        
        return df
        
    except Exception as e:
        print(f"Erro ao ler arquivo Excel: {e}")
        return None

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_processo_completo():
    """
    Executa o processo completo com normalização.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO COMPLETO COM NORMALIZAÇÃO ===\n")
        
        # 1. Busca cod_fc na tabela ramificada
        print("ETAPA 1: Buscando cod_fc na tabela ramificada...")
        cod_fcs_ramificados = buscar_cod_fcs_tabela_ramificada()
        
        if not cod_fcs_ramificados:
            print("Nenhum cod_fc encontrado na tabela ramificada!")
            return False
        
        # 2. Lê arquivo Excel
        print("\nETAPA 2: Lendo arquivo Excel...")
        df = ler_arquivo_excel()
        
        if df is None:
            print("Falha ao ler arquivo Excel!")
            return False
        
        # 3. Busca rubricas no Excel para os cod_fc encontrados
        print("\nETAPA 3: Buscando rubricas no Excel...")
        mapeamento_rubricas = buscar_rubricas_para_cod_fcs(df, cod_fcs_ramificados)
        
        if not mapeamento_rubricas:
            print("Nenhuma rubrica encontrada no Excel!")
            return False
        
        # 4. Atualiza rubricas na tabela
        print("\nETAPA 4: Atualizando rubricas na tabela...")
        sucesso = atualizar_rubricas_na_tabela(mapeamento_rubricas, cod_fcs_ramificados)
        
        if sucesso:
            print("\n=== PROCESSO CONCLUÍDO COM SUCESSO ===")
            return True
        else:
            print("\n=== PROCESSO CONCLUÍDO COM ERROS ===")
            return False

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    print("=== SCRIPT COM NORMALIZAÇÃO DE COD_FC ===\n")
    
    executar_processo_completo()