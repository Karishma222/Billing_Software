from django import forms

from .models import Product

OUT_REASONS = [('Damage', 'Damage'), ('Expiry', 'Expiry'),
               ('Correction', 'Correction'), ('Other', 'Other')]
ACTIONS = [('OUT', 'Stock Out'), ('ADJUST', 'Adjustment (set counted stock)')]


class _ProductForm(forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.none(), empty_label='Select product…')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        f = self.fields['product']
        f.queryset = Product.objects.filter(is_active=True).order_by('name')
        f.label_from_instance = lambda p: f'{p.name} ({p.sku}) — stock {p.stock} {p.unit}'


class StockInForm(_ProductForm):
    quantity = forms.IntegerField(min_value=1)
    reference = forms.CharField(max_length=100, required=False)
    reason = forms.CharField(max_length=200, required=False)


class StockOutForm(_ProductForm):
    action = forms.ChoiceField(choices=ACTIONS)
    quantity = forms.IntegerField(min_value=0)
    reason = forms.ChoiceField(choices=OUT_REASONS)
    note = forms.CharField(max_length=150, required=False)
    reference = forms.CharField(max_length=100, required=False)

    def clean(self):
        data = super().clean()
        if data.get('action') == 'OUT' and data.get('quantity') is not None and data['quantity'] < 1:
            self.add_error('quantity', 'Enter at least 1 for Stock Out.')
        return data

class PurchaseForm(forms.Form):
    supplier_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={
        'list': 'suppliers', 'autocomplete': 'off',
        'placeholder': 'Select or type supplier…', 'data-i18n-ph': ''}))
    invoice_no = forms.CharField(max_length=60, required=False, widget=forms.TextInput(attrs={
        'placeholder': 'Enter Invoice Number', 'data-i18n-ph': ''}))
    date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'))
    notes = forms.CharField(max_length=300, required=False, widget=forms.TextInput(attrs={
        'placeholder': 'Optional note', 'data-i18n-ph': ''}))