from typing import Optional, List, Optional, TYPE_CHECKING
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from sqlalchemy.sql.sqltypes import Boolean, Integer
from app.config.db import db
from datetime import datetime, date

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Modulacao import Modulacao
    from app.models.base.Rubrica import Rubrica
    from app.models.base.Referencia import Referencia

class Base(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_BASE'

    id:                        Mapped[int] = mapped_column(primary_key=True)
    modulacao_id:              Mapped[int] = mapped_column(db.ForeignKey("SGDP_MODULACOES.id")) # Id referente modulação do servidor.
    rubrica:                   Mapped[Optional[int]] = mapped_column(Integer) # Código da Rubrica
    data_inicio:               Mapped[Optional[date]] = mapped_column() # Data de início da FC
    dias:                      Mapped[Optional[int]] = mapped_column(nullable=True)
    afastamento:               Mapped[Optional[int]] = mapped_column(nullable=True)
    alunos:                    Mapped[Optional[int]] = mapped_column(nullable=True)
    tipologia:                 Mapped[Optional[int]] = mapped_column(nullable=True)
    frequencia:                Mapped[Optional[float]] = mapped_column(nullable=True)
    variavel_frequencia:       Mapped[Optional[int]] = mapped_column(nullable=True)
    media_nota:                Mapped[Optional[float]] = mapped_column(nullable=True)
    valor:                     Mapped[Optional[float]] = mapped_column(nullable=True)
    tipo_ue:                   Mapped[Optional[str]] = mapped_column(nullable=True)
    tipo_fc:                   Mapped[Optional[str]] = mapped_column(nullable=True)
    parte:                     Mapped[Optional[str]] = mapped_column(nullable=True)
    referencia:                Mapped[Optional[int]] = mapped_column(nullable=True)
    referencia_id:             Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"))
    atualizado_em:             Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                 Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.
    
# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    modulacao:         Mapped["Modulacao"] = db.relationship("Modulacao")
    referencia:        Mapped["Referencia"] = db.relationship("Referencia")
