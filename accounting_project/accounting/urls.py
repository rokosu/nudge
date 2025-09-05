from django.urls import path
from . import views

urlpatterns = [
    path('transaction/new/', views.create_transaction, name='create_transaction'),
    path('reports/trial-balance/', views.trial_balance, name='trial_balance'),
    path('reports/ledger/<int:account_id>/', views.ledger_account, name='ledger_account'),
    path('reports/statement-of-financial-position/', views.statement_of_financial_position, name='statement_of_financial_position'),
    path('reports/statement-of-profit-or-loss/', views.statement_of_profit_or_loss, name='statement_of_profit_or_loss'),
    path('reports/statement-of-changes-in-equity/', views.statement_of_changes_in_equity, name='statement_of_changes_in_equity'),
    path('reports/statement-of-cash-flows/', views.statement_of_cash_flows, name='statement_of_cash_flows'),
    path('reports/notes/', views.note_list, name='note_list'),
    path('customers/', views.customer_list, name='customer_list'),
    path('customers/new/', views.create_customer, name='create_customer'),
    path('invoices/', views.invoice_list, name='invoice_list'),
    path('invoices/new/', views.create_invoice, name='create_invoice'),
    path('settings/', views.global_settings, name='global_settings'),
    path('audit-trail/', views.audit_trail, name='audit_trail'),
]
