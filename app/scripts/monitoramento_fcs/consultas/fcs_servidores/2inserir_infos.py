# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular as colunas de servidor na tabela SGDP_SISTEMA_DE_FCS_SERVIDORES
   usando dados das tabelas relacionadas (SGDP_VINCULOS, SGDP_SERVIDORES, SGDP_CARGOS, SGDP_MODULACOES)."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import pandas as pd
from datetime import datetime, date
from sqlalchemy import text
from calendar import monthrange

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Funções de Busca de Dados do Servidor
# =================================================================================================================================================================

def buscar_dados_servidor_vinculo(vinculo_id):
    """
    Busca dados do servidor e vínculo através do vinculo_id.
    Retorna: cpf, nome, cargo_id, cargogrupo_id, funcao_id, unidade_id
    """
    try:
        data_atual = datetime.now()
        mes_atual = data_atual.month
        ano_atual = data_atual.year

        # Primeiro dia do mês
        primeiro_dia = date(ano_atual, mes_atual, 1)
        
        # Último dia do mês
        ultimo_dia_numero = monthrange(ano_atual, mes_atual)[1]
        ultimo_dia = date(ano_atual, mes_atual, ultimo_dia_numero)


        print(f"    Buscando dados do servidor para vinculo_id: {vinculo_id}")
        
        query_servidor_vinculo = text("""
            SELECT 
                s.cpf,
                s.nome,
                v.cargo_id,
                c.cargos_grupos_id as cargogrupo_id,
                v.unidade_id,
                -- Buscar função mais recente da modulação ativa
                (SELECT TOP 1 m.funcao_id 
                 FROM SGDP_MODULACOES m 
                 WHERE m.vinculo_id = v.id 
                   AND (m.data_retirada IS NULL OR m.data_retirada > :primeiro_dia)
                 ORDER BY m.data_aparicao DESC) as funcao_id
            FROM SGDP_VINCULOS v
            INNER JOIN SGDP_SERVIDORES s ON v.servidor_id = s.id
            LEFT JOIN SGDP_CARGOS c ON v.cargo_id = c.id
            WHERE v.id = :vinculo_id
        """)
        
        resultado = db.session.execute(query_servidor_vinculo, {
            'vinculo_id': vinculo_id,
            'primeiro_dia': primeiro_dia,
            'ultimo_dia': ultimo_dia
        }).first()
        
        if resultado:
            dados_servidor = {
                'cpf': resultado.cpf,
                'nome': resultado.nome,
                'cargo_id': resultado.cargo_id,
                'cargogrupo_id': resultado.cargogrupo_id,
                'funcao_id': resultado.funcao_id,
                'unidade_id': resultado.unidade_id
            }
            
            print(f"      Encontrado:")
            print(f"        CPF: {resultado.cpf}")
            print(f"        Nome: {resultado.nome[:50] if resultado.nome else 'N/A'}...")
            print(f"        Cargo ID: {resultado.cargo_id}")
            print(f"        Cargo Grupo ID: {resultado.cargogrupo_id}")
            print(f"        Função ID: {resultado.funcao_id}")
            print(f"        Unidade ID: {resultado.unidade_id}")
            
            return dados_servidor
        else:
            print(f"      Não encontrado dados para vinculo_id: {vinculo_id}")
            return None
            
    except Exception as e:
        print(f"      Erro ao buscar dados do servidor: {e}")
        return None

