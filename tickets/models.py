from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError


def validate_file_size(value):
    if value.size > 5 * 1024 * 1024:
        raise ValidationError("File size must not exceed 5 MB.")


def validate_file_content(value):
    header = value.read(8)
    value.seek(0)

    extension = value.name.lower().rsplit('.', 1)[-1]

    valid = (
        (extension in ['jpg', 'jpeg'] and
         header.startswith(b'\xff\xd8\xff'))
        or
        (extension == 'png' and
         header.startswith(b'\x89PNG\r\n\x1a\n'))
        or
        (extension == 'pdf' and
         header.startswith(b'%PDF-'))
    )

    if not valid:
        raise ValidationError("Invalid file content.")
class Complaint(models.Model):

    CATEGORY_CHOICES = [
        ('Technical', 'Technical'),
        ('Billing', 'Billing'),
        ('Product', 'Product'),
        ('Service', 'Service'),
        ('Other', 'Other'),
    ]

    PRIORITY_CHOICES = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Urgent', 'Urgent'),
    ]

    STATUS_CHOICES = [
        ('Open', 'Open'),
        ('In Progress', 'In Progress'),
        ('Resolved', 'Resolved'),
        ('Closed', 'Closed'),
    ]

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='complaints'
    )
    order = models.ForeignKey(
        'shop.Order',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='complaints'
    )
    submission_token = models.UUIDField(unique=True, null=True, blank=True, editable=False)

    subject = models.CharField(max_length=200)
    
    description = models.TextField()

    attachment = models.FileField(
        upload_to='complaint_attachments/',
        blank=True,
        default='',
        max_length=255,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png', 'pdf']
            ),
            validate_file_size,
            validate_file_content
        ]
    )

    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default='Other'
    )

    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='Medium'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Open'
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_complaints'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reopened_at = models.DateTimeField(null=True, blank=True, editable=False)
    @property
    def sla_deadline(self):
        from datetime import timedelta

        hours = {
            'Low': 72,
            'Medium': 48,
            'High': 24,
            'Urgent': 6
        }

        start_time = self.reopened_at or self.created_at

        if not start_time:
            return None

        return start_time + timedelta(
            hours=hours.get(self.priority, 48)
        )

    @property
    def is_overdue(self):
        from django.utils import timezone

        if self.status in ['Resolved', 'Closed']:
            return False

        return bool(
            self.sla_deadline and
            timezone.now() > self.sla_deadline
        )

    @property
    def ticket_id(self):
        return f"RX-{self.pk:06d}" if self.pk else "Pending"

    def __str__(self):
        return f"{self.ticket_id} - {self.subject}"

class TicketMessage(models.Model):
    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ticket_messages'
    )
    message = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f"{self.complaint.ticket_id} - {self.sender.username}"
class ComplaintFeedback(models.Model):
    complaint = models.OneToOneField(
        Complaint,
        on_delete=models.CASCADE,
        related_name='feedback'
    )

    rating = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)]
    )

    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.complaint.ticket_id} - {self.rating}/5"

class RefundRequest(models.Model):
    REQUEST_TYPES = [
        ('Refund', 'Refund'),
        ('Replacement', 'Replacement'),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Completed', 'Completed'),
    ]

    complaint = models.OneToOneField(
        Complaint,
        on_delete=models.CASCADE,
        related_name='refund_request'
    )

    request_type = models.CharField(
        max_length=20,
        choices=REQUEST_TYPES
    )

    reason = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    admin_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.complaint.ticket_id} - {self.request_type}"

class TicketActivity(models.Model):
    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name='activities'
    )

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    action = models.CharField(max_length=255)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f"{self.complaint.ticket_id} - {self.action}"

class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.message