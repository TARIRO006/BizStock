from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid
from django.core.validators import MinValueValidator

# Create your models here.

class DeliveryNote(models.Model):

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('dispatched', 'Dispatched'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    business = models.ForeignKey(
        'businesses.Business',
        on_delete=models.CASCADE,
        related_name='delivery_notes'
    )

    customer = models.ForeignKey(
        'customers.Customer',
        on_delete=models.PROTECT,
        related_name='delivery_notes'
    )

    invoice = models.ForeignKey(
        'invoicing.Invoice',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='delivery_notes'
    )

    location = models.ForeignKey(
        'shops.Location',
        on_delete=models.PROTECT,
        related_name='delivery_notes'
    )

    delivery_number = models.CharField(
        max_length=30,
        unique=True,
        blank=True
    )

    delivery_date = models.DateField(default=timezone.localdate)

    delivery_address = models.TextField(blank=True)

    dispatched_by = models.CharField(
        max_length=150,
        blank=True
    )

    received_by = models.CharField(
        max_length=150,
        blank=True
    )

    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_delivery_notes'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    dispatched_at = models.DateTimeField(null=True, blank=True)

    delivered_at = models.DateTimeField(null=True, blank=True)

    cancelled_at = models.DateTimeField(null=True, blank=True)

    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cancelled_delivery_notes',
    )

    cancellation_reason = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        if not self.delivery_number and self.pk is None:

            self.delivery_number = f'TEMP-{uuid.uuid4().hex}'

            super().save(*args, **kwargs)

            # Generate the permanent delivery note number.
            self.delivery_number = (
                f'DN-{timezone.localdate():%Y%m%d}-{self.pk:05d}'
            )

            super().save(update_fields=['delivery_number'])

        else:
            super().save(*args, **kwargs)


    def __str__(self):
        return self.delivery_number or f'Delivery Note #{self.pk}'

    class Meta:
        ordering = ['-created_at']


class DeliveryNoteItem(models.Model):

    delivery_note = models.ForeignKey(
        DeliveryNote,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product = models.ForeignKey(
        'inventory.Product',
        on_delete=models.PROTECT,
        related_name='delivery_note_items'
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )
    
    def __str__(self):
        return f'{self.product.name} - {self.quantity}'