def buscar_registros_sem_dados_servidor():
    """
    Busca registros na tabela SGDP_SISTEMA_DE_FCS_SERVIDORES que não têm dados de servidor preenchidos.
    """
    try:
        print("\n=== BUSCANDO REGISTROS SEM DADOS DE SERVIDOR ===")
        
        query_registros = text("""
            SELECT 
                id,
                vinculo_id,
                fc_id,
                rubrica_id,
                data_fim,
                data_inicio,
                cpf,
                nome,
                cargo_id,
                cargogrupo_id,
                funcao_id,
                unidade_id
            FROM SGDP_SISTEMA_DE_FCS_SERVIDORES
            WHERE (
                cpf IS NULL OR cpf = '' OR
                nome IS NULL OR nome = '' OR
                cargo_id IS NULL OR
                unidade_id IS NULL
            )
            ORDER BY vinculo_id
        """)
        
        resultados = db.session.execute(query_registros).fetchall()
        
        print(f"Registros encontrados sem dados completos: {len(resultados)}")
        
        # Converte para lista de dicionários
        registros = []
        for resultado in resultados:
            registros.append({
                'id': resultado.id,
                'vinculo_id': resultado.vinculo_id,
                'fc_id': resultado.fc_id,
                'rubrica_id': resultado.rubrica_id,
                'data_fim_': resultado.data_fim,
                'data_inicio': resultado.data_inicio,
                'cpf': resultado.cpf,
                'nome': resultado.nome,
                'cargo_id': resultado.cargo_id,
                'cargogrupo_id': resultado.cargogrupo_id,
                'funcao_id': resultado.funcao_id,
                'unidade_id': resultado.unidade_id
            })
        
        # Estatísticas dos campos faltantes
        if registros:
            df_temp = pd.DataFrame(registros)
            print(f"\nEstatísticas de campos faltantes:")
            print(f"  CPF vazio: {df_temp['cpf'].isna().sum() + (df_temp['cpf'] == '').sum()}")
            print(f"  Nome vazio: {df_temp['nome'].isna().sum() + (df_temp['nome'] == '').sum()}")
            print(f"  Cargo ID vazio: {df_temp['cargo_id'].isna().sum()}")
            print(f"  Cargo Grupo ID vazio: {df_temp['cargogrupo_id'].isna().sum()}")
            print(f"  Função ID vazio: {df_temp['funcao_id'].isna().sum()}")
            print(f"  Unidade ID vazio: {df_temp['unidade_id'].isna().sum()}")
            
            # Vínculos únicos
            vinculos_unicos = df_temp['vinculo_id'].nunique()
            print(f"  Vínculos únicos: {vinculos_unicos}")
        
        return registros
        
    except Exception as e:
        print(f"Erro ao buscar registros: {e}")
        import traceback
        traceback.print_exc()
        return []

