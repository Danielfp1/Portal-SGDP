# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import time
import os
from datetime import datetime
import locale

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

# Imports locais
from app.utils.selenium_utils import iniciar_chrome, send_keys, click, find

# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

def faz_login_wp() -> webdriver.Chrome:
    """
    Realiza o login no WordPress.

    Returns:
        webdriver.Chrome: Instância do navegador após o login.
    """

    try:  

        browser = iniciar_chrome(implicit_wait=2)
        browser.get("https://goias.gov.br/educacao/administrator")
        send_keys(browser, (By.ID, "user_login"), os.getenv('ACESSO_WORDPRESS_EDUCACAO'))
        send_keys(browser, (By.ID, "user_pass"), os.getenv('SENHA_WORDPRESS_EDUCACAO'))
        click(browser, (By.ID, "wp-submit"))
        time.sleep(1)
        return browser
    
    except:
        logging.error("Erro ao fazer login no WordPress.")
        

def fecha_popup_cookies(browser: webdriver.Chrome) -> bool:
    """
    Fecha o popup de cookies, se estiver presente.

    Args:
        browser (webdriver.Chrome): Instância do navegador.

    Returns:
        bool: True se o popup foi fechado com sucesso, False caso contrário.
    """

    try:

        botao_cookies = find(driver=browser, locator=(By.CSS_SELECTOR, "button.cky-btn-accept"), retries=1, exception=False, verbose=False)

        if botao_cookies:
            click(driver=browser, locator=(By.CSS_SELECTOR, "button.cky-btn-accept"), retries=1, exception=False, verbose=False)
            return True
        
        else:
            return False
    
    except Exception as e:
        return False

def get_link_page_convocacao(url: str, materia: str) -> str:
    """
    Gera o link da página de convocação para uma matéria específica.

    Args:
        url (str): URL base da região.
        materia (str): Matéria para a qual a convocação será gerada.

    Returns:
        str: URL completa da página de convocação.

    Raises:
        ValueError: Se o sufixo para a matéria não for encontrado.
    """

    # Lista de sufixos pré-definidos para cada matéria
    DICIONARIO_SUFIXOS = {
        "CIÊNCIAS/BIOLOGIA": "-ciencias-biologia",
        "EDUCAÇÃO FÍSICA": "-educacao-fisica", 
        "FÍSICA": "-fisica",
        "GEOGRAFIA": "-geografia",
        "HISTÓRIA": "-historia",
        "LÍNGUA INGLESA": "-lingua-inglesa",
        "LÍNGUA PORTUGUESA": "-lingua-portuguesa",
        "MATEMÁTICA": "-matematica",
        "QUÍMICA": "-quimica",
        "PEDAGOGIA": "-pedagogia",
        "INTÉRPRETE DE LIBRAS": "-interprete-de-libras"
    }
    
    # Remove o "-2" da URL se existir
    url_limpa = url.replace("-2/", "/").replace("-2", "")
    
    # Remove a barra final para evitar duplicação
    if url_limpa.endswith("/"):
        url_limpa = url_limpa[:-1]
    
    # Busca o sufixo correspondente à matéria
    sufixo = DICIONARIO_SUFIXOS.get(materia.strip().upper())
    
    if not sufixo:
        raise ValueError(f"Sufixo não encontrado para a matéria: {materia}")
    
    return url_limpa + sufixo


