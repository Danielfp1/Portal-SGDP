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
    tempo_de_servico: Mapped[float]           = mapped_column(Float, nullable=False)

    processo_aposentadoria:    Mapped[Optional[str]]   = mapped_column(String(25), nullable=True)  # Número do Processo
    aposentado:                Mapped[bool]            = mapped_column(server_default=db.false())
    tipo_cargo:                Mapped[str]             = mapped_column(String(5), nullable=False)  # Admin | Prof

    idade_dias:      Mapped[Optional[int]]   = mapped_column(Integer, nullable=True)

    registro_id:      Mapped[int]             = mapped_column(
        db.ForeignKey('SGDP_SISTEMA_LP_REGISTROS_CALCULO.id'),
        nullable=False
    )

    verificado:          Mapped[Optional[int]] = mapped_column(String(1))
    caminho_pdf:         Mapped[Optional[str]] = mapped_column(String(255))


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
        return f"<RankingLP vinculo={self.vinculo_id} meses={self.meses_adquiridos} idade_dias={self.idade_dias}>"
