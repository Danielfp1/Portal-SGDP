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
    from app.models.base.AcertoEfetivo import AcertoEfetivo

# =================================================================================================================================================================
# Model de Funcao
# =================================================================================================================================================================

class AcertoTipos(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_ACERTOS_TIPOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True) # ID do acerto tipo.
    codigo_ocorrencia:          Mapped[int] = mapped_column(String(10)) # Código da ocorrência.
    descricao:                  Mapped[str] = mapped_column(String(100)) # Descrição da ocorrência.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
    
    acertos_efetivos:   Mapped[List["AcertoEfetivo"]] = db.relationship("AcertoEfetivo", back_populates='acerto_tipo')
