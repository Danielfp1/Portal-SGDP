# Automação da GEFOP no RHNet — Licença Prêmio

Trabalhamos no Portal-SGDP (esta pasta) e na API (`../sgdp`), os dois na branch `lucas_licenca_premio`. Leia o `../sgdp/CLAUDE.md` e siga o CLAUDE.md do Portal. Quero reescrever o robô Selenium que lança no RHNet as ocorrências validadas pela GEFOP. O ponto de partida é a tela `app/templates/sistema_de_licenca_premio/cadastrar_ocorrencia_gefop/cadastrar_ocorrencia_gefop.html`: botão do robô, que abre o modal "Cadastrar Ocorrências no RHnet". Por enquanto só leia e entenda, sem editar. O resto das instruções vem depois.

## Passos do robô recebidos até agora
1. Se a ocorrência é averbação, clicar no menu "Cadastro Funcional" (`//*[text()="Cadastro Funcional"]`, xpath `/html/body/div[31]/div[3]`). Senão, clicar em "Afastamento".
2. Clicar no botão que abre a lista de tipos.
   - Cadastro Funcional: `browser1` (`chamaOcor()`, xpath `/html/body/center[2]/form/table/tbody/tr[1]/td[2]/input[2]`).
   - Afastamento: `consultarTO` (decidido; é o que o robô de atestados usa).
3. Na janela que abre, escolher o tipo pelo código: pesquisar o código em `filtroGridRh` e marcar o rádio `selRegistro` com esse `value`. A descrição fica no hidden `codg_<código>`.
4. 

## Código atual (nunca gravou nada no RHNet)
- Portal:
  - robô em `app/services/sistema_de_licenca_premio/cadastrar_ocorrencia_lp_rhnet.py`;
  - rota `portal_cadastrar_ocorrencia_lp_rhnet` em `app/routes/sistema_de_licenca_premio/ocorrencias_lp.py`;
  - JS em `.../cadastrar_ocorrencia_gefop/_modal_cadastrar_ocorrencia_gefop/_scripts.html`.
- API: `../sgdp/app/services/api/sistema_de_licenca_premio/ocorrencias_lp.py` e as rotas em `../sgdp/app/routes/api/sistema_de_licenca_premio/ocorrencias_lp.py`.
- Problemas conhecidos do robô atual:
  - Foi copiado do robô de aposentadoria e só tem formulário de LP; LAC e Disposição são stubs `pass`.
  - O service devolve `success`, mas o JS testa `status === 'success'`, então sempre cai em erro.
  - Chama `POST /api/sistema_de_licenca_premio/confirmar_gravacao_rhnet`, que não existe na API. O registro continua pendente e pode ser lançado duas vezes.
  - Preenche `numDiplomaLegal` com `portaria`, que é sempre `None`.
  - Soma `+1` ao mês de início.
  - Grava histórico de aposentadoria.
  - Seleciona a UA 18468 fixa.
- Modelos de referência:
  - `app/services/sistema_de_atestados/lancar_rhnet.py`: Afastamento com `consultarTO`; sucesso é um alerta com "sucesso".
  - `app/services/sistema_de_cadastro_de_processos/gefop/gefop_rhnet.py`: Cadastro Funcional.
  - `app/services/sistema_de_gratificacao_de_formacao_avancada/rhnet_inserir_gratificacao.py`.
  - Helpers: `app/utils/selenium_utils.py`, `acessar_rhnet` em `app/utils/rhnet_utils.py`, `app/utils/expresso_utils.py`.
- O robô de atestados usa, no Afastamento, `dataInicioDia/Mes/Ano`, `dataTerminoDia/Mes/Ano`, `consultarDL`, `numDL`, `dataDLDia/Mes/Ano` e `historico`. O de aposentadoria usa `codigoDiplomaLegal`, `numDiplomaLegal` e `diaDL/mesDL/anoDL`. Confirmar nos próximos passos quais campos valem em cada tela.

## Dados (banco, só leitura, 14/10/2026)
- A tabela é `SGDP_SISTEMA_LP_AFASTAMENTOS`, e a fila da GEFOP tem 524 servidores (`RankingLP.verificado = '1'`).
- Há 11 registros validados, e 4 deles são teste (vínculo 26236).
- Registros da GEVAN (`origem = 'gevan'`):
  - `detalhes` traz `diploma_legal` (código), `numero_diploma`, `data_diploma` e `data_publicacao` (ISO), `orgao_destino` e `observacao`.
  - As datas de início e término vêm em dd/mm/aaaa pela API.
