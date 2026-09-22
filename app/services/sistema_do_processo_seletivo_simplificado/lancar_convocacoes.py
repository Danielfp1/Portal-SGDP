# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import time
import os
import unicodedata
from datetime import datetime, timedelta
import locale
from holidays import Brazil
import holidays.countries

# Imports de terceiros
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

# Imports locais
from app.utils.selenium_utils import iniciar_chrome, send_keys, click, find, remove_implicit_wait_for, click_on_invisible_element
from app.config.requests import requests_session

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
        time.sleep(5)

        # Enquanto o elemento estiver na tela ele aguarda
        while True:
            elementos = browser.find_elements(By.XPATH, '//*[@id="authcode"]')
            visivel = any(e.is_displayed() for e in elementos)
            if not visivel:
                break
            time.sleep(0.5)

        return browser
    
    except:
        logging.error("Erro ao fazer login no WordPress.")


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


def cria_html_convocacao_interprete(nome_convocado: str, nro_inscricao: str, posicao: str, modalidade: str) -> str:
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

def adiciona_dias_uteis(dataInicial: datetime, dias_uteis: int) -> datetime:
    """
    Adiciona o número de dias úteis a partir da data inicial.
    Args:
        dataInicial (datetime): Data inicial.
        dias_uteis (int): Número de dias úteis a serem adicionados.

    Returns:
        datetime: Nova data com os dias úteis adicionados.
    """
    # Define as varáveis iniciais
    data_atual = dataInicial 
    feriados = holidays.Brazil(years=data_atual.year, subdiv="GO")  # Feriados de Goiás
    dias_adicionados = 0

    # Loop para adicionar os dias úteis
    while dias_adicionados < dias_uteis:
        # Acrescenta um dia
        data_atual += timedelta(days=1)

        # Verifica se o dia é util
        if data_atual.weekday() < 5 and data_atual not in feriados:
            dias_adicionados += 1

    return data_atual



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

    while True:
        
        # Inicia o navegador e faz login no WordPress
        browser = faz_login_wp()
        url_convocacao = get_link_page_convocacao(url, materia)
        browser.get(url_convocacao)
        
        # Fecha o aviso de cookies
        botao_cookies = find(driver=browser, locator=(By.CSS_SELECTOR, "button.cky-btn-accept"), retries=1, exception=False, verbose=False)
        if botao_cookies:
            click(driver=browser, locator=(By.CSS_SELECTOR, "button.cky-btn-accept"), retries=3, exception=False, verbose=False)

        # Recarrega a página até conseguir clicar no botão de editar pq as vezes demora pra contabilizar o login  
        browser.implicitly_wait(0.25)
        tentativas = 0
        for i in range(3):

            # Tenta clicar no botão de editar post
            resultado = remove_implicit_wait_for(browser, click, browser, (By.XPATH, "//a[contains(@class, 'ab-item') and text()='Editar post']"), retries=5, verbose=False, exception=False)
            if resultado:
                break

            # Se não conseguiu clicar no botão de editar post, tenta novamente
            else:

                # Incrementa o contador
                tentativas += 1

                # Recarrega a página
                browser.refresh()

        # Se não conseguiu clicar no botão de editar post após 3 tentativas, encerra o navegador
        if tentativas == 3:
            try:
                browser.quit()
            except:
                pass

        # Se conseguiu clicar no botão de editar post, sai do loop
        if resultado:
            break

    # Retorna o implicitly wait
    browser.implicitly_wait(2) 
            
    # Gera o html
    if 'Libras' in materia:
        html_content = cria_html_convocacao_interprete(nome_convocado, nro_inscricao, posicao, modalidade)
    else:
        locale.setlocale(locale.LC_TIME, 'pt_BR')
        data_datetime = datetime.strptime(data, "%Y-%m-%d")  # Parsing da data
        data_formatada = data_datetime.strftime("%d/%m/%Y")  # Formato "dd/mm/aaaa"
        hora_datetime = datetime.strptime(hora, "%H:%M")     # Parsing da hora
        hora_formatada = hora_datetime.strftime("%H:%M")     # Formato 24h "hh:mm"
        dia_semana = data_datetime.strftime('%A')            # Dia da semana (ex: "segunda-feira")
        html_content = cria_html_convocacao(nome_convocado, nro_inscricao, posicao, modalidade, data_formatada, hora_formatada, dia_semana)

    # Insere o html personalizado na página e "publica" a convocação 
    click(browser, (By.ID, ":r1:"), retries=2, delay=1)
    click(browser, (By.XPATH, "//button[contains(@class, 'editor-block-list-item-html')]"), retries=2, delay=1)
    browser.implicitly_wait(0.25) # Reduz o implicitly wait nessa parte pra ficar mais rápido
    text_area = browser.find_elements(By.XPATH, "//textarea[@placeholder='Escreva HTML…']")[-1]
    while text_area.get_attribute("value") != html_content:
        browser.execute_script("arguments[0].value = arguments[1];", text_area, html_content)
    text_area.send_keys(Keys.ENTER)
    
    # Espera o elemento que informa o sucesso do post ser renderizado para poder fechar o navegador
    while len(browser.find_elements(By.XPATH,'//div[contains(., "Post atualizado.")]'))==0:

        try:

            # Clica no botão de publicar
            click(browser, (By.XPATH, "//button[contains(@class, 'editor-post-publish-button__button')]"), verbose=False)

        except:

            # Tenta fechar a popup de autenticação
            if len(browser.find_elements(By.CSS_SELECTOR, 'button.wp-auth-check-close')) > 0:
                click(browser, (By.CSS_SELECTOR, 'button.wp-auth-check-close'), retries=1, exception=False, verbose=False)
    
    # Aguarda 2 segundos para possibilitar verificação manual do sucesso da publicação
    time.sleep(2)
    browser.quit()
    return get_link_page_convocacao(url, materia) + "#" + str(nro_inscricao)


