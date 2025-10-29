# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar os detalhes das ocorrências de frequência que não aparecem durante na tabela de ocorrências sem a consulta individual após a filtragem pelo script filtrar_ocorrencias_lancadas.py."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time
import sys
import os
import threading
from multiprocessing import Process, Queue
from queue import Empty
import logging
from datetime import datetime, timedelta, date
from calendar import monthrange

# Imports de terceiros
from sqlalchemy import text
from flask import has_app_context
import unicodedata
from selenium.common.exceptions import TimeoutException

# Imports locais
try:
    from app.config.db import db
    # from app.models.sistema_de_frequencia.Devolucao import Devolucao
    from app.models.base.Ocorrencia import Ocorrencia
    from app.utils.selenium_utils import iniciar_chrome
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.rhnet_utils import acessar_rhnet, buscar_ocorrencias_por_valor
    from app.utils.multiprocessing_utils import split_ordered_data
    from app.utils.selenium_utils import *
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais
    from app.config.config import create_context
    from app.config.db import db
    # from app.models.sistema_de_frequencia.Devolucao import Devolucao
    from app.models.base.Ocorrencia import Ocorrencia
    from app.utils.selenium_utils import iniciar_chrome
    from app.utils.expresso_utils import realizar_login_portal_antigo
    from app.utils.rhnet_utils import acessar_rhnet
    from app.utils.multiprocessing_utils import split_ordered_data
    from app.utils.selenium_utils import *

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================

