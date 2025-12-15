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
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.base.Referencia import Referencia
    from app.models.base.Modulacao import Modulacao

class Detalhes(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_DETALHES'
    id:                           Mapped[int] = mapped_column(primary_key=True)
    ocorrencia_id:                Mapped[int] = mapped_column(db.ForeignKey("SGDP_OCORRENCIAS.id")) # Id referente à ocorrência provido da tabela SGDP_OCORRENCIAS.
    cod_fc:                       Mapped[Optional[int]] = mapped_column(Integer) # Código da FC
    detalhe_cod_rubrica:          Mapped[Optional[int]] = mapped_column(Integer) # Código da Rubrica
    detalhe_cod_tipo_ocorrencia:  Mapped[Optional[int]] = mapped_column(Integer) # Código do Tipo de Ocorrência
    detalhe_nivel_fc:             Mapped[Optional[str]] = mapped_column(String(100)) # Nível da FC
    detalhe_nome_fc:              Mapped[Optional[str]] = mapped_column(String(100)) # Nome da FC
    detalhe_nome_tipo_ocorrencia: Mapped[Optional[str]] = mapped_column(String(255)) # Nome do Tipo de Ocorrência
    detalhe_tipo_rubrica:         Mapped[Optional[str]] = mapped_column(String(100)) # Tipo da Rubrica
    atualizado_em:                Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                    Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.
    referencia_id:                Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"))
    modulacao_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_MODULACOES.id")) # Id referente modulação do servidor.


# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    ocorrencia:         Mapped["Ocorrencia"] = db.relationship("Ocorrencia")
    referencia:         Mapped["Referencia"] = db.relationship("Referencia")
    modulacao:          Mapped["Modulacao"] = db.relationship("Modulacao")

