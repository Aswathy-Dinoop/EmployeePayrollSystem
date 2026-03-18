from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import Payroll
from accounts.models import User
from chatbot.models import Notification
from attendance.models import Attendance
from employees.models import EmployeeProfile
import calendar

@login_required
def payroll_list(request):
    """View all payroll records (HR only)"""
    if not request.user.is_hr:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    month_filter = request.GET.get('month', timezone.now().month)
    year_filter = request.GET.get('year', timezone.now().year)
    
    try:
        month_filter = int(month_filter)
        year_filter = int(year_filter)
    except ValueError:
        month_filter = timezone.now().month
        year_filter = timezone.now().year
    
    payrolls = Payroll.objects.filter(
        month=month_filter,
        year=year_filter
    ).select_related('employee').order_by('employee__username')
    
    context = {
        'payrolls': payrolls,
        'month': month_filter,
        'year': year_filter,
        'month_name': calendar.month_name[month_filter],
    }
    
    return render(request, 'hr/payroll_list.html', context)


@login_required
def generate_payroll(request):
    """Generate payroll for a specific month (HR only)"""
    if not request.user.is_hr:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        month = int(request.POST.get('month'))
        year = int(request.POST.get('year'))
        
        # Get all employees
        employees = User.objects.filter(role='EMPLOYEE').select_related('profile')
        
        generated_count = 0
        
        for employee in employees:
            try:
                profile = employee.profile
                
                # Check if payroll already exists
                payroll, created = Payroll.objects.get_or_create(
                    employee=employee,
                    month=month,
                    year=year,
                    defaults={
                        'basic_salary': profile.salary,
                        'working_days': 0,
                        'present_days': 0,
                        'net_salary': 0
                    }
                )
                
                if created:
                    # Calculate working days and present days
                    total_days_in_month = calendar.monthrange(year, month)[1]
                    payroll.working_days = total_days_in_month
                    
                    # Count present days
                    present_days = Attendance.objects.filter(
                        employee=employee,
                        date__month=month,
                        date__year=year,
                        status='PRESENT'
                    ).count()
                    
                    payroll.present_days = present_days
                    
                    # Calculate net salary
                    payroll.calculate_net_salary()
                    payroll.save()
                    
                    # Notify Employee
                    Notification.objects.create(
                        user=employee,
                        notification_type='PAYROLL',
                        title="Salary Slip Generated",
                        message=f"Your salary slip for {calendar.month_name[month]} {year} has been generated. You can view it in the 'My Payroll' section."
                    )
                    
                    generated_count += 1
            
            except EmployeeProfile.DoesNotExist:
                continue
        
        messages.success(request, f'Payroll generated for {generated_count} employees.')
        return redirect('payroll_list')
    
    return render(request, 'hr/generate_payroll.html')


@login_required
def payroll_detail(request, payroll_id):
    """View payroll details"""
    payroll = get_object_or_404(Payroll, id=payroll_id)
    
    # Check access
    if not request.user.is_hr and payroll.employee != request.user:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    context = {
        'payroll': payroll,
    }
    
    return render(request, 'payroll/payroll_detail.html', context)


from .forms import PayrollUpdateForm

@login_required
def my_payroll(request):
    """View employee's own payroll"""
    if request.user.is_hr:
        return redirect('payroll_list')
    
    payrolls = Payroll.objects.filter(employee=request.user).order_by('-year', '-month')
    
    context = {
        'payrolls': payrolls,
    }
    
    return render(request, 'employee/payroll.html', context)


@login_required
def mark_as_paid(request, payroll_id):
    """Mark a payroll record as paid (HR only)"""
    if not request.user.is_hr:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    payroll = get_object_or_404(Payroll, id=payroll_id)
    payroll.is_paid = True
    payroll.payment_date = timezone.now().date()
    payroll.save()
    
    messages.success(request, f'Payroll for {payroll.employee.get_full_name()} marked as paid.')
    return redirect('payroll_detail', payroll_id=payroll.id)


@login_required
def update_payroll(request, payroll_id):
    """Update payroll allowances and deductions (HR only)"""
    if not request.user.is_hr:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    payroll = get_object_or_404(Payroll, id=payroll_id)
    
    if request.method == 'POST':
        form = PayrollUpdateForm(request.POST, instance=payroll)
        if form.is_valid():
            payroll = form.save(commit=False)
            payroll.calculate_net_salary()
            payroll.save()
            messages.success(request, 'Payroll values updated successfully.')
            return redirect('payroll_detail', payroll_id=payroll.id)
    else:
        form = PayrollUpdateForm(instance=payroll)
    
    context = {
        'form': form,
        'payroll': payroll
    }
    return render(request, 'hr/update_payroll.html', context)
