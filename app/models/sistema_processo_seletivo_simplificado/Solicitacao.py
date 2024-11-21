# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.base.Municipio import Municipio
    from app.models.sistema_processo_seletivo_simplificado.Motivo import Motivo
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
    from app.models.sistema_processo_seletivo_simplificado.Processo import Processo

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Solicitacao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo_id:                    Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS.id'))
    municipio_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_MUNICIPIOS.id'))
    quantidade:                     Mapped[int]
    disciplina:                     Mapped[str]
    data_solicitacao:               Mapped[date]
    usuario_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_USUARIOS.id'))
    status:                         Mapped[str]

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:                        Mapped["Usuario"] = db.relationship("Usuario", back_populates='solicitacoes')
    municipio:                      Mapped["Municipio"] = db.relationship("Municipio", back_populates='solicitacoes')
    motivos:                        Mapped[List["Motivo"]] = db.relationship("Motivo", back_populates='solicitacao')
    convocacoes:                    Mapped[List["Convocacao"]] = db.relationship("Convocacao", back_populates='solicitacao')
    processo:                       Mapped["Processo"] = db.relationship("Processo", back_populates='solicitacoes')