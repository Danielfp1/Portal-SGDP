# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros

# Imports locais
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.Chamado import Chamado
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.models.sistema_processo_seletivo_simplificado.Lista import Lista
from app.models.sistema_processo_seletivo_simplificado.Processo import Processo
from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def get_processos():
    """Retorna todos os processos seletivos simplificados cadastrados no banco de dados."""
    return Processo.query.all()


def get_processo_by_id(processo_id):
    """Retorna um processo seletivo simplificado pelo seu ID."""
    return Processo.query.filter(Processo.id == processo_id).first()


def get_inscricoes_by_processo_id(processo_id):
    """Retorna todas as inscrições de um processo seletivo simplificado."""
    return Inscricao.query.filter(Inscricao.processo_id == processo_id).all()