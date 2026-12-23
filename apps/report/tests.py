import csv
import io
from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.product_stock.models import Category, Product
from apps.product_stock.services import create_purchase, post_movement


@override_settings(ROOT_URLCONF='apps.product_stock.test_urls')
class ReportTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(name='Grocery')
        self.rice = Product.objects.create(name='Rice', sku='RC1', mrp=60, selling_price=55,
                                           purchase_price=40, category=cat, reorder_level=5)
        self.salt = Product.objects.create(name='Salt', sku='SL1', mrp=20, selling_price=18,
                                           purchase_price=10, category=cat, reorder_level=5)
        post_movement(self.rice.pk, 'IN', 3)   # 3 <= reorder 5 -> low stock
        create_purchase('ABC Traders', 'INV-1', timezone.localdate(), '', [
            {'product': self.salt, 'quantity': 10,
             'unit_cost': Decimal('10.00'), 'gst_rate': Decimal('5.00')}])

    def _summary(self, r):
        return {s['label']: s['value'] for s in r.context['summary']}

    def test_hub_opens(self):
        self.assertEqual(self.client.get(reverse('report:report_hub')).status_code, 200)

    def test_unknown_report_is_404(self):
        self.assertEqual(self.client.get(reverse('report:report_view', args=['nope'])).status_code, 404)

    def test_stock_report_numbers(self):
        s = self._summary(self.client.get(reverse('report:report_view', args=['stock'])))
        self.assertEqual(s['Total Products'], 2)
        self.assertEqual(s['Units in Stock'], 13)
        self.assertEqual(s['Stock Value'], Decimal('220.00'))   # 3x40 + 10x10
        self.assertEqual(s['Low Stock'], 1)
        self.assertEqual(s['Out of Stock'], 0)

    def test_purchase_report_matches_purchase(self):
        s = self._summary(self.client.get(reverse('report:report_view', args=['purchase'])))
        self.assertEqual(s['Purchases'], 1)
        self.assertEqual(s['Total'], Decimal('105.00'))          # 100 + 5% GST

    def test_purchase_date_range_filters(self):
        r = self.client.get(reverse('report:report_view', args=['purchase']),
                            {'from': '2020-01-01', 'to': '2020-01-31'})
        self.assertEqual(r.context['total'], 0)

    def test_bad_dates_do_not_crash(self):
        r = self.client.get(reverse('report:report_view', args=['purchase']),
                            {'from': '2026-13-45', 'to': 'abc'})
        self.assertEqual(r.status_code, 200)

    def test_csv_export(self):
        r = self.client.get(reverse('report:report_export', args=['stock']), {'format': 'csv'})
        self.assertEqual(r['Content-Type'].split(';')[0], 'text/csv')
        rows = list(csv.reader(io.StringIO(r.content.decode('utf-8-sig'))))
        self.assertEqual(rows[0][0], 'Product')
        self.assertEqual(len(rows), 3)

    def test_csv_blocks_formula_injection(self):
        Product.objects.create(name='=1+1', sku='X1', mrp=1, selling_price=1,
                               purchase_price=1, category=self.rice.category)
        r = self.client.get(reverse('report:report_export', args=['stock']), {'format': 'csv'})
        self.assertIn("'=1+1", r.content.decode('utf-8-sig'))

    def test_pdf_goes_to_print_view(self):
        r = self.client.get(reverse('report:report_export', args=['stock']), {'format': 'pdf'})
        self.assertEqual(r.status_code, 302)
        self.assertIn('print=1', r['Location'])

    def test_report_templates_are_standalone(self):
        from pathlib import Path
        folder = Path(__file__).parent / 'templates' / 'report'
        for f in folder.glob('*.html'):
            self.assertNotIn('product_stock/', f.read_text(encoding='utf-8'), f.name)