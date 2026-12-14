"""Teor de quem já usufruiu todas: prorrogação com gozo, concessão sem gozo."""

import unittest
from pathlib import Path

from app.services.sistema_de_licenca_premio.despacho_suplic import (
    CHAVES_REVISAO_PRORROGACAO,
    _preencher_usufruiu_todas,
    _separar_secoes_template,
    _substituir_placeholders_concessorio,
)
from datetime import date

from app.services.sistema_de_licenca_premio.teor_despacho_suplic import (
    frase_tempo_servico,
    frases_usufruiu_todas,
)

TEMPLATE = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "licenca-premio"
    / "templates"
    / "despacho_suplic_prorrogacao_sem_saldo.html"
)

QUINQUENIOS = [
    {
        "ordem": 1,
        "usufruida": True,
        "status_q": "SUSPENSO - ADQUIRIDO",
        "inicio": "1999-08-02",
        "fim": "2004-09-16",
        "meses_usufruidos": 3,
    },
    {
        "ordem": 2,
        "usufruida": True,
        "status_q": "SUSPENSO - ADQUIRIDO",
        "inicio": "2004-09-17",
        "fim": "2009-10-16",
        "meses_usufruidos": 3,
    },
    {
        "ordem": 3,
        "usufruida": False,
        "status_q": "INTERROMPIDO",
        "inicio": "2009-10-17",
        "fim": "2013-03-31",
        "meses_usufruidos": 0,
    },
    {
        "ordem": 4,
        "usufruida": False,
        "status_q": "INTERROMPIDO",
        "inicio": "2013-04-01",
        "fim": "2017-09-24",
        "meses_usufruidos": 0,
    },
]


class FrasesUsufruiuTodasTest(unittest.TestCase):
    def test_relato_com_suspensao_e_interrupcao(self):
        frases = frases_usufruiu_todas(QUINQUENIOS, 6)
        self.assertIn("o 1º quinquênio, apurado entre 02/08/1999 e 16/09/2004", frases["relato"])
        self.assertIn("o 2º quinquênio, apurado entre 17/09/2004 e 16/10/2009", frases["relato"])
        self.assertIn("ambos com deslocamento do termo final", frases["relato"])
        self.assertIn("iniciados em 17/10/2009 e em 01/04/2013", frases["relato"])
        self.assertIn("inexistindo quinquênio adquirido e pendente de fruição", frases["relato"])
        self.assertEqual(
            frases["conta_usufruidos"],
            "2 (dois) quinquênios implementados e integralmente usufruídos",
        )
        self.assertEqual(
            frases["conta_pendente"],
            "nenhum quinquênio adquirido pendente de gozo",
        )
        self.assertEqual(frases["ordinais"], "o 1º e o 2º quinquênios")
        self.assertEqual(frases["meses"], "6 (seis) meses")
        self.assertFalse(frases["um_interrompido"])
        self.assertEqual(frases["afastamentos"], "incompleto")
        self.assertEqual(frases["legitimidade"], "vermelho")
        self.assertEqual(frases["motivo"], "")
        self.assertEqual(frases["reinicio"], "data")
        self.assertEqual(frases["reinicio_data"], "25/09/2017")
        self.assertIn("dentro dos limites que autorizam apenas a suspensão", frases["descricao_afastamentos"])

    def test_um_quinquenio_e_zero_meses(self):
        frases = frases_usufruiu_todas(
            [{
                "ordem": 1,
                "usufruida": True,
                "status_q": "ADQUIRIDO",
                "inicio": "2001-03-01",
                "fim": "2006-02-28",
            }],
            0,
        )
        self.assertIn("foi implementado e integralmente usufruído o 1º quinquênio", frases["relato"])
        self.assertNotIn("ambos", frases["relato"])
        self.assertNotIn("suspensão da contagem", frases["relato"])
        self.assertEqual(
            frases["conta_usufruidos"],
            "1 (um) quinquênio implementado e integralmente usufruído",
        )
        self.assertEqual(frases["meses"], "0 (zero) meses")
        self.assertEqual(frases["ordinais"], "o 1º quinquênio")
        self.assertEqual(frases["afastamentos"], "nao")
        self.assertEqual(frases["legitimidade"], "nao")
        self.assertEqual(frases["reinicio"], "nao")

    def test_lista_incompleta_fica_vazia(self):
        frases = frases_usufruiu_todas([{"ordem": 1, "usufruida": True}], None)
        self.assertEqual(frases["relato"], "")
        self.assertEqual(frases["meses"], "")


