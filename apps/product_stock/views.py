import csv
import io
import mimetypes
from urllib.parse import urlencode

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, F, ProtectedError, Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404

from .forms import CategoryForm, ProductForm
from django.utils.dateparse import parse_date

from decimal import Decimal, InvalidOperation

from django.utils import timezone

from .models import Category, Product, ProductPriceHistory, Purchase, StockMovement
from .services import StockError, create_purchase, post_movement
from .stock_forms import PurchaseForm, StockInForm, StockOutForm
from django.db.models import Count, F, ProtectedError, Q, Sum


IMPORT_FIELDS = [
    ('name', 'Product Name', True), ('sku', 'SKU', True),
    ('barcode', 'Barcode', False), ('hsn_code', 'HSN Code', False),
    ('gst_rate', 'GST Rate', False), ('unit', 'Unit', False),
    ('mrp', 'MRP', True), ('selling_price', 'Selling Price', True),
    ('purchase_price', 'Purchase Price', True),
    ('reorder_level', 'Reorder Level', False), ('category', 'Category', True),
]
EXPECTED = [f[0] for f in IMPORT_FIELDS]
REQUIRED = [f[0] for f in IMPORT_FIELDS if f[2]]
FIELD_LABEL = {k: label for k, label, _ in IMPORT_FIELDS}
MAX_IMPORT_MB = 5
MAX_IMPORT_ROWS = 2000

LABEL_SIZES = {
    'small': ('50mm', '25mm', 'Small (50 x 25 mm)'),
    'medium': ('70mm', '35mm', 'Medium (70 x 35 mm)'),
    'large': ('100mm', '50mm', 'Large (100 x 50 mm)'),
}


# ---------- Category ----------
def _category_rows(qs):
    """Flat ordered list of categories with product totals (incl. sub-categories)."""
    own = dict(Product.objects.values_list('category_id').annotate(n=Count('id')))
    kids = {}
    for pid, cid in Category.objects.filter(parent__isnull=False).values_list('parent_id', 'pk'):
        kids.setdefault(pid, []).append(cid)
    rows = list(qs)
    for c in rows:
        sub = [k for k in kids.get(c.pk, []) if k != c.pk]
        c.product_total = own.get(c.pk, 0) + sum(own.get(k, 0) for k in sub)
        c.child_total = len(sub)
    rows.sort(key=lambda c: ((c.parent.name if c.parent_id else c.name).lower(),
                             c.parent_id is not None, c.name.lower()))
    return rows

