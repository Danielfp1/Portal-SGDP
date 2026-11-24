# Popular processos_lp com processos restantes do SEI (SUPLIC)

**Data:** 12/11/2026  
**Repositório:** `Portal-SGDP`  
**Script:** `app/scripts/licença_premio/popular_processos_lp_restantes_sei.py`

## O que faz

Lista os processos atuais da **SUPLIC** (`IdUnidade` **12479**) no SEI e cria linha vigente em `SGDP_SISTEMA_LP_PROCESSOS` (`ProcessoLP`) para os que ainda **não** têm nenhuma linha — vigente, invalidada ou status 0.

Quem já está na tabela não é lido de novo e não muda de status nem de eventos.

Não altera `RankingLP` / `meses_usufruidos`. Não grava status 0 e não escreve o CSV de rejeitados. O arquivo `rejeitados_filtro_gemos_corset.csv`, se existir, continua só para `importar_csv_rejeitados_processos_lp.py`.

## Fluxo

1. JWT (`USUARIO_PORTAL_SGDP_DESENVOLVEDOR` / `SENHA_PORTAL_SGDP_DESENVOLVEDOR`).
2. Lê os números já gravados em `ProcessoLP` e o índice de usuários do portal (`Usuario` + `UsuarioSei`). Fecha essas leituras.
3. `POST …/api/sei_api/listar_processos` — `IdUnidade: "12479"`, `DataFinal: hoje` (dd/mm/YYYY). É o que está aberto na SUPLIC agora.
4. Descarta número que já tem qualquer linha `ProcessoLP`.
5. Por candidato, sem transação aberta:
   - `listar_documentos` → protocolos.
   - `consultar_documento` com `SinRetornarAndamentoGeracao: "S"` em cada um. Falha em um documento abandona o processo: não insere.
   - Conta siglas: ≥2 com `GEMOS` e ≥1 com `CORSET` → `status_id = 8`. Caso contrário → `status_id = 1`. `GEMORF` não conta como GEMOS.
6. Eventos, só estas duas chaves. As outras ficam nulas.
   - Anexo = documento externo. Se `Tipo` vier, só `R`. A consulta em geral não traz `Tipo`; aí entra a série cujo nome contém `Anexo`.
   - "Primeiro" = `AndamentoGeracao.DataHora` mais antigo. Documento sem essa data não disputa.
   - `evento_requerimento`: primeiro anexo do processo, qualquer unidade.
   - `evento_ficha_analise`: primeiro anexo cuja sigla contém `SUPLIC`, pulando o protocolo já usado no requerimento. Sem outro, a chave fica nula. O mesmo número não ocupa as duas chaves.
7. Uma `consultar_procedimento`: CPF na `Sigla` do 1º interessado e `UsuarioAtribuicao` da unidade **12479**. Falha nessa consulta não insere a linha.
   - Vínculo: exatamente um `Vinculo` para o CPF → `vinculo_id`; zero ou vários → `null`.
   - Analista: `IdUsuario` em `SGDP_USUARIOS_SEI.usuario_sei_id`, senão sigla, senão nome do servidor. Empate na chave para e não tenta a próxima. Sem pessoa na SUPLIC, processo aberto só em outra unidade, usuário ausente ou ambíguo → `analista_id` nulo e a linha entra mesmo assim. O histórico guarda `via_analista` (`id_sei`, `sigla`, `nome`, `sem_atribuicao`, `fora_suplic`, `sem_usuario` ou `ambiguo_*`).
8. Insert: `processo`, `status_id` 8 ou 1, `analista_id` quando a pessoa da SUPLIC casa com um usuário, `invalidado = false`, `eventos_json` e histórico `acao = popular_sei_restantes`. Commit dessa linha antes do próximo processo. `SIMULACAO` faz rollback da linha.

Status 1 com `evento_ficha_analise` preenchido esconde o botão **Analisar** na lista do analista.

## API e delay

- Host: se `API_BASE_URL` for `localhost`/`127.0.0.1`, o script usa `https://sgdp.educacao.go.gov.br`.
- Intervalo entre chamadas SEI: constante `DELAY_SEI_SEGUNDOS` no script (hoje `0`).

## Contadores (stdout)

| Contador | Significado |
|----------|-------------|
| `protocolos_suplic` | Retorno de `listar_processos` (únicos) |
| `ja_na_tabela` | Já tinham qualquer `ProcessoLP` — pulados |
| `candidatos` | Sem linha — avaliados |
| `status_8` | Passaram no 2+1 e foram inseridos |
| `status_1` | Não passaram no 2+1 e foram inseridos |
| `erro_sei` | Falha de rede/auth/resposta; a linha não entra |
| `requerimento_preenchido` / `ficha_preenchida` | Chave gravada (ou simulada) |
| `vinculo_preenchido` / `vinculo_null` | Match único de vínculo vs. zero/vários/sem CPF |
| `analista_preenchido` | `analista_id` gravado |
| `sem_atribuicao` | Aberto na SUPLIC, sem `UsuarioAtribuicao` |
| `fora_suplic` | Não está aberto na unidade 12479 |
| `sem_usuario` | Pessoa do SEI sem usuário no portal |
| `ambiguo_id_sei` / `ambiguo_sigla` / `ambiguo_nome` | Mais de um usuário na mesma chave |

## Como rodar

Na raiz do Portal. A flag `SIMULACAO` está no script (hoje `False`). Com `True`, chama SEI e desfaz cada linha:

```text
python app/scripts/licença_premio/popular_processos_lp_restantes_sei.py
```

Para gravar no SQL Server, deixe `SIMULACAO = False`. Conferir linha vigente (status 8 ou 1), as duas chaves de evento e o histórico; ranking inalterado. O segundo run não consulta número que já entrou na tabela.

## Fora de escopo

- Atualizar linha que já existe
- Preencher despacho, certidão CORSET, relatório GEMOS, concessório ou indeferido
- Alterar ranking ou inventar meses/datas de gozo a partir do SEI
- Mudar `sync_processos_sei` / fila Atribuir
- Escrita no SEI
- Status 0 e CSV de rejeitados
