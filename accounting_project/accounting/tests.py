from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Business, Account, Transaction, JournalEntry, Customer, Invoice, InvoiceItem

class TransactionViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='password')
        self.business = Business.objects.create(name='My Business', owner=self.user)
        self.asset_account = Account.objects.create(business=self.business, name='Cash', account_type='ASSET')
        self.expense_account = Account.objects.create(business=self.business, name='Office Supplies', account_type='EXPENSE')

    def test_create_transaction_view_get(self):
        self.client.login(username='testuser', password='password')
        response = self.client.get(reverse('create_transaction'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Create a New Transaction')

    def test_create_transaction_view_post(self):
        self.client.login(username='testuser', password='password')
        data = {
            'date': '2025-01-01',
            'description': 'Test Transaction',
            'debit_account': self.asset_account.id,
            'credit_account': self.expense_account.id,
            'amount': '100.00'
        }
        response = self.client.post(reverse('create_transaction'), data)
        self.assertEqual(response.status_code, 302) # Should redirect after successful post
        self.assertEqual(Transaction.objects.count(), 1)
        self.assertEqual(JournalEntry.objects.count(), 2)


class InvoiceViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='password')
        self.business = Business.objects.create(name='My Business', owner=self.user)
        self.customer = Customer.objects.create(business=self.business, name='Test Customer', email='test@example.com')

    def test_create_invoice_view_get(self):
        self.client.login(username='testuser', password='password')
        response = self.client.get(reverse('create_invoice'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Create a New Invoice')

    def test_create_invoice_view_post(self):
        self.client.login(username='testuser', password='password')
        data = {
            'customer': self.customer.id,
            'date': '2025-01-01',
            'due_date': '2025-01-31',
            'form-TOTAL_FORMS': '1',
            'form-INITIAL_FORMS': '0',
            'form-MIN_NUM_FORMS': '0',
            'form-MAX_NUM_FORMS': '1000',
            'form-0-description': 'Test Item',
            'form-0-quantity': '1',
            'form-0-unit_price': '100.00',
        }
        response = self.client.post(reverse('create_invoice'), data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Invoice.objects.count(), 1)
        self.assertEqual(InvoiceItem.objects.count(), 1)


class AccountingLogicTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='password')
        self.client.login(username='testuser', password='password')
        self.business = Business.objects.create(name='My Business', owner=self.user)
        self.cash = Account.objects.create(business=self.business, name='Cash', account_type='ASSET', classification='CURRENT_ASSET', balance=1000)
        self.equity = Account.objects.create(business=self.business, name='Owner Equity', account_type='EQUITY', classification='EQUITY', balance=1000)
        self.revenue = Account.objects.create(business=self.business, name='Sales Revenue', account_type='REVENUE', classification='REVENUE', balance=0)
        self.expenses = Account.objects.create(business=self.business, name='Office Supplies', account_type='EXPENSE', classification='EXPENSE', balance=0)

    def test_transaction_balance_updates(self):
        # Test a simple revenue transaction: Debit Cash, Credit Revenue
        data = {
            'date': '2025-01-01',
            'description': 'Test Revenue',
            'debit_account': self.cash.id,
            'credit_account': self.revenue.id,
            'amount': '500.00'
        }
        self.client.post(reverse('create_transaction'), data)

        self.cash.refresh_from_db()
        self.revenue.refresh_from_db()

        self.assertEqual(self.cash.balance, 1500)
        self.assertEqual(self.revenue.balance, 500)

        # Test a simple expense transaction: Debit Expense, Credit Cash
        data = {
            'date': '2025-01-02',
            'description': 'Test Expense',
            'debit_account': self.expenses.id,
            'credit_account': self.cash.id,
            'amount': '100.00'
        }
        self.client.post(reverse('create_transaction'), data)

        self.cash.refresh_from_db()
        self.expenses.refresh_from_db()

        self.assertEqual(self.cash.balance, 1400) # 1500 - 100
        self.assertEqual(self.expenses.balance, 100)

    def test_trial_balance_calculation(self):
        # Create a transaction
        data = {
            'date': '2025-01-01',
            'description': 'Test Revenue',
            'debit_account': self.cash.id,
            'credit_account': self.revenue.id,
            'amount': '500.00'
        }
        self.client.post(reverse('create_transaction'), data)

        response = self.client.get(reverse('trial_balance'))
        self.assertEqual(response.status_code, 200)

        # Initial balances: Cash 1000 (debit), Equity 1000 (credit)
        # After transaction: Cash 1500 (debit), Revenue 500 (credit)
        # Debit total = 1500 (Cash) + 0 (Expenses) = 1500
        # Credit total = 1000 (Equity) + 500 (Revenue) = 1500

        self.assertEqual(response.context['debit_total'], 1500)
        self.assertEqual(response.context['credit_total'], 1500)