def _category_tree(q='', status='', level=''):
    """Main category -> sub-category -> products, flattened with connector guides."""
    ql = q.lower()
    cats = list(Category.objects.select_related('parent'))
    prods = {}
    for p in Product.objects.select_related('category').order_by('name', 'pk'):
        prods.setdefault(p.category_id, []).append(p)
    subs = {}
    for c in cats:
        if c.parent_id and c.parent_id != c.pk:
            subs.setdefault(c.parent_id, []).append(c)

    seen = set()

    def build(c, typ):
        seen.add(c.pk)
        kids = [build(s, 'sub') for s in sorted(subs.get(c.pk, []), key=lambda x: x.name.lower())
                if s.pk not in seen]
        kids += [{'kind': 'product', 'type': 'product', 'obj': p, 'children': []}
                 for p in prods.get(c.pk, [])]
        n = {'kind': 'category', 'type': typ, 'obj': c, 'children': kids}
        n['nsubs'] = sum(1 for k in kids if k['kind'] == 'category')
        n['nprods'] = sum(1 for k in kids if k['kind'] == 'product')
        n['count'] = n['nprods'] + sum(k['count'] for k in kids if k['kind'] == 'category')
        return n

    mains = sorted((c for c in cats if not c.parent_id or c.parent_id == c.pk),
                   key=lambda x: x.name.lower())
    roots = [build(c, 'main') for c in mains]
    roots += [build(c, 'main') for c in cats if c.pk not in seen]  # safety for bad legacy data

    def hit(n):
        o = n['obj']
        if q:
            ok = ql in o.name.lower()
            if n['kind'] == 'product':
                ok = ok or ql in o.sku.lower() or ql in (o.barcode or '').lower()
            if not ok:
                return False
        if status and o.is_active != (status == 'active'):
            return False
        if level and n['type'] != level:
            return False
        return True

    def mark(n, anc_hit):
        h = hit(n)
        child_any = False
        for ch in n['children']:
            if mark(ch, anc_hit or (h and not level and not status)):
                child_any = True
        n['show'] = h or child_any or anc_hit
        return n['show']

    rows = []

    def flat(n, lvl, anc, is_last, pkey):
        o = n['obj']
        key = ('c' if n['kind'] == 'category' else 'p') + str(o.pk)
        guides = ((['blank' if a else 'line' for a in anc] + ['elbow' if is_last else 'tee'])
                  if lvl else [])
        if n['kind'] == 'product':
            sub, parent, count, price = f'{o.unit} • {o.sku}', o.category.name, None, o.selling_price
        else:
            if n['type'] == 'main':
                sub = f"{n['nsubs']} sub-categories"
                if n['nprods']:
                    sub += f" • {n['nprods']} products"
            else:
                sub = f"{n['nprods']} products"
            parent = o.parent.name if o.parent_id and o.parent_id != o.pk else None
            count, price = n['count'], None
        vis = [c for c in n['children'] if c['show']]
        rows.append({'kind': n['kind'], 'type': n['type'], 'obj': o, 'name': o.name,
                     'subtext': sub, 'parent_name': parent, 'count': count, 'price': price,
                     'active': o.is_active, 'level': lvl, 'guides': guides,
                     'key': key, 'parent': pkey, 'expandable': bool(vis)})
        for i, ch in enumerate(vis):
            flat(ch, lvl + 1, anc + ([is_last] if lvl else []), i == len(vis) - 1, key)

    for r in roots:
        mark(r, False)
    vis = [r for r in roots if r['show']]
    for i, r in enumerate(vis):
        flat(r, 0, [], i == len(vis) - 1, '')
    return rows


def category_list(request):
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    level = request.GET.get('level', '')
    return render(request, 'product_stock/category_list.html', {
        'rows': _category_tree(q, status, level),
        'q': q, 'status': status, 'level': level,
        'collapsed': not (q or status or level),   # collapsed by default, expanded when filtering
        'total_categories': Category.objects.count(),
        'total_products': Product.objects.count(),
    })




def category_form(request, pk=None):
    category = get_object_or_404(Category, pk=pk) if pk else None
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Category saved.')
        return redirect('product_stock:category_list')
    return render(request, 'product_stock/category_form.html', {'form': form, 'obj': category})


def category_delete(request, pk):
    c = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        if c.children.exclude(pk=c.pk).exists():
            messages.error(request, 'Cannot delete: this category has sub-categories. Move or delete them first.')
        elif c.products.exists():
            messages.error(request, 'Cannot delete: products are linked to this category. Move them or mark it Inactive.')
        else:
            try:
                c.delete()
                messages.success(request, 'Category deleted.')
            except ProtectedError:
                messages.error(request, 'Cannot delete: this category is in use.')
    return redirect('product_stock:category_list')


