# Licença Prêmio — Processos Atribuídos a Mim

**Data:** 08/09/2026 (filtro de status e busca por número)  
**Repositórios:** `sgdp`, `Portal-SGDP`
## Contexto

A tela **Processos Atribuídos a Mim** lista os processos de Licença Prêmio do usuário logado a partir de `SGDP_SISTEMA_LP_PROCESSOS` (`analista_id` = `Usuario.id` do caller). Não usa mais a coluna `ProcessosSEI.atribuicao` nem o botão **Atualizar do SEI**.

No Portal, o acesso à tela e às rotas associadas fica restrito ao **Desenvolvedor (11)** no preview; o alvo no lançamento é Usuário analista SUPLIC (2). Atribuidor (3) e demais papéis veem o card inativo. Papéis são exclusivos.

## Acesso

| Item | Valor |
|------|-------|
| Card na home | **Processos Atribuídos a Mim** — ativo só para Desenvolvedor (11) até o lançamento; demais veem `option_inativo` |
| Rota GET | `/sistema_de_licenca_premio/processos_atribuidos_a_mim` |
| Rota POST (listagem) | `/sistema_de_licenca_premio/processos_atribuidos_a_mim/listar` |
| Rota POST (link SEI) | `/sistema_de_licenca_premio/get_link_processo` (BFF Portal) |
| Rota POST (salvar despacho) | `/sistema_de_licenca_premio/salvar_dados_despacho` (BFF Portal) |
| Rota POST (validar número documento) | `/sistema_de_licenca_premio/validar_evento_documento` (BFF Portal) |
| Rota POST (listar documentos do processo) | `/sistema_de_licenca_premio/listar_documentos_processo` (BFF Portal) |
| Rota POST (verificar encaminhar) | `/sistema_de_licenca_premio/verificar_encaminhar_processo` (BFF Portal) |
| API SGDP (link SEI) | `POST /api/sistema_de_licenca_premio/get_link_processo` |
| API SGDP (salvar despacho) | `POST /api/sistema_de_licenca_premio/salvar_dados_despacho` |
| API SGDP (validar número documento) | `POST /api/sistema_de_licenca_premio/validar_evento_documento` |
| API SGDP (listar documentos do processo) | `POST /api/sistema_de_licenca_premio/listar_documentos_processo` |
| API SGDP (verificar encaminhar) | `POST /api/sistema_de_licenca_premio/verificar_encaminhar_processo` |
| Nível-alvo | Usuário analista SUPLIC (2) + 11 |
| Quem acessa hoje | Só Desenvolvedor (11) |

## Fluxo

```mermaid
flowchart LR
    Home[home.html] -->|GET| Tela[processos_atribuidos_a_mim.html]
    Tela -->|POST /processos_atribuidos_a_mim/listar| BFF[Portal BFF]
    BFF -->|POST /api/.../processos_atribuidos_a_mim| API[sgdp API]
    API --> JWT[JWT → Usuario.id]
    JWT --> Query[ProcessoLP.analista_id\n= usuario_id]
```

A entrada dos registros na tabela ocorre pelo **OK** em **Atribuir Processo** (ver [atribuir-processo.md](atribuir-processo.md); papéis em [atribuicao-por-perfil.md](atribuicao-por-perfil.md)).

## Critérios de listagem (API)

Arquivo: `app/services/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py`  
Função: `buscar_processos_atribuidos_a_mim_service()`

| Critério | Valor |
|----------|-------|
| Tabela | `SGDP_SISTEMA_LP_PROCESSOS` (`ProcessoLP`) |
| Filtro | `analista_id` = `Usuario.id` do caller |
| Invalidado | `invalidado = false` |
| Status | Join com `SGDP_SISTEMA_LP_PROCESSOS_STATUS` |
| Enriquecimento | Snapshot SEI da unidade LP + `RegistroInteressados` quando existirem |

## Resposta da API

