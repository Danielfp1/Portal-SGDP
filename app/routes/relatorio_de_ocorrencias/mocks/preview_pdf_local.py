"""Dados mockados para preview local do PDF de ocorrencias."""

from copy import deepcopy


PREVIEW_PDF_LOCAL_DATA_BASE = {
    "cabecalho": {
        "nome_servidor": "Servidor Teste da Silva",
        "sexo": "Masculino",
        "cargo": "Professor",
        "numero_vinculo": "123456",
        "data_inicio": "01/02/2010",
        "idade": "42 anos",
        "tempo_de_servico": "15 anos e 1 mês",
        "cpf": "000.000.000-00",
        "gerado_em": "Gerado em: 24/03/2026 14:30:00",
    },
    "periodo": "01/01/2024 a 31/12/2024",
    "ocorrencias_por_grupo": {
        "com_remuneracao": [
            {
                "identificador": "1001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Licença-Prêmio",
                "grupo_de_ocorrencia": "Afastamento",
                "data_da_transacao": "2024-02-01",
                "data_de_termino": "2024-03-01",
                "data_de_inicio": "2024-02-01",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            },
            {
                "identificador": "1001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Licença-Prêmio",
                "grupo_de_ocorrencia": "Afastamento",
                "data_da_transacao": "2024-02-01",
                "data_de_termino": "2024-03-01",
                "data_de_inicio": "2024-02-01",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            },
            {
                "identificador": "1001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Licença-Prêmio",
                "grupo_de_ocorrencia": "Afastamento",
                "data_da_transacao": "2024-02-01",
                "data_de_termino": "2024-03-01",
                "data_de_inicio": "2024-02-01",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            },
            {
                "identificador": "1001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Licença-Prêmio",
                "grupo_de_ocorrencia": "Afastamento",
                "data_da_transacao": "2024-02-01",
                "data_de_termino": "2024-03-01",
                "data_de_inicio": "2024-02-01",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            },
            {
                "identificador": "1001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Licença-Prêmio",
                "grupo_de_ocorrencia": "Afastamento",
                "data_da_transacao": "2024-02-01",
                "data_de_termino": "2024-03-01",
                "data_de_inicio": "2024-02-01",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            },
            {
                "identificador": "1001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Licença-Prêmio",
                "grupo_de_ocorrencia": "Afastamento",
                "data_da_transacao": "2024-02-01",
                "data_de_termino": "2024-03-01",
                "data_de_inicio": "2024-02-01",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            },
            {
                "identificador": "1001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Licença-Prêmio",
                "grupo_de_ocorrencia": "Afastamento",
                "data_da_transacao": "2024-02-01",
                "data_de_termino": "2024-03-01",
                "data_de_inicio": "2024-02-01",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            }
        ],

        "sem_remuneracao": [
            {
                "identificador": "3001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Licença para Tratar de Interesses Particulares",
                "grupo_de_ocorrencia": "Afastamento",
                "data_da_transacao": "2024-02-01",
                "data_de_termino": "2024-03-01",
                "data_de_inicio": "2024-02-01",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            },
            {
                "identificador": "3001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Licença para Tratar de Interesses Particulares",
                "grupo_de_ocorrencia": "Afastamento",
                "data_da_transacao": "2024-02-01",
                "data_de_termino": "2024-03-01",
                "data_de_inicio": "2024-02-01",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            }
        ],
        "outro": [
            {
                "identificador": "9001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Outro Afastamento",
                "grupo_de_ocorrencia": "Outros",
                "data_da_transacao": "2024-04-10",
                "data_de_termino": "2024-04-25",
                "data_de_inicio": "2024-04-10",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            }
        ],
    },
}


def _expandir_ocorrencias(ocorrencias_por_grupo, multiplicador):
    """Replica ocorrencias para simular tabelas maiores no preview."""
    dados = {}
    for grupo, itens in ocorrencias_por_grupo.items():
        dados[grupo] = itens * multiplicador
    return dados


PREVIEW_PDF_LOCAL_DATA_P = deepcopy(PREVIEW_PDF_LOCAL_DATA_BASE)

PREVIEW_PDF_LOCAL_DATA_M = deepcopy(PREVIEW_PDF_LOCAL_DATA_BASE)
PREVIEW_PDF_LOCAL_DATA_M["ocorrencias_por_grupo"] = _expandir_ocorrencias(
    PREVIEW_PDF_LOCAL_DATA_BASE["ocorrencias_por_grupo"], multiplicador=5
)

PREVIEW_PDF_LOCAL_DATA_G = deepcopy(PREVIEW_PDF_LOCAL_DATA_BASE)
PREVIEW_PDF_LOCAL_DATA_G["ocorrencias_por_grupo"] = _expandir_ocorrencias(
    PREVIEW_PDF_LOCAL_DATA_BASE["ocorrencias_por_grupo"], multiplicador=12
)

PREVIEW_PDF_LOCAL_DATA_BY_SIZE = {
    "p": PREVIEW_PDF_LOCAL_DATA_P,
    "m": PREVIEW_PDF_LOCAL_DATA_M,
    "g": PREVIEW_PDF_LOCAL_DATA_G,
}

# Mantem compatibilidade com a rota atual.
PREVIEW_PDF_LOCAL_DATA = PREVIEW_PDF_LOCAL_DATA_M
