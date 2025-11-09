from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Transaction, Employee, Expenditure
from django.db.models import Sum, Q
from django.utils import timezone
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
import json
import csv
from .forms import TransactionForm, EmployeeForm, ExpenditureForm


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'login.html')


@login_required
def dashboard_view(request):
    now = timezone.now()
    current_month = now.month
    current_year = now.year

    # Search functionality
    search_query = request.GET.get('search', '')
    filter_type = request.GET.get('filter_type', '')
    month = request.GET.get('month', '')
    year = request.GET.get('year', '')
    week = request.GET.get('week', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    transactions = Transaction.objects.filter(user=request.user)
    employees = Employee.objects.all()
    expenditures = Expenditure.objects.all()

    # Apply search query
    if search_query:
        transactions = transactions.filter(Q(description__icontains=search_query))
        employees = employees.filter(Q(name__icontains=search_query) | Q(position__icontains=search_query))
        expenditures = expenditures.filter(Q(description__icontains=search_query) | Q(category__icontains=search_query))

    # Apply date filters
    if filter_type == 'month' and month and year:
        transactions = transactions.filter(date__month=month, date__year=year)
        expenditures = expenditures.filter(date__month=month, date__year=year)
    elif filter_type == 'year' and year:
        transactions = transactions.filter(date__year=year)
        expenditures = expenditures.filter(date__year=year)
    elif filter_type == 'week' and week and year:
        # Assuming week is in format YYYY-WW
        from datetime import datetime
        week_start = datetime.strptime(f'{year}-W{int(week)}-1', '%Y-W%W-%w')
        week_end = week_start + timezone.timedelta(days=6)
        transactions = transactions.filter(date__range=[week_start.date(), week_end.date()])
        expenditures = expenditures.filter(date__range=[week_start.date(), week_end.date()])
    elif filter_type == 'date_range' and start_date and end_date:
        transactions = transactions.filter(date__range=[start_date, end_date])
        expenditures = expenditures.filter(date__range=[start_date, end_date])
    elif filter_type == 'specific_date' and start_date:
        transactions = transactions.filter(date=start_date)
        expenditures = expenditures.filter(date=start_date)

    # Pagination
    transactions_paginator = Paginator(transactions.order_by('-date'), 10)
    employees_paginator = Paginator(employees, 10)
    expenditures_paginator = Paginator(expenditures, 10)
    medical_paginator = Paginator(expenditures.filter(category='Medical'), 10)
    travel_paginator = Paginator(expenditures.filter(category='Travel'), 10)
    marketing_paginator = Paginator(expenditures.filter(category='Marketing'), 10)
    equipment_paginator = Paginator(expenditures.filter(category='Equipment'), 10)

    page_number = request.GET.get('page')
    transactions_page = transactions_paginator.get_page(page_number)
    employees_page = employees_paginator.get_page(page_number)
    expenditures_page = expenditures_paginator.get_page(page_number)
    medical_page = medical_paginator.get_page(page_number)
    travel_page = travel_paginator.get_page(page_number)
    marketing_page = marketing_paginator.get_page(page_number)
    equipment_page = equipment_paginator.get_page(page_number)

    # Compute totals
    total_income = float(transactions.filter(transaction_type='income').aggregate(Sum('amount'))['amount__sum'] or 0)
    total_expense = float(transactions.filter(transaction_type='expense').aggregate(Sum('amount'))['amount__sum'] or 0)
    total_salaries = float(employees.aggregate(Sum('salary'))['salary__sum'] or 0)
    total_expenditures = float(expenditures.aggregate(Sum('amount'))['amount__sum'] or 0)

    # New category totals
    total_medical_expenses = float(expenditures.filter(category='Medical').aggregate(Sum('amount'))['amount__sum'] or 0)
    total_travel_expenses = float(expenditures.filter(category='Travel').aggregate(Sum('amount'))['amount__sum'] or 0)
    total_marketing_expenses = float(expenditures.filter(category='Marketing').aggregate(Sum('amount'))['amount__sum'] or 0)
    total_equipment_expenses = float(expenditures.filter(category='Equipment').aggregate(Sum('amount'))['amount__sum'] or 0)

    # ---------- DUMMY FALLBACK MODE ----------
    # If no data exists yet, show realistic seed values
    if total_income == 0 and total_expense == 0 and total_salaries == 0 and total_expenditures == 0:
        total_income = 80000000      # e.g. ₹80M annual revenue
        total_expense = 20000000     # ₹20M operating expenses
        total_salaries = 15000000    # ₹15M salaries
        total_expenditures = 10000000 # ₹10M additional spending
        total_medical_expenses = 2000000  # ₹2M medical
        total_travel_expenses = 1500000   # ₹1.5M travel
        total_marketing_expenses = 3000000 # ₹3M marketing
        total_equipment_expenses = 2500000 # ₹2.5M equipment
        dummy_mode = True
    else:
        dummy_mode = False
    # ----------------------------------------

    # Base net worth
    base_net_worth = 194756300

    # Calculate net worth dynamically
    if dummy_mode:
        net_worth = base_net_worth
    else:
        net_worth = base_net_worth + total_income - (total_expense + total_salaries + total_expenditures)

    # Build monthly trends for all metrics
    monthly_net_worth, monthly_income, monthly_expense, monthly_salaries, monthly_expenditures, monthly_medical, monthly_travel, monthly_marketing, monthly_equipment, month_names = [], [], [], [], [], [], [], [], [], []
    for i in range(7):  # Last 7 months
        month = (current_month - i - 1) % 12 + 1
        year = current_year if month <= current_month else current_year - 1
        month_txns = transactions.filter(date__year=year, date__month=month)
        month_expends = expenditures.filter(date__year=year, date__month=month)
        inc = month_txns.filter(transaction_type='income').aggregate(Sum('amount'))['amount__sum'] or 0
        exp = month_txns.filter(transaction_type='expense').aggregate(Sum('amount'))['amount__sum'] or 0
        med = month_expends.filter(category='Medical').aggregate(Sum('amount'))['amount__sum'] or 0
        trav = month_expends.filter(category='Travel').aggregate(Sum('amount'))['amount__sum'] or 0
        mark = month_expends.filter(category='Marketing').aggregate(Sum('amount'))['amount__sum'] or 0
        equip = month_expends.filter(category='Equipment').aggregate(Sum('amount'))['amount__sum'] or 0
        if dummy_mode:
            # Different variations for each metric to create up and down patterns
            income_variations = [0.0, 0.6, -0.4, 0.9, -0.3, 0.7, -0.2]
            expense_variations = [0.0, -0.2, 0.5, -0.1, 0.4, -0.3, 0.6]
            salary_variations = [0.0, 0.1, -0.1, 0.2, -0.2, 0.3, -0.1]
            expend_variations = [0.0, 0.4, -0.5, 0.6, -0.3, 0.8, -0.4]
            med_variations = [0.0, 0.5, -0.3, 0.7, -0.2, 0.6, -0.4]
            trav_variations = [0.0, 0.8, -0.6, 0.9, -0.5, 0.7, -0.3]
            mark_variations = [0.0, 0.6, -0.4, 0.8, -0.2, 0.9, -0.5]
            equip_variations = [0.0, 0.3, -0.2, 0.5, -0.4, 0.6, -0.3]
            # Progressive dummy values with specific variations for each metric
            base_inc = (8_000_000 + (i * 500_000)) * (1 + income_variations[i])
            base_exp = (2_000_000 + (i * 200_000)) * (1 + expense_variations[i])
            base_sal = (1_500_000 + (i * 50_000)) * (1 + salary_variations[i])
            base_expend = (1_000_000 + (i * 100_000)) * (1 + expend_variations[i])
            base_med = (200_000 + (i * 50_000)) * (1 + med_variations[i])
            base_trav = (150_000 + (i * 30_000)) * (1 + trav_variations[i])
            base_mark = (300_000 + (i * 70_000)) * (1 + mark_variations[i])
            base_equip = (250_000 + (i * 60_000)) * (1 + equip_variations[i])
            monthly_income.insert(0, float(base_inc))
            monthly_expense.insert(0, float(base_exp))
            monthly_salaries.insert(0, float(base_sal))
            monthly_expenditures.insert(0, float(base_expend))
            monthly_medical.insert(0, float(base_med))
            monthly_travel.insert(0, float(base_trav))
            monthly_marketing.insert(0, float(base_mark))
            monthly_equipment.insert(0, float(base_equip))
            net = base_net_worth + base_inc - base_exp - base_sal - base_expend
        else:
            inc = float(inc)
            exp = float(exp)
            med = float(med)
            trav = float(trav)
            mark = float(mark)
            equip = float(equip)
            monthly_income.insert(0, inc)
            monthly_expense.insert(0, exp)
            monthly_salaries.insert(0, float(total_salaries / 12))
            monthly_expenditures.insert(0, float(total_expenditures / 12))
            monthly_medical.insert(0, med)
            monthly_travel.insert(0, trav)
            monthly_marketing.insert(0, mark)
            monthly_equipment.insert(0, equip)
            net = base_net_worth + inc - exp - total_salaries / 12 - total_expenditures / 12
        monthly_net_worth.insert(0, float(net))
        month_names.insert(0, timezone.datetime(year, month, 1).strftime('%b %Y'))

    # Build yearly trend
    yearly_net_worth, yearly_month_names = [], []
    yearly_variations = [0.0, 0.3, -0.2, 0.5, -0.1, 0.4, -0.3, 0.6, -0.4, 0.7, -0.5, 0.8]  # Up and down for each month
    for month in range(1, 13):
        month_txns = transactions.filter(date__year=current_year, date__month=month)
        inc = month_txns.filter(transaction_type='income').aggregate(Sum('amount'))['amount__sum'] or 0
        exp = month_txns.filter(transaction_type='expense').aggregate(Sum('amount'))['amount__sum'] or 0
        if dummy_mode:
            # Dummy values with up and down variations for each month
            net = (base_net_worth + (month * 500_000)) * (1 + yearly_variations[month-1])
        else:
            inc = float(inc)
            exp = float(exp)
            net = base_net_worth + inc - exp - total_salaries / 12 - total_expenditures / 12
        yearly_net_worth.append(float(net))
        yearly_month_names.append(timezone.datetime(current_year, month, 1).strftime('%B'))

    # Filtered expenditures by category
    medical_expenditures = expenditures.filter(category='Medical')
    travel_expenditures = expenditures.filter(category='Travel')
    marketing_expenditures = expenditures.filter(category='Marketing')
    equipment_expenditures = expenditures.filter(category='Equipment')

    # Add dummy expenditures if categories are empty
    if not medical_expenditures.exists():
        Expenditure.objects.create(description='Health Insurance Premium', amount=50000, date=now.date(), category='Medical')
        Expenditure.objects.create(description='Medical Checkup for Employees', amount=25000, date=now.date(), category='Medical')
        Expenditure.objects.create(description='Pharmacy Supplies', amount=15000, date=now.date(), category='Medical')
        Expenditure.objects.create(description='First Aid Kits', amount=10000, date=now.date(), category='Medical')
        Expenditure.objects.create(description='Medical Equipment Maintenance', amount=20000, date=now.date(), category='Medical')

    if not travel_expenditures.exists():
        Expenditure.objects.create(description='Business Trip to Mumbai', amount=75000, date=now.date(), category='Travel')
        Expenditure.objects.create(description='Flight Tickets for Conference', amount=120000, date=now.date(), category='Travel')
        Expenditure.objects.create(description='Hotel Accommodation', amount=45000, date=now.date(), category='Travel')
        Expenditure.objects.create(description='Taxi and Local Transport', amount=15000, date=now.date(), category='Travel')
        Expenditure.objects.create(description='Travel Insurance', amount=10000, date=now.date(), category='Travel')

    if not marketing_expenditures.exists():
        Expenditure.objects.create(description='Social Media Advertising', amount=80000, date=now.date(), category='Marketing')
        Expenditure.objects.create(description='Website Development', amount=150000, date=now.date(), category='Marketing')
        Expenditure.objects.create(description='Print Materials', amount=30000, date=now.date(), category='Marketing')
        Expenditure.objects.create(description='Event Sponsorship', amount=50000, date=now.date(), category='Marketing')
        Expenditure.objects.create(description='SEO Services', amount=60000, date=now.date(), category='Marketing')

    if not equipment_expenditures.exists():
        Expenditure.objects.create(description='Laptop Purchase', amount=120000, date=now.date(), category='Equipment')
        Expenditure.objects.create(description='Office Furniture', amount=80000, date=now.date(), category='Equipment')
        Expenditure.objects.create(description='Software Licenses', amount=50000, date=now.date(), category='Equipment')
        Expenditure.objects.create(description='Networking Equipment', amount=40000, date=now.date(), category='Equipment')
        Expenditure.objects.create(description='Printer and Supplies', amount=25000, date=now.date(), category='Equipment')

    # Re-fetch after adding dummies
    expenditures = Expenditure.objects.all()
    medical_expenditures = expenditures.filter(category='Medical')
    travel_expenditures = expenditures.filter(category='Travel')
    marketing_expenditures = expenditures.filter(category='Marketing')
    equipment_expenditures = expenditures.filter(category='Equipment')

    # Pie chart data
    pie_labels = ['Income', 'Salaries', 'Expenditures', 'Medical Expenses', 'Travel Expenses', 'Marketing Expenses', 'Equipment Expenses']
    pie_data = [
        total_income,
        total_salaries,
        total_expenditures,
        total_medical_expenses,
        total_travel_expenses,
        total_marketing_expenses,
        total_equipment_expenses
    ]

    context = {
        'net_worth': net_worth,
        'total_income': total_income,
        'total_expense': total_expense,
        'total_salaries': total_salaries,
        'total_expenditures': total_expenditures,
        'total_medical_expenses': total_medical_expenses,
        'total_travel_expenses': total_travel_expenses,
        'total_marketing_expenses': total_marketing_expenses,
        'total_equipment_expenses': total_equipment_expenses,
        'transactions': transactions_page,
        'employees': employees_page,
        'expenditures': expenditures_page,
        'medical_expenditures': medical_page,
        'travel_expenditures': travel_page,
        'marketing_expenditures': marketing_page,
        'equipment_expenditures': equipment_page,
        'month_names_json': json.dumps(month_names),
        'monthly_net_worth_json': json.dumps(monthly_net_worth),
        'monthly_income_json': json.dumps(monthly_income),
        'monthly_expense_json': json.dumps(monthly_expense),
        'monthly_salaries_json': json.dumps(monthly_salaries),
        'monthly_expenditures_json': json.dumps(monthly_expenditures),
        'monthly_medical_json': json.dumps(monthly_medical),
        'monthly_travel_json': json.dumps(monthly_travel),
        'monthly_marketing_json': json.dumps(monthly_marketing),
        'monthly_equipment_json': json.dumps(monthly_equipment),
        'yearly_month_names_json': json.dumps(yearly_month_names),
        'yearly_net_worth_json': json.dumps(yearly_net_worth),
        'pie_labels_json': json.dumps(pie_labels),
        'pie_data_json': json.dumps(pie_data),
        'current_year': current_year,
        'search_query': search_query,
    }

    return render(request, 'dashboard.html', context)




@login_required
def add_transaction_view(request):
    if request.method == 'POST':
        form = TransactionForm(request.POST)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.user = request.user
            transaction.save()
            messages.success(request, 'Transaction added successfully!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid form data.')
    else:
        form = TransactionForm()
    return render(request, 'add_transaction.html', {'form': form})


@login_required
def add_employee_view(request):
    if request.method == 'POST':
        form = EmployeeForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Employee added successfully!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid form data.')
    else:
        form = EmployeeForm()
    return render(request, 'add_employee.html', {'form': form})


@login_required
def add_expenditure_view(request):
    if request.method == 'POST':
        form = ExpenditureForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Expenditure added successfully!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid form data.')
    else:
        form = ExpenditureForm()
    return render(request, 'add_expenditure.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')
