# Preencher ficha e sincronizar meses e quinquênios do Access

**Data:** 11/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/preencher_ficha_analise_processos_lp.py`

## O que faz

Percorre todo `ProcessoLP` vigente com `status_id = 8`. São três efeitos no mesmo script e no mesmo `SIMULACAO`.

### Ficha

Grava `evento_ficha_analise` só quando a chave está vazia (ausente, `null`, texto em branco ou `eventos_json` nulo).

A escolha é a mesma do import do Access (`importar_requisicoes_access_processos_ranking.py`):

- Unidade **12479**. `listar_documentos` e `consultar_documento` com andamento de geração.
- Anexo cuja sigla contém `SUPLIC`. Se `Tipo` vier, precisa ser **R**. A consulta não devolve `Tipo`; nesse caso entra a série cujo nome contém `Anexo`.
- Um anexo já vale. Vários: o único cujo nome contém `Análise` (sem diferenciar maiúsculas nem acento). Nome da árvore; se vazio, nome da série.
- Zero, empate ou erro no SEI: a chave continua vazia e o lote segue.
- Várias linhas do mesmo número consultam o SEI uma vez e recebem a mesma ficha.

Não altera requerimento, status nem as outras chaves do JSON. JSON nulo vira o JSON padrão da LP, com a ficha preenchida e as outras chaves nulas.

Histórico da ficha: `acao = preencher_ficha_sei`, `usuario_id` nulo, só com a chave da ficha em `dado_anterior` / `dado_novo`.

### Meses

`qtd_meses_concedido = qtd_licencas * 3` da única linha de `REQUISICOES` com aquele número de processo.

- Nenhuma linha, mais de uma, ou `qtd_licencas` que não vira número: o SQL fica como está.
- Se o valor muda, `SGDP_SISTEMA_LP_RANKING.meses_usufruidos` soma `novo − anterior` (`anterior` nulo conta como 0). O delta é o deste processo, mesmo quando outro processo do mesmo vínculo também muda. Sem linha de ranking, o processo ainda atualiza os meses e o ranking entra como pulado. Sem `vinculo_id`, o ranking não é consultado.
- Sem mudança de meses, ranking e histórico não mexem.
- Histórico só nesse caso: `acao = sincronizar_access_status_8`, `usuario_id` nulo, só `qtd_meses_concedido` anterior e novo. Quinquênio e ranking não geram histórico.

### Quinquênios

`ProcessoLP.vinculo_id` é `SGDP_VINCULOS.id`. A coluna `VINCULO` do Access é o número `SGDP_VINCULOS.vinculo`.

Troca os quinquênios do maior `id` em `SGDP_SISTEMA_LP_REGISTROS_CALCULO` daquele vínculo (`vinculo_id_calculado`). Registros anteriores ficam. Dois processos do mesmo vínculo trocam o conjunto uma vez na execução — a simulação desfaz o SQL, então a segunda linha não repete a troca.

| Access `QUINQUENIOS_GERAL` | SQL |
|---|---|
| `LINHA` | `ordem_quinquenio` |
| `DATA_INICIO_QUINQUENIO` | `inicio` |
| `DATA_FIM_QUINQUENIO` | `fim` |
| `STATUS` | `status_q` |
| `OBS` | `justificativa` (cortada em 255 caracteres) |
| `GOZADO` | `usufruida` (`null` e vazio contam como não gozado) |

Não entra, e é contada, a linha sem `LINHA`, sem início, sem fim, sem `STATUS`, com `STATUS` acima de 20 caracteres, ou com `LINHA` fora de 0 a 255. As outras linhas do vínculo ainda entram.

`LINHA` repetida no mesmo vínculo: não troca os quinquênios e não apaga o SQL. Nenhuma linha válida (vínculo ausente no Access, ou todas inválidas): também não apaga. Sem `vinculo_id`, os quinquênios não rodam; os meses ainda atualizam quando a `REQUISICOES` é única. Sem registro de cálculo, o vínculo é pulado.

O Access é só leitura (`SELECT`). O script não cria registro de cálculo nem linha de ranking.

## Transação

1. Lê a fila status 8 e dá `rollback`.
2. Lê `REQUISICOES` e `QUINQUENIOS_GERAL` (fora de transação).
3. Ficha: consulta o SEI sem transação aberta. Cada linha é relida, gravada e concluída sozinha.
4. Meses e quinquênios: cada processo é relido, gravado e concluído sozinho.

Conclusão da linha: `commit`, ou `flush` + `rollback` se `SIMULACAO`. Na gravação, a linha que deixou de estar vigente no status 8 é pulada. Chave de ficha preenchida entre a leitura e a gravação não é substituída.

## Contadores do resumo

- **Ficha:** gravada, já preenchida, pulada, sem anexo, empate, erro SEI.
- **Meses:** alterados, iguais, sem `REQUISICOES`, `REQUISICOES` repetida, `qtd_licencas` inválida, sem número.
- **Ranking:** delta aplicado, delta zero, pulado (sem linha), sem vínculo.
- **Quinquênios:** vínculos trocados (uma vez), linhas gravadas, linhas inválidas, sem vínculo no processo, sem registro, `LINHA` repetida, sem conjunto válido, vínculo já tratado nesta execução.

## Como rodar

Na raiz do Portal. Padrão `SIMULACAO = True`:

```text
python app/scripts/licença_premio/preencher_ficha_analise_processos_lp.py
```

Para gravar no SQL Server, altere no script `SIMULACAO = False` e rode de novo.

Autenticação: a mesma do import (`USUARIO_PORTAL_SGDP_DESENVOLVEDOR` / `SENHA_PORTAL_SGDP_DESENVOLVEDOR`). API local não serve para o SOAP do SEI; o módulo do import aponta para `https://sgdp.educacao.go.gov.br` quando `API_BASE_URL` é localhost.

Access: `Z:\SUPGDP\SISTEMA_SGDP\Roberta\Server\CÁLCULO LICENÇA PRÊMIO_server.accdb`.
