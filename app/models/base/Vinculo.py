# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String, or_
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
from app.models.base.Modulacao import Modulacao
from app.models.sistema_de_documentos_sei.HistoricoGeaads import HistoricoGeaads

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Servidor import Servidor
    from app.models.base.Cargo import Cargo
    from app.models.base.Modulacao import Modulacao
    from app.models.base.Aula import Aula
    from app.models.base.RubricaVinculo import RubricaVinculo
    from app.models.base.Ferias import Ferias
    from app.models.sistema_de_atualizacao_do_banco.SistemaAtualizacaoBancoLogVinculo import SistemaAtualizacaoBancoLogVinculo
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
    from app.models.sistema_de_gratificacao_formacao_avancada.ProcessoVinculo import ProcessoVinculo
    from app.models.sistema_de_cadastro_de_processos.CadastroProcesso import CadastroProcesso
    from app.models.sistema_de_ressarcimentos.CessaoVinculos import CessaoVinculos
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
    from app.models.base.Unidade import Unidade
    from app.models.sistema_de_inclusao.Inclusao import Inclusao
    from app.models.sistema_de_fcs.sistema_de_fcs_servidores import FCsServidor
    # from app.models.sistema_de_fcs.Vaga import Vagas
    from app.models.sistema_de_licenca_premio.AfastamentosLp import AfastamentosLp
    from app.models.sistema_de_licenca_premio.Quinquenios import Quinquenios
    from app.models.sistema_de_licenca_premio.RegistrosCalculoLp import RegistrosCalculoLp
    from app.models.sistema_de_licenca_premio.RankingLp import RankingLP
    from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
    from app.models.sistema_de_aposentadoria.CargaHorariaReferencia import CargaHorariaReferencia
    from app.models.sistema_de_cadastro_de_processos.ProcessosGoiasprev import ProcessosGoiasprev
    from app.models.sistema_de_cadastro_de_processos.RegistroInteressados import RegistroInteressados
    from app.models.sistema_de_progressao_promove.ProcessoPromove import ProcessoPromove
    from app.models.sistema_de_atestados.SolicitacaoVinculo import SolicitacaoVinculo
    from app.models.sistema_de_atestados.EncaminhamentoVinculo import EncaminhamentoVinculo
    from app.models.sistema_de_atestados.EncaminhamentoExcecao import EncaminhamentoExcecao
    from app.models.sistema_de_atestados.Devolucao import Devolucao
    from app.models.base.CargoComissao import CargoComissao
    from app.models.sistema_de_licenca_premio.LocksLP import LocksLP
    from app.models.sistema_de_ferias.SolicitacaoFerias import SolicitacaoFerias
    from app.models.sistema_de_ferias.ProcessoFerias import ProcessoFerias
    from app.models.sistema_de_cadastro_de_processos.HistoricoFuncional import HistoricoFuncional
    from app.models.base.CHMatriz import CHMatriz
    from app.models.base.AcertoEfetivo import AcertoEfetivo
    from app.models.sistema_de_relatorio_de_faltas.FaltasVinculo import FaltasVinculo
    from app.models.sistema_de_progressao_e_promocao.ProcessoProgressaoPromocao import ProcessoProgressaoPromocao

# =================================================================================================================================================================
# Model de Vinculo
# =================================================================================================================================================================

