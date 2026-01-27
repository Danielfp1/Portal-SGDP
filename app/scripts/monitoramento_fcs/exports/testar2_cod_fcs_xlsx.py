# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular a coluna 'cod_fc' na tabela sgdp_ocorrencias_detalhes.xlsx
   usando dados da tabela fc_categorizado.xlsx baseado no tipo_de_ocorrencia."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import pandas as pd
import os
from datetime import datetime

# =================================================================================================================================================================
# Funções de Carregamento e Validação
# =================================================================================================================================================================

def solicitar_diretorio():
    """
    Solicita ao usuário o diretório onde estão os arquivos Excel.
    """
    print("=== CONFIGURAÇÃO DE DIRETÓRIO ===")
    print("Digite o caminho do diretório onde estão os arquivos Excel:")
    print("Exemplo: C:\Users\usuario\Documents\dados_fcs")
    
    diretorio = input("Diretório: ").strip()
    
    # Remove aspas se existirem
    diretorio = diretorio.strip('"').strip("'")
    
    # Verifica se o diretório existe
    if not os.path.exists(diretorio):
        print(f"❌ ERRO: Diretório não encontrado: {diretorio}")
        return None
    
    print(f"✅ Diretório válido: {diretorio}")
    return diretorio

def carregar_arquivo_excel(caminho_arquivo, nome_arquivo):
    """
    Carrega um arquivo Excel e retorna o DataFrame.
    """
    try:
        print(f"\n--- CARREGANDO {nome_arquivo} ---")
        print(f"Caminho: {caminho_arquivo}")
        
        if not os.path.exists(caminho_arquivo):
            print(f"❌ ERRO: Arquivo não encontrado: {caminho_arquivo}")
            return None
        
        # Carrega o arquivo
        df = pd.read_excel(caminho_arquivo)
        
        print(f"✅ Arquivo carregado com sucesso!")
        print(f"   Linhas: {len(df)}")
        print(f"   Colunas: {len(df.columns)}")
        print(f"   Colunas disponíveis: {list(df.columns)}")
        
        return df
        
    except Exception as e:
        print(f"❌ ERRO ao carregar {nome_arquivo}: {e}")
        import traceback
        traceback.print_exc()
        return None

def validar_colunas_necessarias(df, nome_arquivo, colunas_necessarias):
    """
    Valida se o DataFrame possui as colunas necessárias.
    """
    try:
        print(f"\n--- VALIDANDO COLUNAS DE {nome_arquivo} ---")
        
        colunas_faltantes = []
        for coluna in colunas_necessarias:
            if coluna not in df.columns:
                colunas_faltantes.append(coluna)
        
        if colunas_faltantes:
            print(f"❌ ERRO: Colunas faltantes em {nome_arquivo}:")
            for coluna in colunas_faltantes:
                print(f"   - {coluna}")
            
            print(f"\nColunas disponíveis:")
            for i, coluna in enumerate(df.columns):
                print(f"   {i+1:2d}. {coluna}")
            
            return False
        
        print(f"✅ Todas as colunas necessárias estão presentes!")
        for coluna in colunas_necessarias:
            print(f"   ✓ {coluna}")
        
        return True
        
    except Exception as e:
        print(f"❌ ERRO na validação de colunas: {e}")
        return False

# =================================================================================================================================================================
# Funções de Análise dos Dados
# =================================================================================================================================================================