num_processos = 5

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def buscar_registros_db(mes_referencia=None):
    """
    Traz os registros do banco.
    """

    global num_processos

    def _buscar_registros_db():

        # Busca a data de fechamento da folha
        hoje = datetime.now()
        ultima = datetime.now() - timedelta(days=30)

        # Define o mês de referência
        if mes_referencia:
            referencia = mes_referencia
        else:
            referencia = datetime.now()

        # Calcula o primeiro e último dia do mês de referência
        primeiro_dia_mes = referencia.replace(day=1)
        if referencia.month == 12:
            ultimo_dia_mes = referencia.replace(year=referencia.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            ultimo_dia_mes = referencia.replace(month=referencia.month + 1, day=1) - timedelta(days=1)

        data_atual = datetime.now()
        mes_atual = data_atual.month
        ano_atual = data_atual.year

        primeiro_dia = date(ano_atual, mes_atual, 1)

        ultimo_dia_numero = monthrange(ano_atual, mes_atual)[1]
        ultimo_dia = date(ano_atual, mes_atual, ultimo_dia_numero)

        # WHERE v.data_fim IS NULL

                    # o.tipo_de_ocorrencia LIKE 'Função Comissionada %'
                    # OR o.tipo_de_ocorrencia LIKE 'Gratificação Educacional %'
                    # OR o.tipo_de_ocorrencia LIKE 'Gratificação do Centro %'
                    # OR o.tipo_de_ocorrencia LIKE 'Gratificação de Tutor %'
                    # OR o.tipo_de_ocorrencia LIKE 'Gratificação de Supervisor %'
                    # OR o.tipo_de_ocorrencia LIKE 'Gratificação de Inspetor %'
                    # OR o.tipo_de_ocorrencia LIKE 'Gratificação de Assessor %'
                    # OR o.tipo_de_ocorrencia LIKE 'Gratificação Administrativa %'
                    # OR o.tipo_de_ocorrencia LIKE 'Gratificação de Dedicação Plena e Integral - GDPI%'
        # Query para Efetivo e Ctr
        rows = db.session.execute(text(f"""
                SELECT DISTINCT
                    s.cpf,
                    v.vinculo,
                    o.identificador
                FROM SGDP_OCORRENCIAS o
                JOIN SGDP_VINCULOS v ON v.id = o.vinculo_id
                JOIN SGDP_SERVIDORES s ON s.id = v.servidor_id
                WHERE o.grupo_de_ocorrencia = 'Pagamentos e Deduções Especiais'
                AND (
                    v.data_fim > '{primeiro_dia}'
                    OR v.data_fim IS NULL
                    )
                AND data_de_inicio <= '{ultimo_dia}'
                AND (
                    o.tipo_de_ocorrencia LIKE 'Função Comissionada %'
                    OR o.tipo_de_ocorrencia LIKE 'Gratificação Educacional %'
                    OR o.tipo_de_ocorrencia LIKE 'Gratificação do Centro %'
                    OR o.tipo_de_ocorrencia LIKE 'Gratificação de Tutor %'
                    OR o.tipo_de_ocorrencia LIKE 'Gratificação de Supervisor %'
                    OR o.tipo_de_ocorrencia LIKE 'Gratificação de Inspetor %'
                    OR o.tipo_de_ocorrencia LIKE 'Gratificação de Assessor %'
                    OR o.tipo_de_ocorrencia LIKE 'Gratificação Administrativa %'
                    OR o.tipo_de_ocorrencia LIKE 'Gratificação de Dedicação Plena e Integral - GDPI%'
                    OR o.tipo_de_ocorrencia LIKE 'Gratificação do Sistema Estruturador das Redes de Gestão%'
                    )
                AND o.data_de_inicio IS NOT NULL
                AND (
                    o.data_de_termino IS NULL 
                    OR (
                        o.data_de_termino > '{primeiro_dia}'
                    )
                )
                AND o.data_de_invalidacao IS NULL
                AND o.detalhes IS NULL or o.detalhes = ''
                Order By s.cpf, v.vinculo, o.identificador
                """)).all()
        
        # o.data_de_termino >= '{primeiro_dia_mes.strftime('%Y-%m-%d')}' 
        # AND o.data_de_termino <= '{ultimo_dia_mes.strftime('%Y-%m-%d')}'

        # Agrupa identificadores por vínculo
        grouped_data = {}
        for row in rows:
            if row.vinculo not in grouped_data:
                grouped_data[row.vinculo] = {
                    "cpf": row.cpf,
                    "vinculo": row.vinculo,
                    "identificadores": [],
                }
            grouped_data[row.vinculo]["identificadores"].append(row.identificador)

        # Transforma em uma estrutura de dados que pode ser enviada entre processos
        list = []
        for vinculo in grouped_data:
            list.append({"vinculo": grouped_data[vinculo]['vinculo'], "cpf": grouped_data[vinculo]['cpf'], "identificadores": grouped_data[vinculo]['identificadores']})

        # Retorna a lista de dados dividida
        return split_ordered_data(list, num_processos)

    # Verifica se a aplicação está rodando com contexto ou se está sendo executada diretamente
    if not has_app_context():

        app = create_context()
        with app.app_context():
            return _buscar_registros_db()

    else:
        return _buscar_registros_db()

def iniciar_driver():
    """
    Continua tentando fazer login indefinidamente.
    """

    login_sucesso = False
    while not login_sucesso:

        try: 

            driver = iniciar_chrome()
            realizar_login_portal_antigo(driver, goias_prev=True)
            acessar_rhnet(driver, portal="Portal Goiás")
            login_sucesso = True

        except Exception as e:
            
            logging.error(f"Erro ao acessar o sistema: {e}")
            continue

    return driver


def finalizar_driver():
    """
    Fecha as janelas abertas e limpar o driver.
    """

    try:
        driver.quit()
    except:
        pass
    finally:
        driver = None

    return driver


def consultar_ocorrencias(driver: webdriver, row: dict, exception: bool = True) -> list[dict]:
    """
    Consulta as ocorrências de frequência no RHNet.
    """

    # Muda para o frame desejado
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))

    # Acessa a tela de consulta de ocorrências
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))

    # Envia o CPF
    send_keys(driver, (By.NAME, "CPF"), row['cpf'])

    # Clica no botão de consultar
    click(driver, (By.NAME, 'Consultar'))

        # Tenta selecionar o vínculo
    try:

        # Verifica se o select existe e está visível
        select_element = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.NAME, "codVinculo")))
        
        # Verifica se o select está habilitado. Pode estar desabilitado se o servidor possuir um único vínculo mostrado no RHNet
        if select_element.is_enabled():
            
            # Tenta selecionar o vínculo
            script = f"""
                try {{
                    var select = arguments[0];
                    var option = select.querySelector('option[value="{row['vinculo']}"]');
                    
                    if (option) {{
                        select.value = "{row['vinculo']}";
                        // Dispara todos os eventos relevantes
                        var events = ['change', 'input', 'click'];
                        events.forEach(function(eventType) {{
                            var event = new Event(eventType, {{ bubbles: true }});
                            select.dispatchEvent(event);
                        }});
                        return true;
                    }}
                    return false;
                }} catch (e) {{
                    return false;
                }}
            """
            success = driver.execute_script(script, select_element)
            
            # Verifica o resultado retornado pelo JS
            if not success:

                # Verifica se a flag exception está ativa
                if exception:
                    raise Exception(f"Vínculo {row['vinculo']} não encontrado entre as opções do servidor {row['cpf']}.")
                
                return []
            
        # Verifica o resultado real
        selected_value = driver.execute_script("return arguments[0].value;", select_element)
        if selected_value != str(row['vinculo']):

            if alert_is_present(driver):
                alert = driver.switch_to.alert
                alert.accept()

                if exception:
                    raise Exception(f"Não foi possível selecionar o vínculo {row['vinculo']} desejado para o servidor {row['cpf']}.")
                
                return []

            # Verifica se a flag exception está ativa
            if exception:
                raise Exception(f"Não foi possível selecionar o vínculo {row['vinculo']} desejado para o servidor {row['cpf']}.")
            
            return []

    except Exception as e:

        # Verifica se a flag exception está ativa
        if exception:
            raise Exception(f"Erro ao selecionar vínculo {row['vinculo']} do servidor {row['cpf']}. Traceback: {str(e)}")
    
        return []
    
    # Consulta o vínculo selecionado
    click(driver, (By.NAME, "Consultar"))
    
    # Consulta as ocorrências - SEGUINDO O PADRÃO QUE FUNCIONA
    detalhes_ocorrencia = {}
    for identificador in row['identificadores']:

        try:
            # Abre a ocorrência
            click(driver, (By.XPATH, f'//td[contains(text(), "{identificador}")]/preceding-sibling::td/input'))
            driver.find_elements(By.NAME, 'Consultar')[1].click()
            switch_to_window(driver, -1)

            # Teste para aceitar o modal que aparece para os Desativados \/
            try:
                # Aguarda um pouco para o modal aparecer (se existir)
                WebDriverWait(driver, 2).until(EC.alert_is_present())
                alert = driver.switch_to.alert
                print(f"  Modal detectado para {identificador}: {alert.text}")
                alert.accept()
                print(f"  Modal aceito para {identificador}")
            except TimeoutException:
                # Não há modal - continua normalmente
                print(f"  Nenhum modal detectado para {identificador}")
            except Exception as modal_error:
                print(f"  Erro ao tratar modal para {identificador}: {str(modal_error)}")

            # Fim teste Desativado /\

            # INICIALIZA APENAS UMA VEZ
            dados_coletados = {}
            tipos_dados_encontrados = []

            # Função auxiliar para buscar valores de forma segura
            def get_element_value_safe(name):
                try:
                    element = driver.find_element(By.NAME, name)
                    value = element.get_attribute('value') or element.text or ""
                    return value.strip()
                except:
                    return ""

            # PRIMEIRA COLETA: Função Comissionada
            try:
                WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.NAME, "txtCodigoTipoOcorrenciaPagtoEspecial"))
                )
                
                # ADICIONA aos dados coletados (não substitui)
                dados_fc = {
                    'cod_tipo_ocorrencia': get_element_value_safe("txtCodigoTipoOcorrenciaPagtoEspecial"),
                    'nome_tipo_ocorrencia': get_element_value_safe("txtDescricaoTipoOcorrenciaPagtoEspecial"),
                    'cod_fc': get_element_value_safe("codigoFuncaoComissionada"),
                    'nome_fc': get_element_value_safe("descricaoFuncaoComissionada"),
                    'nivel_fc': get_element_value_safe("nivelFuncaoComissionada"),
                    'historico_fc': get_element_value_safe("historico")
                }
                
                # Filtra apenas valores não vazios e ADICIONA aos dados coletados
                dados_fc_filtrados = {k: v for k, v in dados_fc.items() if v and v.strip()}
                if dados_fc_filtrados:
                    dados_coletados.update(dados_fc_filtrados)  # ADICIONA em vez de substituir
                    tipos_dados_encontrados.append("Função Comissionada")
                    print(f"  Dados de FC coletados para {identificador}: {dados_fc_filtrados}")
                
            except Exception as e:
                print(f"Não foi possível coletar dados de FC para {identificador}: {str(e)}")

            # SEGUNDA COLETA: Rubrica (ADICIONA aos dados existentes)
            try:
                WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.NAME, "txtCodgRubrica"))
                )

                # ADICIONA aos dados coletados (não substitui)
                dados_rubrica = {
                    'cod_rubrica': get_element_value_safe("txtCodgRubrica"),
                    'nome_rubrica': get_element_value_safe("txtDescricaoRubrica"),
                    'valor_rubrica': get_element_value_safe("txtValorRubrica"),
                    'tipo_rubrica': get_element_value_safe("txtTipoRubrica"),
                    'observacao_rubrica': get_element_value_safe("txtObservacaoRubrica")
                }
                
                # Filtra apenas valores não vazios e ADICIONA aos dados coletados
                dados_rubrica_filtrados = {k: v for k, v in dados_rubrica.items() if v and v.strip()}
                if dados_rubrica_filtrados:
                    dados_coletados.update(dados_rubrica_filtrados)  # ADICIONA em vez de substituir
                    tipos_dados_encontrados.append("Rubrica")
                    print(f"  Dados de Rubrica coletados para {identificador}: {dados_rubrica_filtrados}")
                
            except Exception as e2:
                print(f"Não foi possível coletar dados de Rubrica para {identificador}: {str(e2)}")

            # TERCEIRA COLETA: Dados Genéricos (apenas se não encontrou nada ainda)
            if not dados_coletados:
                try:
                    campos_genericos = [
                        "historico", "txtHistorico", "observacao", "txtObservacao",
                        "txtCodigo", "txtDescricao", "txtValor", "txtTipo"
                    ]

                    dados_genericos = {}
                    for campo in campos_genericos:
                        valor = get_element_value_safe(campo)
                        if valor:
                            dados_genericos[campo] = valor

                    if dados_genericos:
                        dados_coletados.update(dados_genericos)  # ADICIONA em vez de substituir
                        tipos_dados_encontrados.append("Dados Genéricos")
                        print(f"  Dados genéricos coletados para {identificador}: {dados_genericos}")
                    
                except Exception as e3:
                    print(f"Erro ao coletar dados genéricos para {identificador}: {str(e3)}")

            # MONTA O RESULTADO FINAL
            if dados_coletados:
                # Cria o tipo de dados baseado no que foi encontrado
                if tipos_dados_encontrados:
                    tipo_dados_final = " + ".join(tipos_dados_encontrados)
                else:
                    tipo_dados_final = "Dados Coletados"
                
                # Monta a string final com TODOS os dados coletados
                detalhes_texto = f" | ".join([f"{k}: {v}" for k, v in dados_coletados.items()])

                detalhes_ocorrencia[identificador] = {
                    'tipos_dados': tipos_dados_encontrados,
                    'dados_coletados': dados_coletados,
                    'detalhes_texto': detalhes_texto
                }
                
                print(f"  Sucesso para {identificador}: {detalhes_texto}")
                
            else:
                # Nenhum dado foi coletado
                print(f"  Nenhum dado encontrado para {identificador}")

        except Exception as e:
            print(f"Erro geral ao processar identificador {identificador}: {str(e)}")
            detalhes_ocorrencia[identificador] = {
                'tipos_dados': ['Erro Geral'],
                'erro': str(e),
                'detalhes_texto': f"Erro no processamento: {str(e)}"
            }

        # Volta para o RHNet
        try:
            click(driver, (By.NAME, 'ok'))  # Corrigido: 'OK' em maiúsculo
            switch_to_window(driver, 0)
            switch_to_frame(driver, (By.NAME, "principal"))
        except Exception as e:
            print(f"Erro ao voltar para janela principal: {str(e)}")
            # Força volta para janela principal
            try:
                driver.switch_to.window(driver.window_handles[0])
                switch_to_frame(driver, (By.NAME, "principal"))
            except:
                pass

        # IMPORTANTE: Return DENTRO do loop, igual ao código que funciona
        return detalhes_ocorrencia

    # Retorna os detalhes da ocorrência (caso não entre no loop)
    return detalhes_ocorrencia

