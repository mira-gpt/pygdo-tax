from decimal import Decimal, ROUND_HALF_UP

from gdo.core.GDT_Enum import GDT_Enum
from gdo.core.GDT_String import GDT_String
from gdo.currency.GDT_MoneyAmount import GDT_MoneyAmount
from gdo.form.MethodForm import MethodForm
from gdo.tax.TaxApi import TaxApi


class quote(MethodForm):
    """Preview an explicit configured rule; never asserts tax-ID verification."""

    def gdo_user_permission(self):
        return 'staff'

    def gdo_in_channels(self):
        return False

    def gdo_parameters(self):
        return [GDT_String('seller_registration').maxlen(64).not_null(),
                GDT_Enum('customer_type').choices({'private': 'private', 'company': 'company'}).not_null(),
                GDT_String('billing_country').ascii().maxlen(2).not_null(),
                GDT_String('shipping_country').ascii().maxlen(2),
                GDT_String('product_category').maxlen(64).not_null(),
                GDT_Enum('product_type').choices({'physical': 'physical', 'digital': 'digital'}).not_null(),
                GDT_String('tax_date').ascii().maxlen(10).not_null(),
                GDT_MoneyAmount('net').min(0).not_null()]

    def gdo_create_form(self, form):
        self.create_default_form_elements(form)
        fields = list(self._parameters.values()) if hasattr(self, '_parameters') else self.gdo_parameters()
        form.add_fields(*fields)

    def form_submitted(self):
        context = {'seller_country': 'DE', 'seller_registration': self.param_val('seller_registration'),
                   'customer_type': self.param_val('customer_type'),
                   'billing_country': (self.param_val('billing_country') or '').upper(),
                   'shipping_country': (self.param_val('shipping_country') or '').upper() or None,
                   'product_category': self.param_val('product_category'),
                   'product_type': self.param_val('product_type'), 'tax_date': self.param_val('tax_date'),
                   'verified_tax_id': False}
        try:
            rule = TaxApi.select_stored_rule(context)
            net = Decimal(self.param_val('net')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            tax = TaxApi.calc_tax(net, rule['rate']).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        except (ValueError, TypeError, KeyError):
            return self.err('tax_quote_unavailable')
        return self.reply('tax_quote_result', (rule['id'], rule['label'], rule['rate'], str(net), str(tax), str(net + tax)))
