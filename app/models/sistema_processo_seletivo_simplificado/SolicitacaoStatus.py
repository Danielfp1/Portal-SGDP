# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class SolicitacaoStatus(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES_STATUS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    status:                         Mapped[str]
    pendente_cre:                   Mapped[bool]
    pendente_analise:               Mapped[bool]
    pendente_convocacao:            Mapped[bool]

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    solicitacoes:                   Mapped[List["Solicitacao"]] = db.relationship("Solicitacao", back_populates='status')