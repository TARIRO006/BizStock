from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from invoicing.models import Invoice
from .forms import DeliveryNoteForm, DeliveryNoteItemFormSet
from .models import DeliveryNote, DeliveryNoteItem
from shops.models import Location, Stock
from django.views.decorators.http import require_POST
from delivery_notes.services import (
    dispatch_delivery_note,
    confirm_delivery_note,
    cancel_delivery_note,
)


# Create your views here.

@login_required
@transaction.atomic
def delivery_note_create(request):

    business = request.user.userprofile.business

    if request.method == 'POST':
        form = DeliveryNoteForm(
            request.POST,
            business=business,
        )

        formset = DeliveryNoteItemFormSet(
            request.POST,
            business=business,
        )

        if form.is_valid():

            invoice = form.cleaned_data.get('invoice')

            # Invoice-linked delivery notes copy their items
            # automatically from the completed sale.
            if invoice:
                delivery_note = form.save(commit=False)
                delivery_note.business = business
                delivery_note.created_by = request.user
                delivery_note.save()

                sale_items = invoice.sale.items.select_related(
                    'product'
                ).all()

                for sale_item in sale_items:
                    DeliveryNoteItem.objects.create(
                        delivery_note=delivery_note,
                        product=sale_item.product,
                        quantity=sale_item.quantity,
                    )

                messages.success(
                    request,
                    'Delivery note created successfully.'
                )

                return redirect(
                    'delivery_note_detail',
                    delivery_note_id=delivery_note.id,
                )

            # Standalone delivery notes use the submitted product formset.
            else:
                if formset.is_valid():
                    delivery_note = form.save(commit=False)
                    delivery_note.business = business
                    delivery_note.created_by = request.user
                    delivery_note.save()

                    formset.instance = delivery_note
                    formset.save()

                    messages.success(
                        request,
                        'Delivery note created successfully.'
                    )

                    return redirect(
                        'delivery_note_detail',
                        delivery_note_id=delivery_note.id,
                    )

    else:
        form = DeliveryNoteForm(business=business)
        formset = DeliveryNoteItemFormSet(
        business=business,
        queryset=DeliveryNoteItem.objects.none(),
        initial=[{}],
        )

    return render(
        request,
        'delivery_notes/delivery_note_form.html',
        {
            'form': form,
            'formset': formset,
        }
    )



@login_required
@transaction.atomic
def delivery_note_edit(request, delivery_note_id):

    business = request.user.userprofile.business

    delivery_note = get_object_or_404(
        DeliveryNote,
        id=delivery_note_id,
        business=business,
    )

    # Only draft delivery notes can be edited.
    if delivery_note.status != 'draft':
        messages.error(
            request,
            'Only draft delivery notes can be edited.'
        )

        return redirect(
            'delivery_note_detail',
            delivery_note_id=delivery_note.id,
        )

    # Invoice-linked delivery note products are copied from the sale.
    # They cannot be manually edited.
    if delivery_note.invoice:

        if request.method == 'POST':

            form = DeliveryNoteForm(
                request.POST,
                instance=delivery_note,
                business=business,
            )

            if form.is_valid():

                # Prevent changing the original invoice.
                if form.cleaned_data.get('invoice') != delivery_note.invoice:
                    form.add_error(
                        'invoice',
                        'The linked invoice cannot be changed.'
                    )

                else:
                    form.save()

                    messages.success(
                        request,
                        'Delivery note updated successfully.'
                    )

                    return redirect(
                        'delivery_note_detail',
                        delivery_note_id=delivery_note.id,
                    )

        else:
            form = DeliveryNoteForm(
                instance=delivery_note,
                business=business,
            )

        formset = None

    # Standalone delivery notes allow editing their product items.
    else:

        if request.method == 'POST':

            form = DeliveryNoteForm(
                request.POST,
                instance=delivery_note,
                business=business,
            )

            formset = DeliveryNoteItemFormSet(
                request.POST,
                instance=delivery_note,
                business=business,
            )

            if form.is_valid() and formset.is_valid():

                if form.cleaned_data.get('invoice'):
                    form.add_error(
                        'invoice',
                        'A standalone delivery note cannot be linked '
                        'to an invoice during editing.'
                    )

                else:
                    form.save()
                    formset.save()

                    messages.success(
                        request,
                        'Delivery note updated successfully.'
                    )

                    return redirect(
                        'delivery_note_detail',
                        delivery_note_id=delivery_note.id,
                    )

        else:
            form = DeliveryNoteForm(
                instance=delivery_note,
                business=business,
            )

            formset = DeliveryNoteItemFormSet(
                instance=delivery_note,
                business=business,
            )

    return render(
        request,
        'delivery_notes/delivery_note_form.html',
        {
            'form': form,
            'formset': formset,
            'delivery_note': delivery_note,
            'is_edit': True,
        }
    )



