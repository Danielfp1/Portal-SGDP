from app.utils.selenium_utils import iniciar_firefox
from app.utils.expresso_utils import realizar_login

driver = None
sessao_expresso = False
sessao_mdl = False

def iniciar_bot_expresso():

    global driver
    global sessao_expresso

    # Inicia o driver se ele não estiver iniciado
    if not sessao_expresso:
        driver = iniciar_firefox()
        realizar_login(driver)
        sessao_expresso = True
    else:
        try:
            driver.get("https://aplicacoes.expresso.go.gov.br/")
        except:
            driver = iniciar_firefox()

    return driver