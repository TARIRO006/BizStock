from django.urls import path
from . import views

urlpatterns = [
    path('sales/<int:sale_id>/create/', views.invoice_create, name='invoice_create'),
    path('<int:invoice_id>/', views.invoice_detail, name='invoice_detail'),
    path('<int:invoice_id>/issue/', views.invoice_issue, name='invoice_issue'),
    path('<int:invoice_id>/edit/', views.invoice_edit, name='invoice_edit'),
    path('<int:invoice_id>/delete/', views.invoice_delete, name='invoice_delete'),
    path('<int:invoice_id>/payments/create/', views.payment_create, name='payment_create'),
    path('payments/<int:payment_id>/edit/', views.payment_edit, name='payment_edit'),
    path('payments/<int:payment_id>/reverse/', views.payment_reverse, name='payment_reverse'),
    path('payments/<int:payment_id>/receipt/', views.payment_receipt, name='payment_receipt'),
]