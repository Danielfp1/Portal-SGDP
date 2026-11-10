# Popular processos_lp com processos restantes do SEI (SUPLIC)

**Data:** 10/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/popular_processos_lp_restantes_sei.py`

## O que faz

Lista os processos atuais da **SUPLIC** (`IdUnidade` **12479**) no SEI e cria linha vigente em `SGDP_SISTEMA_LP_PROCESSOS` (`ProcessoLP`) para os que ainda **não** têm registro vigente e **não** têm linha status 0 — desde que passem no filtro de documentos GEMOS/CORSET.

Antes disso, aplica o CSV da revisão anterior: `nao_lp` igual a `S` ou `1` grava status **0 — Não é LP** (`invalidado = true`).

Não altera `RankingLP` / `meses_usufruidos`. Não invalida processos vigentes (isso é o script irmão `invalidar_processos_sei_inexistentes.py`). O seed do status 0 e do 12 é `seed_status_nao_lp_e_finalizado_indeferido.sql`, no mesmo diretório — rodar no SQL Server antes de gravar status 0.

## Fluxo

1. Lê `rejeitados_filtro_gemos_corset.csv` (se existir) e grava status 0 onde `nao_lp` é `S` ou `1`. Pula número que já tem status 0 ou `ProcessoLP` vigente. Histórico `acao = marcar_nao_lp`. Não mexe em ranking.
2. JWT (`USUARIO_PORTAL_SGDP_DESENVOLVEDOR` / `SENHA_PORTAL_SGDP_DESENVOLVEDOR`).
3. `POST …/api/sei_api/listar_processos` — `IdUnidade: "12479"`, `DataFinal: hoje` (dd/mm/YYYY).
4. Descarta números com `ProcessoLP` vigente (`invalidado = false`) e números com **qualquer** linha `status_id = 0` (mesmo invalidada). Esses últimos não geram `listar_documentos`.
5. Por candidato:
   - `listar_documentos` → só protocolos.
   - `consultar_documento` com `SinRetornarAndamentoGeracao: "S"` → `AndamentoGeracao.Unidade.Sigla`.
   - Aceita se **≥2** docs cuja Sigla contém `GEMOS` e **≥1** `CORSET` (case-insensitive). `GEMORF` **não** entra nesse aceite (ex.: `SEDUC/GEMORF-10994`). Early exit ao atingir o aceite. Qualquer tipo de documento conta.
6. Rejeitado no filtro: `consultar_procedimento` só para `LinkAcesso` (coluna `link`). Falha de link deixa a célula vazia e a linha continua no CSV.
7. Aceito: `consultar_procedimento` com interessados → CPF na `Sigla` do 1º interessado. Se exatamente um `Vinculo` no cadastro para esse CPF → grava `vinculo_id`; zero ou vários → `null`.
8. Insert mínimo do aceito: `processo`, `status_id = 8` (Despacho Concessório), `analista_id = null`, `invalidado = false` + histórico `acao = popular_sei_restantes`.
9. Sobrescreve o CSV. A coluna `nao_lp` sai vazia para a próxima revisão.

## API e delay

- Host: se `API_BASE_URL` for `localhost`/`127.0.0.1`, o script usa `https://sgdp.educacao.go.gov.br` (mesmo padrão do import Access / invalidar).
- Intervalo entre chamadas SEI: constante `DELAY_SEI_SEGUNDOS` no script (hoje `0`).
- Não há atalho: unidade elaboradora só vem de `consultar_documento`.

## Contadores (stdout)

| Contador | Significado |
|----------|-------------|
| `protocolos_suplic` | Retorno de `listar_processos` (únicos) |
| `ja_vigentes` | Já tinham `ProcessoLP` vigente — pulados |
| `pulados_nao_lp` | Tinham linha status 0 e não eram vigentes — sem consulta de documentos |
| `marcados_nao_lp` | Linhas status 0 gravadas neste run a partir do CSV |
| `candidatos` | Sem vigente e sem status 0 — avaliados pelo filtro |
| `aceitos` | Passaram no 2+1 e entraram no insert status 8 |
| `rejeitados_filtro` | Sem ≥2 GEMOS e ≥1 CORSET |
| `erro_sei` | Falha de rede/auth/resposta SEI na listagem de documentos ou no interessado |
| `vinculo_preenchido` / `vinculo_null` | Match único de vínculo vs. zero/vários/sem CPF |

## CSV dos rejeitados

Ao final do run, o script sobrescreve:

`app/scripts/licença_premio/rejeitados_filtro_gemos_corset.csv`

- Separador `;`, encoding `utf-8-sig` (Excel BR).
- Colunas: `processo;gemos;corset;suplic;link;nao_lp`.
- `gemos`: docs cuja Sigla contém `GEMOS` **ou** `GEMORF`. O aceite 2+1 continua só com `GEMOS`.
- `link`: `LinkAcesso` do procedimento, só nesta lista.
- `nao_lp`: sempre vazio na gravação. Na leitura, `S` ou `1` (sem diferenciar maiúsculas) marca status 0; vazio não marca.
- Só entram `rejeitados_filtro`. `erro_sei` fica só no contador do stdout.
- Uso manual: preencher `nao_lp` e rodar de novo com `SIMULACAO = False` para persistir o 0. Outro uso: ajustar o **tipo do procedimento** no SEI para `Licença Premio` (UI), para entrar depois na fila Atribuir via sync. O popular **não** muda o aceite por assunto. Para gravar o CSV inteiro (1 → status 0; 0 → status 8) sem passar pelo SEI, use `importar_csv_rejeitados_processos_lp.py` (`importar-csv-rejeitados-processos-lp.md`).
- `SIMULACAO = True` também sobrescreve o CSV e desfaz o status 0 no rollback. Preencher `nao_lp` e gravar de verdade antes de outra simulação, senão a marca no arquivo se perde.

## Como rodar

Na raiz do Portal. A flag `SIMULACAO` está no script (hoje `False`). Com `True`, chama SEI e faz SQL flush + rollback:

```text
python app/scripts/licença_premio/popular_processos_lp_restantes_sei.py
```

Para gravar no SQL Server, deixe `SIMULACAO = False`. Conferir linha vigente (status 8) ou linha status 0 invalidada + histórico; ranking inalterado. O segundo run não consulta documentos de número que já tem status 0.

## Fora de escopo

- Pré-filtro por assunto/marcador
- Alterar ranking ou inventar meses/datas de gozo a partir do SEI
- Mudar `sync_processos_sei` / fila Atribuir (isso fica na API)
- Escrita no SEI
- Rodar o filtro 2+1 dentro do Atualizar do SEI