class TeorUsufruiuTodasTest(unittest.TestCase):
    def test_casca_sem_estilo_inline(self):
        html = TEMPLATE.read_text(encoding="utf-8")
        self.assertNotIn("font-family", html)
        self.assertNotIn("style=", html)
        self.assertNotIn("<strong>", html)
        self.assertNotIn("\u2014", html)
        self.assertNotIn("\u2013", html)
        self.assertNotIn("Ciente:", html)
        self.assertNotIn("DEFIRO", html)
        self.assertIn("APARECIDA DE FÁTIMA GAVIOLI SOARES PEREIRA", html)
        self.assertNotIn("HELENA", html)
        self.assertIn("<b>DECIDO INDEFERIR</b>", html)
        self.assertIn("Goiânia, data da assinatura eletrônica.", html)
        self.assertLess(html.index("DECISÃO"), html.index("ENCAMINHAMENTO"))
        self.assertIn("<!-- Endereçamento-assunto -->", html)
        self.assertIn("<!-- Corpo do Texto -->", html)

    def test_concessao_sem_gozo(self):
        corpo = self._corpo(gozo="")
        self.assertIn("pretende a concessão de licença-prêmio", corpo)
        self.assertIn("deferir o requerimento, por ausência de objeto", corpo)
        self.assertIn("A concessão, tal como o fracionamento", corpo)
        self.assertIn("pedido de concessão de licença-prêmio", corpo)
        self.assertIn("apto a autorizar nova concessão.", corpo)
        self.assertNotIn("prorrogação", corpo)
        self.assertNotIn('lp-revisao-sistema">pela servidora', corpo)
        self.assertNotIn('lp-revisao-sistema">lotada', corpo)
        self.assertIn("<b><span class=\"lp-revisao-sistema\">ESCOLA</span></b>", corpo)
        self.assertIn(
            '<span class="lp-revisao-sistema">Coordenação Regional de Educação de MORRINHOS</span>',
            corpo,
        )
        self.assertIn("6 (seis) meses", corpo)
        self.assertIn("<b>indeferimento</b>", corpo)
        self.assertIn("[tempo de serviço, prestação ao Estado e averbação]", corpo)
        self.assertIn("[descrever os afastamentos", corpo)
        self.assertNotIn("[legitimidade dos afastamentos]", corpo)
        self.assertIn("juízo sobre a legitimidade dos afastamentos, mas de", corpo)
        self.assertIn("A contagem reiniciada em 25/09/2017 não teve como se completar.", corpo)
        self.assertIn("a contagem reiniciada em 25/09/2017", corpo)
        self.assertNotIn("[contagem reiniciada", corpo)
        self.assertNotIn("[contagem que não se completou", corpo)
        self.assertNotIn("nomead", corpo)
        self.assertNotIn("minuta do magistério", corpo)
        self.assertNotIn("@objeto_pedido@", corpo)

    def test_prorrogacao_com_gozo(self):
        corpo = self._corpo(gozo="2026-03-01", sexo="M", nomeacao="1999-08-02")
        self.assertIn("pretende a prorrogação de licença-prêmio", corpo)
        self.assertIn("deferir a prorrogação requerida", corpo)
        self.assertIn("A prorrogação, tal como o fracionamento", corpo)
        self.assertIn("prorrogação ou fracionamento.", corpo)
        self.assertIn("pelo servidor", corpo)
        self.assertIn("lotado", corpo)
        self.assertIn("nomeado em 02/08/1999", corpo)
        self.assertNotIn('lp-revisao-sistema">lotado', corpo)
        self.assertIn('lp-revisao-sistema">nomeado em 02/08/1999', corpo)

    def test_sem_sexo_e_centralizada(self):
        corpo = self._corpo(sexo="", cre="CENTRALIZADA", lotacao="GABINETE")
        self.assertIn("pelo(a) servidor(a)", corpo)
        self.assertIn("lotado(a)", corpo)
        self.assertNotIn('lp-revisao-sistema">lotado(a)', corpo)
        self.assertIn(
            '<span class="lp-revisao-sistema">unidade de lotação <b>GABINETE</b></span>',
            corpo,
        )

    def test_cargo_administrativo_trava(self):
        corpo = self._corpo(tipo_cargo="Admin", cargo="Analista")
        self.assertIn("minuta do magistério", corpo)
        self.assertIn("lp-revisao-pendente", corpo)

    def test_interrupcao_medica_preenche(self):
        corpo = self._corpo(
            nomeacao="1999-08-02",
            dias=0,
            quinquenios=[
                {
                    "ordem": 1,
                    "usufruida": True,
                    "status_q": "ADQUIRIDO",
                    "inicio": "2000-01-01",
                    "fim": "2004-12-31",
                },
                {
                    "ordem": 2,
                    "usufruida": False,
                    "status_q": "INTERROMPIDO",
                    "inicio": "2005-01-01",
                    "fim": "2018-06-01",
                    "justificativa": "LMA | INÍCIO: averbação",
                },
            ],
        )
        self.assertIn(
            "houve licença para tratamento da própria saúde que ultrapassou "
            "o limite legal de 90 (noventa) dias",
            corpo,
        )
        self.assertIn("as licenças médicas", corpo)
        self.assertIn("> da servidora <", corpo)
        self.assertNotIn('lp-revisao-sistema">da servidora', corpo)
        self.assertIn("superior ao limite legal de 90 (noventa) dias", corpo)
        self.assertNotIn("[descrever os afastamentos", corpo)
        self.assertNotIn("[legitimidade dos afastamentos]", corpo)
        self.assertNotIn("[motivo da interrupção]", corpo)
        self.assertIn("cargo de professor, sem registro de tempo averbado", corpo)
        self.assertNotIn("[tempo de serviço", corpo)
        self.assertIn("A contagem reiniciada em 02/06/2018", corpo)

    def test_sem_afastamento_o_trecho_sai(self):
        corpo = self._corpo(quinquenios=[{
            "ordem": 1,
            "usufruida": True,
            "status_q": "ADQUIRIDO",
            "inicio": "2001-03-01",
            "fim": "2006-02-28",
        }])
        self.assertNotIn("[descrever os afastamentos", corpo)
        self.assertNotIn("[legitimidade dos afastamentos]", corpo)
        self.assertNotIn("contagem reiniciada", corpo)
        self.assertNotIn("sem que", corpo)
        self.assertIn("A Lei estadual nº 20.757", corpo)

    def test_outro_afastamento_tira_o_parentese_medico(self):
        corpo = self._corpo(quinquenios=[{
            "ordem": 1,
            "usufruida": False,
            "status_q": "INTERROMPIDO",
            "inicio": "2010-01-01",
            "fim": "2012-01-01",
            "justificativa": "LIP",
        }])
        self.assertIn("licença para tratar de interesses particulares", corpo)
        self.assertNotIn("[legitimidade dos afastamentos]", corpo)
        self.assertNotIn("licenças médicas", corpo)
        self.assertNotIn("contagem reiniciada", corpo)
        self.assertNotIn("[descrever os afastamentos", corpo)

    def test_averbacao_desconhecida(self):
        corpo = self._corpo(
            nomeacao="1999-08-02",
            quinquenios=[{
                "ordem": 1,
                "usufruida": True,
                "status_q": "ADQUIRIDO",
                "inicio": "1999-08-02",
                "fim": "2004-08-01",
            }],
        )
        self.assertIn("tempo total de", corpo)
        self.assertIn("[prestação ao Estado e averbação]", corpo)
        self.assertNotIn("[tempo de serviço, prestação ao Estado e averbação]", corpo)

    def test_reinicio_fechado_antes_da_lei_sai(self):
        frases = frases_usufruiu_todas(
            [
                {
                    "ordem": 1,
                    "usufruida": False,
                    "status_q": "INTERROMPIDO",
                    "inicio": "2011-01-02",
                    "fim": "2016-01-01",
                    "justificativa": "LIP",
                },
                {
                    "ordem": 2,
                    "usufruida": True,
                    "status_q": "ADQUIRIDO",
                    "inicio": "2016-01-02",
                    "fim": "2019-12-31",
                },
            ],
            3,
        )
        self.assertEqual(frases["reinicio"], "nao")

    def test_tempo_e_averbacao_por_extenso(self):
        frase = frase_tempo_servico(
            "1999-08-02",
            400,
            professor=True,
            referencia=date(2026, 12, 3),
        )
        self.assertEqual(
            frase["tempo"],
            "tempo total de 27 (vinte e sete) anos, 4 (quatro) meses e 1 (um) dia",
        )
        self.assertEqual(
            frase["complemento"],
            "com registro de tempo averbado de 1 (um) ano, 1 (um) mês e 5 (cinco) dias",
        )
        administrativo = frase_tempo_servico(
            "1999-08-02",
            0,
            professor=False,
            referencia=date(2026, 12, 3),
        )
        self.assertIn("cargo efetivo, sem registro de tempo averbado", administrativo["complemento"])

    def test_sem_quinquenio_o_colchete_fica(self):
        corpo = self._corpo(quinquenios=[], meses=None)
        self.assertIn("[quinquênios usufruídos e interrompidos]", corpo)
        self.assertIn("[meses usufruídos]", corpo)
        self.assertNotIn("@relato_quinquenios@", corpo)

    def _corpo(
        self,
        *,
        sexo="F",
        tipo_cargo="Prof",
        cargo="Professor - IV",
        cre="CRE-MORRINHOS",
        lotacao="ESCOLA",
        gozo="",
        nomeacao=None,
        quinquenios=None,
        meses=6,
        dias=None,
    ):
        valores = {
            "cpf": "123.456.789-00",
            "cargo": "Professor, Classe IV",
            "vinculo": "238193",
            "cre": "MORRINHOS",
            "lotacao": lotacao,
            "assunto": "Licença-prêmio",
            "nome_servidor": "MARIA",
        }
        tokens = {
            "quinquenios": QUINQUENIOS if quinquenios is None else quinquenios,
            "meses_usufruidos": meses,
            "tipo_cargo": tipo_cargo,
            "gozo_em_curso_inicio": gozo,
            "dias_averbacao": dias,
        }
        dados = {
            "sexo": sexo,
            "cre": cre,
            "lotacao": lotacao,
            "cargo_atual": cargo,
            "data_inicio_vinculo": nomeacao,
        }
        _preencher_usufruiu_todas(valores, tokens, dados)
        _, corpo = _separar_secoes_template(TEMPLATE.read_text(encoding="utf-8"))
        return _substituir_placeholders_concessorio(
            corpo,
            valores,
            chaves_revisao=CHAVES_REVISAO_PRORROGACAO,
        )
