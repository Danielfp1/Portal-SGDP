# Nome do sistema no banco: a sidebar acha este menu por ele, sem precisar da rota inicial "/"
SISTEMA = "Sistema de Documentos SEI"

ICONE = "bi-file-earmark-text"

# Rota da API que devolve os cartões liberados para o usuário: cada página só aparece com o seu "cartao" liberado
ROTA_CARTOES = "/api/sistema_de_documentos_sei/verificar_acesso_cartoes"

MENU_PAGINAS = [
    {
        "nome": "SGDP",
        "endpoint": "sistema_de_documentos_sei.sgdp_page",
        "cartao": "sgdp",
    },
    {
        "nome": "GEAADS",
        "endpoint": "sistema_de_documentos_sei.geaads_page",
        "cartao": "geaads",
    }
]
