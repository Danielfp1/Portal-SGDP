# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de inscrições do processo seletivo simplificado com os dados do arquivo Excel passado pela SEAD."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
import logging
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func, or_
import pandas as pd
from sqlalchemy.orm.attributes import flag_modified

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import remover_caracteres_especiais
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
from app.utils.sfr_utils import sugerir_dados_para_insercao_no_sfr
from app.utils.mdl_utils import consultar_modulacao_servidor, realizar_login
from app.utils.selenium_utils import iniciar_chrome

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================


# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Inicia o navegador
        driver = iniciar_chrome()
        realizar_login(driver)

        # Busca as pendências ocultadas
        pendencias = PendenciaSFR.query.filter(PendenciaSFR.status == "Ocultado").all()

        # Verifica o porquê de cada pendência ter sido ocultada
        motivos = []
        for pendencia in pendencias:

            # Busca as informações sobre os vínculos ativos do servidor
            modulacoes = {}
            df_servidor_vinculos = pd.DataFrame()
            for vinculo in pendencia.servidor.vinculos:

                # Consulta a modulação atual do servidor
                dados_mdl = consultar_modulacao_servidor(driver, pendencia.servidor.cpf, vinculo.vinculo)
                dados_mdl["vinculo"] = vinculo.vinculo
                modulacoes[vinculo.vinculo] = dados_mdl

            # Sugere os dados para inserção no SFR
            sugestoes = sugerir_dados_para_insercao_no_sfr(modulacoes)

            # Coloca como pendente se estiver modulado
            if sugestoes['modulado']:
                logging.info(f"Pendência do servidor {pendencia.servidor.cpf} alterada para Pendente (Modulado).")
                flag_modified(pendencia, "dados")
                pendencia.dados["modulacoes"] = modulacoes
                pendencia.tipo = "Inclusão"
                pendencia.status = "Pendente"
                pendencia.save()