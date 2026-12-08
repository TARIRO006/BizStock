
from django import forms
from .models import Business


class BusinessSettingsForm(forms.ModelForm):

    class Meta:
        model = Business

        fields = [
            'name',
            'business_type',
            'email',
            'phone',
            'address',
            'logo',
            'currency',
            'default_vat_enabled',
            'vat_rate',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter business name',
            }),

            'business_type': forms.Select(attrs={
                'class': 'form-control',
            }),

            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter business email',
            }),

            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter phone number',
            }),

            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter business address',
            }),

            'currency': forms.Select(attrs={
                'class': 'form-control',
            }),

            'default_vat_enabled': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),

            'vat_rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'max': '100',
            }),
        }

    def clean_vat_rate(self):
        vat_rate = self.cleaned_data['vat_rate']

        if vat_rate < 0 or vat_rate > 100:
            raise forms.ValidationError(
                'VAT rate must be between 0 and 100.'
            )

        return vat_rate
