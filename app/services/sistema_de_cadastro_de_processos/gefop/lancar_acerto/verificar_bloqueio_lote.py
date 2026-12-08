import logging

from app.services.sistema_de_cadastro_de_processos.gefop.lancar_acerto.verificar_bloqueio import (
    _normalizar_cpf_digitos,
    baixar_planilha_situacao_pagamento_rhnet,
)


def bot_verificar_bloqueio_rhnet_lote(processos, mes, ano) -> dict:
    """
    Executa a verificação de bloqueio em lote:
    1. Emite uma única vez o relatório RelPlanilhaPagamento.xls no RHNet para (mes, ano) na pasta Downloads do usuário.
    2. Compara o CPF de cada processo da lista com os CPFs bloqueados na planilha.
    3. Retorna os resultados detalhados por processo e a lista de bloqueados para atualizar na API.
    """
    try:
        resultado_planilha = baixar_planilha_situacao_pagamento_rhnet(mes=mes, ano=ano)
        if not resultado_planilha.get("success"):
            return resultado_planilha

        bloqueados_por_cpf = resultado_planilha.get("bloqueados_por_cpf") or {}
        resultados = []

        for proc in processos:
            cpf_raw = proc.get("cpf") or proc.get("servidor_cpf") or ""
            cpf_digits = _normalizar_cpf_digitos(cpf_raw)
            dados_bloqueio = bloqueados_por_cpf.get(cpf_digits)
            esta_bloqueado = dados_bloqueio is not None

            resultados.append({
                "processo": proc.get("processo"),
                "superintendente_id": proc.get("superintendente_id"),
                "vinculo": proc.get("vinculo"),
                "vinculo_id": proc.get("vinculo_id") or proc.get("vinculo"),
                "cpf": cpf_raw,
                "bloqueado": esta_bloqueado,
                "situacao_pagamento": "Bloqueado" if esta_bloqueado else None,
                "dados_bloqueio": dados_bloqueio,
                "success": True,
            })

        return {
            "success": True,
            "resultados": resultados,
            "caminho_planilha": resultado_planilha.get("caminho_planilha"),
            "total_bloqueados_orgao": len(bloqueados_por_cpf),
        }

    except Exception as e:
        logging.error(f"Erro crítico no lote de verificação de bloqueio RHNet: {e}")
        return {"success": False, "message": str(e)}