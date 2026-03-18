from django import forms
from .models import Payroll

class PayrollUpdateForm(forms.ModelForm):
    class Meta:
        model = Payroll
        fields = ['allowances', 'deductions', 'remarks']
        widgets = {
            'allowances': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00'}),
            'deductions': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00'}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter adjustment details...'}),
        }
