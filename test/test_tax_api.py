from decimal import Decimal

from gdo.tax.TaxApi import TaxApi
from gdotest.TestUtil import GDOTestCase


class TaxApiTest(GDOTestCase):
    def test_percentage_of_net_amount(self):
        self.assertEqual(Decimal('2'), TaxApi.calc_tax('10', '20'))
        self.assertEqual(Decimal('0.024'), TaxApi.calc_tax('0.12', '20'))

    def test_zero_and_refund(self):
        self.assertEqual(Decimal('0'), TaxApi.calc_tax('10', '0'))
        self.assertEqual(Decimal('-2'), TaxApi.calc_tax('-10', '20'))

    def test_invalid_values(self):
        for amount, rate in [('NaN', '20'), ('10', '-1'), ('10', 'Infinity'), ('bad', '20')]:
            with self.subTest(amount=amount, rate=rate), self.assertRaises(ValueError):
                TaxApi.calc_tax(amount, rate)
