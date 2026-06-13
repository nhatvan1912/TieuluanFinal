from django.urls import path
from . import views

urlpatterns = [
    path('categories', views.CategoryListView.as_view(), name='category-list'),
    path('<int:pk>/check-stock', views.StockCheckView.as_view(), name='stock-check'),
    path('<int:pk>/deduct-stock', views.StockDeductView.as_view(), name='product-deduct-stock'),
    path('bulk-deduct-stock', views.BulkDeductStockView.as_view(), name='product-bulk-deduct-stock'),
    path('bulk-restore-stock', views.BulkRestoreStockView.as_view(), name='product-bulk-restore-stock'),
    path('<int:pk>/restore-stock', views.StockRestoreView.as_view(), name='product-restore-stock'),
    path('<int:pk>/', views.ProductDetailView.as_view(), name='product-detail'),
    path('', views.ProductListView.as_view(), name='product-list'),
]
