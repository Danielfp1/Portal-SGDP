# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import logging
import os
import time
from typing import List

# Imports de terceiros

from flask import session
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import StaleElementReferenceException, ElementClickInterceptedException, UnexpectedAlertPresentException
from app.utils.sei_API_utils import requisicao_incluir_declaracao
from app.config.requests import requests_session

# Imports locais
from app.utils.selenium_utils import select_option, wait_for_staleness_or_timeout, send_keys, click, click_on_invisible_element, switch_to_frame, find, iniciar_chrome, clear
from app.utils.expresso_utils import realizar_login as realizar_login_expresso
from app.utils.expresso_utils import realizar_login_portal_antigo
from app.utils.mdl_utils import realizar_login as realizar_login_mdl
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.file_utils import limpar_diretorio, juntar_pdfs, contar_arquivos
from app.models.base.Funcao import Funcao

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################


def consultar_vinculos_rhnet(cpf: str) -> list:
    """
    Consults the user's bonds on RHNet using the provided CPF.

    Args:
        cpf (str): The CPF to be used for the query.

    Returns:
        list: A list containing the user's bonds.
    """

    # Inicializa flag de inclusão para verificar por lançamentos de funções comissionadas.
    flag_multiplas_inclusoes = False

    # Inicia o driver
    driver = iniciar_chrome()
    # realizar_login_expresso(driver)
    realizar_login_portal_antigo(driver)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[text()="RHNet"]'))).click()

    # Consulta de vínculos
    switch_to_frame(driver, (By.NAME, 'principal'))
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))
    send_keys(driver, (By.NAME, 'CPF'), formatar_cpf(cpf))
    click(driver, (By.NAME, 'Consultar'))

    try:

        # Seleciona o vínculo para buscar os dados e as datas de início e fim na tabela de ocorrencias
        vinculos: List[dict] = []
        selectElement = find(driver, (By.NAME, 'codVinculo'))
        options = selectElement.find_elements(By.TAG_NAME, 'option')
        options = [option.text for option in options]

    except Exception:

        time.sleep(2) # Aguarda 2 segundos antes de retornar para o usuário não achar que houve erro
        return {"status": "error", "message": "Não foi possível buscar os vínculos desse servidor."}

    for i in range(len(options)):
        # Ignora o primeiro item
        if i == 0:
            continue

        # Ignora os cargos de acerto. Separa o codigo do vinculo para evitar buscar o numero 84 no numero do codigo.
        aux_acerto = options[i].split("[")[0]
        if '84' in aux_acerto or 'ACERTO' in aux_acerto:
            continue

        # Dicionário de vínculo
        vinculo = {}
        vinculo['cpf'] = formatar_cpf(cpf)
        vinculo['cargo'] = options[i]
        vinculo['vinculo'] = options[i].split("[")[1].replace("]", "")
        wait_for_staleness_or_timeout(driver, (By.NAME, 'nome'))
        vinculo['nome'] = driver.find_element(By.NAME, 'nome').get_attribute('value')

        # Consulta o vínculo, verificando se o vínculo já foi adicionado à lista de vínculos.
        if not any(vinculo['vinculo'] in v['vinculo'] for v in vinculos):
            Select(WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, 'codVinculo')))).select_by_index(i)
            WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'Consultar'))).click()
            
            wait_for_staleness_or_timeout(driver, (By.XPATH, '/html/body/form/center/div/div[2]/div/div[2]/table/tbody'))

            # Percorre tabela para buscar inclusao e exclusao
            tbody = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '/html/body/form/center/div/div[2]/div/div[2]/table/tbody')))
            trs = WebDriverWait(tbody, 10).until(EC.presence_of_all_elements_located((By.TAG_NAME, 'tr')))
            for i in range(len(trs)):

                # Pega todas as colunas da linha
                try:
                    tds = WebDriverWait(trs[i], 10).until(EC.presence_of_all_elements_located((By.TAG_NAME, 'td')))
                except StaleElementReferenceException:
                    tbody = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '/html/body/form/center/div/div[2]/div/div[2]/table/tbody')))
                    trs = WebDriverWait(tbody, 10).until(EC.presence_of_all_elements_located((By.TAG_NAME, 'tr')))
                    tds = WebDriverWait(trs[i], 10).until(EC.presence_of_all_elements_located((By.TAG_NAME, 'td')))

                # Verifica se a ocorrencia está invalidada
                if tds[8].text != "-" or tds[9].text != "":
                    continue

                # Pega a data de início e fim do vínculo. Tenta verificar pela inclusão de uma função comissionada no mesmo vínculo.
                if tds[4].text == "Inclusao" and "data_inicio" not in vinculo:
                    vinculo['data_inicio'] = tds[6].text

                elif tds[4].text == "Inclusao":
                    flag_multiplas_inclusoes = True

                elif tds[4].text == "Exclusao" and flag_multiplas_inclusoes:
                    flag_multiplas_inclusoes = False
                
                elif tds[4].text == "Exclusao":
                    vinculo['data_fim'] = tds[6].text

            # Adiciona o vínculo à lista de vínculos
            vinculos.append(vinculo)

    # Retorna a lista de vínculos
    return {"status": "success", "message": "Vínculos buscados com sucesso", "vinculos": vinculos}


