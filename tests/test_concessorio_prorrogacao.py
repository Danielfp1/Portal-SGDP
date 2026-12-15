"""Contas e teor do concessório de prorrogação."""

import unittest
from pathlib import Path

from app.services.sistema_de_licenca_premio.despacho_suplic import (
    CHAVES_REVISAO_PRORROGACAO,
    _consultar_geracao_documento,
    _dia_de_data_hora_geracao,
    _flexao_pessoa,
    _frase_destino_prorrogacao,
    _geracao_citacoes_prorrogacao,
    _preencher_concessorio_prorrogacao,
    _separar_secoes_template,
    _substituir_placeholders_concessorio,
)
from app.services.sistema_de_licenca_premio.teor_despacho_suplic import (
    contas_texto_perda_objeto,
    fecho_conta_perda_objeto,
    frase_periodos_usufruidos_perda,
    html_lista_discriminacao_perda,
    contas_texto_prorrogacao,
    repartir_lastro_prorrogacao,
    texto_discriminacao_quinquenios,
    texto_interregno_gozo,
)

TEMPLATE = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "licenca-premio"
    / "templates"
    / "despacho_suplic_concessorio_prorrogacao.html"
)

QUINQUENIOS = [
    {
        "ordem": 1,
        "usufruida": True,
        "status_q": "ADQUIRIDO",
        "meses_usufruidos": 3,
        "inicio": "2003-05-20",
        "fim": "2008-05-19",
    },
    {
        "ordem": 2,
        "usufruida": False,
        "status_q": "ADQUIRIDO",
        "meses_usufruidos": 2,
        "inicio": "2008-05-20",
        "fim": "2013-05-19",
    },
    {
        "ordem": 3,
        "usufruida": False,
        "status_q": "ADQUIRIDO",
        "meses_usufruidos": 0,
        "inicio": "2013-05-20",
        "fim": "2018-05-19",
    },
    {
        "ordem": 4,
        "usufruida": False,
        "status_q": "INTERROMPIDO",
        "meses_usufruidos": 0,
        "inicio": "2018-05-20",
        "fim": "2023-05-19",
    },
]


class ContasProrrogacaoTest(unittest.TestCase):
    def test_interregno_vai_do_primeiro_ao_ultimo_dia(self):
        texto = texto_interregno_gozo("05/01/2027", 4, QUINQUENIOS)
        self.assertEqual(texto, "05/01/2027 a 06/05/2027")

    def test_quatro_meses_fecham_o_parcial_e_o_seguinte(self):
        frases = contas_texto_prorrogacao(QUINQUENIOS, 7, "05/01/2027", 4)
        self.assertEqual(frases["qtd_quinquenios"], "3 (três) quinquênios")
        self.assertEqual(frases["ordinal_gozo_curso"], "ao 1º período aquisitivo")
        self.assertIn("o 2º (de 20/05/2008 a 19/05/2013)", frases["trecho_remanescentes_agora"])
        self.assertNotIn("4º", frases["trecho_remanescentes_agora"])
        self.assertIn("lastreados no 2º período aquisitivo, implementado em 19/05/2013", frases["trecho_lastro"])
        self.assertIn("no 3º período aquisitivo, implementado em 19/05/2018", frases["trecho_lastro"])
        self.assertEqual(
            frases["trecho_saldo_apos"],
            "não remanescendo período adquirido e não concedido",
        )
        self.assertEqual(frases["trecho_meses_estoque"], "correspondentes a 7 (sete) meses")
        self.assertEqual(frases["interregno_prorrogacao"], "05/01/2027 a 06/05/2027")

    def test_um_mes_deixa_o_quinquenio_seguinte(self):
        from app.services.sistema_de_licenca_premio.teor_despacho_suplic import (
            listar_pendentes_prorrogacao,
        )

        pendentes = listar_pendentes_prorrogacao(QUINQUENIOS)
        lastro, remanescentes = repartir_lastro_prorrogacao(pendentes, 1)
        self.assertEqual([item["ordem"] for item in lastro], [2])
        self.assertEqual([item["ordem"] for item in remanescentes], [3])

    def test_sem_usufruido_o_ordinal_fica_vazio(self):
        quinquenios = [
            {
                "ordem": 2,
                "usufruida": False,
                "status_q": "ADQUIRIDO",
                "meses_usufruidos": 0,
                "inicio": "2008-05-20",
                "fim": "2013-05-19",
            },
        ]
        frases = contas_texto_prorrogacao(quinquenios, 0, "05/01/2027", 3)
        self.assertEqual(frases["ordinal_gozo_curso"], "")
        self.assertEqual(frases["ja_usufruidos"], "0 (zero) já usufruídos")
        self.assertEqual(frases["trecho_meses_estoque"], "correspondentes a 0 (zero) meses")

    def test_sem_data_o_interregno_fica_vazio(self):
        frases = contas_texto_prorrogacao(QUINQUENIOS, 4, "", 4)
        self.assertEqual(frases["interregno_prorrogacao"], "")
        self.assertIn("lastreados", frases["trecho_lastro"])


