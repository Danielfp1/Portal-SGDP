# Imports padrão
import os
from datetime import datetime, timezone
from dateutil import parser
import logging
import time
import unicodedata
import traceback

# Imports de terceiro
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

# Imports locais
from app.config.requests import requests_session
from app.services.sistema_de_gratificacao_de_formacao_avancada.sei_despacho_final import atualizar_cabecalho
from app.utils.selenium_utils import iniciar_chrome, switch_to_frame, find
from app.utils.sei_utils import realizar_login, buscar_processo, trocar_unidade, reabrir_processo, incluir_documento, salvar_documento, verificar_por_aviso, substituir, substituir_todos
from app.utils.log_utils import registrar_log
from app.utils.exceptions import ErroBuscarProcessoSei, ErroRealizarLoginSei, ErroTrocarUnidadeSei, ErroReabrirProcessoSei, ErroIncluirDocumentoSei


def normalizar_texto(texto):
    return unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode("utf-8").lower()


def gerar_parecer(data):
    """
    Função para gerar pareceres técnicos com base nos dados fornecidos.
    """
    try:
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
                try:
                    # Caso já tenha feito passa para o próximo
                    if processo.get('respostaParecer') and "sucesso" in processo['respostaParecer']:
                        continue

                    # Define algumas variáveis
                    dateObjReconhecimento = None # Define como None (Modelo despacho nacional)
                    dateObjConclusao = parser.parse(processo['dataConclusaoGraduacao']) # Converte a data que vem da requisição
                    dataCorte = datetime(2024, 11, 11, tzinfo=timezone.utc) # Define a data de publicação da nova lei
                    novoModelo = False # Define a variavel que compõem o texto padrão do documento (Modelo Antigo)
                    estrangeiro = False # Define a variavel que compõem o texto padrão do documento (Nacional)
                    antesdepois = "anterior"
                    areaConhecimento = normalizar_texto(processo['areaConhecimento'])

                    # Verifica o tipo do diploma
                    if processo['tipoDiploma'] == 'estrangeiro':
                        estrangeiro = True
                        dateObjReconhecimento = parser.parse(processo['dataReconhecimentoGraduacao'])

                    # Verifica se a area de conhecimento é voltado para a educação
                    if("educacao" in areaConhecimento or "ensino" in areaConhecimento):
                        novoModelo = True
                    
                    # Verifica o tipo do diploma
                    if estrangeiro:
                        # Verifica se a data de reconhecimento é posterior a nova lei
                        if(dateObjReconhecimento > dataCorte):
                            novoModelo = True
                            antesdepois = "posterior"
                    else:
                        # Verifica se a data de conlusão é posterior a nova lei
                        if(dateObjConclusao > dataCorte):
                            novoModelo = True
                            antesdepois = "posterior"
                            
                    # Verifica a porcentagem para definir valores
                    if processo['porcentagem'] == '40%':
                        titulo = 'Mestre(a)'
                        titulo2 = 'Mestrado'
                        porcentagem = "40% (quarenta por cento)"
                    else:
                        titulo = 'Doutor(a)'
                        titulo2 = 'Doutorado'
                        if processo['porcentagem'] == "10%":
                            porcentagem = "10% (dez por cento)"
                        else:
                            porcentagem = "50% (cinquenta por cento)"
                    
                    # Verifica a decisão para definir valores
                    if processo['decisao'] == "favoravel":
                        decisao = "favoravelmente"
                        simnao = ""
                    else:
                        decisao = "contrariamente"
                        simnao = "não"

                    # Faz a busca do processo
                    buscar_processo(driver, processo['processo'])

                    # Verifica se o processo está concluido
                    driver.switch_to.frame("ifrConteudoVisualizacao")
                    driver.switch_to.frame("ifrVisualizacao")
                    if len(driver.find_elements(By.CSS_SELECTOR, "[title='Reabrir Processo']")) == 1:
                        reabrir_processo(driver)

                    # Faz a inclusão do documento
                    incluir_documento(driver, "Parecer  Técnico", "Restrito", hipoteseLegal="Proteção de dados Pessoais (Art. 1º, Capitulo I, da Lei 13.709/2018)", textoPadrao="MODELO_PARECER_GRATIFICACAO_DE_FORMACAO_AVANCADA")

                    # Preenche o assunto em negrito
                    element = find(driver, (By.CSS_SELECTOR, "[aria-label='Endereçamento-assunto']"))
                    element.click()
                    element.send_keys(Keys.CONTROL, "a")
                    element.send_keys(Keys.BACK_SPACE)
                    element.send_keys(Keys.CONTROL, "b")
                    element.send_keys("Assunto: Gratificação de Formação Avançada")
                    element.send_keys(Keys.CONTROL, "b")

                    # Substitui uma parte de reconhecimento se o diploma for estrangeiro ou não
                    if not estrangeiro:
                        substituir_todos(driver, " e o reconhecimento no Brasil em@data_reconhecimento@", "")
                        substituir_todos(driver, "Carolina Bori", "Sucupira")
                
                    substituir_todos(driver, "@nome@", processo['nome'])
                    substituir_todos(driver, "@CPF@", processo['cpf'])
                    substituir_todos(driver, "@titulo@", titulo)
                    substituir_todos(driver, "@nome_curso@", processo['curso'])
                    substituir_todos(driver, "@programa_pos@", processo['programaPos'])
                    substituir_todos(driver, "@titulo2@", titulo2)
                    substituir_todos(driver, "@instituicao@", processo['instituicao'])
                    substituir_todos(driver, "@area_conhecimento@", processo['areaConhecimento'])
                    substituir_todos(driver, "@data_conclusao@", dateObjConclusao.strftime('%d/%m/%Y'))
                    substituir_todos(driver, "@antesdepois@", antesdepois)
                    substituir_todos(driver, "@simnao@", simnao)
                    substituir_todos(driver, "@decisao@", decisao)
                    substituir_todos(driver, "@porcentagem@", porcentagem)
                    substituir_todos(driver, "@data_reconhecimento@", dateObjReconhecimento.strftime('%d/%m/%Y') if dateObjReconhecimento else '')
                    
                    # Salva o documento
                    time.sleep(1)
                    element.send_keys(Keys.CONTROL, Keys.ALT, "s")
                    time.sleep(2)

                    # Fecha a janela
                    driver.close()
                    
                    # Retorna para a janela anterior
                    driver.switch_to.window(driver.window_handles[0])

                    # Volta para o conteúdo padrão do navegador
                    driver.switch_to.default_content()
                    
                    # Atualiza o registro com o status de sucesso
                    continuar = atualizar_registro(processo['id'], processo['processo'], "Documento gerado com sucesso")

                    if not continuar:
                        return {"status": "error", "message": "Erro ao atualizar registro na API"}
                
                except (ErroBuscarProcessoSei, ErroReabrirProcessoSei, ErroIncluirDocumentoSei) as e:

                    # Log de erro
                    logging.error(f"Erro ao gerar parecer: {str(e)}: {traceback.format_exc()}")

                    # Atualiza o registro informando o erro ocorrido
                    atualizar_registro(processo['id'], processo['processo'], str(e))

                    # Continua para o próximo registro
                    continue
                
                except Exception as e:

                    # Log de erro
                    logging.error(f"Erro ao gerar parecer: {str(e)}: {traceback.format_exc()}")

                    # Atualiza o registro informando o erro ocorrido
                    atualizar_registro(processo['id'], processo['processo'], "Ocorreu um erro ao gerar documento. Verifique o processo e caso necessário tente novamente.")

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
        return {"status": "error", "message": str(e), "traceback": traceback.format_exc()}

    except ErroTrocarUnidadeSei as e:
        # Devolve a mensagem de erro para o back
        return {"status": "error", "message": str(e), "traceback": traceback.format_exc()}
    
    except Exception:
        # Devolve a mensagem de erro para o back
        return {"status": "error", "message": "Erro ao iniciar automação, tente novamente...", "traceback": traceback.format_exc()}
    

