from django.urls import path
from . import views

app_name = 'report'

urlpatterns = [
    path('', views.report_hub, name='report_hub'),
    path('view/', views.report_view, name='report_view'),
]