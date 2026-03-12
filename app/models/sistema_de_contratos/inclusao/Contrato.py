# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from decimal import Decimal
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional
import json

# Imports de terceiros
from sqlalchemy import String, or_, Text, Numeric, UnicodeText, TypeDecorator
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Cargo import Cargo
    from app.models.base.Unidade import Unidade
    from app.models.base.Funcao import Funcao
    from app.models.base.Referencia import Referencia
    from app.models.sistema_de_contratos.ControleVagaContrato import ControleVagaContrato
    from app.models.sistema_de_contratos.inclusao.ContratoStatus import ContratoStatus
    from app.models.sistema_de_contratos.inclusao.AutomacaoLog import AutomacaoLog
    from app.models.sistema_de_contratos.inclusao.DadoPessoal import DadoPessoal

# =================================================================================================================================================================
# Model de ControleVaga
# =================================================================================================================================================================

class Contrato(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CONTRATOS_INCLUSAO_CONTRATOS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True) # Chave de identificação
    numero_processo:                Mapped[Optional[str]] = mapped_column(String(15)) # Guarda o número do processo relacionado a contratação
    unidade_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id')) # Chave que guarda a unidade de destino
    vinculo_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Chave que referência o vinculo do contrato
    data_inicio:                    Mapped[Optional[date]] = mapped_column() # Guarda a data de início do contrato
    anexos:                         Mapped[Optional[dict]] = mapped_column(db.JSON) # Guarda um json com o caminho temporário de cada documento que será anexado ao sei
    referencia_id:                  Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_REFERENCIAS.id')) # Chave que guarda a referência de inclusão em folha
    status_id:                      Mapped[str] = mapped_column(db.ForeignKey('SGDP_SISTEMA_CONTRATOS_INCLUSAO_CONTRATO_STATUS.id')) # Guarda o status em que se encontra a contratação do servidor
    funcao_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id')) # Guarda a função
    cargo_id:                       Mapped[int] = mapped_column(db.ForeignKey('SGDP_CARGOS.id')) # Guarda o cargo
    ch_vencimento:                  Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2)) # Guarda o ch de vencimento
    obs_cre:                        Mapped[Optional[str]] = mapped_column(Text) # Armazena qual quer onservação que a regional decidir fazer
    obs_mdl:                        Mapped[Optional[str]] = mapped_column(Text) # Armazena qual quer observação que a modulação fizer ao analisar
    obs_sucot:                      Mapped[Optional[str]] = mapped_column(Text) # Armazena qual quer observação que a supervisão de contratos fizer ao analisar
    excluido:                       Mapped[bool] = mapped_column(server_default=db.false()) # Variável de controle para indicar se a contratação foi descontinuada
    motivo_excluido:                Mapped[Optional[str]] = mapped_column(Text) # Armazena o motivo pelo qual a contratação foi excluida/descontinuada
    metodo_contratacao:             Mapped[Optional[str]] = mapped_column(String(15)) # Armazena o método ao qual esse contrato foi contratado
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade:                        Mapped["Unidade"] = db.relationship("Unidade", back_populates='contratos')
    funcao:                         Mapped["Funcao"] = db.relationship("Funcao", back_populates='contratos')
    cargo:                          Mapped["Cargo"] = db.relationship("Cargo", back_populates='contratos')
    referencia:                     Mapped["Referencia"] = db.relationship("Referencia", back_populates='contratos')
    controle_vaga:                  Mapped["ControleVagaContrato"] = db.relationship("ControleVagaContrato", back_populates="contrato")
    status:                         Mapped["ContratoStatus"] = db.relationship("ContratoStatus", back_populates='contratos')
    automacoes:                     Mapped[List["AutomacaoLog"]] = db.relationship("AutomacaoLog", back_populates="contrato")
    dados_pessoais:                 Mapped["DadoPessoal"] = db.relationship("DadoPessoal", back_populates="contrato")

