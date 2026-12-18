# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Progressão Horizontal"

ICONE = "bi-graph-up-arrow"

MENU_PAGINAS = [
    {
        "nome": "Criar Planilha Inicial",
        "endpoint": "sistema_de_progressao_horizontal.menu_planilha_inicial",
        "nivel_acesso": 1,
        "manter_query_args": True
    },
    {
        "nome": "Bots Para Calculos",
        "endpoint": "sistema_de_progressao_horizontal.menu_bots_calculo",
        "nivel_acesso": 1,
        "manter_query_args": True
    },
    {
        "nome": "Criar Portaria",
        "endpoint": "sistema_de_progressao_horizontal.menu_portaria",
        "nivel_acesso": 1,
        "manter_query_args": True
    },
    {
        "nome": "Enviar Portaria SEI",
        "endpoint": "sistema_de_progressao_horizontal.menu_envio_portaria",
        "nivel_acesso": 1,
        "manter_query_args": True
    },
    {
        "nome": "Criar Planilha SEAD",
        "endpoint": "sistema_de_progressao_horizontal.menu_planilha_sead",
        "nivel_acesso": 1,
        "manter_query_args": True
    },
    {
        "nome": "Previsão Progressão SEAD",
        "endpoint": "sistema_de_progressao_horizontal.menu_previsao_progressao",
        "nivel_acesso": 1,
        "manter_query_args": True
    }
]
