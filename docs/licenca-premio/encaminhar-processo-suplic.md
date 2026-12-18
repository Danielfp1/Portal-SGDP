# Licença Prêmio — Encaminhar processo SUPLIC

**Status:** fase 2 implementada — status 1 com `LP_SEI_AMBIENTE = "producao"` (CORSET+GEMOS); status 8 → SGDP / `status_id` 9; status 7 → SUCA / `status_id` 11.  
**Data:** 21/09/2026

## Objetivo

Completar a UX do fluxo **SUPLIC** após a geração do despacho da etapa:

1. Exibir link do documento ao criar o despacho no SEI.
2. Trocar o botão **Elaborar/Gerar** por **Assinar despacho** quando o evento da etapa existir e o documento ainda não estiver assinado; **Encaminhar** só quando a consulta ao SEI confirmar a assinatura.
3. Ao clicar **Encaminhar**, um modal na própria tela (visual do flash: borda amarela, título **Alerta**, backdrop static) pergunta se o analista tem certeza, citando as siglas de destino. **Cancelar** fecha sem chamar a API. **Encaminhar** fecha e segue o POST, que verifica a assinatura de novo e, se assinado, encaminha o processo no SEI (destino conforme o status).
4. No status 1, o envio só ocorre com `evento_ficha_analise` preenchido. Sem a ficha, o processo não sai no SEI, a página recarrega com o aviso `Envie a ficha de análise ao SEI antes de encaminhar.` e a linha permanece no 1, com o botão Encaminhar. Assinar o despacho antes da ficha continua permitido. O envio da ficha no status 1 não muda o status. Encaminhar nos status 7 e 8 não exige ficha.

Não há operação SOAP de assinar. **Assinar despacho** abre o documento no SEI.

As ações da listagem (**Analisar**, **Assinar despacho**, **Encaminhar**) vêm de `acoes[]` (um botão por vez). **Elaborar despacho** fica na página Análise. A tela é de qualquer perfil LP; as ações só nos processos atribuídos a quem está logado (`analista_id`) e só para SUPLIC — analista (2) e atribuidor (3) — além do Desenvolvedor (11). Com `LP_LIBERADO_PARA_UNIDADES = True`, 2 e 3 também executam as ações. Matriz: [acoes-por-status-e-perfil.md](acoes-por-status-e-perfil.md).

**Fora de escopo nesta entrega:** `concluir_processo`, `evento_certidao_corset`. O texto do despacho SUPLIC cita GEMOS e CORSET por extenso; com `LP_SEI_AMBIENTE = "producao"` o envio automático manda para CORSET e GEMOS (lista `UnidadesDestino`). Rollback `"teste"` manda só para SGDP.

## Parâmetros SEI

Constantes em `sgdp/app/services/api/sistema_de_licenca_premio/constantes_lp.py` (`LP_SEI_AMBIENTE`, `ENCAMINHAMENTO_APOS_DESPACHO_SUPLIC`).

| Parâmetro | Status 1 teste (`LP_SEI_AMBIENTE = "teste"`) | Status 1 produção (`"producao"`) | Status 8 | Status 7 |
|-----------|--------------------------------------------|-------------------------------|----------|----------|
| Origem `IdUnidade` | SUPLIC — `12479` | idem | idem | idem |
| `UnidadesDestino` | SGDP — `15916` | CORSET `16095` e GEMOS `10994` | SGDP `15916` | SUCA `6627` |
| `SinManterAbertoUnidade` | `S` | `S` | `S` | `S` |
| Consulta assinatura | `consultar_documento` com `IdUnidade` **12479** | idem | idem | idem |
| Pós-sucesso banco | `status_id` → **2** (*Análise CORSET*) — **provisório** | idem | `status_id` → **9** (RH NET) | `status_id` → **11** (Finalizado) |

Ambiente ativo: `LP_SEI_AMBIENTE = "producao"`. Para voltar ao destino de teste, trocar só essa constante. Não espalhar IDs de unidade no restante do código.

## Coluna Ação (`status_id` 1, 7 e 8)

A API resolve em `acoes[]` (`analisar` / `assinar_despacho` / `encaminhar`). O JS só desenha `acoes[0]`. A chave consultada é a da etapa (`evento_despacho_suplic`, `evento_despacho_indeferido` ou `evento_despacho_concessorio`). A row leva `evento_para_assinar`; o JS de Assinar usa esse campo se vier.

| Condição | `id` | Botão |
|----------|------|--------|
| evento da etapa vazio | `analisar` | **Analisar** (1) / **Elaborar despacho** (7) / **Gerar despacho concessório** (8) |
| evento preenchido e documento **não** assinado (ou falha na consulta SEI) | `assinar_despacho` | **Assinar despacho** |
| evento preenchido e documento **assinado** | `encaminhar` | **Encaminhar** |

