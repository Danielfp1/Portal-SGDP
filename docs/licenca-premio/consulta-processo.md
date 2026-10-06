# Licença Prêmio — Consulta de Processo

**Data:** 08/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

## Contexto

A tela **Consulta de Processo** lista o snapshot SEI da unidade SUPLIC no mesmo visual de [Atribuir Processo](atribuir-processo.md), **incluindo** processos com `situacao = concluido` e status LP Finalizado. Não atribui analista e não sincroniza o SEI. Não substitui Atribuir Processo nem [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md).

## Acesso

| Item | Valor |
|------|-------|
| Card na home | **Consulta de Processo** — ativo só para Desenvolvedor (11) no preview; no lançamento (`LP_LIBERADO_PARA_UNIDADES`) também Atribuidor SUPLIC (3) |
| Rota GET | `/sistema_de_licenca_premio/consulta_processo` |
| Rota POST (listagem) | `/sistema_de_licenca_premio/consulta_processo/listar` |
| Rota POST (link SEI) | `/sistema_de_licenca_premio/get_link_processo` |
| API SGDP | `POST /api/sistema_de_licenca_premio/consulta_processo` |
| Template | `app/templates/sistema_de_licenca_premio/home/consulta_processo.html` |
| Nível-alvo | Atribuidor SUPLIC (3) + 11 |
| Quem acessa hoje | Só Desenvolvedor (11) |

Gate do Portal: piso `@acesso_requerido(..., "Usuário")` + `acesso_exclusivo_lp(USUARIO_LP_ATRIBUIDOR_SUPLIC)`.

## Fonte da listagem

Mesma query de Atribuir Processo (`ProcessosSEI` da SUPLIC, data mais recente, uma linha por processo, outerjoin `ProcessoLP` vigente), **sem** o filtro que omite `situacao = concluido`.

## Filtros (servidor)

Iguais aos de Atribuir Processo:

| Controle | Payload | Valores |
|----------|---------|---------|
| Atribuição | `filtro_atribuicao` | `todos` (padrão), `atribuidos`, `sem_atribuicao` |
| Status | `filtro_status` | `todos` (padrão), id de `ProcessoLpStatus`, `sem_status` |
| Número do processo | `numero_processo` | igualdade exata (só dígitos) |

## Tabela

Colunas, nesta ordem: Data Autuação, Data Envio, Assunto, Processo, Status, **Servidor**, CPF, Marcadores, Observação, Atribuição.

**Servidor** e **CPF** são o vínculo do cálculo: `ProcessoLP.vinculo_id` vigente; se for nulo, o de `RegistroInteressados`. Sem vínculo, a coluna mostra o texto do SEI e o CPF fica vazio.

A coluna Atribuição mostra o nome (`atribuicao_nome`); sem select e sem OK. Clique no número do processo abre o SEI (`get_link_processo` + `window.open`). Sem botão Atualizar do SEI.

## Relacionado

- [Atribuir Processo](atribuir-processo.md)
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
