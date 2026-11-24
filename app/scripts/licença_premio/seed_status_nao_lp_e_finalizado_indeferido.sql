-- Lookup extra em SGDP_SISTEMA_LP_PROCESSOS_STATUS.
-- id 0 — Não é LP: marca de processo que não entra no fluxo (linha invalidada).
-- id 12 — Finalizado Indeferido: só lookup. Encaminhar indeferido continua no id 11.
-- Idempotente por id. IDENTITY_INSERT porque o id 0 não sai do identity sozinho.
-- Rodar no SQL Server antes do popular e do botão Não é LP.

SET IDENTITY_INSERT dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS ON;

IF NOT EXISTS (
    SELECT 1
    FROM dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS
    WHERE id = 0
)
    INSERT INTO dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS (id, status, criado_em, atualizado_em)
    VALUES (0, N'Não é LP', GETDATE(), GETDATE());

IF NOT EXISTS (
    SELECT 1
    FROM dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS
    WHERE id = 12
)
    INSERT INTO dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS (id, status, criado_em, atualizado_em)
    VALUES (12, N'Finalizado Indeferido', GETDATE(), GETDATE());

SET IDENTITY_INSERT dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS OFF;

SELECT id, status
FROM dbo.SGDP_SISTEMA_LP_PROCESSOS_STATUS
WHERE id IN (0, 12)
ORDER BY id;
