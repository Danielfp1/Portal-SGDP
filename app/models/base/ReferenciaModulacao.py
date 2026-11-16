# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Model de ReferenciaModulacao
# =================================================================================================================================================================

class ReferenciaModulacao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_REFERENCIAS_MODULACAO'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    mes:                        Mapped[int] = mapped_column() # Mês do calendário de modulação, lido do título da imagem.
    ano:                        Mapped[int] = mapped_column() # Ano do calendário de modulação, lido do título da imagem.
    modulacao:                  Mapped[Optional[str]] = mapped_column(String(50)) # Data limite (dd/mm) da modulação no calendário do site da modulação.
    bloqueio_sige:              Mapped[Optional[str]] = mapped_column(String(50)) # Data limite (dd/mm) do bloqueio do SIGE no calendário do site da modulação.
    validacoes_finais:          Mapped[Optional[str]] = mapped_column(String(50)) # Data limite (dd/mm) das validações finais no calendário do site da modulação.
    comparativo:                Mapped[Optional[str]] = mapped_column(String(50)) # Data limite (dd/mm) do comparativo no calendário do site da modulação.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