# ---------- Product ----------
def product_list(request):
    q = request.GET.get('q', '').strip()
    cat = request.GET.get('category', '')
    status = request.GET.get('status', '')
    low = request.GET.get('low', '')
    if not cat.isdigit():
        cat = ''

    products = Product.objects.select_related('category').order_by('name', 'pk')
    if q:
        products = products.filter(
            Q(name__icontains=q) | Q(sku__icontains=q) | Q(barcode__icontains=q)
        )
    if cat:
        products = products.filter(Q(category_id=cat) | Q(category__parent_id=cat))
    if status == 'active':
        products = products.filter(is_active=True)
    elif status == 'inactive':
        products = products.filter(is_active=False)
    if low:
        products = products.filter(stock__lte=F('reorder_level'))

    keep = {k: v for k, v in (('q', q), ('category', cat), ('status', status), ('low', low)) if v}

    paginator = Paginator(products, 50)
    page_obj = paginator.get_page(request.GET.get('page'))
    rows = list(page_obj)
    for p in rows:
        p.badge = p.category_id % 6   # different colour per category
        p.low = p.stock <= p.reorder_level
    pages = [{'n': n, 'is_page': isinstance(n, int)}
             for n in paginator.get_elided_page_range(page_obj.number, on_each_side=1, on_ends=1)]

    return render(request, 'product_stock/product_list.html', {
        'rows': rows, 'page_obj': page_obj, 'pages': pages, 'total': paginator.count,
        'q': q, 'cat': cat, 'status': status, 'low': low,
        'qs': urlencode(keep),
        'categories': _category_rows(Category.objects.select_related('parent')),
    })


def product_form(request, pk=None):
    product = get_object_or_404(Product, pk=pk) if pk else None
    old = Product.objects.get(pk=pk) if pk else None
    old_sell = old.selling_price if old else None
    old_buy = old.purchase_price if old else None

    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        if old and (old_sell != saved.selling_price or old_buy != saved.purchase_price):
            ProductPriceHistory.objects.create(
                product=saved,
                old_selling_price=old_sell,
                new_selling_price=saved.selling_price,
                old_purchase_price=old_buy,
                new_purchase_price=saved.purchase_price,
            )
        if saved.selling_price < saved.purchase_price:
            messages.warning(request, 'Warning: selling price is below purchase price.')
        messages.success(request, 'Product saved.')
        return redirect('product_stock:product_detail', pk=saved.pk)
    return render(request, 'product_stock/product_form.html', {'form': form, 'obj': product})


def product_detail(request, pk):
    product = get_object_or_404(Product.objects.select_related('category'), pk=pk)
    return render(request, 'product_stock/product_detail.html', {
        'p': product,
        'history': product.price_history.order_by('-changed_at'),
        'is_low': product.stock <= product.reorder_level,
    })


def product_delete(request, pk):
    p = get_object_or_404(Product, pk=pk)
    nxt = request.POST.get('next', '')
    back = nxt if nxt.startswith('/') and not nxt.startswith('//') else None
    if request.method == 'POST':
        try:
            p.delete()
            messages.success(request, 'Product deleted.')
            return redirect(back or 'product_stock:product_list')
        except ProtectedError:
            messages.error(request, 'Cannot delete: this product has stock history. Mark it Inactive instead.')
            return redirect(back) if back else redirect('product_stock:product_detail', pk=pk)
    return redirect('product_stock:product_detail', pk=pk)


def product_image(request, pk):
    p = get_object_or_404(Product, pk=pk)
    if not p.image:
        raise Http404
    try:
        return FileResponse(
            p.image.open('rb'),
            content_type=mimetypes.guess_type(p.image.name)[0] or 'application/octet-stream')
    except FileNotFoundError:
        raise Http404


# ---------- Bulk import ----------
def _norm(s):
    return ''.join(ch for ch in str(s).lower() if ch.isalnum())


def _read_table(upload):
    """Return (headers, rows) as plain strings from a CSV / XLSX upload."""
    if upload.size > MAX_IMPORT_MB * 1024 * 1024:
        raise ValueError(f'File is larger than {MAX_IMPORT_MB} MB.')
    name = upload.name.lower()
    if name.endswith('.csv'):
        raw = upload.read()
        try:
            text = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            text = raw.decode('cp1252')
        data = list(csv.reader(io.StringIO(text)))
    elif name.endswith('.xlsx'):
        from openpyxl import load_workbook
        ws = load_workbook(upload, read_only=True, data_only=True).active
        data = [['' if c is None else str(c) for c in r] for r in ws.iter_rows(values_only=True)]
    else:
        raise ValueError('Upload a .csv or .xlsx file.')

    data = [[str(c).strip() for c in r] for r in data if any(str(c).strip() for c in r)]
    if not data:
        raise ValueError('The file is empty.')
    headers, rows = data[0], data[1:]
    if not rows:
        raise ValueError('No data rows found.')
    if len(rows) > MAX_IMPORT_ROWS:
        raise ValueError(f'Too many rows (max {MAX_IMPORT_ROWS}).')
    width = len(headers)
    rows = [(r + [''] * width)[:width] for r in rows]
    return headers, rows