class Vinculo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_VINCULOS'

    # Define as colunas da tabela
    id:                           Mapped[int] = mapped_column(primary_key=True)
    vinculo:                      Mapped[Optional[int]] = mapped_column() # Número do vínculo. É opcional devido aos estagiários e servidores de outros órgãos que não temos acesso ao número do vínculo.
    servidor_id:                  Mapped[int] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id')) # Id referente ao servidor da tabela SGDP_SERVIDORES.
    unidade_id:                   Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id')) # Id referente à unidade da tabela SGDP_UNIDADES.
    cargo_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_CARGOS.id')) # Id referente ao cargo da tabela SGDP_CARGOS.
    situacao_vinculo:             Mapped[Optional[str]] = mapped_column(String(50)) # Descrição da situação do vínculo.
    data_inicio:                  Mapped[Optional[date]] = mapped_column() # Data de inclusão do vínculo.
    data_fim:                     Mapped[Optional[date]] = mapped_column() # Data de exclusão do vínculo.
    fora_da_folha_pagamento:      Mapped[bool] = mapped_column(server_default=db.false()) # Indica se o vínculo apareceu na última folha de pagamento.
    ch_mensal:                    Mapped[Optional[float]] = mapped_column() # Carga horária mensal do vínculo registrada na folha de pagamento.
    atualizado_em:                Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                    Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    nivel_salarial:               Mapped[Optional[str]] = mapped_column(String(10)) # Nível/Referência do CARGO EFETIVO.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                           Mapped["Servidor"] = db.relationship("Servidor", back_populates='vinculos')
    unidade:                            Mapped["Unidade"] = db.relationship("Unidade", back_populates='vinculos')
    cargo:                              Mapped["Cargo"] = db.relationship("Cargo", back_populates='vinculos')
    modulacoes:                         Mapped[List["Modulacao"]] = db.relationship("Modulacao", back_populates='vinculo')
    aulas:                              Mapped[List["Aula"]] = db.relationship("Aula", back_populates='vinculo')
    rubricas_vinculos:                  Mapped[List["RubricaVinculo"]] = db.relationship("RubricaVinculo", back_populates='vinculo')
    logs_vinculo:                       Mapped[List["SistemaAtualizacaoBancoLogVinculo"]] = db.relationship("SistemaAtualizacaoBancoLogVinculo", back_populates='vinculo')
    convocacoes:                        Mapped[List["Convocacao"]] = db.relationship("Convocacao", back_populates='vinculo')
    processo_formacao_avancada_vinculo: Mapped["ProcessoVinculo"] = db.relationship("ProcessoVinculo", back_populates='vinculo')
    processos:                          Mapped[List["CadastroProcesso"]] = db.relationship("CadastroProcesso", back_populates='vinculo')
    dados_cessao_vinculo:               Mapped["CessaoVinculos"] = db.relationship("CessaoVinculos", back_populates='vinculo')
    ocorrencias:                        Mapped[List["Ocorrencia"]] = db.relationship("Ocorrencia", back_populates='vinculo')
    vinculos_ferias_coletivas:          Mapped[List["VinculosFeriasColetivas"]] = db.relationship("VinculosFeriasColetivas", back_populates='vinculo')
    inclusao:                           Mapped[List["Inclusao"]] = db.relationship("Inclusao", back_populates='vinculo', foreign_keys="Inclusao.vinculo_id")
    inclusoes_substituicao:             Mapped[List["Inclusao"]] = db.relationship("Inclusao", back_populates="vinculo_substituicao", foreign_keys='Inclusao.substituicao_vinculo_id')
    fcs_servidores:                     Mapped[List["FCsServidor"]] = db.relationship("FCsServidor", back_populates='vinculo', foreign_keys="FCsServidor.vinculo_id")
    fcs_substituicao:                   Mapped[List["FCsServidor"]] = db.relationship("FCsServidor", back_populates="substituicao_vinculo", foreign_keys="FCsServidor.substituicao_vinculo_id")
    afastamentos_lp:                    Mapped[List["AfastamentosLp"]] = db.relationship("AfastamentosLp", back_populates='vinculo')
    quinquenios_lp:                     Mapped[List["Quinquenios"]] = db.relationship("Quinquenios", back_populates="vinculo")
    registros_lp:                       Mapped[List["RegistrosCalculoLp"]] = db.relationship("RegistrosCalculoLp", back_populates="vinculo_id_calculo")
    ranking_lp:                         Mapped["RankingLP"] = db.relationship("RankingLP", back_populates="vinculo")
    processos_lp:                       Mapped[List["ProcessoLP"]] = db.relationship("ProcessoLP", back_populates="vinculo")
    cargas_horarias_referencias:        Mapped[List["CargaHorariaReferencia"]] = db.relationship("CargaHorariaReferencia", back_populates='vinculo')
    processo_goiasprev:                 Mapped["ProcessosGoiasprev"] = db.relationship("ProcessosGoiasprev", back_populates='vinculo', uselist=False)
    sei_interessados:                   Mapped["RegistroInteressados"] = db.relationship("RegistroInteressados", back_populates='vinculo', foreign_keys='RegistroInteressados.vinculo_id')
    processo_pregressao_promove:        Mapped["ProcessoPromove"] = db.relationship("ProcessoPromove", back_populates="vinculo")
    vinculo_solicitacoes:               Mapped[List["SolicitacaoVinculo"]] = db.relationship("SolicitacaoVinculo", back_populates="vinculo")
    vinculo_encaminhamentos:            Mapped[List["EncaminhamentoVinculo"]] = db.relationship("EncaminhamentoVinculo", back_populates="vinculo")
    encaminhamento_excecao:             Mapped["EncaminhamentoExcecao"] = db.relationship("EncaminhamentoExcecao", back_populates="vinculo")
    devolucoes:                         Mapped[List["Devolucao"]] = db.relationship("Devolucao", back_populates="vinculo")
    cargos_comissoes:                   Mapped[List["CargoComissao"]] = db.relationship("CargoComissao", back_populates="vinculo")
    ferias:                             Mapped[List["Ferias"]] = db.relationship("Ferias", back_populates="vinculo")
    vinculo_geaads:                     Mapped["HistoricoGeaads"] = db.relationship("HistoricoGeaads", back_populates="vinculo")
    locks_lp:                           Mapped[List["LocksLP"]] = db.relationship("LocksLP", back_populates='vinculo')
    faltas:                             Mapped[List["FaltasVinculo"]] = db.relationship("FaltasVinculo", back_populates="vinculo")
    
    # processos:                          Mapped[List["CadastroProcesso"]] = db.relationship("CadastroProcesso", back_populates='vinculo')
    # dados_cessao_vinculo:               Mapped["CessaoVinculos"] = db.relationship("CessaoVinculos", back_populates='vinculo')
    # ocorrencias:                        Mapped[List["Ocorrencia"]] = db.relationship("Ocorrencia", back_populates='vinculo')
    # vinculos_ferias_coletivas:          Mapped[List["VinculosFeriasColetivas"]] = db.relationship("VinculosFeriasColetivas", back_populates='vinculo')
    # inclusao:                           Mapped[List["Inclusao"]] = db.relationship("Inclusao", back_populates='vinculo', foreign_keys="Inclusao.vinculo_id")
    # inclusoes_substituicao:             Mapped[List["Inclusao"]] = db.relationship("Inclusao", back_populates="vinculo_substituicao", foreign_keys='Inclusao.substituicao_vinculo_id')
    # fcs_servidores:                     Mapped[List["FCsServidor"]] = db.relationship("FCsServidor", back_populates='vinculo', foreign_keys="FCsServidor.vinculo_id")
    # fcs_substituicao:                   Mapped[List["FCsServidor"]] = db.relationship("FCsServidor", back_populates="substituicao_vinculo", foreign_keys="FCsServidor.substituicao_vinculo_id")
    # afastamentos_lp:                    Mapped[List["AfastamentosLp"]] = db.relationship("AfastamentosLp", back_populates='vinculo')
    # quinquenios_lp:                     Mapped[List["Quinquenios"]] = db.relationship("Quinquenios", back_populates="vinculo")
    # registros_lp:                       Mapped[List["RegistrosCalculoLp"]] = db.relationship("RegistrosCalculoLp", back_populates="vinculo_id_calculo")
    # ranking_lp:                         Mapped["RankingLP"] = db.relationship("RankingLP", back_populates="vinculo")
    # cargas_horarias_referencias:        Mapped[List["CargaHorariaReferencia"]] = db.relationship("CargaHorariaReferencia", back_populates='vinculo')
    # processo_goiasprev:                 Mapped["ProcessosGoiasprev"] = db.relationship("ProcessosGoiasprev", back_populates='vinculo', uselist=False)
    # sei_interessados:                   Mapped["RegistroInteressados"] = db.relationship("RegistroInteressados", back_populates='vinculo', foreign_keys='RegistroInteressados.vinculo_id')
    ferias_solicitadas:                 Mapped[List["SolicitacaoFerias"]] = db.relationship("SolicitacaoFerias", back_populates='vinculo')
    processo_ferias:                    Mapped["ProcessoFerias"] = db.relationship("ProcessoFerias", back_populates='vinculo')
    historico_funcional:                Mapped[List["HistoricoFuncional"]] = db.relationship("HistoricoFuncional", back_populates='vinculo')
    modulacoes_matriz:                  Mapped[List["CHMatriz"]] = db.relationship("CHMatriz", back_populates="vinculo")
    acertos_efetivos:                   Mapped[List["AcertoEfetivo"]] = db.relationship("AcertoEfetivo", back_populates="vinculo")
    processos_progressao_promocao:      Mapped[List["ProcessoProgressaoPromocao"]] = db.relationship("ProcessoProgressaoPromocao", back_populates="vinculo")

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================

    def to_dict(self) -> dict:
        """Converte a instância do model do SQL Alchemy em um dicionário serializável."""
        return {
            'id': self.id,
            'vinculo': self.vinculo,
            'servidor_id': self.servidor_id,
            'cargo_id': self.cargo_id,
            'cargo': self.cargo.to_dict() if self.cargo else None,
            'situacao_vinculo': self.situacao_vinculo,
            'data_inicio': self.data_inicio.strftime('%d/%m/%Y') if self.data_inicio else None,
            'data_fim': self.data_fim.strftime('%d/%m/%Y') if self.data_fim else None,
            'fora_da_folha_pagamento': self.fora_da_folha_pagamento,
            'ch_mensal': self.ch_mensal,
            'atualizado_em': self.atualizado_em,
            'criado_em': self.criado_em,
            'modulacoes_ativas': [modulacao.to_dict() for modulacao in self.modulacoes_ativas]
        }
    
    @property
    def modulacoes_ativas(self) -> List["Modulacao"]:
        """Retorna as modulações ativas do servidor."""
        return Modulacao.query.filter(Modulacao.vinculo_id == self.id, or_(Modulacao.data_retirada.is_(None), Modulacao.data_retirada > datetime.now())).all()
    
    @property
    def esta_ativo(self) -> bool:
        """Retorna um boolean indicando se o vínculo está ativo."""
        return self.data_fim is None or self.data_fim > datetime.now().date()
    
    @staticmethod
    def vinculos_ativos():
        return Vinculo.query.filter(or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > datetime.now().date()))