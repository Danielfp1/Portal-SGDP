# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Gestão de Riscos"

ICONE = "bi-shield-exclamation"

MENU_PAGINAS = [
    {
        "nome": "Alocar setores",
        "endpoint": 'sistema_de_gestao_de_riscos.alocar_setores_page',
    },
    {
        "nome": "Limpar setores",
        "endpoint": 'sistema_de_gestao_de_riscos.limpar_setores_page',
    },
]