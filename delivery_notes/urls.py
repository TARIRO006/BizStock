
from django.urls import path

from . import views


urlpatterns = [
    path('', views.delivery_note_list, name='delivery_note_list'),
    path('create/', views.delivery_note_create, name='delivery_note_create'),
    path('invoices-for-customer/<int:customer_id>/', views.invoices_for_customer, name='invoices_for_customer',),
    path('<int:delivery_note_id>/edit/', views.delivery_note_edit, name='delivery_note_edit',),
    path('<int:delivery_note_id>/cancel/', views.delivery_note_cancel, name='delivery_note_cancel',),
    path('<int:delivery_note_id>/', views.delivery_note_detail, name='delivery_note_detail'),
    path('<int:delivery_note_id>/confirm/', views.delivery_note_confirm, name='delivery_note_confirm',),
    path('products-for-location/<int:location_id>/', views.products_for_location, name='products_for_location',),
    path('<int:delivery_note_id>/dispatch/', views.delivery_note_dispatch,name='delivery_note_dispatch',),
    
   
]
