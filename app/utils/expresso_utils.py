# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões


# Imports de terceiros
import os
from time import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Imports locais
from app.config.socketio import socketio
from app.utils.selenium_utils import click, send_keys, clear

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def realizar_login(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    """
    Realiza o login no sistema Expresso.

    Args:
        driver (WebDriver): Instância do WebDriver.
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Acessa a página de login
    driver.get("https://aplicacoes.expresso.go.gov.br/")

    max_tentativas = 2
    for tentativa in range(1, max_tentativas + 1):
        try:
            # Garante que os campos de usuário/senha estão visíveis
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "usernameUserInput"))
            )

            # Envia o usuário
            clear(driver, (By.ID, "usernameUserInput"))
            send_keys(driver, (By.ID, "usernameUserInput"), os.getenv("usuario_Expresso"))

            # Envia a senha
            clear(driver, (By.ID, "password"))
            send_keys(driver, (By.ID, "password"), os.getenv("senha_Expresso"))

            # Clica no botão de login
            click(driver, (By.ID, "sign-in-button"))

            # Aguarda o resultado (Termos, Erro ou Sucesso)
            WebDriverWait(driver, 15).until(EC.any_of(
                EC.presence_of_element_located((By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]')),
                EC.presence_of_element_located((By.XPATH, '//*[contains(text(), "Falha na autenticação")]')),
                EC.presence_of_element_located((By.XPATH, '//*[contains(text(), "Login falhou")]')),
                EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]'))
            ))

            # Verifica se deu erro de autenticação
            erro_auth = driver.find_elements(By.XPATH, '//*[contains(text(), "Falha na autenticação") or contains(text(), "Login falhou")]')
            if len(erro_auth) > 0:
                if tentativa < max_tentativas:
                    print(f"Tentativa {tentativa} falhou por autenticação. Tentando novamente...")
                    continue
                else:
                    break

            # Se os Termos de Uso aparecerem, rola e clica
            termos = driver.find_elements(By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]')
            if len(termos) > 0:
                try:
                    driver.execute_script("""
                        const scrollableDiv = document.querySelector('.texto-termos');
                        if (scrollableDiv) {
                            scrollableDiv.scrollTop = scrollableDiv.scrollHeight;
                        }
                    """)
                    time.sleep(1)
                except Exception as e:
                    print(f"Erro ao rolar os termos de uso: {e}")

                click(driver, (By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]'))

            # Aguarda confirmação final de sucesso
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]'))
            )
            # Verifica se o login foi realizado com sucesso
            if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

                # Retorna True se o login foi realizado com sucesso
                return True

        except Exception as e:
            print(f"Tentativa {tentativa} encontrou exceção: {e}")
            if tentativa == max_tentativas:
                break

            # Recarrega a página para reiniciar o fluxo limpo na 2ª tentativa
            driver.get("https://aplicacoes.expresso.go.gov.br/")
            time.sleep(2)

    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'Expresso', 'message': 'Tempo de espera excedido.'})

    # Se o login falhou, lança exceção
    if exception:
        raise Exception("Erro ao realizar login no sistema Expresso.")
    
    # Retorna False se o login falhou
    return False


def realizar_login_portal_antigo(driver: webdriver, exception: bool = True, socket: bool = True, goias_prev: bool = False) -> bool:
    """
    Realiza o login no sistema Expresso.

    Args:
        driver (WebDriver): Instância do WebDriver.
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Acessa a página de login
    driver.get("https://portal.go.gov.br/pas-acesso-app/app/#/apps")

    # Envia o usuário
    clear(driver, (By.ID, "username"))
    send_keys(driver, (By.ID, "username"), os.getenv("usuario_Expresso") if not goias_prev else os.getenv("usuario_ExpressoGoiasPrev"))

    # Envia a senha
    clear(driver, (By.ID, "password"))
    send_keys(driver, (By.ID, "password"), os.getenv("senha_Expresso") if not goias_prev else os.getenv("senha_ExpressoGoiasPrev"))

    # Clica no botão de login
    click(driver, (By.NAME, 'submit'))

    # Verifica se o login foi realizado com sucesso
    WebDriverWait(driver, 15).until(EC.any_of(
        EC.presence_of_element_located((By.XPATH, '//*[text()="Login falhou! Favor verifique o usuário e senha e tente novamente."]')),
        EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]'))))

    # Verifica se o login foi realizado com sucesso
    if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

        # Retorna True se o login foi realizado com sucesso
        return True
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'Expresso', 'message': 'Tempo de espera excedido.'})

    # Se o login falhou, lança exceção
    if exception:
        raise Exception("Erro ao realizar login no sistema Expresso.")
    
    # Retorna False se o login falhou
    return False


