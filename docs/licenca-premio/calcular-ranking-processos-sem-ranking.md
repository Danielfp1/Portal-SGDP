# Calcular ranking de quem está no processo e fora do ranking

**Data:** 11/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/calcular_ranking_processos_sem_ranking.py`

## O que faz

Calcula quinquênios e grava `RankingLP` para o vínculo que tem `ProcessoLP` vigente (`invalidado = false`) e ainda não tem linha em `SGDP_SISTEMA_LP_RANKING`.

Um vínculo com vários processos entra uma vez. Processo invalidado não entra. Processo vigente sem `vinculo_id` só aparece no resumo. `vinculo_id` que não existe em `SGDP_VINCULOS` é listado e pulado.

A regra é a do Recalcular da ficha (`calcular_vinculo_lp_service`), não a do lote antigo `calculo.py`:

- averbação: só a de menor `data_de_inicio`
- ocorrência amarela (`sujeito_confirmacao`) fica de fora
- grava quinquênios, ranking (`meses_adquiridos`, `meses_usufruidos`, tempo, idade, cargo) e a marcação de LP usufruída
- não grava `ocorrencias_confirmadas_json`

`USUARIO_ID` (hoje `124`, o mesmo de `calculo.py`) fica no registro de cálculo. A API é a de `API_BASE_URL`.

## Como rodar

Na raiz do Portal. `SIMULACAO = True` só lista a fila e fecha a leitura. Não autentica e não grava.

```text
python app/scripts/licença_premio/calcular_ranking_processos_sem_ranking.py
```

Para gravar, deixe `SIMULACAO = False`. O `.env` precisa de `API_BASE_URL`, `USUARIO_PORTAL_SGDP_DESENVOLVEDOR` e `SENHA_PORTAL_SGDP_DESENVOLVEDOR`. Cada vínculo conclui na API antes do próximo. Erro de um vínculo não interrompe o lote.
