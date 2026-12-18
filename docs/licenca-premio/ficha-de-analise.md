# Análise — Licença Prêmio

**Data:** 21/10/2026  
**Repositórios:** `sgdp`, `Portal-SGDP`

A página **Análise** muda conforme o `status_id` do processo (IDs não mudam):

- **1 Análise SUPLIC:** vínculo, servidor, tabelas de cálculo, **Recalcular**, coluna **Confirmar** e **Elaborar despacho**. A busca e a troca de vínculo ficam no modal **Buscar servidor**. Com `vinculo_id` já gravado, o modal abre em **Não é esse vínculo ou servidor?**. Com vínculo e processo, também aparecem os cards Dados do Processo e Movimentações e **Emitir PDF**. Sem vínculo, a página continua pedindo o servidor. **Enviar ao SEI** não fica na página: só no modal do PDF, e só quando há processo.
- **5 Correção:** os cards da ficha, **Recalcular**, coluna **Confirmar**, **Considerar** editável, **Emitir PDF** e, com processo e vínculo, **Elaborar despacho**. Na listagem o botão é **Analisar**, o mesmo do status 1. Com `motivo_ajuste` preenchido, o texto aparece no topo da ficha, só leitura. **Enviar ao SEI** fica no modal do PDF. Com `evento_ficha_analise` já gravado, o envio pede confirmação para excluir a ficha antiga e incluir a nova. Se a linha veio do Voltar para correção, o alerta cita o nome do status de volta. Sem esse retorno, o alerta avisa que, se o SEI aceitar, o processo vai para a Análise Final. O primeiro envio, sem número, não abre esse alerta.
- **7 Indeferido:** vínculo e servidor; **Elaborar despacho**. Sem Recalcular e sem cards da ficha.
- **8 Despacho Concessório:** vínculo e servidor. Sem a chave do bloco: **Gerar despacho concessório**. Com `pendente`: **Incluir no bloco** (modal curto, só o select). Com o id do bloco: texto **Aguardando assinatura**, sem botão. Sem Recalcular e sem cards da ficha. O modal de gerar não tem select de modelo. Mostra o modelo em texto e os campos **Início do gozo** e **Meses concedidos**, editáveis, abertos com a ficha. Zero nesse campo troca o texto para **Sem período aquisitivo a usufruir**, sem data obrigatória e sem bloco. Um número maior que zero devolve o concessório, com a data que estava no modal. `evento_requerimento` e `evento_ficha_analise` já no JSON: o modal só mostra o link (sem select). Se faltar a ficha, pede o número deste processo. Na prorrogação, o concessório anterior é sempre número digitado (outro processo; sem select deste processo). O número anterior, sozinho, não troca o botão da página.

O PDF continua sendo o documento principal da SUPLIC (substituto do Access). O cálculo no PDF usa os quinquênios já persistidos (`buscar_quinquenios`). A página avulsa `/calculo` não existe.

## Onde acessar

```
GET /sistema_de_licenca_premio/ficha_de_analise?processo=<protocolo-sei>&cpf=<cpf>
GET /sistema_de_licenca_premio/ficha_de_analise?vinculo_id=<id>&processo=<protocolo-sei>
```

Entrada principal: botão **Analisar** (status 1 ou 5) em [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md). Status 1: `processo` e `cpf`; `vinculo_id` na query se a row já tiver. Status 5: `vinculo_id` + `processo`.

O card da home continua apontando para a mesma rota (sem query). Sem processo, buscar por CPF ou nome e escolher o vínculo não chama `associar_vinculo` e não grava `ProcessoLP`. `history.replaceState` atualiza `vinculo_id`. Com vínculo: tabelas, **Recalcular**, coluna **Confirmar**, cards da ficha e **Emitir PDF**. **Enviar ao SEI** e **Elaborar despacho** ficam ocultos. **Meses concedidos** abre com o saldo do ranking quando ele é maior que zero; saldo zero, negativo ou vínculo sem ranking deixa o campo em branco. Sem processo, data vazia, tipo sem marcação, meses em branco e zero não bloqueiam o **Emitir PDF**. Data ou tipo preenchidos com valor inválido, e meses negativo ou texto, continuam recusados. Nº Processo SEI fica em branco e readonly. **Voltar** vai para a home. `buscar_dados_ficha` com `processo` vazio devolve servidor, idade, `processo_aposentadoria` e `saldo_meses`, com `status_id` nulo, `qtd_meses_concedido` nulo e sem eventos.

Com processo, `buscar_dados_ficha` devolve `status_id`: **Recalcular**, a coluna **Confirmar** e **Considerar** editável nos status 1 e 5. **Elaborar despacho** nos status 1, 5, 7 e 8 (no 8 o rótulo segue o bloco: **Gerar despacho concessório**, **Incluir no bloco** ou o texto **Aguardando assinatura**). Cards da ficha e **Emitir PDF** nos status 1 e 5, quando há vínculo. **Enviar ao SEI** não fica na página; o modal do PDF oferece o botão quando a página tem processo. Na ficha sem processo, o preview do PDF não recebe `onEnviarSei`. Elaborar despacho não exige data inicial do gozo nem Tipo.

`voltar_href`: listagem, se a tela abriu com `processo`; senão, home do LP.

**Atualizar** fica ao lado do título **Análise**, em qualquer status. O clique recarrega a mesma URL. **Confirmar**, **Considerar** e os campos da ficha ainda não gravados saem da tela, sem confirmação. Não recalcula quinquênios nem licenças usufruídas.

Abaixo do título, a faixa de aposentadoria só aparece com data. Publicação hoje ou no passado, ou `data_retroativa` preenchida: **Servidor(a) aposentado(a)**. Publicação só no futuro, sem retroativa: **Aposentadoria prevista**. Só o número do processo, ou só a data de exclusão do vínculo, não gera faixa. O texto fica centralizado, em `1.75rem` e `rgba(220, 53, 69, 0.55)`, e a coluna `.ficha-container` ganha borda sólida de 4px `#dc3545`. A faixa não bloqueia **Emitir PDF**, despacho nem envio ao SEI, e o PDF não a leva.