```json
{
  "status": "success",
  "total": 3,
  "rows": [
    {
      "id": 1,
      "processo": "000012345678901",
      "status_id": 1,
      "status": "Atribuído",
      "data_inicio": "01/01/2026",
      "observacao": "",
      "vinculo_id": 12345,
      "vinculo_id_registrado": 12345,
      "vinculo_texto_registrado": "1 - Professor",
      "cpf": "000.000.000-00",
      "assunto": "...",
      "interessados": "...",
      "marcadores": "",
      "data_autuacao": "01/01/2026",
      "data_envio": "15/01/2026",
      "evento_despacho_suplic": "12345678"
    }
  ]
}
```

Erro de permissão (sem acesso ao sistema LP):

```json
{
  "status": "error",
  "message": "Usuário sem acesso ao Sistema de Licença Prêmio."
}
```

HTTP **403**.

## Interface (Portal)

Arquivo: `app/templates/sistema_de_licenca_premio/home/processos_atribuidos_a_mim.html`

### Colunas da tabela

Processo (abre no SEI), Status, Data início, Interessados, CPF, Assunto, Observação, **Ação**.

### Filtros (cliente)

A API devolve a lista completa do analista (`POST /processos_atribuidos_a_mim/listar`). O recorte é no browser, sem novo fetch:

| Controle | Critério |
|----------|----------|
| Status | `todos` (padrão) ou `status_id` da linha. Opções: Todos + cada status distinto de `rowsAll` (ordem por id). Sem “Sem status LP”. |
| Número do processo | Só dígitos (até 15). Se preenchido, a linha entra se o número (só dígitos) **contém** o termo. Debounce e botão lupa, mesmo visual de Atribuir Processo. |

Os dois combinam. Select **Todos** + campo vazio restaura a lista completa. Paginação usa o recorte. O resumo: lista vazia da API → *Nenhum processo atribuído a você.*; filtro sem match → *Nenhum processo com os filtros atuais.*

### Coluna Processo

Clique no número abre o processo no SEI:

```mermaid
sequenceDiagram
    participant UI as processos_atribuidos_a_mim
    participant Portal as Portal_BFF
    participant API as sgdp_LP_API
    participant SEI as sei_api

    UI->>Portal: POST get_link_processo
    Portal->>API: POST /api/sistema_de_licenca_premio/get_link_processo
    API->>SEI: consultar_procedimento IdUnidade 12479
    SEI-->>API: LinkAcesso
    API-->>Portal: status + link
    alt sucesso
        Portal-->>UI: JSON success + link
        UI->>UI: "window.open(link)"
    else erro
        Portal->>Portal: flash error
        Portal-->>UI: JSON error reload true
        UI->>UI: location.reload
    end
```

1. Portal BFF chama a API SGDP — **não** usa `sei_API_utils` / `/api/sei_api` direto.
2. API SGDP consulta `consultar_procedimento` (unidade SUPLIC `12479`) com `_headers_sei` e devolve `LinkAcesso`.
3. Sucesso: `window.open(link, '_blank')` — **sem** `about:blank` (quebra no pywebview/desktop).
4. Erro: `flash(message, "error")` + JSON `{ reload: true }` → front faz `location.reload()` e o modal `_modal_flash` aparece.

### Coluna Ação

Botões conforme o `status_id` do processo e `evento_despacho_suplic` em `eventos_json`:

| `status_id` | Status | Condição | Ação |
|-------------|--------|----------|------|
| `1` | Atribuído | sem `evento_despacho_suplic` | Botão **Gerar despacho** |
| `1` | Atribuído | com `evento_despacho_suplic` | Botão **Encaminhar** |
| demais | — | — | Placeholder (`—`) |

Ver [encaminhar-processo-suplic.md](encaminhar-processo-suplic.md) para verificação de assinatura e mensagens flash.

#### Modal Gerar despacho (status 1)

Ao clicar em **Gerar despacho**, abre um modal Bootstrap com:

1. **Seletor de vínculo** — mesmo padrão da tela de Cálculo (`calculo.html`):
   - busca por CPF ou nome (`_scripts_busca_vinculos.html` + endpoint `relatorio_de_ocorrencias.buscar_dados_do_servidor`);
   - select de vínculos;
   - card **Detalhes do Servidor(a)**;
   - modal de homônimos (`_modal_selecao_servidor.html`) quando a busca for por nome.
   - Se a linha tiver CPF, o modal pré-preenche e dispara a busca ao abrir.
2. **Quantidade de meses pedido** (`input number` estreito, opcional) — na mesma linha, à direita, checkbox **Não especificar meses** (*Marque se o servidor requer todas as licenças-prêmio disponíveis.*). Marcada: desabilita o input. Campo vazio ou checkbox marcada grava `qtd_meses_solicitado = 0`. Sem coluna/flag nova. O HTML do despacho SUPLIC não cita meses.
3. **Documento de requerimento** e **Documento da CRE** — dois `<select>` com a **mesma lista** de documentos do processo (nome, número e unidade que incluiu). O analista escolhe cada um; a API **não** classifica escola vs CRE. Opção **Informar número…** em cada select revela o input de texto já existente.
4. **Ajuda — número do documento no SEI** — GIF (`copiar_num_evento.gif`) visível **só** no modo **Informar número…**. O número é o valor **entre parênteses** na árvore do processo (ex.: `Licença Prêmio (91384145)` → informar `91384145`).
5. Botão **Gerar despacho** no footer — monta HTML (Portal), inclui documento no SEI e grava no banco (transação atômica). Ver [despacho-suplic.md](despacho-suplic.md).

Usuários do sandbox de debug (`usuario_id` 124, 15 e 185) veem uma barra no modal para informar outro número de processo, listar os documentos dele e voltar ao da linha (**Linha**). Listagem, validação e **Gerar despacho** usam o número escolhido.

A **ficha de análise** não usa essa listagem.

**Layout do modal (campos inferiores):** após vínculo e **Detalhes do Servidor(a)** vem o alerta inline `#modal-despacho-alerta`; em seguida meses pedido; por fim linha em duas colunas — selects de documento (esquerda) e bloco de ajuda com GIF (direita, oculto até o modo manual).

Ao abrir o modal, `POST listar_documentos_processo` preenche os selects. Texto da opção: `nome (documento) — unidade`. Lista vazia ou erro SEI: aviso no modal; o analista usa **Informar número…**. Timeout do BFF ~120s (várias consultas SEI).

#### Listar documentos do processo

Somente leitura. Não substitui `validar_evento_documento`.

| Camada | Rota |
|--------|------|
| Portal BFF | `POST /sistema_de_licenca_premio/listar_documentos_processo` |
| API SGDP | `POST /api/sistema_de_licenca_premio/listar_documentos_processo` |

Body: `{ "processo": "<protocolo>" }`

A API chama `sei_api/listar_documentos` (unidade `12479`) e, para cada protocolo, `consultar_documento` com `AndamentoGeracao=S`. Cada item:

```json
{
  "status": "success",
  "documentos": [
    {
      "documento": "91384145",
      "nome": "Requerimento",
      "unidade_sigla": "SEDUC/CRE-GOIANIA-…",
      "unidade_nome": "Coordenação Regional de Educação de Goiânia"
    }
  ]
}
```

`nome` vem de `Serie.Nome` (senão `Descricao`). Unidade vem de `AndamentoGeracao.Unidade`. Caller com acesso LP.

#### Validação de números de documento SEI