def _auto_map(headers):
    names = {'gst': 'gst_rate', 'hsn': 'hsn_code'}
    for key, label, _ in IMPORT_FIELDS:
        names[_norm(key)] = key
        names[_norm(label)] = key
    mapping, used = {}, set()
    for i, h in enumerate(headers):
        k = names.get(_norm(h))
        if k and k not in used:
            mapping[i] = k
            used.add(k)
    return mapping


def _mapping_from_post(post, n):
    valid = set(EXPECTED)
    out = {}
    for i in range(n):
        v = post.get(f'map_{i}', '')
        if v in valid:
            out[i] = v
    return out


def _find_category(text):
    text = (text or '').strip()
    if not text:
        return None, 'Category is required'
    for sep in ('›', '>'):
        if sep in text:
            parent, name = [t.strip() for t in text.split(sep, 1)]
            c = Category.objects.filter(name__iexact=name, parent__name__iexact=parent).first()
            return (c, None) if c else (None, f"Category '{text}' not found")
    qs = Category.objects.filter(name__iexact=text)
    n = qs.count()
    if n == 1:
        return qs.first(), None
    if n == 0:
        return None, f"Category '{text}' not found"
    return None, f"Category '{text}' is ambiguous. Use 'Parent › {text}'"


def _process_rows(rows, mapping, save):
    """Validate rows (and save the valid ones when save=True). Returns (valid, errors)."""
    idx = {field: i for i, field in mapping.items()}
    errors, valid = [], 0
    seen_sku, seen_bar, cats = set(), set(), {}

    for n, row in enumerate(rows, start=2):  # row 1 = header
        def get(f):
            return row[idx[f]].strip() if f in idx else ''

        sku, barcode, ctext = get('sku'), get('barcode'), get('category')
        if ctext not in cats:
            cats[ctext] = _find_category(ctext)
        cat, cerr = cats[ctext]
        if cerr:
            errors.append({'row': n, 'sku': sku, 'msg': cerr})
            continue
        if sku and sku in seen_sku:
            errors.append({'row': n, 'sku': sku, 'msg': 'Duplicate SKU in file'})
            continue
        if barcode and barcode in seen_bar:
            errors.append({'row': n, 'sku': sku, 'msg': 'Duplicate barcode in file'})
            continue

        data = {f: get(f) for f in EXPECTED}
        data.update(category=cat.pk, is_active='on')
        data['gst_rate'] = data['gst_rate'] or 0
        data['unit'] = data['unit'] or 'pcs'
        data['reorder_level'] = data['reorder_level'] or 0

        form = ProductForm(data)
        if form.is_valid():
            if save:
                form.save()
            valid += 1
            seen_sku.add(sku)
            if barcode:
                seen_bar.add(barcode)
        else:
            msg = '; '.join(f"{f}: {' '.join(e)}" for f, e in form.errors.items())
            errors.append({'row': n, 'sku': sku, 'msg': msg})
    return valid, errors