def realizar_login_with_credentials(driver: webdriver, username: str, senha: str, exception: bool = True, socket: bool = True) -> bool:
    """
    Realiza o login no sistema Expresso com as credenciais fornecidas. Necessário quando trabalhando com processos fora do contexto do Flask.

    Args:
        driver (WebDriver): Instância do WebDriver.
        username (str): Nome de usuário.
        senha (str): Senha do usuário.
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Acessa a página de login
    driver.get("https://aplicacoes.expresso.go.gov.br/")

    max_tentativas = 2
    for tentativa in range(1, max_tentativas + 1):
        try:
            # Garante que os campos de usuário/senha estão visíveis
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "usernameUserInput"))
            )

            # Envia o usuário
            clear(driver, (By.ID, "usernameUserInput"))
            send_keys(driver, (By.ID, "usernameUserInput"), username)

            # Envia a senha
            clear(driver, (By.ID, "password"))
            send_keys(driver, (By.ID, "password"), senha)

            # Clica no botão de login
            click(driver, (By.ID, "sign-in-button"))

            # Aguarda para ver se aparece os Termos de Uso ou Erro de Autenticação ou Sucesso
            WebDriverWait(driver, 15).until(EC.any_of(
                EC.presence_of_element_located((By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]')),
                EC.presence_of_element_located((By.XPATH, '//*[contains(text(), "Falha na autenticação")]')),
                EC.presence_of_element_located((By.XPATH, '//*[contains(text(), "Login falhou")]')),
                EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]'))
            ))

            # Verifica se deu erro de autenticação
            erro_auth = driver.find_elements(By.XPATH, '//*[contains(text(), "Falha na autenticação") or contains(text(), "Login falhou")]')
            if len(erro_auth) > 0:
                if tentativa < max_tentativas:
                    print(f"[Thread Login] Tentativa {tentativa} falhou por autenticação. Tentando novamente...")
                    continue
                else:
                    break

            # Se os Termos de Uso aparecerem, rola até o final e clica
            termos = driver.find_elements(By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]')
            if len(termos) > 0:
                try:
                    driver.execute_script("""
                        const scrollableDiv = document.querySelector('.texto-termos');
                        if (scrollableDiv) {
                            scrollableDiv.scrollTop = scrollableDiv.scrollHeight;
                        }
                    """)
                    time.sleep(1)
                except Exception as e:
                    print(f"Erro ao rolar os termos de uso: {e}")

                click(driver, (By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]'))

            # Aguarda a confirmação final de sucesso
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]'))
            )

            # Verifica se o login foi realizado com sucesso
            if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

                # Retorna True se o login foi realizado com sucesso
                return True

        except Exception as e:
            print(f"[Thread Login] Tentativa {tentativa} encontrou exceção: {e}")
            if tentativa == max_tentativas:
                break

            # Recarrega a página para reiniciar o fluxo limpo na 2ª tentativa
            driver.get("https://aplicacoes.expresso.go.gov.br/")
            time.sleep(2)

    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'Expresso', 'message': 'Falha na autenticação ou tempo excedido nas threads.'})

    # Se o login falhou, lança exceção
    if exception:
        raise Exception("Erro ao realizar login no sistema Expresso via credenciais.")
    
    # Retorna False se o login falhou
    return False

def realizar_login_portal_antigo_with_credentials(driver: webdriver, username: str, senha: str, exception: bool = True, socket: bool = True, goias_prev: bool = False) -> bool:
    """
    Realiza o login no sistema Expresso.

    Args:
        driver (WebDriver): Instância do WebDriver.
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Acessa a página de login
    driver.get("https://portal.go.gov.br/pas-acesso-app/app/#/apps")

    # Envia o usuário
    clear(driver, (By.ID, "username"))
    send_keys(driver, (By.ID, "username"), username)

    # Envia a senha
    clear(driver, (By.ID, "password"))
    send_keys(driver, (By.ID, "password"), senha)

    # Clica no botão de login
    click(driver, (By.NAME, 'submit'))

    # # Verifica se o login foi realizado com sucesso
    # WebDriverWait(driver, 5).until(EC.any_of(
    #     EC.presence_of_element_located((By.XPATH, '//*[text()="Login falhou! Favor verifique o usuário e senha e tente novamente."]')),
    #     EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]'))))

    # Verifica se o login foi realizado com sucesso
    if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

        # Retorna True se o login foi realizado com sucesso
        return True
    
    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'Expresso', 'message': 'Tempo de espera excedido.'})

    # # Se o login falhou, lança exceção
    # if exception:
    #     raise Exception("Erro ao realizar login no sistema Expresso.")
    
    # Retorna False se o login falhou
    return False

