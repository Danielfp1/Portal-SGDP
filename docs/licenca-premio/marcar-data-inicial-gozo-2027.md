# Marcar data inicial de gozo em 2027

**Data:** 11/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/marcar_data_inicial_gozo_2027.py`

## O que faz

Preenche `SGDP_SISTEMA_LP_PROCESSOS.data_inicial_gozo` em **todas** as linhas da tabela.

| Cargo | Data |
|-------|------|
| Professor | 18/01/2027 |
| Qualquer outro caso | 04/01/2027 |

Professor quando o ranking mais recente do vínculo (`SGDP_SISTEMA_LP_RANKING`, `registro_id` e `id` decrescentes) tem `tipo_cargo` `Prof`, ou quando o nome do cargo contém "Professor". Ranking `Admin` com cargo contendo "Professor" conta como professor. Linha sem ranking e sem cargo recebe 04/01/2027.

Entra linha invalidada, qualquer `status_id` e data já gravada fora de 2027. A data anterior é substituída. Linha que já está na data alvo não gera histórico de novo.

Histórico: `acao = marcar_data_inicial_gozo`, `usuario_id` nulo, `data_inicial_gozo` anterior e a nova. O `status_id` não muda. Não escreve no SEI.

A leitura fecha antes da gravação. Cada linha faz commit próprio. `SIMULACAO` faz flush e rollback dessa linha.

## Como rodar

Na raiz do Portal. A flag `SIMULACAO` está no script (hoje `True`). Com `True`, lista o plano e desfaz o SQL:

```text
python app/scripts/licença_premio/marcar_data_inicial_gozo_2027.py
```

Para gravar no SQL Server, deixe `SIMULACAO = False`. Conferir `data_inicial_gozo` e o histórico `marcar_data_inicial_gozo`. O segundo run só vê quem ainda está fora da data alvo.

## Contadores (stdout)

| Contador | Significado |
|----------|-------------|
| `linhas` | Todas as linhas de `SGDP_SISTEMA_LP_PROCESSOS` |
| `professor` | Vão para 18/01/2027 |
| `administrativo` | Vão para 04/01/2027 |
| `ja_na_data` | Já estavam na data do grupo |
| `gravados` | Gravados nesta execução (ou simulados) |
| `sumiu` | A linha não existia mais na hora de gravar |