def baixar_modulacoes(vinculos: list):
    """
    Baixa as modulações dos vínculos fornecidos.
    """

    # Inicializa o contador de modulações
    num_modulacoes = 0

    # Inicializa o diretório de downloads   
    download_dir = os.path.abspath(os.path.join("tmp", session["sistema_atual"]["nome"]))
    limpar_diretorio(download_dir)

    # Verifica se há vínculos
    if len(vinculos) == 0:
        return 0

    # Inicia o driver
    driver = iniciar_chrome(download_path=download_dir)
    realizar_login_mdl(driver)

    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'lblNomeSistema'))).click()
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))).click()

    # Preenche o CPF
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).clear()
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).send_keys(vinculos[0]['cpf'])
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//*[text()='Secretaria de Estado da Educação']"))).click()  # Remove o foco do campo de CPF para consultar

    # Inicializa o contador de modulações
    num_modulacoes = 0

    # Seleciona cada vinculo nos meses 3 e 8 de cada ano entre 2018 e 2023
    for vinculo in vinculos:

        # Verfica o período a ser pesquisado
        data_inicio = datetime.strptime(vinculo['data_inicio'], '%d/%m/%Y')
        data_fim = datetime.strptime(vinculo['data_fim'], '%d/%m/%Y') if vinculo.get('data_fim') else datetime.now()

        # Cria intervalos de 6 meses nos meses 3 e 8
        intervalos = []
        while data_inicio <= data_fim:
            intervalos.append((data_inicio, data_inicio + timedelta(days=180)))
            data_inicio += timedelta(days=180)

        for intervalo in intervalos:

            # Periodo utilizado nos calculos
            data = intervalo[0].strftime('%d/%m/%Y')
        
            # Incrementa o contador de modulações
            num_modulacoes += 1

            # Seleciona o vínculo
            select_option(driver, (By.ID, 'cphFuncionalidade_ddlVinculo'), option_value=vinculo['vinculo'])

            # Muda a data da modulação
            data_modulacao = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00')))
            data_modulacao.clear()
            data_modulacao.send_keys(data)
            
            # Clica no botão de consultar e exporta modulação
            click(driver, (By.ID, 'cphFuncionalidade_btnListar'))
            try:
                click(driver, (By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF'))
            
            # Tenta fechar modal de erro e pesquisar novamente
            except ElementClickInterceptedException:
                click(driver, (By.XPATH, '//*[@id="painelMensagem"]/div/div/input'))
                select_option(driver, (By.ID, 'cphFuncionalidade_ddlVinculo'), option_value=vinculo['vinculo'])
                data_modulacao = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00')))
                data_modulacao.clear()
                data_modulacao.send_keys(data)
                click(driver, (By.ID, 'cphFuncionalidade_btnListar'))
                click(driver, (By.NAME, 'ctl00$cphFuncionalidade$btnGerarPDF'))

    # Aguarda todos os PDFs serem baixados
    while contar_arquivos(download_dir) < num_modulacoes:
        time.sleep(1)

    # Junta os PDFs
    output_file = os.path.join(download_dir, vinculos[0]['cpf'] + ".pdf")
    juntar_pdfs(download_dir, output_file)

    # Retorna o nome do arquivo
    return output_file

def consultar_modulacoes(vinculos: list):
    """
    Coleta as modulações dos vínculos fornecidos da tabela web.
       VERSÃO COM DEBUG COMPLETO
    """
    try:
        print(f"   === DEBUG SERVICE CONSULTAR MODULAÇÕES ===")
        print(f"   Service chamado com {len(vinculos)} vínculos")
        print(f"   Vínculos recebidos: {vinculos}")
        
        #    VALIDAR DADOS DE ENTRADA
        if not vinculos or len(vinculos) == 0:
            print("   Nenhum vínculo fornecido")
            return []
        
        #    VERIFICAR ESTRUTURA DO PRIMEIRO VÍNCULO
        primeiro_vinculo = vinculos[0]
        print(f"   Primeiro vínculo: {primeiro_vinculo}")
        print(f"   Tipo: {type(primeiro_vinculo)}")
        print(f"   Campos: {list(primeiro_vinculo.keys()) if isinstance(primeiro_vinculo, dict) else 'N/A'}")
        
        #    VERIFICAR CPF
        cpf = primeiro_vinculo.get('cpf', '')
        if not cpf:
            print("   CPF não encontrado no vínculo")
            return []
        
        print(f"   CPF encontrado: {cpf}")
        
        # Lista para armazenar todas as modulações encontradas
        modulacoes_encontradas = []

        print(f"   Iniciando Chrome...")
        
        #    TENTAR INICIAR CHROME (pode falhar aqui)
        try:
            driver = iniciar_chrome()
            print(f"   Chrome iniciado com sucesso")
        except Exception as chrome_error:
            print(f"   Erro ao iniciar Chrome: {str(chrome_error)}")
            raise Exception(f"Erro ao iniciar Chrome: {str(chrome_error)}")
        
        try:
            print(f"   Fazendo login no MDL...")
            realizar_login_mdl(driver)
            print(f"   Login no MDL realizado")
        except Exception as login_error:
            print(f"   Erro no login MDL: {str(login_error)}")
            driver.quit()
            raise Exception(f"Erro no login MDL: {str(login_error)}")
        
        try:
            print(f"   Navegando para consulta de modulação...")
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, 'lblNomeSistema'))).click()
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))).click()
            print(f"   Navegação realizada")
        except Exception as nav_error:
            print(f"   Erro na navegação: {str(nav_error)}")
            driver.quit()
            raise Exception(f"Erro na navegação: {str(nav_error)}")

        try:
            print(f"   Preenchendo CPF: {cpf}")
            WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).clear()
            WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, 'cphFuncionalidade_txtServidor_TxtCodigo'))).send_keys(cpf)
            WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.XPATH, "//*[text()='Secretaria de Estado da Educação']"))).click()
            print(f"   CPF preenchido")
        except Exception as cpf_error:
            print(f"   Erro ao preencher CPF: {str(cpf_error)}")
            driver.quit()
            raise Exception(f"Erro ao preencher CPF: {str(cpf_error)}")

        try:
            print(f"   Processando {len(vinculos)} vínculos...")
            
            # Seleciona cada vínculo nos intervalos de tempo
            for vinculo_idx, vinculo in enumerate(vinculos):
                print(f"   Processando vínculo {vinculo_idx + 1}: {vinculo}")
                
                #    VERIFICAR DADOS DO VÍNCULO
                if not vinculo.get('dataInicio') and not vinculo.get('data_inicio'):
                    print(f"   Vínculo {vinculo_idx + 1} sem data de início")
                    continue
                
                #    TENTAR DIFERENTES FORMATOS DE DATA
                data_inicio_str = vinculo.get('dataInicio') or vinculo.get('data_inicio', '')
                data_fim_str = vinculo.get('dataFim') or vinculo.get('data_fim', '')
                
                print(f"  - Data início: {data_inicio_str}")
                print(f"  - Data fim: {data_fim_str}")
                
                try:
                    data_inicio = datetime.strptime(data_inicio_str, '%d/%m/%Y')
                    data_fim = datetime.strptime(data_fim_str, '%d/%m/%Y') if data_fim_str else datetime.now()
                    print(f"  - Período válido: {data_inicio} a {data_fim}")
                except Exception as date_error:
                    print(f"   Erro ao parsear datas do vínculo {vinculo_idx + 1}: {str(date_error)}")
                    continue

                #    CRIAR INTERVALOS (limitado para teste)
                intervalos = []
                current_date = data_inicio
                contador_intervalos = 0
                
                while current_date <= data_fim and contador_intervalos < 3:  #    LIMITE PARA TESTE
                    intervalos.append((current_date, current_date + timedelta(days=180)))
                    current_date += timedelta(days=180)
                    contador_intervalos += 1
                
                print(f"  - {len(intervalos)} intervalos criados (limitado para teste)")
                
                for intervalo_idx, intervalo in enumerate(intervalos):
                    data_consulta = intervalo[0].strftime('%d/%m/%Y')
                    print(f"    Intervalo {intervalo_idx + 1}: {data_consulta}")
                    
                    try:
                        #    SELECIONAR VÍNCULO
                        numero_vinculo = vinculo.get('vinculo') or vinculo.get('numero_vinculo', '')
                        if not numero_vinculo:
                            print(f"         Número do vínculo não encontrado")
                            continue
                        
                        print(f"      - Selecionando vínculo: {numero_vinculo}")
                        select_option(driver, (By.ID, 'cphFuncionalidade_ddlVinculo'), option_value=numero_vinculo)

                        #    PREENCHER DATA
                        print(f"      - Preenchendo data: {data_consulta}")
                        clear(driver, (By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00'))
                        send_keys(driver, (By.NAME, 'ctl00$cphFuncionalidade$txtDataVigencia$ctl00'), data_consulta)
                        
                        #    CONSULTAR
                        print(f"      - Clicando em consultar...")
                        click(driver, (By.ID, 'cphFuncionalidade_btnListar'))
                        
                        #    AGUARDAR E COLETAR
                        time.sleep(2)
                        print(f"      - Coletando dados da tabela...")
                        
                        modulacoes_intervalo = coletar_dados_tabela_modulacoes(driver, vinculo, data_consulta)
                        modulacoes_encontradas.extend(modulacoes_intervalo)
                        
                        print(f"         {len(modulacoes_intervalo)} modulações coletadas neste intervalo")
                        
                    except Exception as intervalo_error:
                        print(f"         Erro no intervalo {data_consulta}: {str(intervalo_error)}")
                        
                        # Tentar fechar modal de erro
                        try:
                            click(driver, (By.XPATH, '//*[@id="painelMensagem"]/div/div/input'))
                            print(f"      - Modal de erro fechado")
                        except:
                            pass
                        continue

        except Exception as process_error:
            print(f"   Erro no processamento dos vínculos: {str(process_error)}")
            import traceback
            print(f"   Traceback: {traceback.format_exc()}")
            raise process_error

        finally:
            print(f"   Fechando driver...")
            try:
                driver.quit()
                print(f"   Driver fechado")
            except:
                pass

        print(f"   Total de modulações encontradas: {len(modulacoes_encontradas)}")
        
        if len(modulacoes_encontradas) > 0:
            print(f"   Agrupando modulações por função...")
            funcoes_agrupadas = agrupar_modulacoes_por_funcao(modulacoes_encontradas)
            print(f"   {len(funcoes_agrupadas)} funções agrupadas")
            
            #    DEBUG DAS FUNÇÕES AGRUPADAS
            for idx, funcao in enumerate(funcoes_agrupadas):
                print(f"  Função {idx + 1}: {funcao.get('codigo_funcao')} - {funcao.get('descricao_funcao')}")
            
            return funcoes_agrupadas
        else:
            print(f"Nenhuma modulação encontrada")
            return []

    except Exception as e:
        print(f"   ERRO GERAL no service: {str(e)}")
        import traceback
        print(f"   Traceback completo: {traceback.format_exc()}")
        raise Exception(f"Erro no service consultar_modulacoes: {str(e)}")
    
def agrupar_modulacoes_por_funcao(modulacoes):
    """
    Agrupa modulações por código de função e calcula período consolidado
       CORRIGIDO: Inclui descrição da função
    """
    funcoes_dict = {}
    
    for modulacao in modulacoes:
        codigo_funcao = modulacao['codigo_funcao']
        
        if codigo_funcao not in funcoes_dict:
            funcoes_dict[codigo_funcao] = {
                'vinculo': modulacao['vinculo'],
                'cpf': modulacao['cpf'],
                'nome': modulacao['nome'],
                'cargo': modulacao['cargo'],
                'codigo_funcao': codigo_funcao,
                'datas_iniciais': [],
                'datas_finais': [],
                'modulacoes_detalhes': []
            }
        
        # Adicionar datas e detalhes
        funcoes_dict[codigo_funcao]['datas_iniciais'].append(modulacao['dt_inicial'])
        funcoes_dict[codigo_funcao]['datas_finais'].append(modulacao['dt_final'])
        funcoes_dict[codigo_funcao]['modulacoes_detalhes'].append(modulacao)
    
    # Processar cada função para calcular período consolidado
    funcoes_processadas = []
    
    for codigo_funcao, dados in funcoes_dict.items():
        #    BUSCAR DESCRIÇÃO DA FUNÇÃO
        descricao_funcao = buscar_descricao_funcao(codigo_funcao)
        
        #    Calcular período consolidado (primeira data inicial até última data final)
        datas_iniciais_validas = [d for d in dados['datas_iniciais'] if d]
        datas_finais_validas = [d for d in dados['datas_finais'] if d]
        
        if datas_iniciais_validas:
            # Converter para datetime para encontrar min/max
            datas_ini_dt = []
            for data_str in datas_iniciais_validas:
                try:
                    datas_ini_dt.append(datetime.strptime(data_str, '%d/%m/%Y'))
                except:
                    continue
            
            datas_fim_dt = []
            for data_str in datas_finais_validas:
                if data_str:
                    try:
                        datas_fim_dt.append(datetime.strptime(data_str, '%d/%m/%Y'))
                    except:
                        continue
            
            if datas_ini_dt:
                dt_inicial = min(datas_ini_dt).strftime('%d/%m/%Y')
                dt_final = max(datas_fim_dt).strftime('%d/%m/%Y') if datas_fim_dt else 'Atual'
                periodo_formatado = f"{dt_inicial} a {dt_final}"
                
                funcoes_processadas.append({
                    'vinculo': dados['vinculo'],
                    'cpf': dados['cpf'],
                    'nome': dados['nome'],
                    'cargo': dados['cargo'],
                    'codigo_funcao': codigo_funcao,
                    'descricao_funcao': descricao_funcao,  #    ADICIONADO
                    'dt_inicial': dt_inicial,
                    'dt_final': dt_final,
                    'periodo_formatado': periodo_formatado,
                    'total_modulacoes': len(dados['modulacoes_detalhes']),
                    'modulacoes_detalhes': dados['modulacoes_detalhes']
                })
    
    return funcoes_processadas

def buscar_descricao_funcao(codigo_funcao):
    """
       NOVA FUNÇÃO: Busca descrição da função pelo código
    """
    try:
        from app.models.base.Funcao import Funcao
        
        print(f"   Buscando descrição para função: {codigo_funcao}")
        
        # Buscar função pelo ID (codigo_funcao é o ID na tabela)
        funcao = Funcao.query.filter_by(id=int(codigo_funcao)).first()
        
        if funcao:
            descricao = funcao.descricao
            print(f"   Descrição encontrada: {descricao}")
            return descricao
        else:
            print(f"   Função {codigo_funcao} não encontrada")
            return f"Função {codigo_funcao}"
    
    except Exception as e:
        print(f"   Erro ao buscar descrição da função {codigo_funcao}: {str(e)}")
        return f"Função {codigo_funcao}"

def coletar_dados_tabela_modulacoes(driver, vinculo, data_consulta):
    """
    Coleta os dados de AMBAS as tabelas de modulações
    """
    modulacoes_todas = []
    
    #    LISTA DE TABELAS PARA COLETAR (não parar na primeira)
    tabelas_config = [
        {
            'id': 'cphFuncionalidade_gdvModRegencia',
            'nome': 'Regência',
            'colunas': {'funcao': 1, 'dt_inicial': 12, 'dt_final': 13}
        },
        {
            'id': 'cphFuncionalidade_gdvModAdmEscolaMagisterio',
            'nome': 'Administração/Magistério', 
            'colunas': {'funcao': 1, 'dt_inicial': 6, 'dt_final': 7}
        }
    ]
    
    print(f"   Buscando modulações em TODAS as tabelas para {vinculo['vinculo']}")
    
    #    COLETAR DE TODAS AS TABELAS (não parar na primeira)
    for config in tabelas_config:
        try:
            print(f"   Tentando tabela: {config['nome']} ({config['id']})")
            
            # Aguarda a tabela aparecer (timeout menor)
            tabela = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.ID, config['id']))
            )
            
            print(f"   Tabela {config['nome']} encontrada")
            
            #    PROCESSAR ESTA TABELA
            modulacoes_tabela = processar_tabela_modulacao(
                tabela, 
                config, 
                vinculo, 
                data_consulta
            )
            
            print(f"   {config['nome']}: {len(modulacoes_tabela)} modulações encontradas")
            modulacoes_todas.extend(modulacoes_tabela)
            
        except Exception as e:
            print(f"   Tabela {config['nome']} não encontrada: {str(e)}")
            continue  #    CONTINUAR para próxima tabela
    
    print(f"   TOTAL de modulações coletadas: {len(modulacoes_todas)}")
    return modulacoes_todas