def realizar_login_superintendente(driver: webdriver, exception: bool = True, socket: bool = True) -> bool:
    """
    Realiza o login no sistema Expresso.

    Args:
        driver (WebDriver): Instância do WebDriver.
        exception (bool): Se True, lança exceção em caso de erro.
        socket (bool): Se True, envia mensagens de erro para o frontend.

    Returns:
        bool: Indica se o login foi realizado com sucesso.
    """

    # Acessa a página de login
    driver.get("https://aplicacoes.expresso.go.gov.br/")

    max_tentativas = 2
    for tentativa in range(1, max_tentativas + 1):
        try:
            # Garante que os campos de usuário/senha estão visíveis
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "usernameUserInput"))
            )

            # Envia o usuário
            clear(driver, (By.ID, "usernameUserInput"))
            send_keys(driver, (By.ID, "usernameUserInput"), os.getenv("USUARIO_RHNET_SUPERINTENDENTE_SGDP"))

            # Envia a senha
            clear(driver, (By.ID, "password"))
            send_keys(driver, (By.ID, "password"), os.getenv("SENHA_RHNET_SUPERINTENDENTE_SGDP"))

            # Clica no botão de login
            click(driver, (By.ID, "sign-in-button"))

            # Aguarda o resultado (Termos, Erro ou Sucesso)
            WebDriverWait(driver, 15).until(EC.any_of(
                EC.presence_of_element_located((By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]')),
                EC.presence_of_element_located((By.XPATH, '//*[contains(text(), "Falha na autenticação")]')),
                EC.presence_of_element_located((By.XPATH, '//*[contains(text(), "Login falhou")]')),
                EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]'))
            ))

            # Verifica se deu erro de autenticação
            erro_auth = driver.find_elements(By.XPATH, '//*[contains(text(), "Falha na autenticação") or contains(text(), "Login falhou")]')
            if len(erro_auth) > 0:
                if tentativa < max_tentativas:
                    print(f"Tentativa {tentativa} falhou por autenticação. Tentando novamente...")
                    continue
                else:
                    break

            # Se os Termos de Uso aparecerem, rola e clica
            termos = driver.find_elements(By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]')
            if len(termos) > 0:
                try:
                    driver.execute_script("""
                        const scrollableDiv = document.querySelector('.texto-termos');
                        if (scrollableDiv) {
                            scrollableDiv.scrollTop = scrollableDiv.scrollHeight;
                        }
                    """)
                    time.sleep(1)
                except Exception as e:
                    print(f"Erro ao rolar os termos de uso: {e}")

                click(driver, (By.XPATH, '//*[text()="Li e concordo com os termos de Uso"]'))

            # Aguarda confirmação final de sucesso
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.XPATH, '//*[text()="Sistema de Frequência"]'))
            )
            # Verifica se o login foi realizado com sucesso
            if len(driver.find_elements(By.XPATH, '//*[text()="Sistema de Frequência"]')) > 0:

                # Retorna True se o login foi realizado com sucesso
                return True

        except Exception as e:
            print(f"Tentativa {tentativa} encontrou exceção: {e}")
            if tentativa == max_tentativas:
                break

            # Recarrega a página para reiniciar o fluxo limpo na 2ª tentativa
            driver.get("https://aplicacoes.expresso.go.gov.br/")
            time.sleep(2)

    # Envia mensagem de erro para o frontend de acordo com a flag socket
    if socket:
        socketio.emit('login_error', {'sistema': 'Expresso', 'message': 'Tempo de espera excedido.'})

    # Se o login falhou, lança exceção
    if exception:
        raise Exception("Erro ao realizar login no sistema Expresso.")
    
    # Retorna False se o login falhou
    return False