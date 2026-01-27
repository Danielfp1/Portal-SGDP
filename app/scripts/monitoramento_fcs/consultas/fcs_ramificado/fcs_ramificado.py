# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para popular a tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO baseada na tabela principal 
   SGDP_SISTEMA_DE_FCS_GERAL, extraindo cod_fc e cod_rubrica dos detalhes das ocorrências."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import re
from datetime import datetime
from sqlalchemy import text
import codecs
import json

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Funções de Decodificação e Parsing
# =================================================================================================================================================================

def decodificar_unicode(texto):
    """Versão simplificada usando codecs."""
    if not texto or not isinstance(texto, str):
        return str(texto) if texto else ""
    
    try:
        return codecs.decode(texto, 'unicode_escape')
    except:
        # Fallback manual se der erro
        substituicoes = {
            '\u00e7': 'ç', '\u00e3': 'ã', '\u00e1': 'á', '\u00e9': 'é',
            '\u00ed': 'í', '\u00f3': 'ó', '\u00fa': 'ú', '\u00e0': 'à',
            '\u00ea': 'ê', '\u00f4': 'ô', '\u00e2': 'â'
        }
        
        texto_resultado = texto
        for unicode_char, char_normal in substituicoes.items():
            texto_resultado = texto_resultado.replace(unicode_char, char_normal)
        
        return texto_resultado

