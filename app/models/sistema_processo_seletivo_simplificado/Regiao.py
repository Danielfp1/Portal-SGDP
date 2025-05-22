# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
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
    from app.models.base.Municipio import Municipio
    from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Regiao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_REGIOES'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    municipio_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_MUNICIPIOS.id')) # Id referente ao município provido da tabela SGDP_MUNICIPIOS.
    regiao:                         Mapped[str] = mapped_column(String(100)) # Região a que se refere o candidato.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.
    link_wordpress:                 Mapped[Optional[str]] = mapped_column(String(100)) #Link da região no wordpress

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    municipio:                      Mapped["Municipio"] = db.relationship("Municipio", back_populates='regioes')
    inscricoes:                     Mapped[List["Inscricao"]] = db.relationship("Inscricao", back_populates='regiao')
    solicitacoes:                   Mapped[List["Solicitacao"]] = db.relationship("Solicitacao", back_populates='regiao')
