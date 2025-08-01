# Imports padrões
import os
import sys
import unicodedata
from datetime import datetime
import time
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from app.utils.selenium_utils import find, click, remove_implicit_wait_for
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

# Imports locais
from app.config.config import create_context
from app.services.sistema_do_processo_seletivo_simplificado.lancar_convocacoes import faz_login_wp
from app.config.requests import requests_session

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        try:
            disciplina = "Português"
            municipio = "ANAPOLIS/GO"
            email = "afim@seduc.com.br"
            lotacao = "C.E. JOSE MARINHA"
            publicacao = datetime.now().date().strftime("%d/%m/%Y")

            # Faz login no site
            driver = faz_login_wp()

            # Busca a regional no banco
            response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/buscar_regional_convocacao", json={"municipio": "ANAPOLIS/GO"})
            data = response.json()

            if data["status"] == "error":
                raise Exception("Não foi possivel buscar a regional.")

            regional = unicodedata.normalize('NFD', data['regional']).encode('ascii', 'ignore').decode('utf-8')
            # Acessa a página de convocação da regional
            driver.get(f"https://goias.gov.br/educacao/{regional}")

            # Fecha o aviso de cookies
            botao_cookies = find(driver=driver, locator=(By.CSS_SELECTOR, "button.cky-btn-accept"), retries=1, exception=False, verbose=False)
            if botao_cookies:
                click(driver=driver, locator=(By.CSS_SELECTOR, "button.cky-btn-accept"), retries=3, exception=False, verbose=False)

            # Recarrega a página até conseguir clicar no botão de editar pq as vezes demora pra contabilizar o login  
            driver.implicitly_wait(0.25)
            tentativas = 0
            for i in range(3):
            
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
            if tentativas == 3:
                try:
                    driver.quit()
                except:
                    pass
            
            # Busca o arquivo HTML do Corpo do texto da convocação dos aptos/inaptos
            with open(r"C:\Users\06343161171\Desktop\EMERGENCIAL.html", "r", encoding="utf-8") as f:
                # Define e lê o corpo do texto
                html_content = f.read()

            html_content.replace("@regional@", regional)
            html_content.replace("@disciplina@", disciplina)
            html_content.replace("@email@", email)
            html_content.replace("@lotacao@", lotacao)
            html_content.replace("@dia_publicacao@", publicacao)
            html_content.replace("@dia_encerramento@", "encerramento")

            # Insere o html personalizado na página e "publica" a convocação 
            click(driver, (By.ID, ":r1:"), retries=2, delay=1)
            click(driver, (By.XPATH, "//button[contains(@class, 'editor-block-list-item-html')]"), retries=2, delay=1)
            driver.implicitly_wait(0.25) # Reduz o implicitly wait nessa parte pra ficar mais rápido
            text_area = driver.find_elements(By.XPATH, "//textarea[@placeholder='Escreva HTML…']")[-1]
            while text_area.get_attribute("value") != html_content:
                driver.execute_script("arguments[0].value = arguments[1];", text_area, html_content)
            text_area.send_keys(Keys.ENTER)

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

        
        except Exception as e:
            {"status": "error", "message": str(e)}