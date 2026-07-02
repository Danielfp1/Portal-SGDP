# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Sistema import Sistema
    from app.models.base.Log import Log
    from app.models.painel_sgdp.AcessoDashboard import AcessoDashboard
    from app.models.sistema_de_acessos.Aviso import Aviso
    from app.models.sistema_de_acessos.AcessoDetalhado import AcessoDetalhado

# =================================================================================================================================================================
# Model de NivelAcesso
# =================================================================================================================================================================

class SistemaCards(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_ACESSOS_SISTEMAS_CARDS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    sistema_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_ACESSOS_SISTEMAS.id')) # Sistema (ex: 33 [Painel SGDP])
    nome_rota:          Mapped[str] = mapped_column(String(64), nullable=False) # URL da rota do card (ex: validacao_chefia [Progressão Promove]).
    descricao:          Mapped[str] = mapped_column(String(32), nullable=False) # Nome do card.
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now, nullable=False) # Data e hora da última atualização do registro.
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now, nullable=False) # Data e hora da criação do registro.

    # Constraint para evitar duplicatas
    __table_args__ = (db.UniqueConstraint('sistema_id', 'nome_rota', 'descricao', name='unique_card_sistema'),)
# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    sistema:            Mapped["Sistema"] = relationship('Sistema', back_populates='sistema_cards')
    acessos_detalhados:   Mapped[List["AcessoDetalhado"]] = db.relationship('AcessoDetalhado', back_populates='sistema_card')

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================
    
    def to_dict(self) -> dict:
        """Método to_dict personalizado para a classe."""
        return {
            'id': self.id,
            'sistema_id': self.sistema_id,
            'nome_rota': self.nome_rota,
            'descricao': self.descricao,
            'atualizado_em': self.atualizado_em,
            'criado_em': self.criado_em
        }