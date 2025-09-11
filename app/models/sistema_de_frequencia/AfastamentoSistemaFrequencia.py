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
    pass

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class AfastamentoSistemaFrequencia(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FREQUENCIA_AFASTAMENTOS"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    ocorrencia_id:                  Mapped[int] = mapped_column(db.ForeignKey("SGDP_OCORRENCIAS.id"))               # Id referente à ocorrência provida da tabela SGDP_OCORRENCIAS.
    flag_devolucao:                 Mapped[bool] = mapped_column(default=False)                                     # Indica se a devolução já foi realizada ou não.
    flag_faltas:                    Mapped[bool] = mapped_column(default=False)                                     # Indica se a devolução é referente a faltas.
    detalhes:                       Mapped[Optional[dict]] = mapped_column(db.JSON)                                 # Valor da devolução, etc.
    status:                         Mapped[Optional[str]] = mapped_column(String(255))                              # Status da solicitação. Pendente, erro, atendida, etc.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)   # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now)                          # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