Na abertura, se o SQL Server devolver deadlock (1205), a API repete até 3 vezes a busca da ficha e as quatro listas (quinquênios, licenças usufruídas, afastamentos e averbações). Se as três falharem, a seção mostra o mesmo texto de erro de hoje. **Recalcular**, **Emitir PDF**, **Enviar ao SEI** e gravar a ficha continuam com uma tentativa.

Com `?processo=` na URL, o número aparece no topo (abaixo do título **Análise**) e, nos modais **Despacho** e preview do PDF, abaixo do título com o rótulo **Processo:**. Clique abre o processo no SEI (`POST /get_link_processo` com `"inline": true` — sem flash/reload). Falha: alerta na página, no modal Despacho ou no header do PDF, conforme o contexto. O input readonly **Nº Processo SEI** do card (status 1 e 5) permanece.

## Vínculo no status 1

Sem `vinculo_id` na URL, a página não redireciona. O modal **Buscar servidor** abre sozinho. O analista busca o servidor (CPF da linha pré-preenche) e escolhe o vínculo. A busca por CPF/nome no modal chama `POST /sistema_de_licenca_premio/buscar_servidor_por_termo` (body `{ "termo", "buscar_ativos" }`) — BFF da API LP, via `url_busca_servidor` em `_scripts_busca_vinculos.html`. O checkbox **Buscar vínculos ativos** fica abaixo do campo e nasce marcado. Marcado, a lista é a de vínculo sem exclusão ou com exclusão hoje ou no futuro. Desmarcado, só exclusão anterior a hoje, no formato `dd/mm/aaaa a dd/mm/aaaa - cargo - [número]`, da exclusão mais recente para a mais antiga. Com CPF completo, marcar ou desmarcar busca de novo. Reabrir o modal volta o checkbox para marcado e, com CPF completo, busca os ativos. O card mostra **Data de exclusão** quando `data_fim_vinculo` vem preenchida. Não usa o endpoint do Relatório de Ocorrências nem o `buscar_dados_do_servidor` por `vinculo_id` (Recalcular / despacho / PDF). O card **Servidor** só mostra os dados, sem o formulário. `POST /sistema_de_licenca_premio/associar_vinculo` grava `ProcessoLP.vinculo_id` e `RegistroInteressados`, sem incluir documento no SEI. A listagem continua **Analisar** até existir despacho.

**Não é esse vínculo ou servidor?** é botão amarelo (`btn-warning`) com lápis, centralizado no card Servidor. **Cadastrar ocorrência** fica centralizado na largura da página, abaixo de **Ocorrências de Afastamentos**. **Elaborar despacho** e **Emitir PDF** ficam centralizados lado a lado, no fim da ficha. Cargo com `cargo_faz_parte_da_licenca` falso permanece no select, em vermelho (`#dc3545`), com o sufixo `(Cargo não faz parte da licença)`, sem `disabled`. Escolhê-lo devolve o select ao vínculo permitido anterior, ou a **Selecione o vínculo** quando ainda não há um. Sem vínculo na página, a abertura marca o primeiro permitido. Se nenhum for permitido, fica em **Selecione o vínculo** e a ficha não carrega o servidor. Vínculo já aberto na URL continua carregando. A mesma regra do select vale na consulta de processo, nos despachos concessórios e em processos atribuídos a mim. O Relatório de Ocorrências não filtra. A flag é verdadeira para `Cargo.id` 1 a 8 (Professor I, II, III e IV, e Professor Assistente A, B, C e D) ou `cargos_grupos_id` 19 (Apoio Administrativo - SEDUC: 373, 374, 375, 3251, 3296 e 3677).

Com `vinculo_id` já na URL, o botão abre o mesmo modal. A escolha atualiza o card e o de cálculo. A busca não associa sozinha: o select começa em **Selecione o vínculo** e a troca ocorre no `change`, no mesmo `POST /associar_vinculo`. O body manda `processo_lp_id` da linha aberta e o BFF repassa esse id. Com duas ou mais linhas ativas, a gravação fica nessa linha. Depois do sucesso, o modal fecha e `history.replaceState` atualiza `vinculo_id`. Falha (409 de despacho já gravado, linha ambígua ou outra recusa da API): flash `error` e a página recarrega no vínculo anterior, para o modal de flash. O mesmo link vale na ficha sem processo, depois que o vínculo foi escolhido. Sem vínculo, o card também tem o botão **Buscar servidor**, que reabre o modal.

## Recalcular (status 1, status 5 e ficha sem processo)

Nos status 1 e 5, e na ficha sem processo, **Recalcular** e a coluna **Confirmar** aparecem. **Considerar** fica editável. Linha amarela (`sujeito_confirmacao` 1): o checkbox entra no Recalcular. DISP, CESS e MAND têm caixa editável também com flag 0 ou vazio, sem amarelo; o 1 não marca a caixa sozinho. MAND é o texto "Afastamento para Exercício de Mandato Eletivo Sem Opção pela Remuneração do Cargo Efetivo". Desmarcada, a linha fica na tabela e fora do cálculo. A marca do último Recalcular volta marcada. As demais já vêm marcadas e travadas. No título da coluna, uma caixa marca ou desmarca as caixas editáveis daquela tabela (DISP, CESS, MAND e as amarelas), em afastamentos e em licenças-prêmio concedidas. Ela fica marcada quando todas estão, vazia quando nenhuma está e no meio quando só uma parte está. Um clique com todas marcadas desmarca as editáveis; nos outros casos marca todas. As travadas não mudam. A caixa só aparece com a coluna e quando existe caixa editável. A marcação nova só muda quinquênios e o PDF depois do Recalcular. O PDF de afastamentos continua sem as linhas que ficaram de fora. Na ficha sem processo, Recalcular e Confirmar aparecem junto com os cards da ficha.

