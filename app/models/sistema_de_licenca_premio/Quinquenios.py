# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import SmallInteger, String, Boolean, text

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_licenca_premio.RegistrosCalculoLp import RegistrosCalculoLp

# =================================================================================================================================================================
# Model de Modulacao
# =================================================================================================================================================================

class Quinquenios(db.Model):
    __tablename__ = 'SGDP_SISTEMA_LP_QUINQUENIOS'

    # Colunas
    id:                  Mapped[int]            = mapped_column(primary_key=True)
    vinculo_id:          Mapped[int]            = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'), nullable=False)
    ordem_quinquenio:    Mapped[int]            = mapped_column(SmallInteger, nullable=False)  # TINYINT
    inicio:              Mapped[date]           = mapped_column(nullable=False)
    fim:                 Mapped[date]           = mapped_column(nullable=False)
    status_q:            Mapped[str]            = mapped_column(String(20), nullable=False)
    justificativa:       Mapped[Optional[str]]  = mapped_column(String(255))
    registro_id:         Mapped[int]            = mapped_column(db.ForeignKey('SGDP_SISTEMA_LP_REGISTROS_CALCULO.id'),nullable=False)
    usufruida:           Mapped[bool]           = mapped_column(server_default=db.false())
    # 3 fecha o quinquênio (usufruida). 1 ou 2 ficam no seguinte, ainda sem usufruida.
    meses_usufruidos:    Mapped[int]            = mapped_column(SmallInteger, nullable=False, default=0, server_default=text("0"))

    # Relacionamentos
    vinculo:             Mapped["Vinculo"]           = db.relationship("Vinculo", back_populates='quinquenios_lp')
    registro:            Mapped["RegistrosCalculoLp"] = db.relationship("RegistrosCalculoLp", back_populates='quinquenios', foreign_keys=[registro_id])
