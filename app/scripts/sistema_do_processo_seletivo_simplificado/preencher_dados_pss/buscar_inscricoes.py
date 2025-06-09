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

sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import remover_caracteres_especiais
from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao
from app.models.base.Servidor import Servidor
# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================

if __name__ == "__main__":
    arquivo = r"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PSS_2024\relatorio_inscricoes_edital_07-03-2025-175508.xlsx"
    planilha = "Planilha_1"
    processo = "Edital 020/2024 - SEAD/SEDUC (SECRETARIA DA EDUCACAO)"
    col_inscricao = 4
    col_cpf = 5
    col_nome = 6
    col_nome_mae = 7
    col_sexo = 8
    col_data_nascimento = 12
    col_rg = 14
    col_email = 17
    col_telefone_residencial = 18
    col_telefone_celular = 19
    col_disciplina = 21
    col_municipio = 22
    col_concorrencia = 2
    primeira_linha = 6

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Inicia a lista de inscrições
    inscricoes = []

    # Abre o arquivo
    workbook = openpyxl.load_workbook(arquivo, read_only=True)
    worksheet = workbook[planilha]

    # Obtem o valor das células
    for row in worksheet.iter_rows(min_row=primeira_linha):

        # Extrai o nome do município
        municipio = row[col_municipio].value
        if "[Micro-Região]" in municipio:
            municipio = municipio.replace("[Micro-Região]", "")
        elif "Regional" in municipio:
            municipio = municipio.replace("[Regional]", "")
        municipio = municipio.strip()
        regiao = municipio
        municipio = municipio.split("/GO")[0]
        municipio = municipio.replace("'", " ").strip()

        # Extrai os dados da inscrição
        inscricoes.append({
            "inscricao": row[col_inscricao].value,
            "cpf": row[col_cpf].value,
            "nome": row[col_nome].value,
            "nome_mae": row[col_nome_mae].value,
            "sexo": row[col_sexo].value,
            "data_nascimento": datetime.strptime(row[col_data_nascimento].value, '%d/%m/%Y').strftime('%Y-%m-%d'),
            "rg": row[col_rg].value,
            "email": row[col_email].value,
            "telefone_residencial": row[col_telefone_residencial].value,
            "telefone_celular": row[col_telefone_celular].value,
            "disciplina": row[col_disciplina].value.split(" - ")[1].strip(),
            "regiao": regiao.replace("'", "")
        })

    # Fecha o arquivo
    workbook.close()

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        # Busca o id do processo seletivo especificado
        processo_id = ProcessoSeletivo.query.filter(ProcessoSeletivo.descricao == processo).first().id

        for inscricao in inscricoes:
            regiao_id = Regiao.query.filter(Regiao.regiao == inscricao["regiao"]).first().id
            inscricao["regiao_id"] = regiao_id
            inscricao.pop("regiao")

        # Insere as inscrições no banco de dados
        for inscricao in inscricoes:
            inscricao["processo_id"] = processo_id
            db.session.add(Inscricao(**inscricao))

        # Commita as alterações
        db.session.commit()