def buscar_afastamentos(rows: list, result_queue) -> None:
    """
    Função para buscar ocorrências no sistema do RHNet com validação robusta.
    """

    # Inicia a variável do driver
    driver = None

    # Percorre a lista de servidores
    for row in rows:

        tentativas = 0
        while True:
                
            try:

                # Inicia o driver do Chrome e realiza o login no sistema
                if not driver:
                    driver = iniciar_driver()

                # Busca os afastamentos do servidor e envia para o banco de dados
                detalhes_ocorrencias = consultar_ocorrencias(driver, row, exception=False)
                
                # VALIDAÇÃO ANTES DE ENVIAR
                if detalhes_ocorrencias and isinstance(detalhes_ocorrencias, dict):
                    # Valida cada item do dicionário
                    detalhes_validados = {}
                    for identificador, dados in detalhes_ocorrencias.items():
                        try:
                            # Garante que os dados são serializáveis
                            if isinstance(dados, dict):
                                # Remove valores None ou vazios problemáticos
                                dados_limpos = {}
                                for k, v in dados.items():
                                    if v is not None and str(v).strip():
                                        dados_limpos[k] = str(v).strip()
                                
                                # Se tem dados válidos, adiciona
                                if dados_limpos:
                                    detalhes_validados[identificador] = dados_limpos
                                else:
                                    detalhes_validados[identificador] = {
                                        'detalhes_texto': f'Dados coletados para {identificador} (sem detalhes específicos)'
                                    }
                            else:
                                # Se não é dict, converte para formato padrão
                                detalhes_validados[identificador] = {
                                    'detalhes_texto': str(dados) if dados else f'Dados coletados para {identificador}'
                                }
                        except Exception as e:
                            print(f"Erro ao validar dados para {identificador}: {e}")
                            detalhes_validados[identificador] = {
                                'detalhes_texto': f'Erro na validação dos dados: {str(e)}'
                            }
                    
                    result_queue.put({"detalhes_ocorrencias": detalhes_validados})
                else:
                    # Se não conseguiu coletar dados, envia erro
                    result_queue.put({"row": row})
                
                break

            except Exception as e:

                # Limita a quantidade de tentativas
                tentativas += 1
                if tentativas >= 5:
                    print(f"Falha após 5 tentativas para {row.get('cpf', 'CPF não identificado')}: {e}")
                    result_queue.put({"row": row})
                    break

                # Reinicia o driver para uma nova tentativa
                try:
                    acessar_rhnet(driver)
                except:
                    driver = finalizar_driver()