def analisar_dados_ocorrencias(df_ocorrencias):
    """
    Analisa os dados da tabela de ocorrências.
    """
    try:
        print(f"\n=== ANÁLISE: SGDP_OCORRENCIAS_DETALHES ===")
        
        total_registros = len(df_ocorrencias)
        print(f"Total de registros: {total_registros}")
        
        # Análise da coluna cod_fc
        if 'cod_fc' in df_ocorrencias.columns:
            cod_fc_nulos = df_ocorrencias['cod_fc'].isna().sum()
            cod_fc_vazios = (df_ocorrencias['cod_fc'] == '').sum()
            cod_fc_null_string = (df_ocorrencias['cod_fc'] == 'null').sum()
            
            total_sem_cod_fc = cod_fc_nulos + cod_fc_vazios + cod_fc_null_string
            
            print(f"\nAnálise da coluna 'cod_fc':")
            print(f"  - Valores nulos (NaN): {cod_fc_nulos}")
            print(f"  - Valores vazios (''): {cod_fc_vazios}")
            print(f"  - Valores 'null': {cod_fc_null_string}")
            print(f"  - Total SEM cod_fc: {total_sem_cod_fc}")
            print(f"  - Total COM cod_fc: {total_registros - total_sem_cod_fc}")
            print(f"  - Percentual sem cod_fc: {(total_sem_cod_fc/total_registros*100):.1f}%")
        else:
            print(f"⚠️ Coluna 'cod_fc' não encontrada!")
            total_sem_cod_fc = total_registros
        
        # Análise da coluna tipo_de_ocorrencia
        if 'tipo_de_ocorrencia' in df_ocorrencias.columns:
            tipos_unicos = df_ocorrencias['tipo_de_ocorrencia'].nunique()
            tipos_nulos = df_ocorrencias['tipo_de_ocorrencia'].isna().sum()
            
            print(f"\nAnálise da coluna 'tipo_de_ocorrencia':")
            print(f"  - Tipos únicos: {tipos_unicos}")
            print(f"  - Valores nulos: {tipos_nulos}")
            
            # Mostra os tipos mais comuns
            tipos_freq = df_ocorrencias['tipo_de_ocorrencia'].value_counts().head(10)
            print(f"\nTipos mais comuns (top 10):")
            for i, (tipo, freq) in enumerate(tipos_freq.items()):
                print(f"  {i+1:2d}. {tipo}: {freq} ocorrências")
        
        return total_sem_cod_fc
        
    except Exception as e:
        print(f"❌ ERRO na análise de ocorrências: {e}")
        return 0

def analisar_dados_fc_categorizado(df_fc):
    """
    Analisa os dados da tabela fc_categorizado.
    """
    try:
        print(f"\n=== ANÁLISE: FC_CATEGORIZADO ===")
        
        total_registros = len(df_fc)
        print(f"Total de registros: {total_registros}")
        
        # Análise da coluna cod
        if 'cod' in df_fc.columns:
            cod_nulos = df_fc['cod'].isna().sum()
            cod_unicos = df_fc['cod'].nunique()
            
            print(f"\nAnálise da coluna 'cod':")
            print(f"  - Códigos únicos: {cod_unicos}")
            print(f"  - Valores nulos: {cod_nulos}")
            print(f"  - Valores válidos: {total_registros - cod_nulos}")
        
        # Análise da coluna tipo_de_ocorrencia
        if 'tipo_de_ocorrencia' in df_fc.columns:
            tipos_unicos = df_fc['tipo_de_ocorrencia'].nunique()
            tipos_nulos = df_fc['tipo_de_ocorrencia'].isna().sum()
            
            print(f"\nAnálise da coluna 'tipo_de_ocorrencia':")
            print(f"  - Tipos únicos: {tipos_unicos}")
            print(f"  - Valores nulos: {tipos_nulos}")
            
            # Mostra alguns exemplos
            print(f"\nExemplos de mapeamento (primeiros 10):")
            for i, (_, row) in enumerate(df_fc.head(10).iterrows()):
                print(f"  {i+1:2d}. {row['tipo_de_ocorrencia']} → {row['cod']}")
        
        return True
        
    except Exception as e:
        print(f"❌ ERRO na análise de FC categorizado: {e}")
        return False

# =================================================================================================================================================================
# Funções de Processamento
# =================================================================================================================================================================