Com vínculo escolhido, **Recalcular** dispara `POST /sistema_de_licenca_premio/calcular_vinculo` (`vinculo_id`, `processo` quando a página tem processo, `processo_lp_id` da linha aberta, `afastamentos_confirmados`, `lp_confirmadas` e `averbacoes_ids`, que pode ser `[]`). O Recalcular busca o vínculo em `POST /api/sistema_de_licenca_premio/buscar_dados_do_servidor`, não no banco do Portal. O Portal calcula quinquênios daquele vínculo (averbações escolhidas, afastamentos, `incluir_quinquenios`) e marca LPs usufruídas de 90 dias (`marcar_lp_usufruidas`). Cada bloco de 90 dias liga `usufruida` e grava 3 em `meses_usufruidos`. Os dias que sobram viram meses pela divisão inteira por 30 (0, 1 ou 2) e vão no próximo quinquênio que não esteja interrompido, sem ligar `usufruida`. Abaixo de 30 dias não vira mês. Sem essa linha, o resto não é gravado. O ranking continua com o total arredondado dos dias. Por padrão não usa ocorrências com `sujeito_confirmacao`. DISP, CESS e MAND ficam de fora até a caixa ser marcada, com flag 0, 1 ou vazio. Marcar não grava o flag. Nos status 1 e 5, e na ficha sem processo, a última coluna **Confirmar**: linhas amarelas têm checkbox editável (as marcadas entram naquele Recalcular); as demais já vêm marcadas e travadas. O flag `sujeito_confirmacao` **não** é gravado; a linha continua amarela.

Com processo, o POST manda `processo` e, depois do cálculo, a API grava `ProcessoLP.ocorrencias_confirmadas_json` (`afastamentos`, `lp` e `averbacoes`). Check sem Recalcular não grava. Ao reabrir, `carregarDados` chama `licencaPremioDefinirConfirmadosDoProcesso` com esse JSON. Chave `averbacoes` ausente ou `null`: ainda não houve escolha (só a de início mais antigo). Lista `[]`: nenhuma marcada. Ids que saíram da lista: interseção; se ficar vazia, volta a mais antiga. O `sessionStorage` não restaura a coluna **Considerar** quando há processo. Sem processo, afastamentos, LP e averbações ficam no `sessionStorage` (`lp-confirmados-{vinculoId}`, campo `averbacoes`). A marcação grava na sessão ao marcar. O emitir manda `averbacoes_ids` no POST, e o PDF usa essa lista.

`selecionar_averbacoes` escolhe a lista (`ids is None` → só a mais antiga; `[]` → vazia; interseção vazia → a mais antiga). Com alguma marcada, o 1º quinquênio começa no menor `data_de_inicio` entre elas, `inicio_de_cargo` acompanha esse início e a justificativa do 1º quinquênio registra `INÍCIO: averbação dd/mm/aaaa | intervalo à nomeação: N dias`. O marco de 2020 não soma dias e não grava `AVERBAÇÃO: N dias`. O fim definitivo do período — nominal mais a soma dos blocos, repetido enquanto o fim avança, ou o último dia do bloco que estourou — precisa ficar antes do limite. O limite parte do marco (28/04/2020 para cargo com Professor, 30/07/2020 nos demais). A data de aposentadoria é `SGDP_PROCESSOS_GOIASPREV.data_retroativa` quando existe; sem ela, `data_publicacao`. Se cai no marco ou antes, o limite passa a ser o dia seguinte e esse dia entra. Data posterior ao marco deixa o marco. Retroativa preenchida e posterior ao marco não cede o lugar à publicação. Com exclusão no dia do marco ou antes e aposentadoria também, vale o dia seguinte da que fecha primeiro. Sem as duas, o limite continua o marco. Exclusão posterior ao marco, sozinha, mantém o marco. Se esse fim chega ao limite ou passa dele, o período não é gravado. O tempo de serviço gravado no ranking vai do início do cálculo até a data que vier primeiro entre a exclusão e a aposentadoria, os dois dias incluídos, mesmo quando a aposentadoria é posterior ao marco. O Tempo Total de Serviço do PDF usa essa mesma data final, em anos, meses e dias, somando a averbação como já somava. A data Referência do PDF continua hoje. Data de aposentadoria hoje ou futura não alonga: a contagem fica até ontem, ou até a exclusão quando ela é ontem ou antes. Retroativa futura não volta para a publicação. Sem as duas datas, segue até a exclusão; sem exclusão, permanece `(hoje − início)` em dias. A idade continua até hoje. A lista de afastamentos não é recortada. A linha de ranking desse vínculo continua gravada. Lista da GEVAN, ranking e contagens do painel, e o número de posição de Atribuir e Consulta pulam vínculo com exclusão anterior a hoje. O processo permanece na lista, com a posição vazia. Com nenhuma marcada, o início é a nomeação, sem rastro de averbação e com o marco intacto. Os quinquênios só mudam no Recalcular. O lote (`calculo.py`) continua somando os dias no marco, sem esta escolha.

