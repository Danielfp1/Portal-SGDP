# Licença Prêmio — Despacho SUPLIC

**Status:** implementado (preview editável e inclusão no SEI via **Elaborar despacho** → **Visualizar** → **Incluir no SEI**).  
**Data:** 17/09/2026

Documento: **DESPACHO — Encaminhamento concomitante GEMOS e CORSET** (unidade SUPLIC, status Análise SUPLIC). Não confundir com o Despacho Concessório (quinquênios/licenças concedidos) do fluxograma.

## Fluxo implementado

Na página **Análise** (status `1` / Análise SUPLIC), depois do vínculo:

1. O botão **Elaborar despacho** abre o modal **Despacho** (meses opcional + **Não especificar meses**, select de documento de requerimento — ou **Informar número…**). O header mostra **Processo:** e o número abaixo do título (clique abre o SEI). O select já aceita **Informar número…** na abertura; os números da árvore entram em seguida e os nomes/unidades completam o rótulo em segundo plano (sem travar o modal). Não há campo de documento da CRE nem segunda busca de CPF/vínculo.
2. **Visualizar** chama `POST /sistema_de_licenca_premio/preview_despacho` (mesmo gate SUPLIC). O Portal monta o HTML a partir do template em Z: (`montar_conteudo_secoes_despacho_suplic`) e devolve as seções. **Não** chama o SEI. Fechar ou **Voltar** também não inclui documento.
3. O mesmo modal troca para o passo de preview: duas áreas `contenteditable` (Endereçamento e Corpo), Times 12pt / classes do template. O analista pode editar o HTML. **Citar documento** (ícone SEI ao lado do select + **Inserir**) coloca o número como âncora com `LinkAcesso` no editor focado (senão no Corpo). O select usa os eventos preenchidos do `eventos_json` e o requerimento do passo 1. Sem a árvore inteira do processo.
4. **Incluir no SEI** envia `salvar_dados_despacho` com `conteudo_secoes` das áreas editadas. A API LP persiste `ProcessoLP` + `RegistroInteressados`, inclui o documento no SEI e grava `evento_despacho_suplic` — **transação atômica** (rollback se o SEI falhar).
5. **Não** altera `status_id`.
6. Flash de sucesso inclui **link clicável** para o documento (`link_documento` retornado pelo SEI). Volta à listagem, onde a ação passa a **Assinar despacho**.

Detalhes da tela e validação dos números de documento: [ficha-de-analise.md](ficha-de-analise.md) e [processos-atribuidos-a-mim.md](processos-atribuidos-a-mim.md). Encaminhamento: [encaminhar-processo-suplic.md](encaminhar-processo-suplic.md).

## Contexto técnico

