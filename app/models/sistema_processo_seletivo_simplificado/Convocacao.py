# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Convocacao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    inscricao_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES.id'))
    solicitacao_id:                 Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES.id'))
    data_convocacao:                Mapped[date]
    status:                         Mapped[str]
    data_fim_impedimento:           Mapped[date]
    observacao_impedimento:         Mapped[str]

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    inscricao:                      Mapped["Inscricao"] = db.relationship("Inscricao", back_populates='convocacoes')
    solicitacao:                    Mapped["Solicitacao"] = db.relationship("Solicitacao", back_populates='convocacoes')