Não importa os scripts de lote (`calculo.py` / `marcar_lp_usurfruidos.py` — SQL no import). Serviço: `calculo_vinculo_lp.py`. A ordem começa em 1. Interrompido conta quando o fim alcança o quinquênio fechado (`início + 5 anos − 1 dia`) ou passa dele, e o período seguinte sobe o número. Interrompido mais curto grava ordem 0 e não consome número; dois curtos seguidos ficam 0 e 0. Na tabela de quinquênios e no PDF da ficha, ordem 0 aparece como traço. `ADQUIRIDO` e `SUSPENSO - ADQUIRIDO` sobem o número mesmo com intervalo menor. O lote `calculo.py` mantém a numeração antiga. Cada período nasce ADQUIRIDO: afastamento que ficou de fora naquele Recalcular não repassa o status ao seguinte. Os dias contam a partir do início do período; o trecho da licença anterior a essa data não soma. O bloco é da mesma sigla. A licença entra nele quando o início é no máximo o dia seguinte ao término; sobreposição conta uma vez. Um dia corrido sem a sigla abre outro bloco. Outra sigla, `VERIFICAR` ou fim de semana nesse dia separam. O bloco estoura com 1 dia ou mais de DISP, CESS, MAND, LIP ou LAC, e esses dias não empurram o fim. LMB estoura acima de 60. LMA estoura acima de 90. Sem estouro, somam-se os dias de todos os blocos, de qualquer sigla: zero dias fica `ADQUIRIDO` e o fim é o nominal; com dias, `SUSPENSO - ADQUIRIDO`, fim nominal mais a soma e justificativa vazia. Enquanto esse fim avança, a licença que começa até ele entra e a conta repete. Com estouro, `INTERROMPIDO`, fim no último dia desse bloco e justificativa da sigla. Entre os que estouram, vale o início mais cedo; no mesmo início, o término mais cedo; no mesmo término, a ordem na lista. Bloco anterior, abaixo do limite, não empurra esse fim. O dia anterior ao início do período não entra no bloco nem na soma. `VERIFICAR` fica fora. Prorrogação usa a sigla já gravada no item. DISP, CESS ou MAND confirmada sem término: o período que chega nesse início não entra na lista e a lista para, sem gravar `INTERROMPIDO`. O período que fecha inteiro antes permanece. LIP e LAC sem término ficam de fora e não param a contagem. O lote `calculo.py` chama o mesmo fechamento (`fechar_periodo_quinquenio`), descarta DISP, CESS e MAND antes de fechar, busca os afastamentos uma vez por vínculo e mantém a numeração antiga e o marco somado aos dias de averbação. LIP e LAC de um dia interrompem nesse lote. Sucesso: flash + `reload: true` para atualizar as tabelas. 409 da linha (número repetido sem id, ou a linha não é do analista): flash `error` e a página recarrega. Outro erro: alerta inline. O botão fica entre as tabelas de LP concedidas e de quinquênios.

## Elaborar despacho

Com processo e vínculo, o botão **Elaborar despacho** aparece em qualquer status e abre o modal **Despacho**. No status 8, sem bloco gravado, o rótulo é **Gerar despacho concessório** e abre o mesmo modal. Com `pendente`, o rótulo é **Incluir no bloco** e abre o modal curto. Com o id do bloco, a página mostra o texto **Aguardando assinatura** e esconde o botão. Fora do status 8: **Modelo do despacho** (recomendado pela API; o analista pode trocar, sem aviso do motivo) e **Início do gozo** (abre com `data_inicial_gozo`, editável; obrigatório se o modelo for concessório). **Visualizar** não grava. **Incluir no SEI** grava a data só se mudou. No status 8 o select some. O passo 1 mostra o modelo em texto e os inputs de início do gozo e de meses, abertos com a ficha. Meses em branco abre vazio. Zero gravado ou digitado usa **Sem período aquisitivo a usufruir**, sem cobrar a data e sem bloco; um número maior que zero devolve o concessório e mantém a data digitada. **Visualizar** usa os campos e não grava. **Incluir** grava data e meses só quando diferem da coluna. Meses esvaziado grava vazio, sem copiar o saldo. Com meses em branco e saldo zero, gerar pede um número. Sem ranking, **Visualizar** do concessório para. Zero digitado ainda gera o sem período. Documento de requerimento em qualquer status. Se `evento_requerimento` ou `evento_ficha_analise` já estão no `eventos_json`, o modal não pede de novo: mostra o número. Requerimento e ficha gravados mostram o número e **Abrir no SEI** na mesma linha. Só lista documentos deste processo quando falta um desses dois. No modelo de prorrogação, **Despacho concessório anterior** é campo numérico (outro processo; sem select). O número da ficha passa por `validar_evento_documento` no blur (precisa ser deste processo); o concessório anterior valida existência no SEI, sem exigir este processo. Sem os mínimos, **Visualizar** e **Incluir no SEI** não geram documento. Footer do primeiro passo: **Visualizar**. O preview (mesmo modal) mostra Endereçamento e Corpo editáveis, já com os tokens preenchidos. No status 8, data ou meses ausentes ficam em colchete vermelho e **Incluir no SEI** fica desabilitado até o analista editar o trecho. **Citar documento** (ícone SEI ao lado do select + **Inserir**; eventos do `eventos_json` + requerimento do passo 1) insere o número com link do SEI; **Voltar** | **Incluir no SEI**. Não há campo de meses nem segunda busca de CPF/vínculo. Preview: `POST preview_despacho` com `template_id` (consulta `LinkAcesso`; não inclui documento). Inclusão: `POST salvar_dados_despacho` com `conteudo_secoes` editado e `template_id`. A API grava `evento_despacho_suplic` fora dos status 7 e 8, `evento_despacho_indeferido` no 7 e `evento_despacho_concessorio` no 8, e recusa (409) se essa chave já existir. Sucesso: flash e volta à listagem. A ação da listagem só muda nos status em que ela já olha essa chave. Cards, **Recalcular**, **Emitir PDF** e os subtítulos não mudam com este botão. Detalhe: [despacho-suplic.md](despacho-suplic.md).

`ciencia_sem_direito` e `perda_objeto` não entram no select. Preview e inclusão recusam esses ids com `Esse modelo de despacho não está disponível.` antes do SEI, sem mudar o status. Os HTML permanecem no disco. `perda_objeto_aposentadoria` continua na lista e no fluxo atual. Com `qtd_meses_concedido` = 0, os três concessórios saem da lista. Fora do status 7 a sugestão é **Sem período aquisitivo a usufruir**. No status 7 a sugestão continua o indeferido. Meses em branco mantém o concessório.

Nos modelos `concessorio_professor`, `concessorio_administrativo` e `concessorio_prorrogacao`, o preview mostra **Bloco de assinatura** acima do Endereçamento. O par vem do cargo do vínculo (professor: blocos 1 e 2; qualquer outro cargo, inclusive vazio: 3 e 4). O modelo escolhido não troca o par. O select mostra o nome completo do bloco (a descrição do SEI) e a quantidade, e já marca o Aberto ou Retornado de maior quantidade (empate fica no de menor número). Bloco Disponibilizado continua na lista, desabilitado, com `(Disponibilizado)` na frente. **Incluir no SEI** manda o id. Sem bloco que receba documento, o botão fica desabilitado e o aviso diz que os blocos não recebem documento. Consulta com falha mostra o erro, esconde a lista e desabilita o botão. Se o bloco deixar de receber documento antes de criar, o documento não nasce e o modal pede outra escolha. Sucesso no bloco, ou falha depois que o documento já existe, recarrega e usa flash. Encaminhamento, ciência e indeferido não mostram o select e não entram em bloco. O encaminhamento GEMOS e CORSET usa a casca de cores do concessório. Sem ficha, o número dos documentos pessoais fica em branco e **Incluir no SEI** segue habilitado.

