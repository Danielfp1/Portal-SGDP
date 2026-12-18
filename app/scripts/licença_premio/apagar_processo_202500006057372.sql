-- Apaga do banco as linhas do processo 202500006057372.
-- O número está gravado só com os dígitos. A comparação é por igualdade.
-- Não chama o SEI. Teste e produção usam o mesmo banco: o COMMIT vale na hora.
-- O número fica em #processo_alvo. Confira os SELECT.
-- Se a lista estiver certa, troque o ROLLBACK final por COMMIT.

DROP TABLE IF EXISTS #processo_alvo;

CREATE TABLE #processo_alvo (numero nvarchar(32) NOT NULL);

INSERT INTO #processo_alvo (numero) VALUES (N'202500006057372');

SELECT N'SGDP_SISTEMA_LP_PROCESSOS' AS tabela, id, processo, status_id, invalidado, analista_id
FROM SGDP_SISTEMA_LP_PROCESSOS
WHERE processo = (SELECT numero FROM #processo_alvo);

SELECT N'SGDP_SISTEMA_LP_PROCESSOS_HISTORICO' AS tabela, h.id, h.processo_lp_id, h.acao, h.criado_em
FROM SGDP_SISTEMA_LP_PROCESSOS_HISTORICO AS h
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS p
    ON p.id = h.processo_lp_id
WHERE p.processo = (SELECT numero FROM #processo_alvo);

SELECT N'SGDP_SISTEMA_CADASTRO_PROCESSOS_REGISTRO_INTERESSADOS' AS tabela, id, processo, vinculo_id
FROM SGDP_SISTEMA_CADASTRO_PROCESSOS_REGISTRO_INTERESSADOS
WHERE processo = (SELECT numero FROM #processo_alvo);

BEGIN TRANSACTION;

DELETE h
FROM SGDP_SISTEMA_LP_PROCESSOS_HISTORICO AS h
INNER JOIN SGDP_SISTEMA_LP_PROCESSOS AS p
    ON p.id = h.processo_lp_id
WHERE p.processo = (SELECT numero FROM #processo_alvo);

DELETE FROM SGDP_SISTEMA_LP_PROCESSOS
WHERE processo = (SELECT numero FROM #processo_alvo);

DELETE FROM SGDP_SISTEMA_CADASTRO_PROCESSOS_REGISTRO_INTERESSADOS
WHERE processo = (SELECT numero FROM #processo_alvo);

ROLLBACK;
-- COMMIT;
