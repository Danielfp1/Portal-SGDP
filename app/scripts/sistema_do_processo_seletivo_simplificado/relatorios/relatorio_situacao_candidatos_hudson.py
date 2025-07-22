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
import logging
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func, or_
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Busca todas as inscrições
        inscricoes_db = Inscricao.query.filter(Inscricao.situacao == "Habilitado(a)").all()
        inscricoes = []
        total = len(inscricoes_db)
        for index, inscricao in enumerate(inscricoes_db, start=1):
            
            # Calcula o progresso
            progress = f"{(index / total * 100):.1f}%"

            # Busca um vínculo ativo independente das convocações
            vinculo = Vinculo.query\
                .join(Servidor, Servidor.id == Vinculo.servidor_id)\
                .filter(Servidor.cpf == inscricao.cpf, or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > datetime.now())).first()

            # Insere na lista
            logging.info(progress)
            inscricoes.append({
                "inscricao": inscricao.inscricao,
                "cpf": inscricao.cpf,
                "nome": inscricao.nome,
                "disciplina": inscricao.disciplina,
                "regiao": inscricao.regiao.regiao,
                "convocacao": f"{inscricao.convocacoes[-1].status.status} desde/para {inscricao.convocacoes[-1].data_entrevista}" if inscricao.convocacoes else None,
                "vinculo_ativo": f"Possui vínculo ativo desde {vinculo.data_inicio} ({vinculo.situacao_vinculo})" if vinculo else None,
            })


        # Exporta para o Excel
        df = pd.DataFrame(inscricoes)
        df.to_excel("relatorio.xlsx", index=False)

