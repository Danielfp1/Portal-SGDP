import logging
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from app.utils.sei_utils import buscar_processo, verificar_por_aviso, trocar_unidade
from app.services.sistema_de_cadastro_de_processos.suap.sei import UNIT_SIGLA, abrir_arvore, realizar_login_sei

def select_processo_sei(driver, process_number):
    try:
        # O lote usa o mesmo Chrome em todos os processos: o realizar_login_sei não loga de novo se a sessão já existe
        if not realizar_login_sei(driver, exception=False, socket=False):
            raise Exception('Login falhou no SEI. Verifique suas credenciais.')

        verificar_por_aviso(driver)

        trocar_unidade(driver, UNIT_SIGLA)

        if not buscar_processo(driver, process_number, exception=False):
            raise Exception(f'Processo {process_number} não encontrado no SEI.')

        abrir_arvore(driver)

        return process_number

    except (NoSuchElementException, TimeoutException) as e:
        logging.error(f"Erro ao abrir o processo {process_number} no SEI: {e}")
        return False