Quando a ação é `encaminhar`, a row também traz `unidades_destino` (siglas de `encaminhamento_apos_despacho_suplic`, `encaminhamento_status_indeferido` ou `encaminhamento_status_concessorio`, conforme o status). O botão grava isso em `data-unidades-destino`. O JavaScript não repete a tabela de destinos.

A listagem consulta `consultar_documento` (unidade **12479**) nas linhas 1, 7 e 8 com despacho da etapa e expõe `evento_para_assinar`, `evento_despacho_suplic`, `despacho_assinado`, `link_documento` e `acoes` em cada row. Não grava flag de assinatura no banco.

## Fluxo

```mermaid
sequenceDiagram
    participant UI as pagina_analise
    participant Lista as processos_atribuidos_a_mim
    participant Portal as Portal_BFF
    participant API as sgdp_LP_API
    participant SEI as sei_api

    Note over UI: Elaborar despacho
    UI->>Portal: POST salvar_dados_despacho
    Portal->>API: incluir_documento + commit
    API-->>Portal: link_documento + evento
    Portal-->>UI: flash success com link + volta a listagem

    Note over Lista: Assinar despacho
    Lista->>Lista: window.open link_documento
    Note over Lista: se a row nao trouxe link
    Lista->>Portal: POST get_link_documento
    Portal->>API: consultar_documento
    API-->>Portal: LinkAcesso
    Portal-->>Lista: JSON success + link
    Lista->>Lista: window.open link

    Note over Lista: Encaminhar
    Lista->>Lista: modal Alerta com siglas; Cancelar não chama a API
    Lista->>Portal: POST verificar_encaminhar_processo
    Portal->>API: verificacao + envio
    API->>API: valida status_id 1, 7 ou 8 e a chave da etapa
    API->>SEI: consultar_documento Assinaturas IdUnidade 12479
    alt nao assinado
        Portal-->>Lista: flash warning com link + reload
    else assinado
        API->>SEI: consultar despacho das linhas irmãs em 1, 4, 7 e 8
        alt falta despacho, assinatura ou destinos diferentes
            Portal-->>Lista: flash warning + reload, sem envio
        else destino igual
            API->>SEI: um enviar_processo
            API->>API: cada linha 1, 7 ou 8 avança; GEMOS fica no 4
            Portal-->>Lista: flash success + reload
        end
    end
```

## Endpoints

| Camada | Rota | Body |
|--------|------|------|
| Portal BFF | `POST /sistema_de_licenca_premio/verificar_encaminhar_processo` | `{ "processo": "...", "processo_lp_id": 1 }` |
| API SGDP | `POST /api/sistema_de_licenca_premio/verificar_encaminhar_processo` | idem |
| Portal BFF | `POST /sistema_de_licenca_premio/get_link_documento` | `{ "protocolo_documento": "...", "processo": "..." }` |
| API SGDP | `POST /api/sistema_de_licenca_premio/get_link_documento` | idem |
| Portal BFF | `POST /sistema_de_licenca_premio/limpar_evento_despacho_etapa` | `{ "processo": "..." }` |
| API SGDP | `POST /api/sistema_de_licenca_premio/limpar_evento_despacho_etapa` | idem |
| Portal BFF | `POST /sistema_de_licenca_premio/substituir_evento_despacho_etapa` | `{ "processo": "...", "protocolo_documento": "..." }` |
| API SGDP | `POST /api/sistema_de_licenca_premio/substituir_evento_despacho_etapa` | idem |

Resposta de sucesso ao **Incluir no SEI** (API e BFF):

```json
{
  "status": "success",
  "message": "Despacho gerado e incluído no SEI com sucesso.",
  "evento_despacho_suplic": "12345678",
  "link_documento": "https://sei.service.go.gov.br/..."
}
```

Resposta de **verificar_encaminhar_processo** — despacho não assinado:

```json
{
  "status": "success",
  "assinado": false,
  "link": "https://sei.service.go.gov.br/...",
  "evento_despacho_suplic": "12345678"
}
```

Resposta — despacho assinado e processo encaminhado:

```json
{
  "status": "success",
  "assinado": true,
  "encaminhado": true,
  "status_id": 2,
  "link": "https://sei.service.go.gov.br/...",
  "evento_despacho_suplic": "12345678",
  "unidades_destino": ["SGDP"]
}
```

Resposta — documento do `eventos_json` inexistente no SEI (órfão), em **verificar_encaminhar** ou **get_link_documento** (HTTP 404, sem flash/reload no BFF):

```json
{
  "status": "error",
  "code": "DOCUMENTO_ORFAO",
  "documento_nao_encontrado": true,
  "message": "Documento não encontrado no SEI. Inclua outro ou escolha um documento já existente no processo.",
  "reload": false
}
```

