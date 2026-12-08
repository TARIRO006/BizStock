from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import models

from invoicing.models import Payment
from .forms import CustomerForm
from .models import Customer
from inventory.models import Sale
from decimal import Decimal


@login_required
def customer_list(request):
    business = request.user.userprofile.business

    customers = Customer.objects.filter(business=business)

    # Search customers
    search_query = request.GET.get('search', '')

    if search_query:
        customers = customers.filter(
            models.Q(name__icontains=search_query) |
            models.Q(phone__icontains=search_query) |
            models.Q(email__icontains=search_query)
        )

    # Filter by customer status
    status_filter = request.GET.get('status', '')

    if status_filter == 'active':
        customers = customers.filter(is_active=True)

    elif status_filter == 'inactive':
        customers = customers.filter(is_active=False)

    total_customers = Customer.objects.filter(
        business=business
    ).count()

    active_customers = Customer.objects.filter(
        business=business,
        is_active=True
    ).count()

    context = {
        'customers': customers,
        'total_customers': total_customers,
        'active_customers': active_customers,
        'search_query': search_query,
        'status_filter': status_filter,
    }

    return render(
        request,
        'customers/customer_list.html',
        context
    )


@login_required
def customer_create(request):

    business = request.user.userprofile.business

    if request.method == 'POST':
        form = CustomerForm(request.POST)

        if form.is_valid():

            customer = form.save(commit=False)
            customer.business = business
            customer.save()

            messages.success(
                request,
                'Customer added successfully!'
            )

            return redirect('customer_list')

    else:
        form = CustomerForm()

    return render(
        request,
        'customers/customer_form.html',
        {'form': form}
    )


@login_required
def customer_edit(request, customer_id):

    business = request.user.userprofile.business

    customer = get_object_or_404(
        Customer,
        id=customer_id,
        business=business
    )

    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Customer updated successfully!'
            )

            return redirect('customer_list')

    else:
        form = CustomerForm(instance=customer)

    return render(
        request,
        'customers/customer_form.html',
        {
            'form': form,
            'customer': customer,
            'is_edit': True,
        }
    )


@login_required
def customer_detail(request, customer_id):

    business = request.user.userprofile.business

    customer = get_object_or_404(
        Customer,
        id=customer_id,
        business=business
    )

    sales = Sale.objects.filter(
        business=business,
        customer=customer
    ).select_related(
        'location'
    ).prefetch_related(
        'items'
    ).order_by('-created_at')

    invoices = customer.invoices.filter(
        business=business,
        status='issued').select_related('sale')

    payments = Payment.objects.filter(
        business=business,
        invoice__customer=customer,
        invoice__status='issued'
    ).select_related('invoice').order_by('-payment_date', '-created_at')

    total_invoiced = Decimal('0.00')
    total_paid = Decimal('0.00')

    for invoice in invoices:
        total_invoiced += invoice.total_amount
        total_paid += invoice.total_paid

    outstanding_balance = total_invoiced - total_paid

    context = {
        'customer': customer,
        'sales': sales,
        'payments': payments,
        'total_invoiced': total_invoiced,
        'total_paid': total_paid,
        'outstanding_balance': outstanding_balance,
    }

    return render(
        request,
        'customers/customer_detail.html',
        context
    )


@login_required
def customer_toggle_status(request, customer_id):
    business = request.user.userprofile.business

    customer = get_object_or_404(
        Customer,
        id=customer_id,
        business=business
    )

    if request.method == 'POST':
        customer.is_active = not customer.is_active
        customer.save()

        if customer.is_active:
            messages.success(
                request,
                'Customer activated successfully!'
            )
        else:
            messages.success(
                request,
                'Customer deactivated successfully!'
            )

    return redirect('customer_detail', customer_id=customer.id)