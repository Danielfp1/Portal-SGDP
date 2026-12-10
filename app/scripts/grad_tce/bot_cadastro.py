# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time
import os
import logging
from datetime import datetime, date
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

import pandas as pd
from pathlib import Path
from app.utils.selenium_utils import iniciar_chrome, click, send_keys, click_on_invisible_element, find, select_option, alert_is_present
from selenium.common.exceptions import NoSuchElementException
from selenium import webdriver
from selenium.webdriver.common.by import By


from app.config.config import create_context

def acessar_sistema(driver: webdriver):
    """
    Acessa o sistema do GRAD com as credenciais do Hudson
    """
    try:
        # Acessa o site
        driver.get("https://tcenet.tce.go.gov.br")

        # Insere as credenciais
        send_keys(driver, (By.ID, "txtUsuario"), "RAD_HAMARAU")
        send_keys(driver, (By.ID, "txtSenha"), "8jWiZd03")

        # Clica no botão entrar
        click(driver, (By.ID, "btnEntrar"))


    except Exception as e:
        raise Exception("Erro ao acessar o sistema")

def buscar_candidato(driver: webdriver, texto: str):
    """
    Busca o candidato na tela de cadastro
    """
    try:
         # Clica na lupa
        click(driver, (By.CSS_SELECTOR, "[title='Pesquisar Aprovados']"))

        # Busca pelo nome do candidato
        elemento = find(driver, (), text=texto, exception=False, retries=2)
        if not elemento:
            # Busca pelo nome do candidato na barra de pesquisa
            send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtPesquisa')]"), texto)
            click(driver, (By.XPATH, "//*[contains(@name, 'btnPesquisar')]"))

            # Busca pelo nome do candidato
            elemento = find(driver, (), text=texto, retries=2)

        # Seleciona o candidato
        elemento.click()

    except NoSuchElementException as e:
        click(driver, (By.XPATH, "//*[contains(@name, 'btnCancelar')]"))
        raise Exception("Candidato não encontrado no municipio e disciplina informado")
    except Exception as e:
        raise Exception(f"Erro ao buscar candidato - {str(e)}")
    
def inserir_dados(driver: webdriver, row):
    """
    Função utilizada para inserir os dados do servidor
    
    :param driver: Instância usada para manipular o navegador
    :type driver: webdriver
    :param row: Fonte de todos os dados a serem inseridos
    """
    try:
        # Insere os documentos nos inputs
        time.sleep(1)
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtRG')]"), str(row['RG']))
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtOrgExpedidor')]"), row['ÓRGÃO EMISSOR'])
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtNomeMae')]"), row['NOME MÃE'])
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtNomePai')]"), row['NOME PAI'])
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtFone')]"), str(int(row['TELEFONE'])))
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtEndereco')]"), row['ENDEREÇO'])
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtBairro')]"), row['BAIRRO'])
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtCEP')]"), str(int(row['CEP'])))
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtDataNascimento')]"), row['DT NASCIMENTO'].strftime("%d%m%Y"), check_value=False)
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtDataPosse')]"), posse, check_value=False)
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtEmail')]"), row['E-MAIL'])

        # Seleciona os selects
        select_option(driver, (By.XPATH, "//*[contains(@name, 'dpUF')]"), option_text=row['UF'])
        select_option(driver, (By.XPATH, "//*[contains(@name, 'dpMunicipio')]"), option_text=row['CIDADE RESIDENCIA'])
        # select_option(driver, (By.XPATH, "//*[contains(@name, 'dpEstadoCivil')]"), option_text=row['Cidade']) # Não tem necessidade de preencher (verificar com ida)
        select_option(driver, (By.XPATH, "//*[contains(@name, 'dpAptidao')]"), option_value="A", )
        select_option(driver, (By.XPATH, "//*[contains(@name, 'dpEscolaridade')]"), option_text="SUPERIOR") # Seleciona Superior por padrão (verificar com ida)
        select_option(driver, (By.XPATH, "//*[contains(@name, 'dpNacionalidade')]"), option_text="BRASILEIRO(A)")
        time.sleep(1)

        # Seleciona os checkbox
        if row['Concorre PcD'] == "não":
            click(driver, (By.XPATH, "//*[contains(@id, 'rbDeficiente_1')]"))
            time.sleep(1)
        else:
            click(driver, (By.XPATH, "//*[contains(@id, 'rbDeficiente_0')]"))
            time.sleep(1)

        if row['SEXO'] == "M":
            click(driver, (By.XPATH, "//*[contains(@id, 'rbSexo_0')]"))
            time.sleep(1)
            click(driver, (By.XPATH, "//*[contains(@id, 'rbServicoMilitar_0')]")) # Sim
            time.sleep(1)
        else:
            click(driver, (By.XPATH, "//*[contains(@id, 'rbSexo_1')]"))
            time.sleep(1)
            click(driver, (By.XPATH, "//*[contains(@id, 'rbServicoMilitar_1')]")) # Não
            time.sleep(1)

        click(driver, (By.XPATH, "//*[contains(@id, 'rbAcumulacao_1')]")) # Não
        time.sleep(1)
        click(driver, (By.XPATH, "//*[contains(@id, 'rbQuitacaoEleitoral_0')]")) # Sim
        time.sleep(1)
        click(driver, (By.XPATH, "//*[contains(@id, 'rbSubJudice_1')]")) # Não
        time.sleep(1)
        click(driver, (By.XPATH, "//*[contains(@id, 'rbDeclaracaoBens_0')]")) # Sim (verificar com ida)
        time.sleep(1)
        click(driver, (By.XPATH, "//*[contains(@id, 'rbSubJudice_1')]")) # Não
        time.sleep(1)
        click(driver, (By.XPATH, "//*[contains(@id, 'rbNegro_1')]")) # Não
        time.sleep(1)
    except Exception as e:
        raise Exception(f"Erro ao inserir os dados do servidor - {str(e)}")
