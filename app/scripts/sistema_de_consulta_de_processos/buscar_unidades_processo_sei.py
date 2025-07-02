# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar as unidades que uma planilha de processos estão abertos."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.config.requests import requests_session

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================

if __name__ == "__main__":
    arquivo = r"C:\Users\02379883130\Downloads\processos sgdp.xlsx"
    planilha = "Planilha1"

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Abre o arquivo
        workbook = openpyxl.load_workbook(arquivo)
        worksheet = workbook[planilha]

        # Busca o header de autorização
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/login_api/autenticacao', json={"username": os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR"), "password": os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")}, headers={"Content-Type": "application/json"})
        data = response.json()
        requests_session.headers.update({"Authorization": f'Bearer {data["jwt"]}'})

        # Obtem o valor das células
        for row in worksheet.iter_rows(min_row=2):

            # Requisição para consultar o documento
            response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/consultar_procedimento", json={
                "IdUnidade": "15916",
                "ProtocoloProcedimento": row[0].value,
                "SinRetornarAssuntos": "S",
                "SinRetornarProtocolos": "S",
                "SinRetornarInteressados": "S",
                "SinRetornarObservacoes": "S",
                "SinRetornarAndamentoGeracao": "S",
                "SinRetornarAndamentoConclusao": "S",
                "SinRetornarUltimoAndamento": "S",
                "SinRetornarUnidadesProcedimentoAberto": "S",
                "SinRetornarProcedimentosRelacionados": "S",
                "SinRetornarProcedimentosAnexados": "S"
            })
            json_declaracao = response.json()

            unidades = ""
            for unidade in json_declaracao["data"]["UnidadesProcedimentoAberto"]:
                unidades += unidade["Unidade"]["Sigla"] + ", "
            row[5].value = unidades

        # Salva o workbook
        workbook.save("relatorio.xlsx")

        # Fecha o arquivo
        workbook.close()