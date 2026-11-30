# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
from app.models.base.Turma import Turma
from app.models.base.EscolaQuantitativo import EscolaQuantitativo
from app.models.base.EscolaEstrutura import EscolaEstrutura
from app.models.base.CHMatriz import CHMatriz

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional
    from app.models.base.Municipio import Municipio
    from app.models.base.UnidadeHistorico import UnidadeHistorico
    from app.models.base.Modulacao import Modulacao
    from app.models.base.Aula import Aula
    from app.models.sistema_de_cadastro_de_processos.CadastroProcesso import CadastroProcesso
    from app.models.sistema_de_cadastro_de_processos.AssuntoUnidade import AssuntoUnidade
    from app.models.base.Vinculo import Vinculo    
    from app.models.sistema_de_cadastro_de_processos.AssuntoUnidade import AssuntoUnidade
    from app.models.sistema_de_inclusao.Inclusao import Inclusao
    from app.models.sistema_de_contratos.inclusao.Contrato import Contrato
    from app.models.sistema_de_atestados.Encaminhamento import Encaminhamento
    from app.models.sistema_de_atestados.EncaminhamentoExcecao import EncaminhamentoExcecao
    from app.models.sistema_de_comparacao_modulacao_x_folha.AcessosCRE import AcessosCRE
    from app.models.sistema_de_relatorio_de_faltas.FaltasVinculo import FaltasVinculo

# =================================================================================================================================================================
# Model de Unidade
# =================================================================================================================================================================

class Unidade(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_UNIDADES'

    # Define as colunas da tabela
    id:                                 Mapped[int] = mapped_column(primary_key=True)
    coordenacao_regional_id:            Mapped[int] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id')) # Id referente à coordenação regional provida da tabela SGDP_COORDENACOES_REGIONAIS.
    municipio_id:                       Mapped[int] = mapped_column(db.ForeignKey('SGDP_MUNICIPIOS.id')) # Id referente ao município provido da tabela SGDP_MUNICIPIOS.
    mdl:                                Mapped[int] = mapped_column(unique=True) # Número único relacionado ao SEI de cada unidade.
    inep:                               Mapped[Optional[int]] = mapped_column() # Código relacionado apenas às unidades escolares.
    nome_folha:                         Mapped[str] = mapped_column(String(255)) # Nome da unidade no RHNet.
    nome_analitico:                     Mapped[str] = mapped_column(String(255)) # Nome da unidade no arquivo analítico.
    caracteristica:                     Mapped[Optional[str]] = mapped_column(String(100)) # Característica da unidade. Exemplo: CEPI 9h, CEPI 7h, etc.
    tipo:                               Mapped[Optional[str]] = mapped_column(String(100)) # Tipo da escola no Escola Estrutura.xlsx do Goiás 360.
    unidade_superior:                   Mapped[Optional[int]] = mapped_column() # MDL da unidade superior.
    atualizado_em:                      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                          Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    coordenacao_regional:               Mapped["CoordenacaoRegional"] = db.relationship("CoordenacaoRegional", back_populates='unidades')
    municipio:                          Mapped["Municipio"] = db.relationship("Municipio", back_populates='unidades')
    historico:                          Mapped[List["UnidadeHistorico"]] = db.relationship("UnidadeHistorico", back_populates='unidade')
    modulacoes:                         Mapped[List["Modulacao"]] = db.relationship("Modulacao", back_populates='unidade')
    aulas:                              Mapped[List["Aula"]] = db.relationship("Aula", back_populates='unidade')
    assuntos:                           Mapped[List["AssuntoUnidade"]] = db.relationship("AssuntoUnidade", back_populates='unidade')
    vinculos:                           Mapped[List["Vinculo"]] = db.relationship("Vinculo", back_populates='unidade')
    contratos:                          Mapped[List["Contrato"]] = db.relationship("Contrato", back_populates='unidade')
    encaminhamento_lotacao:             Mapped["Encaminhamento"] = db.relationship("Encaminhamento", foreign_keys="Encaminhamento.unidade_lotacao_id", back_populates='unidade_lotacao')
    encaminhamentos_recebidos:          Mapped[List["Encaminhamento"]] = db.relationship("Encaminhamento", foreign_keys="Encaminhamento.unidade_superior_id", back_populates='unidade_superior')
    encaminhamentos_excecoes:           Mapped[List["EncaminhamentoExcecao"]] = db.relationship("EncaminhamentoExcecao", back_populates='unidade')
    turmas_sige:                        Mapped[List["Turma"]] = db.relationship("Turma", back_populates="unidade")
    escola_quantitativo:                Mapped[Optional["EscolaQuantitativo"]] = db.relationship("EscolaQuantitativo", back_populates="unidade", uselist=False)
    escola_estrutura:                   Mapped[Optional["EscolaEstrutura"]] = db.relationship("EscolaEstrutura", back_populates="unidade", uselist=False)
    modulacoes_matriz:                  Mapped[List["CHMatriz"]] = db.relationship("CHMatriz", back_populates="unidade")
    acessos_cre:                        Mapped[List["AcessosCRE"]] = db.relationship("AcessosCRE", back_populates="unidade")
    faltas:                             Mapped[List["FaltasVinculo"]] = db.relationship("FaltasVinculo", back_populates="unidade")