def formatar_naturalidade(string: str):
    """
    Formata a string para retornar somente o municipio e o df
    
    :param string: Muncipio junto com o DF 
    :type string: str
    """
    try:
        uf = None
        if "/" in string:
            separacao = string.split("/")
            cidade = separacao[0][:-1] if separacao[0][-1] == " " else separacao[0]
            uf = separacao[1].replace(" ", "")
        elif "-" in string:
            separacao = string.split("-")
            cidade = separacao[0][:-1] if separacao[0][-1] == " " else separacao[0]
            uf = separacao[1].replace(" ", "")
        else:
            cidade = string
        
        return cidade, uf
        
    except Exception as e:
        pass

def buscar_naturalidade(driver: webdriver, municipio: str):
    """
    Busca a naturalidade na tela de cadastro

    driver: Instância usada para manipular o navegador
    type driver: webdriver
    municipio: Texto do município que será buscado
    """
    try:
        cidade, uf = formatar_naturalidade(municipio)

        # Seleciona a naturalidade
        click(driver, (By.XPATH, "//*[contains(@name, 'btnPesquisaNaturalidade')]"))
        send_keys(driver, (By.XPATH, "//*[contains(@name, 'txtPesquisa')]"), cidade)
        click(driver, (By.XPATH, "//*[contains(@name, 'btnPesquisar')]"))
        time.sleep(2)

        rows = driver.find_elements(By.XPATH, "//table[contains(@id,'GridView')]//tr")

        if uf:
            for r in rows:
                if cidade.lower() in r.text.lower() and uf in r.text.lower():
                    r.click()
                    return
        
        for r in rows:
            if cidade.lower() in r.text.lower():
                r.click()
                return

        raise NoSuchElementException

    except NoSuchElementException as e:
        click(driver, (By.XPATH, "//*[contains(@name, 'btnCancelar')]"))
        raise Exception("Cidade não encontrada na pesquisa de naturalidade")
    except Exception as e:
        raise Exception(f"Erro ao buscar naturalidade - {str(e)}")
    
