from app.utils.selenium_utils import iniciar_chrome, send_keys, click, find
from selenium import webdriver
from selenium.webdriver.common.by import By
import logging
import time
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

def faz_login_wp() -> webdriver.Chrome:
    """
    Realiza o login no WordPress.

    Returns:
        webdriver.Chrome: Instância do navegador após o login.
    """
    try:        
        browser = iniciar_chrome()
        browser.get("https://goias.gov.br/educacao/administrator")
        send_keys(browser, (By.ID, "user_login"), os.getenv('ACESSO_WORDPRESS_EDUCACAO'))
        send_keys(browser, (By.ID, "user_pass"), os.getenv('SENHA_WORDPRESS_EDUCACAO'))
        click(browser, (By.ID, "wp-submit"))
        
        time.sleep(1)
        return browser
    except:
        logging.error("Erro ao fazer login!")
        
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
    sufixo = DICIONARIO_SUFIXOS.get(materia.upper())
    
    if not sufixo:
        raise ValueError(f"Sufixo não encontrado para a matéria: {materia}")
    
    return url_limpa + sufixo

def cria_html_convocacao(nome_convocado: str, nro_inscricao: str, classificacao: str, dia: str, hora: str) -> str:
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
    html = f"""
    <div>
        <h3 id="{nro_inscricao}" align="center"><strong>CONVOCAÇÃO</strong></h3>
        <h4 align="center">2ª FASE DO PROCESSO SELETIVO SIMPLIFICADO N.º 020/2024</h4>
        <pre style="text-align: center">ENTREVISTA</pre>
        <p style="text-align: justify">
            A Secretaria de Estado da Educação, diante da aprovação na 1ª Fase do Processo Seletivo Simplificado n.º 020/2024, CONVOCA para a 2ª fase do Processo Seletivo Simplificado, o candidato <strong>{nome_convocado}</strong>, inscrição n.º <strong>{nro_inscricao}</strong>, classificado em <strong>{classificacao}ª colocação</strong>, visando cumprimento do item 10, do Edital n.º 020/2024.
            <br>
            Sendo assim, convoca o candidato acima, a comparecer à entrevista on-line, por intermédio de acesso ao link, que será disponibilizado pelo email do candidato cadastrado no portal do candidato, à época da realização da inscrição, a ser realizada no dia <strong>{dia}</strong>, às <strong>{hora}</strong>.
            <br>
            A presente convocação justifica-se por necessidade de substituição de servidor afastado, conforme disciplina o art. 208, da Lei n.º 13.909, de 25 de setembro de 2001 e possui prazo de 24 (vinte e quatro horas) , a contar da publicação desta convocação.
            <br>
            Não havendo nada mais a informar, encerro o expediente.

        </p>
        <br>
        <p style="text-align: center; margin-top: 20px;">
            <strong>SEDUC/GO</strong><br>
        </p>
        <hr>
    </div>
    """
    return html

def publica_convocacao(nome_convocado: str, nro_inscricao: str, classificacao: str, data: datetime, materia: str, url: str, browser: webdriver.Chrome) -> str:
    """
    Publica uma convocação no WordPress.

    Args:
        nome_convocado (str): Nome do candidato convocado.
        nro_inscricao (str): Número de inscrição do candidato.
        classificacao (str): Classificação do candidato.
        data (datetime): Data e hora da entrevista.
        materia (str): Matéria para a qual a convocação será publicada.
        url (str): URL base da região.
        browser (webdriver.Chrome): Instância do navegador.

    Returns:
        str: URL da convocação publicada com sucesso, ou False em caso de falha.
    """
    try:
        url_convocacao = get_link_page_convocacao(url, materia)
        
        print("Acessando página de convocação...")
        browser.get(url_convocacao)
        
        print("Tentando fechar popup de cookies.")
        if fecha_popup_cookies(browser)==False: print("Não fechou os cookies") 
        else: print("Fechou os cookie certinho")
        
        while True:
            try:
                resultado = click(browser, (By.XPATH, "//a[contains(@class, 'ab-item') and text()='Editar post']"), retries=1, verbose=False)
                
                if resultado:
                    break
                
            except Exception as e:
                print(f"Erro ao clicar: {str(e)}")
            
            browser.refresh()
            time.sleep(1)
    except Exception as e:
        logging.error(f"Falha ao acessar página: {str(e)}")
        return False

    try:
        #Formata a data aqui
        dia = data.strftime("%d/%m/%Y")    # Formato "dd/mm/aaaa"
        hora = data.strftime("%H:%M")      # Formato 24h "hh:mm"
        
        logging.info("Gerando HTML da convocação...")
        html_content = cria_html_convocacao(nome_convocado, nro_inscricao, classificacao, dia, hora)
    except Exception as e:
        logging.error(f"Falha ao gerar HTML: {str(e)}")
        return False

    try:
        # Clica no botão de adicionar bloco
        logging.info("Clicando no adicionador de blocos...")
        click(browser, (By.ID, ":r1:"), retries=2, delay=1)

        # Clica no bloco HTML personalizado
        logging.info("Selecionando bloco HTML...")
        click(browser, (By.XPATH, "//button[contains(@class, 'editor-block-list-item-html')]"), retries=2, delay=1)

        # Localiza e clica na textarea
        logging.info("Acessando editor HTML...")
        click(browser, (By.XPATH, f"//textarea[@placeholder='Escreva HTML…' and not(text())]"), retries=2, delay=1)

        # Preenche o conteúdo HTML
        logging.info("Inserindo HTML gerado...")
        send_keys(browser, (By.XPATH, "//textarea[@placeholder='Escreva HTML…' and not(text())]"), html_content, retries=2, delay=1)

        # Publica a convocação
        logging.info("Publicando convocação...")
        click(browser, (By.XPATH, "//button[contains(@class, 'editor-post-publish-button__button')]"), retries=3, delay=1)

        logging.info("Convocação publicada com sucesso!")
        return get_link_page_convocacao(url, materia) + "#" + nro_inscricao

    except Exception as e:
        logging.error(f"Falha durante o processo de publicação: {str(e)}")
        return False
