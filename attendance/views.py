from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from .models import Attendance
from accounts.models import User

@login_required
def attendance_list(request):
    """View all attendance records (HR only)"""
    if not request.user.is_hr:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    # Get filter parameters
    date_filter = request.GET.get('date', '')
    employee_filter = request.GET.get('employee', '')
    status_filter = request.GET.get('status', '')
    
    attendances = Attendance.objects.all().select_related('employee').order_by('-date', 'employee__username')
    
    # Apply filters
    if date_filter:
        attendances = attendances.filter(date=date_filter)
    if employee_filter:
        attendances = attendances.filter(employee__id=employee_filter)
    if status_filter:
        attendances = attendances.filter(status=status_filter)
    
    # Get all employees for filter dropdown
    employees = User.objects.filter(role='EMPLOYEE').order_by('username')
    
    context = {
        'attendances': attendances,
        'employees': employees,
        'date_filter': date_filter,
        'employee_filter': employee_filter,
        'status_filter': status_filter,
        'today': timezone.now().date(),
    }
    
    return render(request, 'hr/attendance_list.html', context)


@login_required
def my_attendance(request):
    """View employee's own attendance"""
    if request.user.is_hr:
        return redirect('attendance_list')
    
    # Get month and year from query params or use current
    month = request.GET.get('month', timezone.now().month)
    year = request.GET.get('year', timezone.now().year)
    
    try:
        month = int(month)
        year = int(year)
    except ValueError:
        month = timezone.now().month
        year = timezone.now().year
    
    attendances = Attendance.objects.filter(
        employee=request.user,
        date__month=month,
        date__year=year
    ).order_by('-date')
    
    # Calculate statistics
    total_days = attendances.count()
    present_days = attendances.filter(status='PRESENT').count()
    absent_days = attendances.filter(status='ABSENT').count()
    late_days = attendances.filter(status='LATE').count()
    
    context = {
        'attendances': attendances,
        'month': month,
        'year': year,
        'total_days': total_days,
        'present_days': present_days,
        'absent_days': absent_days,
        'late_days': late_days,
    }
    
    return render(request, 'employee/attendance.html', context)

@login_required
def mark_attendance_logout(request):
    """Mark logout time for today's attendance"""
    if request.user.role != 'EMPLOYEE':
        messages.error(request, 'Only employees can mark attendance.')
        return redirect('dashboard')
    
    today = timezone.now().date()
    try:
        attendance = Attendance.objects.get(employee=request.user, date=today)
        if not attendance.logout_time:
            attendance.logout_time = timezone.localtime(timezone.now()).time()
            attendance.save()
            messages.success(request, f'Attendance closed successfully at {attendance.logout_time.strftime("%I:%M %p")}.')
        else:
            messages.info(request, 'You have already marked your logout time for today.')
    except Attendance.DoesNotExist:
        messages.error(request, 'No login record found for today. Please login again.')
    
    return redirect('dashboard')
