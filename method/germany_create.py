from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDT_Enum import GDT_Enum
from gdo.core.GDT_String import GDT_String
from gdo.form.MethodForm import MethodForm
from gdo.tax.germany import create_domestic_goods_rule


class germany_create(MethodForm):
    """Create one explicitly reviewed domestic-goods template."""

    def gdo_user_permission(self):
        return 'staff'

    def gdo_in_channels(self):
        return False

    def gdo_parameters(self):
        return [GDT_String('seller_registration').maxlen(64).not_null(),
                GDT_String('effective_from').ascii().maxlen(10).not_null(),
                GDT_Enum('category').choices({'standard': 'standard (19%)', 'reduced': 'reduced (7%)'}).not_null(),
                GDT_Bool('reviewed').initial('0').not_null()]

    def gdo_create_form(self, form):
        form.text('tax_germany_create_warning')
        self.create_default_form_elements(form)
        fields = list(self._parameters.values()) if hasattr(self, '_parameters') else self.gdo_parameters()
        form.add_fields(*fields)

    def form_submitted(self):
        if self.param_val('reviewed') != '1':
            return self.err('tax_germany_review_required')
        try:
            rule = create_domestic_goods_rule(self.param_val('seller_registration'),
                                               self.param_val('effective_from'), self.param_val('category'))
        except ValueError:
            return self.err('tax_germany_create_invalid')
        return self.reply('tax_germany_created', (rule.get_id(),))