def processar_atualizacao_dados_servidor(registros):
    """
    Processa a atualização dos dados de servidor para os registros encontrados.
    """
    try:
        # print(f"\n=== PROCESSANDO ATUALIZAÇÃO DOS DADOS DE SERVIDOR ===")
        
        # if not registros:
        #     print("Nenhum registro para processar!")
        #     return []
        
        atualizacoes = []
        cache_servidores = {}  # Cache para evitar consultas repetidas
        
        # Agrupa por vinculo_id para otimizar consultas
        vinculos_unicos = list(set(r['vinculo_id'] for r in registros))
        print(f"Vínculos únicos a processar: {len(vinculos_unicos)}")
        
        # Busca dados para cada vínculo único
        for i, vinculo_id in enumerate(vinculos_unicos):
            print(f"\n[{i+1}/{len(vinculos_unicos)}] Processando vínculo: {vinculo_id}")
            
            # Busca dados do servidor
            dados_servidor = buscar_dados_servidor_vinculo(vinculo_id)
            
            if dados_servidor:
                cache_servidores[vinculo_id] = dados_servidor
                print(f"    Dados encontrados e armazenados no cache")
            else:
                print(f"    Dados não encontrados para vínculo {vinculo_id}")
                cache_servidores[vinculo_id] = None
        
        # Prepara atualizações para todos os registros
        # print(f"\n=== PREPARANDO ATUALIZAÇÕES ===")
        
        for registro in registros:
            vinculo_id = registro['vinculo_id']
            dados_servidor = cache_servidores.get(vinculo_id)
            
            if dados_servidor:
                # Prepara atualização apenas se há dados novos
                atualizar = False
                campos_atualizacao = {}
                
                # Verifica cada campo e atualiza se necessário
                if not registro['cpf'] and dados_servidor['cpf']:
                    campos_atualizacao['cpf'] = dados_servidor['cpf']
                    atualizar = True
                
                if not registro['nome'] and dados_servidor['nome']:
                    campos_atualizacao['nome'] = dados_servidor['nome']
                    atualizar = True
                
                if not registro['cargo_id'] and dados_servidor['cargo_id']:
                    campos_atualizacao['cargo_id'] = dados_servidor['cargo_id']
                    atualizar = True
                
                if not registro['cargogrupo_id'] and dados_servidor['cargogrupo_id']:
                    campos_atualizacao['cargogrupo_id'] = dados_servidor['cargogrupo_id']
                    atualizar = True
                
                if not registro['funcao_id'] and dados_servidor['funcao_id']:
                    campos_atualizacao['funcao_id'] = dados_servidor['funcao_id']
                    atualizar = True
                
                if not registro['unidade_id'] and dados_servidor['unidade_id']:
                    campos_atualizacao['unidade_id'] = dados_servidor['unidade_id']
                    atualizar = True
                
                if atualizar:
                    atualizacoes.append({
                        'id': registro['id'],
                        'vinculo_id': vinculo_id,
                        'campos': campos_atualizacao,
                        'dados_completos': dados_servidor
                    })
        
        print(f"\nAtualizações preparadas: {len(atualizacoes)}")
        
        # Mostra estatísticas das atualizações
        if atualizacoes:
            campos_stats = {}
            for atualizacao in atualizacoes:
                for campo in atualizacao['campos'].keys():
                    campos_stats[campo] = campos_stats.get(campo, 0) + 1
            
            print(f"\nCampos que serão atualizados:")
            for campo, count in campos_stats.items():
                print(f"  {campo}: {count} registros")
        
        return atualizacoes
        
    except Exception as e:
        print(f"Erro ao processar atualizações: {e}")
        import traceback
        traceback.print_exc()
        return []

def executar_atualizacoes_servidor(atualizacoes):
    """
    Executa as atualizações na tabela SGDP_SISTEMA_DE_FCS_SERVIDORES.
    """
    try:
        print(f"\n=== EXECUTANDO ATUALIZAÇÕES ===")
        
        if not atualizacoes:
            print("Nenhuma atualização para executar!")
            return False
        
        total_atualizacoes = len(atualizacoes)
        atualizados = 0
        erros = 0
        
        print(f"Total de atualizações: {total_atualizacoes}")
        
        # Confirma execução
        resposta = input(f"\nDeseja executar {total_atualizacoes} atualizações? (s/n): ").strip().lower()
        
        if resposta not in ['s', 'sim', 'y', 'yes']:
            print("Atualizações canceladas pelo usuário")
            return False
        
        print("\nExecutando atualizações...")
        print("=" * 80)
        
        for i, atualizacao in enumerate(atualizacoes):
            try:
                print(f"\n[{i+1:4d}/{total_atualizacoes}] Atualizando ID: {atualizacao['id']}")
                print(f"  Vínculo: {atualizacao['vinculo_id']}")
                print(f"  Campos: {list(atualizacao['campos'].keys())}")
                
                # Constrói query dinâmica baseada nos campos a atualizar
                campos_set = []
                parametros = {'id': atualizacao['id'], 'atualizado_em': datetime.now()}
                
                for campo, valor in atualizacao['campos'].items():
                    campos_set.append(f"{campo} = :{campo}")
                    parametros[campo] = valor
                
                query_update = text(f"""
                    UPDATE SGDP_SISTEMA_DE_FCS_SERVIDORES
                    SET {', '.join(campos_set)},
                        atualizado_em = :atualizado_em
                    WHERE id = :id
                """)
                
                resultado = db.session.execute(query_update, parametros)
                
                if resultado.rowcount > 0:
                    atualizados += 1
                    print(f"  RESULTADO: ATUALIZADO")
                    
                    # Mostra valores atualizados
                    for campo, valor in atualizacao['campos'].items():
                        print(f"    {campo}: {valor}")
                else:
                    erros += 1
                    print(f"  RESULTADO: ERRO - Nenhuma linha afetada")
                
                # Commit a cada 50 registros
                if (i + 1) % 50 == 0:
                    db.session.commit()
                    print(f"\n  COMMIT realizado após {i+1} atualizações")
                    print(f"  Progresso: {((i+1)/total_atualizacoes*100):.1f}%")
                
            except Exception as e:
                erros += 1
                print(f"  RESULTADO: ERRO - {e}")
                continue
        
        # Commit final
        db.session.commit()
        
        # Relatório final
        print("\n" + "=" * 80)
        print("=== RESUMO DAS ATUALIZAÇÕES ===")
        print(f"Total processado: {total_atualizacoes}")
        print(f"Atualizados com sucesso: {atualizados}")
        print(f"Erros encontrados: {erros}")
        
        if total_atualizacoes > 0:
            taxa_sucesso = (atualizados / total_atualizacoes) * 100
            print(f"Taxa de sucesso: {taxa_sucesso:.1f}%")
        
        # Verifica resultado final
        print(f"\n=== VERIFICAÇÃO FINAL ===")
        registros_ainda_vazios = buscar_registros_sem_dados_servidor()
        print(f"Registros ainda com dados faltantes: {len(registros_ainda_vazios)}")
        
        return atualizados > 0
        
    except Exception as e:
        print(f"Erro durante atualizações: {e}")
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return False

