# Popular usuários SEI

**Data:** 11/11/2026  
**Repositório:** `Portal-SGDP`  
**Scripts:** `app/scripts/licença_premio/popular_usuarios_sei.py` e `popular_usuarios_sei_por_unidade.py`

## O que faz

Grava ou atualiza `SGDP_USUARIOS_SEI` (`servidor_id`, `usuario_sei_id`, `sigla`) a partir de `POST /api/sei_api/listar_usuarios`.

A tela de Licença Prêmio mostra o nome do servidor quando a atribuição do SEI (a sigla, por exemplo `tereza.lima`) encontra essa tabela. Se a sigla gravada está velha ou o id não está ligado a ninguém, a tela fica com o login.

## Ordem

Para cada pessoa devolvida pelo SEI, com `IdUsuario` numérico:

| Ordem | Quando | O que grava |
|-------|--------|-------------|
| 1 | Esse `IdUsuario` já está em `SGDP_USUARIOS_SEI` | Atualiza a sigla. Não troca o `servidor_id` |
| 2 | A sigla já existe em uma única linha | Atualiza o `IdUsuario` dessa linha |
| 3 | O nome do SEI casa com um único `Servidor` | Insere o vínculo, ou atualiza sigla e id se a linha desse servidor ainda não tem outro id |
| 4 | Sem match único, sigla de outra pessoa, ou o servidor já tem outro id | Não grava |

Sigla vazia não apaga a sigla já gravada. Sigla repetida em duas linhas não entra no passo 2.

Se o id já está ligado a um servidor e o nome do SEI casa com outro, a sigla ainda é atualizada e o CSV (ou o stdout) marca `nome_diverge_do_vinculo` ou `sigla_atualizada_nome_diverge`.

## O que não faz

- Não chama atribuir no SEI (só leitura de `listar_usuarios`).
- Não altera `SGDP_PROCESSOS_SEI.atribuicao` nem `analista_id`.
- Não filtra por acesso ao sistema de Licença Prêmio.

## Como rodar

Na raiz do Portal. Autenticação: `requests_session`.

Várias unidades (padrão `15916` SGDP, `12479` SUPLIC, `11158`). `--dry-run` não grava:

```text
python app/scripts/licença_premio/popular_usuarios_sei_por_unidade.py --dry-run
python app/scripts/licença_premio/popular_usuarios_sei_por_unidade.py
```

Uma unidade. Para a SUPLIC, `--id-unidade 12479`. O padrão sem argumento é `15916`:

```text
python app/scripts/licença_premio/popular_usuarios_sei.py --id-unidade 12479 --dry-run
python app/scripts/licença_premio/popular_usuarios_sei.py --id-unidade 12479
```

O script de várias unidades escreve as exceções em CSV (`;`, UTF-8 com BOM) ao lado do próprio arquivo, salvo `--csv-saida`.

## Contadores (stdout)

| Contador | Significado |
|----------|-------------|
| `Registros inseridos` | Linha nova em `SGDP_USUARIOS_SEI` |
| `Registros atualizados` | Sigla ou `IdUsuario` mudou |
| `Já estavam iguais` | O id ou a sigla já batia com o SEI |
| `Exceções` | Não gravou, ou avisou que o nome do SEI aponta outro servidor |

Motivos no CSV: `nome_nao_encontrado`, `homonimo`, `ambiguo_sigla`, `conflito_sigla`, `conflito_sigla_nome`, `conflito_servidor`, `nome_diverge_do_vinculo`, `sigla_atualizada_nome_diverge`.
