# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para importar dados do arquivo Excel Base Calculos para a tabela SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_BASE.
   Inclui lógica complexa para encontrar o modulacao_id correto através de múltiplas tabelas."""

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
# Função para Gerar Caminho do Arquivo
# =================================================================================================================================================================

def gerar_caminho_arquivo(mes, ano):
    """
    Gera o caminho do arquivo Excel baseado no mês e ano.
    """
    mes_formatado = f"{int(mes):02d}"
    referencia = f"{mes_formatado}{ano}"

    # Usando os.path.join para montar o caminho de forma segura no Windows
    caminho = os.path.join(
        "Z:\\",                        # drive
        "SUPGDP",
        f"ASSESSORIA SUPGDP\\{ano}",
        "Gratificacoes",
        f"mes {mes}",
        f"Base Calculos para Envio {referencia}.xlsx"
    )
    # caminho = r'Z:\SUPGDP\ASSESSORIA SUPGDP\2025\Gratificações\mes 09\Base Calculos para Envio 092025.xlsx'
    print(f"Caminho gerado: {caminho}")
    return caminho

# =================================================================================================================================================================
# Função para Carregar Arquivo Excel
# =================================================================================================================================================================

def carregar_arquivo_excel(caminho_arquivo):
    """
    Carrega o arquivo Excel e processa os dados.
    
    Args:
        caminho_arquivo (str): Caminho para o arquivo Excel
        
    Returns:
        pd.DataFrame: DataFrame com os dados processados
    """
    try:
        print(f"Carregando arquivo: {caminho_arquivo}")
        
        # Verifica se o arquivo existe
        if not os.path.exists(caminho_arquivo):
            print(f"ERRO: Arquivo não encontrado: {caminho_arquivo}")
            return None
        
        # Carrega o arquivo Excel (pulando primeira linha e primeira coluna)
        df = pd.read_excel(caminho_arquivo, skiprows=1)  # Pula primeira linha
        
        # Remove a primeira coluna se necessário
        if len(df.columns) > 0 and df.columns[0].startswith('Unnamed'):
            df = df.drop(df.columns[0], axis=1)
        
        print(f"Arquivo carregado com sucesso!")
        print(f"  - Total de registros: {len(df)}")
        print(f"  - Colunas disponíveis: {list(df.columns)}")
        
        # Remove linhas completamente vazias
        df = df.dropna(how='all')
        
        print(f"  - Registros após limpeza: {len(df)}")
        
        return df
        
    except Exception as e:
        print(f"Erro ao carregar arquivo Excel: {e}")
        return None

# =================================================================================================================================================================
# Função para Buscar Modulacao ID
# =================================================================================================================================================================

# =================================================================================================================================================================
# Função para Buscar Modulacao ID
# =================================================================================================================================================================

def buscar_modulacao_id(vinculo_valor, coord_regional, inep, funcao_id, cpf_servidor=None):
    """
    Busca o modulacao_id correto através de estratégia progressiva:
    1. Busca por vinculo_id (obrigatório)
    2. Se múltiplos resultados, filtra por funcao_id
    3. Se ainda múltiplos, filtra por unidade_id
    
    Args:
        vinculo_valor (str): Valor do vínculo do Excel
        coord_regional (str): Coordenação regional do Excel
        inep (str): INEP do Excel
        funcao_id (str/int): Função ID do Excel
        cpf_servidor (str): CPF do servidor (usado quando vínculo está vazio)
        
    Returns:
        int: modulacao_id encontrado ou None
    """
    try:
        vinculo_id = None
        
        # ========================================
        # ETAPA 1: OBTER VINCULO_ID
        # ========================================
        
        vinculo_vazio = pd.isna(vinculo_valor) or str(vinculo_valor).strip() == '' or vinculo_valor is None

        if vinculo_vazio:
            print(f"  VÍNCULO vazio - Tentando buscar através do CPF")
            
            if pd.isna(cpf_servidor) or cpf_servidor is None:
                print(f"  ERRO: Vínculo e CPF estão vazios")
                return None
            
            cpf_limpo = str(cpf_servidor).strip().replace('.', '').replace('-', '').replace(' ', '')
            
            if not cpf_limpo:
                print(f"  ERRO: CPF vazio após limpeza")
                return None
                
            if len(cpf_limpo) != 11:
                print(f"  AVISO: CPF com tamanho diferente de 11: {cpf_limpo}")
            
            print(f"  CPF limpo: {cpf_limpo}")
            
            # Busca servidor_id através do CPF
            query_servidor = text("""
                SELECT id as servidor_id
                FROM SGDP_SERVIDORES 
                WHERE REPLACE(REPLACE(REPLACE(cpf, '.', ''), '-', ''), ' ', '') = :cpf_limpo
            """)
            
            result = db.session.execute(query_servidor, {'cpf_limpo': cpf_limpo})
            resultado_servidor = result.fetchone()
            result.close()
            
            if not resultado_servidor:
                print(f"  ERRO: Servidor com CPF '{cpf_limpo}' não encontrado")
                return None
            
            servidor_id = resultado_servidor.servidor_id
            print(f"  Servidor ID encontrado: {servidor_id}")
            
            # Busca vinculo_id através do servidor_id
            query_vinculo_por_servidor = text("""
                SELECT id as vinculo_id
                FROM SGDP_VINCULOS 
                WHERE servidor_id = :servidor_id
            """)
            
            result = db.session.execute(query_vinculo_por_servidor, {'servidor_id': servidor_id})
            resultado_vinculo = result.fetchone()
            result.close()
            
            if not resultado_vinculo:
                print(f"  ERRO: Vínculo não encontrado para servidor_id '{servidor_id}'")
                return None
            
            vinculo_id = resultado_vinculo.vinculo_id
            print(f"  Vínculo ID encontrado através do CPF: {vinculo_id}")
            
        else:
            # Fluxo normal: busca através do vínculo
            try:
                vinculo_int = int(float(vinculo_valor))
            except (ValueError, TypeError) as e:
                print(f"  ERRO: Não foi possível converter vínculo '{vinculo_valor}': {e}")
                return None
            
            query_vinculo = text("""
                SELECT id as vinculo_id
                FROM SGDP_VINCULOS 
                WHERE vinculo = :vinculo_valor
            """)
            
            result = db.session.execute(query_vinculo, {'vinculo_valor': vinculo_int})
            resultado_vinculo = result.fetchone()
            result.close()
            
            if not resultado_vinculo:
                print(f"  ERRO: Vínculo '{vinculo_int}' não encontrado")
                return None
            
            vinculo_id = resultado_vinculo.vinculo_id
            print(f"  Vínculo ID encontrado: {vinculo_id}")
        
        # ========================================
        # ETAPA 2: BUSCAR MODULAÇÕES POR VINCULO_ID
        # ========================================
        
        query_modulacoes = text("""
            SELECT 
                id as modulacao_id,
                funcao_id,
                unidade_id
            FROM SGDP_MODULACOES 
            WHERE vinculo_id = :vinculo_id
        """)
        
        result = db.session.execute(query_modulacoes, {'vinculo_id': vinculo_id})
        modulacoes = result.fetchall()
        result.close()
        
        if not modulacoes:
            print(f"  ERRO: Nenhuma modulação encontrada para vinculo_id '{vinculo_id}'")
            return None
        
        print(f"  Encontradas {len(modulacoes)} modulação(ões) para vinculo_id '{vinculo_id}'")
        
        # Se encontrou apenas 1, retorna direto
        if len(modulacoes) == 1:
            modulacao_id = modulacoes[0].modulacao_id
            print(f"  ✓ Modulação única encontrada: {modulacao_id}")
            return modulacao_id
        
        # ========================================
        # ETAPA 3: MÚLTIPLAS MODULAÇÕES - FILTRAR POR FUNCAO_ID
        # ========================================
        
        print(f"  Múltiplas modulações encontradas. Tentando filtrar por funcao_id...")
        
        # Prepara funcao_id
        funcao_id_valor = None
        if not pd.isna(funcao_id) and str(funcao_id).strip() != '':
            try:
                funcao_id_valor = int(funcao_id)
                print(f"  Funcao ID do Excel: {funcao_id_valor}")
            except (ValueError, TypeError):
                print(f"  AVISO: Função ID inválido '{funcao_id}'")
        
        # Filtra por funcao_id
        if funcao_id_valor is not None:
            modulacoes_filtradas = [m for m in modulacoes if m.funcao_id == funcao_id_valor]
            
            if modulacoes_filtradas:
                print(f"  Filtradas {len(modulacoes_filtradas)} modulação(ões) por funcao_id '{funcao_id_valor}'")
                
                # Se ficou apenas 1, retorna
                if len(modulacoes_filtradas) == 1:
                    modulacao_id = modulacoes_filtradas[0].modulacao_id
                    print(f"  ✓ Modulação encontrada após filtro por funcao_id: {modulacao_id}")
                    return modulacao_id
                
                # Atualiza lista para próximo filtro
                modulacoes = modulacoes_filtradas
            else:
                print(f"  AVISO: Nenhuma modulação com funcao_id '{funcao_id_valor}'. Tentando outros filtros...")
        
        # ========================================
        # ETAPA 4: AINDA MÚLTIPLAS - FILTRAR POR UNIDADE_ID
        # ========================================
        
        print(f"  Ainda {len(modulacoes)} modulações. Tentando filtrar por unidade_id...")
        
        # Busca unidade_id baseado em coord_regional e INEP
        unidade_id = None
        
        if not pd.isna(coord_regional) and str(coord_regional).strip() != '':
            # Busca coordenacao_regional_id
            query_coord = text("""
                SELECT id as coordenacao_regional_id
                FROM SGDP_COORDENACOES_REGIONAIS
                WHERE nome LIKE :coord_regional
            """)
            
            result = db.session.execute(query_coord, {'coord_regional': f"%{str(coord_regional).strip()}%"})
            resultado_coord = result.fetchone()
            result.close()
            
            if resultado_coord:
                coordenacao_regional_id = resultado_coord.coordenacao_regional_id
                print(f"  Coordenação Regional ID: {coordenacao_regional_id}")
                
                # Prepara INEP
                inep_valor = None
                if not pd.isna(inep) and str(inep).strip() != '':
                    try:
                        inep_valor = int(float(inep))
                        print(f"  INEP do Excel: {inep_valor}")
                    except (ValueError, TypeError):
                        print(f"  AVISO: INEP inválido '{inep}'")
                
                # Busca unidade_id
                query_unidade = text("""
                    SELECT id as unidade_id
                    FROM SGDP_UNIDADES 
                    WHERE coordenacao_regional_id = :coordenacao_regional_id
                    AND (:inep IS NULL OR inep = :inep)
                """)
                
                result = db.session.execute(query_unidade, {
                    'coordenacao_regional_id': coordenacao_regional_id,
                    'inep': inep_valor
                })
                resultado_unidade = result.fetchone()
                result.close()
                
                if resultado_unidade:
                    unidade_id = resultado_unidade.unidade_id
                    print(f"  Unidade ID encontrada: {unidade_id}")
                else:
                    print(f"  AVISO: Unidade não encontrada com INEP. Tentando sem INEP...")
                    
                    query_unidade_flex = text("""
                        SELECT id as unidade_id
                        FROM SGDP_UNIDADES 
                        WHERE coordenacao_regional_id = :coordenacao_regional_id
                        LIMIT 1
                    """)
                    
                    result = db.session.execute(query_unidade_flex, {
                        'coordenacao_regional_id': coordenacao_regional_id
                    })
                    resultado_unidade = result.fetchone()
                    result.close()
                    
                    if resultado_unidade:
                        unidade_id = resultado_unidade.unidade_id
                        print(f"  Unidade ID encontrada (sem INEP): {unidade_id}")
        
        # Filtra por unidade_id se encontrado
        if unidade_id is not None:
            modulacoes_filtradas = [m for m in modulacoes if m.unidade_id == unidade_id]
            
            if modulacoes_filtradas:
                print(f"  Filtradas {len(modulacoes_filtradas)} modulação(ões) por unidade_id '{unidade_id}'")
                
                # Se ficou apenas 1, retorna
                if len(modulacoes_filtradas) == 1:
                    modulacao_id = modulacoes_filtradas[0].modulacao_id
                    print(f"  ✓ Modulação encontrada após filtro por unidade_id: {modulacao_id}")
                    return modulacao_id
                
                # Atualiza lista
                modulacoes = modulacoes_filtradas
            else:
                print(f"  AVISO: Nenhuma modulação com unidade_id '{unidade_id}'")
        
        # ========================================
        # ETAPA 5: DECISÃO FINAL
        # ========================================
        
        if len(modulacoes) == 1:
            modulacao_id = modulacoes[0].modulacao_id
            print(f"  ✓ Modulação encontrada após todos os filtros: {modulacao_id}")
            return modulacao_id
        
        # Ainda múltiplas - retorna a primeira com aviso
        print(f"  AVISO: Ainda {len(modulacoes)} modulações após todos os filtros")
        print(f"  Modulações disponíveis:")
        for m in modulacoes:
            print(f"    - modulacao_id: {m.modulacao_id}, funcao_id: {m.funcao_id}, unidade_id: {m.unidade_id}")
        
        # Retorna a primeira
        modulacao_id = modulacoes[0].modulacao_id
        print(f"  ⚠ Retornando primeira modulação: {modulacao_id}")
        return modulacao_id
        
    except Exception as e:
        print(f"  ERRO na busca de modulacao_id: {e}")
        import traceback
        print(f"  Traceback: {traceback.format_exc()}")
        return None


# =================================================================================================================================================================
# Funções Auxiliares para Tratamento de Dados
# =================================================================================================================================================================

def tratar_valor(valor, tipo='str', padrao=None):
    """
    Trata valores do pandas para evitar NaN e tipos incompatíveis.
    
    Args:
        valor: Valor a ser tratado
        tipo: Tipo desejado ('str', 'int', 'float')
        padrao: Valor padrão se for NaN ou inválido
        
    Returns:
        Valor tratado no tipo correto
    """
    # Verifica se é NaN ou None
    if pd.isna(valor) or valor is None:
        return padrao
    
    # Converte conforme o tipo
    try:
        if tipo == 'str':
            resultado = str(valor).strip()
            return resultado if resultado else (padrao if padrao is not None else '')
            
        elif tipo == 'int':
            # Converte para float primeiro para lidar com decimais, depois para int
            if isinstance(valor, str):
                valor = valor.strip()
                if not valor:
                    return padrao if padrao is not None else 0
            return int(float(valor))
            
        elif tipo == 'float':
            if isinstance(valor, str):
                valor = valor.strip()
                if not valor:
                    return padrao if padrao is not None else 0.0
            return float(valor)
            
        else:
            return valor
            
    except (ValueError, TypeError) as e:
        print(f"    AVISO: Erro ao converter valor '{valor}' para {tipo}: {e}")
        return padrao


def tratar_data(valor):
    """
    Trata valores de data do pandas.
    
    Args:
        valor: Valor de data do pandas
        
    Returns:
        datetime ou None
    """
    if pd.isna(valor) or valor is None:
        return None
    
    try:
        # Se já é datetime ou date, retorna
        if isinstance(valor, datetime):
            return valor
        elif isinstance(valor, date):
            return datetime.combine(valor, datetime.min.time())
        
        # Se é string, tenta converter
        elif isinstance(valor, str):
            valor = valor.strip()
            if not valor:
                return None
            
            # Tenta vários formatos comuns
            formatos = [
                '%Y-%m-%d',
                '%d/%m/%Y',
                '%Y/%m/%d',
                '%d-%m-%Y',
                '%Y-%m-%d %H:%M:%S',
                '%d/%m/%Y %H:%M:%S'
            ]
            
            for formato in formatos:
                try:
                    return datetime.strptime(valor, formato)
                except ValueError:
                    continue
            
            # Se nenhum formato funcionou, tenta pandas
            return pd.to_datetime(valor).to_pydatetime()
        
        # Para outros tipos (timestamp do pandas, etc)
        else:
            return pd.to_datetime(valor).to_pydatetime()
            
    except Exception as e:
        print(f"    AVISO: Erro ao converter data '{valor}': {e}")
        return None

# =================================================================================================================================================================
# Função para Processar e Inserir Dados
# =================================================================================================================================================================

def processar_e_inserir_dados(df, mes, ano):
    """
    Processa os dados do DataFrame e insere na tabela.
    
    Args:
        df (pd.DataFrame): DataFrame com os dados do Excel
        mes (int): Mês de referência
        ano (int): Ano de referência
        
    Returns:
        dict: Estatísticas do processamento
    """
    if df is None or df.empty:
        print("DataFrame vazio ou inválido!")
        return {}
    
    print(f"\n=== PROCESSANDO E INSERINDO DADOS ===")
    print(f"Total de registros para processar: {len(df)}")
    
    # Gera referência
    # referencia = f"{mes:02d}{ano}"
    referencia_id = buscar_referencia_id(mes, ano)
    
    try:
        # Contadores
        registros_processados = 0
        registros_inseridos = 0
        registros_com_erro = 0
        registros_sem_modulacao = 0
        
        # Query de inserção
        query_insert = text("""
            INSERT INTO SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_BASE (
                modulacao_id,
                rubrica,
                data_inicio,
                dias,
                afastamento,
                alunos,
                tipologia,
                frequencia,
                variavel_frequencia,
                media_nota,
                valor,
                tipo_ue,
                tipo_fc,
                parte,
                referencia_id,
                atualizado_em,
                criado_em
            ) VALUES (
                :modulacao_id,
                :rubrica,
                :data_inicio,
                :dias,
                :afastamento,
                :alunos,
                :tipologia,
                :frequencia,
                :variavel_frequencia,
                :media_nota,
                :valor,
                :tipo_ue,
                :tipo_fc,
                :parte,
                :referencia_id,
                :atualizado_em,
                :criado_em
            )
        """)
        
        # Processa cada linha do DataFrame
        for index, row in df.iterrows():
            registros_processados += 1
            
            if registros_processados % 100 == 0:
                print(f"  Processando registro {registros_processados}/{len(df)}")
            
            try:
                # Extrai dados necessários para buscar modulacao_id
                vinculo = row.get('VÍNCULO', '')
                coord_regional = row.get('COORD REGIONAL', '')
                # lotacao = row.get('LOTACAO', '')
                inep = row.get('INEP', '')
                funcao = row.get('FUNCAO', '')
                cpf_servidor = row.get('CPF SERVIDOR', '')

                
                print(f"\n--- Registro {registros_processados} ---")
                print(f"Vínculo: {vinculo}")
                print(f"Coord Regional: {coord_regional}")
                # print(f"Lotação: {lotacao}")
                print(f"INEP: {inep}")
                print(f"Função: {funcao}")
                print(f"Função: {cpf_servidor}")
                
                # Busca modulacao_id
                modulacao_id = buscar_modulacao_id(vinculo, coord_regional, inep, funcao, cpf_servidor)
                
                if not modulacao_id:
                    print(f"  PULANDO: Modulação não encontrada para registro {registros_processados}")
                    registros_sem_modulacao += 1
                    continue
                
                # Prepara dados para inserção
                # Prepara dados para inserção
                dados_insert = {
                    'modulacao_id': modulacao_id,
                    'rubrica': tratar_valor(row.get('RUBRICA', 0), tipo='int', padrao=0),
                    'data_inicio': tratar_data(row.get('DATA INÍCIO', '')),
                    'dias': tratar_valor(row.get('Dias', 0), tipo='int', padrao=0),
                    'afastamento': tratar_valor(row.get('Afastamento', 0), tipo='int', padrao=0),
                    'alunos': tratar_valor(row.get('Alunos', 0), tipo='int', padrao=0),
                    'tipologia': tratar_valor(row.get('Tipologia', 0), tipo='int', padrao=0),
                    'frequencia': tratar_valor(row.get('Frequencia', 0), tipo='float', padrao=0.0),
                    'variavel_frequencia': tratar_valor(row.get('Variavel_Frequencia', 0), tipo='int', padrao=0),
                    'media_nota': tratar_valor(row.get('Media Nota', 0), tipo='float', padrao=0.0),
                    'valor': tratar_valor(row.get('Valor', 0), tipo='float', padrao=0.0),
                    'tipo_ue': tratar_valor(row.get('TipoUE', ''), tipo='str', padrao=''),
                    'tipo_fc': tratar_valor(row.get('TipoFC', ''), tipo='str', padrao=''),
                    'parte': tratar_valor(row.get('Parte', ''), tipo='str', padrao=''),
                    'referencia_id': referencia_id,
                    'atualizado_em': datetime.now(),
                    'criado_em': datetime.now()
                }
                # Debug do primeiro registro
                if registros_processados == 1:
                    print(f"  DEBUG - Primeiro registro:")
                    for key, value in dados_insert.items():
                        print(f"    {key}: {value}")
                
                # Executa inserção
                db.session.execute(query_insert, dados_insert)
                registros_inseridos += 1
                
                # Commit a cada 100 registros
                if registros_processados % 100 == 0:
                    db.session.commit()
                
            except Exception as e:
                print(f"  ERRO no registro {registros_processados}: {e}")
                registros_com_erro += 1
                continue
        
        # Commit final
        db.session.commit()
        
        # Estatísticas
        estatisticas = {
            'total_processados': registros_processados,
            'registros_inseridos': registros_inseridos,
            'registros_com_erro': registros_com_erro,
            'registros_sem_modulacao': registros_sem_modulacao,
            'referencia_id': referencia_id
        }
        
        print(f"\n=== RELATÓRIO FINAL ===")
        print(f"Total processados: {estatisticas['total_processados']}")
        print(f"Registros inseridos: {estatisticas['registros_inseridos']}")
        print(f"Registros com erro: {estatisticas['registros_com_erro']}")
        print(f"Registros sem modulação: {estatisticas['registros_sem_modulacao']}")
        print(f"Referência: {estatisticas['referencia_id']}")
        
        if estatisticas['total_processados'] > 0:
            percentual_sucesso = (estatisticas['registros_inseridos'] / estatisticas['total_processados']) * 100
            print(f"Percentual de sucesso: {percentual_sucesso:.1f}%")
        
        return estatisticas
        
    except Exception as e:
        print(f"Erro geral no processamento: {e}")
        db.session.rollback()
        return {}

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def importar_base_calculos():
    """
    Função principal para importar dados da base de cálculos.
    
    Args:
        mes (int): Mês (1-12)
        ano (int): Ano
        
    Returns:
        bool: True se sucesso, False se erro
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        try:
            # 1. Gera caminho do arquivo
            data_atual = datetime.now()
            mes_atual = data_atual.month

            ano_atual = data_atual.year
            caminho_arquivo = gerar_caminho_arquivo(mes_atual, ano_atual)

            # 2. Busca referencia_id
            buscar_referencia_id
            
            # 3. Carrega arquivo Excel
            df = carregar_arquivo_excel(caminho_arquivo)
            if df is None:
                return False
            
            # 4. Processa e insere dados
            estatisticas = processar_e_inserir_dados(df, mes_atual, ano_atual)
            
            if estatisticas and estatisticas.get('registros_inseridos', 0) > 0:
                print("\n=== IMPORTAÇÃO CONCLUÍDA COM SUCESSO ===")
                return True
            else:
                print("\n=== IMPORTAÇÃO CONCLUÍDA COM ERROS ===")
                return False
                
        except Exception as e:
            print(f"Erro na importação: {e}")
            return False

# =================================================================================================================================================================
# Função para Buscar Referencia ID
# =================================================================================================================================================================

def buscar_referencia_id(mes, ano):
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
        
        result = db.session.execute(query, {'mes': mes, 'ano': ano})
        resultado = result.fetchone()
        result.close()
        
        if resultado:
            referencia_id = resultado.id
            print(f"Referência ID encontrada: {referencia_id} (Mês: {mes:02d}, Ano: {ano})")
            return referencia_id
        else:
            print(f"ERRO: Referência não encontrada para Mês: {mes:02d}, Ano: {ano}")
            print(f"DICA: Verifique se existe um registro na tabela SGDP_REFERENCIAS com mes={mes} e ano={ano}")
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
    
    # Ou para executar diretamente
    importar_base_calculos()