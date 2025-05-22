# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column, relationship

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_acessos.Sistema import Sistema
    from app.models.sistema_de_acessos.NivelAcesso import NivelAcesso

# =================================================================================================================================================================
# Model de Acesso
# =================================================================================================================================================================

class Acesso(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_ACESSOS_ACESSOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    usuario_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_USUARIOS.id')) # Id referente ao usuário provido da tabela de usuários.
    sistema_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_SISTEMAS.id')) # Id referente ao sistema provido da tabela de sistemas.
    nivel_acesso_id:    Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_NIVEIS_ACESSOS.id')) # Id referente ao nível de acesso provido de níveis de acesso.
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:            Mapped["Usuario"] = db.relationship('Usuario', back_populates='acessos')
    sistema:            Mapped["Sistema"] = db.relationship('Sistema', back_populates='acessos')
    nivel_acesso:       Mapped["NivelAcesso"] = db.relationship('NivelAcesso', back_populates='acessos')

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================

    def to_dict(self) -> dict:
        """Converte a instância do model do SQL Alchemy em um dicionário serializável."""
        return {'id': self.id, 'usuario_id': self.usuario_id, 'sistema_id': self.sistema_id, 'nivel_acesso_id': self.nivel_acesso_id, 'atualizado_em': self.atualizado_em, 'criado_em': self.criado_em, 'sistema': self.sistema.to_dict(), 'nivel_acesso': self.nivel_acesso.to_dict()}