def verificar_estrutura_tabela():
    """
    Verifica se as colunas necessárias existem na tabela.
    """
    try:
        print("=== VERIFICANDO ESTRUTURA DA TABELA ===")
        
        query_colunas = text("""
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = 'SGDP_SISTEMA_DE_FCS_SERVIDORES'
            ORDER BY ORDINAL_POSITION
        """)
        
        colunas = db.session.execute(query_colunas).fetchall()
        
        colunas_necessarias = ['cpf', 'nome', 'cargo_id', 'cargogrupo_id', 'funcao_id', 'unidade_id']
        colunas_existentes = [col.COLUMN_NAME for col in colunas]
        
        print(f"Colunas na tabela:")
        for coluna in colunas:
            status = "" if coluna.COLUMN_NAME in colunas_necessarias else "  "
            print(f"  {status} {coluna.COLUMN_NAME}: {coluna.DATA_TYPE} (NULL: {coluna.IS_NULLABLE})")
        
        colunas_faltantes = [col for col in colunas_necessarias if col not in colunas_existentes]
        
        if colunas_faltantes:
            print(f"\n COLUNAS FALTANTES: {colunas_faltantes}")
            return False
        else:
            print(f"\n Todas as colunas necessárias existem!")
            return True
        
    except Exception as e:
        print(f"Erro ao verificar estrutura: {e}")
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_populacao_dados_servidor():
    """
    Executa todo o processo de população dos dados de servidor.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        # print("=== PROCESSO DE POPULAÇÃO DOS DADOS DE SERVIDOR ===\n")
        
        # # 1. Verifica estrutura da tabela
        # print("ETAPA 1: Verificando estrutura da tabela...")
        # if not verificar_estrutura_tabela():
        #     print("Falha na verificação da estrutura!")
        #     return False
        

        # # 2. Busca registros sem dados de servidor
        # print("\nETAPA 2: Buscando registros sem dados de servidor...")
        registros = buscar_registros_sem_dados_servidor()
        
        if not registros:
            print("Todos os registros já têm dados de servidor completos!")
            return True
        
        # 3. Processa atualizações
        print("\nETAPA 3: Processando atualizações...")
        atualizacoes = processar_atualizacao_dados_servidor(registros)
        
        if not atualizacoes:
            print("Nenhuma atualização necessária!")
            return True
        
        # 4. Executa atualizações
        print("\nETAPA 4: Executando atualizações...")
        executar_atualizacoes_servidor(atualizacoes)

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    print("=== SCRIPT DE POPULAÇÃO DOS DADOS DE SERVIDOR ===\n")

    executar_populacao_dados_servidor()
