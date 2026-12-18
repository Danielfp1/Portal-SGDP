# Licença Prêmio — Atribuir Processo

**Data:** 08/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

## Contexto

A tela **Atribuir Processo** lista o snapshot SEI da unidade SUPLIC e permite atribuir o processo a um analista (SOAP SEI + upsert em `ProcessoLP`). Papéis e quem pode atribuir a quem estão em [atribuicao-por-perfil.md](atribuicao-por-perfil.md). Esta spec descreve a tela, a listagem e o filtro de status.

## Acesso

| Item | Valor |
|------|-------|
| Card na home | **Atribuir Processo** — ativo para Atribuidor SUPLIC (3) e Desenvolvedor (11) (`LP_LIBERADO_PARA_UNIDADES = True`) |
| Gate Portal | Piso `@acesso_requerido(..., "Usuário")` + `acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC)` |
| Card na home | **Atribuir Processo** — ativo para Atribuidor SUPLIC (3) e Desenvolvedor (11) (`LP_LIBERADO_PARA_UNIDADES = True`) |
| Gate Portal | Piso `@acesso_requerido(..., "Usuário")` + `acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC)` |
| Rota GET | `/sistema_de_licenca_premio/atribuir_processo` |
| Rota POST (listagem) | `/sistema_de_licenca_premio/atribuir_processo/listar` |
| Rota POST (atribuir) | `/sistema_de_licenca_premio/atribuir_processo/atribuir` |
| Rota POST (não é LP) | `/sistema_de_licenca_premio/atribuir_processo/marcar_nao_lp` |
| Rota POST (link SEI) | `/sistema_de_licenca_premio/get_link_processo` |
| API SGDP (listagem) | `POST /api/sistema_de_licenca_premio/listar_processos_atribuicao` |
| API SGDP (atribuir) | `POST /api/sistema_de_licenca_premio/atribuir_processo` |
| API SGDP (não é LP) | `POST /api/sistema_de_licenca_premio/marcar_nao_lp` |
| Template | `app/templates/sistema_de_licenca_premio/home/atribuir_processo.html` |

## Fonte da listagem

A lista **não** parte de `ProcessoLP`. Continua no snapshot SEI da SUPLIC (`ProcessosSEI`, unidade `SEDUC/SUPLIC-12479`, data mais recente, uma linha por processo, exclui `concluido`). Só entram processos cujo `tipo` (assunto SEI / `TipoProcedimento.Nome`) é `Licença Premio` (grafia do SEI), com match normalizado (hífen vs espaço e maiúsculas/minúsculas); tipo nulo ou vazio fica de fora. O `max(id)` é calculado só entre as linhas dessa data: um id maior de uma carga anterior não entra.

O status vem de outerjoin com `SGDP_SISTEMA_LP_PROCESSOS` vigente (`invalidado = false`, `max(id)` por número de processo) e `SGDP_SISTEMA_LP_PROCESSOS_STATUS`. Sem linha vigente, `status_id` e `status` ficam nulos; a coluna mostra **—**. O join não duplica a linha SEI.

Número com **qualquer** linha `status_id = 0` (Não é LP), mesmo `invalidado = true`, **não entra** na lista. O select de status **não** oferece o id 0 nem o 13 (Perda de objeto). Se a linha vigente (maior `id`, `invalidado` falso) está em 13, o número sai desta lista. O id 12 (Finalizado Indeferido) entra no select depois do seed `app/scripts/licença_premio/seed_status_nao_lp_e_finalizado_indeferido.sql`. Encaminhar indeferido continua gravando o status 11.

## Filtros (combinam entre si)

| Controle | Payload | Valores |
|----------|---------|---------|
| Atribuição | `filtro_atribuicao` | `todos` (padrão), `atribuidos`, `sem_atribuicao` — coluna `ProcessosSEI.atribuicao` |
| Status | `filtro_status` | `todos` (padrão), id numérico de `ProcessoLpStatus`, `sem_status` (sem ProcessoLP vigente) |
| Coordenação | `filtro_cre` | `todos` (padrão) ou id de `SGDP_COORDENACOES_REGIONAIS` |
| Unidade | `filtro_unidade` | `todos` (padrão) ou id de `SGDP_UNIDADES` |
| Número do processo | `numero_processo` | trecho dos dígitos; não exige o número inteiro |

