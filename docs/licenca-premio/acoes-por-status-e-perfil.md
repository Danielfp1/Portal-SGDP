# Licença Prêmio — Ações por status e perfil

**Data:** 22/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

A coluna **Ação** da listagem é decidida pela API (`acoes[]` por linha). O JS só desenha o que veio no payload. Clique nas rotas atuais; a API **revalida** perfil + status + eventos (esconder o botão não é segurança).

Cards da home: **Processos Atribuídos a Mim** aparece para 2, 3, 6, 8 e 11 (`acesso_processos_atribuidos_a_mim_lp`). Os demais cards usam helpers na `home_page` (mapa em [atribuicao-por-perfil.md](atribuicao-por-perfil.md)). A tabela em `processos_atribuidos_a_mim.html` é preenchida por `fetch` JSON — Jinja não vê as linhas.
Cards da home: **Processos Atribuídos a Mim** aparece para 2, 3, 6, 8 e 11 (`acesso_processos_atribuidos_a_mim_lp`). Os demais cards usam helpers na `home_page` (mapa em [atribuicao-por-perfil.md](atribuicao-por-perfil.md)). A tabela em `processos_atribuidos_a_mim.html` é preenchida por `fetch` JSON — Jinja não vê as linhas.

## Princípios

- Um botão por vez (nesta entrega, `acoes` tem 0 ou 1 item).
- A API decide; o JS mapeia `id` → classe CSS / `dataset` / texto.
- O clique revalida no servidor.
- Desenvolvedor (11) vê as ações do perfil **dono** daquele status.
- Atribuidor SUPLIC (3) e Desenvolvedor (11) executam a ação do próprio perfil mesmo quando `analista_id` é de outra pessoa. A atribuição não muda. O histórico grava quem clicou. Analista SUPLIC (2) e GEMOS (8) continuam só na própria linha.

## Matriz (implementado vs previsto)

| status_id | Status | Perfil dono | Sequência prevista | Nesta entrega |
|-----------|--------|-------------|--------------------|---------------|
| 0 | Não é LP | — | fora do fluxo (CSV do popular ou botão na Atribuir); não aparece na listagem | — |
| 1 | Análise SUPLIC | SUPLIC 2 e 3 | Analisar → Recalcular, ficha e Emitir PDF (página) → Elaborar despacho → Assinar despacho → Encaminhar | sim |
| 2 | Análise CORSET | CORSET 5 | Verificar PAD → Gerar certidão: NADA CONSTA vai ao 6; CONSTA vai ao 3. Sem botão para a GEMOS | não |
| 3 | Consta PAD | (definir na entrega CORSET/SUPLIC) | — | não |
| 4 | Análise GEMOS | GEMOS 8 | Analisar (PDF) → Gerar despacho → Assinar → Encaminhar | Analisar abre a tela; Gerar despacho e Encaminhar só avisam |
| 5 | Ficha de análise | SUPLIC | Gerar ficha de análise (ficha + Emitir PDF; envio no modal). Enviar ao SEI aceito leva ao 6. Com processo e vínculo, Elaborar despacho na página, inclusive Perda de objeto | sim |
| 6 | Análise Final | Analista Final 9 | Fila própria: **Analisar** → PDF da ficha → Favorável (8) ou Desfavorável (7) | sim |
| 7 | Indeferido | SUPLIC 2 e 3 | Elaborar despacho → Assinar despacho → Encaminhar SUCA | sim |
| 8 | Despacho Concessório | SUPLIC | Validar `eventos_json` → Gerar despacho concessório → Incluir no bloco → Aguardando assinatura | sim |
| 9–10 | RH NET / Despacho Conclusivo | SGDP 10 | Lançar RH NET, print, anexo, despacho conclusivo | não |
| 11 | Finalizado | — | sem ação | — |
| 12 | Finalizado Indeferido | — | só lookup no filtro de status; encaminhar indeferido continua no 11 | — |
| 13 | Perda de objeto | — | final; só a Consulta lista a linha; sem assinar nem encaminhar | — |

## Listagem

