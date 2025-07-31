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
    from app.models.base.Ocorrencia import Ocorrencia

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class TipoOcorrenciaDevolucao(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FREQUENCIA_TIPOS_OCORRENCIAS_DEVOLUCOES"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    codigo:                         Mapped[int] = mapped_column() # Código da ocorrência
    tipo_de_ocorrencia:             Mapped[Optional[str]] = mapped_column(String(255)) # Tipo de ocorrência registrada na tabela de consultar ocorrências.
    grupo_de_ocorrencia:            Mapped[Optional[str]] = mapped_column(String(255)) # Grupo de ocorrência registrada na tabela de consultar ocorrências.
    devolucao_alimentacao:          Mapped[bool] = mapped_column(server_default=db.false()) # Indica se a devolução é referente à alimentação.
    devolucao_gdpi:                 Mapped[bool] = mapped_column(server_default=db.false()) # Indica se a devolução é referente ao GDPI.
    devolucao_geerc:                Mapped[bool] = mapped_column(server_default=db.false()) # Indica se a devolução é referente ao GEERC.
    devolucao_gratcp:               Mapped[bool] = mapped_column(server_default=db.false()) # Indica se a devolução é referente ao GRATCP.
    devolucao_locomocao_gestor:     Mapped[bool] = mapped_column(server_default=db.false()) # Indica se a devolução é referente ao auxílio de locomoção do gestor.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
