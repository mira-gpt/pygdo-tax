from decimal import Decimal, InvalidOperation
from datetime import date


class UnsupportedTax(ValueError):
    """No unique configured tax treatment applies to this transaction."""


class TaxApi:
    """Tax arithmetic; selecting a legally applicable rate is separate."""

    @staticmethod
    def calc_tax(amount, percent) -> Decimal:
        """Return unrounded tax on an exclusive amount at the supplied rate."""
        try:
            amount = Decimal(str(amount))
            percent = Decimal(str(percent))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise ValueError('Amount and tax percentage must be numbers') from exc
        if not amount.is_finite() or not percent.is_finite() or percent < 0:
            raise ValueError('Amount must be finite and tax percentage non-negative and finite')
        return amount * percent / Decimal('100')

    @staticmethod
    def validate_rule(values):
        """Validate a new stored rule; empty optional conditions are wildcards."""
        normalized = {key: (value.strip() or None if isinstance(value, str) else value)
                      for key, value in values.items()}
        if not normalized.get('tax_label'):
            raise ValueError('A rule label is required')
        for key in ('tax_seller_country', 'tax_billing_country', 'tax_shipping_country'):
            if normalized.get(key) not in (None, 'DE'):
                raise ValueError('Only German rules are supported')
        for key, allowed in (('tax_customer_type', ('private', 'company')),
                             ('tax_product_type', ('physical', 'digital'))):
            if normalized.get(key) is not None and normalized[key] not in allowed:
                raise ValueError('Invalid rule condition')
        try:
            start_text = normalized['tax_effective_from']
            start = date.fromisoformat(start_text)
            end_text = normalized.get('tax_effective_to')
            end = date.fromisoformat(end_text) if end_text else None
            rate = Decimal(str(normalized['tax_rate']))
        except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
            raise ValueError('Invalid rule date or rate') from exc
        if start.isoformat() != start_text or (end and (end.isoformat() != end_text or end <= start)):
            raise ValueError('Use an ISO date interval with end after start')
        if not rate.is_finite() or rate < 0 or rate >= 1000 or max(0, -rate.normalize().as_tuple().exponent) > 4:
            raise ValueError('Invalid tax rate')
        if normalized.get('tax_requires_verified_id') not in ('0', '1', 0, 1, False, True, None):
            raise ValueError('Invalid verification requirement')
        normalized['tax_requires_verified_id'] = '1' if normalized.get('tax_requires_verified_id') in ('1', 1, True) else '0'
        normalized['tax_rate'] = str(rate)
        return normalized

    @staticmethod
    def select_rule(context, rules):
        """Select one explicit German rule; reject missing, foreign or ambiguous input.

        Rule fields set to None are wildcards. Dates are ISO calendar dates;
        effective_from is inclusive, effective_to is exclusive. No rule is
        preferred over another: overlapping matches are configuration errors.
        """
        required = ('seller_country', 'seller_registration', 'customer_type',
                    'billing_country', 'product_category', 'product_type', 'tax_date')
        if any(not context.get(key) for key in required):
            raise UnsupportedTax('Missing tax context')
        if context['customer_type'] not in ('private', 'company') or context['product_type'] not in ('physical', 'digital'):
            raise UnsupportedTax('Invalid tax context')
        shipping = context.get('shipping_country')
        if context['product_type'] == 'physical' and not shipping:
            raise UnsupportedTax('Shipping country is required')
        if (context['seller_country'] != 'DE' or context['billing_country'] != 'DE'
                or (shipping is not None and shipping != 'DE')):
            raise UnsupportedTax('Only configured domestic German transactions are supported')
        try:
            tax_date = date.fromisoformat(context['tax_date'])
        except (ValueError, TypeError) as exc:
            raise UnsupportedTax('Invalid tax date') from exc
        keys = ('seller_country', 'seller_registration', 'customer_type', 'billing_country',
                'shipping_country', 'product_category', 'product_type')
        matches = []
        for rule in rules:
            try:
                start = date.fromisoformat(rule['effective_from'])
                end = date.fromisoformat(rule['effective_to']) if rule.get('effective_to') else None
                rate = Decimal(str(rule['rate']))
            except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
                raise UnsupportedTax('Invalid configured rule') from exc
            if not rate.is_finite() or rate < 0 or (end and end <= start):
                raise UnsupportedTax('Invalid configured rule')
            if not start <= tax_date or (end is not None and tax_date >= end):
                continue
            if rule.get('requires_verified_tax_id') and context.get('verified_tax_id') is not True:
                continue
            if all(rule.get(key) is None or rule[key] == context.get(key) for key in keys):
                matches.append(rule)
        if len(matches) != 1:
            raise UnsupportedTax('No unique configured tax rule')
        return dict(matches[0])

    @staticmethod
    def select_stored_rule(context):
        """Select from persisted rule versions without changing them."""
        return TaxApi.select_rule(context, TaxApi.stored_rules())

    @staticmethod
    def stored_rules(lock=False):
        """Read detached rules; lock them inside a checkout transaction if requested."""
        from gdo.tax.GDO_TaxRule import GDO_TaxRule
        query = GDO_TaxRule.table().select().nocache()
        if lock:
            query = query.for_update()
        result = query.exec()
        rules = []
        keys = ('seller_country', 'seller_registration', 'customer_type', 'billing_country',
                'shipping_country', 'product_category', 'product_type', 'effective_from',
                'effective_to', 'rate', 'label')
        while (row := result.fetch_object()) is not None:
            rule = {key: row.gdo_val('tax_' + key) or None for key in keys}
            rule['id'] = row.gdo_val('tax_rule_id')
            rule['requires_verified_tax_id'] = row.gdo_val('tax_requires_verified_id') == '1'
            rules.append(rule)
        return rules
