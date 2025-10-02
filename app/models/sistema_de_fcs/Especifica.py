from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Integer, Boolean, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_fcs.Geral import Geral
    from app.models.sistema_de_fcs.Ramificada import Ramificada
    from app.models.sistema_de_fcs.Vaga import Vagas


# =================================================================================================================================================================
# Model especificação de Entidades
# =================================================================================================================================================================

class Especifica(db.Model):
    __tablename__ = "SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_ESPECIFICAS"
    
    # PK e FKs
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_geral: Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_GERAIS.id"))
    
    # Identificadores
    cod_fc: Mapped[Optional[str]] = mapped_column(String(10), nullable=True) # Código da FC/Grat importado do RHNet
    simbolo: Mapped[Optional[str]] = mapped_column(String(50), nullable=True) # Símbolo importado do RHNet (ex: FC-APED1, FCESECAF - 13, etc)
    tipo: Mapped[Optional[str]] = mapped_column(String(20), nullable=True) # Função Comissionada ou Gratificação
    
    # Dados
    especificacao: Mapped[str] = mapped_column(String(200), nullable=False) # Elemento de especificação (nome + número, letra, etc)
    lotacao: Mapped[str] = mapped_column(String(50), nullable=False)  # Centralizada/CRE/Escola/etc
    qtde_vagas: Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # Quantidade de vagas para essa FC/Grat específica
    valor_total: Mapped[Optional[float]] = mapped_column(Float, nullable=True) # Valor somado de todos os tipos de ocorrências que compõem essa FC/Grat
    qtde_alunos: Mapped[Optional[String]] = mapped_column(String(100), nullable=True) # Quantidade de alunos (se aplicável)
    frequencia_alunos: Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # Frequência de alunos para calcular valor da FC/Grat de escola (se aplicável)
    inclusao_calculo: Mapped[Optional[String]] = mapped_column(String(100), nullable=True) # Informação sobre inclusão no cálculo (se aplicável)
    obs: Mapped[Optional[str]] = mapped_column(String(200), nullable=True) # Observações gerais sobre a FC/Grat específica
    
    # Controle
    status_inativa: Mapped[bool] = mapped_column(Boolean, default=False) # Indica se a FC/Grat está inativa (não deve ser mais usada)
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos
# =================================================================================================================================================================

    geral: Mapped["Geral"] = relationship("Geral", back_populates="especificas")
    ramificadas: Mapped[List["Ramificada"]] = relationship("Ramificada", back_populates="especifica")
    vagas: Mapped[List["Vagas"]] = relationship("Vagas", back_populates="especifica")
