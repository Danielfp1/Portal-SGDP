# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.NivelAcesso import NivelAcesso
    from app.models.sistema_de_acessos.Sistema import Sistema

# =================================================================================================================================================================
# Model de PerfilAcesso
# =================================================================================================================================================================

class PerfilAcesso(db.Model):
    # Rótulo do nível dentro de um sistema. A descrição global em NIVEIS_ACESSOS não muda.
    __tablename__ = "SGDP_SISTEMA_ACESSOS_PERFIS"

    id:                 Mapped[int] = mapped_column(primary_key=True)
    sistema_id:         Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_SISTEMAS.id"))
    nivel_acesso_id:    Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_NIVEIS_ACESSOS.id"))
    rotulo:             Mapped[str] = mapped_column(String(255))
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now)

    __table_args__ = (
        db.UniqueConstraint("sistema_id", "nivel_acesso_id", name="UQ_SGDP_SISTEMA_ACESSOS_PERFIS_SISTEMA_NIVEL"),
    )

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    sistema:            Mapped["Sistema"] = db.relationship("Sistema", back_populates="perfis")
    nivel_acesso:       Mapped["NivelAcesso"] = db.relationship("NivelAcesso", back_populates="perfis")
