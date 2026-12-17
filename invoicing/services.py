
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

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



@transaction.atomic
def reverse_payment(
    *,
    payment_id,
    business,
    reason,
    reversed_by=None
):
    payment = Payment.objects.select_related('invoice').get(
        id=payment_id,
        business=business
    )

    invoice = Invoice.objects.select_for_update().get(
        id=payment.invoice_id,
        business=business
    )

    payment = Payment.objects.select_for_update().get(
        id=payment_id,
        business=business
    )

    if invoice.status != 'issued':
        raise ValidationError(
            'Only payments on issued invoices can be reversed.'
        )

    if payment.is_reversed:
        raise ValidationError(
            'This payment has already been reversed.'
        )

    if not reason or not reason.strip():
        raise ValidationError(
            'Please provide a reason for reversing this payment.'
        )

    payment.is_reversed = True
    payment.reversed_at = timezone.now()
    payment.reversal_reason = reason.strip()
    payment.reversed_by = reversed_by

    payment.save(update_fields=[
        'is_reversed',
        'reversed_at',
        'reversal_reason',
        'reversed_by',
    ])

    return payment
