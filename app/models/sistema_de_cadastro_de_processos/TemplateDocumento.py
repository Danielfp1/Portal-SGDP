# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime

# Imports de terceiros
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column


# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class TemplateDocumento(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CADASTRO_PROCESSOS_TEMPLATES'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    tipo:                           Mapped[str] = mapped_column(String(100), unique=True, nullable=False) # Tipo do Documento.
    texto:                          Mapped[str] = mapped_column(Text, nullable=False) # Texto do Documento.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.