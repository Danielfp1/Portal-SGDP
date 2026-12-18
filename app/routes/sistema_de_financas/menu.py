# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Finanças"

ICONE = "bi-cash-coin"

MENU_PAGINAS = [
    {
        "nome": "Gerar Dare Ressarcimento",
        "endpoint": 'sistema_de_financas.gerar_dare_ressarcimento_page',
        "nivel_acesso": [1, 10],
    },

    {
        "nome": "Migrar Saldo",
        "endpoint": 'sistema_de_financas.migrar_saldo_page',
        "nivel_acesso": [1, 10],
    },

    {
        "nome": "Gerar Dare",
        "endpoint": 'sistema_de_financas.gerar_dare_page',
        "nivel_acesso": [1, 10],
    },

    {
        "nome": "Liquidar Folha",
        "endpoint": 'sistema_de_financas.liquidar_folha_page',
        "nivel_acesso": [1, 10],
    },

    {
        "nome": "Liquidar",
        "endpoint": 'sistema_de_financas.liquidar_page',
        "nivel_acesso": [1, 10],
    },

    {
        "nome": "Gerar Rascunho OP Folha",
        "endpoint": 'sistema_de_financas.gerar_rascunho_folha_page',
        "nivel_acesso": [1, 10],
    },

    {
        "nome": "Verificar CMDFs",
        "endpoint": 'sistema_de_financas.verificar_cmdf_page',
        "nivel_acesso": [1, 10],
    },
]
