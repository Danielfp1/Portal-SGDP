# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Funcao import Funcao
    from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Model de Modulacao
# =================================================================================================================================================================

class Modulacao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_MODULACOES'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    funcao_id:          Mapped[int] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id')) # Id referente à função provida da tabela SGDP_FUNCOES.
    unidade_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id')) # Id referente à unidade provida da tabela SGDP_UNIDADES.
    carga_horaria:      Mapped[float] = mapped_column() # Resumo da carga horária em horas. Carga horária dos professores detalhada em SGDP_AULAS.
    data_inicio:        Mapped[Optional[date]] = mapped_column() # Data de início da modulação mostrada no analítico. Não recomendado de uso para cálculos pelos motivos indicados na data_fim.
    data_fim:           Mapped[Optional[date]] = mapped_column() # Data de fim da modulação. Não é possível detectar a data de fim da modulação dos servidores administrativos de forma precisa, pois a modulação desaparece do analítico quando é finalizada.
    data_aparicao:      Mapped[date] = mapped_column(default=datetime.now(), server_default=func.now()) # Data que a nova modulação foi detectada no analítico.
    data_retirada:      Mapped[Optional[date]] = mapped_column() # Data que a modulação sumiu do analítico, indicando que foi finalizada, mas não é necessariamente igual à data_fim.
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='modulacoes')
    funcao:             Mapped["Funcao"] = db.relationship("Funcao", back_populates='modulacoes')
    unidade:            Mapped["Unidade"] = db.relationship("Unidade", back_populates='modulacoes')