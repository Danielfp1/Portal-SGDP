# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
    
# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTO_EXCECOES
# =================================================================================================================================================================

class EncaminhamentoExcecao(db.Model):
    # Nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTO_EXCECOES"

    # Colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    unidade_id:             Mapped[int] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id"))
    unidade_responsavel_id: Mapped[int] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id"))

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade:                Mapped["Unidade"] = db.relationship("Unidade", foreign_keys=[unidade_id], back_populates="encaminhamento")
    unidade_responsavel:    Mapped["Unidade"] = db.relationship("Unidade", foreign_keys=[unidade_responsavel_id], back_populates="encaminhamento_responsavel")