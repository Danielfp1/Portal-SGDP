------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Tabelas base
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

CREATE TABLE `SGDP_REFERENCIAS` (
  `id`                          int NOT NULL AUTO_INCREMENT,
  `mes`                         varchar(20) NOT NULL COMMENT 'Mês de referência do pagamento.',
  `ano`                         int NOT NULL COMMENT 'Ano da folha de pagamento.',
  `comparativos_de_diferencas`  varchar(20) DEFAULT NULL COMMENT 'Dia limite para a comparação de diferenças.',
  `comparativos`                varchar(20) DEFAULT NULL COMMENT 'Dia limite para a comparação.',
  `bloqueios`                   varchar(20) DEFAULT NULL COMMENT 'Dia limite para bloqueio.',
  `entrega_tesouro`             varchar(20) DEFAULT NULL COMMENT 'Dia limite da entrega.',
  `atualizado_em`               TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `mes_ano` (`mes`,`ano`)
);


CREATE TABLE `SGDP_COORDENACOES_REGIONAIS` (
  `id`                      int NOT NULL AUTO_INCREMENT,
  `nome`                    varchar(255) NOT NULL COMMENT 'Nome da coordenação regional.',
  `atualizado_em`           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`               TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `nome` (`nome`)
);


CREATE TABLE `SGDP_MUNICIPIOS` (
  `id`                      int NOT NULL AUTO_INCREMENT,
  `nome`                    varchar(255) NOT NULL COMMENT 'Nome do município.',
  `coordenacao_regional_id` int NOT NULL COMMENT 'Id referente à coordenação regional provida da tabela SGDP_COORDENACOES_REGIONAIS.',
  `atualizado_em`           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`               TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `nome` (`nome`),
  CONSTRAINT `fk_sgdp_municipios_coordenacao_regional_id` FOREIGN KEY (`coordenacao_regional_id`) REFERENCES `SGDP_COORDENACOES_REGIONAIS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_UNIDADES` (
  `id`                      int NOT NULL AUTO_INCREMENT,
  `coordenacao_regional_id` int NOT NULL COMMENT 'Id referente à coordenação regional provida da tabela SGDP_COORDENACOES_REGIONAIS.',
  `municipio_id`            int NOT NULL COMMENT 'Id referente ao município provido da tabela SGDP_MUNICIPIOS.',
  `mdl`                     varchar(5) NOT NULL COMMENT 'Número único relacionado ao SEI.',
  `inep`                    varchar(20) DEFAULT NULL COMMENT 'Código relacionado às unidades escolares.',
  `nome_folha`              varchar(255) NOT NULL COMMENT 'Nome da unidade no RHNet.',
  `nome_analitico`          varchar(255) NOT NULL COMMENT 'Nome da unidade no arquivo analítico.',
  `caracteristica`          varchar(100) DEFAULT NULL COMMENT 'Característica da unidade. Exemplo: CEPI 9h, CEPI 7h, etc.',
  `tipo`                    varchar(100) COMMENT 'Tipo da escola no Escola Estrutura.xlsx do Goiás 360.',
  `unidade_superior`        varchar(5) DEFAULT NULL COMMENT 'MDL da unidade superior.',
  `atualizado_em`           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `mdl` (`mdl`),
  UNIQUE KEY `inep` (`inep`),
  CONSTRAINT `fk_sgdp_unidades_municipio_id` FOREIGN KEY (`municipio_id`) REFERENCES `SGDP_MUNICIPIOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_unidades_coordenacao_regional_id` FOREIGN KEY (`coordenacao_regional_id`) REFERENCES `SGDP_COORDENACOES_REGIONAIS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_UNIDADES_HISTORICO` (
  `id`                      int NOT NULL AUTO_INCREMENT,
  `unidade_id`              int NOT NULL COMMENT  'Chave estrangeira para a tabela SGDP_UNIDADES.',
  `coordenacao_regional_id` int NOT NULL COMMENT  'Chave estrangeira para a tabela SGDP_COORDENACOES_REGIONAIS.',
  `municipio_id`            int NOT NULL COMMENT  'Chave estrangeira para a tabela SGDP_MUNICIPIOS.',
  `mdl`                     varchar(5) NOT NULL COMMENT 'Número único relacionado ao SEI.',
  `inep`                    varchar(20) COMMENT 'Código relacionado às unidades escolares.',
  `nome_folha`              varchar(255) NOT NULL COMMENT 'Nome da unidade no RHNet.',
  `nome_analitico`          varchar(255) NOT NULL COMMENT 'Nome da unidade no arquivo analítico.',
  `caracteristica`          varchar(100) COMMENT 'Característica da unidade. Exemplo: CEPI 9h, CEPI 7h, etc.',
  `tipo`                    varchar(100) COMMENT 'Tipo da escola no Escola Estrutura.xlsx do Goiás 360.',
  `unidade_superior`        varchar(5) DEFAULT NULL COMMENT 'MDL referente à unidade superior.',
  `atualizado_em`           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (id),
  CONSTRAINT  `fk_sgdp_historico_unidades_unidade_id` FOREIGN KEY (`unidade_id`) REFERENCES `SGDP_UNIDADES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT  `fk_sgdp_historico_unidades_municipio_id` FOREIGN KEY (`municipio_id`) REFERENCES `SGDP_MUNICIPIOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT  `fk_sgdp_historico_unidades_coordenacao_regional_id` FOREIGN KEY (`coordenacao_regional_id`) REFERENCES `SGDP_COORDENACOES_REGIONAIS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_SERVIDORES` (
  `id`              int NOT NULL AUTO_INCREMENT,
  `cpf`             varchar(14) NOT NULL COMMENT 'CPF do servidor.',
  `nome`            varchar(80) NOT NULL COMMENT 'Nome do servidor.',
  `data_nascimento` DATE COMMENT 'Data de nascimento do servidor.',
  `sexo`            varchar(1) COMMENT 'Sexo do servidor. M ou F.',
  `rg`              varchar(20) DEFAULT NULL COMMENT 'Número do RG do servidor.',
  `escolaridade`    varchar(150) COMMENT 'Escolaridade do servidor.',
  `nome_mae`        varchar(80) COMMENT 'Nome da mãe do servidor.',
  `atualizado_em`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `cpf` (`cpf`)
);


CREATE TABLE `SGDP_ENDERECOS` (
  `id`                      int NOT NULL AUTO_INCREMENT,
  `servidor_id`             int NOT NULL COMMENT 'Id referente ao servidor da tabela SGDP_SERVIDORES.',
  `tipo_logradouro`         varchar(50) DEFAULT NULL,
  `nome_logradouro`         varchar(255) DEFAULT NULL,
  `informacao_complementar` varchar(255) DEFAULT NULL,
  `numero_imovel`           varchar(10) DEFAULT NULL,
  `quadra`                  varchar(10) DEFAULT NULL,
  `lote`                    varchar(20) DEFAULT NULL,
  `bairro`                  varchar(100) DEFAULT NULL,
  `municipio`               varchar(50) DEFAULT NULL,
  `uf`                      varchar(2) DEFAULT NULL,
  `cep`                     varchar(10) DEFAULT NULL,
  `atualizado_em`           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_enderecos_servidor_id` FOREIGN KEY (`servidor_id`) REFERENCES `SGDP_SERVIDORES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_CONTATOS` (
  `id`              int NOT NULL AUTO_INCREMENT,
  `servidor_id`     int NOT NULL COMMENT 'Id referente ao servidor da tabela SGDP_SERVIDORES.',
  `tipo_contato`    varchar(50) COMMENT 'Tipo de contato. Telefone, e-mail, celular.',
  `contato`         varchar(100) DEFAULT NULL COMMENT 'Contato do servidor.',
  `atualizado_em`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `key_servidor_id_tipo_contato` (`servidor_id`,`tipo_contato`),
  CONSTRAINT `fk_sgdp_contatos_servidor_id` FOREIGN KEY (`servidor_id`) REFERENCES `SGDP_SERVIDORES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_FUNCOES` (
  `id`                      int NOT NULL COMMENT 'Código da função. Consulte em MDL > Manter Funções.',
  `descricao`               varchar(100) NOT NULL COMMENT 'Descrição da função. Consulte em MDL > Manter Funções.',
  `classificacao`           varchar(50) NOT NULL COMMENT 'Classificação da função. Consulte em MDL > Manter Funções.',
  `data_inicio_da_vigencia` DATE NOT NULL COMMENT 'Data de início da vigência da função. Consulte em MDL > Manter Funções.',
  `data_fim_da_vigencia`    DATE DEFAULT NULL COMMENT 'Data de fim da vigência da função. Consulte em MDL > Manter Funções.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  `atualizado_em`           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  PRIMARY KEY (`id`)
);


CREATE TABLE `SGDP_CARGOS_GRUPOS` (
  `id`                              int NOT NULL COMMENT 'Código do grupo de cargos. Consultar no RHNET > Cadastro > Cargo.',
  `descricao`                       varchar(80) NOT NULL COMMENT 'Descrição do grupo de cargos. Consultar no RHNET > Cadastro > Cargo.',
  `tipo`                            varchar(50) NOT NULL COMMENT 'Tipo do grupo de cargos. Consultar no RHNET > Cadastro > Cargo.',
  `categoria_trabalhador`           varchar(255) NOT NULL COMMENT 'Categoria do trabalhador. Consultar no RHNET > Cadastro > Cargo.',
  `unidade_de_pagamento`            varchar(50) NOT NULL COMMENT 'Unidade de pagamento. Consultar no RHNET > Cadastro > Cargo.',
  `tipo_de_contrato_de_trabalho`    varchar(80) NOT NULL COMMENT 'Tipo de contrato de trabalho. Consultar no RHNET > Cadastro > Cargo.',
  `regime_previdencia`              varchar(50) NOT NULL COMMENT 'Regime previdenciário. Consultar no RHNET > Cadastro > Cargo.',
  `status`                          varchar(15) NOT NULL COMMENT 'Status do grupo de cargos. Consultar no RHNET > Cadastro > Cargo.',
  `atualizado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`)
);


CREATE TABLE `SGDP_CARGOS` (
    `id`                    int NOT NULL COMMENT 'Código do cargo. Consultar no RHNET > Cadastro > Cargo.',
    `descricao`             varchar(255) NOT NULL COMMENT 'Descrição do cargo. Consultar no RHNET > Cadastro > Cargo.',
    `cargos_grupos_id`      int NOT NULL COMMENT 'Id referente ao registro de SGDP_GRUPOS_CARGOS. Consultar no RHNET > Cadastro > Cargo.',
    `estrutura_salarial`    varchar(255) NOT NULL COMMENT 'Estrutura salarial. Consultar no RHNET > Cadastro > Cargo.',
    `jornada_de_trabalho`   varchar(50) NOT NULL COMMENT 'Jornada de trabalho do cargo. Consultar no RHNET > Cadastro > Cargo.',
    `simbolo`               varchar(25) NOT NULL COMMENT 'Símbolo do cargo. Consultar no RHNET > Cadastro > Cargo.',
    `data_de_extincao`      DATE DEFAULT NULL COMMENT 'Data de extinção do cargo. Consultar no RHNET > Cadastro > Cargo.',
    `atualizado_em`         TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
    PRIMARY KEY (`id`),
    CONSTRAINT `fk_sgdp_cargos_cargos_grupos_id` FOREIGN KEY (`cargos_grupos_id`) REFERENCES `SGDP_CARGOS_GRUPOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_VINCULOS` (
  `id`                  int NOT NULL AUTO_INCREMENT,
  `vinculo`             int COMMENT 'Número do vínculo.',
  `servidor_id`         int NOT NULL COMMENT 'Id referente ao servidor da tabela SGDP_SERVIDORES.',
  `cargo_id`            int COMMENT 'Id referente ao cargo da tabela SGDP_CARGOS.',
  `situacao_vinculo`    varchar(50) COMMENT 'Descrição da situação do vínculo.',
  `data_inicio`         DATE COMMENT 'Data de inclusão do vínculo.',
  `data_fim`            DATE COMMENT 'Data de exclusão do vínculo.',
  `atualizado_em`       TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_vinculos_servidor_id` FOREIGN KEY (`servidor_id`) REFERENCES `SGDP_SERVIDORES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_vinculos_cargo_id` FOREIGN KEY (`cargo_id`) REFERENCES `SGDP_CARGOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_VINCULOS_CARGOS` (
  `id`              int NOT NULL AUTO_INCREMENT,
  `vinculo_id`      int NOT NULL COMMENT 'Id referente ao vínculo provido da tabela SGDP_VINCULOS.',
  `cargo_id`        int NOT NULL COMMENT 'Id referente ao cargo provido da tabela SGDP_CARGOS.',
  `data_inicio`     DATE NOT NULL COMMENT 'Data de início do vínculo com o cargo.',
  `data_fim`        DATE DEFAULT NULL COMMENT 'Data de fim do vínculo com o cargo.',
  `atualizado_em`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_cargos_vinculos_vinculo_id` FOREIGN KEY (`vinculo_id`) REFERENCES `SGDP_VINCULOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_cargos_vinculos_cargo_id` FOREIGN KEY (`cargo_id`) REFERENCES `SGDP_CARGOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE SGDP_MODULACOES (
  `id`              int NOT NULL AUTO_INCREMENT,
  `vinculo_id`      int NOT NULL COMMENT 'Id referente ao vínculo provido da tabela SGDP_VINCULOS.',
  `funcao_id`       int DEFAULT NULL COMMENT 'Id referente à função provida da tabela SGDP_FUNCOES.',
  `unidade_id`      int NOT NULL COMMENT 'Id referente à unidade provida da tabela SGDP_UNIDADES.',
  `carga_horaria`   float NOT NULL COMMENT 'Resumo da carga horária em horas. Carga horária dos professores detalhada em SGDP_AULAS.',
  `data_inicio`     DATE COMMENT 'Data de início da modulação.',
  `data_fim`        DATE DEFAULT NULL COMMENT 'Data de fim da modulação.',
  `atualizado_em`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`       TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_modulacoes_vinculo_id` FOREIGN KEY (`vinculo_id`) REFERENCES `SGDP_VINCULOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_modulacoes_funcao_id` FOREIGN KEY (`funcao_id`) REFERENCES `SGDP_FUNCOES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_modulacoes_unidade_id` FOREIGN KEY (`unidade_id`) REFERENCES `SGDP_UNIDADES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_AULAS` (
  `id`                                  int NOT NULL AUTO_INCREMENT,
  `vinculo_id`                          int NOT NULL COMMENT 'Id referente ao vínculo provido da tabela SGDP_VINCULOS.',
  `funcao_id`                           int NOT NULL COMMENT 'Id referente à função provida da tabela SGDP_FUNCOES.',
  `unidade_id`                          int NOT NULL COMMENT 'Id referente à unidade provida da tabela SGDP_UNIDADES.',
  `codigo_composicao`                   int DEFAULT NULL COMMENT 'Código da composição.',
  `composicao`                          varchar(255) DEFAULT NULL COMMENT 'Curso no MDL. Ensino Fundamental Especial II - Anos Iniciais, Educação Especial de Jovens e Adultos - 3ª Etapa.',
  `serie`                               varchar(50) DEFAULT NULL COMMENT 'Série da aula. 1º, 2º, 3º.',
  `codigo_turma`                        int DEFAULT NULL COMMENT 'Código da turma.',
  `turma`                               varchar(255) DEFAULT NULL COMMENT 'Turma da aula. 2A, 2B, 2C.',
  `turno`                               varchar(50) NOT NULL COMMENT 'Turno da aula. Matutino, Vespertino, Noturno.',
  `integral`                            varchar(50) DEFAULT NULL COMMENT 'Flag para indicar aulas do período integral. Tipo Turma no MDL.',
  `semestral`                           varchar(50) DEFAULT NULL COMMENT 'Flag para indicar aulas semestrais.',
  `codigo_disciplina`                   int DEFAULT NULL COMMENT 'Código da disciplina.',
  `disciplina`                          varchar(100) DEFAULT NULL COMMENT 'Disciplina da aula. Matemática, história, geografia.',
  `base_matriz`                         varchar(50) DEFAULT NULL COMMENT 'Base da matriz curricular. Base Nacional Comum, Parte Diversificada.',
  `codigo_area_do_conhecimento`         int DEFAULT NULL COMMENT 'Código da área de conhecimento.',
  `area_do_conhecimento`                varchar(50) DEFAULT NULL COMMENT 'Área de conhecimento da disciplina. Linguagens, Matemática, Ciências Humanas.',
  `carga_horaria_matriz`                int DEFAULT NULL COMMENT 'Carga horária da matriz curricular.',
  `carga_horaria_aulas`                 int DEFAULT NULL COMMENT 'Carga horária semanal da aula em hora-aula.',
  `carga_horaria_horas`                 float NOT NULL COMMENT 'Carga horária semanal da aula em hora-relógio.',
  `substituicao`                        varchar(50) NOT NULL COMMENT 'Flag ou comentário para indicar aula de substituição.',
  `fase`                                varchar(50) DEFAULT NULL COMMENT 'Fase da aula. Ensino Fundamental, Ensino Médio.',
  `ensino_modalidade`                   varchar(255) DEFAULT NULL COMMENT 'Ensino Regular, Educação Especial, Educação de Jovens e Adultos, etc.',
  `ensino_nivel`                        varchar(255) DEFAULT NULL COMMENT 'Ensino Fundamental, Ensino Médio, Educação Infantil, etc.',
  `data_inicio`                         DATE NOT NULL COMMENT 'Data de início das aulas.', 
  `data_fim`                            DATE NOT NULL COMMENT 'Data final das aulas.',
  `atualizado_em`                       TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                           TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_aulas_vinculo_id` FOREIGN KEY (`vinculo_id`) REFERENCES `SGDP_VINCULOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_aulas_funcao_id` FOREIGN KEY (`funcao_id`) REFERENCES `SGDP_FUNCOES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_aulas_unidade_id` FOREIGN KEY (`unidade_id`) REFERENCES `SGDP_UNIDADES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);

CREATE TABLE `SGDP_RUBRICAS_GRUPOS` (
  `id`            int NOT NULL AUTO_INCREMENT COMMENT 'Código do grupo de rubricas. Consultar no RHNET > Cadastro > Rubrica.',
  `descricao`     varchar(255) NOT NULL COMMENT 'Nome do grupo de rubricas. Consultar no RHNET > Cadastro > Rubrica.',
  `atualizado_em` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`)
);


CREATE TABLE `SGDP_RUBRICAS` (
  `id`                int NOT NULL AUTO_INCREMENT COMMENT 'Código da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.',
  `grupo_rubricas_id` int NOT NULL COMMENT 'Id referente ao grupo de rubricas provido da tabela SGDP_RUBRICAS_GRUPOS.',
  `nome_abreviado`    varchar(100) NOT NULL COMMENT 'Nome abreviado da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.',
  `classe`            varchar(50) NOT NULL COMMENT 'Classe da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.',
  `tipo`              varchar(50) NOT NULL COMMENT 'Tipo da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.',
  `data_inclusao`     DATE NOT NULL COMMENT 'Data de início da vigência da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.',
  `status`            varchar(50) NOT NULL COMMENT 'Status da rubrica. Consultar no RHNET > Cadastro > Rubrica > Rubrica.',
  `atualizado_em`     TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_rubricas_grupo_rubricas_id` FOREIGN KEY (`grupo_rubricas_id`) REFERENCES `SGDP_RUBRICAS_GRUPOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_RUBRICAS_VINCULOS` (
  `id`            int NOT NULL AUTO_INCREMENT,
  `referencia_id` int NOT NULL COMMENT 'Referência da folha de pagamento a que se refere o registro. Exemplo: 82024, 122025.',
  `vinculo_id`    int NOT NULL COMMENT 'Id referente ao vínculo provido da tabela SGDP_VINCULOS.',
  `rubrica_id`    int NOT NULL COMMENT 'Id referente à rubrica provida da tabela SGDP_RUBRICAS.',
  `valor`         float NOT NULL COMMENT 'Valor da rubrica.',
  `atualizado_em` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_rubricas_vinculos_referencia_id` FOREIGN KEY (`referencia_id`) REFERENCES `SGDP_REFERENCIAS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_rubricas_vinculos_vinculo_id` FOREIGN KEY (`vinculo_id`) REFERENCES `SGDP_VINCULOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_rubricas_vinculos_rubrica_id` FOREIGN KEY (`rubrica_id`) REFERENCES `SGDP_RUBRICAS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Tabelas para o sistema de acessos
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


CREATE TABLE `SGDP_SISTEMAS` (
  `id`            int NOT NULL AUTO_INCREMENT,
  `nome`          varchar(80) NOT NULL COMMENT 'Nome do sistema.',
  `versao`        varchar(10) NOT NULL COMMENT 'Versão do sistema.',
  `atualizado_em` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `nome` (`nome`)
);


CREATE TABLE `SGDP_USUARIOS` (
  `id`            int NOT NULL AUTO_INCREMENT,
  `servidor_id`   int NOT NULL COMMENT 'Id referente ao servidor provido da tabela SGDP_SERVIDORES.',
  `hash_senha`    varchar(255) NOT NULL COMMENT 'Hash da senha.',
  `atualizado_em` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `servidor_id` (`servidor_id`),
  CONSTRAINT `fk_sgdp_usuarios_servidor_id` FOREIGN KEY (`servidor_id`) REFERENCES `SGDP_SERVIDORES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_NIVEIS_ACESSOS` (
  `id`            int NOT NULL AUTO_INCREMENT,
  `nivel`         varchar(50) NOT NULL COMMENT 'Nível de acesso do usuário.',
  `atualizado_em` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `nivel` (`nivel`)
);


CREATE TABLE `SGDP_ACESSOS` (
  `id`              int NOT NULL AUTO_INCREMENT,
  `usuario_id`      int NOT NULL COMMENT 'Id referente ao usuário provido da tabela SGDP_USUARIOS.',
  `sistema_id`      int NOT NULL COMMENT 'Id referente ao sistema provido da tabela SGDP_SISTEMAS.',
  `nivel_acesso_id` int NOT NULL COMMENT 'Id referente ao nível de acesso provido da tabela SGDP_NIVEIS_ACESSOS.',
  `atualizado_em`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  UNIQUE KEY `id` (`id`),
  CONSTRAINT `fk_sgdp_acessos_usuario_id` FOREIGN KEY (`usuario_id`) REFERENCES `SGDP_USUARIOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_acessos_sistema_id` FOREIGN KEY (`sistema_id`) REFERENCES `SGDP_SISTEMAS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_acessos_nivel_acesso` FOREIGN KEY (`nivel_acesso_id`) REFERENCES `SGDP_NIVEIS_ACESSOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Tabelas para o sistema de férias
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


CREATE TABLE `SGDP_FERIAS_PEDIDOS` (
  `id`                int NOT NULL AUTO_INCREMENT,
  `vinculo_id`        int NOT NULL COMMENT 'Id referente ao servidor provido da tabela SGDP_SERVIDORES.',
  `processo`          varchar(20) NOT NULL COMMENT 'Número do processo do SEI relacionado.',
  `inicio_aquisitivo` DATE NOT NULL COMMENT 'Data de início do período aquisitivo.',
  `fim_aquisitivo`    DATE NOT NULL COMMENT 'Data de fim do período aquisitivo.',
  `dias`              int DEFAULT NULL COMMENT 'Quantidade de dias para o gozo de férias.',
  `inicio_gozo`       DATE NOT NULL COMMENT 'Data de início do período de gozo.',
  `fim_gozo`          DATE NOT NULL COMMENT 'Data de fim do período de gozo.',
  `parcela`           varchar(50) NOT NULL COMMENT 'Status da parcela que será usufruido',
  `observacoes`       text DEFAULT NULL COMMENT 'Observações referentes ao pedido de férias.',
  `analista`          varchar(80) NOT NULL COMMENT 'Nome do analista que cadastrou o pedido',
  `data_registro`     DATE NOT NULL COMMENT 'Data que foi cadastrado o pedido.',
  `bloco`             int NOT NULL COMMENT 'Número do bloco que será disponibilizado no SEI.',
  `documento`         int NOT NULL COMMENT 'Número do documento que foi gerado a concessão de férias.',
  `status_analise`    varchar(400) DEFAULT NULL COMMENT 'Status da análise do pedido de férias.',
  `status_rhnet`      varchar(255) DEFAULT NULL COMMENT 'Resposta da automação no Rhnet.',
  `status_sei`        varchar(255) DEFAULT NULL COMMENT 'Resposta da automação no SEI.',
  `atualizado_em`     TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_ferias_vinculo_id` FOREIGN KEY (`vinculo_id`) REFERENCES `SGDP_VINCULOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_FERIAS_BLOCOS_INTERNOS` (
  `id`    int NOT NULL AUTO_INCREMENT,
  `mdl`   int NOT NULL COMMENT 'Número do MDL da unidade',
  `nome`  varchar(255) NOT NULL COMMENT  'Mensagem de log.',
  `grupo` int NOT NULL COMMENT  'Número do MDL do servidor',
  `atualizado_em` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`)
);


CREATE TABLE `SGDP_FERIAS_PROCESSOS_CENTRALIZADA` (
  `id`            int NOT NULL AUTO_INCREMENT,
  `vinculo_id`    int NOT NULL COMMENT 'Chave estrangeira que se refere ao vinculo do servidor',
  `modulacao_id`  int NOT NULL COMMENT  'Chave que referência a modulação do servidor.',
  `bloco_id`      int NOT NULL COMMENT  'Número do id referente ao bloco interno',
  `processo`      varchar(255) NOT NULL COMMENT  'Número do processo do servidor.',
  `atualizado_em` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',	
  `criado_em`     TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_ferias_processos_centralizada_vinculo_id` FOREIGN KEY (`vinculo_id`) REFERENCES `SGDP_VINCULOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_ferias_processos_centralizada_modulacao_id` FOREIGN KEY (`modulacao_id`) REFERENCES `SGDP_MODULACOES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_ferias_processos_centralizada_bloco_id` FOREIGN KEY (`bloco_id`) REFERENCES `SGDP_FERIAS_BLOCOS_INTERNOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Tabelas para o sistema de agendamento
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


CREATE TABLE `SGDP_SISTEMA_AGENDAMENTOS_AGENDAMENTOS` (
  `id`                      int NOT NULL AUTO_INCREMENT,
  `servidor_id`             int NOT NULL COMMENT 'Id referente ao servidor provido da tabela SGDP_SERVIDORES.',
  `data_agendamento`        TIMESTAMP NOT NULL COMMENT 'Data e hora agendada para o agendamento.',
  `coordenacao_regional_id` int NOT NULL COMMENT 'Id referente à coordenação regional provida da tabela SGDP_COORDENACOES_REGIONAIS onde será feito o atendimento.',
  `descricao`               varchar(255) NOT NULL COMMENT 'Descrição do agendamento.',
  `status`                  varchar(255) NOT NULL COMMENT 'Flag para indicar se o agendamento foi realizado.',
  `atualizado_em`           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`               TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_sistema_agendamentos_servidor_id` FOREIGN KEY (`servidor_id`) REFERENCES `SGDP_SERVIDORES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_sistema_agendamentos_coordenacao_regional_id` FOREIGN KEY (`coordenacao_regional_id`) REFERENCES `SGDP_COORDENACOES_REGIONAIS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_SISTEMA_AGENDAMENTO_COORDENACOES_REGIONAIS`(
  `id`                      int NOT NULL AUTO_INCREMENT,
  `coordenacao_regional_id` int NOT NULL COMMENT 'Id referente à coordenação regional provida da tabela SGDP_COORDENACOES_REGIONAIS.',
  `horario`                 TIME NOT NULL COMMENT 'Horário de agendamento da coordenação regional.',
  `vagas`                   int NOT NULL COMMENT 'Quantidade de vagas disponíveis para agendamento.',
  `atualizado_em`           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`               TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_agendamentos_coordenacoes_regionais_id` FOREIGN KEY (`coordenacao_regional_id`) REFERENCES `SGDP_COORDENACOES_REGIONAIS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Tabelas para o sistema de atualização do banco de dados
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


CREATE TABLE `SGDP_ATUALIZACOES` (
  `id`                  int NOT NULL AUTO_INCREMENT,
  `tabela`              varchar(50)  NOT NULL COMMENT 'Nome da tabela que foi atualizada.',
  `ultima_atualizacao`  TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização da tabela.',
  `atualizado_em`       TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  UNIQUE KEY `tabela` (`tabela`)
);


CREATE TABLE `SGDP_SISTEMA_ATUALIZACAO_BANCO_LOG_VINCULOS` (
  `id`            int NOT NULL AUTO_INCREMENT,
  `vinculo_id`    int COMMENT 'Id referente ao vínculo provido da tabela SGDP_VINCULOS.',
  `mensagem`      varchar(255) NOT NULL COMMENT 'Mensagem de log.',
  `atualizado_em` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`     TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_sistema_atualizacao_banco_vinculos_vinculo_id` FOREIGN KEY (`vinculo_id`) REFERENCES `SGDP_VINCULOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Tabelas para o sistema de processo seletivo grad e ged
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


CREATE TABLE `SGDP_SISTEMA_CONCURSO_PROCESSOS` (
  `id`            int NOT NULL AUTO_INCREMENT,
  `referencia`    varchar(15) NOT NULL COMMENT 'Referência do processo.', 
  `vinculo_id`    int NOT NULL COMMENT 'Id referente ao vínculo provido da tabela SGDP_VINCULOS.',
  `processo`      varchar(20) NOT NULL COMMENT 'Número do processo do servidor.',
  `cpf`           varchar(14) NOT NULL COMMENT 'CPF do servidor.',
  `nome`          varchar(80) NOT NULL COMMENT 'Nome do servidor.',
  `status_grade`  varchar(80) NOT NULL COMMENT 'Status no sistema GRAD (Gerência de Registro de Admissão - TCE).',
  `status_ged`    varchar(80) NOT NULL COMMENT 'Status do GED (Gerenciador Eletrônico de Documentos).',
  `atualizado_em` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`     TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_sistema_autoged_dados_ps2022_vinculo_id` FOREIGN KEY (`vinculo_id`) REFERENCES `SGDP_VINCULOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Tabelas para o sistema de processo seletivo simplificado
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


CREATE TABLE `SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS` (
  `id`            int NOT NULL AUTO_INCREMENT,
  `descricao`     varchar(255) NOT NULL COMMENT 'Descrição do processo seletivo.',
  `status`        varchar(50) NOT NULL COMMENT 'Status do processo seletivo.',
  `atualizado_em` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`     TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`)
);


CREATE TABLE `SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES` (
  `id`                            int NOT NULL COMMENT 'Número de inscrição do candidato.',
  `processo_id`                   int NOT NULL COMMENT 'Id referente ao processo seletivo provido da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS.',
  `cpf`                           varchar(14) NOT NULL COMMENT 'CPF do candidato.',
  `nome`                          varchar(80) NOT NULL COMMENT 'Nome do candidato.',
  `nome_mae`                      varchar(80) COMMENT 'Nome da mãe do candidato.',
  `sexo`                          varchar(20) COMMENT 'Sexo do candidato.',
  `data_nascimento`               DATE NOT NULL COMMENT 'Data de nascimento do candidato é utilizada como critério de desempate.',
  `rg`                            varchar(20) COMMENT 'RG do candidato.',
  `email`                         varchar(100) COMMENT 'E-mail do candidato.',
  `telefone_residencial`          varchar(20) COMMENT 'Telefone residencial do candidato.',
  `telefone_celular`              varchar(20) COMMENT 'Telefone celular do candidato.',
  `municipio_id`                  int NOT NULL COMMENT 'Id referente ao município provido da tabela SGDP_MUNICIPIOS.',
  `disciplina`                    varchar(100) NOT NULL COMMENT 'Disciplina a que se refere o candidato.',
  `tipo_formacao`                 varchar(50) COMMENT 'Tipo de formação do candidato. Exemplo: Licenciatura, Bacharelado.',
  `pontuacao_formacao`            float COMMENT 'Pontuação da formação do candidato.',
  `pontuacao_curso_complementar`  float COMMENT 'Pontuação do curso complementar do candidato.',
  `pontuacao_experiencia`         float COMMENT 'Pontuação da experiência do candidato.',
  `pontuacao_total`               float COMMENT 'Pontuação total do candidato.',
  `concorrencia`                  varchar(50) COMMENT 'Tipo de concorrência do candidato. Exemplo: Ampla concorrência, PCD, recém-formado.',
  `posicao_ampla_concorrencia`    int COMMENT 'Posição do candidato na ampla concorrência.',
  `posicao_sistema_cotas`         int COMMENT 'Posição do candidato no sistema de cotas.',
  `situacao`                      varchar(50) COMMENT 'Situação da inscrição. Exemplo: Habilitado(a) ou NULL.',
  `atualizado_em`                 TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`                     TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_inscricoes_municipio_id` FOREIGN KEY (`municipio_id`) REFERENCES `SGDP_MUNICIPIOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_inscricoes_processo_id` FOREIGN KEY (`processo_id`) REFERENCES `SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_SISTEMA_PROCESSO_SELETIVO_DOCUMENTOS` (
  `id`                int NOT NULL AUTO_INCREMENT,
  `inscricao_id`      int NOT NULL COMMENT 'Id referente à inscrição provida da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES.',
  `tipo`              varchar(50) NOT NULL COMMENT 'Tipo do documento. Exemplo: Diploma, Certificado, Declaração.',
  `numero_documento`  varchar(20) NOT NULL COMMENT 'Número do documento no SEI.',
  `flag_validacao`     tinyint(1) COMMENT 'Flag para indicar se o documento foi validado.',
  `observacao`        varchar(255) COMMENT 'Observação quanto à validação do documento.',
  `atualizado_em`     TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`         TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_documentos_inscricao_id` FOREIGN KEY (`inscricao_id`) REFERENCES `SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES_STATUS` (
  `id`                  int NOT NULL AUTO_INCREMENT,
  `status`              varchar(50) NOT NULL COMMENT 'Status da solicitação. Exemplo: Em análise, Indeferido, Aguardando convocação, Candidato convocado, Analisando documentos, Concluído.',
  `pendente_cre`        tinyint(1) NOT NULL COMMENT 'Flag para indicar se a solicitação está pendente de ação da CRE.',
  `pendente_analise`    tinyint(1) NOT NULL COMMENT 'Flag para indicar se a solicitação está pendente de análise da GEMORF.',
  `pendente_convocacao` tinyint(1) NOT NULL COMMENT 'Flag para indicar se a solicitação está pendente de convocação.',
  `atualizado_em`       TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`           TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`)
);


CREATE TABLE `SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES` (
  `id`               int NOT NULL AUTO_INCREMENT,
  `processo_id`      int NOT NULL COMMENT 'Id referente ao processo seletivo provido da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS.',
  `municipio_id`     int NOT NULL COMMENT 'Id referente ao município provido da tabela SGDP_MUNICIPIOS.',
  `disciplina`       varchar(100) NOT NULL COMMENT 'Disciplina a que se refere o candidato.',
  `processo`         varchar(255) NOT NULL COMMENT 'Número do processo SEI relacionado.',
  `data_solicitacao` DATE NOT NULL COMMENT 'Data da solicitação.',
  `usuario_id`       int NOT NULL COMMENT 'Id referente ao usuário provido da tabela SGDP_USUARIOS.',
  `status_id`        int NOT NULL COMMENT 'Id referente ao status provido da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES_STATUS.',
  `observacao`       varchar(255) COMMENT 'Observação do analista.',
  `atualizado_em`    TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`        TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_solicitacoes_municipio_id` FOREIGN KEY (`municipio_id`) REFERENCES `SGDP_MUNICIPIOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_solicitacoes_processo_id` FOREIGN KEY (`processo_id`) REFERENCES `SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_solicitacoes_usuario_id` FOREIGN KEY (`usuario_id`) REFERENCES `SGDP_USUARIOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_solicitacoes_status_id` FOREIGN KEY (`status_id`) REFERENCES `SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES_STATUS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


CREATE TABLE `SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES_STATUS` (
  `id`              int NOT NULL AUTO_INCREMENT,
  `status`          varchar(50) NOT NULL COMMENT 'Status da convocação. Exemplo: Candidato convocado, Desistencia formal, Desistencia informal, Aprovado na entrevista, Reprovado na entrevista, Liberado para nova convocação, Finalizado sem possibilidade de retorno, Prazo contratual finalizado.',
  `edicao`          TINYINT(1) NOT NULL DEFAULT 0 COMMENT 'Flag para indicar se o registro de inscrição relacionado à convocação pode ser editado.',
  `atualizado_em`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`       TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`)
);


CREATE TABLE `SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES` (
  `id`                      int NOT NULL AUTO_INCREMENT,
  `inscricao_id`            int NOT NULL COMMENT 'Id referente à inscrição provida da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES.',
  `solicitacao_id`          int NOT NULL COMMENT 'Id referente à solicitação provida da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES.',
  `status_id`               INT NOT NULL COMMENT 'Status da convocação provido da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES_STATUS.',
  `data_convocacao`         DATE COMMENT 'Data da convocaçao.',
  `vinculo`                 varchar(20) COMMENT 'Vínculo do candidato.',
  `documento_id`            int COMMENT 'Id referente ao documento provido da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_DOCUMENTOS.',
  `data_inicio_impedimento` DATE COMMENT 'Data de início do impedimento, se houver, relacionado ao documento_id.',
  `data_fim_impedimento`    DATE COMMENT 'Data de fim do impedimento, se houver, relacionado ao documento_id.',
  `atualizado_em`           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Data e hora da última atualização do registro.',
  `criado_em`               TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Data e hora da criação do registro.',
  PRIMARY KEY (`id`),
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_convocacoes_inscricao_id` FOREIGN KEY (`inscricao_id`) REFERENCES `SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_convocacoes_solicitacao_id` FOREIGN KEY (`solicitacao_id`) REFERENCES `SGDP_SISTEMA_PROCESSO_SELETIVO_SOLICITACOES` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_convocacoes_status_id` FOREIGN KEY (`status_id`) REFERENCES `SGDP_SISTEMA_PROCESSO_SELETIVO_CONVOCACOES_STATUS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_sgdp_sistema_processo_seletivo_convocacoes_documento_id` FOREIGN KEY (`documento_id`) REFERENCES `SGDP_SISTEMA_PROCESSO_SELETIVO_DOCUMENTOS` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
);


------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Views utilitárias
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


CREATE VIEW `SGDP_VIEW_VINCULOS_ATIVOS` AS
SELECT
  `SGDP_VINCULOS`.`id` AS `id`,
  `SGDP_VINCULOS`.`vinculo` AS `vinculo`,
  `SGDP_VINCULOS`.`servidor_id` AS `servidor_id`,
  `SGDP_VINCULOS`.`cargo_id` AS `cargo_id`,
  `SGDP_VINCULOS`.`situacao_vinculo` AS `situacao_vinculo`,
  `SGDP_VINCULOS`.`data_inicio` AS `data_inicio`,
  `SGDP_VINCULOS`.`data_fim` AS `data_fim`,
  `SGDP_VINCULOS`.`atualizado_em` AS `atualizado_em`,
  `SGDP_VINCULOS`.`criado_em` AS `criado_em`
FROM
  `SGDP_VINCULOS`
WHERE
  `SGDP_VINCULOS`.`data_fim` IS NULL OR `SGDP_VINCULOS`.`data_fim` > CURRENT_DATE();
