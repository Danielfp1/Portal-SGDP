# Licença Prêmio — Encaminhar processo SUPLIC

**Status:** fase 2 implementada — teste com destino **SGDP** (`15916`); produção prevista concomitante **CORSET** (`16095`) + **GEMOS** (`10994`). Destinos e `status_id` pós-envio podem mudar com o fluxo de status.  
**Data:** 09/09/2026

## Objetivo

Completar a UX do fluxo **Análise SUPLIC** após a geração do despacho SUPLIC:

1. Exibir link do documento ao criar o despacho no SEI.
2. Trocar o botão **Analisar** por **Assinar despacho** quando `evento_despacho_suplic` existir e o documento ainda não estiver assinado; **Encaminhar** só quando a consulta ao SEI confirmar a assinatura.
3. Ao clicar **Encaminhar**, verificar assinatura do despacho de novo e, se assinado, encaminhar o processo no SEI.

Não há operação SOAP de assinar. **Assinar despacho** abre o documento no SEI.

As ações da listagem (**Analisar**, **Assinar despacho**, **Encaminhar**) vêm de `acoes[]` (um botão por vez). **Elaborar despacho** fica na página Análise. A tela é de qualquer perfil LP; as ações só nos processos atribuídos a quem está logado (`analista_id`) e só para SUPLIC — analista (2) e atribuidor (3) — além do Desenvolvedor (11). Preview das ações: só o 11. Matriz: [acoes-por-status-e-perfil.md](acoes-por-status-e-perfil.md).

**Fora de escopo nesta entrega:** `concluir_processo`, `evento_certidao_corset`. O texto do despacho SUPLIC cita GEMOS e CORSET por extenso; o **envio automático em teste** vai só para SGDP. Em produção o interruptor `LP_SEI_AMBIENTE = "producao"` manda para CORSET e GEMOS (lista `UnidadesDestino`).

## Parâmetros SEI

Constantes em `sgdp/app/services/api/sistema_de_licenca_premio/constantes_lp.py` (`LP_SEI_AMBIENTE`, `ENCAMINHAMENTO_APOS_DESPACHO_SUPLIC`).

| Parâmetro | Teste (ativo: `LP_SEI_AMBIENTE = "teste"`) | Produção (`"producao"`) |
|-----------|--------------------------------------------|-------------------------|
| Origem `IdUnidade` | SUPLIC — `12479` | idem |
| `UnidadesDestino` | SGDP — `15916` | CORSET `16095` e GEMOS `10994` |
| `SinManterAbertoUnidade` | `N` | `N` |
| Consulta assinatura | `consultar_documento` com `IdUnidade` **12479** | idem |
| Pós-sucesso banco | `status_id` → **2** (*Análise CORSET*) — **provisório** | idem (revisar com o fluxo de status) |

No lançamento, trocar só `LP_SEI_AMBIENTE` para `"producao"`. Não espalhar IDs de unidade no restante do código.

## Coluna Ação (`status_id = 1`)

A API resolve em `acoes[]` (`analisar` / `assinar_despacho` / `encaminhar`). O JS só desenha `acoes[0]`.

| Condição | `id` | Botão |
|----------|------|-------|
| `evento_despacho_suplic` vazio | `analisar` | **Analisar** |
| `evento_despacho_suplic` preenchido e documento **não** assinado (ou falha na consulta SEI) | `assinar_despacho` | **Assinar despacho** |
| `evento_despacho_suplic` preenchido e documento **assinado** | `encaminhar` | **Encaminhar** |

A listagem consulta `consultar_documento` (unidade **12479**) só nas linhas Atribuídas com despacho e expõe `evento_despacho_suplic`, `despacho_assinado`, `link_documento` e `acoes` em cada row. Não grava flag de assinatura no banco.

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
    Lista->>Portal: POST verificar_encaminhar_processo
    Portal->>API: verificacao + envio
    API->>API: valida status_id=1, evento_despacho_suplic
    API->>SEI: consultar_documento Assinaturas IdUnidade 12479
    alt nao assinado
        Portal-->>Lista: flash warning com link + reload
    else assinado
        API->>SEI: enviar_processo 12479 -> destinos do LP_SEI_AMBIENTE
        API->>API: status_id=2, commit
        Portal-->>Lista: flash success + reload
    end
```

## Endpoints

| Camada | Rota | Body |
|--------|------|------|
| Portal BFF | `POST /sistema_de_licenca_premio/verificar_encaminhar_processo` | `{ "processo": "..." }` |
| API SGDP | `POST /api/sistema_de_licenca_premio/verificar_encaminhar_processo` | idem |
| Portal BFF | `POST /sistema_de_licenca_premio/get_link_documento` | `{ "protocolo_documento": "..." }` |
| API SGDP | `POST /api/sistema_de_licenca_premio/get_link_documento` | idem |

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

## Critério de assinatura

- `consultar_documento` via `sei_api`, unidade **12479** (SUPLIC), `SinRetornarAssinaturas: "S"`.
- Documento **assinado** se a lista `Assinaturas` retornada não estiver vazia.

## Mensagens flash (Portal)

| Situação | Categoria | Conteúdo |
|----------|-----------|----------|
| Despacho criado | `success` | Texto de sucesso + link clicável para o documento |
| Encaminhar — não assinado | `warning` | Aviso + link para assinar no SEI |
| Assinar despacho — erro ao obter link | `error` | Mensagem amigável |
| Encaminhar — assinado e enviado | `success` | Processo encaminhado para {siglas do ambiente} com sucesso |
| Erro SEI ou validação | `error` | Mensagem amigável |

Todas usam `reload: true` no JSON para o front recarregar e exibir `_modal_flash`.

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

