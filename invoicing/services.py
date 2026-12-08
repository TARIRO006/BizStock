
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Invoice, Payment


@transaction.atomic
def record_payment(
    *,
    invoice_id,
    business,
    amount,
    payment_date,
    payment_method='cash',
    reference='',
    notes='',
    received_by=None
):
    invoice = Invoice.objects.select_for_update().get(
        id=invoice_id,
        business=business
    )

    if invoice.status != 'issued':
        raise ValidationError(
            'Payments can only be recorded against issued invoices.'
        )

    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError('Please enter a valid payment amount.')

    if not amount.is_finite() or amount <= Decimal('0.00'):
        raise ValidationError(
            'Payment amount must be greater than zero.'
        )

    if amount > invoice.outstanding_balance:
        raise ValidationError(
            'Payment exceeds the outstanding invoice balance.'
        )

    valid_methods = dict(Payment.PAYMENT_METHODS)

    if payment_method not in valid_methods:
        raise ValidationError('Please select a valid payment method.')

    payment = Payment.objects.create(
        business=business,
        invoice=invoice,
        amount=amount,
        payment_date=payment_date,
        payment_method=payment_method,
        reference=reference,
        notes=notes,
        received_by=received_by
    )

    return payment
