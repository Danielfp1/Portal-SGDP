# =========================================================================================================
# Imports
# =========================================================================================================

from typing import TYPE_CHECKING, List, Optional
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, Float, String

from app.config.db import db

# =========================================================================================================
# Types para relacionamento
# =========================================================================================================
if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_licenca_premio.RegistrosCalculoLp import RegistrosCalculoLp

# =========================================================================================================
# Model Ranking LP
# =========================================================================================================

class RankingLP(db.Model):
    __tablename__ = 'SGDP_SISTEMA_LP_RANKING'

    id:               Mapped[int]             = mapped_column(primary_key=True)

    vinculo_id:       Mapped[int]             = mapped_column(
        db.ForeignKey('SGDP_VINCULOS.id'),
        nullable=False
    )

    meses_adquiridos: Mapped[int]             = mapped_column(Integer, nullable=False, default=0)
    meses_usufruidos: Mapped[int]             = mapped_column(Integer, nullable=False, default=0)
    tempo_de_cargo:   Mapped[float]           = mapped_column(Float, nullable=False)

    aposentadoria:    Mapped[Optional[str]]   = mapped_column(String(25), nullable=True)  # Sim | Não | Processo em andamento
    tipo_cargo:       Mapped[str]             = mapped_column(String(5), nullable=False)   # Admin | Prof

    # 🔹 Nova coluna
    idade_meses:      Mapped[Optional[int]]   = mapped_column(Integer, nullable=True)

    registro_id:      Mapped[int]             = mapped_column(
        db.ForeignKey('SGDP_SISTEMA_LP_REGISTROS_CALCULO.id'),
        nullable=False
    )

    # ============================================================================================
    # Relacionamentos
    # ============================================================================================

    vinculo:  Mapped["Vinculo"] = db.relationship(
        "Vinculo",
        back_populates="ranking_lp"
    )

    registros: Mapped[List["RegistrosCalculoLp"]] = db.relationship(
        "RegistrosCalculoLp",
        back_populates="ranking_lp"
    )

    def __repr__(self):
        return f"<RankingLP vinculo={self.vinculo_id} meses={self.meses_adquiridos} idade_meses={self.idade_meses}>"
