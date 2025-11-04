# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import logging
from datetime import datetime
import time

# Imports de terceiros
import pandas as pd

# Imports locais
try:
    from app.config.requests import requests_session
    from app.utils.selenium_utils import *
    from app.utils.sei_utils import realizar_login_with_credentials, get_unidades_usuario, trocar_unidade, buscar_processos_abertos_unidade
    from app.utils.db_utils import set_ultima_atualizacao
    from app.models.base.ProcessosSEI import ProcessosSEI
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais
    from app.config.config import create_context
    from app.config.requests import requests_session
    from app.utils.selenium_utils import *
    from app.utils.sei_utils import realizar_login_with_credentials, get_unidades_usuario, trocar_unidade, buscar_processos_abertos_unidade
    from app.utils.db_utils import set_ultima_atualizacao
    from app.models.base.ProcessosSEI import ProcessosSEI
    from app.config.db import db

# ==================================================================================================================================================================
# Variáveis globais
# ==================================================================================================================================================================


# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================


def buscar_processos_sei():

    # Inicia o SEI
    driver = iniciar_chrome(implicit_wait=10)
    realizar_login_with_credentials(driver, os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP'), os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP'))

    # Verifica as unidades habilitadas para o usuário
    unidades = get_unidades_usuario(driver)

    # Inicia a extração dos processos abertos nas unidades habilitadas para o usuário
    start_time = time.time()
    processos_unidades = {}
    for unidade in unidades:

        # Reinicia o driver a cada 10 minutos para reiniciar a sessão do SEI
        if time.time() - start_time > 10 * 60:
            driver.quit()
            driver = iniciar_chrome(implicit_wait=10)
            realizar_login_with_credentials(driver, os.getenv('USUARIO_SEI_SUPERINTENDENTE_SGDP'), os.getenv('SENHA_SEI_SUPERINTENDENTE_SGDP'))
            start_time = time.time()

        # Extrai os processos abertos da unidade
        processos = buscar_processos_abertos_unidade(driver, unidade['sigla'])
        processos_unidades[unidade['sigla']] = processos
        logging.info(f"Unidade: {unidade['sigla']} - Processos abertos: {len(processos)}")

    # Organiza os dados em um dataframe
    df_processos = pd.DataFrame()
    for unidade, processos in processos_unidades.items():
        df_temp = pd.DataFrame(processos)
        df_temp['unidade'] = unidade
        df_processos = pd.concat([df_processos, df_temp], ignore_index=True)

    # Envia para a base de dados
    for i in df_processos.index:
        processo = ProcessosSEI(data=datetime.now().date(),
                                unidade=df_processos.at[i, 'unidade'],
                                processo=df_processos.at[i, 'processo'],
                                atribuicao=df_processos.at[i, 'atribuicao'],
                                anotacao=df_processos.at[i, 'anotacao'],
                                tipo=df_processos.at[i, 'tipo'],
                                especificacao=df_processos.at[i, 'especificacao'],
                                prioridade=df_processos.at[i, 'prioridade'],
                                interessados=df_processos.at[i, 'interessados'],
                                observacao=df_processos.at[i, 'observacao'],
                                controle_de_prazo=df_processos.at[i, 'controle_de_prazo'],
                                para_devolver=df_processos.at[i, 'para_devolver'],
                                aguardando_retorno=df_processos.at[i, 'aguardando_retorno'],
                                ultima_movimentacao=int(df_processos.at[i, 'ultima_movimentacao']),
                                marcadores=df_processos.at[i, 'marcadores'])
        db.session.add(processo)
    db.session.commit()
    df_processos.to_excel(os.path.join(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\documentos\Sistema de Processos\Processos Abertos", f'Processos {datetime.now().strftime("%d-%m-%Y")}.xlsx'), index=False)
    set_ultima_atualizacao("SGDP_PROCESSOS_SEI")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


# =================================================================================================================================================================
# Script
# =================================================================================================================================================================


if __name__ == "__main__":

    # Configura o ambiente
    app = create_context()
    with app.app_context():

        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/login_api/autenticacao', json={"username": os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR"), "password": os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")}, headers={"Content-Type": "application/json"})
        data = response.json()
        requests_session.headers.update({"Authorization": f'Bearer {data["jwt"]}'})

        # Executa a função
        buscar_processos_sei()