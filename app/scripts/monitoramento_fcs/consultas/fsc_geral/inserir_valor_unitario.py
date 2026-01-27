# =================================================================================================================================================================
# Script para atualizar valores unitários da tabela SGDP_SISTEMA_DE_FCS_GERAL com dados da planilha Excel
# =================================================================================================================================================================

import pandas as pd
import os
import sys
from sqlalchemy import text
from datetime import datetime
from flask import has_app_context

# Imports locais
try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
    from app.config.config import create_context
    from app.config.db import db

def carregar_valores_planilha():
    """
    Carrega os valores unitários da planilha Excel.
    """
    
    print("Carregando valores da planilha...")
    
    try:
        # Caminho para a planilha
        caminho_planilha = r"C://Users//70462036103//Documents//fc_e_grat.xlsx"
        
        # Verifica se o arquivo existe
        if not os.path.exists(caminho_planilha):
            print(f"ERRO: Arquivo não encontrado: {caminho_planilha}")
            return {}
        
        print(f"Arquivo encontrado: {caminho_planilha}")
        
        # Dicionário para armazenar os valores
        valores_fcs = {}
        
        # Lê todas as abas da planilha (TABELA 1 até TABELA 14)
        for i in range(1, 15):
            nome_aba = f"TABELA {i}"
            
            try:
                print(f"Tentando ler aba: {nome_aba}")
                
                # Lê a aba específica
                df = pd.read_excel(caminho_planilha, sheet_name=nome_aba)
                
                print(f"Aba {nome_aba} lida com sucesso. Colunas: {list(df.columns)}")
                
                # Procura pelas colunas relevantes
                colunas_possiveis = {
                    'codigo': ['cod_fc', 'codigo', 'cod', 'código', 'Código', 'COD_FC', 'CODIGO'],
                    'nome': ['nome_fc', 'nome', 'descricao', 'descrição', 'NOME_FC', 'NOME', 'DESCRICAO'],
                    'valor': ['valor_unitario', 'valor', 'valor_unitário', 'vlr_unitario', 'VALOR_UNITARIO', 'VALOR']
                }
                
                # Identifica as colunas corretas
                colunas_encontradas = {}
                for tipo, opcoes in colunas_possiveis.items():
                    for opcao in opcoes:
                        if opcao in df.columns:
                            colunas_encontradas[tipo] = opcao
                            print(f"  Coluna {tipo} encontrada: {opcao}")
                            break
                
                if 'codigo' not in colunas_encontradas:
                    print(f"  AVISO: Coluna de código não encontrada em {nome_aba}")
                    print(f"  Colunas disponíveis: {list(df.columns)}")
                    continue
                
                if 'valor' not in colunas_encontradas:
                    print(f"  AVISO: Coluna de valor não encontrada em {nome_aba}")
                    print(f"  Colunas disponíveis: {list(df.columns)}")
                    continue
                
                # Processa os dados da aba
                registros_processados = 0
                for index, row in df.iterrows():
                    try:
                        codigo = str(row[colunas_encontradas['codigo']]).strip()
                        valor = row[colunas_encontradas['valor']]
                        
                        # Valida o código
                        if pd.isna(codigo) or codigo == 'nan' or not codigo or codigo == '':
                            continue
                        
                        # Valida e converte o valor
                        if pd.isna(valor) or valor == '' or valor == 0:
                            continue
                        
                        # Remove formatação de moeda se houver
                        if isinstance(valor, str):
                            valor_limpo = valor.replace('R', '').replace('R ', '').replace('.', '').replace(',', '.').strip()
                            if valor_limpo == '':
                                continue
                            valor = valor_limpo
                        
                        try:
                            valor_float = float(valor)
                        except:
                            continue
                        
                        if valor_float > 0:
                            nome_fc = ''
                            if 'nome' in colunas_encontradas:
                                nome_fc = str(row[colunas_encontradas['nome']]) if not pd.isna(row[colunas_encontradas['nome']]) else ''
                            
                            valores_fcs[codigo] = {
                                'valor_unitario': valor_float,
                                'tabela_origem': nome_aba,
                                'nome': nome_fc
                            }
                            registros_processados += 1
                            
                    except Exception as e:
                        print(f"  Erro ao processar linha {index}: {e}")
                        continue
                
                print(f"  {registros_processados} valores carregados de {nome_aba}")
                
            except Exception as e:
                print(f"  Erro ao processar {nome_aba}: {e}")
                continue
        
        print(f"\nTotal de valores carregados: {len(valores_fcs)}")
        
        # Mostra alguns exemplos
        if valores_fcs:
            print("\nPrimeiros 5 exemplos carregados:")
            for i, (cod, dados) in enumerate(list(valores_fcs.items())[:5]):
                print(f"  {cod}: R {dados['valor_unitario']} ({dados['tabela_origem']})")
        
        return valores_fcs
        
    except Exception as e:
        print(f"ERRO ao carregar planilha: {e}")
        return {}

