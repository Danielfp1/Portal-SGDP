# Licença Prêmio — Atribuir Processo

**Data:** 08/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

## Contexto

A tela **Atribuir Processo** lista o snapshot SEI da unidade SUPLIC e permite atribuir o processo a um analista (SOAP SEI + upsert em `ProcessoLP`). Papéis e quem pode atribuir a quem estão em [atribuicao-por-perfil.md](atribuicao-por-perfil.md). Esta spec descreve a tela, a listagem e o filtro de status.

## Acesso

| Item | Valor |
|------|-------|
| Card na home | **Atribuir Processo** — ativo só para Desenvolvedor (11) até o lançamento; alvo Atribuidor SUPLIC (3) |
| Rota GET | `/sistema_de_licenca_premio/atribuir_processo` |
| Rota POST (listagem) | `/sistema_de_licenca_premio/atribuir_processo/listar` |
| Rota POST (atribuir) | `/sistema_de_licenca_premio/atribuir_processo/atribuir` |
| Rota POST (link SEI) | `/sistema_de_licenca_premio/get_link_processo` |
| API SGDP (listagem) | `POST /api/sistema_de_licenca_premio/listar_processos_atribuicao` |
| API SGDP (atribuir) | `POST /api/sistema_de_licenca_premio/atribuir_processo` |
| Template | `app/templates/sistema_de_licenca_premio/home/atribuir_processo.html` |

## Fonte da listagem

A lista **não** parte de `ProcessoLP`. Continua no snapshot SEI da SUPLIC (`ProcessosSEI`, unidade `SEDUC/SUPLIC-12479`, data mais recente, uma linha por processo, exclui `concluido`). Só entram processos cujo `tipo` (assunto SEI / `TipoProcedimento.Nome`) é `Licença Premio` (grafia do SEI), com match normalizado (hífen vs espaço e maiúsculas/minúsculas); tipo nulo ou vazio fica de fora. O `max(id)` é calculado só entre as linhas dessa data: um id maior de uma carga anterior não entra.

O status vem de outerjoin com `SGDP_SISTEMA_LP_PROCESSOS` vigente (`invalidado = false`, `max(id)` por número de processo) e `SGDP_SISTEMA_LP_PROCESSOS_STATUS`. Sem linha vigente, `status_id` e `status` ficam nulos; a coluna mostra **—**. O join não duplica a linha SEI.

## Filtros (combinam entre si)

| Controle | Payload | Valores |
|----------|---------|---------|
| Atribuição | `filtro_atribuicao` | `todos` (padrão), `atribuidos`, `sem_atribuicao` — coluna `ProcessosSEI.atribuicao` |
| Status | `filtro_status` | `todos` (padrão), id numérico de `ProcessoLpStatus`, `sem_status` (sem ProcessoLP vigente) |
| Número do processo | `numero_processo` | igualdade exata (só dígitos, sem LIKE) |

O select de status é preenchido com `status_opcoes` da API (`id` + `status`, ordem por `id`), mais **Todos** e **Sem status LP**.

**Atualizar**, na barra de filtros, recarrega a página. **Atualizar do SEI** continua o sync da unidade.

## Tabela

Colunas, nesta ordem: Data Autuação, Data Envio, Assunto, Processo, **Status**, **Posição**, **Servidor**, CPF, Marcadores, Observação, Atribuição.

**Posição** é o `posicao_rank`: a ordem de pontos do ranking do painel (sem filtro de cargo, CRE, sexo ou ano), numerada de novo só entre os vínculos que têm processo no snapshot atual da unidade, incluindo concluídos (`1`, `2`, `3`). O vínculo da linha é o do `ProcessoLP` vigente; se for nulo, o de `RegistroInteressados`. O mesmo vínculo em mais de um processo mostra o mesmo número. Sem vínculo, ou vínculo fora desse ranking (usufruto total, aposentado ou sem `RankingLP`), a célula mostra **—**. Filtro de status, atribuição ou número não altera o número de quem permanece na tabela. O clique no cabeçalho alterna a ordem da lista inteira: crescente (`1, 2, 3…`, traço no fim) e decrescente (maior número primeiro, traço no fim).

**Servidor** e **CPF** saem desse mesmo vínculo. Sem vínculo, a coluna mostra o texto do SEI e o CPF fica vazio. O sync não reescreve essa coluna. O número do processo continua abrindo o SEI. Esta tela não tem histórico.

O select de pessoa usa `usuario_id` como valor; opções sem `usuario_id` ou sem `id_sei` ficam desabilitadas. O botão **OK** chama o proxy de atribuição e recarrega a listagem. Clique no número do processo abre o SEI (`POST /get_link_processo` + `window.open(link)` / flash em erro). O toast de copiar permanece no código, comentado.

## Resposta da API (trecho)

```json
{
  "status": "success",
  "total": 2,
  "status_opcoes": [
    { "id": 1, "status": "Análise SUPLIC" }
  ],
  "rows": [
    {
      "processo": "000012345678901",
      "status_id": 1,
      "status": "Análise SUPLIC",
      "posicao_rank": 12,
      "atribuicao": "12345"
    },
    {
      "processo": "000012345678902",
      "status_id": null,
      "status": null,
      "posicao_rank": null,
      "atribuicao": ""
    }
  ]
}
```

`status_opcoes` vem mesmo quando não há snapshot SEI (lista vazia).

## Relacionado

- [Restrição de atribuição por perfil](atribuicao-por-perfil.md)
- [Consulta de Processo](consulta-processo.md)
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
