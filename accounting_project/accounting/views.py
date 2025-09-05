from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.forms import modelformset_factory
from .forms import TransactionForm, CustomerForm, InvoiceForm, InvoiceItemForm, GlobalSettingsForm, NoteForm
from .models import Business, Account, Transaction, JournalEntry, Customer, Invoice, InvoiceItem, GlobalSettings, AuditLog, Note

@login_required
def home(request):
    return render(request, 'accounting/home.html')

@login_required
def create_transaction(request):
    business, _ = Business.objects.get_or_create(owner=request.user, defaults={'name': f"{request.user.username}'s Business"})

    if not Account.objects.filter(business=business).exists():
        Account.objects.create(business=business, name='Cash', account_type='ASSET', classification='CURRENT_ASSET')
        Account.objects.create(business=business, name='Office Supplies', account_type='EXPENSE', classification='EXPENSE')

    if request.method == 'POST':
        form = TransactionForm(request.POST, business=business)
        if form.is_valid():
            data = form.cleaned_data
            transaction = Transaction.objects.create(
                business=business,
                date=data['date'],
                description=data['description'],
                cash_flow_category=data['cash_flow_category']
            )
            JournalEntry.objects.create(
                transaction=transaction,
                account=data['debit_account'],
                debit=data['amount'],
                credit=0
            )
            JournalEntry.objects.create(
                transaction=transaction,
                account=data['credit_account'],
                debit=0,
                credit=data['amount']
            )
            # Correctly update account balances based on account type
            debit_account = data['debit_account']
            if debit_account.account_type in ['ASSET', 'EXPENSE']:
                debit_account.balance += data['amount']
            else: # LIABILITY, EQUITY, REVENUE
                debit_account.balance -= data['amount']
            debit_account.save()

            credit_account = data['credit_account']
            if credit_account.account_type in ['LIABILITY', 'EQUITY', 'REVENUE']:
                credit_account.balance += data['amount']
            else: # ASSET, EXPENSE
                credit_account.balance -= data['amount']
            credit_account.save()

            return redirect('create_transaction')
    else:
        form = TransactionForm(business=business)

    return render(request, 'accounting/create_transaction.html', {'form': form})


@login_required
def trial_balance(request):
    business = Business.objects.get(owner=request.user)
    accounts = Account.objects.filter(business=business)

    debit_total = 0
    credit_total = 0

    for account in accounts:
        if account.account_type in ['ASSET', 'EXPENSE']:
            debit_total += account.balance
        else: # LIABILITY, EQUITY, REVENUE
            credit_total += account.balance

    context = {
        'accounts': accounts,
        'debit_total': debit_total,
        'credit_total': credit_total,
    }
    return render(request, 'accounting/trial_balance.html', context)

@login_required
def ledger_account(request, account_id):
    account = Account.objects.get(pk=account_id)
    journal_entries = JournalEntry.objects.filter(account=account)

    context = {
        'account': account,
        'journal_entries': journal_entries,
    }
    return render(request, 'accounting/ledger_account.html', context)

@login_required
def customer_list(request):
    business = Business.objects.get(owner=request.user)
    customers = Customer.objects.filter(business=business)
    return render(request, 'accounting/customer_list.html', {'customers': customers})

@login_required
def create_customer(request):
    business = Business.objects.get(owner=request.user)

    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.business = business
            customer.save()
            return redirect('customer_list')
    else:
        form = CustomerForm()
    return render(request, 'accounting/create_customer.html', {'form': form})

@login_required
def invoice_list(request):
    business = Business.objects.get(owner=request.user)
    invoices = Invoice.objects.filter(business=business)
    return render(request, 'accounting/invoice_list.html', {'invoices': invoices})

@login_required
def create_invoice(request):
    business = Business.objects.get(owner=request.user)

    InvoiceItemFormSet = modelformset_factory(InvoiceItem, form=InvoiceItemForm, extra=1)

    if request.method == 'POST':
        form = InvoiceForm(request.POST, business=business)
        formset = InvoiceItemFormSet(request.POST, queryset=InvoiceItem.objects.none())

        if form.is_valid() and formset.is_valid():
            invoice = form.save(commit=False)
            invoice.business = business
            invoice.save()

            for item_form in formset:
                if item_form.cleaned_data:
                    item = item_form.save(commit=False)
                    item.invoice = invoice
                    item.save()

            return redirect('invoice_list')
    else:
        form = InvoiceForm(business=business)
        formset = InvoiceItemFormSet(queryset=InvoiceItem.objects.none())

    return render(request, 'accounting/create_invoice.html', {'form': form, 'formset': formset})

@login_required
def global_settings(request):
    business = Business.objects.get(owner=request.user)
    settings, _ = GlobalSettings.objects.get_or_create(business=business)

    if request.method == 'POST':
        form = GlobalSettingsForm(request.POST, instance=settings)
        if form.is_valid():
            form.save()
            return redirect('global_settings')
    else:
        form = GlobalSettingsForm(instance=settings)

    return render(request, 'accounting/global_settings.html', {'form': form})

