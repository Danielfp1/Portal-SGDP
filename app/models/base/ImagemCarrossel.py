# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.dialects.mssql import VARCHAR
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Model de ImagemCarrossel
# =================================================================================================================================================================

class ImagemCarrossel(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_HOME_IMAGENS_CARROSSEL'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    descricao:                  Mapped[str] = mapped_column(String(255)) # Descrição da imagem, mostrada como texto alternativo e na lista do modal.
    mime_type:                  Mapped[str] = mapped_column(String(50)) # Tipo da imagem, ex.: image/jpeg.
    conteudo:                   Mapped[str] = mapped_column(VARCHAR(None), deferred=True) # Imagem em base64 puro, sem o prefixo data: (VARCHAR(MAX)); só é carregada quando acessada.
    ordem:                      Mapped[int] = mapped_column() # Posição da imagem no carrossel.
    data_fim:                   Mapped[Optional[date]] = mapped_column() # Último dia em que a imagem aparece no carrossel; vazio quando não vence.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