class TeorProrrogacaoTest(unittest.TestCase):
    def test_casca_sem_style_de_fonte(self):
        html = TEMPLATE.read_text(encoding="utf-8")
        self.assertNotIn("font-family", html)
        self.assertNotIn("ACATO", html)
        self.assertNotIn("CONCEDO", html)
        self.assertNotIn("Ciente:", html)
        self.assertLess(html.index("DECISÃO"), html.index("ENCAMINHAMENTO"))
        self.assertIn("<b>DEFIRO</b>", html)
        self.assertIn('class="Item_Nivel1">RELATÓRIO</p>', html)

    def test_professor_e_concordancia_na_cor_do_texto(self):
        corpo = self._corpo(
            sexo="F",
            tipo_cargo="Prof",
            cargo="Professor P3",
            cre="CRE-ANÁPOLIS",
            lotacao="ESCOLA MUNICIPAL",
            evento="999",
        )
        self.assertIn("pela servidora", corpo)
        self.assertNotIn('lp-revisao-sistema">pela servidora', corpo)
        self.assertIn("lotada", corpo)
        self.assertIn("<b><span class=\"lp-revisao-sistema\">MARIA</span></b>", corpo)
        self.assertIn("<b><span class=\"lp-revisao-sistema\">ESCOLA MUNICIPAL</span></b>", corpo)
        self.assertIn("art. 109 da Lei estadual nº 13.909/2001", corpo)
        self.assertIn("art. 3º das Disposições Transitórias da Lei estadual nº 20.757/2020", corpo)
        self.assertIn("remuneração média apurada na forma do art. 4º", corpo)
        self.assertIn("Coordenação Regional de Educação de ANÁPOLIS", corpo)
        self.assertIn("05/01/2027 a 06/05/2027", corpo)
        self.assertIn('href="http://sei/999"', corpo)
        self.assertIn(">999</a>", corpo)
        self.assertNotIn("@qtd_quinquenios@", corpo)
        self.assertIn("[data do requerimento]", corpo)
        self.assertIn("[início e fim do gozo em curso]", corpo)
        self.assertIn("[início do gozo em curso]", corpo)
        self.assertNotIn("nomead", corpo)
        self.assertIn("Bloco — Despacho da Gerência", corpo)
        self.assertIn("Bloco — Certidão da Corregedoria", corpo)
        self.assertIn("Bloco — manifestações da unidade escolar", corpo)

    def test_administrativo_e_centralizada(self):
        corpo = self._corpo(
            sexo="",
            tipo_cargo="Admin",
            cargo="Analista",
            cre="CENTRALIZADA",
            lotacao="SUPERINTENDÊNCIA",
            evento="",
        )
        self.assertIn("lotado(a)", corpo)
        self.assertNotIn('lp-revisao-sistema">lotado(a)', corpo)
        self.assertIn("art. 243 da Lei estadual nº 10.460/1988", corpo)
        self.assertIn("art. 290 da Lei estadual nº 20.756/2020", corpo)
        self.assertIn("a remuneração do cargo efetivo", corpo)
        self.assertIn(
            '<span class="lp-revisao-sistema">unidade de lotação <b>SUPERINTENDÊNCIA</b></span>',
            _frase_destino_prorrogacao("CENTRALIZADA", "SUPERINTENDÊNCIA"),
        )
        self.assertIn("unidade de lotação <b>SUPERINTENDÊNCIA</b>", corpo)
        self.assertIn("[número do evento]", corpo)

    def test_preenche_gozo_datas_nomeacao_corset_e_gemos(self):
        corpo = self._corpo(
            sexo="F",
            tipo_cargo="Prof",
            cargo="Professor P3",
            cre="CRE-ANÁPOLIS",
            lotacao="ESCOLA MUNICIPAL",
            evento="999",
            quinquenios=[
                {
                    "ordem": 1,
                    "usufruida": True,
                    "status_q": "ADQUIRIDO",
                    "meses_usufruidos": 3,
                    "inicio": "2003-05-20",
                    "fim": "2008-05-19",
                },
            ],
            tokens_extra={
                "gozo_em_curso_inicio": "2026-01-05",
                "gozo_em_curso_fim": "2026-04-04",
                "evento_certidao_corset": "16095",
                "evento_despacho_gemos": "22001",
                "gera_contrato": False,
            },
            dados_extra={"data_inicio_vinculo": "2001-03-01"},
            geracao={
                "data_requerimento": "02/12/2026",
                "data_ficha": "03/12/2026",
                "data_corset": "01/11/2026",
                "link_corset": "http://sei/corset",
                "data_gemos": "04/11/2026",
                "link_gemos": "http://sei/gemos",
            },
        )
        self.assertIn(
            '<span class="lp-revisao-sistema">05/01/2026 a 04/04/2026</span>',
            corpo,
        )
        self.assertIn(
            '<span class="lp-revisao-sistema">05/01/2026</span>',
            corpo,
        )
        self.assertIn('<span class="lp-revisao-sistema">02/12/2026</span>', corpo)
        self.assertIn('<span class="lp-revisao-sistema">03/12/2026</span>', corpo)
        self.assertIn(
            '<span class="lp-revisao-sistema">nomeada em 01/03/2001,</span>',
            corpo,
        )
        self.assertNotIn('lp-revisao-sistema">a interessada', corpo)
        self.assertIn("integralmente usufruído", corpo)
        self.assertIn('href="http://sei/corset"', corpo)
        self.assertIn(">16095</a>", corpo)
        self.assertIn("Certidão evento nº", corpo)
        self.assertIn("NADA CONSTAR", corpo)
        self.assertIn('href="http://sei/gemos"', corpo)
        self.assertIn("não acarretará a necessidade de contratação temporária", corpo)
        self.assertIn("[descrever a solução de absorção]", corpo)
        self.assertNotIn("Bloco — Despacho da Gerência", corpo)
        self.assertNotIn("Bloco — Certidão da Corregedoria", corpo)
        self.assertIn("Bloco — manifestações da unidade escolar", corpo)
        self.assertIn("[data da autuação]", corpo)
        self.assertIn("[número do despacho anterior]", corpo)
        self.assertIn("[síntese da unidade e da regional]", corpo)

    def test_sem_data_de_geracao_o_colchete_fica(self):
        corpo = self._corpo(
            sexo="M",
            tipo_cargo="Admin",
            cargo="Analista",
            cre="CRE-ANÁPOLIS",
            lotacao="ESCOLA",
            evento="1",
            tokens_extra={
                "evento_certidao_corset": "16095",
                "evento_despacho_gemos": "22001",
                "gera_contrato": False,
            },
            geracao={},
        )
        self.assertIn("[data do requerimento]", corpo)
        self.assertIn("[data da ficha]", corpo)
        self.assertIn("[data da certidão]", corpo)
        self.assertIn("[data do despacho]", corpo)
        self.assertIn(">16095</span>", corpo)
        self.assertNotIn("Bloco — Certidão da Corregedoria", corpo)
        self.assertNotIn("Bloco — Despacho da Gerência", corpo)

    def test_so_o_inicio_do_gozo_deixa_o_interregno_no_colchete(self):
        corpo = self._corpo(
            sexo="M",
            tipo_cargo="Admin",
            cargo="Analista",
            cre="CRE-ANÁPOLIS",
            lotacao="ESCOLA",
            evento="1",
            tokens_extra={"gozo_em_curso_inicio": "2026-08-03"},
        )
        self.assertIn('<span class="lp-revisao-sistema">03/08/2026</span>', corpo)
        self.assertIn("[início e fim do gozo em curso]", corpo)

    def test_gera_contrato_deixa_o_ramo_da_gemos_no_colchete(self):
        corpo = self._corpo(
            sexo="M",
            tipo_cargo="Admin",
            cargo="Analista",
            cre="CRE-ANÁPOLIS",
            lotacao="ESCOLA",
            evento="1",
            tokens_extra={
                "evento_despacho_gemos": "22001",
                "gera_contrato": True,
            },
            geracao={
                "data_gemos": "04/11/2026",
                "link_gemos": "http://sei/gemos",
            },
        )
        self.assertIn("[número, data e manifestação da GEMOS]", corpo)
        self.assertNotIn("não acarretará", corpo)
        self.assertNotIn("Bloco — Despacho da Gerência", corpo)
        self.assertIn("Bloco — Certidão da Corregedoria", corpo)

    def test_sem_evento_corset_e_gemos_o_colchete_e_o_bloco_ficam(self):
        corpo = self._corpo(
            sexo="",
            tipo_cargo="Admin",
            cargo="Analista",
            cre="CENTRALIZADA",
            lotacao="SUPERINTENDÊNCIA",
            evento="",
        )
        self.assertIn("[número e data da certidão da CORSET]", corpo)
        self.assertIn("[número, data e manifestação da GEMOS]", corpo)
        self.assertIn("Bloco — Despacho da Gerência", corpo)
        self.assertIn("Bloco — Certidão da Corregedoria", corpo)

    def test_dia_da_geracao_e_falha_da_consulta(self):
        self.assertEqual(_dia_de_data_hora_geracao("02/12/2026 15:04:01"), "02/12/2026")
        self.assertEqual(_dia_de_data_hora_geracao("2026-12-02T15:04:01"), "02/12/2026")
        self.assertEqual(_dia_de_data_hora_geracao(""), "")
        self.assertEqual(_dia_de_data_hora_geracao("ontem"), "")

        from unittest.mock import patch

        import requests

        with patch(
            "app.services.sistema_de_licenca_premio.despacho_suplic"
            ".validar_evento_documento_lp_service",
            side_effect=requests.RequestException("rede"),
        ):
            self.assertEqual(_consultar_geracao_documento("202500006057372", "1"), ("", ""))
            datas = _geracao_citacoes_prorrogacao(
                "202500006057372",
                requerimento="1",
                ficha="2",
                corset="3",
                gemos="4",
            )
        self.assertEqual(datas["data_requerimento"], "")
        self.assertEqual(datas["data_ficha"], "")
        self.assertEqual(datas["link_corset"], "")

        with patch(
            "app.services.sistema_de_licenca_premio.despacho_suplic"
            ".validar_evento_documento_lp_service",
            return_value={"valido": True, "link": "http://sei/1"},
        ):
            self.assertEqual(
                _consultar_geracao_documento("202500006057372", "9"),
                ("", "http://sei/1"),
            )

    def _corpo(
        self,
        *,
        sexo,
        tipo_cargo,
        cargo,
        cre,
        lotacao,
        evento,
        tokens_extra=None,
        dados_extra=None,
        geracao=None,
        quinquenios=None,
    ):
        valores = {
            "cpf": "123.456.789-00",
            "cargo": cargo,
            "vinculo": "42",
            "cre": "ANÁPOLIS",
            "lotacao": lotacao,
            "assunto": "Licença-prêmio",
            "nome_servidor": "MARIA",
            "inicio_gozo": "05/01/2027",
            "qtd_meses": "4",
            "evento_concessorio": evento,
            "link_acesso_concessorio": "http://sei/999" if evento else "",
        }
        tokens = {
            "quinquenios": QUINQUENIOS if quinquenios is None else quinquenios,
            "qtd_meses": 7,
            "tipo_cargo": tipo_cargo,
        }
        if tokens_extra:
            tokens.update(tokens_extra)
        dados = {
            "sexo": sexo,
            "cre": cre,
            "lotacao": lotacao,
            "cargo_atual": cargo,
        }
        if dados_extra:
            dados.update(dados_extra)
        _preencher_concessorio_prorrogacao(valores, tokens, dados, geracao)
        _, corpo = _separar_secoes_template(TEMPLATE.read_text(encoding="utf-8"))
        return _substituir_placeholders_concessorio(
            corpo,
            valores,
            chaves_revisao=CHAVES_REVISAO_PRORROGACAO,
        )