# def buscar_afastamentos(rows: list, result_queue) -> None:
#     """
#     Função para buscar ocorrências no sistema do RHNet
#     """

#     # Inicia a variável do driver
#     driver = None

#     # Percorre a lista de servidores
#     for row in rows:

#         tentativas = 0
#         while True:
                
#             try:

#                 # Inicia o driver do Chrome e realiza o login no sistema
#                 if not driver:
#                     driver = iniciar_driver()

#                 # Busca os afastamentos do servidor e envia para o banco de dados
#                 detalhes_ocorrencias = consultar_ocorrencias(driver, row, exception=False)
#                 result_queue.put({"detalhes_ocorrencias": detalhes_ocorrencias})
#                 break

#             except Exception as e:

#                 # Limita a quantidade de tentativas
#                 tentativas += 1
#                 if tentativas >= 5:
#                     result_queue.put({"row": row})
#                     break

#                 # Reinicia o driver para uma nova tentativa
#                 try:
#                     acessar_rhnet(driver)
#                 except:
#                     driver = finalizar_driver()

def atualizar_db(result):
    """
    Atualiza os registros no banco de dados com validação robusta.
    """

    try:
        # Verifica se houve erro na consulta ao passar apenas row
        if result.get('row'):
            print(f"Erro na consulta - atualizando observação para {len(result['row']['identificadores'])} identificadores")
            for identificador in result['row']['identificadores']:
                try:
                    ocorrencia = Ocorrencia.query.filter(Ocorrencia.identificador == identificador).first()
                    if ocorrencia:
                        ocorrencia.observacao = "Erro durante a consulta da ocorrência."
                        db.session.commit()
                        print(f"✓ Marcado erro para identificador: {identificador}")
                    else:
                        print(f"✗ Ocorrência não encontrada para identificador: {identificador}")
                except Exception as e:
                    print(f"✗ Erro ao atualizar observação para {identificador}: {str(e)}")
                    db.session.rollback()
            return

        # Atualiza os dados do banco de dados com os detalhes das ocorrências
        if result.get('detalhes_ocorrencias'):
            print(f"Atualizando detalhes para {len(result['detalhes_ocorrencias'])} identificadores")
            
            for identificador, dados in result['detalhes_ocorrencias'].items():
                try:
                    ocorrencia = Ocorrencia.query.filter(Ocorrencia.identificador == identificador).first()
                    
                    if not ocorrencia:
                        print(f"✗ Ocorrência não encontrada para identificador: {identificador}")
                        continue
                    
                    # VALIDAÇÃO ROBUSTA DOS DADOS
                    detalhes_texto = ""
                    
                    # Verifica se dados é um dicionário válido
                    if isinstance(dados, dict):
                        detalhes_texto = dados.get('detalhes_texto', '')
                    elif isinstance(dados, str):
                        detalhes_texto = dados
                    else:
                        # Se não é dict nem string, converte para string
                        detalhes_texto = str(dados) if dados is not None else ""
                    
                    # Valida se detalhes_texto é uma string válida
                    if not isinstance(detalhes_texto, str):
                        detalhes_texto = str(detalhes_texto) if detalhes_texto is not None else ""
                    
                    # Remove caracteres nulos e de controle que podem causar problemas
                    detalhes_texto = detalhes_texto.replace('\x00', '').replace('\r', ' ').replace('\n', ' ')
                    
                    # Se ainda está vazio, cria uma mensagem padrão
                    if not detalhes_texto or detalhes_texto.strip() == "":
                        detalhes_texto = f"Dados coletados para identificador {identificador}"
                        if isinstance(dados, dict) and dados:
                            # Tenta montar uma string dos dados disponíveis
                            dados_limpos = {k: v for k, v in dados.items() if v and str(v).strip()}
                            if dados_limpos:
                                detalhes_texto = " | ".join([f"{k}: {v}" for k, v in dados_limpos.items()])
                    
                    # Limita o tamanho para evitar problemas de banco
                    max_length = 1000  # Ajuste conforme o tamanho da sua coluna
                    if len(detalhes_texto) > max_length:
                        detalhes_texto = detalhes_texto[:max_length-3] + "..."
                    
                    # Salva no banco
                    ocorrencia.detalhes = detalhes_texto
                    
                    # Limpa observação se havia erro anterior
                    if ocorrencia.observacao and "Erro durante a consulta" in str(ocorrencia.observacao):
                        ocorrencia.observacao = None
                    
                    db.session.commit()
                    print(f"✓ Atualizada ocorrência {identificador}: {detalhes_texto[:100]}...")
                    
                except Exception as e:
                    print(f"✗ Erro ao atualizar detalhes para {identificador}: {str(e)}")
                    print(f"   Dados recebidos: {type(dados)} - {dados}")
                    
                    # Tenta salvar pelo menos uma mensagem de erro
                    try:
                        ocorrencia = Ocorrencia.query.filter(Ocorrencia.identificador == identificador).first()
                        if ocorrencia:
                            ocorrencia.observacao = f"Erro ao processar dados: {str(e)[:200]}"
                            db.session.commit()
                    except:
                        pass
                    
                    db.session.rollback()
                    continue
        else:
            print("Nenhum detalhe de ocorrência encontrado no resultado")
            
    except Exception as e:
        print(f"Erro geral na função atualizar_db: {str(e)}")
        print(f"Tipo do resultado: {type(result)}")
        print(f"Conteúdo do resultado: {result}")
        db.session.rollback()