def selecionar_documento_nomeacao(driver: webdriver, turma: str):
    """
    Função utilizada para selecionar o documento de nomeação do servidor
    
    :param driver: Instância usada para manipular o navegador
    :type driver: webdriver
    :param texto_documento: Texto que será usado para encontrar o elemento
    :type texto_documento: str
    """
    try:
        if turma == "TURMA 1":
            texto_documento = '07/01/2026'
        elif turma == "TURMA 2":
            texto_documento = '04/02/2026'
        else:
            texto_documento = '02/03/2026'

        time.sleep(0.5)
        elemento = find(driver, (By.XPATH, f"//ul[contains(@id,'dpDocumentoNomeacao_OptionList')]//li[contains(normalize-space(.), '{texto_documento}')]"))
        time.sleep(1)
        if elemento:
            # Abre a div com a lista de opções
            click(driver, (By.XPATH, "//*[contains(@id, 'dpDocumentoNomeacao_Button')]"))
            time.sleep(1)
            
            # Seleciona o DOE
            elemento.click()
            time.sleep(2)
        else:
            pass
    except NoSuchElementException:
        raise("Documento de nomeação não encontrado")
    except Exception as e:
        raise Exception(f"Erro ao selecionar documento de nomeação - {str(e)}")

def buscar_municipio_disciplina(driver: webdriver, municipio: str, cargo: str):
    """
    Função utilizada para encontrar a região e disciplina do servidor
    
    :param driver: Instância do driver
    :type driver: webdriver
    :param municipio: Municipio utilizado na busca
    :type municipio: str
    :param cargo: Cargo utilizado na busca
    :type cargo: str
    """
    try:
        # Seleciona a cidade e disciplina do candidato
        # click(driver, (By.XPATH, f"//tr[td[4][contains(normalize-space(), '{cargo}')] and td[5][contains(normalize-space(), '{municipio}')]]/td[1]"))
        click(driver, (By.XPATH, f"//tr[td[4][normalize-space() = '{cargo}'] and td[5][normalize-space() = '{municipio}']]/td[1]"))
    
    except Exception as e:
        raise NoSuchElementException("Não foi possivel encontrar localidade do servidor")
    
