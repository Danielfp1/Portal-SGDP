# Licença Prêmio — Certidão CORSET e relatório de modulação

**Data:** 16/09/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`  
**Status:** certidão CORSET em uso; PDF do relatório de modulação (view → PDF → SEI) e preview mock no Portal; despacho GEMOS ainda não entra nesta entrega  
**Tela:** Sistema de Aposentadoria → `/sistema_de_aposentadoria/aposentadoria`

A sigla da unidade é **CORSET** (Corregedoria Setorial, `IdUnidade` `16095`). A tela vive no blueprint de Cadastro de Processos, exposto em `/sistema_de_aposentadoria`.

## Objetivo

Ao gerar a **Certidão de Licença Prêmio** no Sistema de Aposentadoria, o SGDP:

1. Inclui a certidão no SEI (unidade CORSET).
2. Grava o número do evento em `SGDP_SISTEMA_LP_PROCESSOS.eventos_json` (`evento_certidao_corset`).
3. Atualiza `status_id` para **3** (Consta PAD) ou **4** (Análise GEMOS).
4. Se o processo ainda não estiver em `SGDP_SISTEMA_LP_PROCESSOS`, cria a linha.

Na etapa **GEMOS** (`status_id` 4), o sistema consulta a view `carga_horaria_matriz_modulada_analitico`, gera o PDF do relatório de modulação e anexa no SEI.

Não confundir com a certidão de **aposentadoria** no mesmo modal (essa não atualiza a tabela LP).

## Onde gerar a certidão

| Item | Valor |
|------|-------|
| Sistema / acesso | **Sistema de Aposentadoria** |
| Rota | `GET /sistema_de_aposentadoria/aposentadoria` |
| Botão | **Certidão** |
| Tipo | `certidao_corset` |
| Subtipo | `lp` — Certidão de Licença Prêmio |
| Unidade SEI | CORSET `16095` (`SEDUC/CORSET-16095`) |
| Série SEI | `344` (certidão gerada) |
| Retorno no texto | Supervisão de Licenças — SUPLIC/GEVAN |

O analista informa o número do evento do despacho SUPLIC (`num_evento_lp`) e as situações de PAD (CONSTA / NADA CONSTA). A certidão é incluída no processo SEI e no bloco da CORSET.

## Ao gerar a certidão LP

```mermaid
flowchart TD
    Tela[Aposentadoria Certidao LP] --> Sei[SEI incluir_documento CORSET]
    Sei --> Api[API registar_evento_criado]
    Api --> Existe{Processo em SGDP_SISTEMA_LP_PROCESSOS?}
    Existe -->|Nao| Insert[Insere linha com eventos_json e status_id]
    Existe -->|Sim| Update[Atualiza eventos_json e status_id]
    Insert --> Status[status_id 3 ou 4]
    Update --> Status
