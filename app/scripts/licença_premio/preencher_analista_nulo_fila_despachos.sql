-- Grava analista_id nas linhas vigentes da fila de despachos concessórios
-- que ainda estão com analista nulo.
--
-- A pessoa sai da atribuição do snapshot mais recente da SUPLIC
-- (SGDP_PROCESSOS_SEI, unidade SEDUC/SUPLIC-12479). A ordem é a da tela:
-- id do SEI, sigla, nome. Empate na chave não grava.
--
-- Fora desta fila: status 11 (Finalizado) e 12 (Finalizado Indeferido),
-- linha invalidada e analista_id já preenchido.
-- Atribuição vazia ou pessoa sem um único usuário no portal fica de fora.
--
-- Rodar o arquivo inteiro. aplicar = 0 só lista. aplicar = 1 grava.
-- O valor fica no INSERT de #params.

SET NOCOUNT ON

IF OBJECT_ID('tempdb..#params') IS NOT NULL
    DROP TABLE #params

CREATE TABLE #params (
    aplicar bit NOT NULL
)

INSERT INTO #params (aplicar)
VALUES (0)

IF OBJECT_ID('tempdb..#sei') IS NOT NULL
    DROP TABLE #sei

SELECT
    sei.processo,
    NULLIF(
        REPLACE(LTRIM(RTRIM(sei.atribuicao)), CHAR(160), ''),
        ''
    ) AS atribuicao
INTO #sei
FROM dbo.SGDP_PROCESSOS_SEI AS sei
INNER JOIN (
    SELECT
        processo,
        MAX(id) AS max_id
    FROM dbo.SGDP_PROCESSOS_SEI
    WHERE unidade = N'SEDUC/SUPLIC-12479'
    GROUP BY processo
) AS ultima
    ON ultima.max_id = sei.id

IF OBJECT_ID('tempdb..#por_id') IS NOT NULL
    DROP TABLE #por_id

SELECT
    CONVERT(varchar(20), us.usuario_sei_id) AS chave,
    MIN(u.id) AS usuario_id
INTO #por_id
FROM dbo.SGDP_USUARIOS_SEI AS us
INNER JOIN dbo.SGDP_SISTEMA_ACESSOS_USUARIOS AS u
    ON u.servidor_id = us.servidor_id
WHERE us.usuario_sei_id IS NOT NULL
GROUP BY us.usuario_sei_id
HAVING COUNT(DISTINCT u.id) = 1

IF OBJECT_ID('tempdb..#por_sigla') IS NOT NULL
    DROP TABLE #por_sigla

SELECT
    LOWER(LTRIM(RTRIM(us.sigla))) AS chave,
    MIN(u.id) AS usuario_id
INTO #por_sigla
FROM dbo.SGDP_USUARIOS_SEI AS us
INNER JOIN dbo.SGDP_SISTEMA_ACESSOS_USUARIOS AS u
    ON u.servidor_id = us.servidor_id
WHERE NULLIF(LTRIM(RTRIM(us.sigla)), '') IS NOT NULL
GROUP BY LOWER(LTRIM(RTRIM(us.sigla)))
HAVING COUNT(DISTINCT u.id) = 1

IF OBJECT_ID('tempdb..#por_nome') IS NOT NULL
    DROP TABLE #por_nome

SELECT
    LOWER(LTRIM(RTRIM(s.nome))) AS chave,
    MIN(u.id) AS usuario_id
INTO #por_nome
FROM dbo.SGDP_SERVIDORES AS s
INNER JOIN dbo.SGDP_SISTEMA_ACESSOS_USUARIOS AS u
    ON u.servidor_id = s.id
WHERE NULLIF(LTRIM(RTRIM(s.nome)), '') IS NOT NULL
GROUP BY LOWER(LTRIM(RTRIM(s.nome)))
HAVING COUNT(DISTINCT u.id) = 1

IF OBJECT_ID('tempdb..#fila') IS NOT NULL
    DROP TABLE #fila

SELECT
    p.id AS processo_lp_id,
    p.processo,
    p.status_id,
    st.status,
    sei.atribuicao
INTO #fila
FROM dbo.SGDP_SISTEMA_LP_PROCESSOS AS p
LEFT JOIN dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS AS st
    ON st.id = p.status_id