def verificar_tabela_fcs():
    """
    Verifica o estado atual da tabela SGDP_SISTEMA_DE_FCS_GERAL.
    """
    
    print("=== VERIFICANDO TABELA ATUAL ===")
    
    try:
        # Conta total de registros
        query_total = text("SELECT COUNT(*) as total FROM SGDP_SISTEMA_DE_FCS_GERAL")
        total = db.session.execute(query_total).first().total
        print(f"Total de FCs na tabela: {total}")
        
        # Conta registros com valor
        query_com_valor = text("""
            SELECT COUNT(*) as com_valor 
            FROM SGDP_SISTEMA_DE_FCS_GERAL 
            WHERE valor_unitario IS NOT NULL AND valor_unitario > 0
        """)
        com_valor = db.session.execute(query_com_valor).first().com_valor
        print(f"FCs com valor: {com_valor}")
        
        # Conta registros sem valor
        sem_valor = total - com_valor
        print(f"FCs sem valor: {sem_valor}")
        
        # Mostra alguns exemplos
        query_exemplos = text("""
            SELECT cod, descricao, valor_unitario, tabela_origem
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            ORDER BY id
            LIMIT 5
        """)
        
        print("\nExemplos de registros atuais:")
        for fc in db.session.execute(query_exemplos):
            valor_str = f"R {fc.valor_unitario}" if fc.valor_unitario else "SEM VALOR"
            print(f"  {fc.cod}: {valor_str} - {fc.descricao[:50]}...")
        
        return total, com_valor, sem_valor
        
    except Exception as e:
        print(f"Erro ao verificar tabela: {e}")
        return 0, 0, 0

def atualizar_valores_fcs():
    """
    Atualiza os valores unitários na tabela baseado na planilha.
    """
    
    print("\n=== ATUALIZANDO VALORES DAS FCs ===")
    
    try:
        # Carrega os valores da planilha
        valores_planilha = carregar_valores_planilha()
        
        if not valores_planilha:
            print("ERRO: Nenhum valor foi carregado da planilha!")
            return False
        
        # Busca todas as FCs cadastradas
        query_fcs = text("""
            SELECT id, cod, descricao, valor_unitario, tabela_origem
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            ORDER BY cod
        """)
        
        fcs_cadastradas = db.session.execute(query_fcs).all()
        print(f"\nEncontradas {len(fcs_cadastradas)} FCs cadastradas na tabela")
        
        atualizadas = 0
        nao_encontradas = 0
        ja_tinham_valor = 0
        erros = 0
        
        for fc in fcs_cadastradas:
            try:
                codigo_fc = str(fc.cod).strip()
                
                # Procura o valor na planilha
                if codigo_fc in valores_planilha:
                    valor_planilha = valores_planilha[codigo_fc]['valor_unitario']
                    tabela_planilha = valores_planilha[codigo_fc]['tabela_origem']
                    
                    # Verifica se já tinha valor
                    if fc.valor_unitario and fc.valor_unitario > 0:
                        ja_tinham_valor += 1
                        print(f"  {codigo_fc}: Já tinha valor R {fc.valor_unitario}, atualizando para R {valor_planilha}")
                    else:
                        print(f"  {codigo_fc}: Adicionando valor R {valor_planilha}")
                    
                    # Atualiza no banco
                    query_update = text("""
                        UPDATE SGDP_SISTEMA_DE_FCS_GERAL 
                        SET valor_unitario = :valor_unitario,
                            valor_total = :valor_total,
                            tabela_origem = :tabela_origem,
                            atualizado_em = :atualizado_em
                        WHERE id = :id
                    """)
                    
                    parametros = {
                        'valor_unitario': int(valor_planilha),
                        'valor_total': int(valor_planilha),
                        'tabela_origem': tabela_planilha,
                        'atualizado_em': datetime.now(),
                        'id': fc.id
                    }
                    
                    db.session.execute(query_update, parametros)
                    atualizadas += 1
                    
                else:
                    nao_encontradas += 1
                    if nao_encontradas <= 10:  # Mostra apenas os primeiros 10
                        print(f"  {codigo_fc}: NÃO encontrado na planilha")
                
                # Commit a cada 100 registros
                if (atualizadas + nao_encontradas) % 100 == 0:
                    db.session.commit()
                    print(f"    Processadas {atualizadas + nao_encontradas} FCs...")
                
            except Exception as e:
                print(f"  ERRO ao atualizar FC {fc.cod}: {e}")
                erros += 1
                continue
        
        # Commit final
        db.session.commit()
        
        print(f"\n=== RESUMO DA ATUALIZAÇÃO ===")
        print(f"FCs atualizadas com sucesso: {atualizadas}")
        print(f"FCs que já tinham valor: {ja_tinham_valor}")
        print(f"FCs não encontradas na planilha: {nao_encontradas}")
        print(f"Erros durante atualização: {erros}")
        print(f"Total processadas: {len(fcs_cadastradas)}")
        
        return True
        
    except Exception as e:
        print(f"ERRO geral na atualização: {e}")
        db.session.rollback()
        return False