@login_required
def delivery_note_list(request):

    business = request.user.userprofile.business

    delivery_notes = (
        DeliveryNote.objects
        .filter(business=business)
        .select_related(
            'customer',
            'location',
            'invoice',
            'created_by',
        )
        .order_by('-created_at')
    )

    return render(
        request,
        'delivery_notes/delivery_note_list.html',
        {
            'delivery_notes': delivery_notes,
        }
    )


@login_required
def delivery_note_detail(request, delivery_note_id):

    business = request.user.userprofile.business

    delivery_note = get_object_or_404(
        DeliveryNote.objects.select_related(
            'business',
            'customer',
            'invoice',
            'location',
            'created_by',
        ).prefetch_related(
            'items__product',
        ),
        id=delivery_note_id,
        business=business,
    )

    return render(
        request,
        'delivery_notes/delivery_note_detail.html',
        {
            'delivery_note': delivery_note,
        }
    )


@login_required
def invoices_for_customer(request, customer_id):
    business = request.user.userprofile.business

    invoices = Invoice.objects.filter(
        business=business,
        customer_id=customer_id,
        customer__business=business,
        status='issued',
    ).select_related(
        'sale__location'
    ).order_by('-created_at')

    invoice_data = [
        {
            'id': invoice.id,
            'invoice_number': invoice.invoice_number,
            'location_id': invoice.sale.location_id,
            'location_name': invoice.sale.location.name,
        }
        for invoice in invoices
    ]

    return JsonResponse(invoice_data, safe=False)


@login_required
def products_for_location(request, location_id):
    business = request.user.userprofile.business

    location = get_object_or_404(
        Location,
        id=location_id,
        business=business,
        is_active=True,
    )

    stock_records = (
        Stock.objects
        .filter(
            business=business,
            location=location,
            quantity__gt=0,
            product__is_active=True,
        )
        .select_related('product')
        .order_by('product__name')
    )

    products = [
        {
            'id': record.product.id,
            'name': record.product.name,
            'sku': record.product.sku,
            'quantity': str(record.quantity),
        }
        for record in stock_records
    ]

    return JsonResponse(products, safe=False)


@login_required
@require_POST
def delivery_note_dispatch(request, delivery_note_id):

    business = request.user.userprofile.business

    delivery_note = get_object_or_404(
        DeliveryNote,
        id=delivery_note_id,
        business=business,
    )

    try:
        dispatch_delivery_note(
            delivery_note=delivery_note,
            user=request.user,
        )

        messages.success(
            request,
            'Delivery note dispatched successfully.'
        )

    except ValueError as error:
        messages.error(request, str(error))

    return redirect(
        'delivery_note_detail',
        delivery_note_id=delivery_note.id,
    )



@login_required
@require_POST
def delivery_note_confirm(request, delivery_note_id):
    business = request.user.userprofile.business

    delivery_note = get_object_or_404(
        DeliveryNote,
        id=delivery_note_id,
        business=business,
    )

    received_by = request.POST.get('received_by', '')

    try:
        confirm_delivery_note(
            delivery_note=delivery_note,
            received_by=received_by,
        )

        messages.success(
            request,
            'Delivery confirmed successfully.',
        )

    except ValueError as error:
        messages.error(request, str(error))

    return redirect(
        'delivery_note_detail',
        delivery_note_id=delivery_note.id,
    )



@login_required
@require_POST
def delivery_note_cancel(request, delivery_note_id):
    business = request.user.userprofile.business

    delivery_note = get_object_or_404(
        DeliveryNote,
        id=delivery_note_id,
        business=business,
    )

    reason = request.POST.get('cancellation_reason', '')

    try:
        cancel_delivery_note(
            delivery_note=delivery_note,
            user=request.user,
            reason=reason,
        )

        messages.success(
            request,
            'Delivery note cancelled successfully.'
        )

    except ValueError as error:
        messages.error(request, str(error))

    return redirect(
        'delivery_note_detail',
        delivery_note_id=delivery_note.id,
    )