| Item | Valor |
|------|--------|
| Template (runtime) | `Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\despacho_suplic_licenca_premio.html` |
| Template (git) | [`templates/despacho_suplic_licenca_premio.html`](templates/despacho_suplic_licenca_premio.html) — cópia versionada; sincronizar com Z: ao alterar o HTML |
| Template prorrogação sem saldo (ainda **não** usado pelo Elaborar despacho) | Runtime: `Z:\...\templates-sei\despacho_suplic_prorrogacao_sem_saldo.html`. Git: [`templates/despacho_suplic_prorrogacao_sem_saldo.html`](templates/despacho_suplic_prorrogacao_sem_saldo.html) |
| Template concessório professor (ainda **não** usado pelo Elaborar despacho) | Runtime: `Z:\...\templates-sei\despacho_suplic_concessorio_professor.html`. Git: [`templates/despacho_suplic_concessorio_professor.html`](templates/despacho_suplic_concessorio_professor.html) |
| Template concessório administrativo (ainda **não** usado pelo Elaborar despacho) | Runtime: `Z:\...\templates-sei\despacho_suplic_concessorio_administrativo.html`. Git: [`templates/despacho_suplic_concessorio_administrativo.html`](templates/despacho_suplic_concessorio_administrativo.html) |
| Template concessório de prorrogação (ainda **não** usado pelo Elaborar despacho) | Runtime: `Z:\...\templates-sei\despacho_suplic_concessorio_prorrogacao.html`. Git: [`templates/despacho_suplic_concessorio_prorrogacao.html`](templates/despacho_suplic_concessorio_prorrogacao.html) |
| Template indeferido professor (ainda **não** usado pelo Elaborar despacho) | Runtime: `Z:\...\templates-sei\despacho_suplic_indeferido_professor.html`. Git: [`templates/despacho_suplic_indeferido_professor.html`](templates/despacho_suplic_indeferido_professor.html) |
| Template indeferido administrativo (ainda **não** usado pelo Elaborar despacho) | Runtime: `Z:\...\templates-sei\despacho_suplic_indeferido_administrativo.html`. Git: [`templates/despacho_suplic_indeferido_administrativo.html`](templates/despacho_suplic_indeferido_administrativo.html) |
| Template conclusivo SGDP (unidade `15916`; **não** é SUPLIC) | Runtime: `Z:\...\templates-sei\despacho_sgdp_conclusivo.html`. Git: [`templates/despacho_sgdp_conclusivo.html`](templates/despacho_sgdp_conclusivo.html). Spec: [despacho-sgdp.md](despacho-sgdp.md) |
| Montagem HTML | `Portal-SGDP/app/services/sistema_de_licenca_premio/despacho_suplic.py` |
| Quem lê Z: | **Só o Portal** — a API não tem acesso à pasta Z |
| Inclusão SEI | **Só via API** (`sei_api` / namespace LP), com JWT repassado (`_headers_sei`) |
| Preview (sem SEI) | `POST /sistema_de_licenca_premio/preview_despacho` (só Portal) |
| Link do documento (citação) | `POST /sistema_de_licenca_premio/get_link_documento` com `"inline": true` (sem flash/reload) |
| Link do processo (header) | `POST /sistema_de_licenca_premio/get_link_processo` com `"inline": true` (sem flash/reload) |
| Endpoint inclusão | `POST /api/sistema_de_licenca_premio/salvar_dados_despacho` (BFF Portal correspondente) |
| `IdUnidade` | `12479` (SEDUC/SUPLIC-12479) |
| `IdSerie` | `291` (Despacho) |
| `NivelAcesso` | `0` (público) |
| `NomeArvore` | omitido — na árvore do SEI aparece só **Despacho** (série 291), sem nome complementar |
| Seções | `Endereçamento-assunto` (placeholders) + `Corpo do Texto` (fixo no template, inclui `@nome_analista@` se presente); `Data do Documento` e `Nome e cargo/função do servidor` vazios (SEI preenche assinatura) |
| Chave em `eventos_json` | `evento_despacho_suplic` (= `DocumentoFormatado` retornado pelo SEI) |

### Placeholders do template (Endereçamento-assunto)

| Placeholder | Origem |
|-------------|--------|
| `@cpf@` | CPF formatado (`buscar_dados_do_servidor`) |
| `@cargo@` | primeira parte de `cargo_atual` (antes de ` - `) |
| `@lotacao@` | `lotacao` dos dados do servidor |
| `@assunto@` | fixo `Licença-prêmio` |
| `@nome_analista@` | nome do analista logado (`session["servidor"]["nome"]` no Portal), como está no cadastro (em geral CAIXA ALTA) |
| `@nome_interessado@` / `@nome_servidor@` | Marcadores **do template da série Despacho no SEI** (não estão no HTML em Z:). Resolvidos enviando `Interessados: [{"Nome": "<nome do vínculo>"}]` no `incluir_documento` (API LP) |

