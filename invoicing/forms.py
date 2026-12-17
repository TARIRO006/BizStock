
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

    def __init__(self, *args, invoice=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.invoice = invoice

        if self.instance and self.instance.pk:
            self.invoice = self.instance.invoice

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

        if self.instance and self.instance.pk:
            available_balance = (
                self.instance.invoice.outstanding_balance
                + self.instance.amount
            )
        else:
            available_balance = (
                self.invoice.outstanding_balance
            )

        if amount > available_balance:
            raise forms.ValidationError(
                'Payment exceeds the available invoice balance.'
            )

        return amount



class PaymentReversalForm(forms.Form):
    reason = forms.CharField(
        label='Reason for Reversal',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Explain why this payment is being reversed...',
        }),
        required=True,
    )

    def clean_reason(self):
        reason = self.cleaned_data['reason'].strip()

        if not reason:
            raise forms.ValidationError(
                'Please provide a reason for reversing this payment.'
            )

        return reason
