from gdo.base.GDO_Module import GDO_Module
from gdo.tax.GDO_TaxRule import GDO_TaxRule


class module_tax(GDO_Module):
    def gdo_dependencies(self):
        return ['country', 'currency']

    def gdo_classes(self):
        return [GDO_TaxRule]