def publica_convocacao_emergencial(disciplina: str, municipio: str, lotacao: str, carga_horaria: int, turno: str) -> dict:
    """
    Publica um convocação emergencial no WordPress.
    """
    ch_dict = {
        15: 20.0,
        16: 21.33,
        17: 22.67,
        18: 24.0,
        19: 25.33,
        20: 26.67,
        21: 28.0,
        22: 29.33,
        23: 30.67,
        24: 32.0,
        25: 33.33,
        26: 34.67,
        27: 36.0,
        28: 37.33,
        29: 38.67,
        30: 40.0
    }

    try:
        # Busca as datas que vão compor o corpo do texto
        publicacao = datetime.now().date().strftime("%d/%m/%Y")
        encerramento = adiciona_dias_uteis(datetime.now(), 2)
        encerramento = encerramento.strftime('%d/%m/%Y')

        # Faz login no site
        driver = faz_login_wp()

        # Busca a regional no banco
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/buscar_regional_convocacao", json={"municipio": municipio})
        data = response.json()

        if data["status"] == "error":
            raise Exception("Não foi possivel buscar a regional.")

        regional = unicodedata.normalize('NFD', data['regional']).encode('ascii', 'ignore').decode('utf-8')
        email = data['email_afim']
        municipioo = data['municipio']
        regional_link = regional.replace(" ", "-")
        link = f"https://goias.gov.br/educacao/{regional_link}"
        time.sleep(1)
        
        # Trata a regional para o caso de ser a CRE-GOIAS
        if link == f"https://goias.gov.br/educacao/CRE-GOIAS":
            link = f"https://goias.gov.br/educacao/cre-cidade-de-goias"
            
        # Trata a regional para o caso de ser a CRE-SAO-L-M-BELOS
        if link == f"https://goias.gov.br/educacao/CRE-SAO-L.-M.-BELOS":
            link = f"https://goias.gov.br/educacao/cre-sao-luis-de-montes-belos"
        
        # Trata a regional para o caso de ser a CRE-SAO-M-ARAGUAIA
        if link == f"https://goias.gov.br/educacao/CRE-SAO-M.-ARAGUAIA":
            link = f"https://goias.gov.br/educacao/cre-sao-miguel-do-araguaia"

        # Trata a regional para o caso de ser a CRE-AGUAS-LINDAS
        if link == f"https://goias.gov.br/educacao/CRE-AGUAS-LINDAS":
            link = f"https://goias.gov.br/educacao/cre-aguas-lindas-de-goias"
        
        # Trata a regional para o caso de ser a CRE-APARECIDA
        if link == f"https://goias.gov.br/educacao/CRE-APARECIDA":
            link = f"https://goias.gov.br/educacao/cre-aparecida-de-goiania"

        # Trata a regional para o caso de ser a CRE-PLANALTINA
        if link == f"https://goias.gov.br/educacao/CRE-PLANALTINA":
            link = f"https://goias.gov.br/educacao/cre-planaltina-de-goias"
        
        # Trata a regional para o caso de ser a CRE-SANTA-HELENA
        if link == f"https://goias.gov.br/educacao/CRE-SANTA-HELENA":
            link = f"https://goias.gov.br/educacao/cre-santa-helena-de-goias"
        
        # Trata a regional para o caso de ser a CRE-PALMEIRAS
        if link == f"https://goias.gov.br/educacao/CRE-PALMEIRAS":
            link = f"https://goias.gov.br/educacao/cre-palmeiras-de-goias"

        # Acessa a página de convocação da regional
        driver.get(link)

        regional = regional.replace("CRE-", "")
        
        # Fecha o aviso de cookies
        botao_cookies = find(driver=driver, locator=(By.CSS_SELECTOR, "button.cky-btn-accept"), retries=1, exception=False, verbose=False)
        if botao_cookies:
            click(driver=driver, locator=(By.CSS_SELECTOR, "button.cky-btn-accept"), retries=3, exception=False, verbose=False)

        # Recarrega a página até conseguir clicar no botão de editar pq as vezes demora pra contabilizar o login  
        driver.implicitly_wait(0.5)
        tentativas = 0
        for i in range(4):
        
            # Tenta clicar no botão de editar post
            resultado = remove_implicit_wait_for(driver, click, driver, (By.XPATH, "//a[contains(@class, 'ab-item') and text()='Editar post']"), retries=5, verbose=False, exception=False)
            if resultado:
                break

            # Se não conseguiu clicar no botão de editar post, tenta novamente
            else:

                # Incrementa o contador
                tentativas += 1

                # Recarrega a página
                driver.refresh()

        # Se não conseguiu clicar no botão de editar post após 3 tentativas, encerra o navegador
        if tentativas == 4:
            try:
                driver.quit()
            except:
                pass
        
        # Busca o arquivo HTML do Corpo do texto da convocação dos aptos/inaptos
        if carga_horaria:
            with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-wordpress\EMERGENCIAL_COM_CARGA_HORARIA.html", "r", encoding="utf-8") as f:
                html_content = f.read()
            html_content = html_content.replace("@carga_horaria_aulas@", str(carga_horaria))
            html_content = html_content.replace("@carga_horaria@", str(ch_dict[int(carga_horaria)]))
            html_content = html_content.replace("@turno@", turno)
        else:
            with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-wordpress\EMERGENCIAL.html", "r", encoding="utf-8") as f:
                html_content = f.read()

        html_content = html_content.replace("@regional@", regional)
        html_content = html_content.replace("@disciplina@", disciplina)
        html_content = html_content.replace("@municipio@", municipioo)
        html_content = html_content.replace("@email_afim@", email)
        html_content = html_content.replace("@lotacao@", lotacao)
        html_content = html_content.replace("@dia_publicacao@", publicacao)
        html_content = html_content.replace("@dia_encerramento@", encerramento)

        titulos = driver.find_elements(By.TAG_NAME, "h3")
        if not titulos:
            titulos = driver.find_elements(By.TAG_NAME, "h2")
            
        titulos[0].click()
        click_on_invisible_element(driver, (By.XPATH, "//*[text()='Ver']"))
        click_on_invisible_element(driver, (By.XPATH, "//*[text()='Código-fonte']"))
        caixasTexto = driver.find_elements(By.TAG_NAME, "textarea")
        caixasTexto = driver.find_elements(By.TAG_NAME, "textarea")
        caixasTexto[-1].click()
        caixasTexto[-1].send_keys(Keys.PAGE_UP)
        caixasTexto[-1].send_keys(Keys.ENTER)
        caixasTexto[-1].send_keys(Keys.PAGE_UP)
        caixasTexto[-1].send_keys(html_content)
        click(driver, (By.XPATH, "//*[text()='OK']"))

        # Espera o elemento que informa o sucesso do post ser renderizado para poder fechar o navegador
        while len(driver.find_elements(By.XPATH,'//div[contains(., "Post atualizado.")]'))==0:

            try:
                # Clica no botão de publicar
                click(driver, (By.XPATH, "//button[contains(@class, 'editor-post-publish-button__button')]"), verbose=False)

            except:
                # Tenta fechar a popup de autenticação
                if len(driver.find_elements(By.CSS_SELECTOR, 'button.wp-auth-check-close')) > 0:
                    click(driver, (By.CSS_SELECTOR, 'button.wp-auth-check-close'), retries=1, exception=False, verbose=False)

        # Aguarda 2 segundos para possibilitar verificação manual do sucesso da publicação
        time.sleep(2)
        driver.quit()
        return {"status": "success", "message": "Convocação emergencial publicada com sucesso.", "link": link}
    
    except Exception as e:
        
        return {"status": "error", "message": f"Erro ao gerar a convocação: {str(e)}"}
    
