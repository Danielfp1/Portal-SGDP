# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING

# Imports de terceiros
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_acessos.Sistema import Sistema
    from app.models.sistema_de_acessos.SistemaDetalhado import SistemaCards


# =================================================================================================================================================================
# Model de AcessoDashboard
# =================================================================================================================================================================

class AcessoDetalhado(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_ACESSOS_DETALHADO'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    usuario_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_USUARIOS.id')) # Usuário que tem a permissão
    sistema_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_SISTEMAS.id')) # Sistema (ex: 33 [Painel SGDP])
    cartao_nome:        Mapped[str] = mapped_column(String(100)) # Nome do dashboard (ex: 'painel_contratos', 'disciplina_graduacao')
    sistema_card_id:    Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_SISTEMAS_CARDS") , nullable=True) # Nome da "página" do cartão
    permitido:          Mapped[bool] = mapped_column(default=True) # True = permitir acesso, False = negar acesso
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now)

    # Constraint para evitar duplicatas (um usuário só pode ter uma permissão por dashboard)
    __table_args__ = (db.UniqueConstraint('usuario_id', 'sistema_id', 'cartao_nome', name='unique_usuario_sistema_cartao'),)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:            Mapped["Usuario"] = relationship('Usuario', back_populates='acesso_detalhado')
    sistema:            Mapped["Sistema"] = relationship('Sistema', back_populates='acesso_detalhado')
    sistema_card:       Mapped["SistemaCards"] = relationship("SistemaCards", back_populates="acessos_detalhados")

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================

    def to_dict(self) -> dict:
        """Converte a instância do model do SQL Alchemy em um dicionário serializável."""
        return {
            'id': self.id,
            'usuario_id': self.usuario_id,
            'sistema_id': self.sistema_id,
            'cartao_nome': self.cartao_nome,
            'permitido': self.permitido,
            'atualizado_em': self.atualizado_em,
            'criado_em': self.criado_em,
            'usuario': self.usuario.to_dict() if self.usuario else None,
            'sistema': self.sistema.to_dict() if self.sistema else None
        }