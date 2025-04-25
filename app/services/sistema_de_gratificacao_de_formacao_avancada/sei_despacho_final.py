# Imports padrão
import os
import logging
import calendar
import locale
import time
from datetime import datetime, timezone
from dateutil import parser
from pathlib import Path

# Imports de terceiro
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains

# Imports locais
from app.config.requests import requests_session
from app.utils.formatacoes_utils import formatar_data_referencia
from app.utils.selenium_utils import iniciar_chrome, switch_to_frame, click, find, click_on_invisible_element
from app.utils.sei_utils import anexar_pdf, realizar_login_with_credentials, buscar_processo, trocar_unidade, reabrir_processo, incluir_documento, salvar_documento, link_documento, verificar_por_aviso, assinar_documento, enviar_processo, send_keys_negrito, inserir_evento_sei, salvar_documento_pdf
from app.utils.log_utils import registrar_log
from app.utils.exceptions import ErroAnexarDocumento, ErroBuscarProcessoSei, ErroRealizarLoginSei, ErroTirarPrintContracheque, ErroTrocarUnidadeSei, ErroReabrirProcessoSei, ErroIncluirDocumentoSei, ErroLinkDocumentoSei
from app.services.sistema_de_gratificacao_de_formacao_avancada.print_contracheque import tirar_print

