# Imports padrão
import os
import logging
import calendar
import locale
import time
from datetime import datetime, timezone
from dateutil import parser

# Imports de terceiro
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Imports locais
from app.config.requests import requests_session
from app.utils.selenium_utils import iniciar_chrome, switch_to_frame, click, find
from app.utils.sei_utils import realizar_login, buscar_processo, substituir_todos, trocar_unidade, reabrir_processo, incluir_documento, salvar_documento, link_documento, verificar_por_aviso
from app.utils.log_utils import registrar_log
from app.utils.exceptions import ErroBuscarProcessoSei, ErroRealizarLoginSei, ErroTrocarUnidadeSei, ErroReabrirProcessoSei, ErroIncluirDocumentoSei, ErroLinkDocumentoSei

def gerar_concessao(data):
    """
    Função para gerar pareceres técnicos com base nos dados fornecidos.
    """
    try:
        # Define a localidade para português do Brasil
        locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')

        # Variável do dia atual
        hoje = datetime.now()
        mes = hoje.month
        ano = hoje.year
        dia = hoje.day
        
        # Se dia for maior que 24 leva em consideração a referência do prox mês
        if dia >= 20:
            if mes == 12:
                # Tratativa para aumentar o ano
                mes = 1
                ano += 1
            
            mes += 1

        # Define o nome do mês 
        mes = calendar.month_name[mes]

        # Inicia a instânia do driver
        with iniciar_chrome() as driver:
            
            # Realiza o login no sei
            realizar_login(driver)

            # Aguarda um momento
            time.sleep(2)
            
            # Fecha o aviso e tenta novamente
            verificar_por_aviso(driver)

            # Verifica a unidade e se necessário faz a troca
            trocar_unidade(driver, "SEDUC/SUPVF-12482")

            for processo in data["data"]:
                # Inicia a variável
                dateObjReconhecimento = None
                
                try:
                    # Caso já tenha feito passa para o próximo
                    if processo.get('respostaConcessao') and "sucesso" in processo['respostaConcessao']:
                        continue

                    # Define algumas variáveis
                    dateObjConclusao = parser.parse(processo['dataConclusaoGraduacao']) # Converte a data que vem da requisição

                    # Verifica o tipo do diploma
                    if processo['tipoDiploma'] == 'estrangeiro':
                        estrangeiro = True
                        dateObjReconhecimento = parser.parse(processo['dataReconhecimentoGraduacao'])

                    # Verifica a porcentagem para definir valores
                    if processo['porcentagem'] == '40%':
                        titulo = 'mestrado'
                        titulo2 = 'MESTRADO'
                        porcentagem = "40% (quarenta por cento)"
                    else:
                        titulo = 'Doutorado'
                        titulo2 = 'DOUTORADO'

                        if processo['porcentagem'] == '10%':
                            porcentagem = "10% (dez por cento)"
                        else:
                            porcentagem = "50% (cinquenta por cento)"
                    
                    # Verifica se o tem mais de um vínculo
                    if len(processo['vinculos']) > 1:
                        # Verifica se tem cargos diferentes e define o valor cargo
                        if processo['vinculos'][0]['cargo'] == processo['vinculos'][1]['cargo']:
                            cargo = processo['vinculos'][0]['cargo']
                        else:
                            cargo = processo['vinculos'][0]['cargo'] + " e " + processo['vinculos'][1]['cargo']

                        # Deifine o valor vinculo
                        vinculo = str(processo['vinculos'][0]['vinculo']) + " e " +  str(processo['vinculos'][1]['vinculo'])
                    else:
                        vinculo = processo['vinculos'][0]['vinculo']
                        cargo = processo['vinculos'][0]['cargo']

                    # Faz a busca do processo
                    buscar_processo(driver, processo['processo'])

                    # Verifica se o processo está concluido
                    driver.switch_to.frame("ifrConteudoVisualizacao")
                    driver.switch_to.frame("ifrVisualizacao")
                    if len(driver.find_elements(By.CSS_SELECTOR, "[title='Reabrir Processo']")) == 1:
                        reabrir_processo(driver)

                    # Faz a inclusão do documento
                    documentoConcessao = incluir_documento(driver, "Despacho", "Restrito", hipoteseLegal="Proteção de dados Pessoais (Art. 1º, Capitulo I, da Lei 13.709/2018)", textoPadrao="MODELO_CONCESSAO_GRATIFICACAO_FORMACAO_AVANCADA")

                    # Atualiza o corpo do assunto
                    atualizar_cabecalho(driver, processo, titulo2, dateObjConclusao, dateObjReconhecimento= dateObjReconhecimento if dateObjReconhecimento else None)

                    # Substitui os dados pessoais
                    substituir_todos(driver, "@nome@", processo['nome'])
                    substituir_todos(driver, "@CPF@", processo['cpf'])
                    substituir_todos(driver, "@vinculo@", vinculo)
                    substituir_todos(driver, "@titulo@", titulo)
                    substituir_todos(driver, "@link_requerimento@", processo['documentoRequerimento'])
                    substituir_todos(driver, "@cargo@", cargo)
                    substituir_todos(driver, "@porcentagem@", porcentagem)
                    substituir_todos(driver, "@mes_ref@", mes.encode('latin1').decode('utf-8'))
                    substituir_todos(driver, "@ano_ref@", ano)

                    # Troca a frase contida no documento
                    if processo['porcentagem'] == "10%":
                        substituir_todos(driver, "@", "uma vez que já possui implementado aos proventos atuais, 40% (quarenta por cento), totalizando assim, 50% (cinquenta por cento),")
                    else:
                        substituir_todos(driver, "@", "")
                    
                    # Alteração do frame - Data do Documento
                    elemento = find(driver, (By.CSS_SELECTOR, "[aria-label='Data do Documento']"))
                    elemento.click()

                    # Remove a linha de parágrafo em que contém a data (repetida)
                    elemento.send_keys(Keys.CONTROL, "a")
                    elemento.send_keys(Keys.BACK_SPACE)

                    # Alteração do frame - Nome e cargo/função do servidor
                    elemento = find(driver, (By.CSS_SELECTOR, "[aria-label='Nome e cargo/função do servidor']"))
                    elemento.click()

                    # Remove a linha de parágrafo em que contém o cargo (repetida)
                    elemento.send_keys(Keys.CONTROL, "a")
                    elemento.send_keys(Keys.BACK_SPACE)

                    # Insere o link no documento
                    element = driver.find_element(By.XPATH, "//*[contains(text(), 'Vieram os presentes autos à Gerência de Direitos')]")
                    posicao_palavra_documento = element.text.find("72828123")
                    element.click()
                    element.send_keys(Keys.HOME)
                    for i in range(posicao_palavra_documento):
                        element.send_keys(Keys.ARROW_RIGHT)
                    driver.find_element(By.CSS_SELECTOR, "[data-cke-tooltip-text='Inserir link ou converter texto selecionado para link do SEI! (Ctrl+Shift+L)']").click()

                    # Salva o documento
                    time.sleep(1)
                    element = find(driver, (By.CSS_SELECTOR, "[aria-label='Endereçamento-assunto']"))
                    element.send_keys(Keys.CONTROL, Keys.ALT, "s")
                    time.sleep(2)

                    # Fecha a janela
                    driver.close()
                    
                    # Retorna para a janela anterior
                    driver.switch_to.window(driver.window_handles[0])

                    # Volta para o conteúdo padrão do navegador
                    driver.switch_to.default_content()
                    
                    # Atualiza o registro com o status de sucesso
                    continuar = atualizar_registro(processo['id'], processo['processo'], "Documento gerado com sucesso", documentoConcessao)

                    if not continuar:
                        return {"status": "error", "message": "Erro ao atualizar registro na API"}
                
                except (ErroBuscarProcessoSei, ErroReabrirProcessoSei, ErroLinkDocumentoSei, ErroIncluirDocumentoSei) as e:
                    # Atualiza o registro informando o erro ocorrido
                    atualizar_registro(processo['id'], processo['processo'], str(e))

                    # Continua para o próximo registro
                    continue
                
                except Exception as e:
                    # Atualiza o registro informando o erro ocorrido
                    atualizar_registro(processo['id'], processo['processo'], "Não foi possível gerar documento. Verificar processo e caso necessário gerar novamente.")

                    # Puxa a quantidade de janelas abertas
                    janelas = driver.window_handles

                    # Verifica se tem mais de uma janela aberta
                    if len(janelas) > 1:
                        driver.close()# Fehca a janela aberta 
                        driver.switch_to(driver.window_handles[0]) # Volta para a janela principal
                        driver.switch_to.default_content() # Muda para o conteúdo padrão

                    # Continua para o próximo registro
                    continue

        # Devolve a resposta para o back
        return {"status": "success", "message": "Automação concluida com sucesso!"}
    
    except ErroRealizarLoginSei as e:
        # Devolve a mensagem de erro para o back
        return {"status": "error", "message": str(e)}

    except ErroTrocarUnidadeSei as e:
        # Devolve a mensagem de erro para o back
        return {"status": "error", "message": str(e)}
    