def processar_tabela_modulacao(tabela, config, vinculo, data_consulta):
    """
    Processa uma tabela específica de modulações
    """
    modulacoes = []
    
    try:
        # Procura todas as linhas da tabela (exceto cabeçalho)
        linhas = tabela.find_elements(By.XPATH, './/tr[position()>1]')
        
        if not linhas:
            print(f"Nenhuma linha encontrada na tabela {config['nome']}")
            return modulacoes
        
        print(f"Processando {len(linhas)} linhas da tabela {config['nome']}")
        
        # Itera sobre cada linha da tabela
        for linha in linhas:
            try:
                celulas = linha.find_elements(By.TAG_NAME, 'td')
                
                if len(celulas) < 3:
                    continue
                
                #    USAR MAPEAMENTO ESPECÍFICO DA TABELA
                col_config = config['colunas']
                
                funcao = celulas[col_config['funcao']].text.strip()
                dt_inicial = celulas[col_config['dt_inicial']].text.strip()
                dt_final = celulas[col_config['dt_final']].text.strip()
                
                # Valida se tem dados essenciais  
                if not funcao or not dt_inicial:
                    continue
                
                periodo_formatado = formatar_periodo_modulacao(dt_inicial, dt_final)
                
                #    INCLUIR ORIGEM DA TABELA
                modulacao = {
                    'vinculo': vinculo['vinculo'],
                    'cpf': vinculo['cpf'],
                    'nome': vinculo['nome'],
                    'cargo': vinculo['cargo'],
                    'codigo_funcao': funcao,
                    'dt_inicial': dt_inicial,
                    'dt_final': dt_final,
                    'periodo_formatado': periodo_formatado,
                    'data_consulta': data_consulta,
                    'tabela_origem': config['nome'],  #    ORIGEM
                    'tabela_id': config['id']
                }
                
                modulacoes.append(modulacao)
                print(f"Modulação coletada de {config['nome']}: {funcao} - {periodo_formatado}")
                
            except Exception as e:
                print(f"Erro ao processar linha da tabela {config['nome']}: {str(e)}")
                continue
        
    except Exception as e:
        print(f"Erro ao processar tabela {config['nome']}: {str(e)}")
    
    return modulacoes