@login_required
def audit_trail(request):
    business = Business.objects.get(owner=request.user)
    logs = AuditLog.objects.filter(business=business).order_by('-timestamp')
    return render(request, 'accounting/audit_trail.html', {'logs': logs})

@login_required
def statement_of_financial_position(request):
    business = Business.objects.get(owner=request.user)

    current_assets = Account.objects.filter(business=business, classification='CURRENT_ASSET')
    non_current_assets = Account.objects.filter(business=business, classification='NON_CURRENT_ASSET')
    current_liabilities = Account.objects.filter(business=business, classification='CURRENT_LIABILITY')
    non_current_liabilities = Account.objects.filter(business=business, classification='NON_CURRENT_LIABILITY')
    equity = Account.objects.filter(business=business, classification='EQUITY')

    context = {
        'current_assets': current_assets,
        'non_current_assets': non_current_assets,
        'current_liabilities': current_liabilities,
        'non_current_liabilities': non_current_liabilities,
        'equity': equity,
        'total_assets': sum(a.balance for a in current_assets) + sum(a.balance for a in non_current_assets),
        'total_liabilities': sum(l.balance for l in current_liabilities) + sum(l.balance for l in non_current_liabilities),
        'total_equity': sum(e.balance for e in equity),
    }
    return render(request, 'accounting/statement_of_financial_position.html', context)

@login_required
def statement_of_profit_or_loss(request):
    business = Business.objects.get(owner=request.user)

    revenue_accounts = Account.objects.filter(business=business, classification='REVENUE')
    expense_accounts = Account.objects.filter(business=business, classification='EXPENSE')

    total_revenue = sum(r.balance for r in revenue_accounts)
    total_expenses = sum(e.balance for e in expense_accounts)
    net_profit = total_revenue - total_expenses

    context = {
        'revenue_accounts': revenue_accounts,
        'expense_accounts': expense_accounts,
        'total_revenue': total_revenue,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
    }
    return render(request, 'accounting/statement_of_profit_or_loss.html', context)

@login_required
def statement_of_changes_in_equity(request):
    business = Business.objects.get(owner=request.user)

    equity_accounts = Account.objects.filter(business=business, classification='EQUITY')
    revenue_accounts = Account.objects.filter(business=business, classification='REVENUE')
    expense_accounts = Account.objects.filter(business=business, classification='EXPENSE')

    total_revenue = sum(r.balance for r in revenue_accounts)
    total_expenses = sum(e.balance for e in expense_accounts)
    net_profit = total_revenue - total_expenses

    opening_equity = sum(e.balance for e in equity_accounts) - net_profit # Simplified calculation
    closing_equity = sum(e.balance for e in equity_accounts)

    context = {
        'opening_equity': opening_equity,
        'net_profit': net_profit,
        'closing_equity': closing_equity,
        'equity_accounts': equity_accounts,
    }
    return render(request, 'accounting/statement_of_changes_in_equity.html', context)

@login_required
def statement_of_cash_flows(request):
    business = Business.objects.get(owner=request.user)

    operating_activities = Transaction.objects.filter(business=business, cash_flow_category='OPERATING')
    investing_activities = Transaction.objects.filter(business=business, cash_flow_category='INVESTING')
    financing_activities = Transaction.objects.filter(business=business, cash_flow_category='FINANCING')

    # This is a simplified calculation. A real cash flow statement is much more complex.
    # It should start with net profit and adjust for non-cash items.
    # For now, we'll just sum the journal entries for cash accounts.
    cash_accounts = Account.objects.filter(business=business, name__icontains='cash')

    total_operating = 0
    for trans in operating_activities:
        for entry in trans.journal_entries.all():
            if entry.account in cash_accounts:
                total_operating += entry.debit - entry.credit

    total_investing = 0
    for trans in investing_activities:
        for entry in trans.journal_entries.all():
            if entry.account in cash_accounts:
                total_investing += entry.debit - entry.credit

    total_financing = 0
    for trans in financing_activities:
        for entry in trans.journal_entries.all():
            if entry.account in cash_accounts:
                total_financing += entry.debit - entry.credit

    net_cash_flow = total_operating + total_investing + total_financing

    context = {
        'operating_activities': operating_activities,
        'investing_activities': investing_activities,
        'financing_activities': financing_activities,
        'total_operating': total_operating,
        'total_investing': total_investing,
        'total_financing': total_financing,
        'net_cash_flow': net_cash_flow,
    }
    return render(request, 'accounting/statement_of_cash_flows.html', context)

@login_required
def note_list(request):
    business = Business.objects.get(owner=request.user)

    NoteFormSet = modelformset_factory(Note, form=NoteForm, extra=1, can_delete=True)

    if request.method == 'POST':
        formset = NoteFormSet(request.POST, queryset=Note.objects.filter(business=business))
        if formset.is_valid():
            instances = formset.save(commit=False)
            for instance in instances:
                instance.business = business
                instance.save()
            formset.save_m2m() # For many-to-many relationships, not strictly necessary here
            return redirect('note_list')
    else:
        formset = NoteFormSet(queryset=Note.objects.filter(business=business))

    return render(request, 'accounting/note_list.html', {'formset': formset})
