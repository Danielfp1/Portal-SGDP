# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Servidor import Servidor
    from app.models.base.Unidade import Unidade
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Motivo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_MOTIVOS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                    Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id'))
    solicitacao_id:                 Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES.id'))
    unidade_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id'))
    descricao:                      Mapped[str]

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                       Mapped["Servidor"] = db.relationship("Servidor", back_populates='motivos')
    solicitacao:                    Mapped["Solicitacao"] = db.relationship("Solicitacao", back_populates='motivos')
    unidade:                        Mapped["Unidade"] = db.relationship("Unidade", back_populates='motivos')