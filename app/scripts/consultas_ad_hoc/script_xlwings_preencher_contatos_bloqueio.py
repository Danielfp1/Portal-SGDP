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
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func
import pandas as pd
import xlwings as xw
import numpy as np
from sqlalchemy import or_

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Servidor import Servidor
from app.models.base.Contato import Contato
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Unidade import Unidade

from app.utils.formatacoes_utils import formatar_cpf

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Abre a planilha
        wb = xw.Book(r"C:\Users\02379883130\Downloads\bloqueio.xlsx")
        sheet = wb.sheets['Planilha1'] 

        # Itera sobre as linhas
        i = 1
        while True:
            i += 1

            # Sai após o último CPF
            if not sheet.range(f'A{i}').value:
                break

            # Busca a lotação
            servidor = Servidor.query.filter(or_(Servidor.cpf == formatar_cpf(sheet.range(f'A{i}').value), Servidor.nome == sheet.range(f'B{i}').value)).first()
            
            cre = servidor.vinculos_ativos[0].unidade.coordenacao_regional
            email_afin = cre.contatos_coordenacao_regional.contato if cre.nome != "CENTRALIZADA" else ""
            email_unidade = str(servidor.vinculos_ativos[0].unidade.inep) + "@seduc.go.gov.br" if servidor.vinculos_ativos[0].unidade.inep else ""
            
            email_primario_obj = Contato.query.filter(Contato.servidor_id == servidor.id,Contato.tipo_contato == 'E-mail primário').first()
            email_primario = email_primario_obj.contato if email_primario_obj else ""

            email_secundario_obj = Contato.query.filter(Contato.servidor_id == servidor.id,Contato.tipo_contato == 'E-mail secundário').first()
            email_secundario = email_secundario_obj.contato if email_secundario_obj else ""

            # Precisa separar o DDD
            # telefone_primario = Contato.query.filter(Contato.servidor_id == servidor.id, Contato.tipo_contato == 'Telefone primário').first().contato
            # telefone_secundario = Contato.query.filter(Contato.servidor_id == servidor.id, Contato.tipo_contato == 'Telefone secundário').first().contato

            sheet.range(f'D{i}').value = email_primario
            sheet.range(f'E{i}').value = email_secundario
            sheet.range(f'F{i}').value = email_afin
            sheet.range(f'H{i}').value = email_unidade
            