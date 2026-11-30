# Limpar bloco concessório sem evento

**Data:** 24/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/limpar_bloco_despacho_concessorio_sem_evento.py`

## O que faz

Percorre `SGDP_SISTEMA_LP_PROCESSOS` (vigente e invalidado) e apaga a chave `bloco_despacho_concessorio` de `eventos_json` quando `evento_despacho_concessorio` existe e vale `""` ou `null`.

Chave do evento ausente fica de fora. Evento com número, texto ou só espaços fica de fora. Linha sem a chave do bloco fica de fora. JSON nulo ou que não é objeto fica de fora. As outras chaves não mudam. Não chama o SEI e não altera status, vínculo, meses nem ranking.

## Backup

Antes de qualquer `UPDATE`, grava um JSON ao lado do script:

`app/scripts/licença_premio/backup_bloco_despacho_concessorio_YYYYMMDD_HHMMSS.json`

Cada linha traz `id`, `processo`, as duas chaves e o `eventos_json` inteiro. O arquivo é conferido (quantidade e JSON) antes da gravação. Não cria tabela no banco. O padrão do nome está no `.gitignore`.

## Transação

1. Lê a tabela e dá `rollback`.
2. Grava e confere o arquivo.
3. Cada linha é relida, a chave é apagada e a linha recebe `commit` sozinha.

Na gravação, a linha que deixou de atender o filtro, ou cujo valor do bloco mudou depois do backup, não é alterada.

## Restaurar

`--restaurar ARQUIVO` devolve só `bloco_despacho_concessorio`, com o valor daquela linha no JSON. O restante do `eventos_json` fica como está no banco.

A chave entra de novo quando está ausente. Se já está com o mesmo valor, a linha não muda. Se já está com outro valor, a linha não muda. Id repetido, JSON ilegível ou tabela diferente aborta antes de qualquer `UPDATE`. Cada linha alterada recebe `commit` sozinho. `--aplicar` e `--restaurar` não rodam juntos.

## Como rodar

Na raiz do Portal:

```text
python app/scripts/licença_premio/limpar_bloco_despacho_concessorio_sem_evento.py
python app/scripts/licença_premio/limpar_bloco_despacho_concessorio_sem_evento.py --aplicar
python app/scripts/licença_premio/limpar_bloco_despacho_concessorio_sem_evento.py --restaurar app/scripts/licença_premio/backup_bloco_despacho_concessorio_20261124_145258.json
```

Sem `--aplicar` só gera o backup e lista. Com `--aplicar` remove a chave depois da conferência do arquivo. Com `--restaurar` devolve a chave a partir do arquivo indicado.
