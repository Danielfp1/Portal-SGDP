# Limpar concessório dos processos atribuídos

**Data:** 24/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/limpar_concessorio_processos_atribuidos.py`

## O que faz

Apaga `bloco_despacho_concessorio` e `evento_despacho_concessorio` de `SGDP_SISTEMA_LP_PROCESSOS.eventos_json`.

Entra processo vigente e invalidado cujo analista (`analista_id`) é usuário de `SGDP_SERVIDORES.id` em `32763`, `25741` ou `35416`. Processo sem analista fica de fora. Linha sem as duas chaves fica de fora. JSON nulo ou que não é objeto fica de fora. As outras chaves não mudam. Não chama o SEI e não altera analista, status, vínculo, meses nem ranking.

## Backup

Antes de qualquer `UPDATE`, grava um JSON ao lado do script:

`app/scripts/licença_premio/backup_concessorio_atribuidos_YYYYMMDD_HHMMSS.json`

Cada linha traz `id`, `processo`, `analista_id`, `servidor_id`, as chaves que serão apagadas e o `eventos_json` inteiro. O arquivo é conferido antes da gravação. O padrão `backup_*.json` dessa pasta está no `.gitignore`.

## Restaurar

`--restaurar ARQUIVO` devolve só as chaves gravadas naquela linha. Chave ausente volta com o valor do backup. Chave já igual não muda. Chave com outro valor impede a alteração da linha. `--aplicar` e `--restaurar` não rodam juntos.

## Transação

1. Lê os processos atribuídos e dá `rollback`.
2. Grava e confere o arquivo.
3. Cada linha é relida, as chaves são apagadas e a linha recebe `commit` sozinha.

Na gravação, a linha cujo valor mudou depois do backup não é alterada.

## Como rodar

Na raiz do Portal:

```text
python app/scripts/licença_premio/limpar_concessorio_processos_atribuidos.py
python app/scripts/licença_premio/limpar_concessorio_processos_atribuidos.py --aplicar
python app/scripts/licença_premio/limpar_concessorio_processos_atribuidos.py --restaurar app/scripts/licença_premio/backup_concessorio_atribuidos_YYYYMMDD_HHMMSS.json
```

Sem `--aplicar` só gera o backup e lista. Com `--aplicar` remove as chaves depois da conferência do arquivo.
