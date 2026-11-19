# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade
    from app.models.base.UnidadeHistorico import UnidadeHistorico
    from app.models.base.Municipio import Municipio
    from app.models.sistema_de_agendamentos.Agendamento import Agendamento
    from app.models.sistema_de_agendamentos.AgendamentoCoordenacaoRegional import AgendamentoCoordenacaoRegional
    from app.models.sistema_de_agendamentos.Indisponibilidade import Indisponibilidade
    from app.models.base.ContatoCoordenacaoRegional import ContatoCoordenacaoRegional
    from app.models.sistema_de_comparacao_modulacao_x_folha.AcessosCRE import AcessosCRE
    from app.models.sistema_de_relatorio_de_faltas.HistoricoFaltas import HistoricoFaltas

# =================================================================================================================================================================
# Model de CoordenacaoRegional
# =================================================================================================================================================================

class CoordenacaoRegional(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_COORDENACOES_REGIONAIS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    nome:                       Mapped[str] = mapped_column(String(255), unique=True) # Nome da coordenação regional.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    horarios_agendamento:       Mapped["AgendamentoCoordenacaoRegional"] = db.relationship("AgendamentoCoordenacaoRegional", back_populates='coordenacao_regional')
    unidades:                   Mapped[List["Unidade"]] = db.relationship("Unidade", back_populates='coordenacao_regional')
    unidades_historico:         Mapped[List["UnidadeHistorico"]] = db.relationship("UnidadeHistorico", back_populates='coordenacao_regional')
    agendamentos:               Mapped[List["Agendamento"]] = db.relationship("Agendamento", back_populates='coordenacao_regional')
    municipios:                 Mapped[List["Municipio"]] = db.relationship("Municipio", back_populates='coordenacao_regional')
    indisponibilidades:         Mapped[List["Indisponibilidade"]] = db.relationship("Indisponibilidade", back_populates='coordenacao_regional')
    contatos_coordenacao_regional:              Mapped["ContatoCoordenacaoRegional"] = db.relationship("ContatoCoordenacaoRegional", back_populates='coordenacao_regional')
    acessos_cre:                Mapped[List["AcessosCRE"]] = db.relationship("AcessosCRE", back_populates='cre')
    faltas:                     Mapped[List["HistoricoFaltas"]] = db.relationship("HistoricoFaltas", back_populates="coordenacao_regional")