def cria_html_convocacao(nome_convocado: str, nro_inscricao: str, posicao: str, modalidade: str, dia: str, hora: str, dia_semana: str) -> str:
    """
    Gera o conteúdo HTML para a convocação.

    Args:
        nome_convocado (str): Nome do candidato convocado.
        nro_inscricao (str): Número de inscrição do candidato.
        classificacao (str): Classificação do candidato.
        dia (str): Data da entrevista no formato "dd/mm/aaaa".
        hora (str): Hora da entrevista no formato "hh:mm".

    Returns:
        str: Conteúdo HTML da convocação.
    """

    # Formata o nome da modalidade pra preencher no html
    if modalidade == 'Ampla Concorrência': modalidade = "Ampla Concorrência"
    elif modalidade == 'Pessoa com Deficiência': modalidade = "Pessoa Com Deficiência"
    elif modalidade == 'Recém-formado': modalidade = "Recém Formado"
    else: raise ValueError(f"Modalidade inválida: {modalidade}")
    
    # Formata o texto HTML a ser publicado no WordPress
    html = f"""
    <div>
        <h3 id="{nro_inscricao}" align="center"><strong>CONVOCAÇÃO</strong></h3>
        <h4 align="center">2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024</h4>
        <pre style="text-align: center">ENTREVISTA</pre>
        <div style="text-align: justify">
            <p style="text-indent: 50px">
            A Secretaria de Estado da Educação, diante da aprovação na 1ª Fase do Processo Seletivo Simplificado n.º 020/2024, <b>CONVOCA</b> para a <b>2ª fase</b> do Processo Seletivo Simplificado, o candidato <b>{nome_convocado}</b>, inscrição n.º <b>{nro_inscricao}</b>, classificado em <b>{posicao}ª colocação</b> da modalidade <b>{modalidade}</b>, visando cumprimento do item 10, do Edital n.º 020/2024.
            </p>
            <p style="text-indent: 50px">
            Sendo assim, convoca o candidato acima, a comparecer à entrevista on-line, por intermédio de acesso ao link, que será disponibilizada pelo email (verificar spam e lixo da caixa de entrada) cadastrado no portal do candidato, à época da realização da inscrição, a ser realizada na <b>{dia_semana}</b>, dia <b>{dia}</b>, às <b>{hora}</b> - Horário de Brasília.
            </p>
            <p style="text-indent: 50px">
            A presente convocação justifica-se por necessidade de substituição de servidor afastado, conforme disciplina o art. 208, da Lei n.º 13.909, de 25 de setembro de 2001 e possui prazo de <b>24 (vinte e quatro horas)</b>, a contar da publicação desta convocação.
            </p>
            <p style="text-indent: 50px">
            Não havendo nada mais a informar, encerra o expediente.
            </p>
        </div>
        <br>
        <p style="text-align: center; margin-top: 20px;">
            <strong>SEDUC/GO</strong><br>
        </p>
        <hr>
    </div>
    """

    return html


def cria_html_convocacao_interprete(nome_convocado: str, nro_inscricao: str, posicao: str, modalidade: str, dia: str, hora: str, dia_semana: str) -> str:
    """
    Gera o conteúdo HTML para a convocação.

    Args:
        nome_convocado (str): Nome do candidato convocado.
        nro_inscricao (str): Número de inscrição do candidato.
        classificacao (str): Classificação do candidato.
        dia (str): Data da entrevista no formato "dd/mm/aaaa".
        hora (str): Hora da entrevista no formato "hh:mm".

    Returns:
        str: Conteúdo HTML da convocação.
    """

    # Formata o nome da modalidade pra preencher no html
    if modalidade == 'Ampla Concorrência': modalidade = "Ampla Concorrência"
    elif modalidade == 'Pessoa com Deficiência': modalidade = "Pessoa Com Deficiência"
    elif modalidade == 'Recém-formado': modalidade = "Recém Formado"
    else: raise ValueError(f"Modalidade inválida: {modalidade}")
    
    # Formata o texto HTML a ser publicado no WordPress
    html = f"""
    <div>
        <h3 id="{nro_inscricao}" align="center"><strong>CONVOCAÇÃO</strong></h3>
        <h4 align="center">2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024</h4>
        <pre style="text-align: center">ENTREVISTA</pre>
        <div style="text-align: justify">
            <p style="text-indent: 50px">
            A Secretaria de Estado da Educação, diante da aprovação na 1ª Fase do Processo Seletivo Simplificado n.º 020/2024, <b>CONVOCA</b> para a <b>2ª fase</b> do Processo Seletivo Simplificado, o candidato <b>{nome_convocado}</b>, inscrição n.º <b>{nro_inscricao}</b>, classificado em <b>{posicao}ª colocação</b> da modalidade <b>{modalidade}</b>, visando cumprimento do item 10, do Edital n.º 020/2024.
            </p>
            <p style="text-indent: 50px">
            Sendo assim, convoca o candidato acima, a entrar em contato com o <b>NAS (Núcleo de Capacitação de Profissionais da Educação e de Atendimento às Pessoas com Surdez)</b> pelo contato disponibilizado pelo email (verificar spam e lixo da caixa de entrada) cadastrado no portal do candidato para marcar a data e horário da entrevista.
            </p>
            <p style="text-indent: 50px">
            A presente convocação justifica-se por necessidade de substituição de servidor afastado, conforme disciplina o art. 208, da Lei n.º 13.909, de 25 de setembro de 2001 e possui prazo de <b>24 (vinte e quatro horas)</b>, a contar da publicação desta convocação.
            </p>
            <p style="text-indent: 50px">
            Não havendo nada mais a informar, encerra o expediente.
            </p>
        </div>
        <br>
        <p style="text-align: center; margin-top: 20px;">
            <strong>SEDUC/GO</strong><br>
        </p>
        <hr>
    </div>
    """

    return html