A tela **Processos Atribuídos a Mim** é acessível a SUPLIC (2 e 3), GEVAN (6), GEMOS (8) e Desenvolvedor (11). Sem `analista_id`, a fila é a do caller. O 3 e o 11 escolhem outra pessoa no select **Atribuído a** e executam a ação do próprio perfil nessa linha. A coluna Ação varia pelo resolver. Filas CORSET/GEMOS/SGDP (por `status_id` da unidade, não “a mim”) ficam fora desta entrega.
A tela **Processos Atribuídos a Mim** é acessível a SUPLIC (2 e 3), GEVAN (6), GEMOS (8) e Desenvolvedor (11). Sem `analista_id`, a fila é a do caller. O 3 e o 11 escolhem outra pessoa no select **Atribuído a** e executam a ação do próprio perfil nessa linha. A coluna Ação varia pelo resolver. Filas CORSET/GEMOS/SGDP (por `status_id` da unidade, não “a mim”) ficam fora desta entrega.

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
- `despacho_indeferido`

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
| sempre | `gerar_ficha` | Gerar ficha de análise |

Clique em **Analisar** (status 1) ou **Gerar ficha de análise** (status 5) abre [ficha-de-analise.md](ficha-de-analise.md). No status 1: `processo`, `cpf` e `vinculo_id` se a row tiver. Sem vínculo, a página pede o servidor. Com vínculo já gravado, **Não é esse vínculo ou servidor?** (botão amarelo com lápis) abre a busca; a troca é no `change` (`associar_vinculo`). Cargo fora da licença não entra nessa escolha. **Recalcular**, a coluna **Confirmar** e **Considerar** editável no status 1, no status 5 e na ficha sem processo (card da home, sem query). **Elaborar despacho** no status 1, 7 e 8 (rótulo **Gerar despacho concessório** no 8), na própria página. Cards da ficha e **Emitir PDF** no status 1 (com vínculo) e no status 5. **Enviar ao SEI** fica no modal do PDF quando há processo. Com ficha já no SEI, o envio confirma a exclusão do documento antigo. Na ficha sem processo: cards e **Emitir PDF**, sem **Enviar ao SEI** e sem **Elaborar despacho**.

## Status 4 (implementado — análise e avisos)
## Status 4 (implementado — análise e avisos)

GEMOS (8) ou Desenvolvedor (11). O acesso à página, ao PDF e ao envio **não** depende de `LP_LIBERADO_PARA_UNIDADES`.
GEMOS (8) ou Desenvolvedor (11). O acesso à página, ao PDF e ao envio **não** depende de `LP_LIBERADO_PARA_UNIDADES`.

| Condição | `id` | Rótulo |
|----------|------|--------|
| sem `evento_anexo_gemos` e com `vinculo_id` | `gerar_relatorio_de_modulacao` | Analisar |
| com anexo e sem `evento_despacho_gemos` | `gerar_despacho` | Gerar despacho |
| com `evento_despacho_gemos` **não** assinado | `assinar_despacho` | Assinar despacho |
| com `evento_despacho_gemos` **assinado** | `encaminhar` | Encaminhar |
| sem `evento_anexo_gemos` e com `vinculo_id` | `gerar_relatorio_de_modulacao` | Analisar |
| com anexo e sem `evento_despacho_gemos` | `gerar_despacho` | Gerar despacho |
| com `evento_despacho_gemos` **não** assinado | `assinar_despacho` | Assinar despacho |
| com `evento_despacho_gemos` **assinado** | `encaminhar` | Encaminhar |

**Analisar** abre a tela do relatório (`vinculo_id` + `processo`). A classe CSS continua `lp-btn-gerar-relatorio-de-modulacao`. **Gerar despacho** abre a mesma tela, com `vinculo_id` no botão, e não abre o modal da SUPLIC. **Assinar despacho** abre o documento de `evento_despacho_gemos`. **Encaminhar** não chama a rota da SUPLIC e avisa que o destino não está definido. A mudança de status fica fora. Detalhe: [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md).
**Analisar** abre a tela do relatório (`vinculo_id` + `processo`). A classe CSS continua `lp-btn-gerar-relatorio-de-modulacao`. **Gerar despacho** abre a mesma tela, com `vinculo_id` no botão, e não abre o modal da SUPLIC. **Assinar despacho** abre o documento de `evento_despacho_gemos`. **Encaminhar** não chama a rota da SUPLIC e avisa que o destino não está definido. A mudança de status fica fora. Detalhe: [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md).

