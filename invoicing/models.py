from django.db import models
from django.conf import settings
from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Sum



class Invoice(models.Model):

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('issued', 'Issued'),
        ('cancelled', 'Cancelled'),
    ]

    business = models.ForeignKey('businesses.Business', on_delete=models.CASCADE, related_name='invoices')
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT, related_name='invoices')
    sale = models.OneToOneField('inventory.Sale', on_delete=models.PROTECT, related_name='invoice')
    invoice_number = models.CharField(max_length=50)
    issue_date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    charge_vat = models.BooleanField(default=False)
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=16.50)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    vat_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_invoices')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.UniqueConstraint(
                fields=['business', 'invoice_number'],
                name='unique_invoice_number_per_business'
            )
        ]

    @property
    def total_paid(self):
        return self.payments.filter(
            is_reversed=False
    ).aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')


    @property
    def outstanding_balance(self):
        return self.total_amount - self.total_paid  

    @property
    def payment_status(self):
        if self.total_paid >= self.total_amount:
            return 'paid'

        if self.total_paid > Decimal('0.00'):
            return 'partially_paid'

        return 'unpaid'  

    def __str__(self):
        return self.invoice_number


class Payment(models.Model):

    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('bank', 'Bank Transfer'),
        ('mobile_money', 'Mobile Money'),
        ('card', 'Card'),
        ('other', 'Other'),
    ]

    receipt_number = models.CharField(
    max_length=20,
    unique=True,
    blank=True,
    null=True,
    editable=False
    )

    business = models.ForeignKey(
        'businesses.Business',
        on_delete=models.CASCADE,
        related_name='payments'
    )

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='payments'
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    payment_date = models.DateField()

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS,
        default='cash'
    )

    reference = models.CharField(
        max_length=100,
        blank=True
    )

    notes = models.TextField(blank=True)

    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='received_payments'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    is_reversed = models.BooleanField(default=False)

    reversed_at = models.DateTimeField(null=True, blank=True)

    reversal_reason = models.TextField(blank=True)

    reversed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reversed_payments')


    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if not self.receipt_number:
            self.receipt_number = f'RCP-{self.pk:05d}'
            super().save(update_fields=['receipt_number'])

    class Meta:
        ordering = ['-payment_date', '-created_at']

    def __str__(self):
        return f"Payment for {self.invoice.invoice_number}"


