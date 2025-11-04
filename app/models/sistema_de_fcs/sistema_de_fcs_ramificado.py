from typing import List, Optional, TYPE_CHECKING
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
    from app.models.sistema_de_fcs.sistema_de_fcs_geral import FCsGeral
    from app.models.base.RubricaVinculo import Rubrica
    from app.models.sistema_de_fcs.sistema_de_fcs_servidores import FCsServidor
    from app.models.sistema_de_fcs.Ramificada import Ramificada
    # from app.models.sistema_de_fcs.sistema_de_fcs_vagas import FCsVagas

class FCsRamificadas(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_RAMIFICADO'

    # Define as colunas da tabela
    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    fc_id:                      Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_GERAL.id")) # Id referente a FC do vínculo relacionado.
    caracteristica:             Mapped[str] = mapped_column(String(50)) # Nome secundário
    cod_tipo_ocorrencia:        Mapped[Optional[int]] = mapped_column(String(50)) # Código do tipo de ocorrência
    cod_fc:                     Mapped[int] = mapped_column(String(50)) # Código da FC)
    
    # Quantidades
    rubrica:                    Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_RUBRICAS.id")) # rubrica vinculada a FC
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
    fixa:                       Mapped[Optional[bool]] = mapped_column(default=True) # 1 = Sim, 0 = Não Vira Gratificação

    # Para FCs de Escola
    frequencia:                 Mapped[Optional[str]] = mapped_column(String(100)) # Se a FC for de Escola, frequência limite (maior menor) dos alunos

    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
    
    fc_geral:                   Mapped[List["FCsGeral"]] = db.relationship("FCsGeral", back_populates='fcs_ramificadas')
    rubrica_fc:                 Mapped["Rubrica"] = db.relationship("Rubrica", back_populates='fcs_ramificadas')
    fcs_servidores:             Mapped["FCsServidor"] = db.relationship("FCsServidor", back_populates='fc_ramificada')
    ramificada_nova:            Mapped[List["Ramificada"]] = db.relationship("Ramificada", back_populates='ramificada_antiga')
    # vagas:                      Mapped[List["FCsVagas"]] = db.relationship("FCsVagas", back_populates='id_fc_ramificada')
