import django_filters
from .models import Transaction, Account

class TransactionFilter(django_filters.FilterSet):
    start_date = django_filters.DateFilter(field_name="transaction_date", lookup_expr="gte")
    end_date = django_filters.DateFilter(field_name="transaction_date", lookup_expr="lte")
    account = django_filters.ModelChoiceFilter(field_name="account", queryset=Account.objects.all())

    class Meta:
        model = Transaction
        fields = ["start_date", "end_date", "account"]
