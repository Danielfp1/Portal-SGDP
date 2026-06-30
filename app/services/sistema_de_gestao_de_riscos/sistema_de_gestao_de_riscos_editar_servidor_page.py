# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# # Imports padrões
# import os
# import time
# import logging

# # Imports de terceiros
# from selenium import webdriver
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait, Select
# from selenium.webdriver.support import expected_conditions as EC
# from sqlalchemy import text
# from flask import session

# # Imports locais
# from app.config.requests import requests_session
# from app.utils.selenium_utils import alert_is_present, click_on_invisible_element, iniciar_chrome, switch_to_frame, click, send_keys, clear
# from app.utils.log_utils import registrar_log
# from app.config.db import db
# from app.utils.mdl_utils import realizar_login, consultar_modulacao_servidor
# from app.config.socketio import socketio
# from ..sistema_de_gestao_de_riscos.sistema_de_gestao_de_riscos_alocar_setores_page_importar_servidores import importar_setores_sgg, importar_funcoes_servidores_service
# from ...models.sistema_de_gestao_de_riscos.Funcionario import Funcionario

# # =================================================================================================================================================================
# # Funções
# # =================================================================================================================================================================

# def importar_servidores_editar_service() -> list:
    # """
    # Aloca os setores dos servidores.

    # Args:
        # codigo_estabelecimento (int): Código da escola, do sistema do SGG, para buscar os servidores.
        # mudancas (list): Lista de servidores a alocar os setores.

    # Returns:
        # dict: Resultado da operação com status e mensagem se erro; ou dados se sucesso.
    # """
    # # Busca os servidores únicos para edição salvos na sessão, vindo da página de alocar servidores
    # if "servidores_editar" not in session:
        # return []
    # servidores_editar = session["servidores_editar"]

    # return servidores_editar
    # # ========================================================================================================


# def remover_servidor_lista_servidores_editar_service(codigo_rh: int) -> None:
    # _servidores_editar = session["servidores_editar"]
    # servidores_editar = [
        # servidor
        # for servidor in _servidores_editar
        # if servidor["codigo_rh"] != codigo_rh
    # ]

    # session["servidores_editar"] = servidores_editar


# def buscar_servidor_details(codigo_rh: str):
    # # Aceita apenas números
    # try:
        # codigo_rh = int(codigo_rh)

        # servidor = buscar_servidor(codigo_rh)
        # servidor["escola"] = buscar_escola_servidor(servidor["id_empresa"])
        # setores_escola = importar_setores_sgg(servidor["id_empresa"])
        # servidor = importar_funcoes_servidores_service([servidor], setores_escola)[0]

        # return servidor, setores_escola

    # except Exception as e:
        # logging.error(f"Erro ao alocar setor para o servidor {codigo_rh}: {str(e)}")
        # raise Exception(rf"Vínculo de servidor inválido. Vínculo: {codigo_rh}")


# def buscar_servidor(codigo_rh: int):
    # response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sgg_api/buscar_servidor',
                                        # json={
                                            # "vinculo": codigo_rh,
                                            # "jsonify": True
                                        # }, timeout=300)
    # response = response.json()

    # if response["status"] != "success":
        # raise Exception(response["message"])
    # servidor = response["data"]

    # return servidor


# def buscar_escola_servidor(id_empresa: int) -> str:
    # response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sgg_api/buscar_empresa_ByCodigo',
                                        # json={
                                            # "codigo_empresa": id_empresa,
                                            # "jsonify": True
                                        # }, timeout=300)
    # response = response.json()

    # # Verifica se houve erro
    # if response["status"] != "success":
        # raise Exception(response["message"])
    # e = response["data"]

    # return e[0]["nome"]


# def editar_servidor_sgg(funcionario: Funcionario):
    # response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sgg_api/alterar_servidor',
                                        # json={
                                            # "servidor": funcionario.to_dict(),
                                            # "jsonify": True
                                        # }, timeout=300)
    # response = response.json()

    # # Verifica se houve erro
    # if response["status"] != "success":
        # raise Exception(response["message"])
    # servidor = response["data"]

    # return servidor["codigo_rh"]