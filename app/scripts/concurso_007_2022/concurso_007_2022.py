import pandas as pd
import pyodbc
import os
from datetime import datetime

def atualizar_dados_deficit():
    """
    Lê dados do arquivo TBETL2.XLSX e atualiza a tabela tbETL no Access
    baseado na correspondência de CPF
    """
    
    # Configurações dos arquivos
    arquivo_excel = r"C:\Users\70462036103\Downloads\TBETL2.xlsx"
    arquivo_access = r"Z:\SUPGDP\SISTEMA_SGDP\Gabriel\dashboards\concurso_007_2022.accdb"
    
    try:
        # CARREGAR DADOS DO EXCEL
        print("Carregando arquivo Excel...")
        
        # Tentar diferentes localizações para o arquivo Excel
        caminhos_excel = [
            r"C:\Users\70462036103\Downloads\TBETL2.xlsx"
        ]
        
        df_excel = None
        caminho_excel_usado = None
        
        for caminho in caminhos_excel:
            try:
                if os.path.exists(caminho):
                    df_excel = pd.read_excel(caminho)
                    caminho_excel_usado = caminho
                    print(f"✅ Arquivo Excel encontrado: {caminho}")
                    break
            except Exception as e:
                print(f"❌ Erro ao tentar ler {caminho}: {e}")
                continue
        
        if df_excel is None:
            print(f"❌ Arquivo {arquivo_excel} não encontrado nos caminhos:")
            for caminho in caminhos_excel:
                print(f"   - {caminho}")
            return False
        
        print(f"📊 Registros carregados do Excel: {len(df_excel)}")
        print(f"📋 Colunas disponíveis: {list(df_excel.columns)}")
        
        # Verificar se as colunas necessárias existem
        colunas_necessarias = ['CPF', 'aulas_deficit', 'Tipo Deficit', 'Escola deficit']
        colunas_faltantes = [col for col in colunas_necessarias if col not in df_excel.columns]
        
        if colunas_faltantes:
            print(f"❌ Colunas obrigatórias faltantes no Excel: {colunas_faltantes}")
            print(f"📋 Colunas disponíveis: {list(df_excel.columns)}")
            return False
        
        # Limpar dados do Excel
        df_excel = df_excel.dropna(subset=['CPF'])  # Remove registros sem CPF
        df_excel['CPF'] = df_excel['CPF'].astype(str).str.strip()  # Limpa CPF
        
        print(f"📊 Registros válidos após limpeza: {len(df_excel)}")
        
        # Mostrar amostra dos dados
        print(f"\n📋 Amostra dos dados do Excel (primeiros 5):")
        print(df_excel[colunas_necessarias].head().to_string(index=False))
        
        # 🗄️ CONECTAR AO ACCESS
        print(f"\n🗄️ Conectando ao banco Access...")
        
        # Tentar diferentes localizações para o arquivo Access
        caminhos_access = [
            r"Z:\SUPGDP\SISTEMA_SGDP\Gabriel\dashboards\concurso_007_2022.accdb"
        ]
        
        caminho_access_usado = None
        
        for caminho in caminhos_access:
            if os.path.exists(caminho):
                caminho_access_usado = caminho
                print(f"✅ Arquivo Access encontrado: {caminho}")
                break
        
        if not caminho_access_usado:
            print(f"❌ Arquivo {arquivo_access} não encontrado nos caminhos:")
            for caminho in caminhos_access:
                print(f"   - {caminho}")
            return False
        
        # String de conexão para Access
        connection_string = f'DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={caminho_access_usado};'
        
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            
            # Verificar se a tabela tbETL existe
            try:
                cursor.execute("SELECT COUNT(*) FROM tbETL")
                total_registros_access = cursor.fetchone()[0]
                print(f"📊 Total de registros na tabela tbETL: {total_registros_access}")
            except Exception as e:
                print(f"❌ Erro ao acessar tabela tbETL: {e}")
                return False
            
            # Verificar estrutura da tabela
            try:
                cursor.execute("SELECT TOP 1 * FROM tbETL")
                colunas_access = [column[0] for column in cursor.description]
                print(f"📋 Colunas na tabela tbETL: {colunas_access}")
                
                # Verificar se as colunas de destino existem
                colunas_destino = ['CPF', 'aulas_deficit', 'tipo_deficit', 'escola_deficit']
                colunas_access_faltantes = [col for col in colunas_destino if col not in colunas_access]
                
                if colunas_access_faltantes:
                    print(f"⚠️ Colunas que não existem na tabela Access: {colunas_access_faltantes}")
                    print(f"📝 Será necessário criar essas colunas ou ajustar os nomes")
                
            except Exception as e:
                print(f"❌ Erro ao verificar estrutura da tabela: {e}")
                return False
            
            # 🔄 PROCESSAR ATUALIZAÇÕES
            print(f"\n🔄 Iniciando processo de atualização...")
            
            atualizados = 0
            nao_encontrados = 0
            erros = 0
            
            for index, row in df_excel.iterrows():
                try:
                    cpf = str(row['CPF']).strip()
                    aulas_deficit = row['aulas_deficit']
                    tipo_deficit = row['Tipo Deficit']
                    escola_deficit = row['Escola deficit']
                    
                    print(f"\n[{index+1:4d}/{len(df_excel)}] Processando CPF: {cpf}")
                    
                    # Verificar se o CPF existe na tabela Access
                    cursor.execute("SELECT COUNT(*) FROM tbETL WHERE CPF = ?", (cpf,))
                    existe = cursor.fetchone()[0]
                    
                    if existe == 0:
                        print(f"   ❌ CPF {cpf} não encontrado na tabela tbETL")
                        nao_encontrados += 1
                        continue
                    
                    # Atualizar os dados
                    query_update = """
                        UPDATE tbETL 
                        SET aulas_deficit = ?, 
                            tipo_deficit = ?, 
                            escola_deficit = ?
                        WHERE CPF = ?
                    """
                    
                    cursor.execute(query_update, (aulas_deficit, tipo_deficit, escola_deficit, cpf))
                    
                    if cursor.rowcount > 0:
                        atualizados += 1
                        print(f"   ✅ Atualizado: aulas={aulas_deficit}, tipo={tipo_deficit}, escola={escola_deficit}")
                    else:
                        print(f"   ⚠️ Nenhuma linha foi atualizada para CPF {cpf}")
                        erros += 1
                    
                    # Commit a cada 50 registros
                    if (index + 1) % 50 == 0:
                        conn.commit()
                        print(f"\n   💾 Commit realizado após {index+1} registros")
                        print(f"   📊 Progresso: {((index+1)/len(df_excel)*100):.1f}%")
                
                except Exception as e:
                    print(f"   ❌ Erro ao processar CPF {cpf}: {e}")
                    erros += 1
                    continue
            
            # Commit final
            conn.commit()
            
            # 📈 RELATÓRIO FINAL
            print("\n" + "="*70)
            print("📈 RELATÓRIO FINAL DE ATUALIZAÇÃO")
            print("="*70)
            print(f"📂 Arquivo Excel: {caminho_excel_usado}")
            print(f"🗄️ Arquivo Access: {caminho_access_usado}")
            print(f"📊 Total de registros processados: {len(df_excel)}")
            print(f"✅ Registros atualizados: {atualizados}")
            print(f"❌ CPFs não encontrados: {nao_encontrados}")
            print(f"⚠️ Erros encontrados: {erros}")
            
            taxa_sucesso = (atualizados / len(df_excel) * 100) if len(df_excel) > 0 else 0
            print(f"📊 Taxa de sucesso: {taxa_sucesso:.1f}%")
            
            # Verificar resultado final
            cursor.execute("""
                SELECT COUNT(*) 
                FROM tbETL 
                WHERE aulas_deficit IS NOT NULL 
                   OR tipo_deficit IS NOT NULL 
                   OR escola_deficit IS NOT NULL
            """)
            
            total_com_dados = cursor.fetchone()[0]
            print(f"📊 Total de registros com dados de déficit após atualização: {total_com_dados}")
            
        return True
        
    except Exception as e:
        print(f"❌ Erro geral durante o processo: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def verificar_correspondencias_cpf():
    """
    Verifica quais CPFs do Excel existem na tabela Access antes da atualização
    """
    
    arquivo_excel = "TBETL2.XLSX"
    arquivo_access = "concurso_007_2022.accdb"
    
    try:
        print("🔍 VERIFICANDO CORRESPONDÊNCIAS DE CPF...")
        
        # Carregar Excel
        caminhos_excel = [
            r"C:\Users\70462036103\Downloads\TBETL2.xlsx"
        ]
        
        df_excel = None
        for caminho in caminhos_excel:
            try:
                if os.path.exists(caminho):
                    df_excel = pd.read_excel(caminho)
                    break
            except:
                continue
        
        if df_excel is None:
            print("❌ Arquivo Excel não encontrado")
            return False
        
        cpfs_excel = set(df_excel['CPF'].astype(str).str.strip())
        print(f"📊 CPFs únicos no Excel: {len(cpfs_excel)}")
        
        # Conectar Access
        caminhos_access = [
            r"Z:\SUPGDP\SISTEMA_SGDP\Gabriel\dashboards\concurso_007_2022.accdb"
        ]
        
        caminho_access_usado = None
        for caminho in caminhos_access:
            if os.path.exists(caminho):
                caminho_access_usado = caminho
                break
        
        if not caminho_access_usado:
            print("❌ Arquivo Access não encontrado")
            return False
        
        connection_string = f'DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={caminho_access_usado};'
        
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            
            # Carregar CPFs do Access
            cursor.execute("SELECT DISTINCT CPF FROM tbETL WHERE CPF IS NOT NULL")
            cpfs_access = set(str(row[0]).strip() for row in cursor.fetchall())
            print(f"📊 CPFs únicos no Access: {len(cpfs_access)}")
            
            # Análise de correspondências
            cpfs_encontrados = cpfs_excel.intersection(cpfs_access)
            cpfs_nao_encontrados = cpfs_excel - cpfs_access
            
            print(f"\n📈 ANÁLISE DE CORRESPONDÊNCIAS:")
            print(f"✅ CPFs que serão atualizados: {len(cpfs_encontrados)}")
            print(f"❌ CPFs não encontrados no Access: {len(cpfs_nao_encontrados)}")
            
            taxa_correspondencia = (len(cpfs_encontrados) / len(cpfs_excel) * 100) if len(cpfs_excel) > 0 else 0
            print(f"📊 Taxa de correspondência: {taxa_correspondencia:.1f}%")
            
            # Mostrar CPFs não encontrados (se poucos)
            if len(cpfs_nao_encontrados) <= 20:
                print(f"\n❌ CPFs não encontrados no Access:")
                for i, cpf in enumerate(sorted(cpfs_nao_encontrados), 1):
                    print(f"   {i:2d}. {cpf}")
            elif len(cpfs_nao_encontrados) > 0:
                print(f"\n❌ Primeiros 10 CPFs não encontrados:")
                for i, cpf in enumerate(sorted(list(cpfs_nao_encontrados)[:10]), 1):
                    print(f"   {i:2d}. {cpf}")
                print(f"   ... e mais {len(cpfs_nao_encontrados) - 10} CPFs")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro na verificação: {e}")
        return False

def main():
    """
    Função principal que executa o processo completo
    """
    print("🚀 INICIANDO PROCESSO DE ATUALIZAÇÃO DE DADOS DE DÉFICIT")
    print("=" * 70)
    
    # Primeiro, verificar correspondências
    print("\n1️⃣ VERIFICANDO CORRESPONDÊNCIAS DE CPF...")
    if not verificar_correspondencias_cpf():
        print("❌ Falha na verificação de correspondências")
        return False
    
    # Confirmar se deve prosseguir
    print("\n" + "="*50)
    resposta = input("🤔 Deseja prosseguir com a atualização? (s/n): ").strip().lower()
    
    if resposta != 's':
        print("❌ Operação cancelada pelo usuário")
        return False
    
    # Executar atualização
    print("\n2️⃣ EXECUTANDO ATUALIZAÇÃO...")
    sucesso = atualizar_dados_deficit()
    
    if sucesso:
        print("\n🎉 PROCESSO CONCLUÍDO COM SUCESSO!")
    else:
        print("\n❌ PROCESSO CONCLUÍDO COM ERROS!")
    
    return sucesso

if __name__ == "__main__":
    main()