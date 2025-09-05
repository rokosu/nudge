from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Transaction, Invoice, AuditLog, InvoiceItem
from .middleware import get_current_user

@receiver(post_save, sender=Transaction)
@receiver(post_save, sender=Invoice)
def log_save(sender, instance, created, **kwargs):
    user = get_current_user()
    if user and user.is_authenticated:
        action = 'CREATE' if created else 'UPDATE'
        details = f'{sender.__name__} {instance.id} was {action.lower()}d by {user.username}.'
        AuditLog.objects.create(
            business=instance.business,
            user=user,
            action=action,
            details=details
        )

@receiver(post_delete, sender=Transaction)
@receiver(post_delete, sender=Invoice)
def log_delete(sender, instance, **kwargs):
    user = get_current_user()
    if user and user.is_authenticated:
        details = f'{sender.__name__} {instance.id} was deleted by {user.username}.'
        AuditLog.objects.create(
            business=instance.business,
            user=user,
            action='DELETE',
            details=details
        )

@receiver(post_save, sender=InvoiceItem)
def update_invoice_total_on_save(sender, instance, **kwargs):
    instance.invoice.update_total()

@receiver(post_delete, sender=InvoiceItem)
def update_invoice_total_on_delete(sender, instance, **kwargs):
    instance.invoice.update_total()
