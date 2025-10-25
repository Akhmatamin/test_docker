from django.urls import path, include
from rest_framework import routers
from .views import (
    UserProfileViewSet, AccountViewSet, CurrencyViewSet,
    RegisterView, CustomLoginView, LogoutView,
    TransactionListAPIView, TransactionDetailAPIView, TransactionCreateAPIView,
    StatsView, TrendStatsView,
    CategoryListAPIView, CategoryDetailAPIView,
)

router = routers.DefaultRouter()
router.register(r"user", UserProfileViewSet, basename="users")
router.register(r"account", AccountViewSet, basename="account")
router.register(r"currency", CurrencyViewSet, basename="currency")

urlpatterns = [
    path("", include(router.urls)),
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", CustomLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),

    path("transaction/", TransactionListAPIView.as_view(), name="transaction-list"),
    path("transaction/<int:pk>/", TransactionDetailAPIView.as_view(), name="transaction-detail"),
    path("transaction/create/", TransactionCreateAPIView.as_view(), name="transaction-create"),

    path("stats/", StatsView.as_view(), name="stats"),
    path("stats/trend/", TrendStatsView.as_view(), name="stats-trend"),

    path("category/", CategoryListAPIView.as_view(), name="category-list"),
    path("category/<int:pk>/", CategoryDetailAPIView.as_view(), name="category-detail"),
]