O select de status é preenchido com `status_opcoes` da API (`id` + `status`, ordem por `id`, **sem** o id 0), mais **Todos** e **Sem status LP**. Status e número do processo **não** mostram contador no rótulo.

Coordenação e Unidade ficam na barra, depois de Status e antes do número. Os dois nascem em **Todos**. Valor ausente, vazio ou não numérico vira `todos`. A lotação da linha é a unidade da modulação do vínculo da coluna Servidor (ativa com `data_retirada` nula ou posterior a hoje e `data_inicio` mais recente; sem ativa, a de `data_retirada` mais recente; data nula perde para data preenchida; empate no maior `Modulacao.id`). Coordenação é `Unidade.coordenacao_regional_id`. O rótulo da unidade é `nome_folha`, inclusive unidade que não é escola. Sem vínculo, sem modulação ou sem unidade, a linha não tem lotação.

Atribuição, Coordenação e Unidade mostram `Nome (N)` e `Todos (N)`. O `N` é o `total` da opção; no Todos de coordenação e de unidade, vêm `total_cre` e `total_unidade`. Sem `total`, o rótulo usa `0`. Opção com zero continua selecionável.

O `N` é facetado: quantas linhas a tabela teria se aquela opção fosse escolhida, mantendo os outros filtros e soltando só a dimensão daquele select. A base `W` aplica número e status (e omite concluídos). Atribuição usa número + status + coordenação + unidade. Coordenação usa número + status + atribuição (solta coordenação e unidade). Unidade usa número + status + atribuição + coordenação. Uma coordenação pode aparecer com `(0)` quando a atribuição atual não deixa linha nela.

`atribuicao_opcoes` (`id`, `total`), `cre_opcoes` (`id`, `nome`, `total`) e `unidade_opcoes` (`id`, `nome`, `cre_id`, `total`) saem da lotação de `W`, ordenadas pelo nome. Linha sem lotação não entra no catálogo de coordenação/unidade. O cliente guarda `unidade_opcoes` inteira: com Coordenação em Todos, o select de unidade lista todas; com uma coordenação, só as daquele `cre_id`. Trocar a coordenação e a unidade escolhida não pertencer a ela devolve a unidade para Todos e a listagem mostra todas as unidades da coordenação nova. Se, ao recarregar, a coordenação ou a unidade sumir das opções, o select volta para Todos. Mudar Coordenação ou Unidade dispara a listagem no `change`.
Atribuição, Coordenação e Unidade mostram `Nome (N)` e `Todos (N)`. O `N` é o `total` da opção; no Todos de coordenação e de unidade, vêm `total_cre` e `total_unidade`. Sem `total`, o rótulo usa `0`. Opção com zero continua selecionável.

O `N` é facetado: quantas linhas a tabela teria se aquela opção fosse escolhida, mantendo os outros filtros e soltando só a dimensão daquele select. A base `W` aplica número e status (e omite concluídos). Atribuição usa número + status + coordenação + unidade. Coordenação usa número + status + atribuição (solta coordenação e unidade). Unidade usa número + status + atribuição + coordenação. Uma coordenação pode aparecer com `(0)` quando a atribuição atual não deixa linha nela.

`atribuicao_opcoes` (`id`, `total`), `cre_opcoes` (`id`, `nome`, `total`) e `unidade_opcoes` (`id`, `nome`, `cre_id`, `total`) saem da lotação de `W`, ordenadas pelo nome. Linha sem lotação não entra no catálogo de coordenação/unidade. O cliente guarda `unidade_opcoes` inteira: com Coordenação em Todos, o select de unidade lista todas; com uma coordenação, só as daquele `cre_id`. Trocar a coordenação e a unidade escolhida não pertencer a ela devolve a unidade para Todos e a listagem mostra todas as unidades da coordenação nova. Se, ao recarregar, a coordenação ou a unidade sumir das opções, o select volta para Todos. Mudar Coordenação ou Unidade dispara a listagem no `change`.

