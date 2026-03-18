from django.db import models
from accounts.models import User
from django.utils import timezone

class Payroll(models.Model):
    """Monthly payroll records for employees"""
    
    employee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payrolls')
    month = models.IntegerField()  # 1-12
    year = models.IntegerField()
    basic_salary = models.DecimalField(max_digits=10, decimal_places=2)
    allowances = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    working_days = models.IntegerField(default=0)
    present_days = models.IntegerField(default=0)
    net_salary = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateField(null=True, blank=True)
    is_paid = models.BooleanField(default=False)
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.employee.username} - {self.month}/{self.year}"
    
    @property
    def earned_basic_salary(self):
        """Contractual salary prorated by attendance"""
        if self.working_days > 0:
            return (float(self.basic_salary) / self.working_days) * self.present_days
        return float(self.basic_salary)

    @property
    def gross_salary(self):
        """Total earnings (earned basic + allowances) before deductions"""
        return self.earned_basic_salary + float(self.allowances)

    @property
    def tds(self):
        """Tax Deducted at Source (Based on pay grade threshold)"""
        # TDS is checked against the contracted monthly gross
        contracted_gross = float(self.basic_salary) + float(self.allowances)
        if contracted_gross > 30000:
            # But calculated on actual earned amount
            return self.gross_salary * 0.05
        return 0.0

    @property
    def professional_tax(self):
        """Fixed monthly professional tax based on pay grade bracket"""
        # Logic matches standard brackets for employees contracted > 20,000
        if float(self.basic_salary) > 20000:
            return 200.0
        return 0.0

    @property
    def total_deductions(self):
        """Aggregate of manual deductions and prorated taxes"""
        return float(self.deductions) + self.tds + self.professional_tax

    def calculate_net_salary(self):
        """Calculate and store net salary based on consistent prorated values"""
        self.net_salary = self.gross_salary - self.total_deductions
        return self.net_salary
    
    @property
    def month_name(self):
        """Get month name"""
        import calendar
        return calendar.month_name[self.month]
    
    class Meta:
        unique_together = ('employee', 'month', 'year')
        ordering = ['-year', '-month']
        indexes = [
            models.Index(fields=['employee', 'year', 'month']),
            models.Index(fields=['is_paid']),
        ]
        verbose_name_plural = 'Payrolls'


class PayrollComponent(models.Model):
    """Additional payroll components like bonuses, overtime, etc."""
    
    COMPONENT_TYPE_CHOICES = (
        ('ALLOWANCE', 'Allowance'),
        ('DEDUCTION', 'Deduction'),
        ('BONUS', 'Bonus'),
        ('OVERTIME', 'Overtime'),
    )
    
    payroll = models.ForeignKey(Payroll, on_delete=models.CASCADE, related_name='components')
    component_type = models.CharField(max_length=20, choices=COMPONENT_TYPE_CHOICES)
    name = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.payroll.employee.username} - {self.name} - {self.amount}"
    
    class Meta:
        ordering = ['component_type', 'name']
