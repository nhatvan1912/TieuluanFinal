from django.urls import path
from . import views

urlpatterns = [
    # Admin
    path('admin', views.ReviewAdminListView.as_view(), name='review-admin-list'),
    # User's own reviews
    path('my', views.ReviewMyListView.as_view(), name='review-my-list'),
    # Product reviews (public)
    path('product/<int:product_id>/summary', views.ReviewSummaryView.as_view(), name='review-summary'),
    path('product/<int:product_id>/', views.ReviewListByProductView.as_view(), name='review-by-product'),
    # Reply to review (staff/admin)
    path('<int:review_id>/reply', views.ReviewReplyView.as_view(), name='review-reply'),
    # CRUD
    path('<int:pk>/', views.ReviewDetailView.as_view(), name='review-detail'),
    path('', views.ReviewCreateView.as_view(), name='review-create'),
]