def criar_mapeamento_cod_fc(df_fc):
    """
    Cria um dicionário de mapeamento tipo_de_ocorrencia → cod.
    """
    try:
        print(f"\n=== CRIANDO MAPEAMENTO COD_FC ===")
        
        # Remove registros com valores nulos
        df_fc_limpo = df_fc.dropna(subset=['tipo_de_ocorrencia', 'cod'])
        
        print(f"Registros após limpeza: {len(df_fc_limpo)} (removidos {len(df_fc) - len(df_fc_limpo)} nulos)")
        
        # Cria o mapeamento
        mapeamento = {}
        duplicados = 0
        
        for _, row in df_fc_limpo.iterrows():
            tipo = str(row['tipo_de_ocorrencia']).strip()
            cod = str(row['cod']).strip()
            
            if tipo in mapeamento:
                if mapeamento[tipo] != cod:
                    duplicados += 1
                    print(f"⚠️ Conflito encontrado para '{tipo}':")
                    print(f"   Existente: {mapeamento[tipo]}")
                    print(f"   Novo: {cod}")
                    print(f"   Mantendo o existente.")
            else:
                mapeamento[tipo] = cod
        
        print(f"\nMapeamento criado:")
        print(f"  - Tipos mapeados: {len(mapeamento)}")
        print(f"  - Conflitos encontrados: {duplicados}")
        
        # Mostra alguns exemplos
        print(f"\nExemplos do mapeamento (primeiros 10):")
        for i, (tipo, cod) in enumerate(list(mapeamento.items())[:10]):
            print(f"  {i+1:2d}. '{tipo}' → '{cod}'")
        
        return mapeamento
        
    except Exception as e:
        print(f"❌ ERRO ao criar mapeamento: {e}")
        import traceback
        traceback.print_exc()
        return {}

def popular_cod_fc(df_ocorrencias, mapeamento):
    """
    Popula a coluna cod_fc baseado no mapeamento.
    """
    try:
        print(f"\n=== POPULANDO COLUNA COD_FC ===")
        
        # Cria uma cópia para não modificar o original
        df_resultado = df_ocorrencias.copy()
        
        # Identifica registros que precisam ser populados
        mascara_nulos = (
            df_resultado['cod_fc'].isna() | 
            (df_resultado['cod_fc'] == '') | 
            (df_resultado['cod_fc'] == 'null')
        )
        
        registros_para_popular = mascara_nulos.sum()
        print(f"Registros que precisam ser populados: {registros_para_popular}")
        
        if registros_para_popular == 0:
            print("✅ Todos os registros já possuem cod_fc!")
            return df_resultado, 0, 0, 0
        
        # Estatísticas
        populados = 0
        nao_encontrados = 0
        erros = 0
        
        print(f"\nProcessando registros...")
        
        for index, row in df_resultado[mascara_nulos].iterrows():
            try:
                tipo_ocorrencia = str(row['tipo_de_ocorrencia']).strip()
                
                if tipo_ocorrencia in mapeamento:
                    cod_fc = mapeamento[tipo_ocorrencia]
                    df_resultado.at[index, 'cod_fc'] = cod_fc
                    populados += 1
                    
                    if populados % 100 == 0:
                        print(f"  Populados: {populados}/{registros_para_popular}")
                else:
                    nao_encontrados += 1
                    if nao_encontrados <= 10:  # Mostra apenas os primeiros 10
                        print(f"  ⚠️ Tipo não encontrado: '{tipo_ocorrencia}'")
                
            except Exception as e:
                erros += 1
                if erros <= 5:  # Mostra apenas os primeiros 5 erros
                    print(f"  ❌ Erro no índice {index}: {e}")
        
        # Relatório final
        print(f"\n=== RESULTADO DA POPULAÇÃO ===")
        print(f"Registros processados: {registros_para_popular}")
        print(f"Populados com sucesso: {populados}")
        print(f"Não encontrados no mapeamento: {nao_encontrados}")
        print(f"Erros encontrados: {erros}")
        print(f"Taxa de sucesso: {(populados/registros_para_popular*100):.1f}%")
        
        return df_resultado, populados, nao_encontrados, erros
        
    except Exception as e:
        print(f"❌ ERRO ao popular cod_fc: {e}")
        import traceback
        traceback.print_exc()
        return df_ocorrencias, 0, 0, 1

# =================================================================================================================================================================
# Funções de Salvamento
# =================================================================================================================================================================