def gerar_despacho_sei(data):
    """
    Função para gerar despachos finais SEI com base nos dados fornecidos.
    """
    try:
        # Caminha para salvar o os documentos e prints
        caminho = r"Z:\SUPGDP\SISTEMA_SGDP\GRAT_FORMACAO_AVANCADA"   

        # Define a localidade para português do Brasil
        locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')

        # Inicia a lista de unidades
        unidades = []

        # Variável do dia atual
        hoje = datetime.now()
        mes = hoje.month
        ano = hoje.year
        dia = hoje.day
        
        # Define o titulo do criador do documento
        cargo_sei = "Superintendente de Gestão e Desenvolvimento de Pessoas"

        # Se dia for maior que 24 leva em consideração a referência do prox mês
        if dia >= 24:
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
            realizar_login_with_credentials(driver, os.getenv("USUARIO_SEI_SUPERINTENDENTE_SGDP"), os.getenv("SENHA_SEI_SUPERINTENDENTE_SGDP"))

            # Aguarda um momento
            time.sleep(2)
            
            # Fecha o aviso e tenta novamente
            verificar_por_aviso(driver)

            # Verifica a unidade e se necessário faz a troca
            if not driver.find_element(By.ID, "lnkInfraUnidade").get_attribute("textContent") == "SEDUC/SGDP-15916":
                trocar_unidade(driver, "SEDUC/SGDP-15916")

            for processo in data["data"]:
                # Inicia a variável
                dateObjReconhecimento = None
                
                # Controle dos prints
                tirarPrint = False
                vinculosPrint = []

                try:
                    # Caso já tenha feito passa para o próximo
                    if processo.get('respostaComunicado') and "sucesso" in processo['respostaComunicado']:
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
                        porcentagem = "40% (quarenta por cento)"
                    else:
                        titulo = 'Doutorado'
                        porcentagem = "50% (cinquenta por cento)"
                    
                    # Verifica se o tem mais de um vínculo
                    if len(processo['vinculos']) > 1:
                        # Verifica se tem cargos diferentes e define o valor cargo
                        if processo['vinculos'][0]['cargo'] == processo['vinculos'][1]['cargo']:
                            cargo = processo['vinculos'][0]['cargo']
                        else:
                            cargo = processo['vinculos'][0]['cargo'] + " e " + processo['vinculos'][1]['cargo']

                        # Define o valor vinculo
                        vinculo = str(processo['vinculos'][0]['vinculo']) + " e " +  str(processo['vinculos'][1]['vinculo'])
                        unidades = [f'{processo['vinculos'][0]['mdl_superior']}', f'{processo['vinculos'][1]['mdl_superior']}']
                    else:
                        vinculo = processo['vinculos'][0]['vinculo']
                        cargo = processo['vinculos'][0]['cargo']
                        mdl_superior = [f'{processo['vinculos'][0]['mdl_superior']}']

                    # Faz a busca do processo
                    buscar_processo(driver, processo['processo'])

                    # Muda de frame
                    driver.switch_to.frame("ifrConteudoVisualizacao")

                    # Verifica se o processo está concluido
                    if len(driver.find_elements(By.CSS_SELECTOR, "[title='Reabrir Processo']")) == 1:
                        reabrir_processo(driver)
                    
                    # Percorre os vinculos
                    for vinculo in processo['vinculos']:

                        # Verifica se já possui o print para fazer a inclusão na arvore
                        if not os.path.exists(Path(rf"{caminho}\CONTRACHEQUES\{processo['referenciaPagamento']}\{processo['nome']}_{vinculo['vinculo']}.jpeg")):
                            # Adiciona o vinculo na lista
                            vinculosPrint.append({'nome': processo['nome'], 'cpf': processo['cpf'], 'vinculo': vinculo['vinculo'], 'ref_pagamento': processo['referenciaPagamento']})
                            tirarPrint = True

                    # Verifica se tem necessidade de tirar o print
                    if(tirarPrint): 
                        tirar_print(vinculosPrint)

                    for vinculo in processo['vinculos']:
                        # Recebe o mês de referência formatado
                        mes_ref = formatar_data_referencia(processo['referenciaPagamento'])
                        
                        # Insere os contracheques na arvore
                        anexar_pdf(driver, rf"{caminho}\CONTRACHEQUES\{processo['referenciaPagamento']}\{processo['nome']}_{vinculo['vinculo']}.jpeg", "Print", f"Contracheque ou Holerite - {vinculo['vinculo']} - {mes_ref}")

                    # Busca o link do documento na arvore do processo
                    link_requerimento = link_documento(driver, processo['documentoRequerimento'])
                    
                    # Cria o elemento link
                    linkDocumento = f'<span contenteditable="false" data-cke-linksei="1" style="text-indent:0px;"><a id="lnkSei{link_requerimento}"class="ancora_sei" style="text-indent:0px;">{processo['documentoRequerimento']}</a></span>'
                                    
                    # Faz a inclusão do documento
                    despachoComunicado = incluir_documento(driver, "Despacho", "Restrito", hipoteseLegal="Proteção de dados Pessoais (Art. 1º, Capitulo I, da Lei 13.709/2018)", textoPadrao="MODELO DESPACHO GRATIFICAÇÃO FORMAÇÃO AVANÇADA")
                    # despachoComunicado = incluir_documento(driver, "Despacho", "Restrito", hipoteseLegal="Proteção de dados Pessoais (Art. 1º, Capitulo I, da Lei 13.709/2018)")

                    # Retorna para a janela anterior
                    driver.switch_to.window(driver.window_handles[-1])
                    
                    # Atualiza o corpo do assunto
                    atualizar_cabecalho(driver)
                    
                    # Troca as informações do documento
                    atualizar_corpo_doc(driver, processo, cargo, titulo, porcentagem, mes_ref)
                    
                    # Alteração do frame - Data do Documento
                    elemento = find(driver, (By.CSS_SELECTOR, "[aria-label='Data do Documento']"))
                    elemento.click()

                    # Remove a linha de parágrafo em que contém a data (repetida)
                    elemento.send_keys(Keys.CONTROL, "a")
                    elemento.send_keys(Keys.BACK_SPACE)

                    # Altera a função do usuário no documento
                    ataulizar_funcao_doc(driver, cargo_sei)
                    
                    # Salva o documento
                    salvar_documento(driver)

                    # Fecha a janela
                    driver.close()
                    
                    # Retorna para a janela anterior
                    driver.switch_to.window(driver.window_handles[0])

                    # Volta para o conteúdo padrão do navegador
                    driver.switch_to.default_content()
                    
                    # Assina o documento
                    assinar_documento(driver, "Superintendente", os.getenv("USUARIO_SEI_SUPERINTENDENTE_SGDP"), os.getenv("SENHA_SEI_SUPERINTENDENTE_SGDP"))

                    # Define o caminho que será armazenado os despachos
                    caminhoDespachos = os.path.join(caminho, "DESPACHOS", processo['referenciaPagamento'])

                    # Verifica e cria o diretório se não existir
                    os.makedirs(caminhoDespachos, exist_ok=True)

                    # Salva o PDF de concessão na devida pasta
                    salvar_documento_pdf(driver, processo['documentoConcessao'], rf"{caminhoDespachos}\{processo['nome']}_{processo['cpf']}.pdf")

                    # Encaminha para a unidade superior e as seguintes:
                    unidades.append('SEDUC/SUCA-06627')
                    unidades.append('SEDUC/GEFOP-11159')
                    unidades.append(f"{processo['vinculos'][0]['mdl_superior']:05}")
                    enviar_processo(driver, unidades)                    

                    # Atualiza o registro com o status de sucesso
                    continuar = atualizar_registro(processo['id'], processo['processo'], "Documento gerado com sucesso")

                    if not continuar:
                        return {"status": "error", "message": "Erro ao atualizar registro na API"}
                
                except (ErroBuscarProcessoSei, ErroReabrirProcessoSei, ErroLinkDocumentoSei, ErroIncluirDocumentoSei, ErroTirarPrintContracheque, ErroAnexarDocumento) as e:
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
                        driver.switch_to.window(driver.window_handles[0]) # Volta para a janela principal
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
    


