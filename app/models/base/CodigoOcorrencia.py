# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Model de CodigoOcorrencia
# =================================================================================================================================================================

class CodigoOcorrencia(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CODIGOS_OCORRENCIAS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    codigo:             Mapped[int] = mapped_column()   # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    ocorrencia:         Mapped[str] = mapped_column()   # Coluna referente ao nome da ocorrência, que é uma descrição textual do evento ou situação que ocorreu.
    grupo_ocorrencia:   Mapped[str] = mapped_column()   # Coluna referente ao grupo da ocorrência, que é uma classificação ou categoria à qual a ocorrência pertence.
    inicio_vigencia:    Mapped[date] = mapped_column(nullable=True)  # Data de início da vigência da ocorrência.
    termino_vigencia:   Mapped[date] = mapped_column(nullable=True)  # Data de término da vigência da ocorrência.
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================