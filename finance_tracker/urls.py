from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('add-transaction/', views.add_transaction_view, name='add_transaction'),
    path('add-employee/', views.add_employee_view, name='add_employee'),
    path('add-expenditure/', views.add_expenditure_view, name='add_expenditure'),
    path('logout/', views.logout_view, name='logout'),
]
