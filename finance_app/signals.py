from django.db import models
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Transaction

def update_account_balance(account):
    income = account.transactions.filter(category__type="INCOME").aggregate(total=models.Sum("amount"))["total"] or 0
    expense = account.transactions.filter(category__type="EXPENSE").aggregate(total=models.Sum("amount"))["total"] or 0
    account.balance = income - expense
    account.save(update_fields=["balance"])

@receiver(post_save, sender=Transaction)
def update_balance_on_save(sender, instance, **kwargs):
    update_account_balance(instance.account)

@receiver(post_delete, sender=Transaction)
def update_balance_on_delete(sender, instance, **kwargs):
    update_account_balance(instance.account)