class DiscriminacaoProrrogacaoTest(unittest.TestCase):
    def test_frases_na_ordem_da_tabela(self):
        texto = texto_discriminacao_quinquenios([
            {
                "ordem": 2,
                "usufruida": False,
                "status_q": "SUSPENSO",
                "meses_usufruidos": 2,
                "inicio": "2008-05-20",
                "fim": "2013-05-19",
            },
            {
                "ordem": 1,
                "usufruida": True,
                "status_q": "SUSPENSO",
                "meses_usufruidos": 3,
                "inicio": "2003-05-20",
                "fim": "2008-05-19",
            },
        ])
        self.assertEqual(
            texto,
            "o 1º, de 20/05/2003 a 19/05/2008, integralmente usufruído; "
            "o 2º, de 20/05/2008 a 19/05/2013, com suspensão da contagem "
            "e 2 (dois) meses já usufruídos",
        )

    def test_interrompido_suspenso_e_adquirido(self):
        texto = texto_discriminacao_quinquenios([
            _q(1, "INTERROMPIDO", False, 0),
            _q(2, "SUSPENSO", False, 0),
            _q(3, "SUSPENSO", False, 1),
            _q(4, "ADQUIRIDO", False, 0),
            _q(5, "ADQUIRIDO", False, 1),
            _q(6, "ADQUIRIDO", False, 2),
        ])
        self.assertIn("o 1º, de 20/05/2003 a 19/05/2008, interrompido", texto)
        self.assertIn(
            "o 2º, de 20/05/2008 a 19/05/2013, com suspensão da contagem, "
            "adquirido e não usufruído",
            texto,
        )
        self.assertIn(
            "o 3º, de 20/05/2013 a 19/05/2018, com suspensão da contagem "
            "e 1 (um) mês já usufruído",
            texto,
        )
        self.assertIn(
            "o 4º, de 20/05/2018 a 19/05/2023, adquirido e não usufruído;",
            texto,
        )
        self.assertIn(
            "o 5º, de 20/05/2023 a 19/05/2028, adquirido e não usufruído, "
            "com 1 (um) mês já usufruído",
            texto,
        )
        self.assertIn(
            "o 6º, de 20/05/2028 a 19/05/2033, adquirido e não usufruído, "
            "com 2 (dois) meses já usufruídos",
            texto,
        )
        self.assertNotIn("recontagem", texto)
        self.assertLess(texto.index("o 1º"), texto.index("o 6º"))

    def test_sem_quinquenio_fica_vazio(self):
        self.assertEqual(texto_discriminacao_quinquenios([]), "")
        self.assertEqual(texto_discriminacao_quinquenios(None), "")