# def atualizar_db(result):
#     """
#     Atualiza os registros no banco de dados.
#     """

#     try:
#         # Verifica se houve erro na consulta ao passar apenas row
#         if result.get('row'):
#             print(f"Erro na consulta - atualizando observação para {len(result['row']['identificadores'])} identificadores")
#             for identificador in result['row']['identificadores']:
#                 try:
#                     ocorrencia = Ocorrencia.query.filter(Ocorrencia.identificador == identificador).first()
#                     if ocorrencia:
#                         ocorrencia.observacao = "Erro durante a consulta da ocorrência."
#                         db.session.commit()
#                         print(f"Marcado erro para identificador: {identificador}")
#                     else:
#                         print(f"Ocorrência não encontrada para identificador: {identificador}")
#                 except Exception as e:
#                     print(f"Erro ao atualizar observação para {identificador}: {str(e)}")
#                     db.session.rollback()
#             return

#         # Atualiza os dados do banco de dados com os detalhes das ocorrências
#         if result.get('detalhes_ocorrencias'):
#             print(f"Atualizando detalhes para {len(result['detalhes_ocorrencias'])} identificadores")
            
#             for identificador, dados in result['detalhes_ocorrencias'].items():
#                 try:
#                     ocorrencia = Ocorrencia.query.filter(Ocorrencia.identificador == identificador).first()
                    
