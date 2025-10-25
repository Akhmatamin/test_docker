from .models import *
from modeltranslation.translator import TranslationOptions,register

@register(Currency)
class ProductTranslationOptions(TranslationOptions):
    fields = ('name',)

@register(Account)
class ProductTranslationOptions(TranslationOptions):
    fields = ('name',)

@register(Category)
class ProductTranslationOptions(TranslationOptions):
    fields = ('name',)