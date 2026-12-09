import os
import sys

# Adiciona o path para importar módulos locais
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

from app.config.config import create_context
from app.utils.sei_API_utils import requisicao_consultar_processo, requisicao_enviar_processo

# Imports dos modelos
from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP


def encaminhar_processos():
    """
    Função que faz o encaminhamento dos processos que estão com o status de lançamento no RHNET
    """

    processos = ProcessoLP.query.filter(ProcessoLP.status_id == 10, ProcessoLP.invalidado == 0).all()

    for processo in processos:
        consulta_processo = requisicao_consultar_processo("12479", processo.processo, SinRetornarUnidadesProcedimentoAberto="S")
        consulta_processo = consulta_processo.json()

        if consulta_processo["status"] == "error":
            print("Deu ruim")

        unidades_aberto = consulta_processo["data"]["UnidadesProcedimentoAberto"]

        achou = False
        for unidade in unidades_aberto:
            unidade_id = unidade["Unidade"]["IdUnidade"]
            if unidade_id == "11159":
                achou = True

        if not achou:
            enviar_processo = requisicao_enviar_processo("12479", processo.processo, ["11159"], SinManterAbertoUnidade="N")
            enviar_processo = enviar_processo.json()

            if consulta_processo["status"] == "error":
                print("Deu ruim aqui")


if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        encaminhar_processos()