O Corpo do Texto no template **usado pelo Elaborar despacho** é fixo (encaminhamento à Gerência de Modulação e à Corregedoria Setorial). Corresponde ao documento **DESPACHO — Encaminhamento concomitante GEMOS e CORSET** do [fluxograma](fluxograma-processo.md). Não confundir com o `despacho_suplic` do **Cadastro de Processos** (fluxo distinto, corpo editável no modal). Não incluir `DESPACHO Nº…` nem bloco de assinatura eletrônica no HTML — o SEI gera número e assinatura.

Há um segundo HTML, **prorrogação sem saldo** (`despacho_suplic_prorrogacao_sem_saldo.html`): ciência à CRE quando o 1º quinquênio já foi usufruído (03 meses) e o 2º e 3º foram interrompidos por mais de 90 dias de licença médica. O botão **Elaborar despacho** **ainda não** lê esse arquivo (`TEMPLATE_DESPACHO_SUPLIC` continua no GEMOS/CORSET).

Placeholders extras nesse HTML (corpo): `@evento_requerimento@`, `@evento_ficha@`, `@nome_cre@`. Números de evento em texto, sem âncora SEI. Rodapé: `@nome_analista@` + Analista; linhas Ciente / Data para ciência na CRE.

Há três HTML de **despacho concessório**, extraídos das funções Access `CriarDespacho` e `CriarDespachoProrrogacao` (unidade `12479`, `despachoNome` = Concessório). O Elaborar despacho **ainda não** os lê.

| Arquivo | Quando (regra do Access) | Teor |
|---------|--------------------------|------|
| `despacho_suplic_concessorio_professor.html` | `CriarDespacho` se `tipoLicenca = "Administrativo"` e o cargo contém `Professor` | Lei nº 20.757 / Art. 3º ADT; ACATO sem encaminhar à SGDP |
| `despacho_suplic_concessorio_administrativo.html` | demais casos de `CriarDespacho` | Lei nº 20.756 / Art. 290; ACATO e encaminhamento à SGDP |
| `despacho_suplic_concessorio_prorrogacao.html` | `CriarDespachoProrrogacao` (uma variante só) | Requerimento de prorrogação + despacho concessório anterior; ACATO de prorrogação e encaminhamento à SGDP |

Não confundir o concessório de prorrogação com `despacho_suplic_prorrogacao_sem_saldo.html` (ciência à CRE, sem ACATO).

Há dois HTML de **despacho indeferido**, extraídos da função Access `CriarDespachoIndeferido` (unidade `12479`, `despachoNome` vazio — na árvore só **Despacho**). O Elaborar despacho **ainda não** os lê. Destino no teor: ciência à CRE (ou Centralizada) e à Supervisão de Cadastro Ativo e Inativo; sem ACATO e sem encaminhamento à SGDP.

| Arquivo | Quando (regra do Access) | Teor |
|---------|--------------------------|------|
| `despacho_suplic_indeferido_professor.html` | `tipoLicenca = "Indeferido"` e o cargo contém `Professor` | Lei nº 20.757 / Art. 3º ADT (§ 1º a 4º); concurso 2022 / estágio probatório; substituição em regência; Lei 20.918; manifesta-se desfavorável |
| `despacho_suplic_indeferido_administrativo.html` | demais casos da mesma função | Lei nº 20.756 / Art. 290º (§ 1º a 3º, sem § 4º); PSS não vigente / contratações emergenciais; manifesta-se desfavorável |

Não confundir o indeferido com o concessório (ACATO/CONCEDO) nem com a prorrogação sem saldo (ciência à CRE sem indeferimento).

Não confundir nenhum HTML desta spec com o **despacho conclusivo SGDP** (`despacho_sgdp_conclusivo.html`, Access `CriarDespachoFinal`, unidade `15916`, encaminhamento CRE e SUCA). Detalhe: [despacho-sgdp.md](despacho-sgdp.md).

