from gdo.form.MethodCrud import MethodCrud
from gdo.tax.GDO_TaxRule import GDO_TaxRule
from gdo.tax.TaxApi import TaxApi


class rule(MethodCrud):
    """Staff may create rule versions; existing rows cannot be edited here."""

    def gdo_user_permission(self):
        return 'staff'

    def gdo_method_hidden(self):
        return True

    def gdo_table(self):
        return GDO_TaxRule.table()

    def feature_update(self):
        return False

    def feature_delete(self):
        return False

    def on_create(self):
        try:
            values = TaxApi.validate_rule(self.form_values())
        except ValueError:
            return self.err('tax_invalid_rule')
        rule = self.gdo_table().blank(values).insert()
        self.msg('msg_crud_created', (rule.render_class_name(), rule.render_name()))
        return self.get_form()
