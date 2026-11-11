-- Marca SGDP_SISTEMA_LP_PROCESSOS.data_inicial_gozo no gozo de 2027.
-- Administrativo: 04/01/2027. Professor: 18/01/2027.
--
-- Classificação, igual ao cálculo de LP:
--   ranking mais recente do vínculo (SGDP_SISTEMA_LP_RANKING, registro_id e id
--   decrescentes). tipo_cargo Prof = professor; Admin = administrativo.
--   Sem ranking, usa o cargo do vínculo: nome com "Professor" = professor;
--   outro cargo preenchido = administrativo.
--   Ranking Admin com cargo contendo "Professor" conta como professor.
--
-- Não altera:
--   linha invalidada
--   status 0 (Não é LP), 7 (Indeferido) e 12 (Finalizado Indeferido)
--   gozo já gravado fora de 2027
--   linha sem ranking e sem cargo
--   linha que já está na data alvo
--
-- Grava histórico em SGDP_SISTEMA_LP_PROCESSOS_HISTORICO
-- (acao = preencher_consulta). Não mexe em documento do SEI.
--
-- Rodar o arquivo inteiro. aplicar = 0 só lista. aplicar = 1 grava.
-- O valor fica no INSERT de #params.

SET NOCOUNT ON

IF OBJECT_ID('tempdb..#params') IS NOT NULL
    DROP TABLE #params

CREATE TABLE #params (
    aplicar bit NOT NULL,
    gozo_administrativo date NOT NULL,
    gozo_professor date NOT NULL
)

INSERT INTO #params (aplicar, gozo_administrativo, gozo_professor)
VALUES (0, DATEFROMPARTS(2027, 1, 4), DATEFROMPARTS(2027, 1, 18))

IF OBJECT_ID('tempdb..#revisao') IS NOT NULL
    DROP TABLE #revisao

CREATE TABLE #revisao (
    processo_lp_id int NOT NULL PRIMARY KEY,
    processo nvarchar(300) NOT NULL,
    status_id int NOT NULL,
    tipo_cargo nvarchar(20) NULL,
    cargo nvarchar(255) NULL,
    grupo nvarchar(20) NULL,
    data_anterior date NULL,
    data_nova date NULL
)

INSERT INTO #revisao (
    processo_lp_id,
    processo,
    status_id,
    tipo_cargo,
    cargo,
    grupo,
    data_anterior,
    data_nova
)
SELECT
    calc.id,
    calc.processo,
    calc.status_id,
    calc.tipo_cargo,
    calc.cargo,
    calc.grupo,
    calc.data_inicial_gozo,
    CASE calc.grupo
        WHEN N'professor' THEN params.gozo_professor
        WHEN N'administrativo' THEN params.gozo_administrativo
        ELSE NULL
    END
FROM (
    SELECT
        p.id,
        p.processo,
        p.status_id,
        p.data_inicial_gozo,
        ranking.tipo_cargo,
        c.descricao AS cargo,
        CASE
            WHEN LOWER(LTRIM(RTRIM(ISNULL(ranking.tipo_cargo, N'')))) IN (N'prof', N'professor')
                THEN N'professor'
            WHEN c.descricao LIKE N'%Professor%'
                THEN N'professor'
            WHEN LOWER(LTRIM(RTRIM(ISNULL(ranking.tipo_cargo, N'')))) IN (N'admin', N'adm')
                THEN N'administrativo'
            WHEN c.descricao IS NOT NULL AND LTRIM(RTRIM(c.descricao)) <> N''
                THEN N'administrativo'
            ELSE NULL
        END AS grupo
    FROM dbo.SGDP_SISTEMA_LP_PROCESSOS AS p
    LEFT JOIN (
        SELECT
            ranked.vinculo_id,
            ranked.tipo_cargo
        FROM (
            SELECT
                r.vinculo_id,
                r.tipo_cargo,
                ROW_NUMBER() OVER (
                    PARTITION BY r.vinculo_id
                    ORDER BY r.registro_id DESC, r.id DESC
                ) AS ordem
            FROM dbo.SGDP_SISTEMA_LP_RANKING AS r
        ) AS ranked
        WHERE ranked.ordem = 1
    ) AS ranking
        ON ranking.vinculo_id = p.vinculo_id
    LEFT JOIN dbo.SGDP_VINCULOS AS v
        ON v.id = p.vinculo_id
    LEFT JOIN dbo.SGDP_CARGOS AS c
        ON c.id = v.cargo_id
    WHERE p.invalidado = 0
      AND p.status_id NOT IN (0, 7, 12)
      AND (
            p.data_inicial_gozo IS NULL
            OR (
                p.data_inicial_gozo >= DATEFROMPARTS(2027, 1, 1)
                AND p.data_inicial_gozo < DATEFROMPARTS(2028, 1, 1)
            )
      )
) AS calc
CROSS JOIN #params AS params

