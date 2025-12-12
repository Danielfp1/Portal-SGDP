# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para reverter o status da última convocação de uma inscrição. É necessário que a solicitação dentro da qual a convocação foi feita esteja com status 'Aguardando nova entrevista',
caso contrário, será necessário fazer ajustes manuais para avisar os candidatos que foram convocados posteriormente e remover suas convocações."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func
import pandas as pd
import openpyxl

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import remover_caracteres_especiais
from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao
from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Procura a inscrição
        inscricao = Inscricao.query.filter(Inscricao.inscricao == 110626).first()

        # Verifica se já foi feita uma nova convocação na mesma convocação
        convocacao = inscricao.convocacoes[-1]
        convocacoes = convocacao.solicitacao.convocacoes
        if convocacoes[-1].inscricao.inscricao != inscricao.inscricao:
            logging.info(f"Já foi feita uma nova convocação na mesma solicitação do candidato {inscricao.inscricao} - {inscricao.nome}: Solicitação de id nº {convocacoes[-1].solicitacao.id} - Inscrição nº {convocacoes[-1].inscricao.inscricao} - {convocacoes[-1].inscricao.nome} - Convocação de id nº {convocacoes[-1].id}. Será necessário contatar o candidato de inscrição nº {convocacoes[-1].inscricao.inscricao} - {convocacoes[-1].inscricao.nome} por {convocacoes[-1].inscricao.email}/{convocacoes[-1].inscricao.telefone_celular}/{convocacoes[-1].inscricao.telefone_residencial} e remover sua convocação da base de dados e do site em {convocacoes[-1].inscricao.regiao.link_wordpress} -  {convocacoes[-1].inscricao.disciplina}.")
            sys.exit(0)
        
        # Reverte a convocação
        convocacao.status_id = 1
        convocacao.solicitacao.status_id = 3
        convocacao.motivo_indeferimento = None
        db.session.commit()
        logging.info(f"Status da convocação revertida com sucesso para a inscrição {inscricao.inscricao} - {inscricao.nome}.")