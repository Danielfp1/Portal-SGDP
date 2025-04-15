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

# Imports locais
from app.config.requests import requests_session
from app.utils.selenium_utils import iniciar_chrome, switch_to_frame, click
from app.utils.sei_utils import realizar_login, buscar_processo, trocar_unidade, reabrir_processo, incluir_documento, salvar_documento, link_documento, verificar_por_aviso, assinar_documento, enviar_processo
from app.utils.log_utils import registrar_log
from app.utils.exceptions import ErroBuscarProcessoSei, ErroRealizarLoginSei, ErroTirarPrintContracheque, ErroTrocarUnidadeSei, ErroReabrirProcessoSei, ErroIncluirDocumentoSei, ErroLinkDocumentoSei
from app.services.sistema_de_gratificacao_de_formacao_avancada.print_contracheque import tirar_print

def gerar_despacho_sei(data):
    """
    Função para gerar despachos finais SEI com base nos dados fornecidos.
    """
    try:
        # Caminha para salvar o os documentos e prints
        caminho = "Z:\SUPGDP\SISTEMA_SGDP\GRAT_FORMACAO_AVANCADA"   

        # Define a localidade para português do Brasil
        locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')

        # Inicia a lista de unidades
        unidades = []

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
            if not driver.find_element(By.XPATH, "/html/body/div[1]/nav/div/div[3]/div[2]/div[3]/div/a").text == "SEDUC/SGDP-15916":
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
                        titulo2 = 'MESTRADO'
                        porcentagem = "40% (quarenta por cento)"
                    else:
                        titulo = 'Doutorado'
                        titulo2 = 'DOUTORADO'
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
                    
                    # Percorre os vinculos
                    for vinculo in processo['vinculos']:
                        # Verifica se já possui o print para fazer a inclusão na arvore
                        if not (Path(f"{caminho}\{processo['referenciaPagamento']}\{processo['nome']}_{vinculo['vinculo']}.png")):
                            # Adiciona o vinculo na lista
                            vinculosPrint.append({'nome': processo['nome'], 'cpf': processo['cpf'], 'vinculo': vinculo['vinculo'], 'ref_pagamento': processo['referenciaPagamento']})
                            tirarPrint = True

                    if(tirarPrint):
                        tirar_print(vinculosPrint)

                    for vinculo in processo['vinculos']:
                        # Chama anexar_pdf()
                        # 
                        # Insere os contracheques na arvore
                        pass

                    # Muda de frame
                    driver.switch_to.default_content()
                    driver.switch_to.frame("ifrVisualizacao")

                    # Verifica se o processo está concluido
                    if len(driver.find_elements(By.CSS_SELECTOR, "[title='Reabrir Processo']")) == 1:
                        reabrir_processo(driver)

                    # Busca o link do documento na arvore do processo
                    link_requerimento = link_documento(driver, processo['documentoRequerimento'])
                    
                    # Cria o elemento link
                    linkDocumento = f'<span contenteditable="false" data-cke-linksei="1" style="text-indent:0px;"><a id="lnkSei{link_requerimento}"class="ancora_sei" style="text-indent:0px;">{processo['documentoRequerimento']}</a></span>'
                                    
                    # Faz a inclusão do documento
                    despachoComunicado = incluir_documento(driver, "Despacho", "Restrito", hipoteseLegal="Proteção de dados Pessoais (Art. 1º, Capitulo I, da Lei 13.709/2018)", textoPadrao="MODELO DESPACHO GRATIFICAÇÃO FORMAÇÃO AVANÇADA")

                    # Retorna para a janela anterior
                    driver.switch_to.window(driver.window_handles[-1])

                    # Alteração do primeiro frame - Assunto
                    switch_to_frame(driver, (By.CSS_SELECTOR, "[title='Endereçamento-assunto']"))
                    
                    # Atualiza o corpo do assunto
                    atualizar_cabecalho(driver)

                    # Volta para o conteúdo default
                    driver.switch_to.default_content()

                    # Alteração do frame principal - Corpo do texto
                    switch_to_frame(driver, (By.CSS_SELECTOR, "[title='Corpo do Texto']"))
                    
                    # Troca as informações do documento
                    html_script = f"""
                        var htmlContent = document.body.innerHTML;
                        htmlContent = htmlContent.replace(/@nome_servidor@/g, '{processo['nome']}');
                        htmlContent = htmlContent.replace(/@cpf_servidor@/g, '{processo['cpf']}');
                        htmlContent = htmlContent.replace(/@titulo@/g, '{titulo}');
                        htmlContent = htmlContent.replace(/@cargo@/g, '{cargo}');
                        htmlContent = htmlContent.replace(/@link_requerimento@/g, '{linkDocumento}');
                        htmlContent = htmlContent.replace(/@porcentagem@/g, '{porcentagem}');
                        document.body.innerHTML = htmlContent;
                    """
                    # Executa a troca
                    driver.execute_script(html_script)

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
                    
                    # Volta para o conteúdo default
                    driver.switch_to.default_content()

                     # Alteração do frame principal - Corpo do texto
                    switch_to_frame(driver, (By.CSS_SELECTOR, "[title='Nome e cargo/função do servidor']"))

                    titulo = "Superintendente de Gestão e Desenvolvimento de Pessoas"

                    # Troca as informações do documento
                    html_script = f"""
                        var htmlContent = document.body.innerHTML;
                        htmlContent = htmlContent.replace(/[Cargo/função do usuário]/g, '{titulo}');
                        document.body.innerHTML = htmlContent;
                    """
                    # Executa a troca
                    driver.execute_script(html_script)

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

                    # Encaminha para a unidade superior e as seguintes:
                    unidades.append('SEDUC/SUCA-06627')
                    unidades.append('SEDUC/GEFOP-11159')
                    enviar_processo(driver, unidades)

                    #TODO: Salvar documento -> "Z:\SUPGDP\SISTEMA_SGDP\PDF_GRAT_FORMACAO_AVANCADA\" & NOME & "_" & CPF & ".pdf"
                    
                    
                    

                    # Atualiza o registro com o status de sucesso
                    continuar = atualizar_registro(processo['id'], processo['processo'], "Documento gerado com sucesso")

                    if not continuar:
                        return {"status": "error", "message": "Erro ao atualizar registro na API"}
                
                except (ErroBuscarProcessoSei, ErroReabrirProcessoSei, ErroLinkDocumentoSei, ErroIncluirDocumentoSei, ErroTirarPrintContracheque) as e:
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
    


def atualizar_registro(id: str, processo: str, resposta_sei_concessao: str):
    try:
        # Faz a requisição para a API informando a resposta da automação
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/resposta_automacao', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "resposta_sei": resposta_sei_concessao,
            "automacao": "concessao"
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

def atualizar_cabecalho(driver: webdriver):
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
    corpo_assunto.send_keys("Assunto: Gratificação de Formação Avançada")