# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import text, String

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Types para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_licenca_premio.Quinquenios import Quinquenios
    from app.models.base.Vinculo import Vinculo  
    from app.models.sistema_de_licenca_premio.RankingLp import RankingLP


# =================================================================================================================================================================
# Model de Registro de Cálculo (LP)
# =================================================================================================================================================================

class RegistrosCalculoLp(db.Model):
    __tablename__  = 'SGDP_SISTEMA_LP_REGISTROS_CALCULO'

    # Colunas
    id:                                 Mapped[int]             = mapped_column(primary_key=True)
    usuario_id:                         Mapped[int]             = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_USUARIOS.id'), nullable=False)
    vinculo_id_calculado:               Mapped[int]             = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'), nullable=False)
    data_calculo:                       Mapped[datetime]        = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    descricao:                          Mapped[Optional[str]]   = mapped_column(String(500))

    # Relacionamentos
    usuario:                     Mapped["Usuario"]                       = db.relationship("Usuario", back_populates='registros_lp')
    quinquenios:                 Mapped[List["Quinquenios"]]             = db.relationship("Quinquenios", back_populates='registro')
    vinculo_id_calculo:          Mapped["Vinculo"]                       = db.relationship("Vinculo", back_populates='registros_lp')
    ranking_lp:                  Mapped["RankingLP"]                     = db.relationship("RankingLP", back_populates='registros')



    def __repr__(self) -> str:
        return f"<RegistroCalculoLp id={self.id} vinculo_id={self.vinculo_id} data_calculo={self.data_calculo}>"