## Cálculo (inline)

Após o vínculo, quatro tabelas na própria página (sem modal), nesta ordem: averbações, ocorrências de afastamentos, licenças-prêmio concedidas e quinquênios. A tabela de averbações (`POST /sistema_de_licenca_premio/buscar_lp_averbacoes`) lista as ocorrências do mesmo filtro do Recalcular: tipo *Averbação de Tempo de Serviço Público para Concessão de Gratificação Adicional por Tempo de Serviço*, sem invalidação e sem `Pró-Labore` no tipo. Colunas: data início, data término, dias (intervalo inclusivo, campo `dias`), tipo e **Considerar**. Sem registro: *Nenhum registro*, sem a frase e sem a coluna. Com registro, cada linha tem checkbox. Sem escolha gravada, só a de menor `data_de_inicio` vem marcada. A frase *Entre o término da averbação (dd/mm/aaaa) e a nomeação (dd/mm/aaaa) há N dia(s).* usa o maior término entre as marcadas e acompanha o check na hora. Nenhuma marcada: a frase some. N são os dias *entre* as datas (sem os extremos): `max(0, (Vinculo.data_inicio − maior data_de_termino das marcadas).days − 1)`. Término no dia anterior à nomeação → 0; término no mesmo dia ou depois → 0. A API devolve `intervalo_ate_nomeacao` com a nomeação (`data_inicio_vinculo`); a tela recalcula término e dias a partir dos checks. A coluna **Confirmar** aparece para DISP, CESS e MAND. O POST manda `averbacoes_ids`, as DISP, CESS e MAND marcadas e, sem clique, os ids amarelos das outras licenças em `afastamentos_confirmados` e `lp_confirmadas`. A caixa do título nessa tela mexe só nas caixas editáveis. A marcação de averbação grava na sessão ao marcar. A tabela de afastamentos traz data início, data término, quantidade de dias (intervalo inclusivo, campo `dias` de `buscar_afastamentos_lp_novo`), tipo da ocorrência e, no status 1, **Confirmar** no fim. O que começa na data de corte ou depois não entra (professor 28/04/2020, demais cargos 30/07/2020). Quem começa antes e termina nessa data ou depois volta com término no dia anterior e `dias` só até esse dia. Quando o término gravado cai na data de corte ou depois, a data fim da linha ganha `*` e, embaixo da tabela, a frase cita a data de corte daquele vínculo e o dia anterior. Professor: 28/04/2020 e 27/04/2020. Demais cargos, e vínculo sem cargo: 30/07/2020 e 29/07/2020. Sem término gravado, sem asterisco. A frase só aparece se existe pelo menos uma linha assim, também com a coluna Confirmar escondida. O PDF da ficha não leva o asterisco nem a frase. DISP, CESS, MAND, LIP e LAC sem término permanecem sem término. Linhas amarelas (`sujeito_confirmacao` 1) têm checkbox editável. DISP, CESS e MAND também, mesmo sem amarelo. As demais já vêm marcadas e travadas. A lista separa as linhas pelo quinquênio já gravado. A ocorrência entra no quinquênio cujo intervalo contém a data de início. Quem começa num período e termina no seguinte aparece uma vez, no período do início. Quem começa antes do primeiro, depois do último ou sem data de início fica em **Fora dos quinquênios**, no fim. Dentro do grupo, a ordem é a data de início. A linha de separação traz a ordem (traço quando é 0; nos demais, o número com º), o início, o fim e o status, por exemplo `3º quinquênio · 01/09/2009 a 31/08/2014 · ADQUIRIDO`. Cada quinquênio gravado aparece, mesmo sem afastamento. Embaixo dele, uma linha no mesmo estilo das ocorrências, centralizada, diz *Sem ocorrências*. **Fora dos quinquênios** só aparece se há linha fora. Sem afastamento e com quinquênio gravado, a tabela mostra o título e essa linha. Sem quinquênio gravado, a lista fica plana. A separação aparece com a coluna **Confirmar** visível ou escondida. Licenças-prêmio concedidas não recebem essa separação; só a caixa do título. Depois do Recalcular, os grupos redesenham. Cadastro GEVAN entra nessa tabela pelo nome da licença. Sem **Confirmar**, o Recalcular continua ignorando a linha amarela. A tabela de quinquênios traz ordem, início, fim, status, se foi usufruído (`Quinquenios.usufruida` — `Sim` ou `-`) e justificativa. Com status `INTERROMPIDO`, a coluna Ordem fica em branco (a linha continua vermelha). O flag `usufruida` é preenchido no Recalcular por blocos de 90 dias (`marcar_lp_usufruidas`), não pela procedure de meses do ranking. Não há inclusão manual de LP. No status 1, **Recalcular** (entre LP concedidas e quinquênios) grava de novo os quinquênios e as LPs usufruídas daquele vínculo.

## Campos e fontes

### Card 1 — Servidor (somente leitura)

