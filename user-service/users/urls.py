from django.urls import path
from . import views

urlpatterns = [
    path('auth/register', views.RegisterView.as_view(), name='register'),
    path('auth/login', views.LoginView.as_view(), name='login'),
    path('auth/verify', views.TokenVerifyView.as_view(), name='verify'),
    path('profile/me', views.ProfileView.as_view(), name='profile'),
    path('vendors/', views.PublicVendorListView.as_view(), name='vendor-list'),
    path('vendors/<int:pk>/', views.PublicVendorDetailView.as_view(), name='vendor-detail'),
    path('<int:pk>/role', views.UserRoleUpdateView.as_view(), name='user-role-update'),
    path('<int:pk>/', views.UserDetailView.as_view(), name='user-detail'),
    path('', views.UserListView.as_view(), name='user-list'),
]