if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()
    with app.app_context():

        # Pega o resultado da automação e inicia um df
        arquivo_resultado = rf"Z:\SUPGDP\SISTEMA_SGDP\GRAD\CADASTRO\LISTA4_TURMA1\automacao.xlsx"
        df_resultado = pd.read_excel(arquivo_resultado)
        
        # Filtra pelos registros que ainda precisam ser automatizados
        # df_resultado = df_resultado[df_resultado['cadastro'].isna() | df_resultado['cadastro'] == '' | ~df_resultado.str['cadastro'].str.contains('sucesso', case=False, na=False)]
        df_sucesso = df_resultado[df_resultado['cadastro'].str.contains('sucesso', case=False, na=False)]
        # df_erro = df_resultado[df_resultado['cadastro'].str.contains(' Não foi possivel encontrar localidade do servidor', case=False, na=False)]

        # Define o caminho do arquivo que será percorrido e inicia um df
        arquivo = r"C:\Users\06343161171\Desktop\CONTROLE_CADASTRO_POSSE.xlsx"
        df_servidores = pd.read_excel(arquivo, "SEGUNDA REMESSA")

        # FLitra o DF pelos servidores que já estão pronto para ser cadastrados
        df_servidores = df_servidores[(df_servidores['PRONTO'] == 'Sim') & (~df_servidores['STATUS ANEXO'].str.contains('sucesso', case=False, na=False)) & (~df_servidores['STATUS CADASTRO'].str.contains('sucesso', case=False, na=False))]

        # Mantém todos o servidores que ainda não foram cadastrados
        df_a_cadastrar = df_servidores[~df_servidores['CPF'].isin(df_sucesso['cpf'])]
        # df_a_cadastrar = df_servidores[df_servidores['CPF'].isin(df_erro['cpf'])]
        
        if len(df_a_cadastrar) > 0:
            logging.info(f"Foram encontrados {len(df_a_cadastrar)} servidores a serem cadastrados")

            # Inicia o driver
            driver = iniciar_chrome(headless=False)
            
            # Acessa o sistema
            acessar_sistema(driver)

            # Acessa o registro de adimissões
            click(driver, (By.CSS_SELECTOR, '[title="Grad - Registro de Admissões"]'))

            # Clica em manter adimissão
            click_on_invisible_element(driver, (By.XPATH, '//a[text()="  Manter Admissão  "]'))

            # Acessa a opção do menu
            click(driver, (By.XPATH, "//input[@value='Pesquisar']"))

            # Acessa o edital que buscamos
            click(driver, (By.XPATH, "//tr[td[normalize-space()='7/2022']]/td[1]"))
            
            contador = 0
            logging.info(f"Iniciando cadastramento de servidores")
            for index, row in df_a_cadastrar.iterrows():
                contador += 1
                # Mensagem de feedback
                logging.info(f"Iniciando cadastro do servidor {contador}/{len(df_a_cadastrar)}")    
                
                posse = str(row['DATA POSSE']).split(" ")[0]
                posse = posse.split("-")
                posse = f"{posse[2]}{posse[1]}{posse[0]}"
                cpf_sem_ponto = str(row['CPF']).zfill(11)

                try:
                    if not(df_resultado['cpf'] == row['CPF']).any():
                        # Cria uma linha com para inserir os dados do servidor  
                        df_resultado.loc[len(df_resultado), ['cpf','cadastro']] = [row['CPF'], "A inserir"]
                    
                    # Busca o cargo e municipio do candidato
                    # cargo = str(row['Cargo Grad']).replace('PROFESSOR DE ', "")
                    cargo = str(row['Cargo Grad'])

                    # Busca o municipio do candidato
                    municipio = str(row['Cidade Grad'])

                    # Seleciona a cidade e disciplina do candidato
                    buscar_municipio_disciplina(driver, municipio, cargo)

                    # Busca o candidato pelo nome
                    logging.info(row['NOME CANDIDATO'])
                    # buscar_candidato(driver, cpf_sem_ponto)
                    buscar_candidato(driver, row['NOME CANDIDATO'])
                    
                    # Insere os dados do servidor
                    inserir_dados(driver, row)
                    
                    # Insere a naturalidade 
                    buscar_naturalidade(driver,  row['Naturalidade'])

                    # Seleciona o Documento de nomeação
                    selecionar_documento_nomeacao(driver, row['TURMA'])

                    # Salva o cadastro
                    click(driver, (By.XPATH, "//*[contains(@name, 'btnGravar')]"))
                    time.sleep(2)

                    # Verifica a presença de alerta
                    if not alert_is_present(driver):
                        raise Exception("Erro ao cadastrar servidor")
                    
                    # Pega a resposta do cadastro
                    alert = driver.switch_to.alert
                    resp = alert.text
                    alert.dismiss()
                    
                    # Salva a resposta 
                    df_resultado.loc[df_resultado['cpf'] == row['CPF'], 'cadastro'] = resp

                    # Clica em "retornar"
                    click(driver, (By.XPATH, "//*[contains(@name, 'btnRetornar')]"))

                    df_resultado.to_excel(arquivo_resultado, index=False)

                except NoSuchElementException as e:
                    # Busca o servidor no arquivo e altera o log informando o erro
                    df_resultado.loc[df_resultado['cpf'] == row['CPF'], 'cadastro'] = f"{str(e).split(";")[0].split(":")[1]}"

                    logging.info(str(e).split(";")[0].split(":")[1])

                    df_resultado.to_excel(arquivo_resultado, index=False)
                    continue

                except Exception as e:
                    # Busca o servidor no arquivo e altera o log informando o erro
                    df_resultado.loc[df_resultado['cpf'] == row['CPF'], 'cadastro'] = f"{str(e)}"
                    
                    # Clica em "retornar"
                    click(driver, (By.XPATH, "//*[contains(@name, 'btnRetornar')]"))

                    logging.info(str(e))

                    df_resultado.to_excel(arquivo_resultado, index=False)
                    continue
                
            df_resultado.to_excel(arquivo_resultado, index=False)
           
            driver.quit()

            logging.info(f"Execução de script finalizado.")