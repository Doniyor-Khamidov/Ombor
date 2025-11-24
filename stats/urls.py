from django.urls import path
from .views import *

urlpatterns = [
    path('sales/', SalesView.as_view(), name='sales'),
    path('sales/<int:pk>/update/', SaleUpdateView.as_view(), name='sale-update'),
    path('sales/<int:pk>/delete/', SaleDeleteView.as_view(), name='sale-delete'),
    path('imports/', ImportProductView.as_view(), name='imports'),
    path('imports/<int:pk>/update/', ImportProductUpdateView.as_view(), name='import_update'),
    path('imports/<int:pk>/delete/', ImportProductDeleteView.as_view(), name='import_delete'),
    path('client-debt-payments/', PayDebtsView.as_view(), name='pay-debts'),
]
