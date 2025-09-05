from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User


class Business(models.Model):
    name = models.CharField(max_length=255)
    owner = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.name


class Account(models.Model):
    ACCOUNT_TYPES = [
        ('ASSET', 'Asset'),
        ('LIABILITY', 'Liability'),
        ('EQUITY', 'Equity'),
        ('REVENUE', 'Revenue'),
        ('EXPENSE', 'Expense'),
    ]

    CLASSIFICATION_CHOICES = [
        ('CURRENT_ASSET', 'Current Asset'),
        ('NON_CURRENT_ASSET', 'Non-Current Asset'),
        ('CURRENT_LIABILITY', 'Current Liability'),
        ('NON_CURRENT_LIABILITY', 'Non-Current Liability'),
        ('EQUITY', 'Equity'),
        ('REVENUE', 'Revenue'),
        ('EXPENSE', 'Expense'),
    ]

    business = models.ForeignKey(Business, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    account_type = models.CharField(max_length=10, choices=ACCOUNT_TYPES)
    classification = models.CharField(max_length=25, choices=CLASSIFICATION_CHOICES, default='EXPENSE')
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    def __str__(self):
        return f"{self.name} ({self.get_classification_display()})"


class Transaction(models.Model):
    CASH_FLOW_CATEGORIES = [
        ('OPERATING', 'Operating'),
        ('INVESTING', 'Investing'),
        ('FINANCING', 'Financing'),
    ]

    business = models.ForeignKey(Business, on_delete=models.CASCADE)
    date = models.DateField()
    description = models.CharField(max_length=255)
    cash_flow_category = models.CharField(max_length=10, choices=CASH_FLOW_CATEGORIES, blank=True, null=True)

    def __str__(self):
        return f"Transaction on {self.date}: {self.description}"


class JournalEntry(models.Model):
    transaction = models.ForeignKey(Transaction, on_delete=models.CASCADE, related_name='journal_entries')
    account = models.ForeignKey(Account, on_delete=models.CASCADE)
    debit = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    credit = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    def __str__(self):
        return f"Journal Entry for {self.transaction.description} - {self.account.name}"


class Customer(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.name


class Invoice(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    date = models.DateField()
    due_date = models.DateField()
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    paid = models.BooleanField(default=False)

    def __str__(self):
        return f"Invoice {self.id} for {self.customer.name}"

    def update_total(self):
        self.total_amount = sum(item.total for item in self.items.all())
        self.save()


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    def save(self, *args, **kwargs):
        self.total = self.quantity * self.unit_price
        super().save(*args, **kwargs)

    def __str__(self):
        return self.description


class GlobalSettings(models.Model):
    CURRENCY_CHOICES = [
        ('USD', 'US Dollar'),
        ('EUR', 'Euro'),
        ('GBP', 'British Pound'),
        ('NGN', 'Nigerian Naira'),
    ]

    business = models.OneToOneField(Business, on_delete=models.CASCADE, primary_key=True)
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='NGN')

    def __str__(self):
        return f"Global Settings for {self.business.name}"

    def save(self, *args, **kwargs):
        self.pk = self.business.pk
        super().save(*args, **kwargs)


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
    ]

    business = models.ForeignKey(Business, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    details = models.TextField()

    def __str__(self):
        return f"{self.action} by {self.user} at {self.timestamp}"


class Note(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    content = models.TextField()
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title
