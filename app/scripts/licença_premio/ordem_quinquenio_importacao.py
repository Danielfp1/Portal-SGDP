def status_interrompido(status) -> bool:
    """True só para o texto INTERROMPIDO, sem espaços nas pontas."""
    if not isinstance(status, str):
        return False
    return status.strip() == "INTERROMPIDO"


def montar_quinquenios_importados(vinculo_id, linhas_access):
    """
    Converte as linhas do Access para o formato gravado no Portal.

    A lista já vem ordenada pelo início. O número sobe em cada período,
    e repete quando o anterior ficou INTERROMPIDO — inclusive em várias
    interrupções seguidas e no período que as completa.
    """
    quinquenios = []
    ordem = 0
    status_anterior = None
    for linha in linhas_access:
        if not status_interrompido(status_anterior):
            ordem += 1
        status_anterior = linha["STATUS"]
        quinquenios.append({
            "vinculo_id": vinculo_id,
            "ordem_quinquenio": ordem,
            "inicio": linha["DATA_INICIO_QUINQUENIO"].date(),
            "fim": linha["DATA_FIM_QUINQUENIO"].date(),
            "status_q": linha["STATUS"],
            "justificativa": linha["OBS"],
            "usufruida": 0 if linha["GOZADO"] is False else 1,
        })
    return quinquenios