def _q(ordem, status, usufruida, meses):
    ano = 2003 + (ordem - 1) * 5
    return {
        "ordem": ordem,
        "usufruida": usufruida,
        "status_q": status,
        "meses_usufruidos": meses,
        "inicio": f"{ano:04d}-05-20",
        "fim": f"{ano + 5:04d}-05-19",
    }


class ContaPerdaObjetoAposentadoriaTest(unittest.TestCase):
    def test_interrompido_fica_fora_e_parcial_nao_e_integral(self):
        contas = contas_texto_perda_objeto([
            _q(1, "ADQUIRIDO", True, 3),
            _q(2, "SUSPENSO - ADQUIRIDO", False, 1),
            _q(3, "INTERROMPIDO", False, 0),
        ])
        self.assertEqual(contas["conta_implementados"], "2 (dois) quinquênios")
        self.assertEqual(
            contas["trecho_usufruidos"],
            ", dos quais 1 (um) integralmente usufruído",
        )
        self.assertEqual(
            contas["conta_remanescente"],
            "2 (dois) meses de afastamento remunerado",
        )
        texto = texto_discriminacao_quinquenios([
            _q(1, "ADQUIRIDO", True, 3),
            _q(3, "INTERROMPIDO", False, 0),
        ])
        self.assertIn("interrompido", texto)
        self.assertIn("integralmente usufruído", texto)

    def test_saldo_zero_escreve_nenhum(self):
        contas = contas_texto_perda_objeto([
            _q(1, "ADQUIRIDO", True, 3),
        ])
        self.assertEqual(contas["conta_remanescente"], "nenhum")
        self.assertEqual(
            contas["trecho_usufruidos"],
            ", dos quais 1 (um) integralmente usufruído",
        )

    def test_zero_integral_omite_a_oracao(self):
        contas = contas_texto_perda_objeto([
            _q(1, "ADQUIRIDO", False, 0),
            _q(2, "SUSPENSO - ADQUIRIDO", False, 2),
        ])
        self.assertEqual(contas["conta_implementados"], "2 (dois) quinquênios")
        self.assertEqual(contas["trecho_usufruidos"], "")
        self.assertEqual(
            contas["conta_remanescente"],
            "4 (quatro) meses de afastamento remunerado",
        )

    def test_periodos_contam_so_a_licenca_inteira(self):
        quinquenios = [
            _q(1, "ADQUIRIDO", True, 3),
            _q(2, "SUSPENSO - ADQUIRIDO", False, 1),
            _q(3, "INTERROMPIDO", False, 0),
        ]
        self.assertEqual(
            frase_periodos_usufruidos_perda(quinquenios),
            "1 (um) período, correspondente a 3 (três) meses de afastamento remunerado,",
        )
        self.assertEqual(
            frase_periodos_usufruidos_perda([]),
            "nenhum período, correspondente a nenhum mês de afastamento remunerado,",
        )
        dois = [_q(1, "ADQUIRIDO", True, 3), _q(2, "ADQUIRIDO", True, 3)]
        self.assertEqual(
            frase_periodos_usufruidos_perda(dois),
            "2 (dois) períodos, correspondentes a 6 (seis) meses de afastamento remunerado,",
        )

    def test_topico_diz_parcial_quando_nao_fechou(self):
        html = html_lista_discriminacao_perda([
            _q(1, "ADQUIRIDO", True, 3),
            _q(2, "SUSPENSO - ADQUIRIDO", False, 1),
            _q(3, "ADQUIRIDO", False, 0),
            _q(4, "INTERROMPIDO", False, 0),
        ])
        self.assertIn("- ", html)
        self.assertIn("lp-revisao-sistema", html)
        self.assertIn("o 1º, de 20/05/2003 a 19/05/2008, integralmente usufruído</span>;", html)
        self.assertIn("o 2º, de 20/05/2008 a 19/05/2013, parcialmente usufruído</span>;", html)
        self.assertIn("o 3º, de 20/05/2013 a 19/05/2018, não usufruído</span>; e", html)
        self.assertIn("o 4º, de 20/05/2018 a 19/05/2023, interrompido</span>.", html)
        self.assertNotIn("meses já usufruídos", html)
        self.assertEqual(html_lista_discriminacao_perda([]), "")

    def test_fecho_junta_os_quais_e_o_remanescente(self):
        self.assertEqual(
            fecho_conta_perda_objeto(
                ", dos quais 4 (quatro) integralmente usufruídos",
                "nenhum",
            ),
            "dos quais 4 (quatro) integralmente usufruídos, remanescendo nenhum.",
        )
        self.assertEqual(
            fecho_conta_perda_objeto("", "4 (quatro) meses de afastamento remunerado"),
            "Remanescendo 4 (quatro) meses de afastamento remunerado.",
        )

    def test_flexao_sem_sexo_usa_forma_com_a(self):
        flexao = _flexao_pessoa("")
        self.assertEqual(flexao["foi_aposentado"], "foi aposentado(a)")
        self.assertEqual(_flexao_pessoa("F")["foi_aposentado"], "foi aposentada")
        self.assertEqual(_flexao_pessoa("M")["foi_aposentado"], "foi aposentado")