SELECT
    grupo,
    COUNT(*) AS processos
FROM #revisao
WHERE grupo IS NOT NULL
  AND data_nova IS NOT NULL
  AND (data_anterior IS NULL OR data_anterior <> data_nova)
GROUP BY grupo
ORDER BY grupo

SELECT
    processo,
    status_id,
    grupo,
    tipo_cargo,
    cargo,
    CONVERT(varchar(10), data_anterior, 103) AS data_anterior,
    CONVERT(varchar(10), data_nova, 103) AS data_nova
FROM #revisao
WHERE grupo IS NOT NULL
  AND data_nova IS NOT NULL
  AND (data_anterior IS NULL OR data_anterior <> data_nova)
ORDER BY grupo, processo

SELECT
    processo,
    status_id,
    tipo_cargo,
    cargo,
    CONVERT(varchar(10), data_anterior, 103) AS data_anterior
FROM #revisao
WHERE grupo IS NULL
ORDER BY processo

IF EXISTS (SELECT 1 FROM #params WHERE aplicar = 1)
    BEGIN TRAN

UPDATE p
SET
    p.data_inicial_gozo = a.data_nova,
    p.atualizado_em = GETDATE()
FROM dbo.SGDP_SISTEMA_LP_PROCESSOS AS p
INNER JOIN #revisao AS a
    ON a.processo_lp_id = p.id
CROSS JOIN #params AS params
WHERE params.aplicar = 1
  AND a.grupo IS NOT NULL
  AND a.data_nova IS NOT NULL
  AND (a.data_anterior IS NULL OR a.data_anterior <> a.data_nova)

INSERT INTO dbo.SGDP_SISTEMA_LP_PROCESSOS_HISTORICO (
    processo_lp_id,
    usuario_id,
    acao,
    status_id_anterior,
    status_id_novo,
    dado_anterior,
    dado_novo,
    criado_em
)
SELECT
    a.processo_lp_id,
    NULL,
    N'preencher_consulta',
    NULL,
    NULL,
    CONCAT(
        N'{"data_inicial_gozo":',
        CASE
            WHEN a.data_anterior IS NULL THEN N'null'
            ELSE CONCAT(N'"', CONVERT(char(10), a.data_anterior, 23), N'"')
        END,
        N'}'
    ),
    CONCAT(
        N'{"data_inicial_gozo":"',
        CONVERT(char(10), a.data_nova, 23),
        N'"}'
    ),
    GETDATE()
FROM #revisao AS a
CROSS JOIN #params AS params
WHERE params.aplicar = 1
  AND a.grupo IS NOT NULL
  AND a.data_nova IS NOT NULL
  AND (a.data_anterior IS NULL OR a.data_anterior <> a.data_nova)

IF EXISTS (SELECT 1 FROM #params WHERE aplicar = 1)
    COMMIT TRAN

SELECT
    CASE WHEN aplicar = 1 THEN N'gravado' ELSE N'so conferencia' END AS resultado
FROM #params