#                     if ocorrencia:
#                         # Garante que temos uma string válida para salvar
#                         detalhes_texto = dados.get('detalhes_texto', '')
                        
#                         if not detalhes_texto or not isinstance(detalhes_texto, str):
#                             detalhes_texto = f"Dados coletados: {str(dados)}"
                        
#                         # Limita o tamanho se necessário (ajuste conforme o tamanho da coluna)
#                         if len(detalhes_texto) > 1000:  # Ajuste conforme necessário
#                             detalhes_texto = detalhes_texto[:997] + "..."
                        
#                         # Salva no banco
#                         ocorrencia.detalhes = detalhes_texto
                        
#                         # Limpa observação se havia erro anterior
#                         if ocorrencia.observacao and "Erro durante a consulta" in ocorrencia.observacao:
#                             ocorrencia.observacao = None
                        
#                         db.session.commit()
#                         print(f"Atualizada ocorrência {identificador}: {detalhes_texto[:100]}...")
                        
#                     else:
#                         print(f"Ocorrência não encontrada para identificador: {identificador}")
                        
#                 except Exception as e:
#                     print(f"Erro ao atualizar detalhes para {identificador}: {str(e)}")
#                     db.session.rollback()
#                     continue
#         else:
#             print("Nenhum detalhe de ocorrência encontrado no resultado")
            
