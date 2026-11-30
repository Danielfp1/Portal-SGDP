# Licença Prêmio — Cadastro de ocorrências GEVAN e GEFOP

**Data:** 02/10/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`  
**Status:** GEVAN em uso; GEFOP em desenvolvimento  
**Telas:** Cadastrar Ocorrência GEVAN, Cadastrar Ocorrência GEFOP

## Objetivo

A GEVAN cadastra ocorrências manuais (com PDF na pasta Z) para servidores do ranking de Licença Prêmio. A GEFOP analisa esses registros e, depois de validar, insere a ocorrência no RHNet via bot (Selenium).

A inclusão manual de **Licença-Prêmio** no modal de Cálculo é outro fluxo: [inclusao-manual-afastamento-lp.md](inclusao-manual-afastamento-lp.md).

## Perfis e cards da home

O card **Cadastrar Ocorrência GEVAN** aparece para os papéis 2, 3, 5, 6, 8, 9, 10 e 11 (`acesso_card_ocorrencia_gevan_lp`). A GEFOP (7) não vê esse card. O card **Cadastrar Ocorrência GEFOP** fica só para 7 e 11 (`acesso_card_ocorrencia_gefop_lp`), entre o da GEVAN e **Lançar e Comunicar**. O 11 entra pelo helper `acesso_exclusivo_lp`.

| `nivel_acesso_id` | Papel | Card GEVAN | Card GEFOP |
|-------------------|-------|------------|------------|
| 2 | SUPLIC | sim | |
| 3 | Atribuidor SUPLIC | sim | |
| 5 | CORSET | sim | |
| 6 | GEVAN | sim | |
| 7 | GEFOP | | sim |
| 8 | GEMOS | sim | |
| 9 | Analista Final | sim | |
| 10 | SGDP | sim | |
| 11 | Desenvolvedor | sim | sim |

A GEFOP não vê o card da GEVAN. As rotas não ganham gate: `GET /cadastrar_ocorrencia_gevan` continua só com login; `GET /cadastrar_ocorrencia_gefop` continua no nível "Analista 2". Sem permissão de card, o card **não aparece** (não há card cinza “Indisponível” na home LP).

## Fluxo

```mermaid
flowchart TD
    Ranking[SGDP_SISTEMA_LP_RANKING] --> Filtro[Exclui vinculos em SGDP_PROCESSOS_GOIASPREV]
    Filtro --> Gevan[GEVAN cadastra ocorrencia e anexa PDF]
    Gevan --> Afast[SGDP_SISTEMA_LP_AFASTAMENTOS]
    Gevan --> PastaZ[Pasta Z pdfs_gevan]
    Gevan --> Verif[RankingLP.verificado]
    Verif --> Gefop[GEFOP analisa e valida]
    Gefop --> Rhnet[Bot Selenium grava no RHNet]
