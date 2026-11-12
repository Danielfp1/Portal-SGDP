# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.RubricaVinculo import RubricaVinculo
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
    from app.models.sistema_de_contratos.inclusao.Contrato import Contrato
    from app.models.sistema_de_aposentadoria.CargaHorariaReferencia import CargaHorariaReferencia
    from app.models.sistema_de_aposentadoria.SalarioMinimo import SalarioMinimo
    from app.models.sistema_de_aposentadoria.EstruturaSalarial import EstruturaSalarial
    from app.models.sistema_de_ressarcimentos.Ressarcimento import Ressarcimento
    from app.models.sistema_de_atestados.SolicitacaoAtestado import SolicitacaoAtestado
    from app.models.sistema_de_atestados.Devolucao import Devolucao
    from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
    from app.models.sistema_de_ferias.SolicitacaoFerias import SolicitacaoFerias

# =================================================================================================================================================================
# Model de Referencia
# =================================================================================================================================================================

class Referencia(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_REFERENCIAS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    mes:                        Mapped[int] = mapped_column() # Mês de referência do pagamento.
    ano:                        Mapped[int] = mapped_column() # Ano da folha de pagamento.
    comparativos_de_diferencas: Mapped[Optional[str]] = mapped_column(String(20)) # Dia limite para a comparação de diferenças conforme mostrado na tabela do RHNet.
    comparativos:               Mapped[Optional[str]] = mapped_column(String(20)) # Dia limite para a comparação conforme mostrado na tabela do RHNet.
    bloqueios:                  Mapped[Optional[str]] = mapped_column(String(20)) # Dia limite para bloqueio conforme mostrado na tabela do RHNet.
    entrega_tesouro:            Mapped[Optional[str]] = mapped_column(String(20)) # Dia limite da entrega conforme mostrado na tabela do RHNet.
    abertura_real:              Mapped[Optional[date]] = mapped_column() # Dia que o fechamento realmente aconteceu. Preenchido manualmente.
    fechamento_real:            Mapped[Optional[date]] = mapped_column() # Dia que o fechamento realmente aconteceu. Preenchido manualmente.
    fechamento_frequencia:      Mapped[Optional[date]] = mapped_column() # Dia do fechamento da frequência do mês. Preenchido manualmente.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    rubricas_vinculos:          Mapped[List["RubricaVinculo"]] = db.relationship("RubricaVinculo", back_populates='referencia')
    convocacoes:                Mapped[List["Convocacao"]] = db.relationship("Convocacao", back_populates='referencia')
    contratos:                  Mapped[List["Contrato"]] = db.relationship("Contrato", back_populates="referencia")
    cargas_horarias_referencias:Mapped[List["CargaHorariaReferencia"]] = db.relationship("CargaHorariaReferencia", back_populates='referencia')
    salarios_minimos:           Mapped[List["SalarioMinimo"]] = db.relationship("SalarioMinimo", back_populates='referencia')
    estruturas_salariais:       Mapped[List["EstruturaSalarial"]] = db.relationship("EstruturaSalarial", back_populates='referencia')
    ressarcimentos:             Mapped[List["Ressarcimento"]] = db.relationship("Ressarcimento", back_populates='referencia' )
    solicitacoes:               Mapped[List["SolicitacaoAtestado"]] = db.relationship("SolicitacaoAtestado", back_populates='referencia')
    devolucoes:                 Mapped[List["Devolucao"]] = db.relationship("Devolucao", back_populates='referencia')
    processos_lp:               Mapped[List["ProcessoLP"]] = db.relationship("ProcessoLP", back_populates="referencia")
    ferias_lancadas:            Mapped[List["SolicitacaoFerias"]] = db.relationship("SolicitacaoFerias", back_populates='referencia')