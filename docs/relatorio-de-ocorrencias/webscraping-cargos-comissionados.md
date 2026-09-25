# Webscraping — Cargos Comissionados

**Arquivo:** `Portal-SGDP/app/services/sistema_de_atualizacao_do_banco/webscraping/buscar_cargos_comissionados.py`

Extrai períodos de cargo em comissão do RHNet e grava `rhnet_cargos_comissao.xlsx`. O upsert no banco é feito separadamente por `updates/cargos_comissionados.py`.

---

## Fluxo diário

O script é projetado para rodar em rotina diária. Em cada execução verifica duas fontes:

```
┌─────────────────────────────────────────────────────────┐
│  Pergunta 1: Algum período aberto foi exonerado?         │
│  SGDP_CARGOS_COMISSOES WHERE data_fim IS NULL            │
│  → Dados da investidura já estão no banco                │
│  → Só precisa checar exoneração nova no RHNet            │
└───────────────────────┬─────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────┐
│  Pergunta 2: Existe investidura nova?                    │
│  SGDP_OCORRENCIAS NOT IN SGDP_CARGOS_COMISSOES           │
│  → Precisa scrape completo no RHNet (investidura + exo)  │
└───────────────────────┬─────────────────────────────────┘
                        │
                  Fila do dia
                        │
          ┌─────────────┴────────────────┐
          │                              │
   Períodos abertos              Investiduras novas
   (banco → pareamento)         + Exonerações
          │                      (Selenium → pareamento)
          └─────────────┬────────────────┘
                        │
             parear_investiduras_exoneracoes()  →  delta do dia
                        │
   Snapshot completo    │
   SGDP_CARGOS_COMISSOES (todos os registros)
                        │
             mesclar_banco_com_delta()
                        │
                  salvar_excel()
```

Se não houver nada para scrapear no RHNet, o Excel é gravado mesmo assim com o snapshot completo do banco.

---

## Excel = snapshot completo + delta do scrape

O arquivo `rhnet_cargos_comissao.xlsx` contém **todos** os registros de `SGDP_CARGOS_COMISSOES`, não só o que mudou no dia.

1. `buscar_todos_periodos_comissao` — carrega todos os períodos (abertos e fechados)
2. `montar_df_completo_do_banco` — converte para DataFrame
3. Scrape incremental gera o **delta** (investiduras novas + exonerações pareadas)
4. `mesclar_banco_com_delta` — aplica o delta por cima do snapshot, usando `ocorrencia_inicio_id_rhnet` como chave (mesma do upsert em `updates/cargos_comissionados.py`)

Duplicatas no Excel não são problema: o update verifica se o registro já existe antes de inserir/atualizar.

---

## Dois caminhos para o delta do pareamento

### Períodos abertos (`montar_df_de_periodos_abertos`)

Os dados já existem em `SGDP_CARGOS_COMISSOES` — `cargo_id`, `unidade_mdl`, `data_inicio`, etc. Não há necessidade de re-scrape da investidura. O Selenium é usado apenas para buscar exonerações do vínculo.

### Investiduras novas (`montar_df_de_scrape`)

Investiduras em `SGDP_OCORRENCIAS` que ainda não têm linha em `SGDP_CARGOS_COMISSOES`. Passam por scrape completo no RHNet: leitura do formulário de detalhe (`txtSucessor`, `txtCodigoUnAdmExerc`, datas).

---

## Seções do código

| # | Seção | Funções principais |
|---|-------|-------------------|
| 1 | Imports e configuração | constantes, `CAMPOS_INVESTIDURA`, `COLUNAS_CARGOS_COMISSAO` |
| 2 | Banco SGDP | `buscar_periodos_abertos`, `buscar_todos_periodos_comissao`, `buscar_investiduras_novas`, `buscar_exoneracoes_para_vinculos`, `montar_fila` |
| 3 | Selenium — navegação | `abrir_consulta_ocorrencias`, `preencher_cpf`, `selecionar_vinculo_e_consultar`, `filtrar_grid_por_identificador`, `selecionar_linha_na_grid`, `clicar_detalhar`, `aguardar_popup_ou_tratar_alerta`, `fechar_detalhe_e_voltar`, `detectar_e_aceitar_alerta` |
| 4 | Selenium — extração | `abrir_detalhe_na_grid`, `ler_campos_do_formulario`, `extrair_dados_investidura`, `extrair_dados_exoneracao` |
| 5 | Scraping em lote | `agrupar_por_servidor`, `processar_ocorrencias_servidor`, `scrape_lote` |
| 6 | Geração do Excel | `montar_df_completo_do_banco`, `montar_df_de_periodos_abertos`, `montar_df_de_scrape`, `montar_df_investiduras`, `montar_df_exoneracoes`, `parear_investiduras_exoneracoes`, `mesclar_banco_com_delta`, `salvar_excel` |
| 7 | Entrada principal | `buscar_cargos_comissionados`, `__main__` |