LEFT JOIN #sei AS sei
    ON sei.processo = p.processo
WHERE p.invalidado = 0
  AND p.analista_id IS NULL
  AND (p.status_id IS NULL OR p.status_id NOT IN (11, 12))

IF OBJECT_ID('tempdb..#revisao') IS NOT NULL
    DROP TABLE #revisao

SELECT
    f.processo_lp_id,
    f.processo,
    f.status_id,
    f.status,
    f.atribuicao,
    COALESCE(por_id.usuario_id, por_sigla.usuario_id, por_nome.usuario_id) AS analista_novo,
    CASE
        WHEN f.atribuicao NOT LIKE '%[^0-9]%' AND por_id.usuario_id IS NOT NULL THEN N'id_sei'
        WHEN por_sigla.usuario_id IS NOT NULL THEN N'sigla'
        WHEN por_nome.usuario_id IS NOT NULL THEN N'nome'
        ELSE NULL
    END AS via
INTO #revisao
FROM #fila AS f
LEFT JOIN #por_id AS por_id
    ON f.atribuicao NOT LIKE '%[^0-9]%'
   AND por_id.chave = f.atribuicao
LEFT JOIN #por_sigla AS por_sigla
    ON por_sigla.chave = LOWER(f.atribuicao)
LEFT JOIN #por_nome AS por_nome
    ON por_nome.chave = LOWER(f.atribuicao)
WHERE COALESCE(por_id.usuario_id, por_sigla.usuario_id, por_nome.usuario_id) IS NOT NULL

SELECT
    r.analista_novo,
    u_serv.nome AS analista,
    r.atribuicao,
    r.via,
    COUNT(*) AS linhas
FROM #revisao AS r
INNER JOIN dbo.SGDP_SISTEMA_ACESSOS_USUARIOS AS u
    ON u.id = r.analista_novo
INNER JOIN dbo.SGDP_SERVIDORES AS u_serv
    ON u_serv.id = u.servidor_id
GROUP BY r.analista_novo, u_serv.nome, r.atribuicao, r.via
ORDER BY u_serv.nome

SELECT
    processo_lp_id,
    processo,
    status_id,
    status,
    atribuicao,
    analista_novo,
    via
FROM #revisao
ORDER BY atribuicao, processo, processo_lp_id

SELECT
    processo_lp_id,
    processo,
    status_id,
    status,
    CASE
        WHEN atribuicao IS NULL THEN N'sem atribuicao no snapshot'
        ELSE N'atribuicao sem usuario unico'
    END AS motivo,
    atribuicao
FROM #fila AS f
WHERE NOT EXISTS (
    SELECT 1
    FROM #revisao AS r
    WHERE r.processo_lp_id = f.processo_lp_id
)
ORDER BY motivo, processo, processo_lp_id

IF EXISTS (SELECT 1 FROM #params WHERE aplicar = 1)
    BEGIN TRAN

UPDATE p
SET
    p.analista_id = r.analista_novo,
    p.atualizado_em = GETDATE()
FROM dbo.SGDP_SISTEMA_LP_PROCESSOS AS p
INNER JOIN #revisao AS r
    ON r.processo_lp_id = p.id
CROSS JOIN #params AS params
WHERE params.aplicar = 1
  AND p.invalidado = 0
  AND p.analista_id IS NULL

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
    r.processo_lp_id,
    NULL,
    N'preencher_analista_snapshot',
    r.status_id,
    r.status_id,
    N'{"analista_id":null}',
    CONCAT(
        N'{"analista_id":',
        CONVERT(varchar(20), r.analista_novo),
        N',"via":"',
        r.via,
        N'"}'
    ),
    GETDATE()
FROM #revisao AS r
INNER JOIN dbo.SGDP_SISTEMA_LP_PROCESSOS AS p
    ON p.id = r.processo_lp_id
CROSS JOIN #params AS params
WHERE params.aplicar = 1
  AND p.invalidado = 0
  AND p.analista_id = r.analista_novo

IF EXISTS (SELECT 1 FROM #params WHERE aplicar = 1)
    COMMIT TRAN

SELECT
    CASE WHEN aplicar = 1 THEN N'gravado' ELSE N'so conferencia' END AS resultado,
    (SELECT COUNT(*) FROM #revisao) AS linhas_com_pessoa
FROM #params
