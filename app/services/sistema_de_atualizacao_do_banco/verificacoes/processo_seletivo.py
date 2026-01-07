# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging

# Imports de terceiros

# Imports locais
from app.config.db import db
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
from app.models.sistema_processo_seletivo_simplificado.ConvocacaoStatus import ConvocacaoStatus
from app.utils.db_utils import set_ultima_atualizacao

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def _obter_dados_banco():
    """Obtém os registros filtrados pelas convocações aprovadas na entrevista e que não possuem vínculo relacionado ainda."""

    status_id = ConvocacaoStatus.query.filter(ConvocacaoStatus.status == "Aprovado na entrevista").first().id
    return Convocacao.query\
        .filter(Convocacao.status_id == status_id,
                Convocacao.vinculo_id.is_(None)).all()


def _verificar_dados(dados: list):
    """Busca o vínculo relacionado à convocação por meio da inscrição e das datas de convocação e início."""

    for convocacao in dados:
        vinculo = Vinculo.query\
            .join(Servidor, Servidor.id == Vinculo.servidor_id)\
            .filter(Servidor.cpf == convocacao.inscricao.cpf,
                    Vinculo.situacao_vinculo == "Contratado Temporário",
                    Vinculo.data_inicio >= convocacao.data_convocacao)\
            .first()
        convocacao.vinculo_id = vinculo.id if vinculo else None

    db.session.commit()


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def verificar_processo_seletivo():
    """
    Função para verificar a inclusão de um vínculo relacionado a uma convocação do processo seletivo.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Carregando dados.")
    dados = _obter_dados_banco()

    logging.info("Corrigindo as inconsistências.")
    _verificar_dados(dados)
    set_ultima_atualizacao("SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES")

    logging.info("Verificação concluída.")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
    