from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('product-stock/', include('apps.product_stock.urls')),
    path('reports/', include('apps.report.urls')),
]