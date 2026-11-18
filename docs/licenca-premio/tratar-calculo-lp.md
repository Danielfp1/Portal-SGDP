# Importar quinquênios do cálculo (Access)

**Data:** 18/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/tratar_calculo_lp.py`  
**Numeração:** `app/scripts/licença_premio/ordem_quinquenio_importacao.py`

## O que faz

Lê `QUINQUENIOS_GERAL` do Access (somente leitura), apaga os quinquênios do vínculo no SQL e grava um registro de cálculo `IMPORTADO - ACCESS` com as linhas novas.

A fila são os vínculos distintos de `SGDP_SISTEMA_LP_PROCESSOS` vigentes (`invalidado = 0`), no status 8, com `vinculo_id` preenchido, fora dos processos de teste do script. A consulta no Access ordena por `DATA_INICIO_QUINQUENIO`.

| Access `QUINQUENIOS_GERAL` | SQL |
|---|---|
| (calculado) | `ordem_quinquenio` |
| `DATA_INICIO_QUINQUENIO` | `inicio` |
| `DATA_FIM_QUINQUENIO` | `fim` |
| `STATUS` | `status_q` |
| `OBS` | `justificativa` |
| `GOZADO` | `usufruida` (`False` grava 0; qualquer outro valor grava 1) |

`meses_usufruidos` fica 3 quando `usufruida` é 1, e 0 quando é 0.

## Ordem do quinquênio

O Access numera cada linha. O Portal repete o número quando o período anterior ficou interrompido.

A ordem começa em 1, na sequência já ordenada pelo início. Sobe quando o status anterior não é exatamente `INTERROMPIDO` (sem espaços nas pontas). Se o anterior for `INTERROMPIDO`, a linha atual repete o número — inclusive várias interrupções seguidas e o período logo depois delas. `ADQUIRIDO`, `SUSPENSO - ADQUIRIDO` e qualquer outro status sobem o número.

Exemplo: 1 adquirido, 2 interrompido, 2 adquirido, 3 suspenso, 4 suspenso.