def formatar_periodo_modulacao(dt_inicial, dt_final):
    """
    Formata o período no formato: 01/08/2025 a 01/09/2025
    """
    try:
        # Se dt_final está vazio, usar "Atual"
        if not dt_final or dt_final.strip() == "":
            return f"{dt_inicial} a Atual"
        
        # Se ambas as datas existem
        return f"{dt_inicial} a {dt_final}"
        
    except Exception as e:
        return f"{dt_inicial} a {dt_final if dt_final else 'Atual'}"

# Declaração no SEI via API
def inserir_declaracao_service(id, numero_processo, cpf_servidor, email, nome_servidor, periodos):
    """
    Serviço para inserir uma declaração.
    """

    declaracao = inserir_declaracao(numero_processo, cpf_servidor, nome_servidor, periodos)
    # ficha = inserir_ficha(numero_processo, cpf_servidor)
    incluir_documento_bloco(declaracao["data"]["DocumentoFormatado"])
    resultado = atualizar_dados(id, "Inserido no bloco", declaracao["data"]["IdDocumento"], declaracao["data"]["DocumentoFormatado"])
    return resultado

def inserir_declaracao(numero_processo, cpf_servidor, nome_servidor, periodos):
    """
    Serviço para inserir uma declaração.
    """

    # Abre o layout base da declaração
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\declaracao-de-tempo-de-servico.html", 'r', encoding="utf-8") as file:
        corpo_texto =  file.read()

    # Substitui os dados pessoais da pessoa em questão
    lista_vinculos = ""
    for periodo in periodos:
        if periodo["data_fim"]:
            lista_vinculos += f'<li style="margin-left: 100px;">{periodo['cargo']}, no período de: {datetime.strptime(periodo['data_inicio'], '%Y-%m-%d').strftime('%d/%m/%Y')} a {datetime.strptime(periodo['data_fim'], '%Y-%m-%d').strftime('%d/%m/%Y')}, vínculo [{periodo['vinculo']}].</li>'
        else:
            lista_vinculos += f'<li style="margin-left: 100px;">{periodo['cargo']}, no período de: {datetime.strptime(periodo['data_inicio'], '%Y-%m-%d').strftime('%d/%m/%Y')}, e está ativo(a) desde então, vínculo [{periodo['vinculo']}].</li>'
    corpo_texto = corpo_texto.replace("%LISTA_VINCULOS%", lista_vinculos)
    corpo_texto = corpo_texto.replace("%NOME%", nome_servidor)
    corpo_texto = corpo_texto.replace("%CPF%", cpf_servidor)

    # Requisição para inserir a declaração
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/incluir_documento", json={
        "IdUnidade": 22416,
        "Documento": {
            "IdProcedimento": numero_processo,
            "Tipo": "G",
            "IdSerie":  457,
            "ConteudoSecoes": [
                {
                    "Nome": "Corpo do Texto",
                    "Conteudo": corpo_texto
                },
                {
                    "Nome": "Data",
                    "Conteudo": ""
                }
            ]
        }})
    response.raise_for_status()
    data = response.json()

    # Retorna a resposta
    return data

def incluir_documento_bloco(numero_documento):

    # Requisição para retificar a inscrição
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/incluir_documento", json={
        "IdUnidade": 123,
        "IdBloco": 123,
        "ProtocoloDocumento": numero_documento
    })
    response.json()

    # Gera um erro no caso de erro
    response.raise_for_status()

    # Retorna a resposta
#     return data

def atualizar_dados(id: int, situacao: int, declaracao_id: int = None, numero_declaracao: int = None, ficha_financeira_id: int = None, numero_ficha_financeira: int = None, email_id: int = None, numero_email: int = None):

    # Envia a requisição de atualização
    response = requests_session.post(f"https://sgdp.educacao.go.gov.br/api/sistema_de_declaracoes_da_suponto/atualizar_dados",
                                    json={"id": id,
                                        "situacao": situacao,
                                        "numero_declaracao": numero_declaracao,
                                        "declaracao_id": declaracao_id,
                                        "numero_ficha_financeira": numero_ficha_financeira,
                                        "ficha_financeira_id": ficha_financeira_id,
                                        "email_id": email_id,
                                        "numero_email": numero_email})
    response.raise_for_status()
    data = response.json()

    # Retorna a resposta
    return data

def gerar_corpo_declaracao(nome_servidor, cpf_servidor, vinculos_processados):
    """
    Gera o corpo HTML da declaração baseado nos vínculos processados
    """
    
    #    TEMPLATE BASE DA DECLARAÇÃO
    template_base = """
    """
    
    #    GERAR LISTA DE VÍNCULOS
    lista_vinculos = ""
    
    for i, vinculo in enumerate(vinculos_processados, 1):
        codigo_funcao = vinculo.get('codigo_funcao', '')
        descricao_funcao = vinculo.get('descricao_funcao', '')
        periodo = vinculo.get('periodo_formatado', '')
        vinculo_num = vinculo.get('vinculo', '')
        cargo = vinculo.get('cargo', '')
        tipo = vinculo.get('tipo', '')
        
        # Formatar item da lista
        if cargo and cargo != 'Vínculo Manual':
            descricao_cargo = f"{cargo} - "
        else:
            descricao_cargo = ""
            
        # Adicionar indicador se é manual
        indicador_tipo = " (Manual)" if tipo == 'manual' else ""
        
        item_html = f"""
        <li style="margin-bottom: 10px; text-align: justify;">
            <strong>Função {codigo_funcao}</strong> - {descricao_funcao}{indicador_tipo}<br>
            {descricao_cargo}Período: <strong>{periodo}</strong><br>
            Vínculo: <strong>[{vinculo_num}]</strong>
        </li>
        """
        
        lista_vinculos += item_html
    
    #    SUBSTITUIR PLACEHOLDERS
    corpo_texto = template_base.replace("%NOME%", nome_servidor)
    corpo_texto = corpo_texto.replace("%CPF%", cpf_servidor) 
    corpo_texto = corpo_texto.replace("%LISTA_VINCULOS%", lista_vinculos)
    
    # Data atual formatada
    from datetime import date
    data_atual = date.today().strftime("%d de %B de %Y")
    # Converter mês para português
    meses = {
        'January': 'janeiro', 'February': 'fevereiro', 'March': 'março',
        'April': 'abril', 'May': 'maio', 'June': 'junho',
        'July': 'julho', 'August': 'agosto', 'September': 'setembro',
        'October': 'outubro', 'November': 'novembro', 'December': 'dezembro'
    }
    for eng, pt in meses.items():
        data_atual = data_atual.replace(eng, pt)
    
    corpo_texto = corpo_texto.replace("%DATA%", data_atual)
    
    return corpo_texto