def gerar_relatorio_final():
    """
    Gera um relatório final após a atualização.
    """
    
    print("\n=== RELATÓRIO FINAL ===")
    
    try:
        # Estatísticas gerais
        query_stats = text("""
            SELECT 
                COUNT(*) as total,
                COUNT(CASE WHEN valor_unitario IS NOT NULL AND valor_unitario > 0 THEN 1 END) as com_valor,
                COUNT(CASE WHEN valor_unitario IS NULL OR valor_unitario = 0 THEN 1 END) as sem_valor,
                AVG(CASE WHEN valor_unitario IS NOT NULL AND valor_unitario > 0 THEN valor_unitario END) as valor_medio,
                MIN(CASE WHEN valor_unitario IS NOT NULL AND valor_unitario > 0 THEN valor_unitario END) as valor_min,
                MAX(CASE WHEN valor_unitario IS NOT NULL AND valor_unitario > 0 THEN valor_unitario END) as valor_max
            FROM SGDP_SISTEMA_DE_FCS_GERAL
        """)
        
        stats = db.session.execute(query_stats).first()
        
        print(f"Total de FCs: {stats.total}")
        print(f"Com valor: {stats.com_valor}")
        print(f"Sem valor: {stats.sem_valor}")
        if stats.valor_medio:
            print(f"Valor médio: R {stats.valor_medio:.2f}")
            print(f"Valor mínimo: R {stats.valor_min}")
            print(f"Valor máximo: R {stats.valor_max}")
        
        # Por tabela de origem
        query_por_tabela = text("""
            SELECT tabela_origem, 
                   COUNT(*) as quantidade,
                   COUNT(CASE WHEN valor_unitario IS NOT NULL AND valor_unitario > 0 THEN 1 END) as com_valor
            FROM SGDP_SISTEMA_DE_FCS_GERAL
            GROUP BY tabela_origem
            ORDER BY quantidade DESC
        """)
        
        print("\nPor Tabela de Origem:")
        for row in db.session.execute(query_por_tabela):
            percentual = (row.com_valor / row.quantidade * 100) if row.quantidade > 0 else 0
            print(f"  {row.tabela_origem}: {row.quantidade} FCs ({row.com_valor} com valor - {percentual:.1f}%)")
        
    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")

def executar_atualizacao_valores():
    """
    Função principal que executa todo o processo de atualização.
    """
    
    def _executar():
        print("=== ATUALIZAÇÃO DE VALORES DA PLANILHA ===")
        print("Script para atualizar valores unitários na tabela SGDP_SISTEMA_DE_FCS_GERAL")
        print("=" * 70)
        
        # Verifica estado atual da tabela
        total, com_valor, sem_valor = verificar_tabela_fcs()
        
        if total == 0:
            print("ERRO: Tabela está vazia! Execute primeiro o script de população.")
            return
        
        # Pergunta se quer continuar
        print(f"\nA tabela tem {total} registros, sendo {sem_valor} sem valor.")
        resposta = input("Deseja continuar com a atualização? (s/n): ").lower().strip()
        
        if resposta not in ['s', 'sim', 'y', 'yes']:
            print("Operação cancelada pelo usuário.")
            return
        
        # Executa a atualização
        sucesso = atualizar_valores_fcs()
        
        if sucesso:
            # Gera relatório final
            gerar_relatorio_final()
            print("\n=== ATUALIZAÇÃO CONCLUÍDA COM SUCESSO ===")
        else:
            print("\n=== ATUALIZAÇÃO FALHOU ===")
    
    # Verifica contexto da aplicação
    if not has_app_context():
        from app.config.config import create_context
        app = create_context()
        with app.app_context():
            return _executar()
    else:
        return _executar()

def testar_leitura_planilha():
    """
    Função para testar apenas a leitura da planilha.
    """
    
    print("=== TESTE DE LEITURA DA PLANILHA ===")
    
    valores = carregar_valores_planilha()
    
    if valores:
        print(f"\nSUCESSO: {len(valores)} valores carregados da planilha")
        
        # Agrupa por tabela
        por_tabela = {}
        for cod, dados in valores.items():
            tabela = dados['tabela_origem']
            if tabela not in por_tabela:
                por_tabela[tabela] = 0
            por_tabela[tabela] += 1
        
        print("\nDistribuição por tabela:")
        for tabela, qtd in sorted(por_tabela.items()):
            print(f"  {tabela}: {qtd} FCs")
            
    else:
        print("FALHA: Nenhum valor foi carregado")
        print("\nVerifique:")
        print("1. Se o arquivo existe: C://Users//70462036103//Documents//fc_e_grat.xlsx")
        print("2. Se as abas TABELA 1, TABELA 2, etc. existem")
        print("3. Se as colunas de código e valor estão presentes")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Atualiza valores das FCs com dados da planilha')
    parser.add_argument('--teste', action='store_true', help='Apenas testa a leitura da planilha')
    
    args = parser.parse_args()
    
    if args.teste:
        testar_leitura_planilha()
    else:
        executar_atualizacao_valores()