```

1. A GEVAN trabalha a lista do ranking (servidores ainda não verificados).
2. Cadastra a ocorrência manual, anexa o PDF e grava em `SGDP_SISTEMA_LP_AFASTAMENTOS`.
3. Marca o servidor como verificado (ou “sem ocorrências”).
4. A GEFOP vê só os já verificados, analisa o registro manual e valida.
5. Com a validação, o bot insere a ocorrência no RHNet.

## Tela Cadastrar Ocorrência GEVAN

**Rota GET:** `/sistema_de_licenca_premio/cadastrar_ocorrencia_gevan`

**Atualizar**, na barra de filtros, recarrega a página.

### O que a tela faz

Lista servidores de `SGDP_SISTEMA_LP_RANKING` que ainda não foram verificados (`verificado` nulo). Ficam de fora:

- quem já tem processo de aposentadoria em `SGDP_PROCESSOS_GOIASPREV`;
- quem está marcado como aposentado no ranking (`aposentado = 0` exigido);
- vínculo encerrado (`data_fim` preenchida e já passada);
- sem busca, quem não tem saldo (`meses_adquiridos - meses_usufruidos <= 0`). Com busca, o servidor aparece mesmo sem saldo.

Na listagem o usuário pode:

- filtrar por CRE, cargo, busca e lock;
- travar o vínculo em análise (lock);
- cadastrar ocorrência manualmente no modal (tipo, datas, diploma legal e PDF);
- marcar o servidor como **sem ocorrências**;
- enviar o servidor para a fila da GEFOP (`RankingLP.verificado = "1"`).

### PDF na pasta Z

O Portal grava o arquivo em:

```text
Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Licença-Prêmio\pdfs_gevan\{vinculo_id}\{timestamp}_{nome_original}.pdf
```

A API não recebe o binário: só persiste o caminho em `SGDP_SISTEMA_LP_AFASTAMENTOS.caminho_pdf`. A leitura usa `GET /sistema_de_licenca_premio/ver_pdf_gevan/<id>`.

### Valores gravados em `SGDP_SISTEMA_LP_AFASTAMENTOS`

| Coluna | Valor |
|--------|-------|
| `vinculo_id` / `cpf` | do vínculo selecionado |
| `data_de_inicio` / `data_de_termino` | do formulário |
| `tipo_de_ocorrencia` | nome da licença, sem o sufixo `registro_manual` |
| `origem` | `gevan` |
| `tipo_afastamento` | sigla derivada do tipo (ver tabela abaixo) |
| `caminho_pdf` | caminho no Z: |
| `sujeito_confirmacao` | `True` |
| `usuario_id` | usuário logado |
| `detalhes` | JSON com diploma, órgão de destino e observação |

Exemplos de `tipo_de_ocorrencia`:

- `"Licença para Tratamento de Saúde"`
- `"Licença para Atividade Política sem Remuneração"`

O cadastro grava o nome da licença. O script `app/scripts/licença_premio/tirar_sufixo_registro_manual_afastamentos.sql` preenche `origem` quando ela ainda está vazia e tira `registro_manual` do fim das linhas antigas. `sujeito_confirmacao` não muda.

`buscar_afastamentos_lp_novo` (tabela **Ocorrências de Afastamentos** na Análise) lista o nome da licença. A linha nova segue amarela por `sujeito_confirmacao`, com **Confirmar** desmarcado.

### `tipo_afastamento` derivado do tipo

| Tipo informado (resumo) | `tipo_afastamento` |
|-------------------------|--------------------|
| Disposição / atividade política / aprimoramento (casos de conferência) / averbação | `VERIFICAR` |
| Demais disposições | `DISP` |
| Licença por Motivo de Afastamento do Cônjuge | `LAC` |
| Licença para Tratar de Interesses Particulares | `LIP` |
| Licença para Tratamento de Saúde | `LMA` |
| Licença por Motivo de Doença em Pessoa da Família | `LMB` |
| Licença-Prêmio | `LP` |
| Mandato | `MAND` |
| Demais tipos manuais GEVAN | `MANUAL_GEVAN` |

### `RankingLP.verificado`

| Valor | Significado | Onde aparece |
|-------|-------------|--------------|
| `NULL` | pendente | lista GEVAN |
| `"1"` | verificado pela GEVAN | lista GEFOP |
| `2` | sem ocorrências | sai da fila GEVAN |

## Tela Cadastrar Ocorrência GEFOP

**Rota GET:** `/sistema_de_licenca_premio/cadastrar_ocorrencia_gefop`  
**Card na home:** GEFOP (7) e Desenvolvedor (11). A rota continua no nível "Analista 2".

**Atualizar**, na barra de filtros, recarrega a página.

### O que a tela vai fazer

1. Listar os servidores já verificados pela GEVAN (`RankingLP.verificado = 1`). Valem os cortes de processo em `SGDP_PROCESSOS_GOIASPREV`, aposentado e vínculo encerrado, mas não o de saldo: todo verificado aparece, mesmo com saldo 0.
2. Abrir a análise do vínculo, comparando ocorrências do RHNet, do Access e o registro manual da GEVAN (incluindo o PDF anexado).
3. Validar o registro manual (`detalhes.validado = "sim"`).
4. Depois de validado, inserir a ocorrência no RHNet via bot Selenium.

A GEFOP não faz upload de PDF: só consulta o arquivo já gravado pela GEVAN.

## Rank e ordenação (GEVAN e GEFOP)

O Rank é a posição no ranking geral: todos os servidores de `SGDP_SISTEMA_LP_RANKING` não aposentados, com vínculo ativo e sem processo em `SGDP_PROCESSOS_GOIASPREV`, com ou sem saldo. A ordem segue a pontuação (mesma fórmula do painel), com desempate pela idade. O número não muda com verificado, CRE, cargo, lock ou busca: buscar um CPF mostra a mesma posição da lista completa. Não é o número do painel, que conta só quem tem saldo e não exclui vínculo encerrado nem processo GoiasPrev.

Cada coluna ordena pelo valor exibido. Processo inclui o processo vindo do SEI (`RegistroInteressados`). Empate segue o Rank.

## Tabelas

### `SGDP_SISTEMA_LP_AFASTAMENTOS`

| Coluna | Uso neste fluxo |
|--------|-----------------|
| `tipo_de_ocorrencia` | nome da licença, sem o sufixo `registro_manual` |
| `origem` | `gevan` |
| `tipo_afastamento` | sigla (`LMA`, `LIP`, `DISP`, …) |
| `caminho_pdf` | caminho do PDF no Z: |
| `detalhes` | diploma legal, órgão, observação; GEFOP grava `validado` |
| `sujeito_confirmacao` | `True` no cadastro GEVAN |
| `usuario_id` | quem cadastrou |

### `SGDP_SISTEMA_LP_RANKING`

| Coluna | Uso neste fluxo |
|--------|-----------------|
| `vinculo_id` | servidor da lista |
| `aposentado` | excluído se verdadeiro |
| `verificado` | fila GEVAN × fila GEFOP |
| `meses_adquiridos` / `meses_usufruidos` | recorte de quem ainda tem saldo (só GEVAN, sem busca) |

### `SGDP_PROCESSOS_GOIASPREV`

Servidores com processo de aposentadoria nesta tabela **não entram** nas listas GEVAN/GEFOP (anti-join por `vinculo_id`).

## Rotas

Prefixo Portal: `/sistema_de_licenca_premio`  
Prefixo API: `/api/sistema_de_licenca_premio`

| Função | Portal | API |
|--------|--------|-----|
| Home (cards) | `GET /` | — |
| Tela GEVAN | `GET /cadastrar_ocorrencia_gevan` | `POST /buscar_dados_ranking` (`apenas_verificados=false`) |
| Tela GEFOP | `GET /cadastrar_ocorrencia_gefop` | `POST /buscar_dados_ranking` (`apenas_verificados=true`) |
| Cadastrar ocorrência + PDF | `POST /cadastrar_ocorrencia_manual_gevan` | `POST /incluir_ocorrencia_gevan_manual` |
| Excluir ocorrência manual | `POST /excluir_ocorrencia_manual_gevan` | `POST /excluir_ocorrencia_gevan_manual` |
| Histórico do vínculo | `POST /get_ocorrencias_manuais_vinculo` | `POST /get_ocorrencias_manuais_vinculo` |
| Lock do vínculo | `POST /controle_lock_vinculo` | `POST /gerenciar_lock` |
| Sem ocorrências | `POST /marcar_sem_ocorrencias` | `POST /marcar_sem_ocorrencias` |
| Enviar para GEFOP | `POST /verificar_servidor_gevan` | `POST /verificar_servidor_gevan` |
| Ver PDF | `GET /ver_pdf_gevan/<id>` | `GET /buscar_caminho_pdf/<id>` |
| Validar ocorrência | `POST /validar_ocorrencia_vinculo` | `POST /validar_ocorrencia_vinculo` |
| Ocorrências validadas | `POST /get_ocorrencias_validadas_vinculo` | `POST /get_ocorrencias_validadas_vinculo` |
| Gravar no RHNet | `POST /cadastrar_ocorrencia_lp_rhnet` | (Selenium no Portal; confirmação na API) |

O Portal atua como BFF: templates e upload no Z:; persistência e ranking na API `sgdp`.

## Organização do código (split por área)

Desde o refactor de split, o Licença Prêmio usa **um blueprint por repo** e **dois arquivos de ocorrências** (`ocorrencias_lp.py` rotas + services) — URLs e nomes de endpoint não mudam.

| Área | Quem costuma editar | Portal (`app/.../sistema_de_licenca_premio/`) | sgdp (`app/.../sistema_de_licenca_premio/`) |
|------|---------------------|-----------------------------------------------|---------------------------------------------|
| Core LP (home, cálculo, ficha, atribuir processo, despacho SEI, PDFs) | Daniel | `sistema_de_licenca_premio.py` (rotas + services) | `sistema_de_licenca_premio.py` (rotas API + services) |
| Ocorrências LP (ranking, lock, PDF, cadastro manual, validação, RHNet) | Gabriel | `ocorrencias_lp.py` (rotas + services) | `ocorrencias_lp.py` (rotas API + services) |

Dentro de `ocorrencias_lp.py`, seções comentadas: **Ranking e lock**, **Inclusão manual (PDF)**, **Validação e RHNet**.

Padrão de registro:

- O arquivo principal define o blueprint e importa `ocorrencias_lp` **no final** (`# noqa: F401`).
- `ocorrencias_lp.py` importa o blueprint do principal e declara as rotas.

Outros módulos já extraídos (core): `cadastrar_ocorrencia_lp_rhnet.py` (Portal), `sync_processos_sei.py` e `registro_interessados_lp.py` (sgdp).

Branches LP: ver regra `licenca-premio-branches.mdc` (`dashboard_licenca_premio` no sgdp, `sistema_de_licenca_premio` no Portal).

## Documentação relacionada

- [Inclusão manual de Licença-Prêmio](inclusao-manual-afastamento-lp.md)
- [Certidão CORSET e relatório de modulação](certidao-corset-e-relatorio-de-modulacao.md)
- [Atribuir Processo](atribuir-processo.md)
- [Restrição de atribuição por perfil](atribuicao-por-perfil.md)
