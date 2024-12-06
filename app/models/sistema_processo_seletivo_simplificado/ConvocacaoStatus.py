# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class ConvocacaoStatus(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES_STATUS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    status:                         Mapped[str] = mapped_column(String(50)) # Status da convocação. Exemplo: Candidato convocado, Desistencia formal, Desistencia informal, Aprovado na entrevista, Reprovado na entrevista, Liberado para nova convocação, Finalizado sem possibilidade de retorno, Prazo contratual finalizado.
    edicao:                         Mapped[bool] = mapped_column(default=False) # Flag para indicar se o registro de inscrição relacionado à convocação pode ser editado.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    convocacoes:                   Mapped[List["Convocacao"]] = db.relationship("Convocacao", back_populates='status')
