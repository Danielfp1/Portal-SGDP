# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Model de ServidorComplementar
# =================================================================================================================================================================

class ServidorComplementar(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SERVIDORES_COMPLEMENTARES'

    # Define as colunas da tabela
    id:                           Mapped[int] = mapped_column(primary_key=True)
    cpf:                          Mapped[str] = mapped_column(String(14)) # CPF do servidor (somente números).
    nome:                         Mapped[str] = mapped_column(String(255)) # Nome completo do servidor.
    vinculo:                      Mapped[Optional[int]] = mapped_column() # Número do vínculo.
    situacao_funcional:           Mapped[Optional[str]] = mapped_column(String(100)) # Situação funcional do servidor.
    orgao_origem:                 Mapped[Optional[str]] = mapped_column(String(255)) # Órgão de origem do servidor.
    orgao_lotacao:                Mapped[Optional[str]] = mapped_column(String(255)) # Órgão de lotação do servidor.
    cargo:                        Mapped[Optional[str]] = mapped_column(String(255)) # Cargo do servidor.
    data_inicio_exercicio:        Mapped[Optional[date]] = mapped_column() # Data de início do exercício.
    atualizado_em:                Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                    Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

    def __repr__(self) -> str:
        return f'<ServidorComplementar {self.cpf} - {self.nome}>'
