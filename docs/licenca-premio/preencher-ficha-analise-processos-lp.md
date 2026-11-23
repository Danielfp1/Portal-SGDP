# Preencher a ficha de análise no JSON

**Data:** 19/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/preencher_ficha_analise_processos_lp.py`

## O que faz

Percorre todo `ProcessoLP` vigente com `status_id = 8` e grava só `eventos_json.evento_ficha_analise`.

A chave entra só quando está vazia (ausente, `null`, texto em branco ou `eventos_json` nulo).

A escolha é a mesma do import do Access (`importar_requisicoes_access_processos_ranking.py`):

- Unidade **12479**. `listar_documentos` e `consultar_documento` com andamento de geração.
- Anexo cuja sigla contém `SUPLIC`. Se `Tipo` vier, precisa ser **R**. A consulta não devolve `Tipo`; nesse caso entra a série cujo nome contém `Anexo`.
- Um anexo já vale. Vários: o único cujo nome contém `Análise` (sem diferenciar maiúsculas nem acento). Nome da árvore; se vazio, nome da série.
- Zero, empate ou erro no SEI: a chave continua vazia e o lote segue.
- Várias linhas do mesmo número consultam o SEI uma vez e recebem a mesma ficha.

Não altera requerimento, status, meses, quinquênios, ranking nem as outras chaves do JSON. JSON nulo vira o JSON padrão da LP, com a ficha preenchida e as outras chaves nulas.

Histórico: `acao = preencher_ficha_sei`, `usuario_id` nulo, só com a chave da ficha em `dado_anterior` / `dado_novo`.

## Transação

1. Lê a fila status 8 e dá `rollback`.
2. Consulta o SEI sem transação aberta. Cada linha é relida, gravada e concluída sozinha.

Conclusão da linha: `commit`, ou `flush` + `rollback` se `SIMULACAO`. Na gravação, a linha que deixou de estar vigente no status 8 é pulada. Chave de ficha preenchida entre a leitura e a gravação não é substituída.

## Contadores do resumo

Gravada, já preenchida, pulada, sem anexo, empate, erro SEI.

## Como rodar

Na raiz do Portal. `SIMULACAO` fica no topo do script (`False` grava no SQL Server):

```text
python app/scripts/licença_premio/preencher_ficha_analise_processos_lp.py
```

Autenticação: a mesma do import (`USUARIO_PORTAL_SGDP_DESENVOLVEDOR` / `SENHA_PORTAL_SGDP_DESENVOLVEDOR`). API local não serve para o SOAP do SEI; o módulo do import aponta para `https://sgdp.educacao.go.gov.br` quando `API_BASE_URL` é localhost.
