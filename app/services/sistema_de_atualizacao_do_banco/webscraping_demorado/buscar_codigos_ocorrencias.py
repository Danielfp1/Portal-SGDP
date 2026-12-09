# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import traceback
from datetime import datetime

# Imports de terceiros
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Imports locais
from app.config.db import db
from app.models.base.CodigoOcorrencia import CodigoOcorrencia
from app.utils.selenium_utils import iniciar_chrome, click_on_invisible_element, switch_to_frame
from app.utils.expresso_utils import realizar_login, realizar_login_portal_antigo
from app.utils.db_utils import set_ultima_atualizacao

# =================================================================================================================================================================
# Códigos das ocorrências
# =================================================================================================================================================================

def buscar_codigos_ocorrencias() -> dict:
    """
    Lê no RHNet o código, a descrição e a vigência dos tipos de ocorrência de cada grupo e grava em SGDP_CODIGOS_OCORRENCIAS.

    Returns:
        dict: Mensagem de sucesso e data da atualização.
    """

    try:

        # Códigos já gravados, para atualizar em vez de duplicar
        codigos_banco = {registro.codigo: registro for registro in CodigoOcorrencia.query.all()}

        with iniciar_chrome() as driver:
            driver.maximize_window()
            # Entra no RHNet
            # realizar_login(driver)
            realizar_login_portal_antigo(driver)
            click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
            janela_original = driver.current_window_handle

            for grupo in ["Afastamento", "Anotação Curricular", "Cadastro Funcional", "Condição Especial de Trabalho", "Exclusão", "Frequência",
                          "Inclusão", "Isenção", "Movimentação Funcional", "Opção", "Pagamento Especial", "Penalidade"]:

                # Guarda o botão "..." da tela anterior, para saber quando a tela do grupo terminou de carregar
                driver.switch_to.default_content()
                switch_to_frame(driver, (By.NAME, "principal"))
                botao_anterior = driver.find_elements(By.XPATH, '//input[@name="consultarTO" or @name="browser1"]')

                # Abre a tela do grupo pelo menu de ocorrências ("Cadastro Funcional" também aparece em outro menu)
                click_on_invisible_element(driver, (By.XPATH, f'//div[div[text()="Afastamento"] and div[text()="Penalidade"]]/div[text()="{grupo}"]'))
                if botao_anterior:
                    WebDriverWait(driver, 30).until(EC.staleness_of(botao_anterior[0]))

                # Abre a janela com a lista de tipos (o botão "..." se chama consultarTO em uns grupos e browser1 em outros)
                janelas = set(driver.window_handles)
                click_on_invisible_element(driver, (By.XPATH, '//input[@name="consultarTO" or @name="browser1"]'))
                WebDriverWait(driver, 30).until(lambda d: set(d.window_handles) - janelas)
                driver.switch_to.window((set(driver.window_handles) - janelas).pop())

                # Lê código, descrição, início e término da vigência de todas as linhas numa chamada só
                WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.NAME, "filtroGridRh")))
                linhas = driver.execute_script("""
                    return Array.from(document.getElementsByName('selRegistro')).map(function (radio) {
                        const celulas = radio.closest('tr').cells;
                        return [celulas[1].textContent.trim(), celulas[2].textContent.trim(), celulas[3].textContent.trim(), celulas[4].textContent.trim()];
                    });
                """)

                # Inclui os códigos novos e atualiza os que já existem (vigência sem data vem como "-" ou vazia)
                for codigo, ocorrencia, inicio, termino in linhas:
                    registro = codigos_banco.get(int(codigo))
                    if not registro:
                        registro = CodigoOcorrencia(codigo=int(codigo))
                        db.session.add(registro)
                    registro.ocorrencia = ocorrencia.replace("​", "")  # Alguns nomes no RHNet têm um espaço invisível, que o banco gravaria como "?"
                    registro.grupo_ocorrencia = grupo
                    registro.inicio_vigencia = datetime.strptime(inicio, "%d/%m/%Y").date() if "/" in inicio else None
                    registro.termino_vigencia = datetime.strptime(termino, "%d/%m/%Y").date() if "/" in termino else None

                logging.info(f"Códigos das ocorrências: {len(linhas)} tipos lidos em {grupo}.")

                # Fecha a janela da lista e volta para a tela do RHNet
                driver.close()
                driver.switch_to.window(janela_original)

        # Grava tudo de uma vez, depois de ler todos os grupos
        db.session.commit()
        set_ultima_atualizacao("SGDP_CODIGOS_OCORRENCIAS")

        return {"message": "Códigos das ocorrências atualizados com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}

    except Exception as e:

        # Desfaz o que não foi gravado e deixa o erro subir, para a página do Sistema de Atualização do Banco mostrar "Erro"
        db.session.rollback()
        logging.error(f"Erro ao buscar os códigos das ocorrências no RHNet: {e}\n{traceback.format_exc()}")
        raise


if __name__ == "__main__":
    from app.config.config import create_context
    with create_context().app_context():
        buscar_codigos_ocorrencias()
