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


def corrigir_ocorrencias_agendadas():
    app = create_context()

    with app.app_context():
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

        print(f"Encontradas {len(ocorrencias_fila)} ocorrências para verificação.")

        for fila in ocorrencias_fila:
            try:
                ocorrencia = Ocorrencia.query.get(fila.id_ocorrencia)

                if not ocorrencia:
                    continue

                # critério de verdade
                if ocorrencia.detalhes and ocorrencia.detalhes.strip():
                    fila.status = "SUCESSO"
                    fila.atualizado_em = agora

                    # se existir coluna detalhes na fila, copia
                    if hasattr(fila, "detalhes"):
                        fila.detalhes = ocorrencia.detalhes

                    corrigidas += 1

            except Exception as e:
                print(
                    f"Erro ao verificar id_fila={fila.id} "
                    f"(id_ocorrencia={fila.id_ocorrencia}): {e}"
                )

        db.session.commit()

        print(f"Correção finalizada. {corrigidas} ocorrências marcadas como SUCESSO.")


if __name__ == "__main__":
    corrigir_ocorrencias_agendadas()
