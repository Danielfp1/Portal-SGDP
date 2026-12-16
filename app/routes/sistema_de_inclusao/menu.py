# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Inclusão"

ICONE = "bi-person-plus"

MENU_PAGINAS = [
    {
        "nome": "Inclusão (CRE)",
        "endpoint": 'sistema_de_inclusao.criar_inclusao_cre_page',
        "nivel_acesso": [1, 9, 10],
        "manter_query_args": True
    },
    {
        "nome": "Análise (GEMOS)",
        "endpoint": 'sistema_de_inclusao.analise_gemos_page',
        "nivel_acesso": [1, 9, 10],
        "manter_query_args": True
    },
    {
        "nome": "Inclusão (SUCOT)",
        "endpoint": 'sistema_de_inclusao.criar_inclusao_sucot_page',
        "nivel_acesso": [1, 9, 10],
        "manter_query_args": True
    },
    {
        "nome": "Rescisão (SUCOT)",
        "endpoint": 'sistema_de_inclusao.rescisao_page',
        "nivel_acesso": [1, 9, 10],
        "manter_query_args": True
    },
    {
        "nome": "Consultar Vagas (SGDP)",
        "endpoint": 'sistema_de_inclusao.consultar_vagas_page',
        "nivel_acesso": 9,
        "manter_query_args": True
    },
    {
        "nome": "Alterar Vagas (SGDP)",
        "endpoint": 'sistema_de_inclusao.alterar_vagas_page',
        "nivel_acesso": 9,
        "manter_query_args": True
    },
]