def publica_convocacao(nome_convocado: str, nro_inscricao: str, posicao: str, modalidade: str, data: str, hora: str, materia: str, url: str) -> str:
    """
    Publica uma convocação no WordPress.

    Args:
        nome_convocado (str): Nome do candidato convocado.
        nro_inscricao (str): Número de inscrição do candidato.
        classificacao (str): Classificação do candidato.
        data (datetime): Data e hora da entrevista.
        materia (str): Matéria para a qual a convocação será publicada.
        url (str): URL base da região.

    Returns:
        str: URL da convocação publicada com sucesso, ou False em caso de falha.
    """

    try:
        
        browser = faz_login_wp()
        url_convocacao = get_link_page_convocacao(url, materia)
        browser.get(url_convocacao)
        
        if fecha_popup_cookies(browser):
            logging.info("Fechou os cookie certinho")
        else:  
            logging.error("Não fechou os cookies") 

        browser.implicitly_wait(0.25) # Diminui o implicitly wait pra aumentar a velocidade de reload da página até funcionar
        
        # Recarrega a página até conseguir clicar no botão de editar pq as vezes demora pra contabilizar o login
        try:
            
            while True:

                resultado = click(browser, (By.XPATH, "//a[contains(@class, 'ab-item') and text()='Editar post']"), retries=5, verbose=False, exception=False)

                if resultado:
                    break
                else:
                    browser.refresh()
            
        except Exception as e:
            logging.error(f"Erro ao clicar: {str(e)}")
        
        browser.implicitly_wait(2) # Retorna o implicitly wait
            
    except Exception as e:
        logging.error(f"Falha ao acessar página: {str(e)}")
        raise ValueError(f"Falha ao acessar página: {str(e)}")

    try:
        
        # Gera o html
        locale.setlocale(locale.LC_TIME, 'pt_BR')
        data_datetime = datetime.strptime(data, "%Y-%m-%d")  # Parsing da data
        data_formatada = data_datetime.strftime("%d/%m/%Y")  # Formato "dd/mm/aaaa"
        hora_datetime = datetime.strptime(hora, "%H:%M")     # Parsing da hora
        hora_formatada = hora_datetime.strftime("%H:%M")     # Formato 24h "hh:mm"
        dia_semana = data_datetime.strftime('%A')            # Dia da semana (ex: "segunda-feira")
        if 'Libras' in materia:
            html_content = cria_html_convocacao_interprete(nome_convocado, nro_inscricao, posicao, modalidade, data_formatada, hora_formatada, dia_semana)
        else:
            html_content = cria_html_convocacao(nome_convocado, nro_inscricao, posicao, modalidade, data_formatada, hora_formatada, dia_semana)
        
    except Exception as e:
        logging.error(f"Falha ao gerar HTML da convocação: {str(e)}")
        return False

    # Bloco que insere o html personalizado na página e "publica" a convocação 
    try:
        
        click(browser, (By.ID, ":r1:"), retries=2, delay=1)
        click(browser, (By.XPATH, "//button[contains(@class, 'editor-block-list-item-html')]"), retries=2, delay=1)
        browser.implicitly_wait(0.25) # Reduz o implicitly wait nessa parte pra ficar mais rápido
        
        # Preenche o conteúdo HTML
        text_area = browser.find_elements(By.XPATH, "//textarea[@placeholder='Escreva HTML…']")[-1]
        while text_area.get_attribute("value") != html_content:
            browser.execute_script("arguments[0].value = arguments[1];", text_area, html_content)
        text_area.send_keys(Keys.ENTER)
        
        # Espera o elemento que informa o sucesso do post ser renderizado para poder fechar o navegador
        while len(browser.find_elements(By.XPATH,'//div[contains(., "Post atualizado.")]'))==0:
                
            # Publica a convocação
            try:

                click(browser, (By.XPATH, "//button[contains(@class, 'editor-post-publish-button__button')]"), verbose=False)

            except:

                # Tenta fechar a popup de autenticação
                if len(browser.find_elements(By.CSS_SELECTOR, 'button.wp-auth-check-close')) > 0:
                    click(browser, (By.CSS_SELECTOR, 'button.wp-auth-check-close'), retries=1, exception=False, verbose=False)
        
        # Aguarda 2 segundos para possibilitar verificação manual do sucesso da publicação
        time.sleep(2)
        browser.quit()
        return get_link_page_convocacao(url, materia) + "#" + str(nro_inscricao)

    except Exception as e:
        logging.error(f"Falha durante o processo de publicação: {str(e)}")
        raise ValueError(f"Falha durante o processo de publicação: {str(e)}")
