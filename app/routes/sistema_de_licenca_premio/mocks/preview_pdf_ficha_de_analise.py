"""Dados mockados para preview local do PDF da ficha de análise."""

from copy import deepcopy

# Estrutura espelhada no template ficha_de_analise.html
_mock_ficha_base = {
    "data_referencia": "22/09/2025",
    "nome": "HUDSON AMARAU DE OLIVEIRA",
    "numero_processo": "",
    "vinculo": "244537",
    "data_nascimento": "24/10/1973",
    "idade": "52 anos",
    "cpf": "769.942.011-04",
    "contrata": "",
    "rescinde": "",
    "nomeia": "20/02/2004",
    "exonera": "",
    "enquadra": "",
    "cargo_atual": "Professor - IV",
    "opcao": "",
    "cancela_opcao": "",
    "averbacao": "0 anos 4 meses 12 dias",
    "afastamento_soma": "0 anos 0 meses 0 dias",
    "tempo_total": "21 anos 11 meses 21 dias",
    "lotacao": "SUPERINTENDÊNCIA DE GESTÃO E DESENVOLVIMENTO DE PESSOAS",
    "cre": "CENTRALIZADA",
    "habilitacao": "Matemática",
    "afastamentos": [
        {"tipo_de_ocorrencia": "284 - Licença para Tratamento de Saúde", "data_de_inicio": "13/08/2005", "data_de_termino": "27/08/2005"},
        {"tipo_de_ocorrencia": "284 - Licença para Tratamento de Saúde", "data_de_inicio": "10/02/2010", "data_de_termino": "26/03/2010"},
        {"tipo_de_ocorrencia": "284 - Licença para Tratamento de Saúde", "data_de_inicio": "05/08/2010", "data_de_termino": "19/08/2010"},
        {"tipo_de_ocorrencia": "284 - Licença para Tratamento de Saúde", "data_de_inicio": "14/12/2012", "data_de_termino": "12/01/2013"},
        {"tipo_de_ocorrencia": "284 - Licença para Tratamento de Saúde", "data_de_inicio": "07/01/2014", "data_de_termino": "21/01/2014"},
        {"tipo_de_ocorrencia": "284 - Licença para Tratamento de Saúde", "data_de_inicio": "27/09/2018", "data_de_termino": "15/11/2018"},
        {"tipo_de_ocorrencia": "284 - Licença para Tratamento de Saúde", "data_de_inicio": "27/09/2018", "data_de_termino": "29/10/2018"},
    ],
    "analista_nome": "GILMAR MOREIRA DE SOUZA",
    "analista_cargo": "Analista",
    "quinquenios_usufruidos": "0",
    "quinquenios_nao_usufruidos": "0",
    "afastamento_gera_contrato": False,
    "gevan": "",
    "secretaria": "",
    "motivacao": "",
    "processo_aposentadoria": "",
    "quinquenios": [
        {
            "inicio": "20/02/2004",
            "fim": "06/03/2009",
            "status": "SUSPENSO - ADQUIRIDO",
            "usufruida": "1º",
        },
        {
            "inicio": "07/03/2009",
            "fim": "21/01/2014",
            "status": "INTERROMPIDO",
            "usufruida": "2º",
        },
        {
            "inicio": "22/01/2014",
            "fim": "29/10/2018",
            "status": "INTERROMPIDO",
            "usufruida": "3º",
        },
    ],
}


mock_preview_P = deepcopy(_mock_ficha_base)
mock_preview_M = deepcopy(_mock_ficha_base)
mock_preview_M["afastamentos"] = mock_preview_M["afastamentos"] * 3
mock_preview_G = deepcopy(_mock_ficha_base)
mock_preview_G["afastamentos"] = mock_preview_G["afastamentos"] * 8

mock = {
    "p": mock_preview_P,
    "m": mock_preview_M,
    "g": mock_preview_G,
}