| Momento | Comportamento |
|---------|---------------|
| **Escolha no select** | O número vai para o input (oculto) e dispara a mesma validação do blur. |
| **Blur** (sair do campo, modo **Informar número…**) | Portal BFF → API LP → `sei_api/consultar_documento`. Envia também `evento_referencia` (valor do outro campo) para rejeitar duplicata. Feedback inline: tipo (`Serie.Nome`), número e link SEI se válido; mensagem de erro se inexistente, de outro processo ou **igual ao outro número de documento**. |
| **Input** (digitação no modo manual) | Checagem local imediata: se os dois campos têm o mesmo número, marca `is-invalid` no campo alterado. |
| **Submit** | Validação no JS (inline, inclui duplicata) + BFF + API LP validam eventos no SEI. Erros → alerta inline no modal; sucesso → flash + reload. |

Endpoints:

| Camada | Rota |
|--------|------|
| Portal BFF | `POST /sistema_de_licenca_premio/validar_evento_documento` |
| API SGDP | `POST /api/sistema_de_licenca_premio/validar_evento_documento` |

Body: `{ "processo": "<protocolo>", "evento": "<DocumentoFormatado>", "evento_referencia": "<DocumentoFormatado>" }` — `evento_referencia` é opcional (valor do outro campo no modal).

Resposta (blur, HTTP 200):

```json
{ "status": "success", "valido": true, "documento_formatado": "92054874", "serie_nome": "Requerimento", "link": "https://sei..." }
{ "status": "success", "valido": false, "message": "Número do documento não pertence a este processo." }
{ "status": "success", "valido": false, "message": "Requerimento e CRE não podem ser o mesmo número de documento." }
```

No submit, erros de validação e falhas da API aparecem no **alerta inline** do modal (`#modal-despacho-alerta`), posicionado **depois** dos detalhes do servidor e **antes** dos campos de meses/número do documento — sem reload. Sucesso → flash com link do documento + reload.

Chaves JSON da API (`evento`, `evento_referencia`, `evento_requerimento`, `evento_cre`) permanecem inalteradas; só a nomenclatura **visível ao usuário** usa *número do documento*.

Feedback **inline** também no **blur** dos campos de número do documento (tipo + link SEI).

#### Persistência ao salvar

| Camada | Rota |
|--------|------|
| Portal BFF | `POST /sistema_de_licenca_premio/salvar_dados_despacho` |
| API SGDP | `POST /api/sistema_de_licenca_premio/salvar_dados_despacho` |

Payload enviado pelo browser (modal):

```json
{
  "processo": "00000.000000/2026-00",
  "vinculo_id": 12345,
  "qtd_meses_solicitado": 3,
  "evento_requerimento": "12345678",
  "evento_cre": "87654321"
}
```

O Portal acrescenta `conteudo_secoes` (HTML montado a partir do template em Z:) antes de chamar a API.

`qtd_meses_solicitado` é opcional: campo vazio ou **Não especificar meses** envia `0`. O HTML do despacho SUPLIC não usa esse valor.

Gravação (um commit, após inclusão bem-sucedida no SEI):

| Campo | Destino |
|-------|---------|
| `vinculo_id` | `ProcessoLP.vinculo_id` + upsert `RegistroInteressados` |
| `qtd_meses_solicitado` | `ProcessoLP.qtd_meses_solicitado` (`0` = não informado ou não especificar meses) |
| eventos analista | `eventos_json.evento_requerimento`, `eventos_json.evento_cre` |
| despacho SUPLIC | `eventos_json.evento_despacho_suplic` (= `DocumentoFormatado` do SEI) |

Não altera `status_id`. Falha no SEI → rollback (nada persistido). Sucesso: flash com link do documento + `reload: true`. Erro no modal: alerta inline (sem reload).

#### Botão Encaminhar (status 1, despacho já gerado)

1. Clique dispara `POST verificar_encaminhar_processo` com `{ "processo": "..." }`.
2. API valida `status_id = 1` e `evento_despacho_suplic` no banco; consulta assinaturas no SEI (unidade **12479**).
3. **Não assinado:** flash `warning` com link para o documento + reload (sem `enviar_processo`).
4. **Assinado:** `enviar_processo` SUPLIC (`12479`) → **SGDP** (`15916`, teste), `SinManterAbertoUnidade = N`; `status_id` → **2** (*Análise CORSET*); flash `success` + reload.
5. Após encaminhamento, o processo sai de **Atribuído** — coluna Ação mostra `—`.