def atualizar_registro(id: str, processo: str, resposta_sei_concessao: str, documentoConcessao: str = None):
    try:
        # Faz a requisição para a API informando a resposta da automação
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/resposta_automacao', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "resposta_sei": resposta_sei_concessao,
            "automacao": "concessao",
            "documentoConcessao": documentoConcessao
        })

        # Pega a resposta da requisição
        data = response.json()
        
        # Verifica se deu certo
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
            return False
        
        # Registra o log 
        if "sucesso" in resposta_sei_concessao:
            registrar_log('info', f'Foi gerado o parecer do processo {processo} de ID {id}.')

        return True
            
    except Exception as e:
        return False

def atualizar_cabecalho(driver: webdriver, processo, titulo2: str, dateObjConclusao, dateObjReconhecimento = None):
    """
    Constroi o copro do assunto baseado n
    """
    # Busca o elemento do corpo
    corpo_assunto = driver.find_element(By.XPATH,"//*[text()='Assunto:']")

    # Clica no elemento
    corpo_assunto.click()

    # Seleciona todo o conteúdo do corpo
    corpo_assunto.send_keys(Keys.CONTROL, "a")

    # Apaga o texto selecionado
    corpo_assunto.send_keys(Keys.BACK_SPACE)

    # Atualiza referência do objeto
    corpo_assunto = driver.find_element(By.CSS_SELECTOR, "[aria-label='Endereçamento-assunto']")

    # Clica no elemento
    corpo_assunto.click()

    # Clica em selecionar estilo e seleciona o estilo desejado
    click(driver, (By.XPATH, "/html/body/div[1]/div[1]/div/div/div[1]/button/span"))
    click(driver, (By.XPATH, "//*[text()='Texto_Justificado_Esp15']"))

    # Preenche o assunto
    corpo_assunto.send_keys("ASSUNTO: GRATIFICAÇÃO DE FORMAÇÃO AVANÇADA")

    # Quebra de linha
    corpo_assunto.send_keys(Keys.ENTER)

    # Preenche o CPF
    corpo_assunto.send_keys(f"CPF: {processo['cpf']}")

    # Quebra de linha
    corpo_assunto.send_keys(Keys.ENTER)

    # Preenche o cargo do primeiro vínculo
    corpo_assunto.send_keys(f"CARGO: {processo['vinculos'][0]['cargo']} - {processo['vinculos'][0]['vinculo']}")
    
    # Quebra de linha
    corpo_assunto.send_keys(Keys.ENTER)
    
    # Preenche a lotacao do primeiro vinculo
    corpo_assunto.send_keys(f"LOTAÇÃO: {processo['vinculos'][0]['unidade']} - SEI: {processo['vinculos'][0]['mdl']}")
    
    # Quebra de linha
    corpo_assunto.send_keys(Keys.ENTER)

    # Verifica se tem necessidade de gerar informações do segundo vinculo
    if len(processo['vinculos']) > 1:
        # Preenche o segundo cargo 
        corpo_assunto.send_keys(f"CARGO SECUNDÁRIO: {processo['vinculos'][1]['cargo']} - {processo['vinculos'][1]['vinculo']}")
        
        # Quebra de linha
        corpo_assunto.send_keys(Keys.ENTER)

        # Preenche a lotação do segundo cargo
        corpo_assunto.send_keys(f"LOTAÇÃO SECUNDÁRIA: {processo['vinculos'][1]['unidade']} - SEI: {processo['vinculos'][1]['mdl']}")

        # Quebra de linha
        corpo_assunto.send_keys(Keys.ENTER)

    # Preenche o campo da instituição
    corpo_assunto.send_keys(f"{titulo2}: {processo['curso'].upper()}")

    # Quebra de linha
    corpo_assunto.send_keys(Keys.ENTER)

    # Preenche a data de conclusão do curso
    corpo_assunto.send_keys(f"DATA DA CONCLUSÃO: {dateObjConclusao.strftime('%d/%m/%Y')}")

    # Quebra de linha
    corpo_assunto.send_keys(Keys.ENTER)

    if dateObjReconhecimento:
        # Preenche a data de conclusão do curso
        corpo_assunto.send_keys(f"DATA DA VALIDAÇÃO: {dateObjReconhecimento.strftime('%d/%m/%Y')}")

        # Quebra de linha
        corpo_assunto.send_keys(Keys.ENTER)