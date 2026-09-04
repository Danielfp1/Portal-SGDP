# Ficha de Análise — Licença Prêmio

## Visão Geral

A **Ficha de Análise** é o documento principal gerado durante a análise de um processo de Licença-Prêmio pela SUPLIC. Ela substitui o formulário do antigo sistema legado em Access que gerava o mesmo PDF. O objetivo da migração foi manter fidelidade ao modelo original ao mesmo tempo em que se elimina o trabalho manual de coleta de dados que o sistema já possui.

---

## Onde acessar

```
GET /sistema_de_licenca_premio/ficha_de_analise?vinculo_id=<id>&processo=<protocolo-sei>
```

> Atualmente restrita ao perfil **Desenvolvedor (11)**. Será expandida para **Analista SUPLIC** após homologação.

A tela deve ser aberta a partir de um processo LP já atribuído ao analista — os parâmetros `vinculo_id` e `processo` são obrigatórios para o pré-preenchimento automático.

---

## Campos e fontes

### Card 1 — Servidor (somente leitura)

| Campo exibido | Fonte |
|---|---|
| Nome | `Servidor.nome` |
| CPF | `Servidor.cpf` |
| Cargo | `Vinculo.cargo.descricao` |
| Lotação | `Modulacao.unidade.nome_folha` |
| CRE | `Modulacao.unidade.coordenacao_regional.nome` |
| Habilitação | `Servidor.escolaridade` |
| Nomeação | `Vinculo.data_inicio` (data de início do vínculo = posse/nomeação) |
| Idade | Calculada de `Servidor.data_nascimento` |

Esses dados são carregados via `POST /sistema_de_licenca_premio/buscar_dados_ficha` ao abrir a página.

### Card 2 — Dados do Processo

| Campo | Origem | Editável |
|---|---|---|
| Nº Processo SEI | Query param `?processo=` | Não (readonly) |
| Nº Evento (Requerimento) | `ProcessoLP.eventos_json.evento_requerimento` | Sim — obrigatório se ausente |
| Processo de Aposentadoria | `RankingLP.processo_aposentadoria` | Sim (pode corrigir) |
| Qtd Licenças (meses) | `ProcessoLP.qtd_meses_solicitado` | Sim |
| Data inicial do gozo | — | Sim (analista preenche) |
| Tipo (Adm./Judicial) | — | Sim — radio manual (futuro: derivar de `ProcessosGoiasprev.classficacao`) |
| Gera Contrato | — | Sim — checkbox |
| Motivação / Observação | — | Sim — observação livre do analista |

> **Nº Evento**: se `evento_requerimento` estiver nulo no `ProcessoLP.eventos_json`, um aviso amarelo aparece solicitando que o analista preencha. O número é necessário para o **Despacho Concessório**.

### Card 3 — Movimentações

Datas dos atos administrativos. Todos manuais. Campos: Contrata, Nomeia, Exonera, Rescinde, Enquadra, Opção, Cancela Opção.

> **Nomeia (posse)** no PDF (campo estático) vem de `Vinculo.data_inicio`. O campo "Nomeia" do Card 3 é um ato administrativo adicional (movimentação de pessoal).

---

## Geração do PDF

Rota: `POST /sistema_de_licenca_premio/emitir_ficha_de_analise`

O PDF é montado por `gerar_ficha_de_analise_pdf_bytes` que:

1. Re-busca dados do servidor via `buscar_dados_do_servidor_service(vinculo_id)`.
2. Busca afastamentos via API (`buscar_afastamentos_lp_novo`).
3. Busca averbações via API (`buscar_lp_averbacoes`).
4. Busca quinquênios via `buscar_quinquenios_calculo_service(vinculo_id)`.
5. Injeta `analista_nome` da sessão (`session["servidor"]["nome"]`).
6. Combina com os campos do formulário enviados via POST JSON.

---

## Endpoints BFF

| Rota | Método | Descrição |
|---|---|---|
| `/sistema_de_licenca_premio/ficha_de_analise` | GET | Abre a tela |
| `/sistema_de_licenca_premio/buscar_dados_ficha` | POST | Retorna dados consolidados para pré-preenchimento |
| `/sistema_de_licenca_premio/emitir_ficha_de_analise` | POST | Gera e retorna o PDF |

---

## Fluxo esperado (futuro)

```
Processos Atribuídos a Mim
    → clica "Ficha de Análise" no processo
    → GET /ficha_de_analise?vinculo_id=&processo=
    → JS busca dados consolidados (servidor + ProcessoLP + RankingLP)
    → analista ajusta o necessário e clica "Emitir PDF"
    → PDF abre no modal
```

O link da tela de **Processos Atribuídos a Mim** → Ficha ainda está pendente de implementação.

---

## Permissões

| Perfil | Acesso |
|---|---|
| Desenvolvedor (11) | Completo, incluindo botões de PDF de teste |
| Analista SUPLIC (2) | Pendente — será habilitado após homologação |

---

## Pendências

- Link de abertura da ficha em **Processos Atribuídos a Mim**.
- Derivar campo **Tipo** (Adm./Judicial) de `ProcessosGoiasprev.classficacao` quando a regra for definida.
- Expandir permissão para Analista SUPLIC.
