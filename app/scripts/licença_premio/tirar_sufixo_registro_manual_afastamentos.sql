-- Tira o sufixo registro_manual de SGDP_SISTEMA_LP_AFASTAMENTOS.
-- Não altera tabela nem sujeito_confirmacao. Rodar nesta ordem.
-- O primeiro UPDATE não mexe em origem já preenchida (inclusao_lp inclusive).

UPDATE SGDP_SISTEMA_LP_AFASTAMENTOS
SET origem = N'gevan'
WHERE (origem IS NULL OR LTRIM(RTRIM(origem)) = N'')
  AND RTRIM(tipo_de_ocorrencia) LIKE N'%registro_manual';

UPDATE SGDP_SISTEMA_LP_AFASTAMENTOS
SET tipo_de_ocorrencia = RTRIM(LEFT(
    RTRIM(tipo_de_ocorrencia),
    LEN(RTRIM(tipo_de_ocorrencia)) - LEN(N'registro_manual')
))
WHERE RTRIM(tipo_de_ocorrencia) LIKE N'%registro_manual';
