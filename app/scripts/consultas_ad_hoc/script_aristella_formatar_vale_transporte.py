# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.utils.formatacoes_utils import formatar_cpf
from app.models.base.Servidor import Servidor

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Lê os dados
        df = pd.read_csv(r"C:\Users\02379883130\Downloads\V.T. JULHO_2025\V.T. JULHO_2025\072025_GERAL.txt", header=None, sep="|")
        df = df.drop(columns=1)

        # Busca os dados necessários
        # 55555555555|JOAO ANTONIO DA SILVA|MARIA DE FATIMA DA SILVA|19/03/1982||M
        # CPF - NOME DO SERVIDOR - NOME DA MÃE - DATA DE NASCIMENTO E SEXO
        for i in df.index:
            cpf_formatado = formatar_cpf(str(df.at[i, 0]))
            servidor = Servidor.query.filter_by(cpf=cpf_formatado).first()
            df.at[i, "nome"] = servidor.nome if servidor else ""
            df.at[i, "nome_mae"] = servidor.nome_mae if servidor else ""
            df.at[i, "data_nascimento"] = servidor.data_nascimento.strftime("%d/%m/%Y") if servidor else ""
            df.at[i, "vazio"] = ""
            df.at[i, "sexo"] = servidor.sexo if servidor else ""

        # # Exporta para Excel
        df.to_csv("funcionarios.txt", index=False, sep="|")
