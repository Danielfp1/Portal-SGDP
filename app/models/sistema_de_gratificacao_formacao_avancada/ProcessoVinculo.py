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
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_gratificacao_formacao_avancada.Processo import Processo

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class ProcessoVinculo(db.Model):
    #  Define o nome da tabela no banco de dados
    __tabelename__ = "SGDP_SISTEMA_GRATIFICACAO_FORMACAO_AVANCADA_PROCESSO_VINCULOS"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo_id:                    Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_GRATIFICACAO_FORMACAO_AVANCADA_PROCESSOS.id")) # Id referente ao processo provido da tabela SGDP_SISTEMA_GRATIFICACAO_FORMACAO_AVANCADA_PROCESSOS.
    vinculo_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='processo_formacao_avancada_vinculo')
    processo:           Mapped["Processo"] = db.relationship("Processo", back_populates='processo_formacao_avancada_vinculos')