def salvar_arquivo_resultado(df_resultado, caminho_original, populados):
    """
    Salva o arquivo resultado com backup do original.
    """
    try:
        print(f"\n=== SALVANDO ARQUIVO RESULTADO ===")
        
        if populados == 0:
            print("Nenhuma alteração foi feita. Arquivo não será salvo.")
            return False
        
        # Cria backup do arquivo original
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        caminho_backup = caminho_original.replace('.xlsx', f'_backup_{timestamp}.xlsx')
        
        print(f"Criando backup: {caminho_backup}")
        df_original = pd.read_excel(caminho_original)
        df_original.to_excel(caminho_backup, index=False)
        print(f"✅ Backup criado com sucesso!")
        
        # Salva o arquivo resultado
        print(f"Salvando arquivo atualizado: {caminho_original}")
        df_resultado.to_excel(caminho_original, index=False)
        print(f"✅ Arquivo atualizado salvo com sucesso!")
        
        # Cria também uma versão com timestamp
        caminho_resultado = caminho_original.replace('.xlsx', f'_atualizado_{timestamp}.xlsx')
        df_resultado.to_excel(caminho_resultado, index=False)
        print(f"✅ Versão com timestamp salva: {caminho_resultado}")
        
        return True
        
    except Exception as e:
        print(f"❌ ERRO ao salvar arquivo: {e}")
        import traceback
        traceback.print_exc()
        return False