def publica_convocacao_emergencial_especifico(disciplina: str, municipio: str, lotacao: str, carga_horaria: int, turno: str, motivo: str, qtd_meses: str):
    try:
        ch_dict = {
            15: 20.0,
            16: 21.33,
            17: 22.67,
            18: 24.0,
            19: 25.33,
            20: 26.67,
            21: 28.0,
            22: 29.33,
            23: 30.67,
            24: 32.0,
            25: 33.33,
            26: 34.67,
            27: 36.0,
            28: 37.33,
            29: 38.67,
            30: 40.0,
            40: 40.0
        }

        CURSOS_TECNICOS = ['Administração de Empresas', 'Marketing', 'Informática', 'Contabilidade', 'Agronomia', 'Veterinária']

        TRADUTORES = ['Tradutor de Língua Estrangeira – Francês', 'Tradutor de Língua Estrangeira – Espanhol']

        # Busca as datas que vão compor o corpo do texto
        publicacao = datetime.now().date().strftime("%d/%m/%Y")
        encerramento = adiciona_dias_uteis(datetime.now(), 2)
        encerramento = encerramento.strftime('%d/%m/%Y')

        # Faz login no site
        driver = faz_login_wp()

        # Busca a regional no banco
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/buscar_regional_convocacao", json={"municipio": municipio})
        data = response.json()

        if data["status"] == "error":
            raise Exception("Não foi possivel buscar a regional.")

        regional = unicodedata.normalize('NFD', data['regional']).encode('ascii', 'ignore').decode('utf-8')
        email = data['email_afim']
        municipioo = data['municipio']
        regional_link = regional.replace(" ", "-")
        link = f"https://goias.gov.br/educacao/{regional_link}"
        time.sleep(1)
        
        # Trata a regional para o caso de ser a CRE-GOIAS
        if link == f"https://goias.gov.br/educacao/CRE-GOIAS":
            link = f"https://goias.gov.br/educacao/cre-cidade-de-goias"
            
        # Trata a regional para o caso de ser a CRE-SAO-L-M-BELOS
        if link == f"https://goias.gov.br/educacao/CRE-SAO-L.-M.-BELOS":
            link = f"https://goias.gov.br/educacao/cre-sao-luis-de-montes-belos"
        
        # Trata a regional para o caso de ser a CRE-SAO-M-ARAGUAIA
        if link == f"https://goias.gov.br/educacao/CRE-SAO-M.-ARAGUAIA":
            link = f"https://goias.gov.br/educacao/cre-sao-miguel-do-araguaia"

        # Trata a regional para o caso de ser a CRE-AGUAS-LINDAS
        if link == f"https://goias.gov.br/educacao/CRE-AGUAS-LINDAS":
            link = f"https://goias.gov.br/educacao/cre-aguas-lindas-de-goias"
        
        # Trata a regional para o caso de ser a CRE-APARECIDA
        if link == f"https://goias.gov.br/educacao/CRE-APARECIDA":
            link = f"https://goias.gov.br/educacao/cre-aparecida-de-goiania"

        # Trata a regional para o caso de ser a CRE-PLANALTINA
        if link == f"https://goias.gov.br/educacao/CRE-PLANALTINA":
            link = f"https://goias.gov.br/educacao/cre-planaltina-de-goias"
        
        # Trata a regional para o caso de ser a CRE-SANTA-HELENA
        if link == f"https://goias.gov.br/educacao/CRE-SANTA-HELENA":
            link = f"https://goias.gov.br/educacao/cre-santa-helena-de-goias"
        
        # Trata a regional para o caso de ser a CRE-PALMEIRAS
        if link == f"https://goias.gov.br/educacao/CRE-PALMEIRAS":
            link = f"https://goias.gov.br/educacao/cre-palmeiras-de-goias"

        # Acessa a página de convocação da regional
        driver.get(link)

        regional = regional.replace("CRE-", "")
        
        # Fecha o aviso de cookies
        botao_cookies = find(driver=driver, locator=(By.CSS_SELECTOR, "button.cky-btn-accept"), retries=1, exception=False, verbose=False)
        if botao_cookies:
            click(driver=driver, locator=(By.CSS_SELECTOR, "button.cky-btn-accept"), retries=3, exception=False, verbose=False)

        # Recarrega a página até conseguir clicar no botão de editar pq as vezes demora pra contabilizar o login  
        driver.implicitly_wait(0.5)
        tentativas = 0
        for i in range(4):
        
            # Tenta clicar no botão de editar post
            resultado = remove_implicit_wait_for(driver, click, driver, (By.XPATH, "//a[contains(@class, 'ab-item') and text()='Editar post']"), retries=5, verbose=False, exception=False)
            if resultado:
                break

            # Se não conseguiu clicar no botão de editar post, tenta novamente
            else:

                # Incrementa o contador
                tentativas += 1

                # Recarrega a página
                driver.refresh()

        # Se não conseguiu clicar no botão de editar post após 3 tentativas, encerra o navegador
        if tentativas == 4:
            try:
                driver.quit()
            except:
                pass
        
        # Busca o arquivo HTML do Corpo do texto da convocação dos aptos/inaptos
        with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-wordpress\COMUNICADO_EMERGENCIAL.html", "r", encoding="utf-8") as f:
            html_content = f.read()
        
        # Faz a montagem do modelo de acordo com a disciplina
        if disciplina in CURSOS_TECNICOS:
            primeiro_paragrafo = '''<p style="text-align: justify">
                O Governo do Estado de Goiás, através da Secretaria de Estado da Educação, 
                diante da inexistência de Processo Seletivo Simplificado vigente no âmbito 
                desta Pasta e considerando a existência de déficits de professores nas unidades 
                escolares pertencentes ao <strong>município de @municipio@</strong>, jurisdicionado à Coordenação
                Regional de Educação de <strong>@regional@</strong>, informa que está recebendo currículos, 
                para seleção e contratação temporária com natureza emergencial para atender aos 
                interesses da Administração: <strong>01 (um) professor com formação em @disciplina@ 
                para cumprir jornada de trabalho semanal de @carga_horaria_aulas@ aulas no(s) turno(s) @turno@ no @lotacao@</strong>
                visando afastar eventuais prejuízos educacionais e/ou pedagógicos aos estudantes da Rede Estadual 
                de Educação de Goiás.
                </p>
            '''

            segundo_paragrafo = '''
                <p style="text-align: justify">
                A presente convocação justifica-se devido a @motivo@ pelo período de, aproximadamente, <strong>@qtd_meses@ meses</strong>.
                </p>
            '''
        elif disciplina in TRADUTORES:
            primeiro_paragrafo = '''<p style="text-align: justify">O Governo do Estado de Goiás, através da Secretaria de Estado da Educação, 
                diante da inexistência de Processo Seletivo Simplificado vigente no âmbito 
                desta Pasta e considerando a existência de déficits de professores nas unidades 
                escolares pertencentes ao <strong>município de @municipio@</strong>, jurisdicionado à Coordenação
                Regional de Educação de <strong>@regional@</strong>, informa que está recebendo currículos, 
                para seleção e contratação temporária com natureza emergencial para atender aos 
                interesses da Administração: <strong>01 (um) professor @disciplina@, preferencialmente graduado na área, 
                para cumprir jornada de trabalho semanal de @carga_horaria@ horas no(s) turno(s) @turno@ no @lotacao@</strong>
                visando afastar eventuais prejuízos educacionais e/ou pedagógicos aos estudantes da Rede Estadual 
                de Educação de Goiás.
                </p>
            '''

            segundo_paragrafo = '''
                <p style="text-align: justify">
                A presente convocação justifica-se por déficit causado pela efetivação de matrícula de estudante estrangeiro na unidade escolar.
                </p>
            '''

        elif disciplina == 'Intérprete de Libras':
            primeiro_paragrafo = '''<p style="text-align: justify">
                O Governo do Estado de Goiás, através da Secretaria de Estado da Educação, 
                diante da inexistência de Processo Seletivo Simplificado vigente no âmbito 
                desta Pasta e considerando a existência de déficits de professores nas unidades 
                escolares pertencentes ao <strong>município de @municipio@</strong>, jurisdicionado à Coordenação
                Regional de Educação de <strong>@regional@</strong>, informa que está recebendo currículos, 
                para seleção e contratação temporária com natureza emergencial para atender aos 
                interesses da Administração: 01 (um) professor, portador de Diploma de Graduação Bacharel em Libras; 
                ou Letras: Tradução e interpretação em Libras/Português; ou em Cursos Específicos na área, ministrados por 
                instituições reconhecidas pelo MEC, com aprovação no Exame de Proficiência para o Ensino de LIBRAS do MEC 
                (PROLIBRAS) ou avaliação do CAS/Goiânia, ou credenciadas por uma Secretaria de Educação, 
                <strong>para exercer a função 099 (Intérprete de Língua Brasileira de Sinais - LIBRAS)</strong> 
                e cumprir jornada de trabalho semanal de @carga_horaria@ horas semanais, no(s) turno(s) @turno@ no @lotacao@
                visando afastar eventuais prejuízos educacionais e/ou pedagógicos aos estudantes da Rede Estadual 
                de Educação de Goiás.
                </p>
            '''

            segundo_paragrafo = '''<p style="text-align: justify">
                A presente convocação justifica-se por déficit causado pela efetivação de matrícula na unidade escolar de estudante com deficiência auditiva.
                </p>
            '''
        else:
            primeiro_paragrafo = '''<p style="text-align: justify">
                O Governo do Estado de Goiás, através da Secretaria de Estado da Educação, 
                diante da inexistência de Processo Seletivo Simplificado vigente no âmbito 
                desta Pasta e considerando a existência de déficits de professores nas unidades 
                escolares pertencentes ao <strong>município de @municipio@</strong>, jurisdicionado à Coordenação
                Regional de Educação de <strong>@regional@</strong>, informa que está recebendo currículos, 
                para seleção e contratação temporária com natureza emergencial para atender aos 
                interesses da Administração: <strong>01 (um) professor para ministrar @carga_horaria_aulas@ 
                aulas (@carga_horaria@ horas) semanais de @disciplina@ e disciplinas afins, no(s) turno(s) @turno@ no @lotacao@</strong>
                visando afastar eventuais prejuízos educacionais e/ou pedagógicos aos estudantes da Rede Estadual 
                de Educação de Goiás.
                </p>
            '''

            segundo_paragrafo = '''
                <p style="text-align: justify">
                A presente convocação justifica-se devido a @motivo@ pelo período de, aproximadamente, <strong>@qtd_meses@ meses</strong>.
                </p>
            '''

        html_content = html_content.replace("PRIMEIRO PARAGRAFO", primeiro_paragrafo)
        html_content = html_content.replace("SEGUNDO PARAGRAFO", segundo_paragrafo)
        html_content = html_content.replace("@carga_horaria_aulas@", str(carga_horaria))
        html_content = html_content.replace("@carga_horaria@", str(ch_dict[int(carga_horaria)]))
        html_content = html_content.replace("@turno@", turno)
        
        # Caso seja déficit remove a frase contendo o tempo
        if motivo == "Déficit":
            html_content = html_content.replace(" pelo período de, aproximadamente, <strong>@qtd_meses@ meses</strong>", "")

        # Faz a troca dos placeholders
        html_content = html_content.replace("@motivo@", motivo)
        html_content = html_content.replace("@qtd_meses@", str(qtd_meses))
        html_content = html_content.replace("@regional@", regional)
        html_content = html_content.replace("@disciplina@", disciplina)
        html_content = html_content.replace("@municipio@", municipioo)
        html_content = html_content.replace("@email_afim@", email)
        html_content = html_content.replace("@lotacao@", lotacao)
        html_content = html_content.replace("@dia_publicacao@", publicacao)
        html_content = html_content.replace("@dia_encerramento@", encerramento)

        time.sleep(5)
        
        # Busca o frame que contém o HTML editável
        frames = driver.find_elements(By.TAG_NAME, "iframe")

        if not frames:
            raise Exception("Erro ao encontrar o frame de edição do conteúdo.")
        
        driver.switch_to.frame(frames[0])

        titulos = driver.find_elements(By.TAG_NAME, "h3")
        if not titulos:
            titulos = driver.find_elements(By.TAG_NAME, "h2")
            
        titulos[0].click()
        driver.switch_to.default_content()
        
        click_on_invisible_element(driver, (By.XPATH, "//*[text()='Editar']"))
        click_on_invisible_element(driver, (By.XPATH, "//*[text()='Ver']"))
        click_on_invisible_element(driver, (By.XPATH, "//*[text()='Código-fonte']"))
        caixasTexto = driver.find_elements(By.TAG_NAME, "textarea")
        caixasTexto = driver.find_elements(By.TAG_NAME, "textarea")
        caixasTexto[-1].click()
        caixasTexto[-1].send_keys(Keys.PAGE_UP)
        caixasTexto[-1].send_keys(Keys.ENTER)
        caixasTexto[-1].send_keys(Keys.PAGE_UP)
        caixasTexto[-1].send_keys(html_content)
        click(driver, (By.XPATH, "//*[text()='OK']"))
        click(driver, (By.XPATH, "//button[contains(@class, 'components-button is-next-40px-default-size is-primary')]"), verbose=False)

        # Espera o elemento que informa o sucesso do post ser renderizado para poder fechar o navegador
        while len(driver.find_elements(By.XPATH,'//div[contains(., "Post atualizado.")]'))==0:

            try:
                # Clica no botão de salvar e publicar
                click(driver, (By.XPATH, "//button[contains(@class, 'editor-post-publish-button__button')]"), verbose=False)

            except:
                # Tenta fechar a popup de autenticação
                if len(driver.find_elements(By.CSS_SELECTOR, 'button.wp-auth-check-close')) > 0:
                    click(driver, (By.CSS_SELECTOR, 'button.wp-auth-check-close'), retries=1, exception=False, verbose=False)

        # Aguarda 2 segundos para possibilitar verificação manual do sucesso da publicação
        time.sleep(2)
        driver.quit()
        return {"status": "success", "message": "Convocação emergencial publicada com sucesso.", "link": link}
    
    except Exception as e:
        
        return {"status": "error", "message": f"Erro ao gerar a convocação: {str(e)}"}