def inserir_declaracao_sei(id_unidade, numero_processo, corpo_texto, nome_usuario_logado=None, dados_declaracao=None):
    """
    Corrigido para usar IdUnidade como STRING (não int) e nome do usuário logado
    """
    try:
        print(f"   === INSERINDO DECLARAÇÃO NO SEI ===")
        print(f"   ID Unidade: '{id_unidade}' (tipo: {type(id_unidade)})")
        print(f"   Processo: '{numero_processo}' (tipo: {type(numero_processo)})")
        print(f"   Usuário logado: {nome_usuario_logado}")
        
        #    TRATAR NOME DO USUÁRIO
        if nome_usuario_logado and isinstance(nome_usuario_logado, str):
            nome_assinante = nome_usuario_logado
        elif nome_usuario_logado and isinstance(nome_usuario_logado, dict):
            nome_assinante = nome_usuario_logado.get('nome', 'Nome não informado')
        else:
            nome_assinante = "Nome não informado"
        
        print(f"   Nome do assinante: '{nome_assinante}'")
        
        #    VALIDAR DADOS
        if not id_unidade or not numero_processo or not corpo_texto:
            raise ValueError("Dados obrigatórios faltando")
        
        #    CONVERTER PARA STRINGS (não int!)
        id_unidade_str = str(id_unidade).strip()
        numero_processo_str = str(numero_processo).strip()
        
        print(f"   ID Unidade como string: '{id_unidade_str}'")
        print(f"   Processo como string: '{numero_processo_str}'")
        
        #    USAR F-STRING PARA INCLUIR A VARIÁVEL (data)
        data = f"""<br><p class='Texto_Justificado_Recuo_Primeira_Linha'>Esta declaração é emitida para fins de <b>cumprimento de sentença judicial</b>, conforme solicitado nos autos.<br><br></p><p class='Texto_Justificado_Recuo_Primeira_Linha'>Goiânia, data de assinatura eletrônica</p><br><p style='text-align:center; font-family:Calibri; margin: 0 4px 0 4px;'><b>CELIA MARIA LOPES DE ARAÚJO MARTINS</b></p><p style='text-align:center; font-family:Calibri; margin: 0 4px 0 4px;'>Gerente de Modulação de Servidores</p><br><p style='text-align:center; font-family:Calibri; margin: 0 4px 0 4px;'><b>{nome_assinante}</b></p><p style='text-align:center; font-family:Calibri; margin: 0 4px 0 4px;'>Analista</p><br>"""
        info_gerais = dados_declaracao.get('informacoes_gerais', {})
        nome_servidor = info_gerais.get('nome_servidor', 'NÃO INFORMADO')

        response_incluir = requisicao_incluir_declaracao(id_unidade_str, numero_processo_str, corpo_texto, data, "","Documento Inserido via API", nome_servidor)

        # Guarda a resposta da API do SEI
        response_incluir_data = response_incluir.json()
            
        # Pegando o status da resposta
        status_incluir = response_incluir_data.get("status", "").lower()

        # Verifico se o status é de sucesso
        if not status_incluir in ["success", "sucesso"]:
            return {"status": "error", "message": "Não foi possível incluir o documento"}, 500

        # #    PAYLOAD CORRIGIDO
        # payload = {
        #     "IdUnidade": id_unidade,
        #     "Documento": {
        #         "IdProcedimento": numero_processo_str,
        #         "Tipo": "G",
        #         "IdSerie": "457",
        #         "ConteudoSecoes": [
        #             {
        #                 "Nome": "Corpo do Texto",
        #                 "Conteudo": corpo_texto.strip()
        #             },
        #             {
        #                 "Nome": "Data",
        #                 "Conteudo": conteudo_data  #    USAR A VARIÁVEL
        #             }
        #         ]
        #     }
        # }
        
        # print(f"   Conteúdo da seção Data:")
        # print(conteudo_data)
        
        # #    FAZER REQUISIÇÃO
        # api_url = f"{os.getenv('API_BASE_URL')}/api/sei_api/incluir_documento"
        
        # response = requests_session.post(
        #     api_url,
        #     json=payload,
        #     timeout=30
        # )
        
        # print(f"   Status: {response.status_code}")
        
        # if not response.ok:
        #     error_text = response.text
        #     print(f"   Erro HTTP {response.status_code}: {error_text}")
        #     raise Exception(f"Erro HTTP {response.status_code}: {error_text}")
        
        # data = response.json()
        # print(f"   Resposta: {data}")
        
        # if data.get('status') != 'success':
        #     error_msg = data.get('message', 'Erro desconhecido')
        #     raise Exception(f"API SEI erro: {error_msg}")
        
        return {
            'id_documento': response_incluir_data['data']["IdDocumento"],
            'numero_documento': response_incluir_data["data"]["DocumentoFormatado"],
            'status': 'success'
        }
        
    except Exception as e:
        print(f"   Erro: {str(e)}")
        raise Exception(f"Erro ao criar documento: {str(e)}")
    
# Helper para converter string de data para objeto datetime
def parse_date(date_str):
    try:
        return datetime.strptime(date_str, '%d/%m/%Y')
    except (ValueError, TypeError):
        return None

# Helper para formatar objeto datetime para string de data
def format_date(dt_obj):
    if dt_obj:
        return dt_obj.strftime('%d/%m/%Y')
    return ''

def calcular_periodo_consolidado(vinculo):
    """
    Calcula período consolidado: usar período das FUNÇÕES encontradas no MDL
    """
    try:
        print(f"   Calculando período para vínculo: {vinculo.get('vinculo')}")
        print(f"   Tipo: {vinculo.get('tipo')}")
        print(f"   Múltiplas funções: {vinculo.get('multiplas_funcoes')}")
        
        #    MODO MANUAL - usar período digitado
        if vinculo.get('tipo') == 'manual':
            periodo_manual = vinculo.get('periodo', '')
            if periodo_manual:
                print(f"   Período manual: {periodo_manual}")
                return periodo_manual
        
        #    MODO AUTOMÁTICO - CALCULAR PERÍODO DAS FUNÇÕES DO MDL
        datas_iniciais = []
        datas_finais = []
        
        #    PRIORIDADE 1: Usar dados das funções encontradas no MDL
        if vinculo.get('multiplas_funcoes') and vinculo.get('funcoes'):
            print(f"   Processando {len(vinculo['funcoes'])} funções do MDL")
            
            for idx, funcao in enumerate(vinculo['funcoes']):
                print(f"   Função {idx + 1}: {funcao}")
                
                # Buscar datas nas funções do MDL
                if 'dt_inicial' in funcao and funcao['dt_inicial']:
                    datas_iniciais.append(funcao['dt_inicial'])
                    print(f"  - Data inicial: {funcao['dt_inicial']}")
                
                if 'dt_final' in funcao and funcao['dt_final']:
                    datas_finais.append(funcao['dt_final'])
                    print(f"  - Data final: {funcao['dt_final']}")
                
                #    ALTERNATIVA: Buscar em periodo_formatado da função
                if 'periodo_formatado' in funcao and funcao['periodo_formatado']:
                    periodo_str = funcao['periodo_formatado']
                    print(f"  - Período formatado: {periodo_str}")
                    
                    if ' a ' in periodo_str:
                        partes = periodo_str.split(' a ')
                        if len(partes) >= 2:
                            dt_ini = partes[0].strip()
                            dt_fim = partes[1].strip()
                            
                            if dt_ini and dt_ini not in datas_iniciais:
                                datas_iniciais.append(dt_ini)
                            if dt_fim and dt_fim.lower() != 'atual' and dt_fim not in datas_finais:
                                datas_finais.append(dt_fim)
        
        #    PRIORIDADE 2: Função única automática
        elif vinculo.get('tipo') == 'automatico':
            print("   Função única automática")
            
            # Buscar em campos diretos do vínculo (se vem de função única)
            if vinculo.get('dt_inicial'):
                datas_iniciais.append(vinculo['dt_inicial'])
                print(f"  - Data inicial vínculo: {vinculo['dt_inicial']}")
            
            if vinculo.get('dt_final'):
                datas_finais.append(vinculo['dt_final'])
                print(f"  - Data final vínculo: {vinculo['dt_final']}")
            
            #    BUSCAR EM periodo_formatado do vínculo
            if vinculo.get('periodo_formatado'):
                periodo_str = vinculo['periodo_formatado']
                print(f"  - Período formatado vínculo: {periodo_str}")
                
                if ' a ' in periodo_str:
                    partes = periodo_str.split(' a ')
                    if len(partes) >= 2:
                        dt_ini = partes[0].strip()
                        dt_fim = partes[1].strip()
                        
                        if dt_ini and dt_ini not in datas_iniciais:
                            datas_iniciais.append(dt_ini)
                        if dt_fim and dt_fim.lower() != 'atual' and dt_fim not in datas_finais:
                            datas_finais.append(dt_fim)
        
        #    FALLBACK: Usar datas originais do RHNet apenas se não encontrou nada do MDL
        if not datas_iniciais and not datas_finais:
            print("   Fallback: usando datas do RHNet")
            
            if vinculo.get('data_inicio'):
                datas_iniciais.append(vinculo['data_inicio'])
                print(f"  - Data início RHNet: {vinculo['data_inicio']}")
            
            if vinculo.get('data_fim'):
                datas_finais.append(vinculo['data_fim'])
                print(f"  - Data fim RHNet: {vinculo['data_fim']}")
        
        print(f"   Datas coletadas - Iniciais: {datas_iniciais}, Finais: {datas_finais}")
        
        #    CALCULAR PERÍODO CONSOLIDADO
        if datas_iniciais:
            # Converter para datetime para comparar
            datas_ini_dt = []
            for data_str in datas_iniciais:
                if data_str:
                    try:
                        dt = datetime.strptime(data_str, '%d/%m/%Y')
                        datas_ini_dt.append(dt)
                    except Exception as e:
                        print(f"   Erro ao parsear data inicial '{data_str}': {e}")
                        continue
            
            datas_fim_dt = []
            for data_str in datas_finais:
                if data_str and data_str.lower() != 'atual':
                    try:
                        dt = datetime.strptime(data_str, '%d/%m/%Y')
                        datas_fim_dt.append(dt)
                    except Exception as e:
                        print(f"   Erro ao parsear data final '{data_str}': {e}")
                        continue
            
            if datas_ini_dt:
                data_inicio_min = min(datas_ini_dt).strftime('%d/%m/%Y')
                
                if datas_fim_dt:
                    data_final_max = max(datas_fim_dt).strftime('%d/%m/%Y')
                    periodo_final = f"{data_inicio_min} a {data_final_max}"
                else:
                    periodo_final = f"{data_inicio_min} a Atual"
                
                print(f"   Período consolidado calculado: {periodo_final}")
                return periodo_final
        
        #    ÚLTIMO FALLBACK
        periodo_fallback = vinculo.get('periodo', 'Período não definido')
        print(f"Usando fallback: {periodo_fallback}")
        return periodo_fallback
        
    except Exception as e:
        print(f"   Erro ao calcular período: {str(e)}")
        return 'Período não definido'
    


