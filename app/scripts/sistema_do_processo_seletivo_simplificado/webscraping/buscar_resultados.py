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
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================

if __name__ == "__main__":
    arquivo = r"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PSS_2024\resultado-definitivo-do-certame_edital-0202024seadseduc-secretaria-da-educacao_222.xlsx"
    planilha = "Table 1"
    processo = "Edital 020/2024 - SEAD/SEDUC (SECRETARIA DA EDUCACAO)"
    col_posicao = 0
    col_inscricao = 1
    col_tipo_formacao = 4
    col_pontuacao_formacao = 5
    col_pontuacao_cursos = 6
    col_pontuacao_experiencia = 7
    col_pontuacao_total = 9
    col_situacao = 10
    primeira_linha = 4 # Linha do header da primeira categoria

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

            # Pula as linhas vazias
            if not row[col_posicao].value or row[col_posicao].value == "Posição":
                continue

            # Encontra as categorias a partir dos headers. Exemplo: PROFESSOR - Administração - ABADIA DE GOIAS/GO | AMPLA CONCORRÊNCIA										
            if row[col_posicao].value and str(row[col_posicao].value).startswith("PROFESSOR"):
                concorrencia = row[0].value.split("|")[1].strip()
                continue
            
            # Insere os dados da inscrição no banco de dados
            inscricao = Inscricao.query.filter(Inscricao.inscricao == row[col_inscricao].value).first()
            
            if inscricao:
                inscricao.situacao = row[col_situacao].value
                inscricao.tipo_formacao = row[col_tipo_formacao].value
                inscricao.pontuacao_formacao = row[col_pontuacao_formacao].value
                inscricao.pontuacao_curso_complementar = row[col_pontuacao_cursos].value
                inscricao.pontuacao_experiencia = row[col_pontuacao_experiencia].value
                inscricao.pontuacao_total = row[col_pontuacao_total].value
            
                if concorrencia == "AMPLA CONCORRÊNCIA":
                    inscricao.posicao_ampla_concorrencia = row[col_posicao].value
                elif concorrencia == "PCD":
                    inscricao.posicao_cota_pcds = row[col_posicao].value
                elif concorrencia == "RECÉM-FORMADO":
                    inscricao.posicao_cota_rf = row[col_posicao].value
                else:
                    raise Exception(f"Concorrência {concorrencia} não reconhecida.")

        # Fecha o arquivo
        workbook.close()

        # Commita as alterações no banco de dados
        db.session.commit()