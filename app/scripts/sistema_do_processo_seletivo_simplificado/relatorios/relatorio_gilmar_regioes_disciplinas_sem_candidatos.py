# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para verificar as regiões e disciplinas que não possuem candidatos disponíveis no banco de habilitados."""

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
from app.config.requests import requests_session
from app.utils.sei_API_utils import requisicao_set_authentication_token

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        # Seta o token de autenticação para as requisições à API.
        requisicao_set_authentication_token()

        # Busca as regiões e disciplinas sem candidatos
        regioes = Regiao.query.all()
        disciplinas = db.session.query(Inscricao.disciplina).distinct().all()
        situacao_candidatos_por_regiao_disciplina = []
        for regiao in regioes:
            for disciplina_tuple in disciplinas:
                response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_do_processo_seletivo_simplificado/selecionar_inscricao", json={
                    "processo_id": 2,
                    "regiao": regiao.regiao,
                    "disciplina": disciplina_tuple[0],
                })
                json = response.json()

                if json["message"] == 'Não há inscrições que atendam aos critérios de seleção.':
                    situacao_candidatos_por_regiao_disciplina.append({
                        "regiao": regiao.regiao,
                        "disciplina": disciplina_tuple[0],
                        "situacao": "Sem candidatos disponíveis para convocação imediata.",
                    })
                else:
                    situacao_candidatos_por_regiao_disciplina.append({
                        "regiao": regiao.regiao,
                        "disciplina": disciplina_tuple[0],
                        "situacao": "Possui candidatos disponíveis para convocação imediata.",
                    })
                    
        # Exporta para uma planilha Excel
        df = pd.DataFrame(situacao_candidatos_por_regiao_disciplina)
        df.to_excel("relatorio.xlsx", index=False)