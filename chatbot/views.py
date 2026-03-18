from django.shortcuts import render, redirect 
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from .models import ChatbotResponse, ChatHistory, Notification
from .forms import NotificationForm
from accounts.models import User
from leave_management.models import LeaveBalance
from attendance.models import Attendance

@login_required
def chatbot_view(request):
    """Chatbot interface"""
    return render(request, 'chatbot/chatbot.html')


@login_required
def chatbot_api(request):
    """API endpoint for chatbot responses"""
    if request.method == 'POST':
        question = request.POST.get('question', '').lower().strip()
        
        if not question:
            return JsonResponse({'response': 'Please ask a question.'})
        
        # Rule-based responses
        response = get_chatbot_response(question, request.user)
        
        # Save chat history
        ChatHistory.objects.create(
            user=request.user,
            question=question,
            response=response
        )
        
        return JsonResponse({'response': response})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


def get_chatbot_response(question, user):
    """Generate rule-based chatbot response"""
    
    # Leave balance queries
    if any(word in question for word in ['leave', 'balance', 'remaining']):
        current_year = timezone.now().year
        leave_balances = LeaveBalance.objects.filter(employee=user, year=current_year)
        
        if leave_balances.exists():
            response = "Your leave balance:\n\n"
            for balance in leave_balances:
                response += f"• {balance.leave_type.name}: {balance.remaining_leaves} days remaining\n"
            return response
        else:
            return "No leave balance information available for this year."
    
    # Attendance queries
    elif any(word in question for word in ['attendance', 'present', 'absent']):
        current_month = timezone.now().month
        current_year = timezone.now().year
        
        attendance_records = Attendance.objects.filter(
            employee=user,
            date__month=current_month,
            date__year=current_year
        )
        
        present_days = attendance_records.filter(status='PRESENT').count()
        total_days = attendance_records.count()
        
        return f"Your attendance for this month:\n\n• Present: {present_days} days\n• Total working days: {total_days} days"
    
    # Working hours query
    elif any(word in question for word in ['hours', 'time', 'working hours']):
        today = timezone.now().date()
        try:
            attendance = Attendance.objects.get(employee=user, date=today)
            if attendance.login_time and attendance.logout_time:
                hours = attendance.get_work_hours()
                return f"Today's working hours: {hours} hours"
            elif attendance.login_time:
                return f"You logged in at {attendance.login_time.strftime('%I:%M %p')}. Please logout to see total hours."
            else:
                return "No attendance record found for today."
        except Attendance.DoesNotExist:
            return "You haven't marked attendance today."
    
    # Salary query
    elif any(word in question for word in ['salary', 'payroll', 'pay']):
        return "You can view your salary details in the 'My Payroll' section. It includes your basic salary, allowances, deductions, and net salary."
    
    # Leave application
    elif any(word in question for word in ['apply leave', 'request leave', 'take leave']):
        return "To apply for leave:\n\n1. Go to 'My Leaves' section\n2. Click on 'Apply Leave'\n3. Select leave type and dates\n4. Provide reason\n5. Submit the application\n\nYour leave request will be sent to HR for approval."
    
    # HR policies
    elif any(word in question for word in ['policy', 'policies', 'rules']):
        return "HR Policies:\n\n• Working hours: 9 AM - 6 PM\n• Lunch break: 1 hour\n• Leave types: Casual, Sick, Earned\n• Attendance is mandatory\n• Late arrivals should be informed to HR\n\nFor detailed policies, please contact HR."
    
    # Contact HR
    elif any(word in question for word in ['contact', 'hr', 'help']):
        return "You can contact HR through:\n\n• Email: hr@company.com\n• Phone: +91-XXXXXXXXXX\n• Office: HR Department, 2nd Floor\n• Working hours: 9 AM - 6 PM"
    
    # Greetings
    elif any(word in question for word in ['hi', 'hello', 'hey', 'good morning', 'good afternoon']):
        return f"Hello {user.get_full_name()}! 👋\n\nI'm your HR assistant. I can help you with:\n\n• Leave balance\n• Attendance status\n• Salary information\n• Leave applications\n• HR policies\n• Contact information\n\nWhat would you like to know?"
    
    # Thank you
    elif any(word in question for word in ['thank', 'thanks']):
        return "You're welcome! Feel free to ask if you have any other questions. 😊"
    
    # Default response - check database for custom responses
    else:
        try:
            chatbot_response = ChatbotResponse.objects.filter(
                keyword__icontains=question,
                is_active=True
            ).first()
            
            if chatbot_response:
                return chatbot_response.response
        except:
            pass
        
        return "I'm sorry, I didn't understand that. I can help you with:\n\n• Leave balance\n• Attendance status\n• Salary information\n• Leave applications\n• HR policies\n• Contact information\n\nPlease try asking about one of these topics."


@login_required
def notifications(request):
    """View all notifications"""
    user_notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    
    # Mark as read
    if request.method == 'POST':
        notification_id = request.POST.get('notification_id')
        if notification_id:
            try:
                notification = Notification.objects.get(id=notification_id, user=request.user)
                notification.is_read = True
                notification.save()
            except Notification.DoesNotExist:
                pass
    
    context = {
        'notifications': user_notifications,
    }
    
    return render(request, 'chatbot/notifications.html', context)
@login_required
def send_notification(request):
    """Send notification (HR only)"""
    if not request.user.is_hr:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = NotificationForm(request.POST)
        if form.is_valid():
            notification_type = form.cleaned_data['notification_type']
            title = form.cleaned_data['title']
            message = form.cleaned_data['message']
            target_users = form.cleaned_data['target_users']
            
            if not target_users:
                # Send to all employees
                employees = User.objects.filter(role='EMPLOYEE')
                for emp in employees:
                    Notification.objects.create(
                        user=emp,
                        notification_type=notification_type,
                        title=title,
                        message=message
                    )
            else:
                # Send to specific employees
                for emp in target_users:
                    Notification.objects.create(
                        user=emp,
                        notification_type=notification_type,
                        title=title,
                        message=message
                    )
            
            messages.success(request, f'Notification sent successfully.')
            return redirect('notifications')
    else:
        form = NotificationForm()
    
    return render(request, 'hr/send_notification.html', {'form': form})
