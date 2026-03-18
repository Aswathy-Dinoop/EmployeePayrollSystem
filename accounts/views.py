from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from attendance.models import Attendance

def login_view(request):
    """Handle user login"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        print(f"LOGIN_DEBUG: Attempting login for '{username}'")
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            print(f"LOGIN_DEBUG: Authentication successful for '{username}'")
            auth_login(request, user)
            
            # Mark attendance on login (only for employees)
            if user.is_employee:
                try:
                    today = timezone.now().date()
                    attendance, created = Attendance.objects.get_or_create(
                        employee=user,
                        date=today,
                        defaults={
                            'login_time': timezone.localtime(timezone.now()).time(),
                            'status': 'PRESENT'
                        }
                    )
                    if created:
                        messages.success(request, f'Welcome back! Your attendance has been marked for {today}.')
                    else:
                        messages.info(request, f'Welcome back! Your attendance was already marked today.')
                except Exception as e:
                    print(f"LOGIN_DEBUG: Attendance marking failed: {e}")
                    # Don't let attendance marking crash the login process
                    messages.warning(request, "Logged in, but could not mark attendance automatically.")
            else:
                messages.success(request, f'Welcome back, {user.get_full_name()}!')
            
            print(f"LOGIN_DEBUG: Redirecting '{username}' to dashboard")
            return redirect('dashboard')
        else:
            print(f"LOGIN_DEBUG: Authentication failed for '{username}'")
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'login.html')


@login_required
def logout_view(request):
    """Handle user logout"""
    # Update logout time for attendance
    if request.user.is_employee:
        today = timezone.now().date()
        try:
            attendance = Attendance.objects.get(employee=request.user, date=today)
            if not attendance.logout_time:
                attendance.logout_time = timezone.localtime(timezone.now()).time()
                attendance.save()
        except Attendance.DoesNotExist:
            pass
    
    auth_logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


@login_required
def dashboard(request):
    """Main dashboard - redirects to appropriate dashboard based on role"""
    if request.user.is_hr:
        return redirect('hr_dashboard')
    else:
        return redirect('employee_dashboard')
