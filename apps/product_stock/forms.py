from django import forms
from django.core.files.uploadedfile import UploadedFile
from django.db.models import Q

from .models import Category, Product

MAX_IMAGE_MB = 2
IMAGE_EXTS = ('.jpg', '.jpeg', '.png', '.webp', '.gif')


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'parent', 'is_active']
        labels = {
            'name': 'Category name',
            'parent': 'Parent category',
            'is_active': 'Status',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].widget.attrs.update(
            {'placeholder': 'Enter category name…', 'data-i18n-ph': ''})

        f = self.fields['parent']
        qs = Category.objects.filter(parent__isnull=True).filter(
            Q(is_active=True) | Q(pk=self.instance.parent_id))
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
            if self.instance.children.exclude(pk=self.instance.pk).exists():
                f.disabled = True
                f.help_text = 'Has sub-categories, so it stays a main category.'
        f.queryset = qs
        f.empty_label = 'Select parent category (optional)'


class ProductForm(forms.ModelForm):
    remove_image = forms.BooleanField(required=False, label='Remove image')

    class Meta:
        model = Product
        fields = [
            'name', 'sku', 'barcode', 'hsn_code', 'gst_rate', 'unit',
            'mrp', 'selling_price', 'purchase_price', 'reorder_level',
            'category', 'is_active', 'image',
        ]
        labels = {
            'name': 'Product name', 'sku': 'SKU', 'barcode': 'Barcode',
            'hsn_code': 'HSN code', 'gst_rate': 'GST rate', 'unit': 'Unit',
            'mrp': 'MRP', 'selling_price': 'Selling price',
            'purchase_price': 'Purchase price', 'reorder_level': 'Reorder level',
            'category': 'Category', 'is_active': 'Status', 'image': 'Product image',
        }
        widgets = {'image': forms.FileInput(attrs={'accept': 'image/*'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        f = self.fields['category']
        f.queryset = Category.objects.select_related('parent').filter(
            Q(is_active=True) | Q(pk=self.instance.category_id)
        ).order_by('name')
        f.label_from_instance = lambda c: c.full_name
        if not self.instance.pk:
            del self.fields['remove_image']

    def clean_image(self):
        f = self.cleaned_data.get('image')
        if isinstance(f, UploadedFile):
            if not f.name.lower().endswith(IMAGE_EXTS):
                raise forms.ValidationError('Upload a JPG, PNG, WEBP or GIF image.')
            if f.size > MAX_IMAGE_MB * 1024 * 1024:
                raise forms.ValidationError(f'Image must be under {MAX_IMAGE_MB} MB.')
        return f

    def clean_gst_rate(self):
        v = self.cleaned_data['gst_rate']
        if v < 0 or v > 100:
            raise forms.ValidationError('GST rate must be between 0 and 100.')
        return v

    def clean(self):
        data = super().clean()
        for f in ('mrp', 'selling_price', 'purchase_price'):
            if data.get(f) is not None and data[f] < 0:
                self.add_error(f, 'Price cannot be negative.')
        return data

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self.cleaned_data.get('remove_image') and 'image' not in self.changed_data and obj.image:
            obj.image.delete(save=False)
            obj.image = ''
        if commit:
            obj.save()
        return obj