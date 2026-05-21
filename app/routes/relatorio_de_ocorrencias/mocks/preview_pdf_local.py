"""Dados mockados para preview local do PDF de ocorrencias."""

from copy import deepcopy


mock_pdf_preview = {
    "cabecalho": {
        "nome_servidor": "Servidor Teste da Silva",
        "sexo": "Masculino",
        "cargo": "Professor - IV",
        "funcao": "SUPERINTENDENTE",
        "numero_vinculo": "123456",
        "data_inicio": "01/02/2010",
        "data_inicio_funcao": "01/03/2018",
        "tempo_na_funcao": "8 anos e 0 meses",
        "idade": "42 anos",
        "tempo_de_servico": "15 anos e 1 mês",
        "lotacao": "SUPERINTENDÊNCIA DE GESTÃO E DESENVOLVIMENTO DE PESSOAS",
        "cpf": "000.000.000-00",
        "gerado_em": "Gerado em: 24/03/2026 14:30:00",
    },
    "periodo": "01/01/2024 à 31/12/2024",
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
        "cargo_em_comissao": [
            {
                "identificador": "8001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Investidura em Cargo Público de Provimento em Comissão",
                "grupo_de_ocorrencia": "Cargo em Comissão",
                "data_da_transacao": "2024-03-15",
                "data_de_termino": "2024-06-15",
                "data_de_inicio": "2024-03-15",
                "data_de_invalidacao": None,
                "dados_da_invalidacao": "",
            }
        ],
        "cessao": [
            {
                "identificador": "9001",
                "rubrica": "0",
                "tipo_de_ocorrencia": "Cessão",
                "grupo_de_ocorrencia": "Cessão e Disposição",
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


mock_pdf_preview_P = deepcopy(mock_pdf_preview)

mock_pdf_preview_M = deepcopy(mock_pdf_preview)
mock_pdf_preview_M["ocorrencias_por_grupo"] = _expandir_ocorrencias(
    mock_pdf_preview["ocorrencias_por_grupo"], multiplicador=5
)

mock_pdf_preview_G = deepcopy(mock_pdf_preview)
mock_pdf_preview_G["ocorrencias_por_grupo"] = _expandir_ocorrencias(
    mock_pdf_preview["ocorrencias_por_grupo"], multiplicador=12
)

mock_pdf = {
    "p": mock_pdf_preview_P,
    "m": mock_pdf_preview_M,
    "g": mock_pdf_preview_G,
}

# Mantem compatibilidade com a rota atual.
mock_pdf_preview = mock_pdf_preview_M
