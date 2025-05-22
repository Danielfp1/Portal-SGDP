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
    from app.models.sistema_de_ressarcimentos.DadosCessao import DadosCessao
    from app.models.sistema_de_ressarcimentos.VinculosExternos import VinculosExternos

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class CessaoVinculos(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_RESSARCIMENTOS_CESSAO_VINCULOS"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo_id:                    Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_RESSARCIMENTOS_DADOS_CESSAO.id")) # Id referente ao processo provido da tabela SGDP_SISTEMA_GRATIFICACAO_FORMACAO_AVANCADA_PROCESSOS.
    vinculo_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id"), nullable=True) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    vinculo_externo_id:             Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_RESSARCIMENTOS_VINCULOS_EXTERNOS.id"), nullable=True) # Id referente ao vínculo provido da tabela VINCULOS_EXTERNOS.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:                    Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='dados_cessao_vinculo')
    cessao:                     Mapped["DadosCessao"] = db.relationship("DadosCessao", back_populates='cessao_vinculos')
    vinculo_externos:           Mapped[List["VinculosExternos"]] = db.relationship("VinculosExternos", back_populates='cessao_externos')


