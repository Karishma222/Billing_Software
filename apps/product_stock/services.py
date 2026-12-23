import uuid
from decimal import Decimal

from django.conf import settings
from django.db import transaction

from .models import Product, Purchase, PurchaseItem, StockMovement


class StockError(Exception):
    """Raised when a stock change is not allowed."""


def post_movement(product_id, movement_type, quantity, reason='', reference=''):
    """Change stock and write the ledger entry in ONE transaction.

    IN / OUT -> quantity is a positive number to add / remove.
    ADJUST   -> quantity is the counted (actual) stock; the difference is posted.
    """
    with transaction.atomic():
        p = Product.objects.select_for_update().get(pk=product_id)
        if movement_type == 'IN':
            delta = quantity
        elif movement_type == 'OUT':
            delta = -quantity
        elif movement_type == 'ADJUST':
            delta = quantity - p.stock
        else:
            raise StockError('Unknown movement type.')

        if movement_type in ('IN', 'OUT') and quantity < 1:
            raise StockError('Quantity must be at least 1.')
        if movement_type == 'ADJUST' and quantity < 0:
            raise StockError('Counted stock cannot be negative.')
        if delta == 0:
            raise StockError('No change: stock is already that quantity.')

        new_balance = p.stock + delta
        if new_balance < 0 and not getattr(settings, 'ALLOW_NEGATIVE_STOCK', False):
            raise StockError(f'Not enough stock. Available: {p.stock}.')

        p.stock = new_balance
        p.save(update_fields=['stock'])
        return StockMovement.objects.create(
            product=p, movement_type=movement_type, quantity=delta,
            reason=reason, reference=reference, balance_after=new_balance,
        )


def create_purchase(supplier_name, invoice_no, date, notes, items):
    """Save a purchase and increase stock for every item in ONE transaction.

    items: list of {'product': Product, 'quantity': int, 'unit_cost': Decimal, 'gst_rate': Decimal}
    """
    if not items:
        raise StockError('Add at least one item.')
    with transaction.atomic():
        purchase = Purchase.objects.create(
            purchase_no='TMP-' + uuid.uuid4().hex[:12],
            supplier_name=supplier_name.strip(), invoice_no=invoice_no.strip(),
            date=date, notes=notes.strip(),
        )
        purchase.purchase_no = f'PUR-{purchase.pk:05d}'
        subtotal = gst_total = Decimal('0')
        for it in items:
            line = PurchaseItem.objects.create(
                purchase=purchase, product=it['product'], quantity=it['quantity'],
                unit_cost=it['unit_cost'], gst_rate=it['gst_rate'],
            )
            subtotal += line.subtotal
            gst_total += line.gst_amount
            post_movement(it['product'].pk, 'IN', it['quantity'],
                          reason='Purchase', reference=purchase.purchase_no)
        purchase.subtotal = subtotal
        purchase.gst_amount = gst_total
        purchase.total = subtotal + gst_total
        purchase.save(update_fields=['purchase_no', 'subtotal', 'gst_amount', 'total'])
    return purchase