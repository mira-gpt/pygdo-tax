from gdo.base.Method import Method
from gdo.tax.GDO_TaxRule import GDO_TaxRule


class rules(Method):
    def gdo_user_permission(self):
        return 'staff'

    def gdo_in_channels(self):
        return False

    def gdo_execute(self):
        result = GDO_TaxRule.table().select().order('tax_rule_id ASC').nocache().exec()
        lines = []
        while (row := result.fetch_object()) is not None:
            lines.append(self.t('tax_rule_row', (row.gdo_val('tax_rule_id'), row.gdo_val('tax_label'),
                                                 row.gdo_val('tax_rate'), row.gdo_val('tax_effective_from'),
                                                 row.gdo_val('tax_effective_to') or '-')))
        if not lines:
            return self.reply('tax_no_rules')
        return self.reply('%s', ('\n'.join(lines),))
