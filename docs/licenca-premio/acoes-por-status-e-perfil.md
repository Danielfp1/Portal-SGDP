# Licença Prêmio — Ações por status e perfil

**Data:** 22/09/2026  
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
| 6 | Análise Secretária | Secretária 9 | Fila própria: **Analisar** → PDF da ficha → Favorável (8) ou Desfavorável (7) | sim |
| 7 | Indeferido | SUPLIC 2 e 3 | Elaborar despacho → Assinar despacho → Encaminhar SUCA | sim |
| 8 | Despacho Concessório | SUPLIC | Validar `eventos_json` → pedir eventos faltantes → Gerar despacho concessório → Assinar → Encaminhar SGDP | sim |
| 9–10 | RH NET / Despacho Conclusivo | SGDP 10 | Lançar RH NET, print, anexo, despacho conclusivo | não |
| 11 | Finalizado | — | sem ação | — |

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

Campos já existentes na row (`evento_despacho_suplic`, `evento_para_assinar`, `despacho_assinado`, `link_documento`) permanecem para o handler. **Assinar despacho** usa `evento_para_assinar` se vier; senão `evento_despacho_suplic`.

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

Clique em **Analisar** (status 1 ou 5) abre [ficha-de-analise.md](ficha-de-analise.md). No status 1: `processo`, `cpf` e `vinculo_id` se a row tiver. Sem vínculo, a página pede o servidor. Com vínculo já gravado, **Não é esse vínculo ou servidor?** abre a busca; a troca é no `change` (`associar_vinculo`). **Recalcular** e a coluna **Confirmar** no status 1 e na ficha sem processo (card da home, sem query). No status 5 os dois ficam ocultos. **Elaborar despacho** no status 1, 7 e 8 (rótulo **Gerar despacho concessório** no 8), na própria página. Cards da ficha, **Emitir PDF** e **Enviar ao SEI** no status 5. Na ficha sem processo: cards e **Emitir PDF**, sem **Enviar ao SEI** e sem **Elaborar despacho**.

## Status 4 (implementado — só PDF)

GEMOS (8) ou Desenvolvedor (11):

| Condição | `id` | Rótulo |
|----------|------|--------|
| sem `evento_anexo_gemos` e com `vinculo_id` | `gerar_relatorio_de_modulacao` | Gerar relatório de modulação |
| com `evento_anexo_gemos` | — | coluna `—` |

Clique abre [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md) (`vinculo_id` + `processo`). Despacho de resposta à Regional e Encaminhar SUPLIC ficam para a próxima entrega GEMOS.

## Status 6 (implementado)

Fila **Análise do Superintendente**, fora de Processos Atribuídos a Mim. Não usa `acoes[]`. Quem tem vínculo de superintendente na SGDP registra o parecer, em qualquer nível de acesso do LP. O Desenvolvedor (11) sem esse vínculo só visualiza. Não depende de `LP_LIBERADO_PARA_UNIDADES`.

**Analisar** abre a página com o PDF da ficha (campos já gravados). **Favorável** grava `status_id` 8 e histórico `parecer_favoravel`. **Desfavorável** grava `status_id` 7 e histórico `parecer_desfavoravel`. `analista_id` não muda. Nada entra no SEI. Sem `vinculo_id`, a página avisa e os dois botões ficam desabilitados. Detalhe: [analise-superintendente.md](analise-superintendente.md).

## Status 7 (implementado)

SUPLIC (2, 3) ou Desenvolvedor (11):

| Condição | `id` | Rótulo |
|----------|------|--------|
| sem `evento_despacho_indeferido` (com ou sem `vinculo_id`) | `analisar` | Elaborar despacho |
| com evento e documento **não** assinado | `assinar_despacho` | Assinar despacho |
| com evento e documento **assinado** | `encaminhar` | Encaminhar |

Clique em **Elaborar despacho** abre a [página Análise](ficha-de-analise.md). Sem vínculo, a página pede o servidor. Encaminhar: SUPLIC `12479` → SUCA `6627`; `status_id` → 11 (Finalizado). CRE por processo fica fora desta entrega.

## Status 8 (implementado)

SUPLIC (2, 3) ou Desenvolvedor (11):

| Condição | `id` | Rótulo |
|----------|------|--------|
| sem `evento_despacho_concessorio` (com ou sem `vinculo_id`) | `analisar` | Gerar despacho concessório |
| com evento e documento **não** assinado | `assinar_despacho` | Assinar despacho |
| com evento e documento **assinado** | `encaminhar` | Encaminhar |

Antes de incluir o **Despacho Concessório** no SEI, a API confere `eventos_json`. Chaves mínimas: `evento_requerimento` e `evento_ficha_analise`. Concessório de prorrogação também exige o número do concessório anterior (outro processo). Se requerimento ou ficha já estiverem no JSON, o modal só mostra o link; se faltarem, pede o número deste processo. O concessório anterior é sempre digitado (sem listar documentos deste processo) e a validação não exige pertencimento a este processo. Sem esses eventos o despacho não é gerado. Encaminhar: SUPLIC `12479` → SGDP `15916`; `status_id` → 9 (RH NET). Destino Gabinete (professor) fica fora desta entrega.

## Fora de escopo

Botões e rotas de CORSET, RH NET, despacho GEMOS e Encaminhar SUPLIC no status 4. Destino Gabinete no concessório de professor e CRE no indeferido. Passagem do status 5 para o 6. Certidão continua no fluxo atual até a entrega CORSET.
