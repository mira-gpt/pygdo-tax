from gdotest.TestUtil import GDOTestCase
from gdo.tax.TaxApi import TaxApi, UnsupportedTax
from gdo.base.Cache import Cache
from gdo.base.Application import Application
from gdo.base.Render import Mode
from gdo.tax.module_tax import module_tax
from gdo.tax.method.rule import rule as RuleMethod
from unittest.mock import MagicMock, patch


class TaxRuleTest(GDOTestCase):
    def setUp(self):
        self.context = dict(seller_country='DE', seller_registration='DE123', customer_type='private',
                            billing_country='DE', shipping_country='DE', product_category='standard',
                            product_type='physical', tax_date='2026-11-27')
        self.rule = dict(id='test', rate='20', effective_from='2026-01-01', effective_to='2027-01-01',
                         seller_country='DE', product_category='standard')

    def test_unique_fictional_rule(self):
        self.assertEqual('test', TaxApi.select_rule(self.context, [self.rule])['id'])
        self.assertEqual('2', str(TaxApi.calc_tax('10', self.rule['rate'])))

    def test_no_rule_or_ambiguous_rule_fails(self):
        for rules in ([], [self.rule, dict(self.rule)]):
            with self.assertRaises(UnsupportedTax):
                TaxApi.select_rule(self.context, rules)

    def test_missing_foreign_and_date_boundary_fail(self):
        for change in ({'shipping_country': None}, {'billing_country': 'FR'}, {'tax_date': '2027-01-01'}):
            with self.subTest(change=change), self.assertRaises(UnsupportedTax):
                TaxApi.select_rule(self.context | change, [self.rule])

    def test_digital_and_verified_tax_id(self):
        digital = self.context | {'product_type': 'digital', 'shipping_country': None, 'customer_type': 'company'}
        rule = self.rule | {'requires_verified_tax_id': True}
        with self.assertRaises(UnsupportedTax):
            TaxApi.select_rule(digital, [rule])
        self.assertEqual('test', TaxApi.select_rule(digital | {'verified_tax_id': True}, [rule])['id'])

    def test_module_registers_rule_table(self):
        Cache.init()
        Application.mode(Mode.render_cli)
        classes = module_tax().gdo_classes()
        self.assertEqual('GDO_TaxRule', classes[0].__name__)
        self.assertTrue(classes[0].table().gdo_columns())

    def test_stored_rule_returns_snapshot(self):
        values = {'tax_rule_id': '42', 'tax_rate': '20', 'tax_effective_from': '2026-01-01',
                  'tax_label': 'test', 'tax_requires_verified_id': '0', 'tax_seller_country': 'DE'}
        row = MagicMock()
        row.gdo_val.side_effect = lambda key: values.get(key)
        table = MagicMock()
        table.select.return_value.nocache.return_value.exec.return_value.fetch_object.side_effect = [row, None]
        with patch('gdo.tax.GDO_TaxRule.GDO_TaxRule.table', return_value=table):
            result = TaxApi.select_stored_rule(self.context)
        self.assertEqual('42', result['id'])
        self.assertEqual('20', result['rate'])

    def test_new_rule_validation_and_staff_policy(self):
        values = {'tax_label': 'Example', 'tax_rate': '20', 'tax_effective_from': '2026-01-01',
                  'tax_effective_to': '2027-01-01', 'tax_customer_type': 'private'}
        self.assertEqual('20', TaxApi.validate_rule(values)['tax_rate'])
        for change in ({'tax_rate': '-1'}, {'tax_rate': 'NaN'}, {'tax_seller_country': 'FR'},
                       {'tax_effective_to': '2026-01-01'}, {'tax_customer_type': 'unknown'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                TaxApi.validate_rule(values | change)
        self.assertEqual('staff', RuleMethod.gdo_user_permission(None))
        self.assertFalse(RuleMethod.feature_update(None))
        self.assertFalse(RuleMethod.feature_delete(None))

    def test_rule_editor_does_not_insert_invalid_rule(self):
        Application.mode(Mode.render_cli)
        method = RuleMethod()
        method.form_values = MagicMock(return_value={'tax_label': 'bad', 'tax_rate': '-1',
                                                      'tax_effective_from': '2026-01-01'})
        method.err = MagicMock()
        method.gdo_table = MagicMock()
        method.on_create()
        method.err.assert_called_once_with('tax_invalid_rule')
        method.gdo_table.assert_not_called()