#     except Exception as e:
#         print(f"Erro geral na função atualizar_db: {str(e)}")
#         db.session.rollback()

def result_writer(result_queue):

    # Cria o contexto do app para acessar o banco de dados
    from app.config.config import create_context
    app = create_context()
    with app.app_context():

        # Continua buscando dados indefinidamente
        while True:

            try:

                # Pega o último resultado da fila
                result = result_queue.get()
                
                # Finaliza a função após sinal de finalização
                if result == "DONE":
                    return

                # Atualiza os dados do banco
                atualizar_db(result)
                
            except Empty:

                # Continua tentando buscar resultados após exceção quando a aplicação busca uma lista vazia
                time.sleep(1)
                continue

def verificar_ocorrencias_de_afastamento():

    # Traz os registros do banco
    logging.info("Carregando ocorrências de afastamento lançadas.")
    chunks = buscar_registros_db()
    
    logging.info("Iniciando processo de atualização.")
    result_queue = Queue()
    writer_process = Process(target=result_writer, args=(result_queue,))
    writer_process.start()
    
    logging.info("Iniciando busca de ocorrências.")
    processes = []
    for chunk in chunks:
        p = Process(target=buscar_afastamentos, args=(chunk, result_queue))
        processes.append(p)
        p.start()

    for p in processes:
        p.join()
        
    # Envia sinal de finalização
    logging.info("Atualização de vínculos finalizada.")
    result_queue.put("DONE")
    writer_process.join()


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        verificar_ocorrencias_de_afastamento()