def product_import(request):
    sess = request.session
    action = request.POST.get('action', '') if request.method == 'POST' else ''
    if action == 'clear':
        sess.pop('ps_import', None)
        return redirect('product_stock:product_import')

    error = None
    state = sess.get('ps_import')

    if action == 'upload':
        state = None
        upload = request.FILES.get('file')
        if not upload:
            error = 'Choose a file first.'
        else:
            try:
                headers, rows = _read_table(upload)
            except ImportError:
                error = 'Excel support needs openpyxl (pip install openpyxl). CSV works without it.'
            except Exception as e:
                error = f'Could not read file: {e}'
            else:
                state = {'name': upload.name, 'size': upload.size, 'headers': headers,
                         'rows': rows,
                         'map': {str(i): k for i, k in _auto_map(headers).items()}}
        if state:
            sess['ps_import'] = state
        else:
            sess.pop('ps_import', None)

    ctx = {
        'fields': [{'key': k, 'label': l, 'required': r} for k, l, r in IMPORT_FIELDS],
        'error': error, 'state': None, 'result': None, 'step': 1,
    }

    if state:
        headers, rows = state['headers'], state['rows']
        if action in ('validate', 'import'):
            mapping = _mapping_from_post(request.POST, len(headers))
        else:
            mapping = {int(i): k for i, k in state.get('map', {}).items()}
        state['map'] = {str(i): k for i, k in mapping.items()}
        sess['ps_import'] = state

        mapped = list(mapping.values())
        missing = [l for k, l, req in IMPORT_FIELDS if req and k not in mapped]
        dupes = [FIELD_LABEL[k] for k in sorted(set(mapped)) if mapped.count(k) > 1]
        problems = bool(missing or dupes)

        if action == 'import' and not problems:
            valid, errors = _process_rows(rows, mapping, save=True)
            sess.pop('ps_import', None)
            failed = len(errors)
            ctx['result'] = {
                'total': len(rows), 'imported': valid, 'failed': failed,
                'status': 'failed' if not valid else ('partial' if failed else 'completed'),
            }
            ctx['step'] = 4
        else:
            valid, errors = (0, [])
            if not problems:
                valid, errors = _process_rows(rows, mapping, save=False)
            cols = []
            for i, h in enumerate(headers):
                sample = next((r[i] for r in rows if r[i]), '')
                cols.append({'i': i, 'header': h or f'Column {i + 1}',
                             'sel': mapping.get(i, ''), 'sample': sample[:30],
                             'req': mapping.get(i, '') in REQUIRED})
            ctx.update({
                'state': state, 'cols': cols, 'missing': missing, 'dupes': dupes,
                'problems': problems, 'total': len(rows), 'valid': valid,
                'error_count': len(errors), 'errors': errors[:200],
                'more_errors': max(len(errors) - 200, 0),
                'can_import': (not problems and valid > 0),
                'step': 2 if problems else 3,
            })

    return render(request, 'product_stock/product_import.html', ctx)


def product_import_template(request):
    resp = HttpResponse(content_type='text/csv')
    resp['Content-Disposition'] = 'attachment; filename="product_import_template.csv"'
    csv.writer(resp).writerow(EXPECTED)
    return resp


# ---------- Barcode labels ----------
def barcode_labels(request):
    products = Product.objects.filter(is_active=True).order_by('name')
    sizes = [(k, v[2]) for k, v in LABEL_SIZES.items()]

    if request.method == 'POST':
        ids = request.POST.getlist('products')
        size = request.POST.get('size', 'medium')
        try:
            copies = max(1, min(int(request.POST.get('copies', 1)), 100))
        except ValueError:
            copies = 1
        include_price = request.POST.get('include_price') == 'on'

        selected = list(Product.objects.filter(pk__in=ids))
        if not selected:
            messages.error(request, 'Select at least one product.')
        else:
            for p in selected:
                if not p.barcode:  # generate for products without barcode
                    p.barcode = f"2{p.pk:011d}"
                    p.save(update_fields=['barcode'])
            labels = [p for p in selected for _ in range(copies)]
            w, h, _ = LABEL_SIZES.get(size, LABEL_SIZES['medium'])
            return render(request, 'product_stock/barcode_sheet.html', {
                'labels': labels, 'w': w, 'h': h, 'include_price': include_price,
            })

    return render(request, 'product_stock/barcode_labels.html', {
        'products': products, 'sizes': sizes,
    })