def obter_periodo_correto_vinculo(vinculo):
    """
    Obtém o período correto: das funções encontradas ou digitado manualmente
    """
    try:
        tipo = vinculo.get('tipo', '')
        print(f"   Obtendo período para vínculo {vinculo.get('vinculo')} (tipo: {tipo})")
        
        #    MODO MANUAL: Usar período digitado
        if tipo == 'manual':
            periodo_manual = vinculo.get('periodo', '').strip()
            if periodo_manual:
                print(f"   Período manual: {periodo_manual}")
                return periodo_manual
        
        #    MODO AUTOMÁTICO: Usar período das funções do MDL
        elif tipo == 'automatico':
            # Tentar coletar período das funções
            datas_iniciais = []
            datas_finais = []
            
            # Verificar se tem funções com períodos
            if vinculo.get('funcoes') and isinstance(vinculo['funcoes'], list):
                for funcao in vinculo['funcoes']:
                    # Buscar datas nas funções
                    if funcao.get('dt_inicial'):
                        datas_iniciais.append(funcao['dt_inicial'])
                    if funcao.get('dt_final'):
                        datas_finais.append(funcao['dt_final'])
                    
                    # Buscar em periodo_formatado
                    if funcao.get('periodo_formatado'):
                        periodo_str = funcao['periodo_formatado']
                        if ' a ' in periodo_str:
                            partes = periodo_str.split(' a ')
                            if len(partes) >= 2:
                                dt_ini = partes[0].strip()
                                dt_fim = partes[1].strip()
                                
                                if dt_ini:
                                    datas_iniciais.append(dt_ini)
                                if dt_fim and dt_fim.lower() != 'atual':
                                    datas_finais.append(dt_fim)
            
            #    CALCULAR PERÍODO CONSOLIDADO DAS FUNÇÕES
            if datas_iniciais:
                # Converter para datetime para encontrar min/max
                datas_ini_dt = []
                for data_str in datas_iniciais:
                    try:
                        dt = datetime.strptime(data_str, '%d/%m/%Y')
                        datas_ini_dt.append(dt)
                    except:
                        continue
                
                datas_fim_dt = []
                for data_str in datas_finais:
                    if data_str and data_str.lower() != 'atual':
                        try:
                            dt = datetime.strptime(data_str, '%d/%m/%Y')
                            datas_fim_dt.append(dt)
                        except:
                            continue
                
                if datas_ini_dt:
                    data_inicio_min = min(datas_ini_dt).strftime('%d/%m/%Y')
                    
                    if datas_fim_dt:
                        data_final_max = max(datas_fim_dt).strftime('%d/%m/%Y')
                        periodo_calculado = f"{data_inicio_min} a {data_final_max}"
                    else:
                        periodo_calculado = f"{data_inicio_min} a Atual"
                    
                    print(f"   Período calculado das funções: {periodo_calculado}")
                    return periodo_calculado
        
        #    FALLBACK: Usar período do vínculo
        periodo_fallback = vinculo.get('periodo', 'Período não definido')
        print(f"Usando período fallback: {periodo_fallback}")
        return periodo_fallback
        
    except Exception as e:
        print(f"   Erro ao obter período: {str(e)}")
        return 'Período não definido'

def gerar_corpo_declaracao_tempo_servico(dados_declaracao):
    """
    Template para declaração de tempo de serviço (formato: Cargo - Funções - SEDUC [Vínculo] - Período)
    """
    try:
        info_gerais = dados_declaracao.get('informacoes_gerais', {})
        vinculos_automaticos = dados_declaracao.get('vinculos_automaticos', [])
        vinculos_manuais = dados_declaracao.get('vinculos_manuais', [])
        
        todos_vinculos = vinculos_automaticos + vinculos_manuais
        
        print(f"   Gerando declaração com formato: Cargo - Funções - SEDUC [Vínculo] - Período")
        
        #    DADOS BÁSICOS
        nome_servidor = info_gerais.get('nome_servidor', 'NÃO INFORMADO')
        cpf = info_gerais.get('cpf', 'NÃO INFORMADO')
        
        #    CABEÇALHO DA DECLARAÇÃO
        cabecalho = f"""<p class='Texto_Justificado_Recuo_Primeira_Linha'>Declaramos, para os devidos fins, que <b>{nome_servidor}</b>, CPF nº <b>{cpf}</b>, prestou serviços nesta Pasta, sob o regime de Contrato Temporário, anteriormente regida pela Lei nº 13.664, de 27 de julho de 2000, atualmente alterada pela Lei nº 20.918, de 21 de dezembro de 2020, no período abaixo especificado:</p>"""
        
        #    PROCESSAR CADA VÍNCULO
        lista_vinculos = []
        
        for vinculo_idx, vinculo in enumerate(todos_vinculos):
            print(f"   Processando vínculo {vinculo_idx + 1}: {vinculo.get('vinculo')}")
            
            #    DADOS DO VÍNCULO
            numero_vinculo = vinculo.get('vinculo', 'N/A')
            cargo_completo = vinculo.get('cargo', 'Cargo não informado')
            
            #    EXTRAIR CARGO LIMPO (sem data, sem vínculo)
            cargo_limpo = extrair_cargo_limpo(cargo_completo)
            
            #    COLETAR FUNÇÕES DO VÍNCULO
            funcoes_formatadas = coletar_funcoes_vinculo(vinculo)
            
            #    CALCULAR PERÍODO (MDL ou manual, NÃO do vínculo original)
            periodo_correto = calcular_periodo_funcoes(vinculo)
            
            #    MONTAR LINHA NO FORMATO: Cargo - Funções - SEDUC [Vínculo] - Período
            if funcoes_formatadas:
                linha_vinculo = f"<li><p class='Texto_Justificado_Recuo_Primeira_Linha'><b>Cargo</b>: {cargo_limpo} - SEDUC [{numero_vinculo}]</p></li><br><li><b>Período de exercício:</b> {periodo_correto}</li><br><li><b>Função(ões):</b> {funcoes_formatadas}</li><br><li><b>Classificação:</b> Em </li>"
            else:
                linha_vinculo = f"<b>Cargo</b>: {cargo_limpo} - SEDUC [{numero_vinculo}] - {periodo_correto} (Função não informada)."
            
            lista_vinculos.append(linha_vinculo)
            print(f"   Vínculo formatado: {linha_vinculo}")
        
        #    COMBINAR CABEÇALHO + LISTA
        if lista_vinculos:
            vinculos_html = "<hr><br>"
            for linha in lista_vinculos:
                # vinculos_html += f"<p class='Item_Inciso_Romano'>{linha}</p>"
                vinculos_html += f"<ul>{linha}</ul><br><hr><br>"
            #Lista com marcadores
            corpo_final = cabecalho + "<br>" + vinculos_html
        else:
            corpo_final = cabecalho + "<br><p>Nenhum vínculo encontrado.</p>"
        
        print(f"   Declaração gerada: {len(lista_vinculos)} vínculos")
        
        return corpo_final
        
    except Exception as e:
        print(f"   Erro ao gerar declaração: {str(e)}")
        raise Exception(f"Erro ao gerar declaração: {str(e)}")

