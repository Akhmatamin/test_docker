from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import serializers
from django.db.models import Sum
from .models import UserProfile, Currency, Account, Category, Transaction



class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ["username", "password", "first_name", "last_name"]
        extra_kwargs = {"password": {"write_only": True}}

    def create(self, validated_data):
        user = UserProfile.objects.create_user(**validated_data)
        return user



class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    def validate(self, data):
        user = authenticate(**data)
        if user and user.is_active:
            return user
        raise serializers.ValidationError("Incorrect username or password")
    def to_representation(self, instance):
        refresh = RefreshToken.for_user(instance)
        return {
            "user": {
                "username": instance.username,
                "email": instance.email,
            },
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }



class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ("id", "username", "first_name", "last_name", "email", "age", "profile_image")



class AccountSerializer(serializers.ModelSerializer):
    total_income = serializers.SerializerMethodField()
    total_expense = serializers.SerializerMethodField()
    user = serializers.HiddenField(default=serializers.CurrentUserDefault())
    class Meta:
        model = Account
        fields = ["user", "name", "currency", "balance", "total_income", "total_expense"]
        read_only_fields = ["balance", "total_income", "total_expense"]

    def get_total_income(self, obj):
        return obj.get_total_income()

    def get_total_expense(self, obj):
        return obj.get_total_expense()



class AccountSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ["name"]



class CurrencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = ["symbol"]



class CurrencyDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = "__all__"



class CategoryListSerializer(serializers.ModelSerializer):
    total_amount = serializers.SerializerMethodField()
    class Meta:
        model = Category
        fields = ["name", "icon", "total_amount", "type", "account"]

    def validate(self, attrs):
        request = self.context.get("request")
        account = attrs.get("account")
        if request and account and account.user != request.user:
            raise serializers.ValidationError("Not your account")
        return attrs

    def get_total_amount(self, obj):
        return obj.transactions.aggregate(Sum("amount"))["amount__sum"] or 0



class CategoryDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"

    def validate(self, attrs):
        request = self.context.get("request")
        account = attrs.get("account") or self.instance.account
        if request and account and account.user != request.user:
            raise serializers.ValidationError("Not your account")
        return attrs



class TransactionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = "__all__"
        read_only_fields = ("currency",)

    def validate(self, attrs):
        request = self.context.get("request")
        account = attrs.get("account")
        category = attrs.get("category")

        if account.user != request.user:
            raise serializers.ValidationError("Not your account")
        if category.account_id != account.id:
            raise serializers.ValidationError("Category does not belong to account")

        attrs["currency"] = account.currency
        # Если хочешь жёстко связать валюту транзакции с валютой счета, раскомментируй:
        # if currency != account.currency:
        #     raise serializers.ValidationError("Currency must match account currency")
        return attrs



class TransactionListSerializer(serializers.ModelSerializer):
    account = AccountSimpleSerializer(read_only=True)
    category = CategoryListSerializer(read_only=True)
    currency = CurrencySerializer(read_only=True)

    class Meta:
        model = Transaction
        fields = ["id", "account", "category", "amount", "currency"]



class TransactionDetailListSerializer(serializers.ModelSerializer):
    account = AccountSimpleSerializer(read_only=True)
    category = CategoryListSerializer(read_only=True)
    currency = CurrencySerializer(read_only=True)

    class Meta:
        model = Transaction
        fields = ["id", "account", "category", "amount", "currency", "description", "transaction_date"]
