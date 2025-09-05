from django import forms
from .models import Transaction, JournalEntry, Account, Customer, Invoice, InvoiceItem, GlobalSettings, Note

class TransactionForm(forms.Form):
    date = forms.DateField()
    description = forms.CharField(max_length=255)
    debit_account = forms.ModelChoiceField(queryset=Account.objects.none())
    credit_account = forms.ModelChoiceField(queryset=Account.objects.none())
    amount = forms.DecimalField(max_digits=10, decimal_places=2)
    cash_flow_category = forms.ChoiceField(choices=Transaction.CASH_FLOW_CATEGORIES, required=False)

    def __init__(self, *args, **kwargs):
        business = kwargs.pop('business', None)
        super().__init__(*args, **kwargs)
        if business:
            self.fields['debit_account'].queryset = Account.objects.filter(business=business)
            self.fields['credit_account'].queryset = Account.objects.filter(business=business)


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['name', 'email', 'phone']


class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ['customer', 'date', 'due_date']

    def __init__(self, *args, **kwargs):
        business = kwargs.pop('business', None)
        super().__init__(*args, **kwargs)
        if business:
            self.fields['customer'].queryset = Customer.objects.filter(business=business)


class InvoiceItemForm(forms.ModelForm):
    class Meta:
        model = InvoiceItem
        fields = ['description', 'quantity', 'unit_price']


class GlobalSettingsForm(forms.ModelForm):
    class Meta:
        model = GlobalSettings
        fields = ['currency']


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ['title', 'content', 'order']