def extrair_dados_detalhes(detalhes_texto):
    """
    Extrai dados estruturados da string de detalhes.
    
    Exemplo:
    "cod_tipo_ocorrencia: 1031 | nome_tipo_ocorrencia: Função... | cod_fc: 170 | nome_fc: FCPE-2"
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

# =================================================================================================================================================================
# Funções de Busca e Validação
# =================================================================================================================================================================

def buscar_rubrica_id_por_codigo(cod_rubrica):
    """
    Busca o ID da rubrica baseado no código.
    """
    if not cod_rubrica:
        return None
    
    try:
        query = text("""
            SELECT id 
            FROM SGDP_RUBRICAS 
            WHERE codigo = :cod_rubrica
            LIMIT 1
        """)
        
        resultado = db.session.execute(query, {'cod_rubrica': cod_rubrica}).first()
        
        if resultado:
            return resultado.id
        
        return None
        
    except Exception as e:
        print(f"Erro ao buscar rubrica_id para código {cod_rubrica}: {e}")
        return None

def verificar_registro_existe_ramificado(fc_id, cod_fc):
    """
    Verifica se já existe um registro na tabela ramificada.
    """
    try:
        query = text("""
            SELECT COUNT(*) as total
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO 
            WHERE fc_id = :fc_id AND cod_fc = :cod_fc
        """)
        
        resultado = db.session.execute(query, {
            'fc_id': fc_id,
            'cod_fc': cod_fc
        }).first()
        
        return resultado.total > 0
        
    except Exception as e:
        print(f"Erro ao verificar registro existente: {e}")
        return False

def buscar_detalhes_por_cod_tipo_ocorrencia(cod_tipo_ocorrencia):
    """
    Busca todos os detalhes que contêm o cod_tipo_ocorrencia especificado.
    """
    try:
        query = text("""
            SELECT DISTINCT detalhes
            FROM SGDP_OCORRENCIAS 
            WHERE detalhes IS NOT NULL 
            AND detalhes != ''
            AND detalhes != 'null'
            AND detalhes LIKE :cod_pattern
        """)
        
        # Busca por detalhes que contenham o cod_tipo_ocorrencia
        cod_pattern = f"%cod_tipo_ocorrencia: {cod_tipo_ocorrencia}%"
        
        resultados = db.session.execute(query, {'cod_pattern': cod_pattern}).fetchall()
        
        return [resultado.detalhes for resultado in resultados]
        
    except Exception as e:
        print(f"Erro ao buscar detalhes para cod_tipo_ocorrencia {cod_tipo_ocorrencia}: {e}")
        return []

# =================================================================================================================================================================
# Função Principal de Processamento
# =================================================================================================================================================================

def popular_tabela_ramificada():
    """
    Popula a tabela SGDP_SISTEMA_DE_FCS_RAMIFICADO baseada na tabela principal.
    """
    print("=== POPULANDO TABELA SGDP_SISTEMA_DE_FCS_RAMIFICADO ===")
    
    try:
        # Busca registros da tabela principal que têm cod_tipo_ocorrencia
        query_principal = text("""
            SELECT 
                id,
                descricao,
                lotacao,
                tabela_origem,
                qtd_total,
                qtd_utilizada_fc,
                qtd_utilizada_grat,
                qtd_livre,
                valor_unitario,
                valor_total,
                movimentacao_qtd,
                data_movimentacao,
                simbolo,
                data_de_termino,
                cod_tipo_ocorrencia
            FROM SGDP_SISTEMA_DE_FCS_GERAL 
            WHERE cod_tipo_ocorrencia IS NOT NULL
            ORDER BY id
        """)
        
        registros_principais = db.session.execute(query_principal).fetchall()
        print(f"Encontrados {len(registros_principais)} registros na tabela principal com cod_tipo_ocorrencia")
        
        # Contadores
        processados = 0
        inseridos = 0
        duplicados = 0
        erros = 0
        sem_cod_fc = 0
        com_rubrica = 0
        sem_rubrica = 0
        
        print("\n" + "="*80)
        
        for registro in registros_principais:
            try:
                print(f"\nProcessando FC ID: {registro.id}")
                print(f"Descrição: {registro.descricao}")
                print(f"cod_tipo_ocorrencia: {registro.cod_tipo_ocorrencia}")
                
                # Busca detalhes das ocorrências para este cod_tipo_ocorrencia
                detalhes_list = buscar_detalhes_por_cod_tipo_ocorrencia(registro.cod_tipo_ocorrencia)
                
                if not detalhes_list:
                    print("  AVISO: Nenhum detalhe encontrado para este cod_tipo_ocorrencia")
                    processados += 1
                    continue
                
                print(f"  Encontrados {len(detalhes_list)} detalhes para análise")
                
                # Processa cada detalhe encontrado
                cod_fc_processados = set()  # Para evitar duplicatas
                
                for detalhes in detalhes_list:
                    dados_extraidos = extrair_dados_detalhes(detalhes)
                    
                    print(f"    Analisando detalhes: {detalhes[:100]}...")
                    print(f"    Dados extraídos: {dados_extraidos}")
                    
                    # Verifica se o cod_tipo_ocorrencia bate
                    cod_tipo_detalhes = dados_extraidos.get('cod_tipo_ocorrencia')
                    if cod_tipo_detalhes != str(registro.cod_tipo_ocorrencia):
                        print(f"    SKIP: cod_tipo_ocorrencia não confere ({cod_tipo_detalhes} != {registro.cod_tipo_ocorrencia})")
                        continue
                    
                    # Extrai cod_fc
                    cod_fc = dados_extraidos.get('cod_fc')
                    if not cod_fc:
                        print("    AVISO: cod_fc não encontrado neste detalhe")
                        continue
                    
                    # Evita duplicatas
                    if cod_fc in cod_fc_processados:
                        print(f"    SKIP: cod_fc {cod_fc} já processado")
                        continue
                    
                    cod_fc_processados.add(cod_fc)
                    
                    # Verifica se já existe na tabela ramificada
                    if verificar_registro_existe_ramificado(registro.id, cod_fc):
                        print(f"    DUPLICADO: FC ID {registro.id} com cod_fc {cod_fc} já existe")
                        duplicados += 1
                        continue
                    
                    # Busca rubrica_id se disponível
                    cod_rubrica = dados_extraidos.get('cod_rubrica')
                    rubrica_id = None
                    
                    if cod_rubrica:
                        rubrica_id = buscar_rubrica_id_por_codigo(cod_rubrica)
                        if rubrica_id:
                            com_rubrica += 1
                            print(f"    Rubrica encontrada: {cod_rubrica} -> ID {rubrica_id}")
                        else:
                            print(f"    AVISO: Rubrica {cod_rubrica} não encontrada na tabela")
                    else:
                        sem_rubrica += 1
                    
                    # Extrai nome_fc para característica
                    nome_fc = dados_extraidos.get('nome_fc', f"FC derivada de {registro.simbolo}")
                    
                    # Insere novo registro na tabela ramificada
                    try:
                        query_insert = text("""
                            INSERT INTO SGDP_SISTEMA_DE_FCS_RAMIFICADO (
                                fc_id, caracteristica, cod_fc, rubrica_id,
                                qtd_total, qtd_utilizada_fc, qtd_utilizada_grat, qtd_livre,
                                valor_unitario, valor_total, movimentacao_qtd, data_movimentacao,
                                data_de_termino, criado_em, atualizado_em
                            ) VALUES (
                                :fc_id, :caracteristica, :cod_fc, :rubrica_id,
                                :qtd_total, :qtd_utilizada_fc, :qtd_utilizada_grat, :qtd_livre,
                                :valor_unitario, :valor_total, :movimentacao_qtd, :data_movimentacao,
                                :data_de_termino, :criado_em, :atualizado_em
                            )
                        """)
                        
                        parametros = {
                            'fc_id': registro.id,
                            'caracteristica': nome_fc,
                            'cod_fc': cod_fc,
                            'rubrica_id': rubrica_id,
                            'qtd_total': registro.qtd_total,
                            'qtd_utilizada_fc': registro.qtd_utilizada_fc,
                            'qtd_utilizada_grat': registro.qtd_utilizada_grat,
                            'qtd_livre': registro.qtd_livre,
                            'valor_unitario': registro.valor_unitario,
                            'valor_total': registro.valor_total,
                            'movimentacao_qtd': registro.movimentacao_qtd,
                            'data_movimentacao': registro.data_movimentacao,
                            'data_de_termino': registro.data_de_termino,
                            'criado_em': datetime.now(),
                            'atualizado_em': datetime.now()
                        }
                        
                        db.session.execute(query_insert, parametros)
                        inseridos += 1
                        
                        print(f"    SUCESSO: Inserido registro ramificado com cod_fc {cod_fc}")
                        
                    except Exception as e:
                        print(f"    ERRO: Ao inserir cod_fc {cod_fc}: {e}")
                        erros += 1
                        continue
                
                if not cod_fc_processados:
                    print("  AVISO: Nenhum cod_fc válido encontrado nos detalhes")
                    sem_cod_fc += 1
                
                processados += 1
                
                # Commit a cada 20 registros
                if processados % 20 == 0:
                    db.session.commit()
                    print(f"\n  COMMIT: Realizado - {processados} processados")
                
            except Exception as e:
                print(f"  ERRO: Ao processar registro ID {registro.id}: {e}")
                erros += 1
                db.session.rollback()
                continue
        
        # Commit final
        db.session.commit()
        
        # Relatório final
        print("\n" + "="*80)
        print("=== RESUMO DA POPULAÇÃO DA TABELA RAMIFICADA ===")
        print(f"Registros da tabela principal processados: {processados}")
        print(f"Registros inseridos na tabela ramificada: {inseridos}")
        print(f"Registros duplicados (ignorados): {duplicados}")
        print(f"Registros sem cod_fc válido: {sem_cod_fc}")
        print(f"Registros com rubrica: {com_rubrica}")
        print(f"Registros sem rubrica: {sem_rubrica}")
        print(f"Erros encontrados: {erros}")
        print("População da tabela ramificada concluída!")
        
    except Exception as e:
        print(f"Erro geral na população: {e}")
        db.session.rollback()

# =================================================================================================================================================================
# Funções de Teste e Análise
# =================================================================================================================================================================

def testar_extracao_detalhes():
    """
    Testa a extração de dados dos detalhes com exemplos reais.
    """
    print("=== TESTE DE EXTRAÇÃO DE DETALHES ===")
    
    exemplos = [
        '"cod_tipo_ocorrencia: 1031 | nome_tipo_ocorrencia: Fun\u00e7\u00e3o Comissionada do Poder Executivo - FCPE - Decreto 9.462 | cod_fc: 170 | nome_fc: FCPE-2 - 9.462"',
        '"cod_tipo_ocorrencia: 1577 | nome_tipo_ocorrencia: Fun\u00e7\u00e3o Comissionada de Gestor Escolar - Unidades Parciais - Fixo | cod_rubrica: 100539 | tipo_rubrica: Rendimento"'
    ]
    
    for i, exemplo in enumerate(exemplos, 1):
        print(f"\nExemplo {i}:")
        print(f"Original: {exemplo}")
        
        dados = extrair_dados_detalhes(exemplo)
        print(f"Dados extraídos: {dados}")
        
        # Testa busca de rubrica se disponível
        cod_rubrica = dados.get('cod_rubrica')
        if cod_rubrica:
            # rubrica_id = buscar_rubrica_id_por_codigo(cod_rubrica)
            print(f"cod_rubrica encontrado: {cod_rubrica}")
        
        print("-" * 50)

def gerar_relatorio_tabela_ramificada():
    """
    Gera relatório da tabela ramificada.
    """
    print("\n=== RELATÓRIO DA TABELA RAMIFICADA ===")
    
    try:
        # Total de registros
        query_total = text("""
            SELECT COUNT(*) as total
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
        """)
        
        total = db.session.execute(query_total).first().total
        print(f"Total de registros na tabela ramificada: {total}")
        
        # Registros com rubrica
        query_com_rubrica = text("""
            SELECT COUNT(*) as total
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO
            WHERE rubrica_id IS NOT NULL
        """)
        
        com_rubrica = db.session.execute(query_com_rubrica).first().total
        print(f"Registros com rubrica: {com_rubrica}")
        print(f"Registros sem rubrica: {total - com_rubrica}")
        
        # Exemplos
        query_exemplos = text("""
            SELECT TOP 10
                fr.id,
                fr.fc_id,
                fr.cod_fc,
                fr.caracteristica,
                fr.rubrica_id,
                fg.cod as fc_principal_cod
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO fr
            JOIN SGDP_SISTEMA_DE_FCS_GERAL fg ON fg.id = fr.fc_id
            ORDER BY fr.id DESC
        """)
        
        print("\nExemplos de registros ramificados:")
        exemplos = db.session.execute(query_exemplos).fetchall()
        
        for exemplo in exemplos:
            rubrica_info = f"Rubrica: {exemplo.rubrica_id}" if exemplo.rubrica_id else "Sem rubrica"
            print(f"  ID: {exemplo.id} | FC: {exemplo.fc_principal_cod} | cod_fc: {exemplo.cod_fc} | {rubrica_info}")
        
    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_populacao_ramificada():
    """
    Executa todo o processo de população da tabela ramificada.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO DE POPULAÇÃO DA TABELA RAMIFICADA ===\n")
        
        # Teste de extração primeiro
        #testar_extracao_detalhes()
        
        # População principal
        popular_tabela_ramificada()
        
        # Relatório final
        gerar_relatorio_tabela_ramificada()
        
        print("\n=== PROCESSO COMPLETO CONCLUÍDO ===")

if __name__ == "__main__":
    executar_populacao_ramificada()