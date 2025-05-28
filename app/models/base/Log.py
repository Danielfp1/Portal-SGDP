# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Text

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

class Log(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_LOGS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    usuario_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_USUARIOS.id')) # Id referente ao usuário provido da tabela SGDP_USUARIOS.
    sistema_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_SISTEMAS.id')) # Id referente ao sistema provido da tabela SGDP_SISTEMAS.
    tipo:                       Mapped[str] = mapped_column(String(50)) # Tipo do log.
    mensagem:                   Mapped[str] = mapped_column(Text) # Mensagem do log.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:                    Mapped["Usuario"] = db.relationship("Usuario", back_populates='logs')
    sistema:                    Mapped["Sistema"] = db.relationship("Sistema", back_populates='logs')