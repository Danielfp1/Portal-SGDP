# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING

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
# Model de Contato
# =================================================================================================================================================================

class Contato(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CONTATOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id')) # Chave estrangeira para a tabela de servidores
    tipo_contato:               Mapped[str] = mapped_column(String(50)) # Tipo de contato. Telefone, e-mail, celular.
    contato:                    Mapped[str] = mapped_column(String(100)) # Contato do servidor.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                   Mapped["Servidor"] = db.relationship("Servidor", back_populates='contatos')