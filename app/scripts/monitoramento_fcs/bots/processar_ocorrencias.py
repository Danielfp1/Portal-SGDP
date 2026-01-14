import logging

def processar_lote(ocorrencias):
    resultados = []

    logging.info(f"Iniciando processamento de lote com {len(ocorrencias)} ocorrências.")

    for item in ocorrencias:
        resultado = {
            "id": item["id"],   # id da OcorrenciaParaAtualizar
            "status": None
        }

        try:
            id_ocorrencia = item["id_ocorrencia"]

            # =========================
            # AQUI ENTRA O SELENIUM
            # =========================
            # detalhes = buscar_detalhes_ocorrencia(id_ocorrencia)
            # salvar_detalhes_localmente(detalhes)

            # Se chegou até aqui, deu certo
            resultado["status"] = "SUCESSO"

        except Exception as e:
            logging.exception(
                f"Erro ao processar ocorrência {item['id_ocorrencia']}"
            )
            resultado["status"] = "ERRO"
            resultado["erro"] = str(e)

        resultados.append(resultado)

    logging.info("Processamento do lote finalizado.")
    return resultados
