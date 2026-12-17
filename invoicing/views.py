from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP
from django.contrib import messages
from .forms import InvoiceForm, PaymentForm, PaymentReversalForm
from .models import Invoice, Payment
from .services import record_payment, reverse_payment
from django.core.exceptions import ValidationError

from inventory.models import Sale
from django.db import transaction


@login_required
def invoice_create(request, sale_id):

    business = request.user.userprofile.business

    sale = get_object_or_404(
        Sale,
        id=sale_id,
        business=business
    )

    if sale.status != 'completed' or sale.customer is None:
        return redirect('sale_detail', sale_id=sale.id)

    existing_invoice = Invoice.objects.filter(
        sale=sale,
        business=business
    ).first()

    if existing_invoice:
        return redirect(
            'invoice_detail',
            invoice_id=existing_invoice.id
        )

    if request.method == 'POST':

        form = InvoiceForm(request.POST)

        if form.is_valid():

            invoice = form.save(commit=False)

            invoice.business = business
            invoice.customer = sale.customer
            invoice.sale = sale

            invoice.invoice_number = (
                f"INV-{timezone.localdate():%Y%m%d}-{sale.id:05d}"
            )

            invoice.issue_date = timezone.localdate()
            invoice.status = 'draft'
            invoice.created_by = request.user

            # Calculate the draft invoice amounts.
            invoice.subtotal = sale.total_amount

            if invoice.charge_vat:
                invoice.vat_amount = (
                    invoice.subtotal * invoice.vat_rate / Decimal('100')
                ).quantize(
                    Decimal('0.01'),
                    rounding=ROUND_HALF_UP
                )
            else:
                invoice.vat_amount = Decimal('0.00')

            invoice.total_amount = (
                invoice.subtotal + invoice.vat_amount
                )

            invoice.save()

            return redirect(
                'invoice_detail',
                invoice_id=invoice.id
            )

    else:

        form = InvoiceForm(
            initial={
                'charge_vat': business.default_vat_enabled,
                'vat_rate': business.vat_rate,
            }
        )

    return render(
        request,
        'invoicing/invoice_create.html',
        {
            'form': form,
            'sale': sale,
        }
    )


@login_required
def invoice_detail(request, invoice_id):

    business = request.user.userprofile.business

    invoice = get_object_or_404(
        Invoice.objects.select_related(
            'customer',
            'sale',
            'business'
        ).prefetch_related(
            'sale__items__product',
            'payments'
        ),
        id=invoice_id,
        business=business
    )

    return render(
        request,
        'invoicing/invoice_detail.html',
        {
            'invoice': invoice,
        }
    )



@login_required
def payment_create(request, invoice_id):

    business = request.user.userprofile.business

    invoice = get_object_or_404(
        Invoice,
        id=invoice_id,
        business=business,
    )

    # Payments are only allowed on issued invoices.
    if invoice.status != 'issued':
        messages.error(
            request,
            'Payments can only be recorded against issued invoices.'
        )
        return redirect(
            'invoice_detail',
            invoice_id=invoice.id,
        )

    # Prevent recording payments on fully paid invoices.
    if invoice.outstanding_balance <= Decimal('0.00'):
        messages.error(
            request,
            'This invoice has already been fully paid.'
        )
        return redirect(
            'invoice_detail',
            invoice_id=invoice.id,
        )

    if request.method == 'POST':

        form = PaymentForm(request.POST, invoice=invoice,)

        if form.is_valid():

            try:
                record_payment(
                    invoice_id=invoice.id,
                    business=business,
                    amount=form.cleaned_data['amount'],
                    payment_date=form.cleaned_data['payment_date'],
                    payment_method=form.cleaned_data['payment_method'],
                    reference=form.cleaned_data['reference'],
                    notes=form.cleaned_data['notes'],
                    received_by=request.user,
                )

                messages.success(
                    request,
                    'Payment recorded successfully.'
                )

                return redirect(
                    'invoice_detail',
                    invoice_id=invoice.id,
                )

            except ValidationError as error:
                messages.error(
                    request,
                    error.messages[0]
                )

    else:

        form = PaymentForm(
            invoice=invoice,
            initial={
                'payment_date': timezone.localdate(),
            }
        )

    return render(
        request,
        'invoicing/payment_create.html',
        {
            'form': form,
            'invoice': invoice,
        }
    )



@login_required
@transaction.atomic
def payment_edit(request, payment_id):

    business = request.user.userprofile.business

    # Find the payment belonging to this business.
    payment = get_object_or_404(
        Payment.objects.select_related('invoice'),
        id=payment_id,
        business=business,
    )

    # Lock the invoice to protect its financial calculations.
    invoice = Invoice.objects.select_for_update().get(
        id=payment.invoice_id,
        business=business,
    )

    # Lock the payment while it is being edited.
    payment = Payment.objects.select_for_update().get(
        id=payment_id,
        business=business,
    )

    if invoice.status != 'issued':
        messages.error(
            request,
            'Payments can only be edited against issued invoices.'
        )
        return redirect(
            'invoice_detail',
            invoice_id=invoice.id,
        )

    if payment.is_reversed:
        messages.error(
            request,
            'Reversed payments cannot be edited.'
        )
        return redirect('invoice_detail', invoice_id=invoice.id)

    if request.method == 'POST':

        form = PaymentForm(
            request.POST,
            instance=payment,
            invoice=invoice,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Payment updated successfully.'
            )

            return redirect(
                'invoice_detail',
                invoice_id=invoice.id,
            )

    else:

        form = PaymentForm(
            instance=payment,
            invoice=invoice,
        )

    return render(
        request,
        'invoicing/payment_create.html',
        {
            'form': form,
            'invoice': invoice,
            'is_edit': True,
            'payment': payment,
        }
    )


