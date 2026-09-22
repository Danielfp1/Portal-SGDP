# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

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
    from app.models.base.Servidor import Servidor
    from app.models.base.Referencia import Referencia
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_cadastro_de_processos.TabelaSuperintendente import TabelaSuperintendente

# =================================================================================================================================================================
# Model de HistoricoFuncional
# =================================================================================================================================================================

class HistoricoFuncional(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_HISTORICO_FUNCIONAL'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    referencia_id:                  Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"))
    vinculo_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    processo:                       Mapped[int] = mapped_column(String(255)) # Número do processo.
    dados_json:                     Mapped[Optional[dict]] = mapped_column(db.JSON)  # Dados da página em JSON.
    usuario_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # Id do usuário que realizou a ação.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)  # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now)  # Data e hora da criação do registro.
    data_simulacao:                 Mapped[Optional[date]] = mapped_column(db.Date)  # Data da simulação do histórico funcional.
    data_analise:                   Mapped[Optional[date]] = mapped_column(db.Date)  # Data da análise do histórico funcional.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='historico_funcional')
    referencia:         Mapped["Referencia"] = db.relationship("Referencia")
    usuario:            Mapped['Usuario'] = db.relationship("Usuario", back_populates='')