# ---------- Stock ----------
def _paginate(request, qs, per_page):
    paginator = Paginator(qs, per_page)
    page_obj = paginator.get_page(request.GET.get('page'))
    pages = [{'n': n, 'is_page': isinstance(n, int)}
             for n in paginator.get_elided_page_range(page_obj.number, on_each_side=1, on_ends=1)]
    return page_obj, pages, paginator.count


def _stock_state(p):
    if p.stock <= 0:
        return 'out'
    if p.stock <= p.reorder_level:
        return 'low'
    return 'ok'


def _initial_product(request):
    pid = request.GET.get('product', '')
    return {'product': pid} if pid.isdigit() else {}


def stock_overview(request):
    q = request.GET.get('q', '').strip()
    state = request.GET.get('state', '')

    prods = list(Product.objects.values_list('stock', 'reorder_level'))
    total_products = len(prods)
    n_out = sum(1 for s, _ in prods if s <= 0)
    n_low = sum(1 for s, r in prods if 0 < s <= r)
    n_ok = total_products - n_out - n_low

    agg = StockMovement.objects.aggregate(
        ins=Sum('quantity', filter=Q(quantity__gt=0)),
        outs=Sum('quantity', filter=Q(quantity__lt=0)),
    )
    pct_ok = round(n_ok * 100 / total_products) if total_products else 0
    pct_low_end = round((n_ok + n_low) * 100 / total_products) if total_products else 0

    products = Product.objects.select_related('category').order_by('name', 'pk')
    if q:
        products = products.filter(
            Q(name__icontains=q) | Q(sku__icontains=q) | Q(barcode__icontains=q))
    if state == 'out':
        products = products.filter(stock__lte=0)
    elif state == 'low':
        products = products.filter(stock__gt=0, stock__lte=F('reorder_level'))
    elif state == 'ok':
        products = products.filter(stock__gt=F('reorder_level'))

    page_obj, pages, total = _paginate(request, products, 10)
    rows = list(page_obj)
    for p in rows:
        p.state = _stock_state(p)

    return render(request, 'product_stock/stock_overview.html', {
        'stats': {
            'products': total_products,
            'stock_in': agg['ins'] or 0,
            'stock_out': -(agg['outs'] or 0),
            'current': sum(s for s, _ in prods if s > 0),
        },
        'donut': {'ok': n_ok, 'low': n_low, 'out': n_out,
                  'a': pct_ok, 'b': pct_low_end, 'total': total_products},
        'rows': rows, 'page_obj': page_obj, 'pages': pages, 'total': total,
        'q': q, 'state': state,
        'qs': urlencode({k: v for k, v in (('q', q), ('state', state)) if v}),
        'recent': StockMovement.objects.select_related('product').order_by('-created_at', '-pk')[:6],
    })


def stock_in(request):
    form = StockInForm(request.POST or None, initial=_initial_product(request))
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        try:
            m = post_movement(d['product'].pk, 'IN', d['quantity'],
                              d['reason'] or 'Stock in', d['reference'])
        except StockError as e:
            form.add_error(None, str(e))
        else:
            messages.success(request, f"Stock added: {d['product'].name} now has {m.balance_after} {d['product'].unit}.")
            return redirect('product_stock:stock_overview')
    return render(request, 'product_stock/stock_in.html', {'form': form})


def stock_out(request):
    form = StockOutForm(request.POST or None, initial=_initial_product(request))
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        reason = d['reason'] + (f": {d['note']}" if d['note'] else '')
        try:
            m = post_movement(d['product'].pk, d['action'], d['quantity'], reason, d['reference'])
        except StockError as e:
            form.add_error(None, str(e))
        else:
            word = 'adjusted' if d['action'] == 'ADJUST' else 'reduced'
            messages.success(request, f"Stock {word}: {d['product'].name} now has {m.balance_after} {d['product'].unit}.")
            return redirect('product_stock:stock_overview')
    return render(request, 'product_stock/stock_out.html', {'form': form})