---

## Importações Selenium

Todas as funções Selenium vêm de `app.utils.selenium_utils` diretamente (não mais via `rhnet_utils`):

```python
from app.utils.selenium_utils import (
    iniciar_chrome, switch_to_window, switch_to_frame,
    click, click_on_invisible_element, send_keys, clear,
    get_input, remove_implicit_wait_for,
)
```

`acessar_rhnet` ainda vem de `rhnet_utils` (faz o login no portal RHNet após autenticação Expresso).

---

## Alertas RHNet (CPF inacessível)

Alguns CPFs retornam o alerta *"CPF inexistente ou Usuário não pode acessar dados desse CPF"*. O helper `detectar_e_aceitar_alerta` aceita o alerta, loga o texto e o grupo é ignorado sem travar o lote. O `scrape_lote` também trata `UnexpectedAlertPresentException` como fallback.

---

## Alerta Diploma legal (detalhe da ocorrência)

De forma **intermitente**, ao clicar **Detalhar** na grid de Consulta Ocorrências, o RHNet exibe um `window.alert()`:

> *"Não foi possível consultar Diploma legal."*

O diálogo abre **durante** um comando do ChromeDriver (`click`, `find_elements` ou `window_handles`). Esse comando executa JavaScript na página; o modal bloqueia o JS e a chamada HTTP não retorna. O `try/except` e o poll entre comandos não rodam. O bot fica parado até um clique manual em OK. Por isso parece aleatório.

### Tratamento no código

`AceitadorAlertasRhnet` sobe em `scrape_lote`, logo após `iniciar_chrome`, e encerra no `finally` antes de `driver.quit()`. Conecta no WebSocket do DevTools (`debuggerAddress`) — outra conexão, não a sessão Selenium presa — e chama `Page.handleJavaScriptDialog` com `accept: true` em `Page.javascriptDialogOpening`. O texto vai para um buffer com lock.

| Ponto | Função | Comportamento |
|-------|--------|---------------|
| Sessão do Chrome | `AceitadorAlertasRhnet` | Aceita o alert mesmo com o ChromeDriver no meio de um comando |
| Leitura do texto | `detectar_e_aceitar_alerta` | Consulta o buffer antes de `switch_to.alert` |
| Pós-clique Detalhar | `aguardar_popup_ou_tratar_alerta` | Diploma legal não encerra a espera do popup |
| Abertura do detalhe | `abrir_detalhe_na_grid` | Se o clique estourar por Diploma legal, segue para a espera do popup |
| Carregamento do formulário | `aguardar_formulario` | Diploma legal não interrompe; outros alertas sim |
| Fechamento / volta à grid | `fechar_detalhe_e_voltar` | `aceitar_alertas` drena o buffer e alertas ainda abertos |
| CPF inacessível | `processar_ocorrencias_servidor` | Continua ignorando o grupo; Diploma legal não ignora |

### Comportamento esperado

- Diploma legal: o diálogo fecha sozinho, a leitura do formulário continua. Log `warning` com o texto.
- Se o formulário não aparecer, o timeout mantém `status=erro` e o lote segue.
- Alerta de CPF inacessível continua ignorando o grupo, mesmo se o aceitador já tiver fechado o diálogo (o texto está no buffer).
- Demais ocorrências do mesmo servidor continuam sendo processadas.

---

## Performance (rotina diária)

Na rotina diária, o tempo total costuma ser **volume × tempo por item**, não uma etapa isolada lenta.

### Exonerações pendentes (não re-scrapear o histórico)

`buscar_exoneracoes_para_vinculos` traz só exonerações cuja `ocorrencia.id` **ainda não** está em `SGDP_CARGOS_COMISSOES.ocorrencia_fim_id_rhnet`. Exonerações que já fecharam períodos anteriores não entram na fila do dia.

### Um único caminho de navegação (sem atalhos de URL)

Investidura e exoneração usam exatamente o mesmo fluxo — o mesmo que um usuário faria manualmente: Consulta Ocorrências → filtra a grid pelo identificador → seleciona a linha → clica Detalhar → lê o popup. `agrupar_por_servidor` junta as duas categorias por `(cpf, vinculo)`, então cada servidor é visitado **uma vez** e todas as suas ocorrências (investiduras e exonerações) são processadas na mesma sessão, na ordem em que aparecem na fila.

URLs construídas manualmente (ex.: `MntOcorrenciaExclusao&idOcorrencia=...&CPF=...`) foram removidas: elas funcionavam só às vezes e, quando o servidor real não tinha aquela combinação de parâmetros disponível, retornavam página de erro.

### Implicit wait

