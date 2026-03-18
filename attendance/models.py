from django.db import models
from accounts.models import User
from django.utils import timezone

class Attendance(models.Model):
    """Employee attendance tracking"""
    
    STATUS_CHOICES = (
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
        ('HALF_DAY', 'Half Day'),
        ('LATE', 'Late'),
    )
    
    employee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField(default=timezone.now)
    login_time = models.TimeField(null=True, blank=True)
    logout_time = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PRESENT')
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.employee.username} - {self.date} - {self.status}"
    
    class Meta:
        unique_together = ('employee', 'date')
        ordering = ['-date']
        indexes = [
            models.Index(fields=['employee', 'date']),
            models.Index(fields=['date']),
        ]
        verbose_name_plural = 'Attendances'
    
    def get_work_hours(self):
        """Calculate work hours and return as a dictionary with float and formatted string"""
        if self.login_time and self.logout_time:
            from datetime import datetime
            login_dt = datetime.combine(self.date, self.login_time)
            logout_dt = datetime.combine(self.date, self.logout_time)
            duration = logout_dt - login_dt
            
            total_seconds = int(duration.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            
            return {
                'decimal': round(total_seconds / 3600, 2),
                'formatted': f"{hours}h {minutes}m"
            }
        return {'decimal': 0, 'formatted': "0h 0m"}