def stock_ledger(request):
    q = request.GET.get('q', '').strip()
    mtype = request.GET.get('type', '')
    pid = request.GET.get('product', '')
    raw_from, raw_to = request.GET.get('from', ''), request.GET.get('to', '')
    d_from, d_to = parse_date(raw_from), parse_date(raw_to)

    qs = StockMovement.objects.select_related('product').order_by('-created_at', '-pk')
    focus = Product.objects.filter(pk=pid).first() if pid.isdigit() else None
    if focus:
        qs = qs.filter(product=focus)
    if q:
        qs = qs.filter(Q(product__name__icontains=q) | Q(product__sku__icontains=q)
                       | Q(reference__icontains=q) | Q(reason__icontains=q))
    if mtype in ('IN', 'OUT', 'ADJUST'):
        qs = qs.filter(movement_type=mtype)
    else:
        mtype = ''
    if d_from:
        qs = qs.filter(created_at__date__gte=d_from)
    if d_to:
        qs = qs.filter(created_at__date__lte=d_to)

    agg = qs.aggregate(
        ins=Count('pk', filter=Q(quantity__gt=0)),
        outs=Count('pk', filter=Q(quantity__lt=0)),
        net=Sum('quantity'),
    )
    page_obj, pages, total = _paginate(request, qs, 50)
    keep = urlencode({k: v for k, v in (
        ('q', q), ('type', mtype), ('product', pid if focus else ''),
        ('from', raw_from if d_from else ''), ('to', raw_to if d_to else '')) if v})
    return render(request, 'product_stock/stock_ledger.html', {
        'page_obj': page_obj, 'pages': pages, 'total': total, 'qs': keep,
        'q': q, 'mtype': mtype, 'focus': focus,
        'date_from': raw_from if d_from else '', 'date_to': raw_to if d_to else '',
        'stats': {'total': total, 'ins': agg['ins'] or 0,
                  'outs': agg['outs'] or 0, 'net': agg['net'] or 0},
    })

def low_stock(request):
    q = request.GET.get('q', '').strip()
    base = Product.objects.select_related('category').filter(
        is_active=True, stock__lte=F('reorder_level'))
    out_count = base.filter(stock__lte=0).count()
    low_count = base.filter(stock__gt=0).count()

    products = base.order_by('stock', 'name')
    if q:
        products = products.filter(
            Q(name__icontains=q) | Q(sku__icontains=q) | Q(barcode__icontains=q))

    page_obj, pages, total = _paginate(request, products, 25)
    rows = list(page_obj)
    for p in rows:
        p.state = _stock_state(p)
        p.short = max(p.reorder_level - p.stock, 0)
    return render(request, 'product_stock/low_stock.html', {
        'rows': rows, 'page_obj': page_obj, 'pages': pages, 'total': total,
        'q': q, 'qs': urlencode({'q': q} if q else {}),
        'out_count': out_count, 'low_count': low_count,
    })

# ---------- Purchase ----------
BLANK_ROW = {'product': '', 'qty': '', 'cost': '', 'gst': '', 'error': ''}


def _read_item_rows(post):
    keys = ('product', 'qty', 'cost', 'gst')
    cols = [post.getlist(k) for k in keys]
    rows = []
    for i in range(max(len(c) for c in cols)):
        r = dict(zip(keys, [(c[i].strip() if i < len(c) else '') for c in cols]))
        if any(r.values()):
            rows.append(r)
    return rows