def atualizar_registro(id: str, processo: str, resposta_comunicado: str):
    try:
        # Faz a requisição para a API informando a resposta da automação
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/resposta_automacao', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "resposta_sei": resposta_comunicado,
            "automacao": "comunicado"
        })

        # Pega a resposta da requisição
        data = response.json()
        
        # Verifica se deu certo
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
            return False
        
        # Registra o log
        if "sucesso" in resposta_comunicado:
            registrar_log('info', f'Foi gerado o parecer do processo {processo} de ID {id}.')

        return True
            
    except Exception as e:
        return False

def atualizar_cabecalho(driver: webdriver):
    """
    Constroi o copro do assunto baseado nos dados
    """
    # define o elemento
    element = find(driver, (By.CSS_SELECTOR, "[aria-label='Endereçamento-assunto']"))

    # Clica no elemento
    element.click()

    # Seleciona todo o conteúdo e apaga
    element.send_keys(Keys.CONTROL, "a")
    element.send_keys(Keys.BACK_SPACE)

    # Preenche o assunto
    element.send_keys("Assunto: Gratificação de Formação Avançada")

def atualizar_corpo_doc(driver: webdriver, processo, cargo, titulo, porcentagem, mes_ref):

    # define o elemento
    element = find(driver, (By.CSS_SELECTOR, "[aria-label='Corpo do Texto']"))

    # Clica no elemento
    element.click()
    
    # Seleciona e apaga o conteudo da div
    element.send_keys(Keys.CONTROL, "a")
    element.send_keys(Keys.BACK_SPACE)

    # Começa a criar o parágrafo
    element.send_keys("Tratam-se os autos em que o (a) servidor (a) ")

    send_keys_negrito(element, processo['nome'])

    element.send_keys(", CPF n.º ")

    send_keys_negrito(element, processo['cpf'])

    element.send_keys(", ocupante de cargo efetivo de ")

    send_keys_negrito(element, cargo)

    element.send_keys(", solicita por meio de requerimento e demais documentos a concessão da Gratificação de Formação Avançada em seu(s) vínculo(s).")

    element.send_keys(Keys.ENTER)
    
    element.send_keys("Ante o exposto, e após o atendimento ao teor do Despacho ")

    inserir_evento_sei(driver, processo['documentoRequerimento'])
    
    element.send_keys(", no qual concede  a(o)  servidor(a) em epígrafe, Gratificação de Formação Avançada, em nível de ")

    send_keys_negrito(element, titulo)

    element.send_keys(", à razão de ")

    send_keys_negrito(element, porcentagem)

    element.send_keys(", implementado na folha de ")

    send_keys_negrito(element, mes_ref)

    element.send_keys(", encaminhem-se os autos à ")

    send_keys_negrito(element, processo['vinculos'][0]['nome_unidade_superior'])

    element.send_keys(" para cientificar o (a) servidor (a) do deferimento de sua solicitação.")

    element.send_keys(Keys.ENTER)

    element.send_keys("Após ciente, concluam-se os autos na unidade.")

    element.send_keys(Keys.ENTER)
    element.send_keys(Keys.ENTER)

    click(driver, (By.XPATH, "/html/body/div[1]/div[1]/div/div/div[1]/button/span"))
    click_on_invisible_element(driver, (By.XPATH, "//button[.//span[text()='Texto_Alinhado_Esquerda']]"))
    
    element.send_keys("Ciente: _______________________________________________________.")
    
    element.send_keys(Keys.ENTER)
    
    element.send_keys("Data: ________/________/__________.")

def ataulizar_funcao_doc(driver: webdriver, cargo_sei):
    # Simula o atalho do localizar e substituir
    actions = ActionChains(driver)
    actions.key_down(Keys.CONTROL).send_keys("f").key_up(Keys.CONTROL).perform()

    actions.send_keys("[Cargo/função do usuário]").pause(1).send_keys(Keys.ENTER).perform()

    input = driver.find_element(By.XPATH, "/html/body/div[1]/div[1]/div/div/div[3]/div/form/fieldset[2]/div[1]/div[1]/input")
    botao = driver.find_element(By.XPATH, "/html/body/div[1]/div[1]/div/div/div[3]/div/form/fieldset[2]/button[1]")

    actions.send_keys_to_element(input, cargo_sei).click(botao).pause(1).send_keys(Keys.ESCAPE).perform()