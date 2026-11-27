from decimal import Decimal, InvalidOperation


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