def _clean_items(rows, pmap):
    items, errors, seen = [], [], set()
    for r in rows:
        err, item = '', None
        p = pmap.get(int(r['product'])) if r['product'].isdigit() else None
        if not p:
            err = 'Select a product.'
        else:
            try:
                qty = int(r['qty'])
                cost = Decimal(r['cost'])
                gst = Decimal(r['gst'] or '0')
            except (ValueError, InvalidOperation):
                err = 'Enter valid numbers.'
            else:
                if not (cost.is_finite() and gst.is_finite()):
                    err = 'Enter valid numbers.'
                elif qty < 1 or qty > 100000:
                    err = 'Quantity must be between 1 and 100000.'
                elif cost < 0 or cost > 1000000:
                    err = 'Cost must be between 0 and 1000000.'
                elif not 0 <= gst <= 100:
                    err = 'GST must be between 0 and 100.'
                elif p.pk in seen:
                    err = 'This product is already added. Combine it into one row.'
                else:
                    seen.add(p.pk)
                    item = {'product': p, 'quantity': qty,
                            'unit_cost': cost.quantize(Decimal('0.01')),
                            'gst_rate': gst.quantize(Decimal('0.01'))}
        errors.append(err)
        if item:
            items.append(item)
    return items, errors


def purchase_list(request):
    q = request.GET.get('q', '').strip()
    raw_from, raw_to = request.GET.get('from', ''), request.GET.get('to', '')
    d_from, d_to = parse_date(raw_from), parse_date(raw_to)

    qs = Purchase.objects.annotate(n_items=Count('items')).order_by('-date', '-pk')
    if q:
        qs = qs.filter(Q(purchase_no__icontains=q) | Q(supplier_name__icontains=q)
                       | Q(invoice_no__icontains=q))
    if d_from:
        qs = qs.filter(date__gte=d_from)
    if d_to:
        qs = qs.filter(date__lte=d_to)

    page_obj, pages, total = _paginate(request, qs, 25)
    keep = urlencode({k: v for k, v in (
        ('q', q), ('from', raw_from if d_from else ''), ('to', raw_to if d_to else '')) if v})
    return render(request, 'product_stock/purchase_list.html', {
        'page_obj': page_obj, 'pages': pages, 'total': total, 'qs': keep, 'q': q,
        'date_from': raw_from if d_from else '', 'date_to': raw_to if d_to else '',
        'has_filter': bool(d_from or d_to),
    })


def purchase_form(request):
    products = list(Product.objects.filter(is_active=True).order_by('name'))
    form = PurchaseForm(request.POST or None, initial={'date': timezone.localdate()})
    rows = []
    if request.method == 'POST':
        rows = _read_item_rows(request.POST)
        items, errors = _clean_items(rows, {p.pk: p for p in products})
        rows = [dict(r, error=e) for r, e in zip(rows, errors)]
        if form.is_valid():
            if not rows:
                form.add_error(None, 'Add at least one item.')
            elif any(errors):
                form.add_error(None, 'Please fix the items marked below.')
            else:
                d = form.cleaned_data
                try:
                    purchase = create_purchase(d['supplier_name'], d['invoice_no'],
                                               d['date'], d['notes'], items)
                except StockError as e:
                    form.add_error(None, str(e))
                else:
                    messages.success(request, f'Purchase {purchase.purchase_no} saved and stock updated.')
                    return redirect('product_stock:purchase_detail', pk=purchase.pk)
    suppliers = (Purchase.objects.order_by('supplier_name')
                 .values_list('supplier_name', flat=True).distinct())
    return render(request, 'product_stock/purchase_form.html', {
        'form': form, 'products': products, 'rows': rows or [dict(BLANK_ROW)],
        'blank': dict(BLANK_ROW), 'suppliers': suppliers,
    })


def purchase_detail(request, pk):
    pu = get_object_or_404(Purchase, pk=pk)
    items = list(pu.items.select_related('product'))
    tax = {}
    for it in items:
        t = tax.setdefault(it.gst_rate, {'rate': it.gst_rate, 'taxable': Decimal('0'), 'gst': Decimal('0')})
        t['taxable'] += it.subtotal
        t['gst'] += it.gst_amount
    moves = (StockMovement.objects.filter(movement_type='IN', reference=pu.purchase_no)
             .select_related('product').order_by('pk'))
    return render(request, 'product_stock/purchase_detail.html', {
        'pu': pu, 'items': items, 'moves': moves,
        'tax_rows': sorted(tax.values(), key=lambda t: t['rate']),
        'total_qty': sum(it.quantity for it in items),
    })