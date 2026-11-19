"""Interrompido curto fica 0. O de 5 anos ou mais entra na sequência."""

import unittest
from datetime import date

from app.services.sistema_de_licenca_premio.calculo_vinculo_lp import (
    proxima_ordem_quinquenio,
)


def _ordens(periodos):
    ordem = 0
    gravadas = []
    for inicio, fim, status in periodos:
        ordem, gravada = proxima_ordem_quinquenio(
            ordem, status, date.fromisoformat(inicio), date.fromisoformat(fim)
        )
        gravadas.append(gravada)
    return gravadas


class OrdemQuinquenioTest(unittest.TestCase):
    def test_interrompido_de_cinco_anos_ou_mais_conta(self):
        ordens = _ordens([
            ("1994-12-02", "1999-12-01", "ADQUIRIDO"),
            ("1999-12-02", "2004-12-03", "INTERROMPIDO"),
            ("2004-12-04", "2009-12-03", "ADQUIRIDO"),
        ])
        self.assertEqual(ordens, [1, 2, 3])

    def test_quinquenio_fechado_interrompido_conta(self):
        ordens = _ordens([
            ("1994-12-02", "1999-12-01", "ADQUIRIDO"),
            ("1999-12-02", "2004-12-01", "INTERROMPIDO"),
            ("2004-12-02", "2009-12-01", "ADQUIRIDO"),
        ])
        self.assertEqual(ordens, [1, 2, 3])

    def test_interrompido_curto_fica_zero(self):
        ordens = _ordens([
            ("1994-12-02", "1999-12-01", "ADQUIRIDO"),
            ("1999-12-02", "2003-01-26", " INTERROMPIDO "),
            ("2003-01-27", "2008-01-26", "ADQUIRIDO"),
        ])
        self.assertEqual(ordens, [1, 0, 2])

    def test_um_dia_antes_do_fechado_fica_zero(self):
        ordens = _ordens([
            ("1999-12-02", "2004-11-30", "INTERROMPIDO"),
        ])
        self.assertEqual(ordens, [0])

    def test_dois_curtos_seguidos_nao_consomem_numero(self):
        ordens = _ordens([
            ("1994-12-02", "1999-12-01", "ADQUIRIDO"),
            ("1999-12-02", "2001-01-01", "INTERROMPIDO"),
            ("2001-01-02", "2003-01-26", "INTERROMPIDO"),
            ("2003-01-27", "2008-01-26", "SUSPENSO - ADQUIRIDO"),
        ])
        self.assertEqual(ordens, [1, 0, 0, 2])

    def test_suspenso_curto_sobe_o_numero(self):
        ordens = _ordens([
            ("1994-12-02", "1996-01-01", "SUSPENSO - ADQUIRIDO"),
            ("1996-01-02", "2001-01-01", "ADQUIRIDO"),
        ])
        self.assertEqual(ordens, [1, 2])


if __name__ == "__main__":
    unittest.main()
