# =================================================================================================================================================================
# Models do Histórico da Modulação/Matriz 2026 (SGDP_CH_MATRIZ_HISTORICO_*)
# Construído a partir dos arquivos diários "C H Matriz x Moduladas - Analitico DD-MM-YYYY.xlsx"
# =================================================================================================================================================================

from datetime import date, datetime
from typing import Optional
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db


class CHMatrizHistoricoArquivo(db.Model):
    """Registro de auditoria dos arquivos diários de CH Matriz processados."""
    __tablename__ = 'SGDP_CH_MATRIZ_HISTORICO_ARQUIVOS'

    data_referencia:                Mapped[date] = mapped_column(Date, primary_key=True)
    ano:                            Mapped[int] = mapped_column(Integer, index=True)
    mes:                            Mapped[int] = mapped_column(Integer, index=True)
    sequencia:                      Mapped[int] = mapped_column(Integer, default=1)
    arquivo_nome:                   Mapped[str] = mapped_column(String(255))
    tamanho_bytes:                  Mapped[Optional[int]] = mapped_column(Integer)
    total_linhas_excel:             Mapped[int] = mapped_column(Integer, default=0)
    total_pares_vinculo_unidade:    Mapped[int] = mapped_column(Integer, default=0)
    processado_em:                  Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class CHMatrizHistoricoAlteracao(db.Model):
    """
    Histórico completo de vigências e alterações (SCD Type 2) de (vinculo_id, unidade_id)
    ao longo dos arquivos diários de CH Matriz.
    Sempre que há entrada, mudança de escola, mudança de CH integral/parcial, GDPI ou função,
    fecha-se a vigência anterior e abre-se uma nova linha.
    """
    __tablename__ = 'SGDP_CH_MATRIZ_HISTORICO_ALTERACOES'

    id:                             Mapped[int] = mapped_column(Integer, primary_key=True)
    ano:                            Mapped[int] = mapped_column(Integer, index=True)
    vinculo_id:                     Mapped[int] = mapped_column(ForeignKey('SGDP_VINCULOS.id'), index=True)
    unidade_id:                     Mapped[int] = mapped_column(ForeignKey('SGDP_UNIDADES.id'), index=True)
    funcao_id:                      Mapped[Optional[int]] = mapped_column(ForeignKey('SGDP_FUNCOES.id'))

    data_inicio_vigencia:           Mapped[date] = mapped_column(Date, index=True)
    data_fim_vigencia:              Mapped[date] = mapped_column(Date, index=True)
    qtd_dias_snapshots:             Mapped[int] = mapped_column(Integer, default=1)
    tipo_alteracao:                 Mapped[str] = mapped_column(String(40), default='ENTRADA')

    ch_doc_int:                     Mapped[float] = mapped_column(Float, default=0.0)
    ch_doc_parc:                    Mapped[float] = mapped_column(Float, default=0.0)
    ch_adm_int:                     Mapped[float] = mapped_column(Float, default=0.0)
    ch_adm_sem_gdpi:                Mapped[float] = mapped_column(Float, default=0.0)
    ch_comp_gdpi:                   Mapped[float] = mapped_column(Float, default=0.0)
    ch_comp_outro:                  Mapped[float] = mapped_column(Float, default=0.0)
    ch_semanal_total:               Mapped[float] = mapped_column(Float, default=0.0)
    ch_matriz_total:                Mapped[float] = mapped_column(Float, default=0.0)

    atua_integral:                  Mapped[bool] = mapped_column(Boolean, default=False)
    professor:                      Mapped[Optional[str]] = mapped_column(String(5))
    nm_tipo_gdpi:                   Mapped[Optional[str]] = mapped_column(String(100))
    tipo_relatorio_agrupado:        Mapped[Optional[str]] = mapped_column(String(100))
    data_inicio_modulacao:          Mapped[Optional[date]] = mapped_column(Date)
    data_termino_modulacao:         Mapped[Optional[date]] = mapped_column(Date)
    arquivo_origem_inicio:          Mapped[Optional[str]] = mapped_column(String(255))
    arquivo_origem_fim:             Mapped[Optional[str]] = mapped_column(String(255))

    atualizado_em:                  Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    criado_em:                      Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    __table_args__ = (
        Index('idx_chm_hist_alt_vinc', 'ano', 'vinculo_id', 'data_inicio_vigencia'),
        Index('idx_chm_hist_alt_un', 'ano', 'unidade_id', 'data_inicio_vigencia'),
    )


