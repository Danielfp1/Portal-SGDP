from ....forms.configs import SECRETARIA, SECRETARIA_DA_EDUCACAO

_ARTIGO_SECRETARIA = "A" if SECRETARIA else "O"
_TITULO_SECRETARIA = "SECRETÁRIA DE ESTADO DA EDUCAÇÃO" if SECRETARIA else "SECRETÁRIO DE ESTADO DA EDUCAÇÃO"
_CARGO_SECRETARIA = "Secretária de Estado de Educação" if SECRETARIA else "Secretário de Estado de Educação"

_ESTILO_PORTARIA = """<style>
    p {
        margin-bottom: 0;
        margin-top: 0;
    }
    body {
        font-family: Calibri, Arial, sans-serif;
        font-size: 12pt;
    }
    table.tabela-anexo {
        width: 100%;
        border-collapse: collapse;
        margin-left: auto;
        margin-right: auto;
        font-family: Calibri, Arial, sans-serif;
        table-layout: fixed;
    }
    table.tabela-anexo th {
        font-size: 8.5pt;
        font-weight: bold;
        padding: 4px 2px;
        border: 1px solid black;
        text-align: center;
        vertical-align: middle;
        line-height: 1.15;
    }
    table.tabela-anexo td {
        font-size: 8.5pt;
        padding: 3px 2px;
        border: 1px solid black;
        vertical-align: middle;
        word-wrap: break-word;
    }
    @media print {
        thead { display: table-header-group; }
        tr { page-break-inside: avoid; }
        table { page-break-inside: auto; }
    }
</style>"""

_THEAD_PORTARIA = """<thead>
    <tr style="background-color: #ffffff; color: black;">
        <th colspan="9" style="font-size: 9.5pt; text-align: center; font-weight: bold; padding: 5px; border: 1px solid black;">
            CARGO: AGENTE ADMINISTRATIVO EDUCACIONAL TÉCNICO - 22.493
        </th>
    </tr>
    <tr style="background-color: #d4d4d4; color: black;">
        <th width="7%"  style="width: 7%;">Nº de<br>ORDEM</th>
        <th width="27%" style="width: 27%;">SERVIDOR</th>
        <th width="11%" style="width: 11%;">CPF</th>
        <th width="7%"  style="width: 7%;">VÍNCULO</th>
        <th width="14%" style="width: 14%;">PROCESSO SEI</th>
        <th width="7%"  style="width: 7%;">NÍVEL<br>ATUAL</th>
        <th width="7%"  style="width: 7%;">NÍVEL<br>PREVISTO</th>
        <th width="10%" style="width: 10%;">PONTUAÇÃO<br>TOTAL</th>
        <th width="10%" style="width: 10%;">PONTUAÇÃO<br>EXCEDENTE</th>
    </tr>
</thead>"""

PORTARIA_INICIO = f"""<body contenteditable="true" class="cke_editable cke_editable_themed cke_contents_ltr" spellcheck="true" style="height: auto; min-height: auto; width: auto; transform-origin: left top; transform: scale(1); cursor: auto;">
    {_ESTILO_PORTARIA}
    <p class="Texto_Citação" style="text-align: right;">Dispõe sobre a concessão de evolução funcional por nível aos servidores que especifica, no âmbito do programa Promove.</p>
    <p><br>&nbsp;</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15" style="font-family: Calibri; font-size: 12pt;">{_ARTIGO_SECRETARIA} <strong>{_TITULO_SECRETARIA}</strong>, no uso de suas atribuições legais e nos termos do art. 53 do Decreto nº 10.802, de 22 de outubro de 2025, resolve:</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15" style="font-family: Calibri; font-size: 12pt;">Art. 1º Conceder evolução funcional por nível aos servidores relacionados no Anexo Único desta Portaria, mediante verificação, pela Comissão Setorial de Evolução Funcional desta pasta, do cumprimento dos requisitos estabelecidos no Decreto nº 10.802, de 22 de outubro de 2025, conforme Consolidação Mensal @mes_ano_consolidacao@, em @dt_consolidacao@.</p>
    <p class="Texto_Justificado_Recuo_Primeira_Linha_Esp15" style="font-family: Calibri; font-size: 12pt;">Art. 2º Esta Portaria entra em vigor na data de sua publicação e produz efeitos funcionais e financeiros a partir do primeiro dia do mês subsequente.</p>
    <p>&nbsp;</p>
    <p>&nbsp;</p>
    <p>&nbsp;</p>
    <p class="Tabela_Texto_Centralizado" style="text-align: center;">{SECRETARIA_DA_EDUCACAO}</p>
    <p class="Tabela_Texto_Centralizado" style="text-align: center;">{_CARGO_SECRETARIA}</p>
    <p style="text-align: center;">&nbsp;</p>
    <p style="text-align: center;">&nbsp;</p>
    <p class="Tabela_Texto_Centralizado" style="text-align: center;"><strong>ANEXO ÚNICO</strong></p>
    <br>
    <table class="tabela-anexo" border="1" width="100%" style="border: 1px solid black; width: 100%; table-layout: fixed; border-collapse: collapse;">
        {_THEAD_PORTARIA}
        <tbody>"""

PORTARIA_LINHA_TABELA = """
            <tr>
                <td width="7%"  style="width: 7%;  text-align: center; border: 1px solid black;">@nro_ordem@</td>
                <td width="27%" style="width: 27%; text-align: left;   border: 1px solid black; padding-left: 4px;">@nome_servidor@</td>
                <td width="11%" style="width: 11%; text-align: center; border: 1px solid black;">@cpf_servidor@</td>
                <td width="7%"  style="width: 7%;  text-align: center; border: 1px solid black;">@vinculo_servidor@</td>
                <td width="14%" style="width: 14%; text-align: center; border: 1px solid black;">@nro_processo@</td>
                <td width="7%"  style="width: 7%;  text-align: center; border: 1px solid black;">@nivel_atual@</td>
                <td width="7%"  style="width: 7%;  text-align: center; border: 1px solid black;">@nivel_previsto@</td>
                <td width="10%" style="width: 10%; text-align: center; border: 1px solid black;">@pontuacao_total@</td>
                <td width="10%" style="width: 10%; text-align: center; border: 1px solid black;">@pontuacao_excedente@</td>
            </tr>"""

PORTARIA_FIM = """
        </tbody>
    </table>
    <br>
</body>"""