| Campo exibido | Fonte |
|---|---|
| Nome | `Servidor.nome` |
| CPF | `Servidor.cpf` |
| Nº do vínculo | `Vinculo.vinculo` (número RH; não é `vinculo_id`) |
| Cargo | Texto montado uma vez na busca da ficha, a partir do nome cru e da letra de `Vinculo.nivel_salarial` (`H-I`, `I-I` e `J-I` viram `H`, `I` e `J`). O sufixo final ` - ` sai só quando é o número da lei (`22.493`, `22493`, `22.493/2012`); `Professor - IV` e `P-IV` continuam classe. `Agente Administrativo Educacional Técnico - 22.493` com letra J: `Agente Administrativo Educacional Técnico, Nível "J"`. `P-I`–`P-IV` e professor com hífen de classe: `Professor, Classe IV, Nível "G"`. `Professor Assistente` seguido de letra: `Professor Assistente, Nível "A"`; com letra de salário: `Professor Assistente, Nível "A", Referência "H"`. Apoio e os demais mantêm o nome e, com letra, usam `Referência`. Sem letra, fica só o nome e a classe do professor permanece |
| Função | `Modulacao.funcao.descricao` da modulação vigente (`funcao` em `buscar_dados_ficha`) |
| Lotação | `Modulacao.unidade.nome_analitico` (fallback `nome_folha`) |
| CRE | `Modulacao.unidade.coordenacao_regional.nome` |
| Nomeação | `Vinculo.data_inicio` (data de início do vínculo = posse/nomeação) |
| Idade | Calculada de `Servidor.data_nascimento` |
| Processo Aposentadoria | `SGDP_PROCESSOS_GOIASPREV.processo`, só leitura, quando existe |
| Data Publicação Aposentadoria | `SGDP_PROCESSOS_GOIASPREV.data_publicacao`. O rótulo fica **Data Previsão Aposentadoria** quando a data é posterior a hoje. Sem data, a linha continua com traço |
| Data Retroativa | `SGDP_PROCESSOS_GOIASPREV.data_retroativa`. A linha só aparece quando a data existe. O PDF segue a mesma regra |

Vazio aparece como traço. A busca e a troca ficam no modal **Buscar servidor**: o número é o `value` da opção (`vinculo_num`) e a função é `#detalhe-funcao`. Esses dados são carregados via `POST /sistema_de_licenca_premio/buscar_dados_ficha` ao abrir a página. A Habilitação do card Dados do Processo continua o texto do analista (`ProcessoLP.habilitacao`); o merge da ficha não sobrescreve `funcao`.

### Card 2 — Dados do Processo (status 1 com vínculo, status 5 e ficha sem processo)

O input editável **Processo de Aposentadoria nº** saiu deste card. O número continua no card Servidor, no PDF e na Análise Final, só leitura.

| Campo | Origem | Editável |
|---|---|---|
| Nº Processo SEI | Query param `?processo=` (em branco sem processo) | Não (readonly) |
| Nº Evento (Requerimento) | `ProcessoLP.eventos_json.evento_requerimento` | Sim — obrigatório se ausente |
| Meses concedidos | `ProcessoLP.qtd_meses_concedido`, inclusive zero. Coluna vazia: saldo do ranking (`meses_adquiridos − meses_usufruidos`) se for maior que zero. Saldo zero, negativo ou sem ranking: em branco. O input aceita 0 | Sim. Em branco grava vazio. Zero grava 0. Negativo e texto recusam. A ficha não lê nem grava `qtd_meses_solicitado` |
| Data inicial do gozo | `ProcessoLP.data_inicial_gozo` | Sim. Com processo, obrigatório no **Emitir PDF** e no **Enviar ao SEI**. Sem processo, vazio não bloqueia o PDF. Valor inválido recusa nos dois casos |
| Tipo (Adm./Judicial) | `ProcessoLP.tipo_processo` (`administrativo` ou `judicial`) | Sim — radio manual. Com processo, obrigatório no **Emitir PDF** e no **Enviar ao SEI**. Sem processo, sem marcação não bloqueia o PDF. Não altera `RankingLP.tipo_cargo` |
| Gera Contrato | `ProcessoLP.gera_contrato` | Sim — checkbox |
| Habilitação | `ProcessoLP.habilitacao` | Sim — texto livre do analista |
| Motivação | Chave `motivacao` de `ProcessoLP.movimentacoes_json`. Vazia abre em branco. Não lê `observacao` | Sim. O rótulo é **Motivação** e o placeholder é `Motivação deste processo.` O save grava a chave e não altera `observacao` |

> **Nº Evento**: se `evento_requerimento` estiver nulo no `ProcessoLP.eventos_json`, um aviso amarelo aparece solicitando que o analista preencha. O número é necessário para o **Despacho Concessório**.

### Card 3 — Movimentações (status 1 com vínculo, status 5 e ficha sem processo)

Datas dos atos administrativos. Campos: Contrata, Nomeia, Exonera, Rescinde, Enquadra, Opção, Cancela Opção. Com processo, ficam em `ProcessoLP.movimentacoes_json` (chaves `contrata`, `nomeia`, `exonera`, `rescinde`, `enquadra`, `opcao`, `cancela_opcao`; valor `YYYY-MM-DD` ou `null`). A chave `nomeia` é o input `mov_nomeia`. O mesmo JSON guarda `motivacao` (texto da ficha, ou `null`). Não é uma data deste card.

**Nomeia** é pré-preenchido com `Vinculo.data_inicio` só enquanto o JSON ainda não foi gravado (editável). Depois do primeiro **Emitir PDF** ou **Enviar ao SEI**, reabre o valor salvo — inclusive vazio. No PDF, Contrata, Nomeia, Exonera, Rescinde, Enquadra, Opção e Cancela Opção saem em `DD/MM/YYYY` (`formatar_data_br`).

## Geração do PDF (preview)

Rota: `POST /sistema_de_licenca_premio/emitir_ficha_de_analise`

**Emitir PDF** abre o preview no modal. Não escreve no SEI. Sem processo, data vazia, tipo sem marcação, meses em branco e zero abrem o PDF. Data ou tipo inválidos, e meses negativo ou texto, não abrem. Com processo, sem data ou sem tipo, a página nomeia o campo e a rota recusa antes do PDF. Com processo, antes do PDF a rota grava os campos da ficha em `POST /api/sistema_de_licenca_premio/salvar_dados_ficha` (sem documento SEI e sem mexer em `eventos_json`). O save aceita os status 1 e 5, exige data e tipo, e grava `qtd_meses_concedido` (em branco permanece vazio; zero grava 0). O quadro **Data de Início** do PDF é a nomeação (`dados.nomeia`). Sem essa data, o quadro sai da linha. Não é a data inicial do gozo. O save e a leitura das ocorrências do PDF mandam o `processo_lp_id` da linha aberta, para o número repetido gravar na linha daquele vínculo. O footer do modal traz **Enviar ao SEI** quando a página tem processo (mesmo POST de envio, que grava os campos de novo). Sem processo, não grava `ProcessoLP` e o preview não recebe `onEnviarSei`. Fechar ou Baixar não inclui documento. Baixar grava o arquivo e deixa o modal e a ficha abertos. O PDF em si não é editável.

