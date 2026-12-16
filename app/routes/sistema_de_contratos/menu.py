# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Contratos"

ICONE = "bi-briefcase"

MENU_PAGINAS = [
    {
        "nome": "Controle Vagas",
        "endpoint": "sistema_de_contratos.controle_vagas_page",
        "nivel_acesso": [5, 9, 10],
        "manter_query_args": True
    }
]