O front abre o modal em dois passos. **Cancelar** → fecha sem alterar o banco. **Incluir outro** → `limpar_evento_despacho_etapa` (chave da etapa pelo `status_id`) → flash + reload. **Escolher existente** → select com docs do processo (`listar`/`detalhar`, opção **Informar número…**) → ao escolher na lista ou no blur do número digitado, `validar_evento_documento` exibe série + número + link **Abrir no SEI** (igual ao modal de despacho) → `substituir_evento_despacho_etapa` `{ processo, protocolo_documento }` (existência + pertencimento no SEI) → grava a chave → flash + reload (sem auto-abrir SEI). Número inválido bloqueia **Confirmar**. Lista vazia ou falha ao listar → mensagem e ainda permite **Informar número…**; também cancelar, voltar ou incluir outro. O mesmo modal vale para **Assinar** e **Encaminhar**. Falha ambígua do SEI (timeout etc.) não devolve a flag de órfão.

## Linhas irmãs

A linha clicada continua na regra acima: status 1, 7 ou 8, despacho da etapa gerado e assinado. A trava das outras linhas só corre depois disso.

Linha ativa é `invalidado` falso. A trava olha as outras linhas ativas do mesmo número nos status 1 (Análise SUPLIC), 4 (Análise GEMOS), 7 (Indeferido) e 8 (Despacho Concessório). Cálculo (5), Análise final (6), RH NET (9), Finalizado (11), Finalizado Indeferido (12) e Não é LP (0) não travam.

Cada uma precisa do despacho da etapa (`evento_despacho_suplic`, `evento_despacho_gemos`, `evento_despacho_indeferido` ou `evento_despacho_concessorio`). Assinado é a lista `Assinaturas` com pelo menos uma. GEMOS consulta na unidade GEMOS; os outros, na SUPLIC. Falha ao consultar o SEI não encaminha.

Uma irmã sem despacho: `Há outro vínculo neste processo cujo despacho ainda não foi gerado.` Uma irmã com despacho sem assinatura: `Há outro vínculo neste processo cujo despacho ainda não está assinado.` e o link no mesmo formato do flash de hoje. Várias irmãs: o texto lista os números de `Vinculo.vinculo`; linha sem vínculo entra como `linha sem vínculo`. Com vários despachos gerados e sem assinatura, entra o link de cada um.

O destino comparado é o conjunto de unidades que o encaminhamento daquela linha já usaria, não o id do status. Conjuntos diferentes: `As linhas ativas deste processo pedem destinos diferentes no SEI.` Sem envio. Conjunto igual: um envio. Cada linha em 1, 7 ou 8 avança pela regra dela (1 → 2, 7 → 11, 8 → 9). A linha em GEMOS (4) só precisa do despacho assinado; o status dela não muda.

A consulta ao SEI e o envio ficam fora da transação. A gravação dos status é uma unidade, depois que o SEI responder. O aviso de trava é flash `warning` e a tela recarrega.

## Critério de assinatura

- `consultar_documento` via `sei_api`, unidade **12479** (SUPLIC), `SinRetornarAssinaturas: "S"`.
- Documento **assinado** se a lista `Assinaturas` retornada não estiver vazia.

## Mensagens flash (Portal)

| Situação | Categoria | Conteúdo |
|----------|-----------|----------|
| Despacho criado | `success` | Texto de sucesso + link clicável para o documento |
| Encaminhar — não assinado | `warning` | Aviso + link para assinar no SEI |
| Encaminhar — irmã sem despacho ou sem assinatura, ou destinos diferentes | `warning` | Textos da seção Linhas irmãs; com despacho sem assinatura, o link do documento |
| Assinar despacho — erro ao obter link | `error` | Mensagem amigável |
| Documento órfão — após **Incluir outro** | `success` | Registro removido; incluir novamente |
| Documento órfão — após **Escolher existente** | `success` | Documento vinculado à etapa |
| Encaminhar — assinado e enviado | `success` | Processo encaminhado para {siglas do ambiente} com sucesso |
| Encaminhar — status 1 assinado, sem ficha no SEI | `warning` | Envie a ficha de análise ao SEI antes de encaminhar. |
| Erro SEI ou validação | `error` | Mensagem amigável |

Respostas com `reload: true` disparam o flash no próximo GET. A resposta de órfão (`DOCUMENTO_ORFAO`) usa `reload: false` até o operador confirmar a limpeza.

## Arquivos no código

| Repositório | Arquivo |
|-------------|---------|
| sgdp | `app/services/api/sistema_de_licenca_premio/sync_processos_sei.py` (constantes unidades) |
| sgdp | `app/services/api/sistema_de_licenca_premio/acoes_processo_lp.py` |
| sgdp | `app/services/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| sgdp | `app/routes/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| Portal-SGDP | `app/services/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| Portal-SGDP | `app/routes/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| Portal-SGDP | `app/templates/sistema_de_licenca_premio/home/processos_atribuidos_a_mim.html` |

## Relacionado

- [Ações por status e perfil](acoes-por-status-e-perfil.md)
- [Despacho SUPLIC](despacho-suplic.md)
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
- [Fluxograma do processo](fluxograma-processo.md)
- [Siglas e unidades SEI](../../../sgdp/docs/siglas-e-unidades-sei.md)

