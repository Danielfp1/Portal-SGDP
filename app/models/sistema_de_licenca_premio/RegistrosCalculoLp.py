# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import text

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Types para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_licenca_premio.Quinquenios import Quinquenios  

# =================================================================================================================================================================
# Model de Registro de Cálculo (LP)
# =================================================================================================================================================================

class RegistrosCalculoLp(db.Model):
    __tablename__  = 'SGDP_SISTEMA_LP_REGISTROS_CALCULO'

    # Colunas
    id:           Mapped[int]        = mapped_column(primary_key=True)
    usuario_id:   Mapped[int]        = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_USUARIOS.id'), nullable=False)
    data_calculo: Mapped[datetime]   = mapped_column(default=datetime.now) # Data e hora da criação do registro.

    # Relacionamentos
    usuario:      Mapped["Usuario"]              = db.relationship("Usuario", back_populates='registros_lp')
    quinquenios:  Mapped[list["Quinquenios"]]  = db.relationship("Quinquenios", back_populates='registro')


    def __repr__(self) -> str:
        return f"<RegistroCalculoLp id={self.id} vinculo_id={self.vinculo_id} data_calculo={self.data_calculo}>"
