"""Review-only templates; these do not install rules or determine eligibility."""

from datetime import date

from gdo.tax.TaxApi import TaxApi


def domestic_goods_templates(seller_registration, effective_from):
    """Draft German VAT rules for separately classified domestic physical goods.

    The caller must establish the seller's tax regime and each product's legal
    classification. Registration is an identifier, not proof of VAT status.
    Dates before the return to normal rates in 2021 are deliberately unsupported.
    The resulting field values are not persisted or selected automatically.
    """
    if (not isinstance(seller_registration, str) or not seller_registration.strip() or
            len(seller_registration.strip()) > 64):
        raise ValueError('Seller registration is required')
    try:
        start = date.fromisoformat(effective_from)
    except (TypeError, ValueError) as exc:
        raise ValueError('An ISO effective date is required') from exc
    if start.isoformat() != effective_from or start < date(2021, 1, 1):
        raise ValueError('Use an ISO effective date on or after 2021-01-01')
    common = {'tax_seller_country': 'DE', 'tax_seller_registration': seller_registration.strip(),
              'tax_billing_country': 'DE', 'tax_shipping_country': 'DE',
              'tax_product_type': 'physical', 'tax_effective_from': effective_from}
    return [TaxApi.validate_rule(common | {'tax_label': label, 'tax_product_category': category,
                                           'tax_rate': rate})
            for category, label, rate in [('standard', 'DE domestic goods standard (review)', '19'),
                                          ('reduced', 'DE domestic goods reduced (review)', '7')]]


def create_domestic_goods_rule(seller_registration, effective_from, category):
    """Create a confirmed template, refusing potentially overlapping rules."""
    from gdo.base.Application import Application
    from gdo.tax.GDO_TaxRule import GDO_TaxRule

    templates = domestic_goods_templates(seller_registration, effective_from)
    selected = next((rule for rule in templates if rule['tax_product_category'] == category), None)
    if selected is None:
        raise ValueError('Choose standard or reduced')
    db = Application.db()
    if db.is_in_transaction():
        raise ValueError('Rule creation requires its own transaction')
    db.begin()
    try:
        keys = ('seller_country', 'seller_registration', 'customer_type', 'billing_country',
                'shipping_country', 'product_category', 'product_type')
        for existing in TaxApi.stored_rules(lock=True):
            # A wildcard condition can match the same transaction. Be
            # conservative even for rules requiring verified VAT IDs.
            if not all(not existing.get(key) or not selected.get('tax_' + key) or
                       existing[key] == selected['tax_' + key] for key in keys):
                continue
            try:
                start = date.fromisoformat(existing['effective_from'])
                end = date.fromisoformat(existing['effective_to']) if existing.get('effective_to') else None
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError('Existing rule has an invalid date') from exc
            if end is not None and end <= start:
                raise ValueError('Existing rule has an invalid interval')
            if end is None or end > date.fromisoformat(effective_from):
                raise ValueError('Existing rule may overlap this template')
        created = GDO_TaxRule.blank(selected).insert()
        db.commit()
        return created
    except BaseException:
        db.rollback()
        raise
