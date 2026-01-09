# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para extrair e processar dados da tabela SGDP_OCORRENCIAS, 
   transformando o campo 'detalhes' em colunas separadas e inserindo na tabela SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_DETALHES.
   Inclui mapeamento de códigos FC integrado no código."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import re
import codecs
import json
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
# Dados de Categorização FC (INTEGRADO NO CÓDIGO)
# =================================================================================================================================================================

FC_CATEGORIZADO_DATA = [
    {'cod': 150, 'tipo_de_ocorrencia': 'Função Comissionada Administrativa Educacional - FCAE I - II'},
    {'cod': 151, 'tipo_de_ocorrencia': 'Função Comissionada Administrativa Educacional - FCAE I - II'},
    {'cod': 175, 'tipo_de_ocorrencia': 'Função Comissionada de Assessoramento Contábil - FCAC'},
    {'cod': 177, 'tipo_de_ocorrencia': 'Função Comissionada do Poder Executivo - FCPE'},
    {'cod': 187, 'tipo_de_ocorrencia': 'Função Comissionada do Poder Executivo - FCPE'},
    {'cod': 188, 'tipo_de_ocorrencia': 'Função Comissionada do Poder Executivo - FCPE'},
    {'cod': 189, 'tipo_de_ocorrencia': 'Função Comissionada do Poder Executivo - FCPE'},
    {'cod': 190, 'tipo_de_ocorrencia': 'Função Comissionada do Poder Executivo - FCPE'},
    {'cod': 204, 'tipo_de_ocorrencia': 'Função Comissionada para Coordenador Pedagógico de Mediação Tecnológica'},
    {'cod': 205, 'tipo_de_ocorrencia': 'Função Comissionada para Assessor Pedagógico de Mediação Tecnológica'},
    {'cod': 232, 'tipo_de_ocorrencia': 'Função Comissionada de Administração Educacional - FCE - FC Centralizada'},
    {'cod': 233, 'tipo_de_ocorrencia': 'Função Comissionada de Administração Educacional - FCE - FC Centralizada'},
    {'cod': 234, 'tipo_de_ocorrencia': 'Função Comissionada de Administração Educacional - FCE - FC Centralizada'},
    {'cod': 235, 'tipo_de_ocorrencia': 'Função Comissionada de Administração Educacional - FCE - FC Centralizada'},
    {'cod': 236, 'tipo_de_ocorrencia': 'Função Comissionada de Administração Educacional - FCE - FC Centralizada'},
    {'cod': 237, 'tipo_de_ocorrencia': 'Função Comissionada de Administração Educacional - FCE - FC Centralizada'},
    {'cod': 238, 'tipo_de_ocorrencia': 'Função Comissionada de Administração Educacional - FCE - FC Centralizada'},
    {'cod': 239, 'tipo_de_ocorrencia': 'Função Comissionada de Administração Educacional - FCE - FC Centralizada'},
    {'cod': 240, 'tipo_de_ocorrencia': 'Função Comissionada de Coordenação Regional de Educação - FCCRE - Assessor Pedagógico'},
    {'cod': 241, 'tipo_de_ocorrencia': 'Função Comissionada de Coordenação Regional de Educação - FCCRE - Assessor Financeiro'},
    {'cod': 242, 'tipo_de_ocorrencia': 'Função Comissionada de Coordenação Regional de Educação - FCCRE - Inspetor Escolar'},
    {'cod': 243, 'tipo_de_ocorrencia': 'Função Comissionada de Coordenação Regional de Educação - FCCRE - Supervisor Administrativo Educacional'},
    {'cod': 244, 'tipo_de_ocorrencia': 'Função Comissionada de Coordenação Regional de Educação - FCCRE - Supervisor de Apoio Administrativo'},
    {'cod': 266, 'tipo_de_ocorrencia': 'Função Comissionada de Assessoramento Pedagógico - FCES'},
    {'cod': 267, 'tipo_de_ocorrencia': 'Função Comissionada de Assessoramento Pedagógico - FCEs'},
    {'cod': 268, 'tipo_de_ocorrencia': 'Função Comissionada de Assessoramento Pedagógico - FCES'},
    {'cod': 269, 'tipo_de_ocorrencia': 'Função Comissionada de Assessoramento Pedagógico - FCEs'},
    {'cod': 279, 'tipo_de_ocorrencia': 'Função Comissionada do Sistema Estruturador das Redes de Gestão - Patrimônio'},
    {'cod': 281, 'tipo_de_ocorrencia': 'Função Comissionada do Sistema Estruturador das Redes de Gestão - Patrimônio'},
    {'cod': 284, 'tipo_de_ocorrencia': 'Função Comissionada do Sistema Estruturador das Redes de Gestão - Compras e Contratos'},
    {'cod': 286, 'tipo_de_ocorrencia': 'Função Comissionada do Sistema Estruturador das Redes de Gestão - Compras e Contratos'},
    {'cod': 287, 'tipo_de_ocorrencia': 'Função Comissionada do Sistema Estruturador das Redes de Gestão - Compras e Contratos'},
    {'cod': 291, 'tipo_de_ocorrencia': 'Função Comissionada do Sistema Estruturador das Redes de Gestão - Planejamento'},
    {'cod': 294, 'tipo_de_ocorrencia': 'Função Comissionada do Sistema Estruturador das Redes de Gestão - Finanças'},
    {'cod': 299, 'tipo_de_ocorrencia': 'Função Comissionada do Sistema Estruturador das Redes de Gestão - Inovação'},
    {'cod': 320, 'tipo_de_ocorrencia': 'Função Comissionada do Centro de Atendimento Educacional Florescer - FCEFLOR'},
    {'cod': 321, 'tipo_de_ocorrencia': 'Função Comissionada do Centro de Atendimento Educacional Florescer - FCEFLOR'},
    {'cod': 322, 'tipo_de_ocorrencia': 'Função Comissionada do Centro de Atendimento Educacional Florescer - FCEFLOR'},
    {'cod': 323, 'tipo_de_ocorrencia': 'Função Comissionada do Centro de Atendimento Educacional Florescer - FCEFLOR'},
    {'cod': 324, 'tipo_de_ocorrencia': 'Função Comissionada do Centro de Estudo e Pesquisa Ciranda da Arte - FCECECA'},
    {'cod': 326, 'tipo_de_ocorrencia': 'Função Comissionada de Gestor Escolar - Unidades Parciais - Fixo'},
    {'cod': 327, 'tipo_de_ocorrencia': 'Função Comissionada de Gestor Escolar - Unidades Parciais - Variável 1'},
    {'cod': 328, 'tipo_de_ocorrencia': 'Função Comissionada de Gestor Escolar - Unidades Parciais - Variável 2'},
    {'cod': 329, 'tipo_de_ocorrencia': 'Função Comissionada de Gestor Escolar - Unidades Parciais - Variável 3'},
    {'cod': 330, 'tipo_de_ocorrencia': 'Função Comissionada Educacional Secretário Escolar e Coordenador Administrativo Financeiro - Unidades Parciais - Fixo'},
    {'cod': 331, 'tipo_de_ocorrencia': 'Função Comissionada Educacional Secretário Escolar e Coordenador Administrativo Financeiro - Unidades Parciais - Variável 1'},
    {'cod': 332, 'tipo_de_ocorrencia': 'Função Comissionada Educacional Secretário Escolar e Coordenador Administrativo Financeiro - Unidades Parciais - Variável 2'},
    {'cod': 333, 'tipo_de_ocorrencia': 'Função Comissionada Educacional Secretário Escolar e Coordenador Administrativo Financeiro - Unidades Parciais - Variável 3'},
    {'cod': 334, 'tipo_de_ocorrencia': 'Função Comissionada Educacional de Gestor Escolar dos Centros de Ensino em Período Integral - Fixo'},
    {'cod': 335, 'tipo_de_ocorrencia': 'Função Comissionada Educacional de Gestor Escolar dos Centros de Ensino em Período Integral - Variável 1'},
    {'cod': 336, 'tipo_de_ocorrencia': 'Função Comissionada Educacional de Gestor Escolar dos Centros de Ensino em Período Integral - Variável 2'},
    {'cod': 337, 'tipo_de_ocorrencia': 'Função Comissionada Educacional de Gestor Escolar dos Centros de Ensino em Período Integral - Variável 3'},
    {'cod': 338, 'tipo_de_ocorrencia': 'Função Comissionada Secretário Escolar e Coordenador Administrativo Financeiro dos dos Centros de Ensino em Período Integral - Fixo'},
    {'cod': 339, 'tipo_de_ocorrencia': 'Função Comissionada Secretário Escolar e Coordenador Administrativo Financeiro dos dos Centros de Ensino em Período Integral - Variável 1'},
    {'cod': 340, 'tipo_de_ocorrencia': 'Função Comissionada Secretário Escolar e Coordenador Administrativo Financeiro dos dos Centros de Ensino em Período Integral - Variável 2'},
    {'cod': 341, 'tipo_de_ocorrencia': 'Função Comissionada Secretário Escolar e Coordenador Administrativo Financeiro dos dos Centros de Ensino em Período Integral - Variável 3'},
    {'cod': 342, 'tipo_de_ocorrencia': 'Complemento de Vencimento Variável 1'},
    {'cod': 343, 'tipo_de_ocorrencia': 'Complemento de Vencimento Variável 2'},
    {'cod': 344, 'tipo_de_ocorrencia': 'Complemento de Vencimento Variável 3'},
    {'cod': 345, 'tipo_de_ocorrencia': 'Complemento de Vencimento Variável 4'},
    {'cod': 346, 'tipo_de_ocorrencia': 'Complemento de Vencimento - Centro de Ensino Em Período Integral - Variável 1'},
    {'cod': 347, 'tipo_de_ocorrencia': 'Complemento de Vencimento - Centro de Ensino Em Período Integral - Variável 2'},
    {'cod': 348, 'tipo_de_ocorrencia': 'Complemento de Vencimento - Centro de Ensino Em Período Integral - Variável 3'},
    {'cod': 349, 'tipo_de_ocorrencia': 'Complemento de Vencimento - Centro de Ensino Em Período Integral - Variável 4'},
    {'cod': 399, 'tipo_de_ocorrencia': 'Função Comissionada do Agrocolégio Estadual Maguito Vilela - FCEAGRO'},
    {'cod': 400, 'tipo_de_ocorrencia': 'Função Comissionada do Agrocolégio Estadual Maguito Vilela - FCEAGRO'},
    {'cod': 414, 'tipo_de_ocorrencia': 'Gratificação Educacional Centralizada - GRAT-CENT'},
    {'cod': 418, 'tipo_de_ocorrencia': 'Gratificação Educacional Centralizada - GRAT-CENT'},
    {'cod': 423, 'tipo_de_ocorrencia': 'Gratificação de Assessor Pedagógico - GRAT-APED'},
    {'cod': 424, 'tipo_de_ocorrencia': 'Gratificação de Assessor Pedagógico - GRAT-APED'},
    {'cod': 425, 'tipo_de_ocorrencia': 'Gratificação de Assessor Pedagógico - GRAT-APED'},
    {'cod': 427, 'tipo_de_ocorrencia': 'Gratificação de Assessor Financeiro - GRAT-AFIN'},
    {'cod': 431, 'tipo_de_ocorrencia': 'Gratificação de Inspetor Escolar - GRAT-IESC'},
    {'cod': 432, 'tipo_de_ocorrencia': 'Gratificação de Supervisor Administrativo Educacional - GRAT-SAE'},
    {'cod': 435, 'tipo_de_ocorrencia': 'Gratificação de Supervisor de Apoio Administrativo - GRAT-SAD'},
    {'cod': 438, 'tipo_de_ocorrencia': 'Gratificação Educacional de Secretário Escolar e Coordenador Administrativo Financeiro - Unidades Parciais - GRATSECAF - Fixo'},
    {'cod': 439, 'tipo_de_ocorrencia': 'Gratificação Educacional de Secretário Escolar e Coordenador Administrativo Financeiro - Unidades Parciais - GRATSECAF - Variável 1'},
    {'cod': 440, 'tipo_de_ocorrencia': 'Gratificação Educacional de Secretário Escolar e Coordenador Administrativo Financeiro - Unidades Parciais - GRATSECAF - Variável 2'},
    {'cod': 441, 'tipo_de_ocorrencia': 'Gratificação Educacional de Secretário Escolar e Coordenador Administrativo Financeiro - Unidades Parciais - GRATSECAF - Variável 3'},
    {'cod': 442, 'tipo_de_ocorrencia': 'Gratificação Educacional de Secretário Escolar e Coordenador Administrativo Financeiro dos Centros de Ensino em Período Integral - GRATSECAF-C'},
    {'cod': 443, 'tipo_de_ocorrencia': 'Gratificação Educacional de Secretário Escolar e Coordenador Administrativo Financeiro dos Centros de Ensino em Período Integral - GRATSECAF-C'},
    {'cod': 444, 'tipo_de_ocorrencia': 'Gratificação Educacional de Secretário Escolar e Coordenador Administrativo Financeiro dos Centros de Ensino em Período Integral - GRATSECAF-C'},
    {'cod': 445, 'tipo_de_ocorrencia': 'Gratificação Educacional de Secretário Escolar e Coordenador Administrativo Financeiro dos Centros de Ensino em Período Integral - GRATSECAF-C'},
    {'cod': 446, 'tipo_de_ocorrencia': 'Gratificação Educacional de Gestor Pedagógico - GRATGP'},
    {'cod': 447, 'tipo_de_ocorrencia': 'Gratificação Educacional de Assessoria Pedagógica Regional - GRATAPCRE'},
    {'cod': 448, 'tipo_de_ocorrencia': 'Gratificação Educacional de Assessoria Pedagógica Central - GRATAPCENT'},
    {'cod': 449, 'tipo_de_ocorrencia': 'Gratificação de Tutor Educacional - GRATTE'},
    {'cod': 251, 'tipo_de_ocorrencia': 'Gratificação de Dedicação Plena e Integral - GDPI - Lei 20.917/20 Decisão Judicial'},
    {'cod': 251, 'tipo_de_ocorrencia': 'Gratificação de Dedicação Plena e Integral - GDPI - Lei 21.316/2022 Decisão Judicial'}
]

