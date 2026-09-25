# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_LP_PROCESSOS_HISTORICO
# =================================================================================================================================================================


class ProcessoLpHistorico(db.Model):
    # Log append-only: não tem atualizado_em.
    __tablename__ = "SGDP_SISTEMA_LP_PROCESSOS_HISTORICO"

    id:                     Mapped[int] = mapped_column(primary_key=True)
    processo_lp_id:         Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_LP_PROCESSOS.id"), index=True)
    usuario_id:             Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"))
    acao:                   Mapped[str] = mapped_column(String(50))
    status_id_anterior:     Mapped[Optional[int]] = mapped_column()
    status_id_novo:         Mapped[Optional[int]] = mapped_column()
    dado_anterior:          Mapped[Optional[dict]] = mapped_column(db.JSON)
    dado_novo:              Mapped[Optional[dict]] = mapped_column(db.JSON)
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    processo_lp:            Mapped["ProcessoLP"] = db.relationship("ProcessoLP", back_populates="historico")
    usuario:                Mapped[Optional["Usuario"]] = db.relationship("Usuario", back_populates="processos_lp_historico")
