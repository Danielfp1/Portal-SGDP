# Preencher analista_id a partir do SEI

**Data:** 11/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/preencher_analista_processos_lp.py`

## O que faz

Preenche `SGDP_SISTEMA_LP_PROCESSOS.analista_id` com a pessoa atribuída agora no SEI.

Fila: linha vigente (`invalidado = false`) com `analista_id` nulo. Linha invalidada e linha que já tem analista ficam de fora — a segunda não é sobrescrita.

## Fonte no SEI

`POST /api/sei_api/consultar_procedimento` com `IdUnidade = 12479` (SUPLIC) e `SinRetornarUnidadesProcedimentoAberto = S`.

Vale só o `UsuarioAtribuicao` da unidade **12479**. Processo aberto em outra unidade, ou aberto na SUPLIC sem pessoa, não ganha analista.

O número repetido consulta o SEI uma vez. Cada linha ainda grava sozinha.

## Como acha o usuário

Índice em memória, um SELECT, antes do SEI:

`Usuario.id` ← `Servidor` ← `UsuarioSei` (`usuario_sei_id`, `sigla`).

| Ordem | Campo do SEI | Cruza com |
|-------|----------------|-----------|
| 1 | `IdUsuario` | `SGDP_USUARIOS_SEI.usuario_sei_id` |
| 2 | `Sigla` | `SGDP_USUARIOS_SEI.sigla` |
| 3 | `Nome` | `SGDP_SERVIDORES.nome` |

Empate (dois usuários do portal na mesma chave) para naquele critério e não usa o próximo. Sigla e nome ignoram maiúsculas e espaços repetidos.

Histórico: `acao = preencher_analista_sei`, `usuario_id` nulo, `analista_id` anterior nulo e o novo, com `via`, `id_usuario_sei`, `sigla_sei` e `nome_sei`. O `status_id` não muda.

## O que não faz

- Não chama atribuir no SEI (só leitura).
- Não altera `SGDP_PROCESSOS_SEI.atribuicao`, status, vínculo, ranking nem meses.
- Não preenche linha que já tem `analista_id`. Para gravar o analista em toda linha vigente, com consulta ao SEI (`SEI = True`) ou pelo snapshot local, ver [preencher-analista-todos-processos-lp.md](preencher-analista-todos-processos-lp.md).

A leitura SQL fecha antes de cada consulta ao SEI. Cada linha faz commit próprio. `SIMULACAO` faz flush e rollback dessa linha.

## Como rodar

Na raiz do Portal. A flag `SIMULACAO` está no script (hoje `True`). Com `True`, chama o SEI e desfaz o SQL:

```text
python app/scripts/licença_premio/preencher_analista_processos_lp.py
```

Para gravar no SQL Server, deixe `SIMULACAO = False`. Conferir `analista_id` e o histórico `preencher_analista_sei`. O segundo run só vê quem continua com analista nulo.

Login: `USUARIO_PORTAL_SGDP_DESENVOLVEDOR` e `SENHA_PORTAL_SGDP_DESENVOLVEDOR` no `.env`. Se `API_BASE_URL` for localhost, o script usa `https://sgdp.educacao.go.gov.br`.

## Contadores (stdout)

| Contador | Significado |
|----------|-------------|
| `candidatos` | Vigentes com `analista_id` nulo |
| `consultas_sei` | Números distintos consultados |
| `gravados` | `analista_id` preenchido (ou simulado) |
| `sem_atribuicao` | Aberto na SUPLIC, sem `UsuarioAtribuicao` |
| `fora_suplic` | Não está aberto na unidade 12479 |
| `erro_sei` | Falha de rede, auth ou resposta |
| `sem_usuario` | Pessoa do SEI sem `Usuario` no portal |
| `ambiguo_id_sei` / `ambiguo_sigla` / `ambiguo_nome` | Mais de um usuário na mesma chave |
