from gdo.base.GDO import GDO
from gdo.core.GDT_AutoInc import GDT_AutoInc
from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDT_Decimal import GDT_Decimal
from gdo.core.GDT_String import GDT_String


class GDO_TaxRule(GDO):
    """One rule version; no tax rates are installed by default."""

    def gdo_columns(self):
        return [
            GDT_AutoInc('tax_rule_id'),
            GDT_String('tax_label').maxlen(120).not_null(),
            GDT_String('tax_seller_country').maxlen(2).ascii(),
            GDT_String('tax_seller_registration').maxlen(64),
            GDT_String('tax_customer_type').maxlen(16),
            GDT_String('tax_billing_country').maxlen(2).ascii(),
            GDT_String('tax_shipping_country').maxlen(2).ascii(),
            GDT_String('tax_product_category').maxlen(64),
            GDT_String('tax_product_type').maxlen(16),
            GDT_Bool('tax_requires_verified_id').not_null().initial('0'),
            GDT_String('tax_effective_from').maxlen(10).not_null(),
            GDT_String('tax_effective_to').maxlen(10),
            GDT_Decimal('tax_rate').digits(3, 4).min(0).not_null(),
        ]

    def name_column(self):
        return self.table().column('tax_label')

    def render_name(self):
        return self.gdo_val('tax_label')
