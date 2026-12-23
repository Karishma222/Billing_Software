from django.urls import path
from . import views

app_name = 'product_stock'

urlpatterns = [
    path('categories/', views.category_list, name='category_list'),
    path('categories/add/', views.category_form, name='category_add'),
    path('categories/<int:pk>/edit/', views.category_form, name='category_edit'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),

    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.product_form, name='product_add'),
    path('products/<int:pk>/', views.product_detail, name='product_detail'),
    path('products/<int:pk>/edit/', views.product_form, name='product_edit'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),
    path('products/<int:pk>/image/', views.product_image, name='product_image'),
    path('products/import/', views.product_import, name='product_import'),
    path('products/import/template/', views.product_import_template, name='product_import_template'),
    path('products/barcodes/', views.barcode_labels, name='barcode_labels'),

    path('stock/', views.stock_overview, name='stock_overview'),
    path('stock/in/', views.stock_in, name='stock_in'),
    path('stock/out/', views.stock_out, name='stock_out'),
    path('stock/ledger/', views.stock_ledger, name='stock_ledger'),
    path('stock/low/', views.low_stock, name='low_stock'),

    path('purchases/', views.purchase_list, name='purchase_list'),
    path('purchases/add/', views.purchase_form, name='purchase_add'),
    path('purchases/<int:pk>/', views.purchase_detail, name='purchase_detail'),
]