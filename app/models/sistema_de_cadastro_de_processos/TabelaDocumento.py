# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date

# Imports de terceiros
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column


# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class TabelaDocumento(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CADASTRO_PROCESSOS_DOCUMENTOS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo:                       Mapped[int] = mapped_column(String(100), unique=True, nullable=False) # N° do Processo.
    evento:                         Mapped[int] = mapped_column(String(100), unique=True, nullable=False) # N° Evento do Documento
    tipo_documento:                 Mapped[str] = mapped_column(Text, nullable=False) # Texto do Documento.
    atribuido:                      Mapped[str] = mapped_column(Text, nullable=False) # Criador do documento
    interessado:                    Mapped[str] = mapped_column(Text, nullable=False) # Interessado do documento
    data_de_criacao:                Mapped[date] = mapped_column() # Data de criação do documento
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.