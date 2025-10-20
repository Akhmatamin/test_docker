from django.db.models import Sum
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models.functions import TruncDay, TruncWeek, TruncMonth, TruncYear
from datetime import date, timedelta
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework import viewsets, generics, status, permissions

from .filters import TransactionFilter
from .models import UserProfile, Currency, Account, Category, Transaction
from .serializer import (
    UserProfileSerializer, AccountSerializer,
    CategoryListSerializer, CategoryDetailSerializer,
    TransactionListSerializer, CurrencyDetailSerializer,
    TransactionDetailListSerializer, TransactionCreateSerializer,
    LoginSerializer, UserSerializer
)

class RegisterView(generics.CreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class CustomLoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={"request": request})
        try:
            serializer.is_valid(raise_exception=True)
        except Exception:
            return Response({"detail": "Неверные учетные данные"}, status=status.HTTP_401_UNAUTHORIZED)
        user = serializer.validated_data
        return Response(serializer.data, status=status.HTTP_200_OK)

class LogoutView(generics.GenericAPIView):
    def post(self, request, *args, **kwargs):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(status=status.HTTP_205_RESET_CONTENT)
        except Exception:
            return Response(status=status.HTTP_400_BAD_REQUEST)

class UserProfileViewSet(viewsets.ModelViewSet):
    serializer_class = UserProfileSerializer
    def get_queryset(self):
        return UserProfile.objects.filter(id=self.request.user.id)

class AccountViewSet(viewsets.ModelViewSet):
    serializer_class = AccountSerializer
    def get_queryset(self):
        return Account.objects.filter(user=self.request.user).select_related("currency")
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class CategoryListAPIView(generics.ListCreateAPIView):
    serializer_class = CategoryListSerializer
    def get_queryset(self):
        return Category.objects.filter(account__user=self.request.user)
    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx

class CategoryDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CategoryDetailSerializer
    def get_queryset(self):
        return Category.objects.filter(account__user=self.request.user)
    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx

class TransactionListAPIView(generics.ListAPIView):
    serializer_class = TransactionListSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = TransactionFilter
    search_fields = ["description"]
    ordering_fields = ["transaction_date", "amount"]

    def get_queryset(self):
        # защита от утечки кросс-юзерских данных
        qs = (Transaction.objects
              .filter(account__user=self.request.user)
              .select_related("account", "category", "currency"))
        return qs

class TransactionCreateAPIView(generics.CreateAPIView):
    serializer_class = TransactionCreateSerializer
    def get_queryset(self):
        return Transaction.objects.filter(account__user=self.request.user)
    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx

class TransactionDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TransactionDetailListSerializer
    def get_queryset(self):
        return Transaction.objects.filter(account__user=self.request.user).select_related("account", "category", "currency")

class CurrencyViewSet(viewsets.ModelViewSet):
    serializer_class = CurrencyDetailSerializer
    def get_queryset(self):
        # Если валюты общие, можешь оставить .all(). Если приватные — фильтруй.
        return Currency.objects.all()

class StatsView(APIView):
    """
    GET /api/stats/?period=month
    GET /api/stats/?period=custom&start_date=2025-09-01&end_date=2025-09-30
    """
    def get(self, request):
        period = request.query_params.get("period", "month")
        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")

        today = date.today()
        if period == "day":
            start = today
            end = today
        elif period == "week":
            start = today - timedelta(days=today.weekday())
            end = start + timedelta(days=6)
        elif period == "month":
            start = today.replace(day=1)
            next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
            end = next_month - timedelta(days=1)
        elif period == "year":
            start = today.replace(month=1, day=1)
            end = today.replace(month=12, day=31)
        elif period == "custom" and start_date and end_date:
            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)
        else:
            return Response({"error": "Invalid period"}, status=400)

        qs = Transaction.objects.filter(
            account__user=request.user,
            transaction_date__range=[start, end]
        ).select_related("category", "account")

        total = qs.aggregate(total=Sum("amount"))["total"] or 0

        # Считаем по категориям пользователя
        categories = []
        cats = Category.objects.filter(account__user=request.user).select_related("account")
        for cat in cats:
            amount = qs.filter(category=cat).aggregate(Sum("amount"))["amount__sum"] or 0
            percent = round((amount / total * 100), 2) if total > 0 else 0
            categories.append({
                "category": cat.name,
                "type": cat.type,
                "amount": amount,
                "percent": percent,
                "icon": cat.icon.url if cat.icon else None,
            })

        return Response({
            "period": period,
            "start_date": str(start),
            "end_date": str(end),
            "total": total,
            "categories": categories,
        })

class TrendStatsView(APIView):
    """
    GET /api/stats/trend/?period=day&start_date=2025-09-01&end_date=2025-09-30
    GET /api/stats/trend/?period=month
    """
    def get(self, request):
        period = request.query_params.get("period", "day")
        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")

        qs = Transaction.objects.filter(account__user=request.user)

        if start_date and end_date:
            qs = qs.filter(transaction_date__range=[start_date, end_date])

        if period == "day":
            qs = qs.annotate(period=TruncDay("transaction_date"))
        elif period == "week":
            qs = qs.annotate(period=TruncWeek("transaction_date"))
        elif period == "month":
            qs = qs.annotate(period=TruncMonth("transaction_date"))
        elif period == "year":
            qs = qs.annotate(period=TruncYear("transaction_date"))
        else:
            return Response({"error": "Invalid period"}, status=400)

        data = (qs.values("period")
                  .annotate(total=Sum("amount"))
                  .order_by("period"))

        labels = [str(item["period"]) for item in data]
        totals = [float(item["total"]) for item in data]

        return Response({
            "period": period,
            "labels": labels,
            "datasets": [{"label": "Total transactions", "data": totals}]
        })
