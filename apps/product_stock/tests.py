
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse

from .forms import CategoryForm
from .models import Category, Product, StockMovement
from .services import StockError, post_movement
from decimal import Decimal

from .models import Category, Product, Purchase, StockMovement
from .services import StockError, create_purchase, post_movement

@override_settings(ROOT_URLCONF='apps.product_stock.test_urls')
class CategoryTests(TestCase):
    def setUp(self):
        self.beauty = Category.objects.create(name='Beauty')
        self.hair = Category.objects.create(name='Hair Care', parent=self.beauty)
        Product.objects.create(name='Serum A', sku='S1', mrp=1, selling_price=1,
                               purchase_price=1, category=self.hair)

    def test_parent_dropdown_only_main(self):
        self.assertEqual(list(CategoryForm().fields['parent'].queryset), [self.beauty])

    def test_self_parent_blocked(self):
        f = CategoryForm({'name': 'Beauty', 'parent': self.beauty.pk, 'is_active': 'on'},
                         instance=self.beauty)
        self.assertFalse(f.is_valid())

    def test_third_level_blocked(self):
        with self.assertRaises(ValidationError):
            Category(name='X', parent=self.hair).full_clean()

    def test_duplicate_same_parent_blocked(self):
        f = CategoryForm({'name': 'hair care', 'parent': self.beauty.pk, 'is_active': 'on'})
        self.assertFalse(f.is_valid())

    def test_same_name_other_parent_ok(self):
        g = Category.objects.create(name='Groceries')
        f = CategoryForm({'name': 'Hair Care', 'parent': g.pk, 'is_active': 'on'})
        self.assertTrue(f.is_valid())

    def test_delete_blocked_with_children_or_products(self):
        for c in (self.beauty, self.hair):
            self.client.post(reverse('product_stock:category_delete', args=[c.pk]))
            self.assertTrue(Category.objects.filter(pk=c.pk).exists())

    def test_delete_empty_ok(self):
        e = Category.objects.create(name='Empty')
        self.client.post(reverse('product_stock:category_delete', args=[e.pk]))
        self.assertFalse(Category.objects.filter(pk=e.pk).exists())

    def test_counts_include_children(self):
        r = self.client.get(reverse('product_stock:category_list'))
        totals = {x['name']: x['count'] for x in r.context['rows'] if x['kind'] == 'category'}
        self.assertEqual(totals, {'Beauty': 1, 'Hair Care': 1})

    def test_parent_filter_includes_sub_category_products(self):
        r = self.client.get(reverse('product_stock:product_list'), {'category': self.beauty.pk})
        self.assertContains(r, 'Serum A')


@override_settings(ROOT_URLCONF='apps.product_stock.test_urls')
class StockTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(name='Grocery')
        self.p = Product.objects.create(name='Sugar', sku='SG1', mrp=50, selling_price=45,
                                        purchase_price=40, category=cat, reorder_level=5)

    def test_stock_in_updates_stock_and_ledger(self):
        post_movement(self.p.pk, 'IN', 10, 'Purchase', 'PO-1')
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 10)
        m = StockMovement.objects.get()
        self.assertEqual((m.movement_type, m.quantity, m.balance_after), ('IN', 10, 10))

    def test_cannot_go_negative(self):
        with self.assertRaises(StockError):
            post_movement(self.p.pk, 'OUT', 1, 'Damage')
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_adjust_sets_counted_stock(self):
        post_movement(self.p.pk, 'IN', 10)
        post_movement(self.p.pk, 'ADJUST', 7, 'Correction')
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 7)
        self.assertEqual(StockMovement.objects.get(movement_type='ADJUST').quantity, -3)

    def test_low_stock_page_lists_product(self):
        r = self.client.get(reverse('product_stock:low_stock'))
        self.assertContains(r, 'Sugar')

    def test_stock_pages_open(self):
        for name in ('stock_overview', 'stock_in', 'stock_out', 'stock_ledger'):
            self.assertEqual(self.client.get(reverse('product_stock:' + name)).status_code, 200)
# Create your tests here.

@override_settings(ROOT_URLCONF='apps.product_stock.test_urls')
class PurchaseTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(name='Grocery')
        self.p = Product.objects.create(name='Rice', sku='RC1', mrp=60, selling_price=55,
                                        purchase_price=40, category=cat)

    def _items(self, qty=10):
        return [{'product': self.p, 'quantity': qty,
                 'unit_cost': Decimal('40.00'), 'gst_rate': Decimal('5.00')}]

    def test_purchase_increases_stock_and_ledger(self):
        pu = create_purchase('ABC Traders', 'INV-1', '2026-12-15', '', self._items(10))
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 10)
        self.assertEqual((pu.subtotal, pu.gst_amount, pu.total),
                         (Decimal('400.00'), Decimal('20.00'), Decimal('420.00')))
        m = StockMovement.objects.get()
        self.assertEqual((m.movement_type, m.reference, m.balance_after), ('IN', pu.purchase_no, 10))

    def test_failure_rolls_everything_back(self):
        with self.assertRaises(StockError):
            create_purchase('ABC Traders', '', '2026-12-15', '', self._items(0))
        self.assertEqual(Purchase.objects.count(), 0)
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 0)

    def test_purchase_form_saves_and_redirects(self):
        r = self.client.post(reverse('product_stock:purchase_add'), {
            'supplier_name': 'ABC Traders', 'invoice_no': 'INV-9', 'date': '2026-12-15', 'notes': '',
            'product': [self.p.pk], 'qty': ['5'], 'cost': ['40'], 'gst': ['5']})
        pu = Purchase.objects.get()
        self.assertRedirects(r, reverse('product_stock:purchase_detail', args=[pu.pk]))
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock, 5)

    def test_form_rejects_bad_item(self):
        r = self.client.post(reverse('product_stock:purchase_add'), {
            'supplier_name': 'ABC', 'date': '2026-12-15',
            'product': [self.p.pk], 'qty': ['0'], 'cost': ['40'], 'gst': ['5']})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Purchase.objects.count(), 0)

    def test_pages_open(self):
        pu = create_purchase('ABC', '', '2026-12-15', '', self._items(3))
        for url in (reverse('product_stock:purchase_list'), reverse('product_stock:purchase_add'),
                    reverse('product_stock:purchase_detail', args=[pu.pk])):
            self.assertEqual(self.client.get(url).status_code, 200)