class CHMatrizHistoricoMensal(db.Model):
    """
    Consolidado mensal ponderado por dias ativos de (vinculo_id, unidade_id) em cada competência
    (MM/AAAA), construído a partir dos arquivos diários de CH Matriz.
    Permite o cálculo mensal exato de rateio proporcional entre escolas e turnos (Integral vs. Parcial).
    """
    __tablename__ = 'SGDP_CH_MATRIZ_HISTORICO_MENSAL'

    id:                             Mapped[int] = mapped_column(Integer, primary_key=True)
    referencia_id:                  Mapped[Optional[int]] = mapped_column(ForeignKey('SGDP_REFERENCIAS.id'), index=True)
    ano:                            Mapped[int] = mapped_column(Integer, index=True)
    mes:                            Mapped[int] = mapped_column(Integer, index=True)
    vinculo_id:                     Mapped[int] = mapped_column(ForeignKey('SGDP_VINCULOS.id'), index=True)
    unidade_id:                     Mapped[int] = mapped_column(ForeignKey('SGDP_UNIDADES.id'), index=True)
    funcao_id:                      Mapped[Optional[int]] = mapped_column(ForeignKey('SGDP_FUNCOES.id'))

    dias_ativos_mes:                Mapped[int] = mapped_column(Integer, default=0)
    total_dias_mes:                 Mapped[int] = mapped_column(Integer, default=0)
    peso_dias_mes:                  Mapped[float] = mapped_column(Float, default=0.0)

    # Cargas horárias médias ponderadas pelos dias do mês (soma diária / total_dias_mes)
    ch_doc_int:                     Mapped[float] = mapped_column(Float, default=0.0)
    ch_doc_parc:                    Mapped[float] = mapped_column(Float, default=0.0)
    ch_adm_int:                     Mapped[float] = mapped_column(Float, default=0.0)
    ch_adm_sem_gdpi:                Mapped[float] = mapped_column(Float, default=0.0)
    ch_comp_gdpi:                   Mapped[float] = mapped_column(Float, default=0.0)
    ch_comp_outro:                  Mapped[float] = mapped_column(Float, default=0.0)
    ch_semanal_media:               Mapped[float] = mapped_column(Float, default=0.0)
    ch_matriz_media:                Mapped[float] = mapped_column(Float, default=0.0)

    qtd_alteracoes_mes:             Mapped[int] = mapped_column(Integer, default=0)
    atua_integral:                  Mapped[bool] = mapped_column(Boolean, default=False)
    professor:                      Mapped[Optional[str]] = mapped_column(String(5))
    nm_tipo_gdpi:                   Mapped[Optional[str]] = mapped_column(String(100))
    tipo_relatorio_agrupado:        Mapped[Optional[str]] = mapped_column(String(100))
    primeira_data_mes:              Mapped[Optional[date]] = mapped_column(Date)
    ultima_data_mes:                Mapped[Optional[date]] = mapped_column(Date)
    data_inicio_modulacao:          Mapped[Optional[date]] = mapped_column(Date)
    data_termino_modulacao:         Mapped[Optional[date]] = mapped_column(Date)

    atualizado_em:                  Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    criado_em:                      Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    __table_args__ = (
        UniqueConstraint('ano', 'mes', 'vinculo_id', 'unidade_id', name='uq_chm_hist_mensal_key'),
        Index('idx_chm_hist_mensal_un', 'ano', 'mes', 'unidade_id', 'vinculo_id'),
        Index('idx_chm_hist_mensal_vinc', 'vinculo_id', 'ano', 'mes'),
    )
