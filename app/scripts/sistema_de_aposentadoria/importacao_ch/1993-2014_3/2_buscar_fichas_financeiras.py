# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar a ficha financeira dos professores exportados em 1."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import sys
import os

# Imports de terceiros
import pandas as pd
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import db
from app.config.config import create_context
from app.utils.selenium_utils import *
from app.utils.expresso_utils import *
from app.utils.rhnet_utils import *

# =================================================================================================================================================================
# Constantes
# =================================================================================================================================================================

DOWNLOAD_PATH = os.path.abspath(os.path.join("tmp", "Sistema de Aposentadoriaa", "Fichas Financeiras"))
os.makedirs(DOWNLOAD_PATH, exist_ok=True)

STORAGE_PATH = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Aposentadoria\Importação CH\Método Felipe\Fichas Financeiras"

# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()
    with app.app_context():
        
        # Inicia o driver
        driver = iniciar_chrome(download_path=DOWNLOAD_PATH)
        realizar_login(driver)
        acessar_rhnet(driver)

        # Lê o excel com os cpfs e vínculos
        df = pd.read_excel(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Aposentadoria\Importação CH\Método Felipe\Planilhas\PROFESSORES ATIVOS.xlsx", dtype=str)
        for index in df.index:
            
            # Pega os dados da linha
            cpf = df.at[index, 'cpf']
            vinculo = df.at[index, 'vinculo']
            
            # Checa se já existe a ficha financeira
            if os.path.exists(os.path.join(STORAGE_PATH, f"{cpf}_{vinculo}.pdf")):
                print(f"Ficha financeira de {cpf} ({vinculo}) já existe. Pulando...")
                continue
            
            # Baixa a ficha financeira
            logging.info(f"Baixando ficha financeira de {cpf} - ({vinculo})...")
            while not baixar_ficha_financeira_anual_completa(driver, cpf, DOWNLOAD_PATH, STORAGE_PATH, f"{cpf}_{vinculo}.pdf"):
                logging.warning(f"Falha ao baixar a ficha financeira de {cpf} - ({vinculo}). Tentando novamente...")
                time.sleep(2)
            
            
        