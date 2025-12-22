# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para ler os PDFs de fichas financeiras baixados do RHNet e calcular a carga horária dos servidores."""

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
from Calculo_CH_Felipe import *

# =================================================================================================================================================================
# Constantes
# =================================================================================================================================================================

EXCEL_FILE_PATH =r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Aposentadoria\Importação CH\Método Felipe\Planilhas\VENCIMENTOS MAGISTÉRIO_1993-2014.xlsx"

# =================================================================================================================================================================
# Funções
# =================================================================================================================================================================

if __name__ == "__main__":
    
    # Cria o contexto da aplicação
    app = create_context()
    with app.app_context():
        
        # Cria a calculadora do Felipe
        if EXCEL_FILE_PATH is None:
            sys.exit(1)
        try:
            root = ThemedTk(theme="vista")
        except Exception:
            root = tk.Tk()
        calculadora = CalculadoraCHApp(root)

        # Lê o excel com os cpfs e vínculos
        df = pd.read_excel(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Aposentadoria\Importação CH\Método Felipe\Planilhas\PROFESSORES ATIVOS.xlsx", dtype=str)
        for index in df.index:
            
            # Lê os dados da linha
            cpf = df.at[index, 'cpf']
            vinculo = df.at[index, 'vinculo']
            
            # Calcula a CH
            logging.info(f"Calculando CH de {cpf} ({vinculo})...")
            CH = calculadora.parse_pdf(rf"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Aposentadoria\Importação CH\Método Felipe\Fichas Financeiras\{cpf}_{vinculo}.pdf")