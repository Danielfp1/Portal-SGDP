# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros

# Imports locais
from app.utils.selenium_utils import *
from app.utils.sei_utils import *
from app.config.config import create_context

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria o contexto
    app = create_context()
    with app.app_context():

        # Testa as funções do SEI Utils
        driver = iniciar_chrome()
        realizar_login(driver)

        verificar_por_aviso(driver)
        trocar_unidade(driver, 'SEDUC/SGDP-15916')
        buscar_processo(driver, '202500006017260')