def extrair_cargo_limpo(cargo_completo):
    """
    Extrai apenas o cargo, removendo data e número do vínculo
    Ex: "05/03/2025 - Assessor A7 [623037]" -> "Assessor A7"
    """
    try:
        print(f"   Extraindo cargo de: {cargo_completo}")
        
        cargo_temp = cargo_completo
        
        #    REMOVER DATA DO INÍCIO (formato: DD/MM/YYYY - )
        if ' - ' in cargo_temp:
            partes = cargo_temp.split(' - ')
            primeira_parte = partes[0].strip()
            
            # Verificar se primeira parte é uma data (DD/MM/YYYY)
            if '/' in primeira_parte and len(primeira_parte) == 10:
                # É uma data, remover
                cargo_temp = ' - '.join(partes[1:])
                print(f"  - Removida data: {primeira_parte}")
        
        #    REMOVER NÚMERO DO VÍNCULO DO FINAL [XXXXXX]
        if '[' in cargo_temp and ']' in cargo_temp:
            cargo_limpo = cargo_temp.split('[')[0].strip()
            print(f"  - Removido vínculo: {cargo_temp.split('[')[1]}")
        else:
            cargo_limpo = cargo_temp.strip()
        
        #    REMOVER " - SEDUC" se existir
        if cargo_limpo.endswith(' - SEDUC'):
            cargo_limpo = cargo_limpo[:-8]
        
        print(f"   Cargo limpo: {cargo_limpo}")
        return cargo_limpo
        
    except Exception as e:
        print(f"   Erro ao extrair cargo: {str(e)}")
        return "Cargo não informado"

#    FUNÇÃO INTERNA: Buscar classificação de QUALQUER função (incluindo Administrativo)
def buscar_classificacao_por_codigo(codigo_funcao):
    """
    Busca a classificação de uma função pelo seu código/ID na tabela SGDP_FUNCOES
       IMPORTANTE: Busca TODAS as funções (incluindo Administrativo)
    """
    try:
        if not codigo_funcao:
            return "Classificação não informada"
        
        print(f"   Buscando classificação para função: {codigo_funcao}")
        
        #    BUSCAR FUNÇÃO NA TABELA (SEM FILTRO - incluindo Administrativo)
        funcao = Funcao.query.filter(Funcao.id == int(codigo_funcao)).first()
        
        if funcao and funcao.classificacao:
            classificacao_original = funcao.classificacao.strip()
            classificacao_normalizada = normalizar_classificacao(classificacao_original)
            
            print(f"   Função {codigo_funcao} encontrada:")
            print(f"  - Descrição: {funcao.descricao}")
            print(f"  - Classificação original: '{classificacao_original}'")
            print(f"  - Classificação normalizada: '{classificacao_normalizada}'")
            
            #    DETECTAR SE É ADMINISTRATIVO
            if classificacao_original == 'Administrativo':
                print(f"   ⚠️ DETECTADO: Função Administrativo preenchida manualmente!")
            
            return classificacao_normalizada
        else:
            print(f"   Função {codigo_funcao} não encontrada ou sem classificação")
            return "Classificação não informada"
            
    except Exception as e:
        print(f"   Erro ao buscar classificação para função {codigo_funcao}: {str(e)}")
        return "Classificação não informada"

def normalizar_classificacao(classificacao):
    """
    Normaliza classificação conforme regras específicas
    """
    if not classificacao:
        return "Classificação não informada"
    
    classificacao = classificacao.strip()
    
    #    REGRAS ESPECIAIS
    if classificacao in ["Regência de 1ª Fase", "Regência de 2ª Fase e Ensino Médio"]:
        return "Magistério"
    
    #    MANTER CLASSIFICAÇÃO ORIGINAL (incluindo "Administrativo")
    return classificacao

