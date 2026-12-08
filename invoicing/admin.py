from django.contrib import admin
from .models import Invoice, Payment


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):

    list_display = (
        'invoice_number',
        'customer',
        'business',
        'sale',
        'issue_date',
        'due_date',
        'status',
    )

    list_filter = (
        'status',
        'issue_date',
        'business',
    )

    search_fields = (
        'invoice_number',
        'customer__name',
        'business__name',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        'invoice',
        'business',
        'amount',
        'payment_date',
        'payment_method',
        'received_by',
    )

    list_filter = (
        'payment_method',
        'payment_date',
        'business',
    )

    search_fields = (
        'invoice__invoice_number',
        'invoice__customer__name',
        'reference',
    )

    readonly_fields = (
        'created_at',
    )