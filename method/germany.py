from gdo.core.GDT_String import GDT_String
from gdo.form.MethodForm import MethodForm
from gdo.tax.germany import domestic_goods_templates


class germany(MethodForm):
    """Preview German domestic-goods templates; never write tax rules."""

    def gdo_user_permission(self):
        return 'staff'

    def gdo_in_channels(self):
        return False

    def gdo_parameters(self):
        return [GDT_String('seller_registration').maxlen(64).not_null(),
                GDT_String('effective_from').ascii().maxlen(10).not_null()]

    def gdo_create_form(self, form):
        self.create_default_form_elements(form)
        fields = list(self._parameters.values()) if hasattr(self, '_parameters') else self.gdo_parameters()
        form.add_fields(*fields)

    def form_submitted(self):
        try:
            templates = domestic_goods_templates(self.param_val('seller_registration'), self.param_val('effective_from'))
        except ValueError:
            return self.err('tax_germany_invalid')
        return self.reply('tax_germany_preview', (templates[0]['tax_seller_registration'],
                          templates[0]['tax_effective_from'], templates[0]['tax_rate'], templates[1]['tax_rate']))
