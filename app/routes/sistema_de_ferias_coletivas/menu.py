# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Férias Coletivas"

ICONE = "bi-calendar-week"

MENU_PAGINAS = [
    {
        "nome": "Validar Férias",
        "endpoint": "sistema_de_ferias_coletivas.selecionar_escola_page",
        "nivel_acesso": [1, 10],
    },
    {
        "nome": "Análise Decisão Regional",
        "endpoint": "sistema_de_ferias_coletivas.selecionar_regional_page",
        "nivel_acesso": [5, 10],
    },
    {
        "nome": "Consultar Férias",
        "endpoint": "sistema_de_ferias_coletivas.selecionar_criterio_page",
        "nivel_acesso": [5, 10],
    },
    {
        "nome": "Relatórios",
        "endpoint": "sistema_de_ferias_coletivas.relatorios_page",
        "nivel_acesso": [5, 10, 9],
    }
]