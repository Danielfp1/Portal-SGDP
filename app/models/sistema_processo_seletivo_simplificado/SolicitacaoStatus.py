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
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class SolicitacaoStatus(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES_STATUS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    status:                         Mapped[str] = mapped_column(String(50)) # Status da solicitação. Exemplo: Solicitação enviada
    pendente_cre:                   Mapped[bool] = mapped_column(default=False) # Flag para indicar se a solicitação está pendente de análise do CRE.
    pendente_analise:               Mapped[bool] = mapped_column(default=False) # Flag para indicar se a solicitação está pendente de análise.
    pendente_entrevista:            Mapped[bool] = mapped_column(default=False, server_default=db.false()) # Flag para indicar se a solicitação está pendente de entrevista.
    pendente_convocacao:            Mapped[bool] = mapped_column(default=False) # Flag para indicar se a solicitação está pendente de convocação.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    solicitacoes:                   Mapped[List["Solicitacao"]] = db.relationship("Solicitacao", back_populates='status')