from django.db.models.signals import post_save
from django.dispatch import receiver
from accounts.models import User
from .models import LeaveType, LeaveBalance
from django.utils import timezone

@receiver(post_save, sender=User)
def create_leave_balances(sender, instance, created, **kwargs):
    if created and instance.role == 'EMPLOYEE':
        leave_types = LeaveType.objects.filter(is_active=True)
        current_year = timezone.now().year
        for lt in leave_types:
            LeaveBalance.objects.create(
                employee=instance,
                leave_type=lt,
                year=current_year,
                total_leaves=lt.max_days_per_year
            )
