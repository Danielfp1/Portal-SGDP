ICONE = "bi-gift"

# Os cards da home deste sistema usam o id do nível de acesso (11 = desenvolvedor, 6 = GEVAN, 7 = GEFOP)
MENU_PAGINAS = [
    {
        "nome": "Atribuir Processo",
        "endpoint": "sistema_de_licenca_premio.atribuir_processo",
        "nivel_acesso_id": [11],
    },
    {
        "nome": "Ficha de análise",
        "endpoint": "sistema_de_licenca_premio.ficha_de_analise_page",
        "nivel_acesso_id": [11],
    },
    {
        "nome": "Modulação GEMOS",
        "endpoint": "sistema_de_licenca_premio.modulacao_gemos_page",
        "nivel_acesso_id": [11],
    },
    {
        "nome": "Processos Atribuídos a Mim",
        "endpoint": "sistema_de_licenca_premio.processos_atribuidos_a_mim",
        "nivel_acesso_id": [11],
    },
    {
        "nome": "Cálculo",
        "endpoint": "sistema_de_licenca_premio.calculo",
        "nivel_acesso_id": [11],
    },
    {
        "nome": "Cadastrar Ocorrência GEVAN",
        "endpoint": "sistema_de_licenca_premio.cadastrar_ocorrencia_gevan",
        "nivel_acesso_id": [6, 11],
    },
    {
        "nome": "Cadastrar Ocorrência GEFOP",
        "endpoint": "sistema_de_licenca_premio.cadastrar_ocorrencia_gefop",
        "nivel_acesso_id": [7, 11],
    }
]
