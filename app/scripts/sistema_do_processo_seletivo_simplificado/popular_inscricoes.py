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

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.Processo import Processo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================

if __name__ == "__main__":
    arquivo = r"C:\Users\02379883130\Downloads\relatorio_inscricoes_edital_27-07-2021-095050.xlsx"
    planilha = "Planilha_1"
    processo = "XXX/2024"
    col_posicao = "A"
    col_inscricao = "B"
    col_nome = "C"
    col_nascimento = "D"
    col_modalidade = "E"
    col_formacao = "F"
    col_cursos = "G"
    col_experiencia = "H"
    col_cnh = "I"
    col_total = "J"
    col_situacao = "K"
    primeira_linha = 10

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
        municipio = row[22].value
        if "[Micro-Região]" in municipio:
            municipio = municipio.replace("[Micro-Região]", "")
        elif "Regional" in municipio:
            municipio = municipio.replace("[Regional]", "")
        municipio = municipio.split("/GO")[0]
        municipio = municipio.replace("'", " ").strip()

        # Extrai os dados da inscrição
        inscricoes.append({
            "posicao": row[0].value,
            "concorrencia": row[2].value,
            "id": row[4].value,
            "cpf": row[5].value,
            "nome": row[6].value,
            "nome_mae": row[7].value,
            "sexo": row[8].value,
            "data_nascimento": datetime.strptime(row[12].value, '%d/%m/%Y').strftime('%Y-%m-%d'),
            "rg": row[14].value,
            "email": row[17].value,
            "telefone_residencial": row[18].value,
            "telefone_celular": row[19].value,
            "disciplina": row[21].value.split(" - ")[1],
            "municipio": municipio,
            "tipo_formacao": "",
            "pontuacao_formacao": row[26].value,
            "pontuacao_curso_complementar": row[27].value,
            "pontuacao_experiencia": row[25].value,
            "pontuacao_total": row[29].value
        })

    # Fecha o arquivo
    workbook.close()

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        # Busca o id do processo seletivo especificado
        processo_id = Processo.query.filter(Processo.descricao == processo).first().id

        # Verifica se o nome dos municípios estão corretos antes de tentar inserir no banco de dados
        for inscricao in inscricoes:
            municipio_id = Municipio.query.filter(Municipio.nome == inscricao["municipio"]).first().id
            inscricao["municipio_id"] = municipio_id
            inscricao.pop("municipio")

        # Insere as inscrições no banco de dados
        for inscricao in inscricoes:
            inscricao["processo_id"] = processo_id
            db.session.add(Inscricao(**inscricao))

        # Commita as alterações
        db.session.commit()