O PDF é montado por `gerar_ficha_de_analise_pdf_bytes` que:

1. Re-busca dados do servidor via `buscar_dados_do_servidor_service(vinculo_id)`.
2. Busca afastamentos via API (`buscar_afastamentos_lp_novo`). Com processo, filtra com `ocorrencia_entra_no_calculo` e os ids de `ocorrencias_confirmadas_json.afastamentos` (`null` = listas vazias: entram as travadas e ficam de fora as amarelas, além de DISP, CESS e MAND sem id confirmado). A soma de afastamento usa essa lista. Sem processo, a tabela segue com todos os afastamentos. Quinquênios continuam os já gravados pelo Recalcular.
3. Busca averbações via API (`buscar_lp_averbacoes`) e fica com `selecionar_averbacoes`. Com processo, os ids vêm de `ocorrencias_confirmadas_json.averbacoes` (JSON `null` ou chave ausente → `None`, só a mais antiga; `[]` → nenhuma e o campo Averbação zerado). Sem processo, os ids vêm de `averbacoes_ids` do POST de emitir (ausente → `None`; lista presente, inclusive vazia, segue a função). O campo Averbação e o tempo total somam só os dias inclusivos das escolhidas. Os quinquênios do PDF continuam os já gravados pelo último Recalcular.
4. Busca quinquênios via `buscar_quinquenios_calculo_service(vinculo_id)`. O PDF usa `ordem_quinquenio` na primeira coluna (traço quando é 0; nos demais, o número com º), `status_q` (coluna Status) e `usufruida` (X na coluna Usufruída).
5. Grava `analista_nome` da sessão (`session["servidor"]["nome"]`) — quem emite o PDF; ignora o hidden do formulário se vier vazio.
6. Combina com os campos do formulário enviados via POST JSON.
7. Número do vínculo no PDF: `Vinculo.vinculo` (número RH), não o `vinculo_id`.
8. **Gera / não gera contrato:** marca **X** no quadrado correspondente ao checkbox do formulário.

A tabela de afastamentos do PDF imprime `tipo_de_ocorrencia` como está gravado, só com o nome da licença. A coluna `origem` não entra na geração.

## Enviar ao SEI

Rota Portal: `POST /sistema_de_licenca_premio/enviar_ficha_de_analise`  
API: `POST /api/sistema_de_licenca_premio/enviar_ficha_de_analise`

O Portal grava de novo os campos da ficha (`salvar_dados_ficha`), gera o mesmo PDF do preview, envia em base64 para a API LP e a API inclui documento **Tipo R** no SEI (unidade `12479`). O Portal **não** chama `/api/sei_api` direto e **não** escreve SQL de `ProcessoLP`.

| Item | Valor |
|------|--------|
| `Tipo` | `R` |
| `IdSerie` | `808` (anexo PDF; mesma série da modulação GEMOS) |
| `NomeArvore` | `Ficha de Análise`; com duas ou mais linhas ativas no número, `Ficha de Análise - vínculo {número}` |
| `NomeArquivo` | `ficha_de_analise.pdf` |
| `NivelAcesso` | `0` |
| Chave | `eventos_json.evento_ficha_analise` |

A API revalida perfil SUPLIC, `status_id` 1 ou 5 e `vinculo_id` da linha. Analista SUPLIC (2) só na própria linha. Atribuidor SUPLIC (3) e Desenvolvedor (11) também na linha de outra pessoa, sem mudar `analista_id`. O body manda `processo_lp_id` da linha aberta. Cada registro de `ProcessoLP` recebe o próprio protocolo; a ficha da linha irmã não bloqueia a outra. Sem `processo_lp_id` e com mais de uma linha ativa → HTTP 409 pedindo a linha. Evento já preenchido nesta linha, sem `substituir: true` → HTTP 409 e o documento permanece no status atual. Com `substituir: true`, a API exclui o documento de `evento_ficha_analise` (unidade `12479`) e inclui o PDF novo no lugar. Exclusão falha com o documento ainda no processo, ou sem resposta do SEI: o antigo permanece, o novo não entra e o status não muda. Exclusão ok e inclusão falha: o evento é limpo e o status não muda. A leitura fecha antes da chamada ao SEI. Quando o SEI aceita, o mesmo commit grava o número. No status 5 com destino de correção, `status_id` volta a esse status e o flash cita o nome. Sem destino, passa para 6 (Análise Final). No status 1 grava a ficha e mantém `status_id` 1; a mensagem de sucesso não fala em Análise Final. Documento antigo já inexistente ou já cancelado não impede a nova. Exclusão falha com ele ainda no processo, ou sem resposta do SEI, não muda o status. Fora do 1 e do 5 a rota recusa. **Emitir PDF** e salvar os campos da ficha não mudam o status. Encaminhar no status 1, com o despacho assinado, só segue se `evento_ficha_analise` já tem número. Sem a ficha, o processo não sai no SEI e o flash avisa para enviá-la antes. Encaminhar nos status 7 e 8 não exige ficha. Detalhe: [encaminhar-processo-suplic.md](encaminhar-processo-suplic.md).

O envio parte só do footer **Enviar ao SEI** no modal do PDF (após **Emitir PDF**), quando a página tem processo. A página não tem esse botão. Com ficha já gravada, o modal **Alerta** cita o número do documento. No status 1 a frase final é que o processo continua em Análise SUPLIC. No status 5 com destino de correção, a frase diz que o processo volta para o nome desse status. Sem destino, se o SEI aceitar, o processo vai para a Análise Final. **Cancelar** fecha só o alerta; o preview continua aberto. **Excluir e enviar** manda `substituir: true`. O primeiro envio inclui direto, sem esse alerta. O nome vem de `status_destino_correcao` em `buscar_dados_ficha`. A tela não escolhe o status.