## Status 6 (implementado)

Fila **Análise Final**, fora de Processos Atribuídos a Mim. Não usa `acoes[]`. O Analista Final (9) e o Desenvolvedor (11) registram o parecer. O SGDP (10) abre a fila e a ficha, com Favorável e Desfavorável desabilitados (`acesso_analise_final_lp`: 9, 10 e 11).
Fila **Análise Final**, fora de Processos Atribuídos a Mim. Não usa `acoes[]`. O Analista Final (9) e o Desenvolvedor (11) registram o parecer. O SGDP (10) abre a fila e a ficha, com Favorável e Desfavorável desabilitados (`acesso_analise_final_lp`: 9, 10 e 11).

**Analisar** abre a página com o PDF da ficha (campos já gravados). **Favorável** grava `status_id` 8 e histórico `parecer_favoravel`. **Desfavorável** grava `status_id` 7 e histórico `parecer_desfavoravel`. `analista_id` não muda. Nada entra no SEI. Sem `vinculo_id`, a página avisa e os dois botões ficam desabilitados. Detalhe: [analise-final.md](analise-final.md).

## Status 7 (implementado)

SUPLIC (2, 3) ou Desenvolvedor (11):

| Condição | `id` | Rótulo |
|----------|------|--------|
| sem `evento_despacho_indeferido` (com ou sem `vinculo_id`) | `despacho_indeferido` | Despacho de Indeferição |
| com evento e documento **não** assinado | `assinar_despacho` | Assinar despacho |
| com evento e documento **assinado** | `encaminhar` | Encaminhar |

Classe CSS da 1ª ação: `btn-despacho-indeferido`. Clique nesta entrega: `alert("INDEFERIDO")` (stub; fluxo real fica para depois). Assinar e Encaminhar seguem iguais. Encaminhar: SUPLIC `12479` → SUCA `6627`; `status_id` → 11 (Finalizado). CRE por processo fica fora desta entrega.

## Status 8 (implementado)

SUPLIC (2, 3) ou Desenvolvedor (11). A coluna olha `eventos_json.bloco_despacho_concessorio`, não o número do documento. Na prorrogação, `evento_despacho_concessorio` pode guardar o concessório anterior antes de gerar; isso não troca o botão.

| Condição | `id` | Rótulo | Clique |
|----------|------|--------|--------|
| chave ausente | `analisar` | Gerar despacho concessório | Abre a ficha |
| `pendente` | `incluir_no_bloco` | Incluir no bloco | Modal só com o select do bloco |
| id de um dos quatro blocos | `aguardando_assinatura` | Aguardando assinatura | Texto, sem botão |

Não há **Assinar despacho** nem **Encaminhar** neste status, mesmo com o documento assinado. A assinatura é no bloco do SEI.

Antes de incluir o **Despacho Concessório** no SEI, a API confere `eventos_json`. Chaves mínimas: `evento_requerimento` e `evento_ficha_analise`. Concessório de prorrogação também exige o número do concessório anterior (outro processo). Se requerimento ou ficha já estiverem no JSON, o modal só mostra o link; se faltarem, pede o número deste processo. O concessório anterior é sempre digitado (sem listar documentos deste processo) e a validação não exige pertencimento a este processo. Sem esses eventos o despacho não é gerado. O número do documento e `bloco_despacho_concessorio=pendente` gravam no mesmo commit. O id do bloco grava só se a inclusão no bloco der certo. Destino Gabinete (professor) fica fora desta entrega.

## Fora de escopo

Botões e rotas de CORSET, RH NET, despacho GEMOS e Encaminhar SUPLIC no status 4. Destino Gabinete no concessório de professor e CRE no indeferido. Quem já está no 4 ou no 5 não é movido pela certidão.