```

### JSON (`eventos_json`)

A chave preenchida é `evento_certidao_corset`, com o `DocumentoFormatado` devolvido pelo SEI.

Se a linha é nova, o JSON inicial segue o schema LP (as demais chaves ficam `null`). A chave `evento_cre` **não** faz parte do schema.

```json
{
  "evento_requerimento": null,
  "evento_despacho_suplic": null,
  "evento_certidao_corset": "<numero do evento SEI>",
  "evento_despacho_gemos": null,
  "evento_anexo_gemos": null,
  "evento_ficha_analise": null,
  "evento_despacho_concessorio": null,
  "evento_despacho_indeferido": null,
  "evento_prints": null
}
```

Se a linha já existe, atualiza `evento_certidao_corset` e o `status_id`. Também remove `evento_cre` se ainda estiver no JSON.

### Status (3 ou 4)

A decisão usa o texto das situações de PAD na certidão:

| Situação na certidão | `status_id` | Status |
|----------------------|-------------|--------|
| Pelo menos um **CONSTA** (PAD/TAC/TAD) | `3` | Consta PAD |
| Todos **NADA CONSTA** | `4` | Análise GEMOS |

A palavra “CONSTA” dentro de “NADA CONSTA” não conta: o texto é normalizado antes da checagem.

### Insert em `SGDP_SISTEMA_LP_PROCESSOS`

Se não houver linha com aquele `processo`, o service cria com:

- `processo` = número do processo SEI
- `status_id` = 3 ou 4 (regra acima)
- `eventos_json` = schema padrão com `evento_certidao_corset` preenchido

## Etapa GEMOS — PDF do relatório de modulação

Quando o processo está em **Análise GEMOS** (`status_id` 4), o sistema:

1. Consulta a view de banco `carga_horaria_matriz_modulada_analitico` (mesma base usada no dashboard de matriz do painel SGDP).
2. Gera o PDF do **relatório de modulação**.
3. Anexa o PDF no processo SEI (unidade GEMOS `10994`).

No `tfoot` da tabela MODULAÇÃO (e da de reagrupamento, se houver), o rótulo **Total de Aulas** ocupa as 8 colunas à esquerda (Unidade até Disciplina, `colspan="8"`, alinhado à esquerda). Só o **número** fica na coluna **C.H.** As 5 colunas à direita continuam visíveis e vazias, sem borda interna entre rótulo e número. Não usar `colspan="14"` na linha inteira.

No fluxograma, a GEMOS produz o **relatório de modulação** (e o despacho de resposta à Regional). As chaves previstas em `eventos_json` para essa etapa são `evento_anexo_gemos` (PDF) e `evento_despacho_gemos` (despacho).

A view já é lida no painel (`sgdp` → `dashboard_matriz.py`, `VIEW_NAME = "carga_horaria_matriz_modulada_analitico"`), com colunas de lotação, vínculo, carga horária matriz × modulada, horários e situação do servidor.

Entrada operacional: botão **Gerar relatório de modulação** em [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md) (status 4, perfil GEMOS 8 ou Desenvolvedor 11). Abre `GET /relatorio_de_modulacao?vinculo_id=&processo=`. **Emitir PDF** abre o preview. O footer do modal traz **Enviar ao SEI** (mesmo POST de envio). A página ainda tem o mesmo botão. Inclui o PDF (Tipo R, série `808`, unidade GEMOS `10994`) e grava `evento_anexo_gemos`. Fechar ou Baixar não anexa. O PDF não é editável. Sem linhas na view: mensagem clara, sem anexo. O **PDF de teste** (home, sem processo) abre o mesmo modal **sem** o botão de envio.

O despacho de resposta à Regional (`evento_despacho_gemos`) **não** é gerado nesta entrega.

Campos que a view não tem (comparativo financeiro, porte da lotação, escolaridade detalhada, **data da modulação**) saem vazios no PDF live. `NM_TABELA_MODULACAO` é o nome da tabela de origem (situação da modulação), não uma data — não vai na coluna Data da Modulação. `graduacao` preenche o curso, se vier. Cargo usa `cargo_id` e `nivel_salarial` do vínculo.

### Preview mock no Portal

Há um card **Relatório de modulação** na home (nível Desenvolvedor, sem query). A mesma página gera um PDF de teste no layout do **Relatório de Modulação do Servidor**, com dados mocados da servidora `491.091.891-49`. O `tfoot` do mock já coloca o rótulo mesclado à esquerda e o número sob **C.H.**

O campo **Cargo** segue `cargo_id` (1–4 = Classe I–IV; 5–8 = Nível A–D; demais = descrição + Referência). O valor de Nível/Referência vem de `SGDP_VINCULOS.nivel_salarial` (no mock: `C`).

| Função | Camada | Rota |
|--------|--------|------|
| Card / página | Portal | `GET /sistema_de_licenca_premio/relatorio_de_modulacao` |
| PDF de teste | Portal | `GET /sistema_de_licenca_premio/preview_pdf_relatorio_de_modulacao` |
| PDF real (preview) | Portal | `POST /sistema_de_licenca_premio/emitir_relatorio_de_modulacao` |
| Enviar ao SEI | Portal | `POST /sistema_de_licenca_premio/enviar_relatorio_de_modulacao` |
| Dados da view | API | `POST /api/sistema_de_licenca_premio/buscar_dados_relatorio_de_modulacao` |
| Anexo SEI | API | `POST /api/sistema_de_licenca_premio/enviar_relatorio_de_modulacao` |

Arquivos: `pagina_relatorio_de_modulacao.html`, `pdf/relatorio_de_modulacao.html`, `mocks/preview_pdf_relatorio_de_modulacao.py`, `pdf_builder.build_relatorio_de_modulacao_pdf`, `relatorio_de_modulacao_lp.py`. Detalhe da API: [`relatorio-de-modulacao.md`](../../../sgdp/docs/licenca-premio/relatorio-de-modulacao.md).

## Rotas

| Função | Camada | Rota |
|--------|--------|------|
| Tela / botão Certidão | Portal | `GET /sistema_de_aposentadoria/aposentadoria` |
| Gerar documento | Portal | `POST /sistema_de_aposentadoria/criar_documento` |
| Gravar evento + status LP | API | `POST /api/sistema_de_licenca_premio/registar_evento_criado` |

Body da API:

```json
{
  "numero_processo": "<protocolo SEI>",
  "documento_gerado": "<DocumentoFormatado>",
  "status_processo": "3"
}
```

`status_processo` é `"3"` ou `"4"`.

Arquivos:

| Repositório | Arquivo |
|-------------|---------|
| Portal-SGDP | `app/routes/sistema_de_cadastro_de_processos/sistema_de_cadastro_de_processos.py` |
| Portal-SGDP | `app/services/sistema_de_cadastro_de_processos/criar_documento.py` |
| Portal-SGDP | `app/routes/sistema_de_licenca_premio/sistema_de_licenca_premio.py` (GEMOS) |
| Portal-SGDP | `app/services/sistema_de_licenca_premio/pdf_builder.py` (`build_relatorio_de_modulacao_pdf`) |
| sgdp | `app/services/api/sistema_de_licenca_premio/ocorrencias_lp.py` (`registar_evento_criado_service`) |
| sgdp | `app/services/api/sistema_de_licenca_premio/relatorio_de_modulacao_lp.py` |
| sgdp | `app/services/painel_sgdp/dashboard_matriz.py` (view de modulação) |

## Documentação relacionada

- [Fluxograma do processo](fluxograma-processo.md) — CORSET (certidão PAD) e GEMOS (relatório de modulação)
- [Despacho SUPLIC](despacho-suplic.md) — documento que a certidão referencia
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md) — schema de `eventos_json`
- [Siglas e unidades SEI](../../../sgdp/docs/siglas-e-unidades-sei.md) — CORSET `16095`, GEMOS `10994`
