# Limpar concessório e indeferido no JSON

**Data:** 19/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/limpar_despachos_concessorio_indeferido.py`

## O que faz

Percorre todo `ProcessoLP` (vigente e invalidado) e zera, em `eventos_json`:

- `evento_despacho_concessorio`
- `evento_despacho_indeferido`

A chave permanece, com `null`. As outras chaves não mudam. Não chama o SEI e não altera status, vínculo, meses nem ranking.

Entra a linha em que pelo menos uma das duas chaves tem valor (número ou texto). Chave ausente, `null` ou texto em branco já está limpa. JSON nulo ou que não é objeto fica de fora.

Histórico: `acao = limpar_concessorio_indeferido`, `usuario_id` nulo. `dado_anterior` e `dado_novo` trazem só as chaves que foram zeradas naquela linha.

## Transação

1. Lê a tabela e dá `rollback`.
2. Cada linha é relida, zerada e concluída sozinha.

Conclusão da linha: `commit`, ou `flush` + `rollback` se `SIMULACAO`. Na gravação, a chave que ficou vazia entre a leitura e o update não é regravada.

## Como rodar

Na raiz do Portal. `SIMULACAO` fica no topo do script (`True` só lista; `False` grava no SQL Server):

```text
python app/scripts/licença_premio/limpar_despachos_concessorio_indeferido.py
```