# =================================================================================================================================================================
# Funções de Decodificação e Parsing (Mantidas iguais)
# =================================================================================================================================================================

def decodificar_unicode(texto):
    """
    Decodifica caracteres unicode de forma simplificada.
    """
    if not texto or not isinstance(texto, str):
        return str(texto) if texto else ""
    
    try:
        return codecs.decode(texto, 'unicode_escape')
    except:
        # Fallback manual se der erro
        substituicoes = {
            '\u00e7': 'ç', '\u00e3': 'ã', '\u00e1': 'á', '\u00e9': 'é',
            '\u00ed': 'í', '\u00f3': 'ó', '\u00fa': 'ú', '\u00e0': 'à',
            '\u00ea': 'ê', '\u00f4': 'ô', '\u00e2': 'â', '\u00fc': 'ü',
            '\u00c7': 'Ç', '\u00c3': 'Ã', '\u00c1': 'Á', '\u00c9': 'É',
            '\u00cd': 'Í', '\u00d3': 'Ó', '\u00da': 'Ú', '\u00f5': 'õ',
            '\u00d5': 'Õ', '\u00f1': 'ñ', '\u00d1': 'Ñ'
        }
        
        texto_resultado = texto
        for unicode_char, char_normal in substituicoes.items():
            texto_resultado = texto_resultado.replace(unicode_char, char_normal)
        
        return texto_resultado

