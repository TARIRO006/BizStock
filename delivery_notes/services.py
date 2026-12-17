
from django.db import transaction
from django.utils import timezone

from delivery_notes.models import DeliveryNote
from shops.services import create_stock_movement


@transaction.atomic
def dispatch_delivery_note(*, delivery_note, user):
    """
    Dispatch a draft delivery note.

    Standalone delivery notes deduct stock.
    Invoice-linked delivery notes do not deduct stock again.
    """

    # Lock the delivery note to prevent duplicate dispatches.
    delivery_note = (
        DeliveryNote.objects
        .select_for_update()
        .select_related('business', 'invoice')
        .get(
            id=delivery_note.id,
            business=delivery_note.business,
        )
    )

    if delivery_note.status != 'draft':
        raise ValueError(
            'Only draft delivery notes can be dispatched.'
        )

    items = list(
        delivery_note.items.select_related('product').all()
    )

    if not items:
        raise ValueError(
            'A delivery note must contain at least one product.'
        )

    # Standalone deliveries deduct stock.
    if delivery_note.invoice is None:

        for item in items:
            create_stock_movement(
                business=delivery_note.business,
                product=item.product,
                location=delivery_note.location,
                movement_type='delivery',
                quantity=item.quantity,
                user=user,
                reference=delivery_note.delivery_number,
                notes='Stock deducted when delivery note was dispatched.',
            )

    # Invoice-linked deliveries do not deduct stock again.
    delivery_note.status = 'dispatched'
    delivery_note.dispatched_at = timezone.now()

    if not delivery_note.dispatched_by:
        delivery_note.dispatched_by = (
            user.get_full_name() or user.username
        )

    delivery_note.save(
        update_fields=[
            'status',
            'dispatched_at',
            'dispatched_by',
            'updated_at',
        ]
    )

    return delivery_note



@transaction.atomic
def confirm_delivery_note(*, delivery_note, received_by):
    """
    Confirm that a dispatched delivery note has been received.
    """

    delivery_note = (
        DeliveryNote.objects
        .select_for_update()
        .get(
            id=delivery_note.id,
            business=delivery_note.business,
        )
    )

    if delivery_note.status != 'dispatched':
        raise ValueError(
            'Only dispatched delivery notes can be marked as delivered.'
        )

    received_by = received_by.strip()

    if not received_by:
        raise ValueError(
            'Please provide the name of the person who received the delivery.'
        )

    delivery_note.status = 'delivered'
    delivery_note.received_by = received_by
    delivery_note.delivered_at = timezone.now()

    delivery_note.save(
        update_fields=[
            'status',
            'received_by',
            'delivered_at',
            'updated_at',
        ]
    )

    return delivery_note



@transaction.atomic
def cancel_delivery_note(*, delivery_note, user, reason):
    delivery_note = (
        DeliveryNote.objects
        .select_for_update()
        .select_related('business', 'invoice', 'location')
        .get(
            id=delivery_note.id,
            business=delivery_note.business,
        )
    )

    if delivery_note.status == 'cancelled':
        raise ValueError('This delivery note has already been cancelled.')

    if delivery_note.status == 'delivered':
        raise ValueError(
            'Delivered delivery notes cannot be cancelled. '
            'A separate returns process is required.'
        )

    if delivery_note.status not in ['draft', 'dispatched']:
        raise ValueError('This delivery note cannot be cancelled.')

    reason = reason.strip()

    if not reason:
        raise ValueError('Please provide a reason for cancellation.')

    # Restore stock only for dispatched standalone delivery notes.
    if (
        delivery_note.status == 'dispatched'
        and delivery_note.invoice is None
    ):
        items = list(
            delivery_note.items.select_related('product').all()
        )

        for item in items:
            create_stock_movement(
                business=delivery_note.business,
                product=item.product,
                location=delivery_note.location,
                movement_type='delivery_return',
                quantity=item.quantity,
                user=user,
                reference=delivery_note.delivery_number,
                notes=f'Delivery cancellation: {reason}',
            )

    delivery_note.status = 'cancelled'
    delivery_note.cancelled_at = timezone.now()
    delivery_note.cancelled_by = user
    delivery_note.cancellation_reason = reason

    delivery_note.save(
        update_fields=[
            'status',
            'cancelled_at',
            'cancelled_by',
            'cancellation_reason',
            'updated_at',
        ]
    )

    return delivery_note
