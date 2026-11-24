# Importar REQUISICOES (Access) → ProcessoLP + Ranking

**Data:** 05/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/importar_requisicoes_access_processos_ranking.py`

## O que faz

Lê a tabela `REQUISICOES` do Access de cálculo de LP (somente leitura) e, para linhas com `data_inicio` no **ano 2027**:

1. Valida o número do processo no SEI (`consultar_procedimento`, unidade **12479** / SUPLIC). Só segue se existir / for visível pela SUPLIC.
2. Faz upsert em `SGDP_SISTEMA_LP_PROCESSOS` (`ProcessoLP`).
3. Atualiza `SGDP_SISTEMA_LP_RANKING` existente (`meses_usufruidos` por delta + `processo_aposentadoria` se vier preenchido).
4. Grava histórico em `SGDP_SISTEMA_LP_PROCESSOS_HISTORICO` com `acao = import_access`.

O `.accdb` **nunca** recebe INSERT/UPDATE/DELETE — só `SELECT`.

## Validação SEI (antes do upsert)

- Autenticação: JWT via `USUARIO_PORTAL_SGDP_DESENVOLVEDOR` / `SENHA_PORTAL_SGDP_DESENVOLVEDOR` (obrigatório — a rota SEI exige Bearer).
- Endpoint: `POST …/api/sei_api/consultar_procedimento` no **mesmo host do JWT**. Se `API_BASE_URL` for `localhost`/`127.0.0.1`, o script usa `https://sgdp.educacao.go.gov.br` — SOAP SEI na API local da estação responde `Acesso negado` (IP não cadastrado) e parecia “processo inexistente”.
- `IdUnidade = 12479` (SUPLIC). Processo real noutro órgão que a SUPLIC não enxerga → tratado como inexistente para este import.
- Payload leve (`SinRetornar* = N`). Não exige `LinkAcesso` nem filtra por assunto LP.
- Cache por número na execução (mesmo processo em várias linhas → um POST).
- Erro técnico (timeout, rede, 401/403): 1 retry; se falhar de novo, skip e segue o lote (não aborta). Falha SOAP da API (HTTP 500 com `status: error`) conta como `sei_inexistente`.
- Linha inválida / erro: **não** grava processo, ranking nem histórico.
- O lote 2027 é sequencial (centenas de POSTs). O script imprime progresso `[i/N]` por linha; a primeira resposta SEI pode demorar dezenas de segundos.

Contadores no resumo: `sei_ok`, `sei_inexistente`, `sei_erro` (além dos já existentes).

`SIMULACAO = True` **chama** o SEI; cada linha faz rollback no SQL.

A transação não fica aberta durante o SEI. O script lê o processo, fecha essa leitura, consulta os documentos e só então grava. Com `SIMULACAO = False`, o commit é por linha, antes da próxima consulta.

## Filtro 2027

Só processa linhas cuja `data_inicio` é de 2027. Interpreta como data; se não parsear, aceita se o texto contiver `"2027"`. Nulo / sem 2027 → descartado (contado no resumo).

## Mapeamento

| Access | Destino |
|--------|---------|
| `processo` | `ProcessoLP.processo` |
| `vinculo` (número) | Resolve `SGDP_VINCULOS.vinculo` → grava `SGDP_VINCULOS.id` em `ProcessoLP.vinculo_id`. Se o número não existir, processo segue com `vinculo_id` nulo e o ranking é pulado. |
| `qtd_licencas` | `qtd_meses_concedido = qtd_licencas * 3` |
| `evento` | `eventos_json.evento_requerimento` (merge; demais chaves preservadas) |
| documentos do SEI | `eventos_json.evento_ficha_analise`, só quando a chave está vazia (ver abaixo) |
| `tipo` | `tipo_processo` |
| `data_inicio` | `data_inicial_gozo` |
| `PROCESSO_APOSENTADORIA` | `RankingLP.processo_aposentadoria` (só se preenchido) |

## Ficha de análise

Depois que o processo passa na validação SEI, o script procura `evento_ficha_analise` nos documentos do processo (unidade **12479**).

- `listar_documentos` e, para cada número, `consultar_documento` com `SinRetornarAndamentoGeracao = S`.
- Entra anexo cuja sigla da unidade (`AndamentoGeracao.Unidade.Sigla`) contém `SUPLIC`. Se `Tipo` vier, precisa ser **R**. A consulta não devolve `Tipo`; nesse caso entra a série cujo nome contém `Anexo`.
- Um anexo desses já é a ficha, com qualquer nome.
- Vários: fica o único cujo nome contém `Análise`, sem diferenciar maiúsculas nem acento. O nome é `NomeArvore`; se vier vazio, `Serie.Nome`. `Ficha de Análise` entra.
- Zero anexos da SUPLIC, empate (nenhum ou mais de um com `Análise`) ou falha ao listar/consultar um documento: não grava a chave. Uma falha no meio da lista não usa o que já foi lido. A linha segue (status, requerimento, ranking).
- Chave já preenchida: não consulta os documentos e não substitui o número. Essa leitura fecha a transação antes do SEI.
- O número gravado é `DocumentoFormatado`; se vier vazio, `ProtocoloFormatado`; senão o protocolo consultado.
- Cache por processo na execução. Resumo: `ficha_gravada`, `ficha_ja_preenchida`, `ficha_vazia`, `ficha_empate`, `ficha_erro`.

`evento_requerimento` continua só da coluna `evento` do Access.

Linha que já está no SQL e vigente no status 8: `app/scripts/licença_premio/preencher_ficha_analise_processos_lp.py` ([how-to](preencher-ficha-analise-processos-lp.md)). A ficha continua só na chave vazia. Esse script grava só `evento_ficha_analise`. Não mexe em requerimento, status, meses nem quinquênios.

## Status (Access e SGDP em paralelo)

O script **não** é dono do workflow:

| Situação | Comportamento |
|----------|----------------|
| Insert | `status_id = 8` (Despacho Concessório), `analista_id = null` |
| Update com status ∈ {1, 5, 6} | Promove para **8** |
| Update com status **7** (Indeferido) ou **9+** | **Não** altera o status; demais campos/JSON atualizam |

## Ranking

- `delta = X - coalesce(qtd_meses_concedido_antes, 0)`; soma em `meses_usufruidos` **antes** de gravar o novo `X` no processo.
- Reexecução com o mesmo `X` → `delta = 0`.
- Sem linha de ranking para o vínculo → log + skip (não cria ranking).

## Como rodar

Na raiz do Portal. Por padrão `SIMULACAO = True` (flush + rollback; Access intacto):

```text
python app/scripts/licença_premio/importar_requisicoes_access_processos_ranking.py
```

Para gravar no SQL Server, altere no script `SIMULACAO = False` e rode de novo.

## Limpar processos SEI inexistentes já no SQL

Se já houver `ProcessoLP` vigentes (ex.: import antigo sem validação) que a SUPLIC não enxerga:

```text
python app/scripts/licença_premio/invalidar_processos_sei_inexistentes.py
```

Escopo: gozo 2027 (+ linhas só com histórico `import_access`). Soft-delete (`invalidado=True`), reverte `meses_usufruidos` no ranking pelo `qtd_meses_concedido` e grava histórico `invalidar_sei_inexistente`. `SIMULACAO = True` por padrão; erro técnico SEI **não** invalida.

Caminho do Access (constante no script):

`Z:\SUPGDP\SISTEMA_SGDP\Roberta\Server\CÁLCULO LICENÇA PRÊMIO_server.accdb`