def coletar_funcoes_vinculo(vinculo):
    """
    Coleta e formata todas as funções do vínculo com detecção de Administrativo
    """
    try:
        print(f"   === DEBUG COLETAR FUNÇÕES (COM DETECÇÃO ADMINISTRATIVO) ===")
        print(f"   Vínculo: {vinculo.get('vinculo')}")
        
        funcoes_lista = []
        funcoes_administrativas_detectadas = []  #    NOVO: Para logs
        
        #    VERIFICAR SE TEM ARRAY DE FUNÇÕES
        if vinculo.get('funcoes') and isinstance(vinculo['funcoes'], list) and len(vinculo['funcoes']) > 0:
            print(f"   Processando {len(vinculo['funcoes'])} funções do array")
            
            for idx, funcao in enumerate(vinculo['funcoes']):
                print(f"   Função {idx + 1}: {funcao}")
                
                cod_funcao = funcao.get('cod_funcao', '').strip()
                desc_funcao = funcao.get('descricao_funcao', '').strip()
                
                print(f"  - Código: '{cod_funcao}'")
                print(f"  - Descrição: '{desc_funcao}'")
                
                if cod_funcao and desc_funcao:
                    #    BUSCAR CLASSIFICAÇÃO NA TABELA (incluindo Administrativo)
                    classificacao = buscar_classificacao_por_codigo(cod_funcao)
                    print(f"  - Classificação (buscada): '{classificacao}'")
                    
                    #    DETECTAR FUNÇÃO ADMINISTRATIVO
                    if classificacao == 'Administrativo':
                        funcoes_administrativas_detectadas.append({
                            'codigo': cod_funcao,
                            'descricao': desc_funcao,
                            'vinculo': vinculo.get('vinculo')
                        })
                        print(f"DETECTADO: Função Administrativo preenchida manualmente!")
                    
                    #    FORMATO: código (descrição - classificação)
                    funcao_formatada = f"{cod_funcao} ({desc_funcao})"
                    funcoes_lista.append(funcao_formatada)
                    print(f"       Função formatada: {funcao_formatada}")
                else:
                    print(f"       Função incompleta - cod: '{cod_funcao}', desc: '{desc_funcao}'")
        
        #    LOG ESPECIAL PARA FUNÇÕES ADMINISTRATIVAS
        if funcoes_administrativas_detectadas:
            print(f"   ⚠️ RELATÓRIO: {len(funcoes_administrativas_detectadas)} função(ões) Administrativo(s) detectada(s):")
            for func_admin in funcoes_administrativas_detectadas:
                print(f"  - {func_admin['codigo']} ({func_admin['descricao']}) no vínculo {func_admin['vinculo']}")
            
        #    FALLBACK: Buscar campos diretos (compatibilidade)
        elif vinculo.get('cod_funcao') and vinculo.get('descricao_funcao'):
            print("   Usando campos diretos do vínculo")
            cod_funcao = vinculo.get('cod_funcao', '').strip()
            desc_funcao = vinculo.get('descricao_funcao', '').strip()
            
            if cod_funcao and desc_funcao:
                classificacao = buscar_classificacao_por_codigo(cod_funcao)
                
                if classificacao == 'Administrativo':
                    print(f"DETECTADO: Função Administrativo direta no vínculo {vinculo.get('vinculo')}")
                
                funcao_formatada = f"{cod_funcao} ({desc_funcao} - {classificacao})"
                funcoes_lista.append(funcao_formatada)
                print(f"   Função direta: {funcao_formatada}")
        
        else:
            print("   Nenhuma fonte de função encontrada")
        
        #    RESULTADO FINAL
        if len(funcoes_lista) == 0:
            print("   Resultado: Função não informada")
            return "Função não informada"
        elif len(funcoes_lista) == 1:
            resultado = funcoes_lista[0]
            print(f"   Resultado (1 função): {resultado}")
            return resultado
        else:
            resultado = " e ".join(funcoes_lista)
            print(f"   Resultado ({len(funcoes_lista)} funções): {resultado}")
            return resultado
        
    except Exception as e:
        print(f"   Erro ao coletar funções: {str(e)}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return "Função não informada"

def normalizar_classificacao(classificacao):
    """
    Normaliza classificação conforme regras específicas
       NOVA FUNÇÃO
    """
    if not classificacao:
        return "Classificação não informada"
    
    classificacao = classificacao.strip()
    
    #    REGRAS ESPECIAIS
    if classificacao in ["Regência de 1ª Fase", "Regência de 2ª Fase e Ensino Médio"]:
        return "Magistério"
    
    #    RETORNAR CLASSIFICAÇÃO ORIGINAL
    return classificacao

def calcular_periodo_funcoes(vinculo):
    """
    Calcula o período correto: do MDL (automático) ou manual (digitado)
    NÃO usar período original do vínculo
    """
    try:
        print(f"   Calculando período para vínculo: {vinculo.get('vinculo')}")
        print(f"  - Tipo: {vinculo.get('tipo')}")
        
        #    MODO MANUAL - usar período digitado pelo usuário
        if vinculo.get('tipo') == 'manual':
            periodo_manual = vinculo.get('periodo', '')
            if periodo_manual and periodo_manual.strip():
                print(f"   Período manual: {periodo_manual}")
                return periodo_manual.strip()
        
        #    MODO AUTOMÁTICO - usar período consolidado das funções do MDL
        if vinculo.get('tipo') == 'automatico':
            datas_iniciais = []
            datas_finais = []
            
            # Coletar datas das funções encontradas no MDL
            if vinculo.get('multiplas_funcoes') and vinculo.get('funcoes'):
                print(f"  - Processando {len(vinculo['funcoes'])} funções do MDL")
                
                for idx, funcao in enumerate(vinculo['funcoes']):
                    # Verificar se a função tem período próprio
                    if 'periodo_formatado' in funcao and funcao['periodo_formatado']:
                        periodo_str = funcao['periodo_formatado']
                        print(f"    Função {idx + 1} período: {periodo_str}")
                        
                        if ' a ' in periodo_str:
                            partes = periodo_str.split(' a ')
                            if len(partes) >= 2:
                                dt_ini = partes[0].strip()
                                dt_fim = partes[1].strip()
                                
                                if dt_ini:
                                    datas_iniciais.append(dt_ini)
                                if dt_fim and dt_fim.lower() != 'atual':
                                    datas_finais.append(dt_fim)
                    
                    # Verificar campos individuais
                    if 'dt_inicial' in funcao and funcao['dt_inicial']:
                        datas_iniciais.append(funcao['dt_inicial'])
                    if 'dt_final' in funcao and funcao['dt_final']:
                        datas_finais.append(funcao['dt_final'])
            
            # Calcular período consolidado
            if datas_iniciais:
                print(f"  - Datas iniciais: {datas_iniciais}")
                print(f"  - Datas finais: {datas_finais}")
                
                # Converter para datetime para encontrar min/max
                datas_ini_dt = []
                for data_str in datas_iniciais:
                    try:
                        dt = datetime.strptime(data_str, '%d/%m/%Y')
                        datas_ini_dt.append(dt)
                    except:
                        continue
                
                datas_fim_dt = []
                for data_str in datas_finais:
                    if data_str and data_str.lower() != 'atual':
                        try:
                            dt = datetime.strptime(data_str, '%d/%m/%Y')
                            datas_fim_dt.append(dt)
                        except:
                            continue
                
                if datas_ini_dt:
                    data_inicio_min = min(datas_ini_dt).strftime('%d/%m/%Y')
                    
                    if datas_fim_dt:
                        data_final_max = max(datas_fim_dt).strftime('%d/%m/%Y')
                        periodo_final = f"{data_inicio_min} a {data_final_max}"
                    else:
                        periodo_final = f"{data_inicio_min} a Atual"
                    
                    print(f"   Período consolidado do MDL: {periodo_final}")
                    return periodo_final
        
        #    FALLBACK: usar período do vínculo original (última opção)
        periodo_fallback = vinculo.get('periodo', 'Período não definido')
        print(f"Usando fallback: {periodo_fallback}")
        return periodo_fallback
        
    except Exception as e:
        print(f"   Erro ao calcular período: {str(e)}")
        return 'Período não definido'

#    ATUALIZAR SERVICE PRINCIPAL
def criar_declaracao_service(dados_declaracao, nome_usuario_logado=None):
    """
    Service atualizado com novo template de tempo de serviço
    """
    try:
        print(f"   === CRIANDO DECLARAÇÃO DE TEMPO DE SERVIÇO ===")
        
        info_gerais = dados_declaracao.get('informacoes_gerais', {})
        id_unidade = info_gerais.get('id_unidade')
        numero_processo = info_gerais.get('numero_processo')
        
        print(f"   ID Unidade: {id_unidade}")
        print(f"   Processo: {numero_processo}")
        
        #    GERAR CORPO COM NOVO TEMPLATE DE TEMPO DE SERVIÇO
        corpo_texto = gerar_corpo_declaracao_tempo_servico(dados_declaracao)
        print(f"   Corpo gerado: {len(corpo_texto)} caracteres")
        
        #    INSERIR NO SEI
        resultado = inserir_declaracao_sei(
            id_unidade=str(id_unidade),
            numero_processo=str(numero_processo),
            corpo_texto=corpo_texto,
            nome_usuario_logado=nome_usuario_logado,
            dados_declaracao=dados_declaracao
        )
        
        print(f"   Declaração criada com sucesso!")
        
        return {
            'status': 'success',
            'id_documento': resultado.get('id_documento'),
            'numero_documento': resultado.get('numero_documento'),
            'dados_processados': {
                'nome': info_gerais.get('nome_servidor'),
                'cpf': info_gerais.get('cpf'),
                'processo': numero_processo,
                'id_unidade': id_unidade,
                'total_vinculos': dados_declaracao.get('total_vinculos', 0),
                'numero_documento': resultado.get('numero_documento')
            }
        }
        
    except Exception as e:
        print(f"   Erro: {str(e)}")
        raise Exception(f"Erro ao criar declaração: {str(e)}")