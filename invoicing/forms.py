
from django import forms
from .models import Invoice, Payment


class InvoiceForm(forms.ModelForm):

    class Meta:
        model = Invoice

        fields = [
            'charge_vat',
            'vat_rate',
            'due_date',
            'notes',
        ]

        widgets = {
            'charge_vat': forms.CheckboxInput(
                attrs={'class': 'form-check-input'}
            ),

            'vat_rate': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'min': '0',
                    'max': '100',
                }
            ),

            'due_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                }
            ),

            'notes': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Optional invoice notes',
                }
            ),
        }

    def clean_vat_rate(self):
        vat_rate = self.cleaned_data['vat_rate']

        if vat_rate < 0 or vat_rate > 100:
            raise forms.ValidationError(
                'VAT rate must be between 0 and 100.'
            )

        return vat_rate


class PaymentForm(forms.ModelForm):

    class Meta:
        model = Payment

        fields = [
            'amount',
            'payment_date',
            'payment_method',
            'reference',
            'notes',
        ]

        widgets = {
            'amount': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'min': '0.01',
                    'placeholder': 'Enter payment amount',
                }
            ),

            'payment_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                }
            ),

            'payment_method': forms.Select(
                attrs={'class': 'form-control'}
            ),

            'reference': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Optional transaction reference',
                }
            ),

            'notes': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Optional payment notes',
                }
            ),
        }

    def clean_amount(self):
        amount = self.cleaned_data['amount']

        if amount <= 0:
            raise forms.ValidationError(
                'Payment amount must be greater than zero.'
            )

        return amount
