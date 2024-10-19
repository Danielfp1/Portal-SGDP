WEBSCRAPING_INFO = [
    {"nome": "Unidades", "descricao": "Extrai as unidades visíveis no RHNet.", "id": "buscar_unidades", "action": "buscar_unidades()"},
    {"nome": "Analítico", "descricao": "Baixa analítico de modulação no Goiás 360.", "id": "buscar_analitico", "action": "buscar_analitico()"},
    {"nome": "Rubricas", "descricao": "Extrai as rubricas visíveis no RHNet.", "id": "buscar_rubricas", "action": "buscar_rubricas()"},
    {"nome": "Cargos", "descricao": "Extrai os cargos visíveis no RHNet.", "id": "buscar_cargos", "action": "buscar_cargos()"},
    {"nome": "Funções", "descricao": "Extrai as funções registradas na modulação.", "id": "buscar_funcoes", "action": "buscar_funcoes()"},
    {"nome": "Arquivo geral", "descricao": "Baixa o arquivo completo do mês atual no RHNet.", "id": "buscar_folha", "action": "buscar_folha()"},
    {"nome": "Escola estrutura", "descricao": "Baixa Escola Estrutura.xlsx no Goiás 360.", "id": "buscar_escola_estrutura", "action": "buscar_escola_estrutura()"},
]

PREPROCESSING_INFO = [
    {"nome": "Analítico", "descricao": "Extrai sub-relatórios do analítico e Escola Estrutura.", "id": "preprocessar_analitico", "action": "preprocessar_analitico()"},
    {"nome": "Arquivo completo", "descricao": "Extrai sub-relatórios do arquivo completo.", "id": "preprocessar_folha", "action": "preprocessar_folha()"},
]

ATUALIZACOES_DIARIAS = [
    {"nome": "Funções", "descricao": "Atualiza a tabela SGDP_FUNCOES.", "tabela": "SGDP_FUNCOES", "action": "atualizar_funcoes()"},
    {"nome": "Cargos", "descricao": "Atualiza as tabelas SGDP_CARGOS_GRUPOS e SGDP_CARGOS.", "tabela": "SGDP_CARGOS", "action": "atualizar_cargos()"},
    {"nome": "Rubricas", "descricao": "Atualiza a tabela SGDP_RUBRICAS e SGDP_RUBRICAS_GRUPOS.", "tabela": "SGDP_RUBRICAS", "action": "atualizar_rubricas()"},
    {"nome": "Coordenações Regionais", "descricao": "Atualiza a tabela SGDP_COORDENACOES_REGIONAIS.", "tabela": "SGDP_COORDENACOES_REGIONAIS", "action": "atualizar_coordenacoes_regionais()"},
    {"nome": "Municípios", "descricao": "Atualiza a tabela SGDP_MUNICIPIOS.", "tabela": "SGDP_MUNICIPIOS", "action": "atualizar_municipios()"},
    {"nome": "Unidades", "descricao": "Atualiza a tabela SGDP_UNIDADES e SGDP_UNIDADES_HISTORICO.", "tabela": "SGDP_UNIDADES", "action": "atualizar_unidades()"},
    {"nome": "Servidores", "descricao": "Atualiza a tabela SGDP_SERVIDORES, SGDP_CONTATOS e SGDP_ENDERECOS.", "tabela": "SGDP_SERVIDORES", "action": "atualizar_servidores()"},
    {"nome": "Vínculos", "descricao": "Atualiza a tabela SGDP_VINCULOS.", "tabela": "SGDP_VINCULOS", "action": "atualizar_vinculos()"},
    {"nome": "Modulações", "descricao": "Atualiza a tabela SGDP_MODULACOES.", "tabela": "SGDP_MODULACOES", "action": "atualizar_modulacoes()"},
]

ATUALIZACOES_FECHAMENTO = [
    {"nome": "Modulações Fechamento", "descricao": "Atualiza a tabela SGDP_MODULACOES_FECHAMENTO.", "tabela": "SGDP_MODULACOES_FECHAMENTO", "action": "atualizar_modulacoes_fechamento()"},
    {"nome": "Rubricas Fechamento", "descricao": "Atualiza a tabela SGDP_RUBRICAS_VINCULOS_FECHAMENTO.", "tabela": "SGDP_RUBRICAS_VINCULOS_FECHAMENTO", "action": "atualizar_rubricas_fechamento()"},
]