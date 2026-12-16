# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Frequência"

ICONE = "bi-clock-history"

MENU_PAGINAS = [
    {
        "nome": "Consultar servidor",
        "endpoint": 'sistema_de_frequencia.consultar_servidor_page',
        "nivel_acesso": 5,
        "manter_query_args": True
    },
    #{
#   "nome": "Verificar afastamentos",
#   "endpoint": '',
#   "mostrar": False,
#   "nivel_acesso": [5],
#   "manter_query_args": True
#    },
    {
        "nome": "Verificar ajustes",
        "endpoint":'sistema_de_frequencia.ajustes_sfr_page',
        "nivel_acesso": 5,
        "manter_query_args": True
    },
    {
        "nome": "Solicitar ajustes",
        "endpoint": 'sistema_de_frequencia.solicitar_ajustes_sfr_page',
        "nivel_acesso": 1,
        "manter_query_args": True
    }
]
