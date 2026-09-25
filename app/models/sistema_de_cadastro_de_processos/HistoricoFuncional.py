# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Referencia import Referencia
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Model de HistoricoFuncional
# =================================================================================================================================================================

class HistoricoFuncional(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_HISTORICO_FUNCIONAL'

    # Define as colunas da tabela
    id:             Mapped[int] = mapped_column(primary_key=True)
    referencia_id:  Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"))
    vinculo_id:     Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Id referente ao vínculo proveniente da tabela SGDP_VINCULOS.
    processo:       Mapped[str] = mapped_column(String(255)) # Número do processo.
    dados_json:     Mapped[Optional[dict]] = mapped_column(db.JSON) # Dados da página em JSON.
    usuario_id:     Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # Id do usuário que realizou a ação.
    atualizado_em:  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    data_simulacao: Mapped[Optional[date]] = mapped_column(db.Date) # Data da simulação do histórico funcional.
    data_analise:   Mapped[Optional[date]] = mapped_column(db.Date) # Data da análise do histórico funcional.

    # Garante que não existirão duas linhas para o mesmo vínculo + processo + data_simulação
    __table_args__ = (db.UniqueConstraint('vinculo_id', 'processo', 'data_simulacao', name='uq_vinculo_processo_datasim'),)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:    Mapped["Vinculo"] = relationship("Vinculo", back_populates='historico_funcional')
    referencia: Mapped["Referencia"] = relationship("Referencia")
    usuario:    Mapped["Usuario"] = relationship("Usuario")

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================

    def to_dict(self) -> dict:
        """Converte a instância do model do SQLAlchemy em um dicionário serializável."""
        return {
            'id': self.id,
            'referencia_id': self.referencia_id,
            'vinculo_id': self.vinculo_id,
            'processo': self.processo,
            'dados_json': self.dados_json,
            'usuario_id': self.usuario_id,
            'atualizado_em': self.atualizado_em.strftime('%Y-%m-%d %H:%M:%S') if self.atualizado_em else None,
            'criado_em': self.criado_em.strftime('%Y-%m-%d %H:%M:%S') if self.criado_em else None,
            'data_simulacao': self.data_simulacao.strftime('%Y-%m-%d') if self.data_simulacao else None,
            'data_analise': self.data_analise.strftime('%Y-%m-%d') if self.data_analise else None,
            'vinculo': self.vinculo.to_dict() if self.vinculo else None,
            'referencia': self.referencia.to_dict() if self.referencia else None,
            'usuario': self.usuario.to_dict() if self.usuario else None
        }