Cargo no Access: se contém `Professor -`, troca ` - ` por `, Classe ` (ex.: `Professor - IV` → `Professor, Classe IV`) **antes** de preencher `@cargo@`. Endereçamento inclui `@vinculo@`. Corpo do concessório simples: `@link_acesso@` + `@evento_requerimento@` no requerimento; `@inicio_gozo@`; `@quinquenios@` (lista HTML dos períodos aquisitivos, gerada no Access a partir de `QUINQUENIOS_DESPACHOS`); bloco ACATO/CONCEDO com `@nome_servidor@`, `@cpf@`, `@qtd_meses@`, `@periodos@` (lista HTML de frações de 3 meses a partir de `dataIni`). Nomes da Gerente, Superintendente e Secretária vão literais no HTML, como no Access. Linhas Ciente / Data no final.

`@quinquenios@` e `@periodos@` entram como blocos HTML (parágrafos `- …;` / `; e` / `.`), não como texto simples.

Placeholders extras do concessório (além de `@cpf@`, `@cargo@`, `@lotacao@`, `@assunto@`, `@nome_servidor@`):

| Placeholder | Origem no Access |
|-------------|------------------|
| `@vinculo@` | parâmetro `vinculo` |
| `@link_acesso@` | `LinkAcesso` de `consultar_documento` no requerimento |
| `@evento_requerimento@` | `referenciaSEI` (texto da âncora) |
| `@inicio_gozo@` | `inicioGozo` em `CriarDespacho`; `dataIni` em `CriarDespachoProrrogacao` |
| `@quinquenios@` | HTML montado de `QUINQUENIOS_DESPACHOS` |
| `@qtd_meses@` | `insertMeses` |
| `@periodos@` | HTML de frações de 3 meses a partir de `dataIni` |

Placeholders só do concessório de prorrogação:

| Placeholder | Origem no Access |
|-------------|------------------|
| `@link_acesso_concessorio@` | `LinkAcesso` da consulta ao despacho anterior (`eventoProrrog`) |
| `@evento_concessorio@` | `eventoProrrog` (texto da âncora) |
| `@quinquenios_ordinais@` | `textoCompleto` — ex.: `1º e 2º (primeiro e segundo)` |
| `@periodos_usufruidos@` | `IPU` — períodos de gozo já usufruídos em linha (`… a … e de …`) |

No Access, o `LinkAcesso` do concessório anterior lê a resposta da consulta do **requerimento** (`reqlink_sei`), não a da consulta de prorrogação; o HTML mapeia a origem pretendida (`eventoProrrog`). O assunto vivo da API é o mesmo `@assunto@` dos outros concessórios (`Licença-prêmio`).

Cargo e endereçamento do indeferido seguem a mesma regra do concessório (`Professor -` → `, Classe `; `@vinculo@` no endereçamento). Corpo: `@link_acesso@` + `@evento_requerimento@` no requerimento; `@nome_cre@` no encaminhamento. Nomes da Gerente, Superintendente e Secretária vão literais no HTML, como no Access. Linhas Ciente / Data no final.

Placeholders extras do indeferido (além de `@cpf@`, `@cargo@`, `@lotacao@`, `@assunto@`, `@vinculo@`, `@link_acesso@`, `@evento_requerimento@`):

| Placeholder | Origem no Access |
|-------------|------------------|
| `@nome_cre@` | `insertCRE` montado de `DadosModulacao.CoordReg` pelo vínculo: `CENTRALIZADA` → `Centralizada`; senão `Coordenação Regional de Educação de ` + `StrConv(Mid(CoordReg, 5), vbProperCase)`. O parâmetro `nomeCRE` da função **não** entra no HTML |

No Access, `eventoProrrog` e `insertMeses` entram na assinatura da função e **não** no HTML. O número do documento gravado após a inclusão reusa o campo `eventoDespachoConcessorio`.

`@nome_cre@` no indeferido é o texto **inteiro** (`Centralizada` ou `Coordenação Regional de Educação de …`). Não confundir com a prorrogação sem saldo, em que `@nome_cre@` é só o nome da regional.

### Payload (browser → Portal → API)

