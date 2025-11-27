# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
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
    from app.models.base.Servidor import Servidor

# =================================================================================================================================================================
# Model de Atualizacao
# =================================================================================================================================================================

class Analista(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_APOSENTADORIA_ANALISTAS'

    # Define as colunas da tabela
    id:                                 Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                        Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id'))
    usuario_sei:                        Mapped[str] = mapped_column(String(255)) # Usuário SEI do analista.
    usuario_id_sei:                     Mapped[Optional[int]] = mapped_column() # ID do usuário SEI do analista.
    preferencia:                        Mapped[str] = mapped_column(String(255)) # Preferência do analista (e.g., Professor, Administrativo).
    bloquear_atribuicoes:               Mapped[bool] = mapped_column(default=False) # Indica se novas atribuições devem ser bloqueadas para este analista por motivos de férias, etc.
    atualizado_em:                      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em:                          Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                             Mapped["Servidor"] = db.relationship("Servidor", back_populates='analistas')
