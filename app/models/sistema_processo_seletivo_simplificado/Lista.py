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
    from app.models.sistema_processo_seletivo_simplificado.Processo import Processo
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Lista(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_LISTAS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    processo_id:                    Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS.id'))
    usuario_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_USUARIOS.id'))
    data_fechamento:                Mapped[date]
    data_publicacao:                Mapped[date]
    status:                         Mapped[str]

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    processo:                       Mapped["Processo"] = db.relationship("Processo", back_populates='listas')
    usuario:                        Mapped["Usuario"] = db.relationship("Usuario", back_populates='listas')
    solicitacoes:                   Mapped[List["Solicitacao"]] = db.relationship("Solicitacao", back_populates='lista')