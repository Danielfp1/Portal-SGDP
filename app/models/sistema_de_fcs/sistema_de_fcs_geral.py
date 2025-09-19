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
    from app.models.sistema_de_fcs.sistema_de_fcs_ramificado import FCsRamificadas
    from app.models.sistema_de_fcs.sistema_de_fcs_unificado import FCsUnificado


# =================================================================================================================================================================
# Model de FCs Servidores
# =================================================================================================================================================================
    # caracteristica:             Mapped[str] = mapped_column(String(50)) # Detalhar ramificações do tipo da FC

class FCsGeral(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_GERAL'

    # Define as colunas da tabela
    # Identificação
    id:                         Mapped[int] = mapped_column(primary_key=True)
    cod_tipo_ocorrencia:        Mapped[int] = mapped_column(String(50)) # Código do tipo de ocorrência
    descricao:                  Mapped[str] = mapped_column(String(200)) # Nome da FC/Grat

    # Classificação
    lotacao:                    Mapped[str] = mapped_column(String(50)) # Centralizada/CRE/Escola
    tabela_origem:              Mapped[str] = mapped_column(String(50)) # TABELA 1, TABELA 2, etc.

    # Quantidades
    qtd_total:                  Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # Soma das colunas qtd_utilizada_fc|qtd_utilizada_grat + qtd_livre
    qtd_utilizada_fc:           Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # Efetivo
    qtd_utilizada_grat:         Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # Ctr Comissionado
    qtd_livre:                  Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # FC/Grat livre

    # Valores financeiros
    valor_unitario:             Mapped[Optional[float]] = mapped_column(nullable=True) # Valor individual FC/GRAT
    valor_total:                Mapped[Optional[float]] = mapped_column(nullable=True) # Valor Total FC/GRAT

    # Controle de mudanças
    movimentacao_qtd:           Mapped[str] = mapped_column(String(50)) # Aumentou/Diminuiu Qtd. Vagas
    data_movimentacao:          Mapped[Optional[date]] = mapped_column() # Data da movimentação
    data_de_termino:            Mapped[Optional[date]] = mapped_column() # Data de término da FC
    
    simbolo:                    Mapped[str] = mapped_column(String(50)) # Porte/Tipologia 
    fixa:                       Mapped[bool] = mapped_column(default=True) # 1 = Sim, 0 = Não Vira Gratificação
   
    # Para FCs de Escola
    qtd_alunos:                 Mapped[Optional[str]] = mapped_column(String(100)) # Se a FC for de Escola, quantidade limite (maior menor) de alunos

    # Id da fc unificada
    fc_unificada_id:            Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_UNIFICADO.id")) # Id referente a FC unificada relacionada.

   
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
    
    fcs_ramificadas:            Mapped[List["FCsRamificadas"]] = db.relationship("FCsRamificadas", back_populates='fc_geral')
    fc_unificada:               Mapped[List["FCsUnificado"]] = db.relationship("FCsUnificado", back_populates='fcs_geral')