Sucesso, no primeiro envio e na substituição: a ficha recarrega e o flash `success` com o link do documento aparece nela. O link **Voltar para Processos Atribuídos a Mim** continua indo para a listagem. No status 5 sem destino de correção, a frase diz que o processo foi para a Análise Final. Com destino, cita o nome do status de volta e não fala em Análise Final quando o destino é outro. **Emitir PDF** some e **Elaborar despacho** continua quando houver processo e vínculo. No status 1 a frase não fala em Análise Final, o status permanece 1 e a ficha segue editável. Erro: alerta no modal do PDF, sem sair da ficha. Sem `alert()`.

## Endpoints BFF

| Rota | Método | Descrição |
|---|---|---|
| `/sistema_de_licenca_premio/ficha_de_analise` | GET | Abre a tela |
| `/sistema_de_licenca_premio/buscar_servidor_por_termo` | POST | Busca por CPF ou nome (`{ "termo" }`); proxy da API LP. Distinto de `buscar_dados_do_servidor` (por `vinculo_id`) |
| `/sistema_de_licenca_premio/associar_vinculo` | POST | Grava `vinculo_id` no ProcessoLP (sem SEI) |
| `/sistema_de_licenca_premio/calcular_vinculo` | POST | Recalcula quinquênios e marca LP usufruídas de um vínculo (status 1, status 5 e ficha sem processo); aceita `averbacoes_ids`. Com `processo`, a API grava `ocorrencias_confirmadas_json` (`afastamentos`, `lp` e `averbacoes`) |
| `/sistema_de_licenca_premio/recomendar_template_despacho` | POST | Recomenda o modelo de despacho (status, ranking, quinquênios) |
| `/sistema_de_licenca_premio/preview_despacho` | POST | Monta o HTML do `template_id` com tokens preenchidos (consulta `LinkAcesso`; não inclui documento) |
| `/sistema_de_licenca_premio/salvar_dados_despacho` | POST | Inclui despacho SUPLIC no SEI (status 1, 7 e 8); aceita `conteudo_secoes` editado, `template_id` e eventos faltantes |
| `/sistema_de_licenca_premio/buscar_dados_ficha` | POST | Retorna dados consolidados (`status_id` e `eventos` preenchidos) |
| `/sistema_de_licenca_premio/get_link_documento` | POST | `LinkAcesso` de um documento; `"inline": true` no preview do despacho (sem reload) |
| `/sistema_de_licenca_premio/get_link_processo` | POST | `LinkAcesso` do processo; `"inline": true` na Análise (sem reload). Listagens seguem com flash/reload |
| `/sistema_de_licenca_premio/buscar_lp_averbacoes` | POST | Lista averbações do vínculo; com registros, inclui `intervalo_ate_nomeacao` |
| `/sistema_de_licenca_premio/emitir_ficha_de_analise` | POST | Com processo, recusa sem data inicial do gozo ou sem tipo, grava a ficha e devolve o preview. Sem processo, data e tipo vazios não bloqueiam; só o PDF. Zero em meses grava 0 quando há processo |
| `/sistema_de_licenca_premio/enviar_ficha_de_analise` | POST | Gera o PDF e inclui no SEI |

## Fluxo

```
Processos Atribuídos a Mim (status 1 Análise SUPLIC)
    → clica "Analisar"
    → GET /ficha_de_analise?processo=&cpf=[&vinculo_id=]
    → se sem vínculo: escolhe → POST associar_vinculo
    → tabelas de cálculo; Recalcular; Elaborar despacho
    → com vínculo: cards da ficha e Emitir PDF (envio só no modal; status continua 1)
Processos Atribuídos a Mim (status 5 Ficha de análise)
    → clica "Gerar ficha de análise"
    → GET /ficha_de_analise?vinculo_id=&processo=
    → JS busca dados consolidados (servidor + ProcessoLP + RankingLP)
    → cards da ficha, Recalcular, Confirmar, Considerar e Elaborar despacho
    → Emitir PDF → preview no modal (footer Enviar ao SEI)
    → Enviar ao SEI → se já houver ficha, alerta Excluir e enviar (exclusão e, na correção, volta ao status anterior; sem isso, ida para a Análise Final); senão inclui direto
    → sucesso recarrega esta ficha (flash com o link). PDF no processo + evento_ficha_analise + status de volta, ou 6 quando não houve Voltar para correção
    → Voltar segue para Processos Atribuídos a Mim
Home (card Ficha de análise, sem processo)
    → GET /ficha_de_analise
    → busca CPF ou nome → escolhe vínculo (sem associar_vinculo)
    → replaceState ?vinculo_id=
    → Recalcular, coluna Confirmar, cards da ficha, Emitir PDF
    → sem Enviar ao SEI e sem Elaborar despacho
```

## Permissões

Gate: `acesso_acoes_despacho_suplic_lp()` / `_pode_acoes_despacho_suplic_lp` — Desenvolvedor (11) e SUPLIC (2 e 3) com `LP_LIBERADO_PARA_UNIDADES = True`.

Card na home: `pode_ficha_analise` (mesmo helper) — aparece para 2, 3 e 11. Entrada principal continua **Analisar** em Processos Atribuídos a Mim.

| Perfil | Acesso |
|---|---|
| Desenvolvedor (11) | Completo (card + rota) |
| SUPLIC (2 e 3) | Mesmo gate do despacho (card + rota) |

## Pendências

- Derivar campo **Tipo** (Adm./Judicial) de `ProcessosGoiasprev.classficacao` quando a regra for definida.

## Relacionado

- [Processos Atribuídos a Mim](processos-atribuidos-a-mim.md)
- [Ações por status e perfil](acoes-por-status-e-perfil.md)
- [Despacho SUPLIC](despacho-suplic.md)
- [Busca de servidor por CPF/nome (API)](../../../sgdp/docs/licenca-premio/buscar-servidor-por-termo.md)
- [Enviar ficha de análise (API)](../../../sgdp/docs/licenca-premio/ficha-de-analise.md)
