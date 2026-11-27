from unittest.mock import MagicMock, patch

from gdo.base.Application import Application
from gdo.base.Cache import Cache
from gdo.base.Render import Mode
from gdo.tax.TaxApi import UnsupportedTax
from gdo.tax.method.quote import quote
from gdotest.TestUtil import GDOTestCase


class TaxQuoteTest(GDOTestCase):
    def setUp(self):
        Cache.init()
        Application.mode(Mode.render_cli)
        self.method = quote()
        self.values = {'seller_registration': 'DE123', 'customer_type': 'private',
                       'billing_country': 'de', 'shipping_country': 'de', 'product_category': 'standard',
                       'product_type': 'physical', 'tax_date': '2026-11-27', 'net': '10.00'}
        self.method.param_val = MagicMock(side_effect=lambda key: self.values[key])
        self.method.reply = MagicMock()
        self.method.err = MagicMock()

    def test_configured_rule_is_previewed_without_claiming_verification(self):
        rule = {'id': '4', 'label': 'Example', 'rate': '20'}
        with patch('gdo.tax.method.quote.TaxApi.select_stored_rule', return_value=rule) as select:
            self.method.form_submitted()
        self.assertFalse(select.call_args.args[0]['verified_tax_id'])
        self.assertEqual('DE', select.call_args.args[0]['shipping_country'])
        self.method.reply.assert_called_once_with('tax_quote_result', ('4', 'Example', '20', '10.00', '2.00', '12.00'))
        self.assertEqual('staff', self.method.gdo_user_permission())
        self.assertFalse(self.method.gdo_in_channels())

    def test_unsupported_context_is_not_given_a_guessed_rate(self):
        with patch('gdo.tax.method.quote.TaxApi.select_stored_rule', side_effect=UnsupportedTax('no rule')):
            self.method.form_submitted()
        self.method.err.assert_called_once_with('tax_quote_unavailable')
        self.method.reply.assert_not_called()
