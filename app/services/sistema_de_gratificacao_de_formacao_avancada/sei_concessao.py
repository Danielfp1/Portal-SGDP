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

# Imports locais
from app.config.requests import requests_session
from app.utils.selenium_utils import iniciar_chrome, switch_to_frame, click
from app.utils.sei_utils import realizar_login, buscar_processo, trocar_unidade, reabrir_processo, incluir_documento, salvar_documento, link_documento, verificar_por_aviso
from app.utils.log_utils import registrar_log
from app.utils.exceptions import ErroBuscarProcessoSei, ErroRealizarLoginSei, ErroTrocarUnidadeSei, ErroReabrirProcessoSei, ErroIncluirDocumentoSei, ErroSalvarDocumentoSei, ErroLinkDocumentoSei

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
            realizar_login(driver)

            # Aguarda um momento
            time.sleep(2)
            
            # Fecha o aviso e tenta novamente
            verificar_por_aviso(driver)

            # Verifica a unidade e se necessário faz a troca
            if not driver.find_element(By.XPATH, "/html/body/div[1]/nav/div/div[3]/div[2]/div[3]/div/a").text == "SEDUC/SUPVF-12482":
                trocar_unidade(driver, "SEDUC/SUPVF-12482")
            
            # Verifica a unidade e se necessário faz a troca
            if not driver.find_element(By.XPATH, "/html/body/div[1]/nav/div/div[3]/div[2]/div[3]/div/a").text == "SEDUC/SUPVF-12482":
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
                    
                    # Muda de frame
                    driver.switch_to.frame("ifrVisualizacao")

                    # Verifica se o processo está concluido
                    if len(driver.find_elements(By.CSS_SELECTOR, "[title='Reabrir Processo']")) == 1:
                        reabrir_processo(driver)

                    # Busca o link do documento na arvore do processo
                    link_requerimento = link_documento(driver, processo['documentoRequerimento'])
                    
                    # Cria o elemento link
                    linkDocumento = f'<span contenteditable="false" data-cke-linksei="1" style="text-indent:0px;"><a id="lnkSei{link_requerimento}"class="ancora_sei" style="text-indent:0px;">{processo['documentoRequerimento']}</a></span>'
                                    
                    # Faz a inclusão do documento
                    documentoConcessao = incluir_documento(driver, "Despacho", "Restrito", hipoteseLegal="Proteção de dados Pessoais (Art. 1º, Capitulo I, da Lei 13.709/2018)", textoPadrao="MODELO_CONCESSAO_GRATIFICACAO_FORMACAO_AVANCADA")

                    # Retorna para a janela anterior
                    driver.switch_to.window(driver.window_handles[-1])

                    # Alteração do primeiro frame - Assunto
                    switch_to_frame(driver, (By.CSS_SELECTOR, "[title='Endereçamento-assunto']"))
                    
                    # Atualiza o corpo do assunto
                    atualizar_cabecalho(driver, processo, titulo2, dateObjConclusao, dateObjReconhecimento= dateObjReconhecimento if dateObjReconhecimento else None)

                    # Volta para o conteúdo default
                    driver.switch_to.default_content()

                    # Alteração do frame principal - Corpo do texto
                    switch_to_frame(driver, (By.CSS_SELECTOR, "[title='Corpo do Texto']"))
                    
                    # Troca as informações do documento
                    html_script = f"""
                        var htmlContent = document.body.innerHTML;
                        htmlContent = htmlContent.replace(/@nome@/g, '{processo['nome']}');
                        htmlContent = htmlContent.replace(/@cpf@/g, '{processo['cpf']}');
                        htmlContent = htmlContent.replace(/@vinculo@/g, '{vinculo}');
                        htmlContent = htmlContent.replace(/@titulo@/g, '{titulo}');
                        htmlContent = htmlContent.replace(/@cargo@/g, '{cargo}');
                        htmlContent = htmlContent.replace(/@link_requerimento@/g, '{linkDocumento}');
                        htmlContent = htmlContent.replace(/@porcentagem@/g, '{porcentagem}');
                        htmlContent = htmlContent.replace(/@mes_ref@/g, '{mes.encode('latin1').decode('utf-8')}');
                        htmlContent = htmlContent.replace(/@ano_ref@/g, '{ano}');
                        document.body.innerHTML = htmlContent;
                    """
                    # Executa a troca
                    driver.execute_script(html_script)

                    # Troca a frase contida no documento
                    if processo['porcentagem'] == "10%":
                        # Troca as informações do documento
                        html_script = """
                            var htmlContent = document.body.innerHTML;
                            htmlContent = htmlContent.replace(/@/g, 'uma vez que já possui implementado aos proventos atuais, 40% (quarenta por cento), totalizando assim, 50% (cinquenta por cento),');
                            document.body.innerHTML = htmlContent;
                        """
                    else:
                         # Troca as informações do documento
                        html_script = """
                            var htmlContent = document.body.innerHTML;
                            htmlContent = htmlContent.replace(/@/g, '');
                            document.body.innerHTML = htmlContent;
                        """
                    # Executa a troca
                    driver.execute_script(html_script)


                    # Volta para o conteúdo default
                    driver.switch_to.default_content()

                    # Alteração do frame principal - Data do Documento
                    switch_to_frame(driver, (By.CSS_SELECTOR, "[title='Data do Documento']"))

                    # Remove a linha de parágrafo em que contém a data (repetida)
                    html_script = """
                        var element = document.querySelector('p.Texto_Justificado_Recuo_Primeira_Linha_Esp_Simples');
                        if (element) {
                            element.remove();
                        }
                    """
                    # Executa a remoção
                    driver.execute_script(html_script)
                    
                    # Volta para o conteúdo default
                    driver.switch_to.default_content()

                    # Alteração do primeiro frame - Assunto
                    switch_to_frame(driver, (By.CSS_SELECTOR, "[title='Nome e cargo/função do servidor']"))
                    
                    # Remove a linha de parágrafo em que contém a data (repetida)
                    html_script = f"""
                            document.querySelectorAll('.Tabela_Texto_Centralizado').forEach(el => el.remove());
                    """
                     # Executa a remoção
                    driver.execute_script(html_script)
                    
                    # Salva o documento
                    salvar_documento(driver)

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
                
                except ErroBuscarProcessoSei as e:
                    # Atualiza o registro informando o erro ocorrido
                    atualizar_registro(processo['id'], processo['processo'], str(e))

                    # Continua para o próximo registro
                    continue

                except ErroReabrirProcessoSei as e:
                    # Atualiza o registro informando o erro ocorrido
                    atualizar_registro(processo['id'], processo['processo'], str(e))

                    # Continua para o próximo registro
                    continue

                except ErroLinkDocumentoSei as e:
                    # Atualiza o registro informando o erro ocorrido
                    atualizar_registro(processo['id'], processo['processo'], str(e))

                    # Continua para o próximo registro
                    continue
                
                except ErroIncluirDocumentoSei as e:
                    # Atualiza o registro informando o erro ocorrido
                    atualizar_registro(processo['id'], processo['processo'], str(e))
                    
                    # Continua para o próximo registro
                    continue
                
                except ErroSalvarDocumentoSei as e:
                    # Atualiza o registro informando o erro ocorrido
                    atualizar_registro(processo['id'], processo['processo'], str(e))
                    
                    # Puxa a quantidade de janelas abertas
                    janelas = driver.window_handles

                    # Verifica se tem mais de uma janela aberta
                    if len(janelas) > 1:
                        driver.close()# Fehca a janela aberta 
                        driver.switch_to(driver.window_handles[0]) # Volta para a janela principal
                        driver.switch_to.default_content() # Muda para o conteúdo padrão

                    # Continua para o próximo registro
                    continue

                except Exception as e:
                    # Atualiza o registro informando o erro ocorrido
                    atualizar_registro(processo['id'], processo['processo'], "Não foi possível gerar documento. Verificar processo e caso necessário gerar novamente.")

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
    corpo_assunto = driver.find_element(By.XPATH,"/html/body")
    
    # Clica no frame (Endereçamento - Assunto)
    corpo_assunto.click()

    # Seleciona todo o conteúdo do corpo
    corpo_assunto.send_keys(Keys.CONTROL, "a")

    # Apaga o texto selecionado
    corpo_assunto.send_keys(Keys.BACK_SPACE)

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