# Importar CSV de rejeitados → ProcessoLP

**Data:** 10/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/importar_csv_rejeitados_processos_lp.py`

## O que faz

Lê o CSV da revisão manual (`rejeitados_filtro_gemos_corset.csv`) e cria linha em `SGDP_SISTEMA_LP_PROCESSOS`. Não chama o SEI. Não altera `RankingLP`. Não sobrescreve o CSV.

O seed do status 0 precisa existir (`seed_status_nao_lp_e_finalizado_indeferido.sql`) antes de gravar `nao_lp = 1`.

## Mapeamento

| `nao_lp` no CSV | Destino |
|-----------------|---------|
| `1` ou `S` | `status_id = 0` (Não é LP), `invalidado = true`, `motivo_invalidacao = Não é LP`. Histórico `acao = marcar_nao_lp` |
| `0` | `status_id = 8` (Despacho Concessório), `invalidado = false`, `analista_id` e `vinculo_id` nulos. Histórico `acao = import_csv_rejeitados` |
| vazio | não grava |

Pula número inválido (não são 15 dígitos), duplicado no arquivo, `ProcessoLP` vigente ou qualquer linha `status_id = 0`.

## Como rodar

Na raiz do Portal. A flag `SIMULACAO` está no script (hoje `False`). Com `True`, faz SQL + rollback:

```text
python app/scripts/licença_premio/importar_csv_rejeitados_processos_lp.py
```

Para gravar no SQL Server, deixe `SIMULACAO = False`. Conferir linhas status 8 vigentes e status 0 invalidadas + histórico; ranking inalterado.

O popular não gera mais este CSV. O arquivo, se existir, continua sendo a entrada deste script. Ver `popular-processos-lp-restantes-sei.md`.
