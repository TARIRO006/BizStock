
from django import forms
from django.forms import inlineformset_factory, BaseInlineFormSet

from .models import DeliveryNote, DeliveryNoteItem


class DeliveryNoteForm(forms.ModelForm):

    class Meta:
        model = DeliveryNote

        fields = [
            'customer',
            'invoice',
            'location',
            'delivery_date',
            'delivery_address',
            'dispatched_by',
            'received_by',
            'notes',
        ]

        widgets = {
            'customer': forms.Select(attrs={
                'class': 'form-control',
            }),

            'invoice': forms.Select(attrs={
                'class': 'form-control',
            }),

            'location': forms.Select(attrs={
                'class': 'form-control',
            }),

            'delivery_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),

            'delivery_address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
            }),

            'dispatched_by': forms.TextInput(attrs={
                'class': 'form-control',
            }),

            'received_by': forms.TextInput(attrs={
                'class': 'form-control',
            }),

            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
            }),
        }

    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.business = business

        if business:
            self.fields['customer'].queryset = (
                self.fields['customer'].queryset.filter(
                    business=business,
                    is_active=True,
                )
            )

            self.fields['invoice'].queryset = (
                self.fields['invoice'].queryset.filter(
                    business=business,
                    status='issued',
                )
            )

            self.fields['location'].queryset = (
                self.fields['location'].queryset.filter(
                    business=business,
                    is_active=True,
                )
            )

    def clean(self):
        cleaned_data = super().clean()

        customer = cleaned_data.get('customer')
        invoice = cleaned_data.get('invoice')
        location = cleaned_data.get('location')

        if invoice:
            if customer and invoice.customer_id != customer.id:
                self.add_error(
                    'invoice',
                    'The selected invoice does not belong to this customer.'
                )

            if invoice.sale.status != 'completed':
                self.add_error(
                    'invoice',
                    'The invoice must be linked to a completed sale.'
                )

            if location and invoice.sale.location_id != location.id:
                self.add_error(
                    'location',
                    'The delivery location must match the location '
                    'recorded on the invoice sale.'
                )

        return cleaned_data



class DeliveryNoteItemForm(forms.ModelForm):

    class Meta:
        model = DeliveryNoteItem

        fields = [
            'product',
            'quantity',
        ]

        widgets = {
            'product': forms.Select(attrs={
                'class': 'form-control',
            }),

            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0.01',
            }),
        }

    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)

        if business:
            self.fields['product'].queryset = (
                self.fields['product'].queryset.filter(
                    business=business,
                    is_active=True,
                )
            )


class BaseDeliveryNoteItemFormSet(BaseInlineFormSet):

    def __init__(self, *args, business=None, **kwargs):
        self.business = business

        super().__init__(*args, **kwargs)

        if business:
            for form in self.forms:
                if 'product' in form.fields:
                    form.fields['product'].queryset = (
                        form.fields['product'].queryset.filter(
                            business=business,
                            is_active=True,
                        )
                    )

            self.empty_form.fields['product'].queryset = (
                self.empty_form.fields['product'].queryset.filter(
                    business=business,
                    is_active=True,
                )
        )

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        active_items = 0

        for form in self.forms:
            if not form.cleaned_data:
                continue

            if form.cleaned_data.get('DELETE'):
                continue

            product = form.cleaned_data.get('product')
            quantity = form.cleaned_data.get('quantity')

            if product and quantity:
                active_items += 1

        if active_items == 0:
            raise forms.ValidationError(
                'A delivery note must contain at least one product.'
            )


DeliveryNoteItemFormSet = inlineformset_factory(
    DeliveryNote,
    DeliveryNoteItem,
    form=DeliveryNoteItemForm,
    formset=BaseDeliveryNoteItemFormSet,
    extra=0,
    can_delete=True,
)