def extrair_dados_detalhes(detalhes_texto):
    """
    Extrai dados estruturados da string de detalhes.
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

def limpar_valor(valor):
    """
    Limpa e padroniza valores extraídos.
    """
    if valor is None:
        return ""
    
    valor_str = str(valor).strip()
    
    # Remove aspas extras
    if valor_str.startswith('"') and valor_str.endswith('"'):
        valor_str = valor_str[1:-1]
    
    return valor_str

# =================================================================================================================================================================
# Função para Criar Mapeamento FC (NOVA - SUBSTITUI A LEITURA DO ARQUIVO)
# =================================================================================================================================================================

def criar_mapeamento_fc():
    """
    Cria o dicionário de mapeamento de tipos de ocorrência para códigos FC
    usando os dados integrados no código.
    
    Returns:
        dict: Dicionário mapeando tipo_de_ocorrencia -> cod_fc
    """
    print("Criando mapeamento FC a partir dos dados integrados...")
    
    mapeamento = {}
    
    # Processa os dados da lista FC_CATEGORIZADO_DATA
    for item in FC_CATEGORIZADO_DATA:
        tipo_ocorrencia = str(item['tipo_de_ocorrencia']).strip()
        cod_fc = str(item['cod']).strip()
        
        if tipo_ocorrencia and cod_fc:
            mapeamento[tipo_ocorrencia] = cod_fc
    
    print(f"Mapeamento criado com sucesso!")
    print(f"  - Total de mapeamentos: {len(mapeamento)}")
    print(f"  - Códigos FC únicos: {len(set(mapeamento.values()))}")
    print(f"  - Tipos de ocorrência únicos: {len(set(mapeamento.keys()))}")
    
    # Mostra alguns exemplos
    print(f"  - Exemplos de mapeamentos:")
    for i, (tipo_ocorrencia, cod_fc) in enumerate(list(mapeamento.items())[:5]):
        print(f"    {i+1}. {tipo_ocorrencia} -> {cod_fc}")
    
    if len(mapeamento) > 5:
        print(f"    ... e mais {len(mapeamento) - 5} mapeamentos")
    
    return mapeamento

# =================================================================================================================================================================
# Função para Inserir Dados na Tabela
# =================================================================================================================================================================

def inserir_dados_na_tabela(dados_processados, mapeamento_fc, mes_atual, ano_atual):
    """
    Insere os dados processados na tabela SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_DETALHES.
    
    Args:
        dados_processados (list): Lista de dicionários com os dados processados
        mapeamento_fc (dict): Dicionário mapeando tipo_ocorrencia -> cod_fc
        
    Returns:
        dict: Estatísticas da inserção
    """
    if not dados_processados:
        print("Nenhum dado para inserir!")
        return {}
    
    print(f"\n=== INSERINDO DADOS NA TABELA ===")
    print(f"Total de registros para inserir: {len(dados_processados)}")
    

    try:
        # Contadores para estatísticas
        registros_inseridos = 0
        registros_com_erro = 0
        registros_com_cod_fc = 0
        registros_sem_cod_fc = 0
        
        # Contadores para rubricas
        registros_com_detalhe_rubrica = 0
        registros_usando_rubrica_fallback = 0
        
        # Query de inserção
        query_insert = text("""
            INSERT INTO SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_DETALHES (
                ocorrencia_id,
                cod_fc,
                detalhe_cod_rubrica,
                detalhe_cod_tipo_ocorrencia,
                detalhe_nivel_fc,
                detalhe_nome_fc,
                detalhe_nome_tipo_ocorrencia,
                detalhe_tipo_rubrica,
                atualizado_em,
                criado_em,
                referencia_id,
                modulacao_id
            ) VALUES (
                :ocorrencia_id,
                :cod_fc,
                :detalhe_cod_rubrica,
                :detalhe_cod_tipo_ocorrencia,
                :detalhe_nivel_fc,
                :detalhe_nome_fc,
                :detalhe_nome_tipo_ocorrencia,
                :detalhe_tipo_rubrica,
                :atualizado_em,
                :criado_em,     
                :referencia_id,
                :modulacao_id
            )
        """)
        
        # Buscar referencia_id
        referencia_id = buscar_referencia_id(mes_atual, ano_atual)

        # Processa cada registro
        for i, registro in enumerate(dados_processados):
            if i % 1000 == 0 and i > 0:
                print(f"  Inserindo registro {i}/{len(dados_processados)}")
            
            try:
                # Determina cod_fc
                cod_fc = ""
                tipo_ocorrencia = registro.get('tipo_de_ocorrencia', "")
                
                # Primeiro tenta usar o cod_fc extraído dos detalhes
                if registro.get('detalhe_cod_fc'):
                    cod_fc = registro['detalhe_cod_fc']
                    registros_com_cod_fc += 1
                # Se não tem, tenta usar o mapeamento
                elif tipo_ocorrencia and tipo_ocorrencia.strip() in mapeamento_fc:
                    cod_fc = mapeamento_fc[tipo_ocorrencia.strip()]
                    registros_com_cod_fc += 1
                else:
                    # Busca parcial (case-insensitive) no mapeamento
                    encontrado = False
                    if tipo_ocorrencia and tipo_ocorrencia.strip():
                        tipo_ocorrencia_limpo = tipo_ocorrencia.strip().lower()
                        for tipo_mapeado, cod_fc_mapeado in mapeamento_fc.items():
                            if (tipo_ocorrencia_limpo in tipo_mapeado.lower() or 
                                tipo_mapeado.lower() in tipo_ocorrencia_limpo):
                                cod_fc = cod_fc_mapeado
                                registros_com_cod_fc += 1
                                encontrado = True
                                break
                    
                    if not encontrado:
                        registros_sem_cod_fc += 1

                # Determina detalhe_cod_rubrica com fallback
                detalhe_cod_rubrica = registro.get('detalhe_cod_rubrica', '').strip()

                if detalhe_cod_rubrica:
                    # Detalhes já encontrou a rubrica, usa ela
                    registros_com_detalhe_rubrica += 1
                else:
                    # Usa a rubrica principal como fallback
                    rubrica_fallback = registro.get('rubrica', '').strip()
                    if rubrica_fallback:
                        detalhe_cod_rubrica = rubrica_fallback
                        registros_usando_rubrica_fallback += 1
                        # Se nem a rubrica da tabela principal tem valor, fica vazio mesmo

                # Prepara os dados para inserção
                dados_insert = {
                    'ocorrencia_id': registro.get('id'),
                    'cod_fc': cod_fc,
                    'detalhe_cod_rubrica': detalhe_cod_rubrica,
                    'detalhe_cod_tipo_ocorrencia': registro.get('detalhe_cod_tipo_ocorrencia', ''),
                    'detalhe_nivel_fc': registro.get('detalhe_nivel_fc', ''),
                    'detalhe_nome_fc': registro.get('detalhe_nome_fc', ''),
                    'detalhe_nome_tipo_ocorrencia': registro.get('detalhe_nome_tipo_ocorrencia', ''),
                    'detalhe_tipo_rubrica': registro.get('detalhe_tipo_rubrica', ''),
                    'atualizado_em': datetime.now(),
                    'criado_em': datetime.now(),
                    'referencia_id': referencia_id,
                    'modulacao_id': registro.get('modulacao_id'),
                }
                
                # Executa a inserção
                db.session.execute(query_insert, dados_insert)
                registros_inseridos += 1
                
                # Commit a cada 1000 registros para evitar problemas de memória
                if i % 1000 == 0 and i > 0:
                    db.session.commit()
                
            except Exception as e:
                print(f"Erro ao inserir registro {i}: {e}")
                registros_com_erro += 1
                continue
        
        # Commit final
        db.session.commit()
        
        # Estatísticas finais
        estatisticas = {
            'total_processados': len(dados_processados),
            'registros_inseridos': registros_inseridos,
            'registros_com_erro': registros_com_erro,
            'registros_com_cod_fc': registros_com_cod_fc,
            'registros_sem_cod_fc': registros_sem_cod_fc
        }
        
        print(f"\n=== RELATÓRIO DE INSERÇÃO ===")
        print(f"Total processados: {estatisticas['total_processados']}")
        print(f"Registros inseridos: {estatisticas['registros_inseridos']}")
        print(f"Registros com erro: {estatisticas['registros_com_erro']}")
        print(f"Registros com cod_fc: {estatisticas['registros_com_cod_fc']}")
        print(f"Registros sem cod_fc: {estatisticas['registros_sem_cod_fc']}")
        
        if estatisticas['total_processados'] > 0:
            percentual_sucesso = (estatisticas['registros_inseridos'] / estatisticas['total_processados']) * 100
            percentual_com_fc = (estatisticas['registros_com_cod_fc'] / estatisticas['total_processados']) * 100
            print(f"Percentual de sucesso: {percentual_sucesso:.1f}%")
            print(f"Percentual com cod_fc: {percentual_com_fc:.1f}%")
        
        return estatisticas
        
    except Exception as e:
        print(f"Erro geral na inserção: {e}")
        db.session.rollback()
        return {}

# =================================================================================================================================================================
# Função Principal de Extração (Adaptada)
# =================================================================================================================================================================

def extrair_e_inserir_dados_ocorrencias():
    """
    Extrai dados da tabela SGDP_OCORRENCIAS e insere na tabela SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_DETALHES.
    """
    print("=== EXTRAINDO E INSERINDO DADOS DA TABELA SGDP_OCORRENCIAS ===")
    
    try:
        data_atual = datetime.now()
        mes_atual = data_atual.month
        ano_atual = data_atual.year

        # Primeiro dia do mês
        primeiro_dia = date(ano_atual, mes_atual, 1)
        
        # Último dia do mês
        ultimo_dia_numero = monthrange(ano_atual, mes_atual)[1]
        ultimo_dia = date(ano_atual, mes_atual, ultimo_dia_numero)
        
        # Cria o mapeamento FC a partir dos dados integrados
        mapeamento_fc = criar_mapeamento_fc()

        # Query principal para buscar os dados
        # query_ocorrencias = text("""
        #     SELECT 
        #         id,
        #         vinculo_id,
        #         identificador,
        #         rubrica,
        #         tipo_de_ocorrencia,
        #         data_de_inicio,
        #         data_de_termino,
        #         data_de_invalidacao,
        #         detalhes
        #     FROM SGDP_OCORRENCIAS 
        #     WHERE detalhes IS NOT NULL
        #     AND (
        #         data_de_termino IS NULL
        #         OR (
        #             data_de_termino >= :primeiro_dia
        #         )
        #     )
        #     AND data_de_inicio <= :ultimo_dia
        #     AND data_de_invalidacao IS NULL
        #     ORDER BY vinculo_id, identificador
        # """)
        # Query principal para buscar os dados

        query_ocorrencias = text("""
            SELECT 
                o.id,
                o.vinculo_id,
                o.identificador,
                o.rubrica,
                o.tipo_de_ocorrencia,
                o.data_de_inicio,
                o.data_de_termino,
                o.data_de_invalidacao,
                o.detalhes,
                (SELECT TOP 1 m.id 
                FROM SGDP_MODULACOES m 
                WHERE m.vinculo_id = o.vinculo_id 
                AND (m.data_retirada IS NULL OR m.data_retirada > :primeiro_dia)
                ORDER BY m.data_aparicao DESC) as modulacao_id
            FROM SGDP_OCORRENCIAS o
            WHERE o.detalhes IS NOT NULL
            AND (
                o.data_de_termino IS NULL
                OR o.data_de_termino >= :primeiro_dia
            )
            AND o.data_de_inicio <= :ultimo_dia
            AND o.data_de_invalidacao IS NULL
            ORDER BY o.vinculo_id, o.identificador
        """)

        print("Executando query para buscar ocorrências...")
        resultados = db.session.execute(query_ocorrencias, {
            'primeiro_dia': primeiro_dia,
            'ultimo_dia': ultimo_dia
        }).fetchall()
        print(f"Encontrados {len(resultados)} registros com detalhes")
        
        if not resultados:
            print("Nenhum registro encontrado!")
            return {}
        
        # Lista para armazenar os dados processados
        dados_processados = []
        
        # Conjunto para coletar todas as chaves únicas dos detalhes
        todas_chaves_detalhes = set()
        
        print("\nProcessando registros...")
        
        # Primeira passada: coletar todas as chaves possíveis
        print("Primeira passada: coletando chaves dos detalhes...")
        for i, registro in enumerate(resultados):
            if i % 1000 == 0:
                print(f"  Analisando registro {i+1}/{len(resultados)}")
            
            dados_detalhes = extrair_dados_detalhes(registro.detalhes)
            todas_chaves_detalhes.update(dados_detalhes.keys())
        
        print(f"Encontradas {len(todas_chaves_detalhes)} chaves únicas nos detalhes")
        
        # Segunda passada: processar todos os registros
        print("\nSegunda passada: processando todos os registros...")
        for i, registro in enumerate(resultados):
            if i % 1000 == 0:
                print(f"  Processando registro {i+1}/{len(resultados)}")
            
            # Dados básicos da tabela
            linha_dados = {
                'id': registro.id,
                'vinculo_id': registro.vinculo_id,
                'identificador': registro.identificador,
                'rubrica': registro.rubrica,
                'tipo_de_ocorrencia': registro.tipo_de_ocorrencia,
                'data_de_inicio': registro.data_de_inicio,
                'data_de_termino': registro.data_de_termino,
                'data_de_invalidacao': registro.data_de_invalidacao,
                'modulacao_id': registro.modulacao_id
            }
            
            # Extrai dados dos detalhes
            dados_detalhes = extrair_dados_detalhes(registro.detalhes)
            
            # Adiciona todas as chaves dos detalhes como colunas
            for chave in todas_chaves_detalhes:
                valor = dados_detalhes.get(chave, "")
                linha_dados[f"detalhe_{chave}"] = limpar_valor(valor)
            
            dados_processados.append(linha_dados)
        
        print(f"Processamento concluído! {len(dados_processados)} registros processados")
        
        # Insere os dados na tabela
        estatisticas_insercao = inserir_dados_na_tabela(dados_processados, mapeamento_fc, mes_atual, ano_atual)
        
        return estatisticas_insercao
        
    except Exception as e:
        print(f"Erro ao extrair e inserir dados: {e}")
        return {}

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_processo_completo():
    """
    Executa todo o processo de extração e inserção.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== PROCESSO DE EXTRAÇÃO E INSERÇÃO SGDP_OCORRENCIAS ===\n")
        
        # Extração e inserção dos dados
        print("1. Extraindo e inserindo dados na tabela...")
        estatisticas = extrair_e_inserir_dados_ocorrencias()
        
        if estatisticas and estatisticas.get('registros_inseridos', 0) > 0:
            print("\n=== PROCESSO CONCLUÍDO COM SUCESSO ===")
            return True
        else:
            print("\n=== PROCESSO CONCLUÍDO COM ERROS ===")
            return False

def buscar_referencia_id(mes_atual, ano_atual):
    """
    Busca o ID da referência baseado no mês e ano.
    
    Args:
        mes (int): Mês (1-12)
        ano (int): Ano (ex: 2025)
        
    Returns:
        int: ID da referência encontrada ou None
    """
    try:
        query = text("""
            SELECT id 
            FROM SGDP_REFERENCIAS 
            WHERE mes = :mes AND ano = :ano
        """)
        
        result = db.session.execute(query, {'mes': mes_atual, 'ano': ano_atual})
        resultado = result.fetchone()
        result.close()
        
        if resultado:
            referencia_id = resultado.id
            print(f"Referência ID encontrada: {referencia_id} (Mês: {mes_atual:02d}, Ano: {ano_atual})")
            return referencia_id
        else:
            print(f"ERRO: Referência não encontrada para Mês: {mes_atual:02d}, Ano: {ano_atual}")
            print(f"DICA: Verifique se existe um registro na tabela SGDP_REFERENCIAS com mes={mes_atual} e ano={ano_atual}")
            return None
            
    except Exception as e:
        print(f"ERRO ao buscar referencia_id: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return None

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    executar_processo_completo()