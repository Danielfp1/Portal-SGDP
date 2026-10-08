# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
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
    from app.models.sistema_de_acessos.Sistema import Sistema
    from app.models.base.Log import Log
    from app.models.painel_sgdp.AcessoDashboard import AcessoDashboard
    from app.models.sistema_de_acessos.Aviso import Aviso
    from app.models.sistema_de_acessos.AcessoDetalhado import AcessoDetalhado
    from app.models.sistema_de_acessos.SistemaDetalhado import SistemaCards
    from app.models.sistema_de_acessos.PerfilAcesso import PerfilAcesso

# =================================================================================================================================================================
# Model de NivelAcesso
# =================================================================================================================================================================

class Sistema(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_ACESSOS_SISTEMAS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    nome:               Mapped[str] = mapped_column() # Nome do sistema.
    descricao:          Mapped[str] = mapped_column(String(100), nullable=True) # Breve descrição do sistema
    versao:             Mapped[str] = mapped_column() # Versão do sistema.
    desktop:            Mapped[bool] = mapped_column(default=False, server_default=db.false()) # Flag que indica se o sistema deve ser exibido no desktop.
    web:                Mapped[bool] = mapped_column(default=False, server_default=db.false()) # Flag que indica se o sistema deve ser exibido na web.
    desenvolvimento:    Mapped[bool] = mapped_column(default=False, server_default=db.true()) # Flag que indica que o sistema só deve ser exibido em desenvolvimento.
    bloqueado:          Mapped[bool] = mapped_column(default=False, server_default=db.false()) # Flag que indica se o sistema está bloqueado para novos acessos.
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    acessos:            Mapped[List["Sistema"]] = db.relationship('Acesso', back_populates='sistema')
    logs:               Mapped[List["Log"]] = db.relationship('Log', back_populates='sistema')
    acesso_dashboard:   Mapped[List["AcessoDashboard"]] = db.relationship('AcessoDashboard', back_populates='sistema')
    avisos:             Mapped[List["Aviso"]] = db.relationship('Aviso', back_populates='sistema')
    acesso_detalhado:   Mapped[List["AcessoDetalhado"]] = db.relationship('AcessoDetalhado', back_populates='sistema')
    sistema_cards:      Mapped[List["SistemaCards"]] = db.relationship("SistemaCards", back_populates="sistema")
    perfis:             Mapped[List["PerfilAcesso"]] = db.relationship("PerfilAcesso", back_populates="sistema")

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================

    @property
    def avisos_ativos(self) -> List['Aviso']:
        """Retorna a lista de avisos ativos para o sistema."""
        agora = datetime.now()
        return [aviso.to_dict() for aviso in self.avisos if aviso.data_fim > agora]
    
    def to_dict(self) -> dict:
        """Método to_dict personalizado para a classe."""
        return {'id': self.id, 'nome': self.nome, 'versao': self.versao, 'desktop': self.desktop, 'web': self.web, 'desenvolvimento': self.desenvolvimento, 'bloqueado': self.bloqueado, 'atualizado_em': self.atualizado_em, 'criado_em': self.criado_em, 'avisos': self.avisos_ativos}