O corte de atribuição e lotação acontece depois de montar as linhas e depois da posição do ranking. Coordenação sozinha mantém toda unidade daquela coordenação. Unidade sozinha mantém aquela unidade. Os dois juntos exigem a unidade dentro da coordenação. Com qualquer um dos dois diferente de Todos, linha sem lotação sai. A coluna Posição não renumera. A linha da resposta não ganha campo de coordenação nem de unidade. A tabela não ganha coluna.
O corte de atribuição e lotação acontece depois de montar as linhas e depois da posição do ranking. Coordenação sozinha mantém toda unidade daquela coordenação. Unidade sozinha mantém aquela unidade. Os dois juntos exigem a unidade dentro da coordenação. Com qualquer um dos dois diferente de Todos, linha sem lotação sai. A coluna Posição não renumera. A linha da resposta não ganha campo de coordenação nem de unidade. A tabela não ganha coluna.

**Atualizar**, na barra de filtros, recarrega a página. **Atualizar do SEI** continua o sync da unidade.

## Tabela

Colunas, nesta ordem: Data Autuação, Data Envio, Processo, **Status**, **Posição**, **Servidor**, CPF, Marcadores, Observação, Atribuição. Datas, processo, CPF e posição ficam centralizados. O restante da linha e do cabeçalho fica à esquerda. O mesmo alinhamento vale para Consulta de Processo, Processos Atribuídos a Mim, Análise Final, Despachos Concessórios e Análise SGDP. O número do processo fica numa linha, com o ícone de abrir no SEI. Servidor e Observação recebem o espaço da antiga coluna Assunto, na proporção 18 para 14.

Com o menu lateral fixo, esta listagem e as de Consulta de Processo, Processos Atribuídos a Mim, Análise Final, Despachos Concessórios, Análise SGDP e Automações ocupam a área ao lado da barra. Com o menu oculto, ou abaixo de 992px, ocupam a largura da janela. O miolo continua limitado a 2000px.

**Posição** é o `posicao_rank`: a ordem de pontos do ranking do painel (sem filtro de cargo, CRE, sexo ou ano), numerada de novo só entre os vínculos que têm processo no snapshot atual da unidade, incluindo concluídos (`1`, `2`, `3`). O vínculo da linha é o do `ProcessoLP` vigente; se for nulo, o de `RegistroInteressados`. O mesmo vínculo em mais de um processo mostra o mesmo número. Sem vínculo, ou vínculo fora desse ranking (usufruto total, aposentado ou sem `RankingLP`), a célula mostra **—**. Filtro de status, atribuição, número, CRE ou unidade não altera o número de quem permanece na tabela. O clique no cabeçalho alterna a ordem da lista inteira: crescente (`1, 2, 3…`, traço no fim) e decrescente (maior número primeiro, traço no fim).

Com número e `criterios_posicao`, o número fica com sublinhado pontilhado. O hover abre o balão alinhado à esquerda. O título `Critérios desta posição` fica acima da lista. Cada critério e a frase `Tempo de serviço e idade` são itens de lista. Sem critério, o balão mostra o título e essa frase. Sem o objeto, o número aparece sem sublinhado e sem balão. O traço não ganha os dois. O script do balão é `app/templates/sistema_de_licenca_premio/home/_dica_posicao.html`.

**Servidor** e **CPF** saem desse mesmo vínculo. Sem vínculo, a coluna mostra o texto do SEI e o CPF fica vazio. O sync não reescreve essa coluna. O número do processo continua abrindo o SEI. Esta tela não tem histórico.

