from django.urls import path
from . import views

urlpatterns = [
    path('add', views.CartAddView.as_view(), name='cart-add'),
    path('remove', views.CartRemoveView.as_view(), name='cart-remove'),
    path('clear', views.CartClearView.as_view(), name='cart-clear'),
    path('update', views.CartUpdateView.as_view(), name='cart-update'),
    path('', views.CartView.as_view(), name='cart-view'),
]
