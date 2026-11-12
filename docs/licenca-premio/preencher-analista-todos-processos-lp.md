# Preencher analista em todas as linhas vigentes

**Data:** 12/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/preencher_analista_todos_processos_lp.py`

## O que faz

Grava `SGDP_SISTEMA_LP_PROCESSOS.analista_id` em **toda** linha vigente (`invalidado = false`), tenha analista ou não.

A pessoa sai de uma de duas fontes, conforme a flag `SEI` no script (hoje `True`):

| `SEI` | Fonte |
|-------|--------|
| `True` | `POST /api/sei_api/consultar_procedimento` com `IdUnidade = 12479` e `SinRetornarUnidadesProcedimentoAberto = S`. Vale só o `UsuarioAtribuicao` da unidade **12479**. O número repetido consulta o SEI uma vez. A leitura SQL fecha antes da consulta |
| `False` | Coluna `atribuicao` do snapshot mais recente da SUPLIC em `SGDP_PROCESSOS_SEI` (unidade `SEDUC/SUPLIC-12479`, maior `id` do dia). Não consulta o SEI |

Com `SEI = True`, a ordem de cruzamento é a do procedimento ao vivo:

| Ordem | Campo do SEI | Cruza com |
|-------|----------------|-----------|
| 1 | `IdUsuario` | `SGDP_USUARIOS_SEI.usuario_sei_id` |
| 2 | `Sigla` | `SGDP_USUARIOS_SEI.sigla` |
| 3 | `Nome` | `SGDP_SERVIDORES.nome` |

Com `SEI = False`, o texto único da coluna segue a mesma ordem: se for só dígitos, id; senão sigla; senão nome.

Empate (dois usuários na mesma chave) para naquele critério e não usa o próximo. Sigla e nome ignoram maiúsculas e espaços repetidos.

Se o analista resolvido já é o da linha, não grava. Se não há pessoa (vazio no snapshot, ou aberto na SUPLIC sem `UsuarioAtribuicao`, ou aberto em outra unidade), ou a pessoa não tem usuário no portal, a linha fica como está — o analista que já existia não é apagado.

Histórico: `usuario_id` nulo, `analista_id` anterior e o novo, `via` (`id_sei`, `sigla` ou `nome`). O `status_id` não muda. Com `SEI = True` a ação é `preencher_analista_sei` e o detalhe traz `id_usuario_sei`, `sigla_sei` e `nome_sei`. Com `SEI = False` a ação é `preencher_analista_snapshot` e o detalhe traz o texto da `atribuicao`.

## O que não faz

- Não escreve no SEI (só leitura, e só quando `SEI = True`).
- Não cria linha em `SGDP_SISTEMA_LP_PROCESSOS`.
- Não altera linha invalidada, status, vínculo, ranking, meses nem `SGDP_PROCESSOS_SEI.atribuicao`.

O outro script, [preencher-analista-processos-lp.md](preencher-analista-processos-lp.md), só preenche vigente com `analista_id` nulo e lê o SEI ao vivo.

Cada linha alterada faz commit próprio. `SIMULACAO` desfaz essa linha.

## Como rodar

Na raiz do Portal. As flags estão no script: `SEI = True` e `SIMULACAO = True`. Com `SIMULACAO = True`, o SEI é chamado e o SQL é desfeito:

```text
python app/scripts/licença_premio/preencher_analista_todos_processos_lp.py
```

Para gravar no SQL Server, deixe `SIMULACAO = False`. Para usar o snapshot local em vez do SEI ao vivo, deixe `SEI = False`. Conferir `analista_id` e o histórico (`preencher_analista_sei` ou `preencher_analista_snapshot`).

Login, quando `SEI = True`: `USUARIO_PORTAL_SGDP_DESENVOLVEDOR` e `SENHA_PORTAL_SGDP_DESENVOLVEDOR` no `.env`. Se `API_BASE_URL` for localhost, o script usa `https://sgdp.educacao.go.gov.br`.

## Contadores (stdout)

| Contador | Significado |
|----------|-------------|
| `vigentes` | Linhas com `invalidado = false` |
| `gravados` | `analista_id` mudou (ou simulado) |
| `igual` | Já estava com o analista resolvido |
| `fora_snapshot` | Número que não está na carga do dia (`SEI = False`) |
| `sem_atribuicao` | Sem pessoa: vazio no snapshot, ou aberto na SUPLIC sem atribuição |
| `fora_suplic` | Não está aberto na unidade 12479 (`SEI = True`) |
| `erro_sei` | Falha de rede, auth ou resposta |
| `consultas_sei` | Números distintos consultados (`SEI = True`) |
| `sem_usuario` | Pessoa do SEI sem `Usuario` no portal |
| `ambiguo_id_sei` / `ambiguo_sigla` / `ambiguo_nome` | Mais de um usuário na mesma chave |
