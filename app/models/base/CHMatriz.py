# =================================================================================================================================================================
# Model da Tabela Racionalizada da Modulação/Matriz (SGDP_CH_MATRIZ)
# Otimizado via Chaves Estrangeiras para as tabelas bases (Vinculo, Unidade, Funcao)
# =================================================================================================================================================================

from datetime import datetime, date, time
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Integer, BigInteger, SmallInteger, Numeric, Date, DateTime, Time, Boolean, Index, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.db import db

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Unidade import Unidade
    from app.models.base.Funcao import Funcao

class CHMatriz(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CH_MATRIZ'

    # Chave Primária
    id:                                 Mapped[int] = mapped_column(primary_key=True)

    # Foreign Keys para Chaves Já Existentes no Banco
    vinculo_id:                         Mapped[Optional[int]] = mapped_column(ForeignKey('SGDP_VINCULOS.id'), index=True)
    unidade_id:                         Mapped[Optional[int]] = mapped_column(ForeignKey('SGDP_UNIDADES.id'), index=True)
    funcao_id:                          Mapped[Optional[int]] = mapped_column(ForeignKey('SGDP_FUNCOES.id'), index=True)

    # Identificadores Legados da Unidade Escolar (Fallback para cruzamentos diretos)
    codigo_segplan:                     Mapped[Optional[int]] = mapped_column(Integer, index=True)
    codigo_sia:                         Mapped[Optional[int]] = mapped_column(Integer)
    codigo_mec:                         Mapped[Optional[str]] = mapped_column(String(8))

    # Ensino, Modalidade e Estrutura da Turma
    ensino_modalidade:                  Mapped[Optional[str]] = mapped_column(String(100))
    ensino_nivel:                       Mapped[Optional[str]] = mapped_column(String(100))
    codigo_composicao:                  Mapped[Optional[int]] = mapped_column(Integer)
    composicao:                         Mapped[Optional[str]] = mapped_column(String(200))
    cod_serie:                          Mapped[Optional[int]] = mapped_column(Integer)
    serie:                              Mapped[Optional[str]] = mapped_column(String(30))
    turma:                              Mapped[Optional[str]] = mapped_column(String(100))
    codigo_turma:                       Mapped[Optional[int]] = mapped_column(Integer, index=True)
    turno:                              Mapped[Optional[str]] = mapped_column(String(50))
    semestral:                          Mapped[Optional[str]] = mapped_column(String(3))
    integral:                           Mapped[Optional[str]] = mapped_column(String(1))
    multisseriada:                      Mapped[Optional[str]] = mapped_column(String(1))
    prisional:                          Mapped[Optional[str]] = mapped_column(String(1))
    internacao:                         Mapped[Optional[str]] = mapped_column(String(2))

    # Disciplina e Cargas Horárias
    cod_disciplina:                     Mapped[Optional[int]] = mapped_column(Integer, index=True)
    cod_disciplina_see:                 Mapped[Optional[int]] = mapped_column(Integer)
    disciplina:                         Mapped[Optional[str]] = mapped_column(String(420), index=True)
    ch_matriz:                          Mapped[Optional[int]] = mapped_column(Integer)
    ch_semanal:                         Mapped[Optional[int]] = mapped_column(Integer)
    ch_servidor:                        Mapped[Optional[float]] = mapped_column(Numeric(9, 2))
    data_inicio:                        Mapped[Optional[datetime]] = mapped_column(DateTime)
    data_termino:                       Mapped[Optional[datetime]] = mapped_column(DateTime)

    # Modulação, Afastamento e Indicadores de Vacância
    professor:                          Mapped[Optional[str]] = mapped_column(String(3))
    substituicao:                       Mapped[Optional[str]] = mapped_column(String(3))
    sn_deficit:                         Mapped[Optional[bool]] = mapped_column(Boolean, index=True)
    sn_dispensa_modulacao:              Mapped[Optional[bool]] = mapped_column(Boolean)
    sn_readaptado:                      Mapped[Optional[bool]] = mapped_column(Boolean)
    sn_afastado:                        Mapped[Optional[bool]] = mapped_column(Boolean)
    nr_cpf_substituto_ou_afastado:      Mapped[Optional[int]] = mapped_column(BigInteger)

    # Relatório e Categorização
    tipo_modulacao:                     Mapped[Optional[str]] = mapped_column(String(30))
    tipo_relatorio:                     Mapped[Optional[str]] = mapped_column(String(100))
    tipo_relatorio_agrupado:            Mapped[Optional[str]] = mapped_column(String(100))
    area_conhecimento:                  Mapped[Optional[str]] = mapped_column(String(100))

    # Horários da Jornada
    hr_entrada_1:                       Mapped[Optional[time]] = mapped_column(Time)
    hr_saida_1:                         Mapped[Optional[time]] = mapped_column(Time)
    hr_entrada_2:                       Mapped[Optional[time]] = mapped_column(Time)
    hr_saida_2:                         Mapped[Optional[time]] = mapped_column(Time)
    vl_ch_diaria:                       Mapped[Optional[int]] = mapped_column(SmallInteger)

    # Controle do Snapshot / Atualização
    atualizado_em:                      Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)

    nm_tipo_carga_horaria:              Mapped[Optional[str]] = mapped_column(String(100))

    nm_tipo_gdpi:                       Mapped[Optional[str]] = mapped_column(String(100))  
    relatorio:                          Mapped[Optional[str]] = mapped_column(String(100))
    

    # =========================================================================
    # Relacionamentos com as tabelas bases (USANDO back_populates)
    # =========================================================================
    vinculo: Mapped[Optional["Vinculo"]] = relationship("Vinculo", back_populates="modulacoes_matriz")
    unidade: Mapped[Optional["Unidade"]] = relationship("Unidade", back_populates="modulacoes_matriz")
    funcao:  Mapped[Optional["Funcao"]]  = relationship("Funcao", back_populates="modulacoes_matriz")   

    # =========================================================================
    # Índices de Performance Otimizados
    # =========================================================================
    __table_args__ = (
        # 1. Índice para a busca de vacância (Unidade > Disciplina > Déficit)
        Index('idx_ch_matriz_vacancia_opt', 'unidade_id', 'disciplina', 'sn_deficit'),
        
        # 2. Índice composto para a Stored Procedure de sincronização leve
        Index('idx_ch_matriz_sync_opt', 'codigo_segplan', 'codigo_turma', 'cod_disciplina', 'vinculo_id'),
    )