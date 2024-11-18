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
    primeira_linha = 5

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Inicia a lista de inscrições
    inscricoes = {}

    # Abre o arquivo
    workbook = openpyxl.load_workbook(r"C:\Users\02379883130\Downloads\resultado-definitivo-do-certame_edital-0082021sead-secretaria-da-educacao_70.xlsx", read_only=True)
    worksheet = workbook["resultado"]

    # Obtem o valor das células
    for row in worksheet.iter_rows(min_row=primeira_linha, max_col=11):

        # Pula as linhas vazias
        if not row[0].value or row[0].value == "Posição":
            continue

        # Encontra as categorias a partir dos headers. Exemplo: PROFESSOR - Administração - ABADIA DE GOIAS/GO | AMPLA CONCORRÊNCIA										
        if row[0].value and row[0].value.startswith("PROFESSOR"):
            disciplina = row[0].value.split("-")[1].strip()
            concorrencia = row[0].value.split("|")[1].strip()
            if "MICRO-REGIAO" in row[0].value:
                municipio = row[0].value.split("-")[3].split("|")[0].replace("/GO", "").replace("REGIAO]", "")
            elif "REGIONAL" in row[0].value:
                municipio = row[0].value.split("-")[2].split("|")[0].replace("/GO", "").replace("[REGIONAL]", "")
            else:
                municipio = row[0].value.split("-")[2].split("|")[0].replace("/GO", "")
            municipio = municipio.replace("'", " ").strip()
            continue

        # Obtem o número da inscrição como ID
        id = row[1].value

        # Verifica se a inscrição já existe
        if id in inscricoes:

            # Altera a concoorrência para "PCD" se a inscrição for para PCD
            if "PCD" in concorrencia:
                inscricoes[id]["concorrencia"] = concorrencia

            # Continua para a próxima inscrição
            continue

        # Extrai os dados da inscrição
        inscricoes[id] = {
            "disciplina": disciplina,
            "municipio": municipio,
            "concorrencia": concorrencia,
            "posicao": row[0].value,
            "id": id,
            "nome": row[2].value,
            "data_nascimento": datetime.strptime(row[3].value, '%d/%m/%Y').strftime('%Y-%m-%d'),
            "tipo_formacao": row[4].value,
            "pontuacao_formacao": row[5].value,
            "pontuacao_curso_complementar": row[6].value,
            "pontuacao_experiencia": row[7].value,
            "cnh": row[8].value,
            "pontuacao_total": row[9].value,
            "situacao": row[10].value
        }

    # Fecha o arquivo
    workbook.close()

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        # Busca o id do processo seletivo especificado
        processo_id = Processo.query.filter(Processo.descricao == processo).first().id

        # Verifica se o nome dos municípios estão corretos antes de inserir no banco de dados
        for id, inscricao in inscricoes.items():
            municipio_id = Municipio.query.filter(Municipio.nome == inscricao["municipio"]).first().id
            inscricao["municipio_id"] = municipio_id
            inscricao.pop("municipio")

        # Insere as inscrições no banco de dados
        for id, inscricao in inscricoes.items():
            inscricao["processo_id"] = processo_id
            db.session.add(Inscricao(**inscricao))

        # Commita as alterações
        db.session.commit()