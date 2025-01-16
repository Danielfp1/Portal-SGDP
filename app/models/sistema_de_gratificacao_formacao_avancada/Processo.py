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
    from app.models.sistema_de_gratificacao_formacao_avancada.ProcessoVinculo import ProcessoVinculo

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Processo(db.Model):
    # Define o nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_GRATIFICACAO_FORMACAO_AVANCADA_PROCESSOS"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo:                       Mapped[str] = mapped_column(String(15)) # Número do processo.
    documento_concessao:            Mapped[str] = mapped_column(String(15)) # Número do documento de concessão.
    docuemnto_requerimento:         Mapped[str] = mapped_column(String(15)) # Número do documento de requerimento.
    observacao:                     Mapped[str] = mapped_column(String(255)) # Observação do processo.
    porcentagem:                    Mapped[str] = mapped_column(String(3))  # Porcentagem da gratificação.
    resposta_sei:                   Mapped[str] = mapped_column(String(255)) # Resposta da automação no SEI.
    status:                         Mapped[str] = mapped_column(String(255)) # Status do processo.
    ataulizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    processo_formacao_avancada_vinculos: Mapped[List["ProcessoVinculo"]] = db.relationship("ProcessoVinculo", back_populates='processo')