Detalhes e constantes: [encaminhar-processo-suplic.md](encaminhar-processo-suplic.md). Produção futura: destino CORSET (`16095`).

#### Schema de `eventos_json`

Coluna `ProcessoLP.eventos_json` (`SGDP_SISTEMA_LP_PROCESSOS`): objeto JSON com IDs/números de eventos SEI do processo. Alguns valores o analista informa no modal; outros o **sistema criará via API** (inclusão de documentos no SEI) e deverá **gravar no banco**.

Schema alvo:

```json
{
  "evento_requerimento": null,
  "evento_despacho_suplic": null,
  "evento_certidao_corset": null,
  "evento_despacho_mdl": null,
  "evento_anexo_mdl": null,
  "evento_cre": null
}
```

| Chave | Status |
|-------|--------|
| `evento_requerimento` | Gravado pelo modal **Gerar despacho** (select ou número informado pelo analista) |
| `evento_cre` | Gravado pelo modal **Gerar despacho** (select ou número informado pelo analista) |
| `evento_despacho_suplic` | Gravado pela API ao incluir despacho SUPLIC no SEI |
| `evento_certidao_corset` | Gravado ao gerar a Certidão LP no Sistema de Aposentadoria |
| `evento_despacho_mdl` | Despacho GEMOS (modulação) |
| `evento_anexo_mdl` | PDF de modulação anexado no SEI |

O save do modal **Gerar despacho** preenche `evento_requerimento`, `evento_cre` e `evento_despacho_suplic`. A certidão CORSET preenche `evento_certidao_corset` e avança o `status_id` para 3 ou 4. Detalhes: [certidao-corset-e-modulacao-gemos.md](certidao-corset-e-modulacao-gemos.md).