def gerar_relatorio_detalhado(df_original, df_resultado, populados, nao_encontrados, erros, caminho_diretorio):
    """
    Gera um relatório detalhado do processo.
    """
    try:
        print(f"\n=== GERANDO RELATÓRIO DETALHADO ===")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        caminho_relatorio = os.path.join(caminho_diretorio, f"relatorio_cod_fc_{timestamp}.txt")
        
        with open(caminho_relatorio, 'w', encoding='utf-8') as f:
            f.write("RELATÓRIO DE POPULAÇÃO COD_FC\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n")
            
            f.write("RESUMO:\n")
            f.write(f"  Total de registros: {len(df_original)}\n")
            f.write(f"  Registros populados: {populados}\n")
            f.write(f"  Não encontrados: {nao_encontrados}\n")
            f.write(f"  Erros: {erros}\n")
            f.write(f"  Taxa de sucesso: {(populados/(populados+nao_encontrados+erros)*100):.1f}%\n\n")
            
            # Análise antes/depois
            cod_fc_nulos_antes = (
                df_original['cod_fc'].isna().sum() + 
                (df_original['cod_fc'] == '').sum() + 
                (df_original['cod_fc'] == 'null').sum()
            )
            
            cod_fc_nulos_depois = (
                df_resultado['cod_fc'].isna().sum() + 
                (df_resultado['cod_fc'] == '').sum() + 
                (df_resultado['cod_fc'] == 'null').sum()
            )
            
            f.write("ANTES/DEPOIS:\n")
            f.write(f"  Registros sem cod_fc (antes): {cod_fc_nulos_antes}\n")
            f.write(f"  Registros sem cod_fc (depois): {cod_fc_nulos_depois}\n")
            f.write(f"  Melhoria: {cod_fc_nulos_antes - cod_fc_nulos_depois} registros\n\n")
            
            # Tipos não encontrados
            if nao_encontrados > 0:
                f.write("TIPOS NÃO ENCONTRADOS:\n")
                mascara_nulos = (
                    df_resultado['cod_fc'].isna() | 
                    (df_resultado['cod_fc'] == '') | 
                    (df_resultado['cod_fc'] == 'null')
                )
                tipos_nao_encontrados = df_resultado[mascara_nulos]['tipo_de_ocorrencia'].value_counts()
                
                for tipo, freq in tipos_nao_encontrados.items():
                    f.write(f"  - {tipo}: {freq} ocorrências\n")
        
        print(f"✅ Relatório salvo: {caminho_relatorio}")
        return caminho_relatorio
        
    except Exception as e:
        print(f"❌ ERRO ao gerar relatório: {e}")
        return None

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_populacao_cod_fc():
    """
    Executa todo o processo de população da coluna cod_fc.
    """
    try:
        print("=" * 80)
        print("SCRIPT DE POPULAÇÃO COD_FC")
        print("=" * 80)
        
        # 1. Solicita diretório
        diretorio = solicitar_diretorio()
        if not diretorio:
            return False
        
        # 2. Define caminhos dos arquivos
        caminho_ocorrencias = os.path.join(diretorio, "sgdp_ocorrencias_detalhes.xlsx")
        caminho_fc_categorizado = os.path.join(diretorio, "fc_categorizado.xlsx")
        
        # 3. Carrega arquivo de ocorrências
        df_ocorrencias = carregar_arquivo_excel(caminho_ocorrencias, "sgdp_ocorrencias_detalhes.xlsx")
        if df_ocorrencias is None:
            return False
        
        # 4. Valida colunas do arquivo de ocorrências
        colunas_necessarias_ocorrencias = ['tipo_de_ocorrencia', 'cod_fc']
        if not validar_colunas_necessarias(df_ocorrencias, "sgdp_ocorrencias_detalhes.xlsx", colunas_necessarias_ocorrencias):
            return False
        
        # 5. Carrega arquivo fc_categorizado
        df_fc = carregar_arquivo_excel(caminho_fc_categorizado, "fc_categorizado.xlsx")
        if df_fc is None:
            return False
        
        # 6. Valida colunas do arquivo fc_categorizado
        colunas_necessarias_fc = ['tipo_de_ocorrencia', 'cod']
        if not validar_colunas_necessarias(df_fc, "fc_categorizado.xlsx", colunas_necessarias_fc):
            return False
        
        # 7. Analisa dados
        total_sem_cod_fc = analisar_dados_ocorrencias(df_ocorrencias)
        analisar_dados_fc_categorizado(df_fc)
        
        if total_sem_cod_fc == 0:
            print("\n✅ Todos os registros já possuem cod_fc. Nenhuma ação necessária.")
            return True
        
        # 8. Cria mapeamento
        mapeamento = criar_mapeamento_cod_fc(df_fc)
        if not mapeamento:
            print("❌ Falha ao criar mapeamento!")
            return False
        
        # 9. Confirma execução
        print(f"\n--- CONFIRMAÇÃO ---")
        print(f"Registros para popular: {total_sem_cod_fc}")
        print(f"Tipos mapeados disponíveis: {len(mapeamento)}")
        
        resposta = input(f"\nDeseja prosseguir com a população? (s/n): ").strip().lower()
        
        if resposta not in ['s', 'sim', 'y', 'yes']:
            print("Operação cancelada pelo usuário.")
            return False
        
        # 10. Popula cod_fc
        df_resultado, populados, nao_encontrados, erros = popular_cod_fc(df_ocorrencias, mapeamento)
        
        # 11. Salva resultado
        if populados > 0:
            sucesso_salvamento = salvar_arquivo_resultado(df_resultado, caminho_ocorrencias, populados)
            
            if sucesso_salvamento:
                # 12. Gera relatório
                gerar_relatorio_detalhado(df_ocorrencias, df_resultado, populados, nao_encontrados, erros, diretorio)
                
                print(f"\n✅ PROCESSO CONCLUÍDO COM SUCESSO!")
                print(f"   Registros populados: {populados}")
                print(f"   Taxa de sucesso: {(populados/(populados+nao_encontrados+erros)*100):.1f}%")
                return True
            else:
                print(f"\n❌ Erro ao salvar arquivo!")
                return False
        else:
            print(f"\n⚠️ Nenhum registro foi populado.")
            return False
        
    except Exception as e:
        print(f"❌ ERRO GERAL: {e}")
        import traceback
        traceback.print_exc()
        return False

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    try:
        executar_populacao_cod_fc()
        
    except KeyboardInterrupt:
        print("\n\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"\nErro inesperado: {e}")
        import traceback
        traceback.print_exc()
    
    input("\nPressione Enter para sair...")