# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Ressarcimentos"

ICONE = "bi-arrow-left-right"

# Os níveis seguem o nivel_acesso_requerido de cada rota (o mesmo que o menu próprio do sistema mostrava)
MENU_PAGINAS = [
    
    {
        "nome": "Servidores a Disposição",
        "endpoint": 'sistema_de_ressarcimentos.servidores_disposicao_page',
        "nivel_acesso": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "manter_query_args": True
    },
    {
        "nome": "Cadastrar Cessão",
        "endpoint": 'sistema_de_ressarcimentos.cadastrar_cessao_page',
        "nivel_acesso": [2, 3, 4, 5, 6, 7, 8, 9, 10],
        "manter_query_args": True
    },
    {
        "nome": "Consultar Cessão",
        "endpoint": 'sistema_de_ressarcimentos.consultar_cessoes_page',
        "nivel_acesso": 1,
        "manter_query_args": True
    },
    {
        "nome": "Calcular Ressarcimento",
        "endpoint": 'sistema_de_ressarcimentos.calcular_ressarcimentos_page',
        "nivel_acesso": [1, 3, 4, 5, 6, 7, 8, 9, 10],
        "manter_query_args": True
    },
    {
        "nome": "Servidores Ressarcidos",
        "endpoint": 'sistema_de_ressarcimentos.servidores_ressarcidos_page',
        "nivel_acesso": 1,
        "manter_query_args": True
    },
    {
        "nome": "Relatórios",
        "endpoint": 'sistema_de_ressarcimentos.menu_relatorio',
        "nivel_acesso": 1,
        "manter_query_args": True
    },
]