O Chrome mantém `implicit_wait=3` (padrão do `iniciar_chrome`). Sem isso, o login Expresso/`acessar_rhnet` falha ao clicar em "RHNet" antes da página carregar. Esperas explícitas (`WebDriverWait` no filtro da grid e no formulário) usam `remove_implicit_wait_for` para não somar implicit + timeout.

### Popup de detalhe: XPath posicional era instável

`clicar_detalhar` localizava o botão "Detalhar" (`name="Consultar"` no HTML, `onclick="verificaFase(...)"`) por `/html/body/form/center/input[4]`. Esse XPath conta o 4º `<input>` filho direto de `<center>` — mas antes do botão existe uma quantidade **variável** de campos ocultos `<input type="hidden" name="listaToco">` (um por rubrica de IPASGO/afins vinculada ao servidor), que muda por registro. Em alguns servidores o índice `[4]` caía certo no botão; em outros caía num campo oculto, que nunca satisfaz `EC.element_to_be_clickable` (não é visível) — daí o timeout e a necessidade de clique físico manual para desengasgar o bot.

Fix: localizar o botão pelo conteúdo, não pela posição — `//input[@name='Consultar' and contains(@onclick, 'verificaFase')]`, com `WebDriverWait` + `EC.element_to_be_clickable` antes do clique nativo (`click`). Correção isolada em `buscar_cargos_comissionados.py`, sem alterar `selenium_utils.py` (compartilhado por outros sistemas do Portal-SGDP).

`aguardar_popup_de_detalhe` também espera a 2ª janela existir antes de `switch_to_window(driver, -1)` — sem isso, se o popup ainda não tivesse aberto, o código lia campos da janela errada e a extração voltava vazia sem erro.

Resultado do teste isolado (3 investiduras, popup desde o início): 7.3s no total (antes: 12-13s **por item**, com timeouts e necessidade de clique manual).

---

## Extração de exonerações

A exoneração usa a mesma navegação da investidura (grid + Detalhar). O select `<select name="vinculo">` é lido do popup de detalhe; o 2º segmento do seu `value` (ex.: `239788,1395,1719`) é o `cargo_id`.

---

## Pareamento investidura ↔ exoneração

`parear_investiduras_exoneracoes` busca para cada investidura uma exoneração com mesmo `(vinculo_id, cargo_id)` e `data_fim` dentro da janela da investidura. Regras:

- A exoneração deve ter `data_fim >= data_inicio` da investidura.
- O `ocorrencia_fim_id_rhnet` deve ser menor que o da próxima investidura no mesmo cargo.
- Cada exoneração só pode ser usada uma vez (`usada=True` após o pareamento).
- Última investidura do vínculo sem exoneração disponível → `data_fim` nulo (período aberto).

---

## Para testar com um único vínculo

Na seção 7, substitua `montar_fila()` por `montar_fila(VINCULO_ID_TESTE)`. O comentário já está no código.

## Para reprocessar tudo do zero

Zere a tabela `SGDP_CARGOS_COMISSOES`. O `buscar_investiduras_novas` encontrará todas as investiduras como novas na próxima execução.

> A flag `FORCAR_CARGA_COMPLETA` foi removida — não existia lógica limpa para ela; o comportamento equivalente é zerar a tabela.

---

## Erro conhecido: "Erro ao buscar nível de acesso" (não corrigido, só documentado)

Às vezes a rotina falha no meio do scrape e o painel mostra "Erro ao buscar nível de acesso.", com redirect para `/home`. O log real é `Erro ao buscar nível de acesso: Message:` — esse `Message:` sem texto é a assinatura de uma exceção do **Selenium** (`TimeoutException` etc.), não de um erro de rede ou de banco.

**Por que a mensagem é enganosa**: o decorator `acesso_requerido` em `Portal-SGDP/app/utils/acessos_utils.py` (linhas 91-127) engloba `return f(*args, **kwargs)` — a rota inteira, incluindo todo o scrape — dentro do mesmo `try` da checagem de nível de acesso. Qualquer exceção não tratada no scrape cai nesse `except` genérico e é rotulada como falha de nível de acesso.

**Hipótese mais provável**: `TimeoutException` em `realizar_login_with_credentials` (`Portal-SGDP/app/utils/expresso_utils.py`, linha 153), que espera só 5s pela página pós-login no Expresso. Essa falha já foi reproduzida manualmente 2 vezes em 4 tentativas durante testes isolados — login intermitentemente mais lento que 5s.

**Por que não foi corrigido ainda**: `acessos_utils.py` e `expresso_utils.py` são compartilhados por outros sistemas do Portal-SGDP; qualquer mudança ali (aumentar timeout, adicionar retry, ou estreitar o `try` do decorator) precisa de validação própria, fora do escopo do fix de cargos comissionados.
