# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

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
# Model de Cargo
# =================================================================================================================================================================

class Formacao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_FORMACAO_SERVIDORES'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True) # Identificação do registro.
    servidor_id:            Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id')) # Id referente ao registro de SGDP_SERVIDORES.
    curso:                  Mapped[str] = mapped_column(String(255)) # Nome do curso titulo.
    instituicao:            Mapped[str] = mapped_column(String(255)) # Nome da instituição que foi feito o curso
    data_inicio:            Mapped[Optional[date]] = mapped_column() # Data de inicio do curso.
    data_conclusao:         Mapped[Optional[date]] = mapped_column() # Data de conclusão do curso.
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                      Mapped["Servidor"] = db.relationship("Servidor", back_populates='formacoes')