- Registros do Access (`origem` vazia, 1.272 na fila) não têm diploma: `detalhes` é vazio ou só `{"validado": "sim"}`.
- Só a averbação é "Cadastro Funcional" no RHNet (`SGDP_OCORRENCIAS.grupo_de_ocorrencia`); todos os outros tipos da fila são "Afastamento".
- Códigos já conhecidos, tirados da lista do RHNet e dos rótulos do modal da GEVAN (`cadastrar_ocorrencia_gevan/_modal_cadastrar_ocorrencia_gevan/_scripts.html`, linhas 265–290):
  - 4 Mandato eletivo com opção; 5 Mandato eletivo sem opção
  - 50 Atividade política com remuneração; 51 Atividade política sem remuneração
  - 57 LTS RGPS (INSS); 61 Afastamento do cônjuge; 65 Licença-Prêmio
  - 284 LTS; 285 Doença em pessoa da família com remuneração; 286 Prorrogação da mesma, sem remuneração
  - 314 Interesses Particulares - CERNE; 349 Interesses Particulares - Lei 13.909
  - 355 Averbação (Cadastro Funcional); 865 Aprimoramento profissional - Lei 13.909
  - 1114 Disposição sem ônus para origem; 1124 Interesses Particulares; 1135 Prorrogação de doença em pessoa da família com remuneração; 1163 LTS decisão judicial
- Códigos que ainda faltam, todos de registros do Access (36 na fila):
  - "Licença para Tratar de Interesses Particulares - Lei 10.460" (26)
  - "Prorrogação de Licença para Tratamento de Saúde" (3)
  - "Suspensão de Período Aquisitivo para Cálculo de Adicional por Tempo de Serviço" (7)
- A GEVAN gravou 3 nomes sem o " - " do RHNet, que não aparecem em `SGDP_OCORRENCIAS`:
  - "Disposição de Servidor sem Ônus para Origem Órgãos e Entidades do Poder Executivo" (30)
  - "Licença para Tratar de Interesses Particulares Lei 13.909" (11)
  - "Licença para Tratar de Interesses Particulares Lei 10.460" (4)

## Decisões já tomadas
- Chrome visível (sem headless), sem aumentar o paralelismo.
- O tipo é escolhido pelo código. O nome do tipo vira código com `if/elif`, sem constante de topo nem mapa (regra do CLAUDE.md).
- Escopo mínimo: o robô, mais, na API, um endpoint `confirmar_gravacao_rhnet`.
  - O robô devolve `{"status", "message", "resultados"}`, e a tela mostra o resultado de cada item.
  - A API guarda a resposta do RHNet em `detalhes` e marca o registro como gravado quando o alerta traz "sucesso".
  - `get_ocorrencias_validadas_vinculo` deixa de listar o que já foi gravado.
- Fora desta entrega: tirar o servidor da fila (`verificado = '3'`), trava entre analistas, perfil exclusivo GEFOP/Dev, modal e segurança do PDF. Tudo isso está na auditoria pausada em `C:\Users\04252235154\.claude\plans\analise-os-md-da-tender-cupcake.md`, que também é a fonte das decisões abaixo.
- Registros do Access: deixar o diploma em branco. Se o RHNet exigir, o item falha com a mensagem do RHNet.
- Decisões da auditoria de 02/10 que valem para o robô:
  - não mexer na UA (sai a seleção da 18468);
  - "Folha processada bloqueada" para o lote e não marca nada, o registro continua pendente;
  - alerta desconhecido vira falha e para o lote;
  - erro comum num item (por exemplo, tipo sem código) não derruba os outros.

## Pendências
- O resto dos passos do robô (item 4 em diante).
- Os 3 códigos que faltam: decidir se o usuário informa os códigos ou se o robô avisa "tipo sem código" e segue o lote.
- Corrigir os 3 nomes gravados sem " - " (traduzir no robô ou corrigir na API).
- Data do diploma no RHNet: usar `data_diploma` ou `data_publicacao`.
- Término ou quantidade: o `qtd_meses` do robô atual não preenche nada.

## Lembretes
- Cada rota e service do Portal tem o seu `try/except` com `logging.error` e traceback, devolvendo `{"status": "error", "message": ...}`.
- Não remover validação do JavaScript sem perguntar.
- Sem "Co-Authored-By: Claude" nos commits.

## Próximas instruções
(colar aqui)