@login_required
@transaction.atomic
def payment_reverse(request, payment_id):
    
    business = request.user.userprofile.business

    payment = get_object_or_404(
        Payment,
        id=payment_id,
        business=business,
    )

    invoice = Invoice.objects.select_for_update().get(
        id=payment.invoice_id,
        business=business,
    )

    payment = Payment.objects.select_for_update().get(
        id=payment_id,
        business=business,
    )

    if invoice.status != 'issued':
        messages.error(
            request,
            'Only payments on issued invoices can be reversed.'
        )
        return redirect('invoice_detail', invoice_id=invoice.id)

    if payment.is_reversed:
        messages.error(
            request,
            'This payment has already been reversed.'
        )
        return redirect('invoice_detail', invoice_id=invoice.id)

    if request.method == 'POST':
        form = PaymentReversalForm(request.POST)

        if form.is_valid():
            try:
                reverse_payment(
                    payment_id=payment.id,
                    business=business,
                    reason=form.cleaned_data['reason'],
                    reversed_by=request.user,
                )

                messages.success(
                    request,
                    'Payment reversed successfully.'
                )

                return redirect(
                    'invoice_detail',
                    invoice_id=invoice.id,
                )

            except ValidationError as error:
                messages.error(request, error.messages[0])

    else:
        form = PaymentReversalForm()

    return render(
        request,
        'invoicing/payment_reverse.html',
        {
            'form': form,
            'payment': payment,
            'invoice': invoice,
        }
    )



@login_required
def payment_receipt(request, payment_id):

    business = request.user.userprofile.business

    payment = get_object_or_404(
        Payment.objects.select_related(
            'invoice',
            'invoice__customer',
            'invoice__business',
            'received_by'
        ),
        id=payment_id,
        business=business
    )

    return render(
        request,
        'invoicing/payment_receipt.html',
        {
            'payment': payment,
        }
    )


@login_required
def invoice_edit(request, invoice_id):
    business = request.user.userprofile.business

    invoice = get_object_or_404(
        Invoice,
        id=invoice_id,
        business=business,
    )

    if invoice.status != 'draft':
        messages.error(
            request,
            'Only draft invoices can be edited.'
        )
        return redirect('invoice_detail', invoice_id=invoice.id)

    if request.method == 'POST':
        form = InvoiceForm(request.POST, instance=invoice)

        if form.is_valid():
            invoice = form.save(commit=False)

            # Recalculate invoice amounts.
            invoice.subtotal = invoice.sale.total_amount

            if invoice.charge_vat:
                invoice.vat_amount = (
                    invoice.subtotal * invoice.vat_rate / Decimal('100')
                ).quantize(
                    Decimal('0.01'),
                    rounding=ROUND_HALF_UP,
                )
            else:
                invoice.vat_amount = Decimal('0.00')

            invoice.total_amount = (
                invoice.subtotal + invoice.vat_amount
            )

            invoice.save()

            messages.success(
                request,
                'Draft invoice updated successfully.'
            )

            return redirect(
                'invoice_detail',
                invoice_id=invoice.id,
            )

    else:
        form = InvoiceForm(instance=invoice)

    return render(
        request,
        'invoicing/invoice_create.html',
        {
            'form': form,
            'sale': invoice.sale,
            'invoice': invoice,
            'is_edit': True,
        }
    )


@login_required
@require_POST
def invoice_issue(request, invoice_id):
    business = request.user.userprofile.business

    invoice = get_object_or_404(
        Invoice,
        id=invoice_id,
        business=business
    )

    if invoice.status == 'draft':

        # Calculate and save the invoice amounts.
        invoice.subtotal = invoice.sale.total_amount

        if invoice.charge_vat:
            invoice.vat_amount = (
                invoice.subtotal * invoice.vat_rate / Decimal('100')
            ).quantize(
                Decimal('0.01'),
                rounding=ROUND_HALF_UP
            )
        else:
            invoice.vat_amount = Decimal('0.00')

        invoice.total_amount = (
            invoice.subtotal + invoice.vat_amount
        )

        invoice.status = 'issued'

        invoice.save(update_fields=[
            'subtotal',
            'vat_amount',
            'total_amount',
            'status',
            'updated_at'
        ])

    return redirect('invoice_detail', invoice_id=invoice.id)


@login_required
@require_POST
def invoice_delete(request, invoice_id):
    business = request.user.userprofile.business

    with transaction.atomic():
        invoice = get_object_or_404(
            Invoice.objects.select_for_update().filter(
                business=business
            ),
            id=invoice_id
        )

        if invoice.status != 'draft':
            messages.error(
                request,
                'Only draft invoices can be deleted.'
            )
            return redirect(
                'invoice_detail',
                invoice_id=invoice.id
            )

        if invoice.payments.exists():
            messages.error(
                request,
                'This invoice cannot be deleted because payments have been recorded.'
            )
            return redirect(
                'invoice_detail',
                invoice_id=invoice.id
            )

        sale_id = invoice.sale_id
        invoice.delete()

    messages.success(
        request,
        'Draft invoice deleted successfully. The original sale has been preserved.'
    )

    return redirect('sale_detail', sale_id=sale_id)