No passo **Incluir no SEI**, o browser envia os campos do modal **e** `conteudo_secoes` com o HTML das duas áreas editáveis. O BFF usa esse HTML se Endereçamento e Corpo vierem preenchidos (`conteudo_secoes_editado_ou_none`); senão monta o template como no preview.

```json
{
  "processo": "00000.000000/2026-00",
  "vinculo_id": 12345,
  "qtd_meses_solicitado": 3,
  "evento_requerimento": "12345678",
  "conteudo_secoes": [
    {"Nome": "Endereçamento-assunto", "Conteudo": "..."},
    {"Nome": "Corpo do Texto", "Conteudo": "..."},
    {"Nome": "Data do Documento", "Conteudo": ""},
    {"Nome": "Nome e cargo/função do servidor", "Conteudo": ""}
  ]
}
```

`qtd_meses_solicitado` é opcional: `0` se o campo estiver vazio ou se **Não especificar meses** estiver marcado. O HTML do despacho não cita meses. O payload **não** inclui `evento_cre` — essa chave saiu de `eventos_json`. O browser envia só Endereçamento e Corpo; o BFF completa as duas seções vazias (data e nome/cargo) antes da API. Citações inseridas no preview vão no HTML do Corpo/Endereçamento (`<a href="{LinkAcesso}" target="_blank" rel="noopener noreferrer">{numero}</a>`).

### Comportamento de erro

- **Rollback:** falha no SEI → nada é gravado no banco.
- **Idempotência:** se `evento_despacho_suplic` já existir → HTTP 409, sem duplicar documento.
- **Acesso negado SEI:** processo precisa estar aberto na unidade `12479`.

```mermaid
flowchart LR
    Campos["Meses e requerimento"] --> Preview["POST preview_despacho"]
    Preview --> Editor["HTML editavel"]
    Editor --> Portal["POST salvar_dados_despacho"]
    Portal --> ApiLp["API LP JWT"]
    ApiLp --> SeiApi["sei_api/incluir_documento"]
    SeiApi --> SEI["SEI SOAP"]
    ApiLp --> Gravar["commit ProcessoLP + evento_despacho_suplic"]
```

### Resposta de sucesso (API)

```json
{
  "status": "success",
  "message": "Despacho gerado e incluído no SEI com sucesso.",
  "evento_despacho_suplic": "12345678",
  "link_documento": "https://sei.service.go.gov.br/..."
}
```

O Portal monta flash `success` com link clicável a partir de `link_documento`.

## Fora de escopo (features futuras)

- Ligar os HTML de concessório, indeferido e prorrogação sem saldo ao Elaborar despacho / status 8
- Despacho conclusivo SGDP (status 10): [despacho-sgdp.md](despacho-sgdp.md)
- Montar no Portal as listas `@quinquenios@` e `@periodos@` (hoje só no Access)
- Preenchimento de Data do Documento e assinaturas do SEI
- Demais chaves de `eventos_json` da etapa GEMOS (`evento_despacho_gemos`, `evento_anexo_gemos`). Certidão CORSET: [certidao-corset-e-relatorio-de-modulacao.md](certidao-corset-e-relatorio-de-modulacao.md)

## Arquivos no código

| Repositório | Arquivo |
|-------------|---------|
| Portal-SGDP | `app/services/sistema_de_licenca_premio/despacho_suplic.py` |
| Portal-SGDP | `app/routes/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| sgdp | `app/services/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |
| sgdp | `app/routes/api/sistema_de_licenca_premio/sistema_de_licenca_premio.py` |

## Relacionado

- [Sync processos SEI](../../../sgdp/docs/licenca-premio/sync-processos-sei.md)
- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
- [Encaminhar processo SUPLIC](encaminhar-processo-suplic.md)
- [Despacho conclusivo SGDP](despacho-sgdp.md)
- [Vínculo do interessado](../../../sgdp/docs/licenca-premio/vinculo-interessado.md)
- [Fluxograma do processo](fluxograma-processo.md)
