# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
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
    from app.models.base.Referencia import Referencia
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Cargo import Cargo
    
# =================================================================================================================================================================
# Model de Atualizacao
# =================================================================================================================================================================

class CargaHorariaReferencia(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_APOSENTADORIA_CARGAS_HORARIAS_REFERENCIAS'

    # Define as colunas da tabela
    id:                                 Mapped[int] = mapped_column(primary_key=True)
    referencia_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_REFERENCIAS.id'))
    vinculo_id:                         Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    ch:                                 Mapped[Optional[float]] = mapped_column() # Coluna CH CÁLCULO do arquivo geral da folha.
    cargo_id:                           Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_CARGOS.id'))
    letra:                              Mapped[Optional[str]] = mapped_column(String(1))
    vencimento:                         Mapped[Optional[float]] = mapped_column() # 100046 (Efetivo) ou 100061 + 1200001 (Contrato Temporário)
    licenca:                            Mapped[Optional[str]] = mapped_column(String(5))
    # Base Efetivo complementar (RUBRICAS_BASE_EFETIVO)
    rub_100290:                         Mapped[Optional[float]] = mapped_column(default=0.0) # AUXÍLIO-DOENÇA / SUBSÍDIO
    # Subtotal 2.1 - Com incidência de encargos (RUBRICAS_SUBTOTAL_21)
    rub_200002:                         Mapped[Optional[float]] = mapped_column(default=0.0) # ADIC. TEMPO SERV. - PROFESSOR (Quinquênio/ATS)
    rub_200006:                         Mapped[Optional[float]] = mapped_column(default=0.0) # GRAT. INC. FUNCIONAL
    rub_100021:                         Mapped[Optional[float]] = mapped_column(default=0.0) # QUINQUÊNIO
    rub_200058:                         Mapped[Optional[float]] = mapped_column(default=0.0) # GRAT. FORMAÇÃO AVANÇADA
    rub_100022:                         Mapped[Optional[float]] = mapped_column(default=0.0) # GRAT. INC. FUNCIONAL / ATS
    rub_100161:                         Mapped[Optional[float]] = mapped_column(default=0.0) # VANTAGEM PESSOAL
    rub_100369:                         Mapped[Optional[float]] = mapped_column(default=0.0) # GRATIFICAÇÃO ADICIONAL
    rub_200086:                         Mapped[Optional[float]] = mapped_column(default=0.0) # GRAT. CAPACITAÇÃO CONTINUADA
    # Subtotal 2.2 - Sem incidência de encargos para Efetivo (RUBRICAS_SUBTOTAL_22)
    rub_200069:                         Mapped[Optional[float]] = mapped_column(default=0.0) # COMPL. CARGA HORÁRIA / GRAT. TITULARIDADE
    rub_200050:                         Mapped[Optional[float]] = mapped_column(default=0.0) # SUBSTITUIÇÃO - LEI 13.909
    rub_100065:                         Mapped[Optional[float]] = mapped_column(default=0.0) # COMPLEMENTO SALARIAL / PISO
    rub_200001:                         Mapped[Optional[float]] = mapped_column(default=0.0) # ADIC. TRAB. NOTURNO - PROFESSOR
    rub_100289:                         Mapped[Optional[float]] = mapped_column(default=0.0) # GRATIFICAÇÃO
    # Abono Permanência (RUBRICA_ABONO_PERMANENCIA)
    rub_100085:                         Mapped[Optional[float]] = mapped_column(default=0.0) # ABONO PERMANÊNCIA
    # Rubricas DIF. (Diferenças retroativas realmente pagas em folha, correspondentes às 18 rubricas de impacto)
    rub_dif_ef_enc:                     Mapped[Optional[float]] = mapped_column(default=0.0) # DIF. Efetivo c/ encargos (1000046, 1000313, 1001440, 1000049, 1000053, 1000021, 1000740, 1000022, 1000675, 1001340, 1001121, 1000325)
    rub_dif_ef_sem_enc:                 Mapped[Optional[float]] = mapped_column(default=0.0) # DIF. Efetivo s/ encargos - Subtotal 2.2 (1000933, 1000044, 1000250, 1000048, 1001049)
    rub_dif_ct:                         Mapped[Optional[float]] = mapped_column(default=0.0) # DIF. Contrato c/ encargos (1000313, 1000250, 1000334, 1000933, 1000044)
    atualizado_em:                      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em:                          Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    referencia:                          Mapped["Referencia"] = db.relationship("Referencia", back_populates='cargas_horarias_referencias')
    vinculo:                             Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='cargas_horarias_referencias')
    cargo:                               Mapped[Optional["Cargo"]] = db.relationship("Cargo", back_populates='cargas_horarias_referencias')