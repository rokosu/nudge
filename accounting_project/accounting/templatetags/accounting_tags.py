from django import template
from ..models import GlobalSettings, Business
from django.contrib.auth.models import User

register = template.Library()

@register.simple_tag(takes_context=True)
def currency_symbol(context):
    user = context['user']
    if user.is_authenticated:
        try:
            business = Business.objects.get(owner=user)
            settings = GlobalSettings.objects.get(business=business)
            if settings.currency == 'NGN':
                return '₦'
            elif settings.currency == 'USD':
                return '$'
            elif settings.currency == 'EUR':
                return '€'
            elif settings.currency == 'GBP':
                return '£'
        except (Business.DoesNotExist, GlobalSettings.DoesNotExist):
            return '₦' # Default to Naira
    return ''