O select de pessoa usa `usuario_id` como valor; opções sem `usuario_id` ou sem `id_sei` ficam desabilitadas. O botão **OK** chama o proxy de atribuição e recarrega a listagem. Na mesma célula, a linha **sem** `ProcessoLP` vigente (`status_id` nulo) mostra **Não é LP**. O clique abre um modal; confirmar chama `POST /atribuir_processo/marcar_nao_lp` (`{ "processo": "<número>" }`). O BFF grava flash `success` ou `error` e devolve `"reload": true`. A API insere `ProcessoLP` com `status_id = 0`, `invalidado = true`, `analista_id` nulo e histórico `acao = marcar_nao_lp`. Não sobrescreve vigente 1–11. Processo que já tem vigente não mostra o botão. Na Consulta de Processo, o mesmo efeito sai do modal de edição, em `POST /consulta_processo/marcar_nao_lp`, sobre a linha vigente. Para desfazer, apague a linha status 0: o número pode voltar ao popular e a esta lista se o tipo no SEI for `Licença Premio`. Clique no número do processo abre o SEI (`POST /get_link_processo` + `window.open(link)` / flash em erro). O toast de copiar permanece no código, comentado.

## Resposta da API (trecho)

```json
{
  "status": "success",
  "total": 2,
  "status_opcoes": [
    { "id": 1, "status": "Análise SUPLIC" }
  ],
  "atribuicao_opcoes": [
    { "id": "todos", "total": 2 },
    { "id": "atribuidos", "total": 1 },
    { "id": "sem_atribuicao", "total": 1 }
  ],
  "atribuicao_opcoes": [
    { "id": "todos", "total": 2 },
    { "id": "atribuidos", "total": 1 },
    { "id": "sem_atribuicao", "total": 1 }
  ],
  "cre_opcoes": [
    { "id": 10, "nome": "CRE Goiânia", "total": 2 }
    { "id": 10, "nome": "CRE Goiânia", "total": 2 }
  ],
  "unidade_opcoes": [
    { "id": 20, "nome": "EE Exemplo", "cre_id": 10, "total": 1 }
    { "id": 20, "nome": "EE Exemplo", "cre_id": 10, "total": 1 }
  ],
  "total_cre": 2,
  "total_unidade": 1,
  "total_cre": 2,
  "total_unidade": 1,
  "rows": [
    {
      "processo": "000012345678901",
      "status_id": 1,
      "status": "Análise SUPLIC",
      "posicao_rank": 12,
      "criterios_posicao": {
        "titulo": "Critérios desta posição",
        "itens": ["Nunca usufruiu LP"],
        "vazio": null,
        "ordenacao": "Tempo de serviço e idade"
      },
      "atribuicao": "12345"
    },
    {
      "processo": "000012345678902",
      "status_id": null,
      "status": null,
      "posicao_rank": null,
      "criterios_posicao": null,
      "atribuicao": ""
    }
  ]
}
```

`status_opcoes` vem mesmo quando não há snapshot SEI (lista vazia).

## Relatório depois do Atualizar do SEI

O botão **Atualizar** ao lado só recarrega a página. **Atualizar do SEI** segue o sync. Número com linha status 0 sai antes do lote. No fim, se `reconciliacao` tiver `criados`, `reabrir` ou `fechar`, abre um modal. Os subtítulos são **Incluídos**, **Saiu da unidade** e **Reabrir o processo no sistema**. Embaixo deste último: "Estes processos continuam abertos no SEI." O número abre o SEI, no mesmo clique da tabela. Cada linha mostra o analista. Em Reabrir, o nome é o da linha atual, mesmo quando o select fica vazio, e o select escolhe quem recebe o ciclo novo. `criados` informa o nome, ou pendente sem analista no SGDP. `fechar` oferece Deferido, Indeferido, Manter e **Não é processo de Licença-Prêmio**. Este último é `btn-outline-danger` e abre o Alerta. Cancelar não chama a API. Confirmar manda `acao` `fechar` e `decisao` `nao_lp`. **Reabrir** não ganha esse botão. `reabrir` pede Retificação ou Prorrogação. A coluna **Observação** desta tela continua o texto do snapshot SEI, sem o lápis. O POST é `/sistema_de_licenca_premio/aplicar_reconciliacao`. Erro da linha fica no modal. Quando as perguntas pedidas terminam, ou ao fechar o modal, a listagem recarrega. Fechar sem responder, ou Manter, faz a mesma pergunta voltar no próximo sync.

## Relacionado

- [Restrição de atribuição por perfil](atribuicao-por-perfil.md)
- [Consulta de Processo](consulta-processo.md)
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
