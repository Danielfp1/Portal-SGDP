from app.services.sistema_de_cadastro_de_processos.gefop.etapa_final_lote import finalizar_vinculo_rhnet
from app.utils.selenium_utils import iniciar_chrome
from app.services.sistema_de_cadastro_de_processos.gefop.gefop_rhnet_lote import click_on_invisible_element, navigate_to_ocorrencias_servidor
import time
import logging
from selenium.webdriver.common.by import By
from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo

def executar_lote_finalizar(processos, mes, ano):
    """
    Executa a automação para uma lista de processos, um por vez.
    
    Args:
        processos: Lista de dicionários com 'processo', 'cpf', 'vinculo'
    
    Returns:
        Lista de resultados para cada processo
    """
    results = []
    driver = None

    try:
        # Iniciamos o driver UMA VEZ para o lote todo
        driver = iniciar_chrome()
        driver.maximize_window()

        if not realizar_login(driver):
        # if not realizar_login_portal_antigo(driver):
            raise Exception("Falha no login do RHNet (Expresso).")

        click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))

        time.sleep(1)

        if not navigate_to_ocorrencias_servidor(driver):
            raise Exception("Falha na navegação do RHNet.")
        
        for proc in processos:
            processo = proc.get('processo')
            cpf = proc.get('cpf')
            vinculo = proc.get('vinculo')
            tipo_aposentadoria = proc.get('tipo_aposentadoria')
            portaria = proc.get('portaria')
            data_publicacao = proc.get('data_publicacao')
            
            # Passamos o driver ativo. O 'gerar_docs' usará este e NÃO irá fechá-lo.
            result = finalizar_vinculo_rhnet(processo, cpf, vinculo, tipo_aposentadoria, portaria, data_publicacao, mes, ano, driver=driver)
            
            results.append({
                'processo': processo,
                'success': result.get('success', False),
                'message': result.get('message', ''),
                'steps': result.get('steps', {}),
                'data': result.get('data', {})
            })
            
    except Exception as e:
        logging.error(f"Erro crítico na execução do lote: {str(e)}")
        # Sem nenhum processo feito, o erro vai para a tela; com processos feitos, devolve os resultados para gravar o status deles
        if not results:
            raise
    finally:
        # O driver só é fechado aqui, após o loop terminar ou em caso de erro grave
        if driver:
            driver.quit()
    
    return results