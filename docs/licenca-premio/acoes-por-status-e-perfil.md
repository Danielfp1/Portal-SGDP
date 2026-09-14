# Licença Prêmio — Ações por status e perfil

**Data:** 14/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

A coluna **Ação** da listagem é decidida pela API (`acoes[]` por linha). O JS só desenha o que veio no payload. Clique nas rotas atuais; a API **revalida** perfil + status + eventos (esconder o botão não é segurança).

Cards da home: esta tela é card ativo para qualquer perfil LP. Os demais cards continuam em Jinja (`acesso_exclusivo_lp`). A tabela em `processos_atribuidos_a_mim.html` é preenchida por `fetch` JSON — Jinja não vê as linhas.

## Princípios

- Um botão por vez (nesta entrega, `acoes` tem 0 ou 1 item).
- A API decide; o JS mapeia `id` → classe CSS / `dataset` / texto.
- O clique revalida no servidor.
- Desenvolvedor (11) vê as ações do perfil **dono** daquele status.

## Matriz (implementado vs previsto)

| status_id | Status | Perfil dono | Sequência prevista | Nesta entrega |
|-----------|--------|-------------|--------------------|---------------|
| 1 | Análise SUPLIC | SUPLIC 2 e 3 | Analisar → Recalcular (página) → Elaborar despacho → Assinar despacho → Encaminhar | sim |
| 2 | Análise CORSET | CORSET 5 | Verificar PAD → Gerar certidão → Encaminhar GEMOS (4) ou SUPLIC (3) | não |
| 3 | Consta PAD | (definir na entrega CORSET/SUPLIC) | — | não |
| 4 | Análise GEMOS | GEMOS 8 | Gerar despacho + anexo MDL → Encaminhar SUPLIC | só `gerar_relatorio_de_modulacao` (PDF) |
| 5 | Ficha de análise | SUPLIC | Análise (ficha + Emitir PDF + Enviar ao SEI) | sim |
| 6–7 | Secretária / Indeferido | — | — | não |
| 8 | Despacho Concessório | SUPLIC | Validar `eventos_json` → pedir eventos faltantes → Gerar despacho concessório → Encaminhar SGDP | previsto |
| 9–10 | RH NET / Despacho Conclusivo | SGDP 10 | Lançar RH NET, print, anexo, despacho conclusivo | não |
| 11 | Finalizado | — | sem ação | — |

Status 3, 6 e 7 sem sequência fechada — TBD na entrega correspondente.

## Listagem

A tela **Processos Atribuídos a Mim** é acessível a qualquer perfil do sistema 48 e filtra `analista_id` = caller. A coluna Ação varia pelo resolver. Filas CORSET/GEMOS/SGDP (por `status_id` da unidade, não “a mim”) ficam fora desta entrega.

Sem `acoes` (ou lista vazia) → coluna mostra `—`.

## Payload

Cada row da listagem inclui `acoes`:

```json
"acoes": [
  { "id": "assinar_despacho", "rotulo": "Assinar despacho" }
]
```

IDs estáveis (JS e rotas POST usam o `id`; o rótulo é só UI):

- `analisar`
- `assinar_despacho`
- `encaminhar`
- `gerar_ficha`
- `gerar_relatorio_de_modulacao`

Campos já existentes na row (`evento_despacho_suplic`, `despacho_assinado`, `link_documento`) permanecem para o handler.

## Status 1 (implementado)

SUPLIC (2, 3) ou Desenvolvedor (11):

| Condição | `id` | Rótulo |
|----------|------|--------|
| sem `evento_despacho_suplic` (com ou sem `vinculo_id`) | `analisar` | Analisar |
| com evento e documento **não** assinado | `assinar_despacho` | Assinar despacho |
| com evento e documento **assinado** | `encaminhar` | Encaminhar |

**Elaborar despacho** não aparece na coluna. Depois do vínculo, o botão fica na [página Análise](ficha-de-analise.md).

Demais perfis e demais status → `[]`.

Resolver na API: `resolver_acoes_processo_lp` em `acoes_processo_lp.py`. Clique: [processos-atribuidos-a-mim.md](processos-atribuidos-a-mim.md) e [encaminhar-processo-suplic.md](encaminhar-processo-suplic.md).

## Status 5 (implementado)

SUPLIC (2, 3) ou Desenvolvedor (11):

| Condição | `id` | Rótulo |
|----------|------|--------|
| sem `evento_ficha_analise` e com `vinculo_id` | `gerar_ficha` | Analisar |
| com `evento_ficha_analise` | — | coluna `—` |

Clique em **Analisar** (status 1 ou 5) abre [ficha-de-analise.md](ficha-de-analise.md). No status 1: `processo`, `cpf` e `vinculo_id` se a row tiver. Sem vínculo, a página pede o servidor. **Recalcular** e **Elaborar despacho** só no status 1, na própria página. Cards da ficha, **Emitir PDF** e **Enviar ao SEI** só no status 5.

## Status 4 (implementado — só PDF)

GEMOS (8) ou Desenvolvedor (11):

| Condição | `id` | Rótulo |
|----------|------|--------|
| sem `evento_anexo_gemos` e com `vinculo_id` | `gerar_relatorio_de_modulacao` | Gerar relatório de modulação |
| com `evento_anexo_gemos` | — | coluna `—` |

Clique abre [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md) (`vinculo_id` + `processo`). Despacho de resposta à Regional e Encaminhar SUPLIC ficam para a próxima entrega GEMOS.

## Status 8 (previsto)

Antes de gerar o **Despacho Concessório**, a API confere `eventos_json`. Chaves mínimas: `evento_requerimento` e `evento_ficha_analise`. Se alguma estiver nula, o Portal pede os números ao analista (modal/aviso, sem `alert()`), valida com `validar_evento_documento` e grava no JSON. Sem esses eventos o despacho não é gerado.

## Fora de escopo

Botões e rotas de CORSET, RH NET, despacho GEMOS e Encaminhar SUPLIC no status 4. O concessório entra na entrega do status 8 (validação de eventos + geração). Certidão continua no fluxo atual até a entrega CORSET.
