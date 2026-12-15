# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Férias"

ICONE = "bi-calendar"

MENU_PAGINAS = [
    {
        "nome": "Processos SEI",
        "endpoint": "sistema_de_ferias.processos_sei_page",
        "nivel_acesso": [1, 10],
    },
    {
        "nome": "Consultar Férias SEI",
        "endpoint": "sistema_de_ferias.consultar_ferias_sei_page",
        "nivel_acesso": [1, 10],
    },
    {
        "nome": "Automações",
        "endpoint": "sistema_de_ferias.automacoes_page",
        "nivel_acesso": [1, 10],
    }
]
