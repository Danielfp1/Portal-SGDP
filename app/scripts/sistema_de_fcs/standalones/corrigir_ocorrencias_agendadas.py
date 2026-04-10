import os
import sys
from datetime import datetime

# ajusta path do projeto
sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

# imports da app
from app.config.db import db
from app.config.config import create_context
from app.models.base.Ocorrencia import Ocorrencia
from app.models.sistema_de_fcs.OcorrenciasParaAtualizar import OcorrenciaParaAtualizar 


def corrigir_sucessos_por_detalhes(app):
    agora = datetime.now()
    corrigidas = 0

    ocorrencias_fila = (
        OcorrenciaParaAtualizar.query
        .filter(
            OcorrenciaParaAtualizar.status.in_(
                ["PENDENTE", "PROCESSANDO", "ERRO"]
            )
        )
        .all()
    )

    for fila in ocorrencias_fila:
        ocorrencia = Ocorrencia.query.get(fila.id_ocorrencia)
        if not ocorrencia:
            continue

        if ocorrencia.detalhes and ocorrencia.detalhes.strip():
            fila.status = "SUCESSO"
            fila.atualizado_em = agora

            if hasattr(fila, "detalhes"):
                fila.detalhes = ocorrencia.detalhes

            corrigidas += 1

    return corrigidas


def reverter_sucessos_sem_detalhes(app):
    agora = datetime.now()
    revertidas = 0

    ocorrencias_fila = (
        OcorrenciaParaAtualizar.query
        .filter(OcorrenciaParaAtualizar.status == "SUCESSO")
        .all()
    )

    for fila in ocorrencias_fila:
        
        try:
            ocorrencia = Ocorrencia.query.get(fila.id_ocorrencia)
            if not ocorrencia:
                continue
            
            detalhes = None
            
            if ocorrencia.detalhes:
                detalhes = ocorrencia.detalhes.strip() 
            
            if not detalhes:
                fila.status = "PENDENTE"
                fila.atualizado_em = agora
                revertidas += 1
        except Exception as e:
            print(f"Erro ao processar ocorrência ID {fila.id_ocorrencia}: {e}")
            continue

    return revertidas


# orquestrador pq nois eh organizado né papiii
def corrigir_ocorrencias_agendadas():
    app = create_context()

    with app.app_context():
        total_sucesso = corrigir_sucessos_por_detalhes(app)
        total_revertidas = reverter_sucessos_sem_detalhes(app)

        db.session.commit()

        print(f"{total_sucesso} ocorrências marcadas como SUCESSO.")
        print(f"{total_revertidas} ocorrências revertidas para PENDENTE.")


if __name__ == "__main__":
    corrigir_ocorrencias_agendadas()
