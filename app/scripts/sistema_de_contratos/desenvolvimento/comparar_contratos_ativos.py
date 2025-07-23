# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para verificar os contratos temporários que estão no relatório do RHNet que não estão no banco de dados."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func


# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.models.base.Cargo import Cargo
from app.utils.formatacoes_utils import formatar_cpf

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================

if __name__ == "__main__":
    arquivo = r"C:\Users\02379883130\Downloads\relContratoTemporario.xlsx"
    planilha = "CONTRATOS TEMPORÁRIOS ATIVOS"
    primeira_linha = 5
    col_cpf = 0
    col_nome = 1
    col_cargo = 2
    col_data_exercicio = 3
    col_data_fim_contrato = 4
    col_unidade_superior = 5
    col_unidade_lotacao = 6

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Abre o arquivo
        workbook = openpyxl.load_workbook(arquivo, read_only=True)
        worksheet = workbook[planilha]

        # Obtem o valor das células
        for row in worksheet.iter_rows(min_row=primeira_linha):

            # Ignora as ultimas linhas de resumo
            if not row[col_cpf].value:
                break

            # Verifica se o vínculo não existe no banco
            vinculo = Vinculo.query\
                .join(Servidor, Servidor.id == Vinculo.servidor_id)\
                .join(Cargo, Cargo.id == Vinculo.cargo_id)\
                .filter(Servidor.cpf == formatar_cpf(row[col_cpf].value))\
                .filter(func.date_format(Vinculo.data_inicio, "%d/%m/%Y") == row[col_data_exercicio].value).first()
            
            if not vinculo:
                print(f"Vínculo não encontrado para o servidor {row[col_nome].value} - {formatar_cpf(row[col_cpf].value)}.")

        # Fecha o arquivo
        workbook.close()

        # Commita as alterações no banco de dados
        db.session.commit()