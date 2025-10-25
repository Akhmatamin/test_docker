from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator
from django.utils.translation import gettext_lazy as _

class UserProfile(AbstractUser):
    age = models.PositiveIntegerField(null=True, blank=True)
    profile_image = models.ImageField(upload_to="profile_images/", null=True, blank=True)
    def __str__(self):
        return self.username

class Currency(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=6, null=True, blank=True, unique=True)
    symbol = models.CharField(max_length=6, null=True, blank=True)
    def __str__(self):
        return f"{self.name} , {self.code}"

class Account(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="accounts")
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE)
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    name = models.CharField(max_length=100, default="Main")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "name"], name="unique_account_per_user")
        ]
        indexes = [
            models.Index(fields=["user"]),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.name} ({self.currency.code})"

    def get_incomes(self):
        return self.transactions.filter(category__type="INCOME")

    def get_expenses(self):
        return self.transactions.filter(category__type="EXPENSE")

    def get_total_income(self):
        return self.get_incomes().aggregate(models.Sum("amount"))["amount__sum"] or 0

    def get_total_expense(self):
        return self.get_expenses().aggregate(models.Sum("amount"))["amount__sum"] or 0

class Category(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="categories")
    TYPE_CHOICES = (
        ("INCOME", _("Income")),
        ("EXPENSE", _("Expense")),
    )
    name = models.CharField(max_length=32)
    type = models.CharField(max_length=32, choices=TYPE_CHOICES)
    icon = models.ImageField(upload_to="icons/", null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["account", "name", "type"], name="uniq_cat_per_account_type_name")
        ]
        indexes = [
            models.Index(fields=["account"]),
            models.Index(fields=["type"]),
        ]

    def __str__(self):
        return f"{self.type} - {self.name}"

class Transaction(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="transactions")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="transactions")
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.001)])
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE, related_name="transactions")
    description = models.CharField(max_length=255, blank=True)
    transaction_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-transaction_date", "-id"]
        indexes = [
            models.Index(fields=["transaction_date"]),
            models.Index(fields=["account"]),
            models.Index(fields=["category"]),
        ]

    def __str__(self):
        return f"{self.account.name}: {self.amount}"
