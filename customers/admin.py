
from django.contrib import admin
from .models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'customer_type',
        'business',
        'phone',
        'email',
        'is_active',
        'created_at',
    )

    list_filter = (
        'customer_type',
        'is_active',
        'created_at',
    )

    search_fields = (
        'name',
        'phone',
        'email',
        'business__name',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )
