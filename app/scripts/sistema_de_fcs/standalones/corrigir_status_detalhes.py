import os
import sys
from datetime import datetime

# ajusta path do projeto
sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

# imports da app
from app.config.db import db
from app.config.config import create_context
from app.models.sistema_de_fcs.OcorrenciasParaAtualizar import OcorrenciaParaAtualizar
from app.models.sistema_de_fcs.Detalhes import Detalhes


def corrigir_status_detalhes():
    app = create_context()

    with app.app_context():
        agora = datetime.now()
        corrigidas = 0

        ocorrencias_fila = (
            OcorrenciaParaAtualizar.query
            .filter(
                OcorrenciaParaAtualizar.status == "SUCESSO",
                OcorrenciaParaAtualizar.status_detalhes.in_(
                    ["PENDENTE", "PROCESSANDO", "ERRO"]
                )
            )
            .all()
        )

        print(
            f"Encontradas {len(ocorrencias_fila)} ocorrências para conferência de detalhes."
        )

        for fila in ocorrencias_fila:
            try:
                detalhe = (
                    Detalhes.query
                    .filter_by(ocorrencia_id=fila.id_ocorrencia)
                    .first()
                )

                if detalhe:
                    fila.status_detalhes = "SUCESSO"
                    fila.atualizado_em = agora
                    corrigidas += 1

            except Exception as e:
                print(
                    f"Erro ao verificar detalhes "
                    f"(id_fila={fila.id}, id_ocorrencia={fila.id_ocorrencia}): {e}"
                )

        db.session.commit()

        print(
            f"Correção finalizada. {corrigidas} ocorrências marcadas com status_detalhes=SUCESSO."
        )


if __name__ == "__main__":
    corrigir_status_detalhes()