def atualizar_registro(id: str, processo: str, resposta_sei_parecer: str):
    try:
        # Faz a requisição para a API informando a resposta da automação
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/resposta_automacao', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "resposta_sei": resposta_sei_parecer,
            "automacao": "parecer"
        })

        # Pega a resposta da requisição
        data = response.json()
        
        # Verifica se deu certo
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
            return False
        
        # Registra o log 
        if "sucesso" in resposta_sei_parecer:
            registrar_log('info', f'Foi gerado o parecer do processo {processo} de ID {id}.')

        return True
            
    except Exception as e:
        pass

def modelo_novo(driver: webdriver):
    # Retira as informações do modelo antigo
    html_script = """
        var elements = document.querySelectorAll("p.Texto_Justificado_Recuo_Primeira_Linha");
        elements.forEach(function(el) {
            if (el.textContent.trim() === "Portanto, manifesta-se @decisao@ à concessão da Gratificação de Formação Avançada, em nível de @titulo@, na razão de @porcentagem@ sobre o vencimento na referência ocupada pelo(a) servidor(a).") {
                el.remove();
            }
        });
    """
    # Executa a troca
    driver.execute_script(html_script)

    # Retira as informações do modelo antigo
    html_script = """
        var elements = document.querySelectorAll("p.Texto_Justificado_Recuo_Primeira_Linha");
        elements.forEach(function(el) {
            if (el.textContent.trim() === "Nesse segmento, aplica-se o art. 3º, §1º, da Portaria n.º 594, de 03 de fevereiro de 2025 em que é aceito os diplomas de mestrado e doutorado nos moldes da Lei n.º 17.508, de 22 de dezembro de 2011, com certificado de conclusão até a data da publicação da Lei n.º 23.068, em 11 de novembro de 2024.") {
                el.remove();
            }
        });
    """
    # Executa a troca
    driver.execute_script(html_script)

def modelo_antigo(driver: webdriver):
     # Retira as informações do modelo novo
    html_script = """
        var elements = document.querySelectorAll("p.Texto_Justificado_Recuo_Primeira_Linha");
        elements.forEach(function(el) {
            if (el.innerHTML.trim() === 'Portanto, depreende-se que o título submetido à apreciação da Seduc, para fins de pleitear a Gratificação de Formação Avançada, <b>@simnao@ guarda relação com a&nbsp;área da educação</b>,&nbsp;conforme estabelece a nova redação do artigo 63–D, da Lei n.º 13.909, de 25 de setembro de 2001, com alteração dada pela Lei n.º 23.068, de 11 de novembro de 2024, razão pela qual <b>manifesta-se&nbsp;@decisao@</b>&nbsp;à concessão da Gratificação de Formação Avançada, em nível de <b>@titulo@</b>, na razão de <b>@porcentagem@</b> sobre o vencimento na referência ocupada pelo(a) servidor(a).') {
                el.remove();
            }
        });
    """
    # Executa a troca
    driver.execute_script(html_script)