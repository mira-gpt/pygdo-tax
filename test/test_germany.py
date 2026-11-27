from gdotest.TestUtil import GDOTestCase
from gdo.tax.germany import domestic_goods_templates, create_domestic_goods_rule
from gdo.tax.TaxApi import TaxApi, UnsupportedTax
from gdo.tax.method.germany import germany
from gdo.tax.method.germany_create import germany_create
from gdo.base.Application import Application
from gdo.base.Cache import Cache
from gdo.base.Render import Mode
from unittest.mock import MagicMock, patch


class GermanTemplatesTest(GDOTestCase):
    def test_templates_are_scoped_and_select_only_for_matching_goods(self):
        templates = domestic_goods_templates('DE123', '2026-01-01')
        rules = [{key.removeprefix('tax_'): value for key, value in item.items()}
                 for item in templates]
        context = {'seller_country': 'DE', 'seller_registration': 'DE123', 'customer_type': 'private',
                   'billing_country': 'DE', 'shipping_country': 'DE', 'product_type': 'physical',
                   'product_category': 'standard', 'tax_date': '2026-11-27'}
        self.assertEqual('19', TaxApi.select_rule(context, rules)['rate'])
        self.assertEqual('7', TaxApi.select_rule(context | {'product_category': 'reduced'}, rules)['rate'])
        for changed in ({'seller_registration': 'OTHER'}, {'billing_country': 'FR'},
                        {'product_type': 'digital'}, {'product_category': 'unknown'},
                        {'tax_date': '2025-12-31'}):
            with self.subTest(changed=changed), self.assertRaises(UnsupportedTax):
                TaxApi.select_rule(context | changed, rules)

    def test_no_registration_or_unsupported_date(self):
        for registration, start in [('', '2026-01-01'), ('DE123', '2020-12-31'), ('DE123', 'not-a-date')]:
            with self.subTest(registration=registration, start=start), self.assertRaises(ValueError):
                domestic_goods_templates(registration, start)

    def test_staff_preview_does_not_persist_rules(self):
        Cache.init()
        Application.mode(Mode.render_cli)
        method = germany()
        self.assertEqual('staff', method.gdo_user_permission())
        self.assertFalse(method.gdo_in_channels())
        method.param_val = MagicMock(side_effect={'seller_registration': 'DE123',
                                                   'effective_from': '2026-01-01'}.__getitem__)
        method.reply = MagicMock()
        with patch('gdo.base.Application.Application.db') as db:
            method.form_submitted()
        db.assert_not_called()
        method.reply.assert_called_once_with('tax_germany_preview', ('DE123', '2026-01-01', '19', '7'))

    def test_creation_requires_explicit_review(self):
        Cache.init()
        Application.mode(Mode.render_cli)
        method = germany_create()
        self.assertEqual('staff', method.gdo_user_permission())
        self.assertFalse(method.gdo_in_channels())
        method.param_val = MagicMock(return_value='0')
        method.err = MagicMock()
        with patch('gdo.tax.method.germany_create.create_domestic_goods_rule') as create:
            method.form_submitted()
        create.assert_not_called()
        method.err.assert_called_once_with('tax_germany_review_required')

    def test_creation_commits_and_overlap_rolls_back(self):
        db = MagicMock()
        db.is_in_transaction.return_value = False
        with patch('gdo.base.Application.Application.db', return_value=db), \
                patch.object(TaxApi, 'stored_rules', return_value=[]), \
                patch('gdo.tax.GDO_TaxRule.GDO_TaxRule.blank') as blank:
            create_domestic_goods_rule('DE123', '2026-01-01', 'standard')
        self.assertEqual('19', blank.call_args.args[0]['tax_rate'])
        blank.return_value.insert.assert_called_once()
        db.commit.assert_called_once()
        db.reset_mock()
        with patch('gdo.base.Application.Application.db', return_value=db), \
                patch.object(TaxApi, 'stored_rules', return_value=[{'effective_from': '2025-01-01'}]), \
                patch('gdo.tax.GDO_TaxRule.GDO_TaxRule.blank') as blank:
            with self.assertRaises(ValueError):
                create_domestic_goods_rule('DE123', '2026-01-01', 'standard')
        blank.assert_not_called()
        db.rollback.assert_called_once()
