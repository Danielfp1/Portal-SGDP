# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Boolean

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Model de Modulacao
# =================================================================================================================================================================

class LocksLP(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_LP_LOCKS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Id referente ao usuário provido da tabela SGDP_USUARIOS.
    usuario_id:                 Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"))
    usuario_nome:               Mapped[Optional[str]] = mapped_column(String(255))
    data_expiracao:             Mapped[datetime] = mapped_column(db.DateTime)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:                    Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='locks_lp')
    usuario:                    Mapped['Usuario'] = db.relationship("Usuario", back_populates='locks_lp')