# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Text, func

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_acessos.Sistema import Sistema

# =================================================================================================================================================================
# Model de Modulacao
# =================================================================================================================================================================

class AutoLog(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_AUTO_LOGS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    usuario_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_USUARIOS.id')) # Id referente ao usuário provido da tabela SGDP_USUARIOS.
    request:                    Mapped[Optional[str]] = mapped_column(Text)
    request_params:             Mapped[Optional[str]] = mapped_column(Text)
    response:                   Mapped[Optional[str]] = mapped_column(Text)
    criado_em:                  Mapped[datetime] = mapped_column(server_default=func.now()) # Data e hora da criação do registro.
