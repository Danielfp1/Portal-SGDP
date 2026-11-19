# Importar quinquênios do cálculo (Access)

**Data:** 19/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/tratar_calculo_lp.py`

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

A mesma regra do Recalcular (`proxima_ordem_quinquenio`). A ordem começa em 1, na sequência já ordenada pelo início.

Interrompido conta quando o fim alcança o quinquênio fechado (`início + 5 anos − 1 dia`) ou passa dele. O período seguinte sobe o número. Interrompido mais curto grava 0 e não consome número. Dois curtos seguidos ficam 0 e 0. `ADQUIRIDO` e `SUSPENSO - ADQUIRIDO` sobem o número mesmo com intervalo menor.

Exemplo curto: 1 adquirido, 0 interrompido (`1999-12-02` a `2003-01-26`), 2 adquirido. Exemplo longo: 1 adquirido, 2 interrompido (`1999-12-02` a `2004-12-03`), 3 adquirido.
