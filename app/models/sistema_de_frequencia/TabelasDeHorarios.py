# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime, time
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
    pass

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class TabelaDeHorarios(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FREQUENCIA_TABELAS_DE_HORARIOS"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    codigo:                         Mapped[Optional[int]] = mapped_column()                                                 # Código identificador da tabela de horários.
    descricao:                      Mapped[Optional[str]] = mapped_column(String(255))                                      # Descrição da tabela de horários.
    ch_diaria:                      Mapped[Optional[float]] = mapped_column()                                               # Carga horária diária associada à tabela de horários.
    ch_semanal:                     Mapped[Optional[float]] = mapped_column()                                               # Carga horária semanal associada à tabela de horários.
    inicio_flexibilidade:           Mapped[Optional[time]] = mapped_column()                                                # Horário de início da flexibilidade.
    termino_flexibilidade:          Mapped[Optional[time]] = mapped_column()                                                # Horário de término da flexibilidade.
    inicio_turno_1:                 Mapped[Optional[time]] = mapped_column()                                                # Horário de início do primeiro turno.
    termino_turno_1:                Mapped[Optional[time]] = mapped_column()                                                # Horário de término do primeiro turno.
    inicio_turno_2:                 Mapped[Optional[time]] = mapped_column()                                                # Horário de início do segundo turno.
    termino_turno_2:                Mapped[Optional[time]] = mapped_column()                                                # Horário de término do segundo turno.
    almoco_minimo:                  Mapped[Optional[float]] = mapped_column()                                               # Duração mínima do intervalo de almoço em minutos.
    almoco_maximo:                  Mapped[Optional[float]] = mapped_column()                                               # Duração máxima do intervalo de almoço em minutos.
    flexibilidade:                  Mapped[Optional[float]] = mapped_column()                                               # Indica se a tabela de horários permite flexibilidade.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)           # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now)                                  # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