Documentos criados no SEI por unidade (mesma lista do [fluxograma](fluxograma-processo.md#documentos-criados-no-sei-por-unidade); os IDs de evento correspondentes devem ir em `eventos_json` quando a inclusão via API existir):

| Unidade | Documentos |
|---------|------------|
| **SUPLIC** | DESPACHO — Encaminhamento concomitante GEMOS e CORSET; FICHA DE ANÁLISE; DESPACHO — Quinquênios/Licenças concedidos |
| **GEMOS** | DESPACHO — Resposta à Regional; MODULAÇÃO do Servidor |
| **CORSET** | CERTIDÃO — Verificação de PAD |
| **SGDP** | OCORRÊNCIA no RH NET; DESPACHO — Encaminhamento concomitante CRE e SUCA |

Outros `status_id` receberão botões em entregas futuras.

### Comportamento

- Paginação no cliente (10 por página)
- Skeleton loading na carga inicial
- Sem botão **Atualizar do SEI**
- Clique no número do processo → abre o SEI (BFF SGDP + flash em erro)

## Arquivos principais

| Repositório | Arquivo |
|-------------|---------|
| sgdp | `app/services/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| sgdp | `app/routes/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| Portal-SGDP | `app/services/sistema_de_licenca_premio/despacho_suplic.py` |
| Portal-SGDP | `app/services/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| Portal-SGDP | `app/routes/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| Portal-SGDP | `app/templates/sistema_de_licenca_premio/home/processos_atribuidos_a_mim.html` |
| Portal-SGDP | `app/templates/sistema_de_licenca_premio/home/assets/copiar_num_evento.gif` |

## Verificação manual sugerida

1. Entrar com perfil **Usuário analista (2)** ou **Atribuidor (3):** card inativo; URL direta bloqueada pelo gate exclusivo.
2. Atribuir um processo a si (ou a outro Desenvolvedor) via **Atribuir Processo** → OK.
3. Abrir **Processos Atribuídos a Mim** com o analista — deve listar a linha em `SGDP_SISTEMA_LP_PROCESSOS`.
4. Clicar no número do processo — deve abrir o SEI em nova aba.
5. Simular falha (processo inválido) — reload + modal flash de erro (regra global Portal: `flask-flash-mensagens.mdc`).
6. Entrar com Desenvolvedor sem processos — mensagem *"Nenhum processo atribuído a você."*
7. Network: Portal → `/api/sistema_de_licenca_premio/get_link_processo` (não `/api/sei_api` no browser).
8. Em **Atribuir Processo**, o clique no número do processo comporta-se igual (abre SEI).
9. Processo com status **Atribuído** (`status_id = 1`): coluna Ação mostra **Gerar despacho**; demais status mostram `—`.
10. Clicar **Gerar despacho** — modal abre; os dois selects carregam a mesma lista (nome + unidade); GIF de ajuda **oculto** até **Informar número…**; com CPF na linha, select/detalhes de vínculo carregam; Procurar por CPF/nome funciona como no Cálculo.
11. Preencher vínculo, escolher (ou informar) dois documentos diferentes → **Gerar despacho** → flash success com **link clicável** para o documento + reload; CPF na listagem e `RegistroInteressados` atualizados; `ProcessoLP` com meses/`eventos_json` incluindo `evento_despacho_suplic`. Meses vazio ou **Não especificar meses** grava `qtd_meses_solicitado = 0`; valor `3` grava `3`.
12. No SEI: documento na árvore como **Despacho** (série 291), placeholders corretos no Endereçamento e `@nome_analista@` com o nome do analista logado.
13. Simular processo fechado na unidade SUPLIC → alerta inline no modal; banco inalterado (rollback).
14. Segundo clique com despacho já gerado → alerta inline informando que o despacho já existe.
15. Sem vínculo/documentos → alerta inline no modal (sem reload). Meses vazio é válido.
16. Escolher na lista (ou blur no modo manual) com número **válido** do processo → feedback verde com tipo + link *Abrir no SEI*.
17. **Informar número…** com número **inexistente** → feedback vermelho (*não encontrado no SEI*).
18. **Informar número…** com número de **outro processo** → feedback vermelho (*não pertence a este processo*).
19. Mesmo número nos dois campos (lista ou digitação) → feedback vermelho (*mesmo número de documento*); submit também bloqueia.
20. Lista vazia ou falha SEI → aviso no modal; **Informar número…** continua disponível.
21. Submit com número de documento inválido no SEI → alerta inline; banco inalterado.
22. Após gerar despacho, coluna Ação mostra **Encaminhar** (não **Gerar despacho**).
23. Clicar **Encaminhar** sem assinar no SEI → flash **warning** com link do documento (sem envio).
24. Assinar despacho no SEI → clicar **Encaminhar** → flash **success**; processo na **SGDP**; `ProcessoLP.status_id = 2`.
25. Após encaminhamento, coluna Ação mostra `—` (sem botão Encaminhar).
26. Alerta inline do modal aparece **abaixo** de Detalhes do Servidor e **acima** de meses/campos de documento.
27. Filtro **Atribuído** (`status_id = 1`) mostra só essas linhas.
28. Busca pelo número (ou trecho de dígitos) acha a linha.
29. Status **Todos** e campo de número vazio voltam à lista completa do analista.

## Relacionado

- [Atribuir Processo](atribuir-processo.md)
- [Consulta de Processo](consulta-processo.md)
- [Restrição de atribuição por perfil](atribuicao-por-perfil.md)
- [Sync processos SEI](../../../sgdp/docs/licenca-premio/sync-processos-sei.md) (apenas tela Atribuir Processo)
- [Vínculo do interessado](../../../sgdp/docs/licenca-premio/vinculo-interessado.md)
- [Despacho SUPLIC](despacho-suplic.md)
- [Encaminhar processo SUPLIC](encaminhar-processo-suplic.md)
- [Siglas e unidades SEI](../../../sgdp/docs/siglas-e-unidades-sei.md)
